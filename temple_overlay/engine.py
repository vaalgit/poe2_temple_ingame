"""背景瀏覽器：把一張截圖交給解算器，拿回一張透明的建議圖。

用電腦裡現成的 Microsoft Edge（無視窗模式）。只連自己電腦，不連外網；閒置一段時間就關掉，把記憶體還回去。
"""
from __future__ import annotations

import base64
import ctypes
import http.server
import itertools
import json
import mimetypes
import os
import shutil
import subprocess
import tempfile
import threading
import time
from ctypes import wintypes
from pathlib import Path
from urllib.parse import urlsplit

import websocket

from .ocr import unique_name
from .win import TEST

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
VENDOR = ROOT / "vendor" / "poe2-temple-tw"
TYPES = {".mjs": "text/javascript", ".js": "text/javascript", ".webp": "image/webp", ".svg": "image/svg+xml"}


PROFILES = f"temple-overlay{TEST}-"  # 背景 Edge 的暫存資料夾


def load_settings() -> dict:
    """預設值加上玩家自己改過的（settings.json，第一次存檔才會有）。"""
    settings = json.loads((ROOT / "settings.default.json").read_text(encoding="utf-8"))
    mine = ROOT / "settings.json"
    if mine.is_file():
        settings.update(json.loads(mine.read_text(encoding="utf-8-sig")))
    return settings


def find_edge() -> str:
    for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        path = Path(os.environ.get(base, "")) / "Microsoft/Edge/Application/msedge.exe"
        if path.is_file():
            return str(path)
    raise RuntimeError("找不到 Microsoft Edge")


class _Job:
    """讓背景 Edge 跟著這個程式一起結束，就算程式被強制關掉也不會留在電腦裡。"""

    def __init__(self) -> None:
        class Basic(ctypes.Structure):
            _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                        ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wintypes.DWORD),
                        ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]

        class Extended(ctypes.Structure):
            _fields_ = [("Basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k32.CreateJobObjectW.restype = wintypes.HANDLE
        self.k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        self.k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        self.handle = self.k32.CreateJobObjectW(None, None)
        info = Extended()
        info.Basic.LimitFlags = 0x2000  # KILL_ON_JOB_CLOSE
        self.k32.SetInformationJobObject(self.handle, 9, ctypes.byref(info), ctypes.sizeof(info))

    def add(self, process: subprocess.Popen) -> None:
        self.k32.AssignProcessToJobObject(self.handle, int(process._handle))


NOT_LOADED = "page did not load"


class _Server(http.server.ThreadingHTTPServer):
    request_queue_size = 64  # 預設 5：網頁一次載入幾十個檔案，電腦忙的時候會被拒絕連線


class Engine:
    def __init__(self, settings: dict) -> None:
        self.settings = settings
        self.shot = b""
        self.update = ""  # 有新版本時是新版號，畫面底部會提醒
        self.report = ""  # 按了「回報問題」之後要打開的網址
        self.api = None  # App 視窗的功能，由 app.py 提供
        self.lock = threading.RLock()
        self.process: subprocess.Popen | None = None
        self.socket: websocket.WebSocket | None = None
        self.last_used = 0.0
        self.ids = itertools.count(1)
        self.job = _Job()
        self.profile = Path(tempfile.gettempdir()) / f"{PROFILES}{os.getpid()}-{id(self):x}"
        self.server = _Server(("127.0.0.1", 0), self._handler())
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def _handler(self):
        engine = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def local(self) -> bool:
                if self.headers.get("Host") == f"127.0.0.1:{engine.port}":
                    return True
                self.send_error(403)
                return False

            def do_POST(self) -> None:
                # 自訂標頭：別的網頁沒辦法偷偷送出這種請求
                if not self.local() or not engine.api or self.headers.get("X-Temple") != "1":
                    return self.send_error(403)
                length = min(int(self.headers.get("Content-Length") or 0), 10_000)
                try:
                    answer = engine.api(urlsplit(self.path).path, json.loads(self.rfile.read(length) or b"{}"))
                except (ValueError, KeyError, TypeError) as error:
                    answer = {"error": str(error)}
                self.reply(json.dumps(answer, ensure_ascii=False).encode(), "application/json", "no-store")

            def do_GET(self) -> None:
                if not self.local():
                    return None
                name = urlsplit(self.path).path.lstrip("/")
                if name == "api/state" and engine.api:
                    return self.reply(json.dumps(engine.api("/api/state", {}), ensure_ascii=False).encode(), "application/json", "no-store")
                if name == "report" and engine.report:
                    # 填好的網址太長，Windows 開不了，所以先開自己這頁再轉過去
                    self.send_response(302)
                    self.send_header("Location", engine.report)
                    self.send_header("Content-Length", "0")
                    return self.end_headers()
                if name == "shot":
                    return self.reply(engine.shot, "image/png", "no-store")
                if name == "unique":  # 同一張截圖裡，說明框寫的是哪件傳奇
                    return self.reply(json.dumps({"name": unique_name(engine.shot) if engine.shot else ""}).encode(), "application/json", "no-store")
                if name == "settings.json":
                    return self.reply(json.dumps({**engine.settings, "update": engine.update}).encode(), "application/json", "no-store")
                for base in (WEB, VENDOR):
                    path = (base / name).resolve()
                    if path.is_relative_to(base) and path.is_file():
                        kind = TYPES.get(path.suffix) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                        return self.reply(path.read_bytes(), kind, "no-cache")
                self.send_error(404)

            def reply(self, body: bytes, kind: str, cache: str) -> None:
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", cache)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args) -> None:
                pass

        return Handler

    # ---- 瀏覽器 ----
    def _start(self) -> None:
        self._stop()
        self.profile = self.profile.with_name(f"{PROFILES}{os.getpid()}-{time.time_ns():x}")
        self.process = subprocess.Popen(
            [find_edge(), "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}",
             "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--disable-gpu",
             "--disable-extensions", "--disable-sync", "--disable-background-networking",
             "--disable-component-update", "--force-device-scale-factor=1",
             "--edge-skip-compat-layer-relaunch",  # 不加的話 Edge 會換程序重開，下面會誤判成啟動失敗
             "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.job.add(self.process)
        port_file = self.profile / "DevToolsActivePort"
        end = time.monotonic() + 20
        while time.monotonic() < end:
            if self.process.poll() is not None:
                raise RuntimeError("背景 Edge 啟動失敗")
            try:
                port, path = port_file.read_text().split()[:2]
                break
            except (OSError, ValueError):
                time.sleep(0.05)
        else:
            raise RuntimeError("背景 Edge 沒有回應")
        browser = f"ws://127.0.0.1:{port}{path}"
        self.socket = websocket.create_connection(browser, timeout=60, suppress_origin=True)
        target = self._send("Target.createTarget", url="about:blank")["targetId"]
        self.session = self._send("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        self._page("Page.enable")
        self._page("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})

    def _send(self, method: str, session: str | None = None, **params):
        number = next(self.ids)
        message = {"id": number, "method": method, "params": params}
        if session:
            message["sessionId"] = session
        self.socket.send(json.dumps(message))
        while True:
            answer = json.loads(self.socket.recv())
            if answer.get("id") == number:
                if "error" in answer:
                    raise RuntimeError(f"{method}: {answer['error'].get('message')}")
                return answer["result"]

    def _page(self, method: str, **params):
        return self._send(method, self.session, **params)

    def _stop(self) -> None:
        if self.socket:
            try:
                self._send("Browser.close")
            except Exception:
                pass
            try:
                self.socket.close()
            except Exception:
                pass
        if self.process:
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.socket = self.process = None
        shutil.rmtree(self.profile, ignore_errors=True)

    def close(self) -> None:
        with self.lock:
            self._stop()

    def release_if_idle(self) -> bool:
        """閒置太久就關掉背景 Edge。"""
        limit = float(self.settings.get("browser_idle_minutes", 1)) * 60
        if not self.process or time.monotonic() - self.last_used < limit or not self.lock.acquire(blocking=False):
            return False
        try:
            self._stop()
            return True
        finally:
            self.lock.release()

    # ---- 主要功能 ----
    def solve(self, png: bytes, width: int, height: int) -> tuple[dict, bytes]:
        """回傳 (解算結果, 跟畫面一樣大的透明 PNG)。"""
        with self.lock:
            self.shot = png
            if self.process is None or self.process.poll() is not None:
                self._start()
            try:
                result = self._solve(width, height)
                return self._solve(width, height) if result[0].get("reason") == NOT_LOADED else result
            except (websocket.WebSocketException, OSError):
                self._start()  # 背景 Edge 中途死掉：重開一次
                return self._solve(width, height)
            finally:
                self.shot = b""
                self.last_used = time.monotonic()

    def _solve(self, width: int, height: int) -> tuple[dict, bytes]:
        self._page("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
        self._page("Page.navigate", url=f"http://127.0.0.1:{self.port}/overlay.html?{time.time_ns()}")
        code = """(async () => {
          for (let i = 0; i < 400 && !window.scanResult; i++) await new Promise((r) => setTimeout(r, 25))
          const result = await window.scanResult
          await Promise.all([...document.querySelectorAll('#overlay img')].map((i) => i.decode().catch(() => 0)))
          return JSON.stringify(result ?? { ok: false, reason: '%s' })
        })()""" % NOT_LOADED
        end = time.monotonic() + 40
        while True:
            try:
                answer = self._page("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True)
                if "value" in answer["result"]:
                    break
            except RuntimeError:  # 換頁途中，頁面還沒準備好
                pass
            if time.monotonic() > end:
                raise RuntimeError("解算器沒有回應")
            time.sleep(0.05)
        picture = self._page("Page.captureScreenshot", format="png", optimizeForSpeed=True)["data"]
        return json.loads(answer["result"]["value"]), base64.b64decode(picture)
