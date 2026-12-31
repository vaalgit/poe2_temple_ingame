"""神廟浮窗主程式。

按一次熱鍵 → 截一張圖 → 顯示建議；再按一次 → 再讀一次：盤面有變就更新，沒變就關閉。
依 GGG 的規定，每按一次鍵最多只讀一次畫面，沒有任何自動重複讀取。
"""
from __future__ import annotations

import io
import json
import logging
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

import pystray
from PIL import Image, ImageDraw, ImageFont

from . import mini, report, updates, win
from .engine import PROFILES, ROOT, VENDOR, Engine, find_edge, load_settings

STRATEGIES = {"rush": "阿茲里的速通", "farm": "完整神廟", "smithies": "黃金熔爐"}
HOTKEY_ID = 1
TICK, ESCAPE = 1, 2  # 計時器
ROUTE_LASTS = 45 * 60  # 這麼久以前的路線就不是這一趟的了
log = logging.getLogger("temple")
errors = report.LastError(logging.ERROR)
RUNNING = ROOT / f"running{win.TEST}.json"
VENV = Path(os.environ.get("TEMPLE_OVERLAY_VENV") or ROOT / ".venv")
PORTABLE = ROOT / "python"  # 安裝版（build.py 做的）自己帶 Python，更新從 GitHub 來
CHECK_EVERY = 10 * 60  # 安裝版每幾秒看一次 GitHub 有沒有新版
NO_WINDOW = 0x08000000


def read_version() -> dict:
    """version.json 是發布時最後才改的檔案，所以改到一半的程式不會跳出更新提示。"""
    return json.loads((ROOT / "version.json").read_text(encoding="utf-8-sig"))


def launch(*args: str) -> subprocess.Popen:
    """用原版 pythonw.exe 開，才不會跳出黑色視窗（見 run.pyw）。"""
    home = PORTABLE if PORTABLE.is_dir() else next(line.split("=", 1)[1].strip() for line in (VENV / "pyvenv.cfg").read_text(encoding="utf-8").splitlines() if line.startswith("home"))
    return subprocess.Popen([str(Path(home) / "pythonw.exe"), "-X", "utf8", str(ROOT / "run.pyw"), *args], cwd=ROOT,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def chip(text: str, size: float) -> Image.Image:
    """「讀取中」這類小提示，不需要開背景瀏覽器就能畫。"""
    font = ImageFont.truetype("msjhbd.ttc", round(17 * size))
    box = font.getbbox(text)
    pad = round(14 * size)
    image = Image.new("RGBA", (box[2] + pad * 2, box[3] + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, image.width - 1, image.height - 1), round(9 * size), (22, 20, 19, 240), (129, 104, 63, 255))
    draw.text((pad, pad), text, (255, 219, 158, 255), font)
    return image


class App:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.modifiers, self.key = win.parse_hotkey(self.settings["hotkey"])
        self.engine = Engine(self.settings)
        self.engine.api = self.api
        self.version = read_version()
        self.latest = self.version
        self.last: dict | None = None
        self.read: tuple[dict, bytes] | None = None  # 最後一次的結果和截圖，只留在記憶體，回報時才用
        self.panel: subprocess.Popen | None = None
        self.updating = threading.Lock()
        self.next_check = 0.0
        self.overlay = win.Overlay(self.on_message)
        self.results: queue.Queue = queue.Queue()
        self.request = 0  # 目前等待中的讀取；關閉或切換視窗後，舊的結果就不顯示
        self.busy = False
        self.hotkey_on = False
        self.greeted = False
        self.ticks = 0
        win.user32.SetTimer(self.overlay.hwnd, TICK, 250, None)
        self.tray = self.make_tray() if not win.TEST else pystray.Icon("test")  # 測試時不顯示圖示

    # ---- 右下角圖示 ----
    def make_tray(self) -> pystray.Icon:
        icon = Image.open(VENDOR / "assets" / "IconAtziri.webp").convert("RGBA")
        items = [pystray.MenuItem(f"策略：{name}", self.choose(key), checked=lambda _i, k=key: self.settings["strategy"] == k, radio=True)
                 for key, name in STRATEGIES.items()]
        menu = pystray.Menu(pystray.MenuItem("打開神廟浮窗", lambda: self.send(win.WM_SHOW_PANEL), default=True),
                            pystray.MenuItem(lambda _i: f"⬆ 更新到 {self.engine.update}", lambda: self.tray_update(),
                                             visible=lambda _i: bool(self.engine.update)),
                            pystray.Menu.SEPARATOR, *items, pystray.Menu.SEPARATOR,
                            pystray.MenuItem("回報問題", lambda: self.tray_report()),
                            pystray.MenuItem("使用說明", lambda: os.startfile("https://github.com/vaalgit/poe2_temple_ingame#readme")),
                            pystray.MenuItem("設定檔", lambda: self.save() or os.startfile(ROOT / "settings.json")),
                            pystray.MenuItem("結束", lambda: self.send(win.WM_CLOSE)))
        tray = pystray.Icon("temple-overlay", icon, f"神廟浮窗（{self.settings['hotkey']}）", menu)
        tray.run_detached()
        return tray

    def choose(self, key: str):
        def pick(_icon=None, _item=None) -> None:
            self.save(strategy=key)
        return pick

    def send(self, message: int) -> None:
        win.user32.PostMessageW(self.overlay.hwnd, message, 0, 0)

    def save(self, **changes) -> None:
        self.settings.update(changes)
        file = ROOT / "settings.json"
        draft = file.with_suffix(".tmp")
        draft.write_text(json.dumps(self.settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        draft.replace(file)

    # ---- App 視窗和更新 ----
    def open_panel(self) -> None:
        # 只認自己開的視窗：剛更新完時，舊版的視窗可能還沒關完
        if self.panel and self.panel.poll() is None:
            hwnd = win.find_window(None, win.PANEL_TITLE)
            if hwnd:
                win.front(hwnd)
        else:
            self.panel = launch("panel", str(self.engine.port), str(os.getpid()), *(["--hidden"] if win.TEST else []))
        return None

    def check_version(self) -> None:
        """從原始碼執行：看硬碟上的版號。安裝版：每 10 分鐘在背景看一次 GitHub。"""
        if PORTABLE.is_dir():
            if time.monotonic() >= self.next_check:
                self.next_check = time.monotonic() + CHECK_EVERY
                threading.Thread(target=self.check_online, daemon=True).start()
            return
        try:
            self.found(read_version())
        except (OSError, ValueError):
            return

    def check_online(self) -> None:
        try:
            release = updates.newest(self.version["version"])
        except Exception as error:  # 沒網路、GitHub 忙線：不打擾玩家，下次再看
            log.info("查不到新版本：%s", error)
            return
        if release:
            self.found(release)

    def found(self, latest: dict) -> None:
        update = latest["version"] if latest["version"] != self.version["version"] else ""
        self.latest = latest
        if update != self.engine.update:
            self.engine.update = update
            log.info("新版本：%s", update or "沒有")
            self.tray.update_menu()
            if update and not win.TEST:
                self.tray.notify(f"新版本 {update} 可以更新了。打開「神廟浮窗」按更新。", "神廟浮窗")

    def update(self) -> dict:
        """先試跑新版；沒問題才開新的，由新的那個請這個結束。"""
        if not self.updating.acquire(blocking=False):
            return {"ok": True}
        if PORTABLE.is_dir():
            return self.install()
        try:
            test = subprocess.run([str(PORTABLE / "python.exe" if PORTABLE.is_dir() else VENV / "Scripts" / "python.exe"), "-X", "utf8", "-m", "temple_overlay", "--check"],
                                  cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, creationflags=NO_WINDOW)
            problem = "" if test.returncode == 0 else (test.stderr.strip().splitlines() or ["不明錯誤"])[-1]
        except (OSError, subprocess.TimeoutExpired) as error:
            problem = str(error)
        if problem:
            log.error("新版試跑失敗，繼續用舊版：%s", problem)
            self.updating.release()
            return {"error": f"新版跑不起來，先繼續用現在的版本。（{problem}）"}
        log.info("更新：開新版接手")
        launch("--updated")
        threading.Timer(20, self.updating.release).start()  # 新版沒接手的話，可以再按一次
        return {"ok": True}

    def install(self) -> dict:
        """安裝版：下載新的安裝檔並核對，交給它換版，自己結束。換不了的話，安裝檔會把舊版開回來。"""
        try:
            log.info("下載 %s", self.latest["version"])
            setup = updates.download(self.latest, PROFILES)
            subprocess.Popen([str(setup), "/update", f"/dir:{ROOT}", *(["/quiet"] if win.TEST else [])], cwd=setup.parent)
        except Exception as error:
            log.error("更新失敗：%s", traceback.format_exc())
            self.updating.release()
            return {"error": f"更新沒有下載成功，先繼續用現在的版本。（{error}）"}
        self.send(win.WM_CLOSE)
        return {"ok": True}

    def tray_update(self) -> None:
        def run() -> None:
            error = self.update().get("error")
            if error:
                self.tray.notify(error, "神廟浮窗")
        threading.Thread(target=run, daemon=True).start()

    # ---- 回報問題 ----
    def report(self, data: dict) -> dict:
        """打開填好的 GitHub 回報頁，截圖放進剪貼簿。copy：改成只複製文字。"""
        if not data.get("anyway") and not data.get("copy"):
            if PORTABLE.is_dir():
                self.check_online()  # 可能已經修好了，先看有沒有新版
            if self.engine.update:
                return {"newer": self.engine.update}
        result, shot = self.read or (None, b"")
        facts = {"安裝方式": "安裝檔" if PORTABLE.is_dir() else "原始碼", "策略": self.settings["strategy"],
                 "天賦": " ".join(k for k, on in self.settings["atlas"].items() if on) or "無",
                 "熱鍵": self.settings["hotkey"] + ("（被別的程式佔用）" if self.blocked else "")}
        picture = Image.open(io.BytesIO(shot)) if shot else None
        if picture:
            facts["遊戲畫面"] = "x".join(map(str, picture.size))
        facts["Edge"] = report.edge_version(find_edge())
        title, body = report.write(self.version["version"], facts, result, errors.text)
        if data.get("copy"):
            return {"copied": win.TEST != "" or win.copy(f"{title}\n{body}")}
        self.engine.report = report.link(title, body)
        if win.TEST:
            return {"image": bool(picture)}
        copied = bool(picture) and win.copy(picture)
        os.startfile(f"http://127.0.0.1:{self.engine.port}/report")
        return {"image": copied}

    def tray_report(self) -> None:
        def run() -> None:
            try:
                answer = self.report({})
            except Exception as error:
                log.error("%s", traceback.format_exc())
                return self.tray.notify(f"回報頁打不開：{error}", "神廟浮窗")
            if "newer" in answer:
                return self.send(win.WM_SHOW_PANEL)  # 視窗最上面有更新按鈕
            if answer["image"]:
                self.tray.notify("截圖已經複製，在回報頁按 Ctrl+V 就會附上。", "神廟浮窗")
        threading.Thread(target=run, daemon=True).start()

    def api(self, path: str, data: dict) -> dict:
        if path == "/api/update":
            return self.update()
        if path == "/api/report":
            return self.report(data)
        if path == "/api/quit":
            self.send(win.WM_CLOSE)
        elif path == "/api/settings":
            changes = {}
            if "strategy" in data:
                if data["strategy"] not in STRATEGIES:
                    raise ValueError("沒有這個策略")
                changes["strategy"] = data["strategy"]
            if "atlas" in data:
                changes["atlas"] = {k: bool(data["atlas"].get(k)) for k in ("atlasReady", "progress", "prerogative")}
            if "hotkey" in data:
                win.parse_hotkey(data["hotkey"])
                changes["hotkey"] = data["hotkey"]
            self.save(**changes)
            if "hotkey" in changes:
                self.send(win.WM_REBIND)
        elif path != "/api/state":
            raise ValueError("沒有這個功能")
        return {"version": self.version, "latest": self.latest, "update": self.engine.update, "online": PORTABLE.is_dir(), "strategies": STRATEGIES,
                "game": self.in_game, "hotkeyOn": self.hotkey_on, "last": self.last,
                **{k: self.settings[k] for k in ("strategy", "atlas", "hotkey")}}

    # ---- 視窗訊息（都在主執行緒） ----
    def on_message(self, message: int, wparam: int) -> bool:
        try:
            if message == win.WM_TIMER and wparam == ESCAPE:
                if win.escape_pressed():  # 神廟地圖關了：路線換成左邊的小地圖
                    self.show_mini()
            elif message == win.WM_TIMER:
                self.tick()
            elif message == win.WM_HOTKEY:
                self.toggle()
            elif message == win.WM_APP:
                self.finish()
            elif message == win.WM_SHOW_PANEL:
                self.open_panel()
            elif message == win.WM_REBIND:
                self.rebind()
            elif message == win.WM_CLOSE:
                self.quit()
            else:
                return False
        except Exception:
            log.error("%s", traceback.format_exc())
        return True

    def tick(self) -> None:
        """只看哪個視窗在最前面（不讀畫面）：遊戲在前面才佔用熱鍵，切走就收起浮窗。"""
        rect = win.game_rect()
        self.in_game = bool(rect)
        if self.ticks % 20 == 0:
            self.check_version()
        if rect and not self.hotkey_on:
            self.hotkey_on = bool(win.user32.RegisterHotKey(self.overlay.hwnd, HOTKEY_ID, self.modifiers, self.key))
            self.blocked = not self.hotkey_on
            if not self.greeted:
                self.greeted = True
                self.greet(rect)
        elif not rect:
            if self.hotkey_on:
                win.user32.UnregisterHotKey(self.overlay.hwnd, HOTKEY_ID)
                self.hotkey_on = False
            if self.overlay.visible:
                back = self.mode in ("route", "mini")
                self.close()
                self.come_back = back
        elif self.come_back and not self.busy:  # 切回遊戲
            self.show_mini()
        self.ticks += 1
        if self.ticks % 40 == 0 and not self.busy and self.engine.release_if_idle():
            log.info("閒置，關閉背景瀏覽器")

    in_game = False
    blocked = False

    def rebind(self) -> None:
        """換熱鍵：先放掉舊的，下次看到遊戲在前面時註冊新的。"""
        if self.hotkey_on:
            win.user32.UnregisterHotKey(self.overlay.hwnd, HOTKEY_ID)
            self.hotkey_on = False
        self.modifiers, self.key = win.parse_hotkey(self.settings["hotkey"])
        self.tray.title = f"神廟浮窗（{self.settings['hotkey']}）"

    def greet(self, rect) -> None:
        text = f"神廟浮窗已啟動，打開神廟主控台後按 {self.settings['hotkey']}" if self.hotkey_on else \
            f"{self.settings['hotkey']} 被別的程式佔用，請到設定檔換一個熱鍵"
        self.note(text, rect)
        ticket = self.request
        threading.Timer(5, lambda: self.post(ticket, None, None, None)).start()

    def note(self, text: str, rect) -> None:
        left, top, width, height = rect
        size = height / 1080
        image = chip(text, size)
        panel = self.settings["panel"]
        self.overlay.show(image, left + width - image.width - round(panel["right"] * size), top + round(panel["top"] * size))

    def close(self) -> None:
        self.request += 1
        self.set_mode("")
        self.overlay.hide()

    # ---- 路線：地圖開著疊在地圖上，關掉之後是左邊的小地圖 ----
    mode = ""  # route：大路線；mini：小地圖；空的：其他
    come_back = False
    route: tuple[Image.Image, float] | None = None  # 最近一次的小地圖和時間

    def set_mode(self, mode: str) -> None:
        self.mode, self.come_back = mode, False
        if mode == "route":
            win.escape_pressed()  # 清掉之前按過的
            win.user32.SetTimer(self.overlay.hwnd, ESCAPE, 50, None)
        else:
            win.user32.KillTimer(self.overlay.hwnd, ESCAPE)

    def has_route(self) -> bool:
        return self.route is not None and time.monotonic() - self.route[1] < ROUTE_LASTS

    def show_mini(self) -> None:
        rect = win.game_rect()
        if not rect or not self.has_route():
            return self.close()
        self.request += 1
        self.shown = False
        self.set_mode("mini")
        size, place = rect[3] / 1080, self.settings["mini"]
        self.overlay.show(self.route[0], rect[0] + round(place["left"] * size), rect[1] + round(place["top"] * size))
        return None

    def toggle(self) -> None:
        if self.busy:  # 還在讀的時候再按一次：不管有沒有變化都關閉
            return self.close()
        self.before = self.seen if self.overlay.visible and self.shown else None
        self.was_mini = self.mode == "mini"
        rect = win.game_rect()
        if not rect:
            return
        if self.overlay.visible:
            self.overlay.hide()
            win.wait_until_hidden()
        self.request += 1
        self.shown = False
        self.set_mode("")
        shot = win.grab(rect)  # 整個程式只有這裡讀畫面：一次按鍵一次
        self.busy = True
        self.note("看看盤面有沒有變…" if self.before else "讀取神廟盤面中…", rect)
        threading.Thread(target=self.work, args=(self.request, shot, rect), daemon=True).start()

    shown = False
    was_mini = False
    seen: str | None = None  # 目前浮窗是根據哪個盤面算的
    before: str | None = None

    def work(self, ticket: int, shot: bytes, rect) -> None:
        result, picture = {"ok": False, "reason": "error"}, None
        try:
            result, png = self.engine.solve(shot, rect[2], rect[3])
            picture = Image.open(io.BytesIO(png)).convert("RGBA")
            log.info("%s", json.dumps({k: result.get(k) for k in ("ok", "reason", "moves", "hand", "boss", "warnings")}, ensure_ascii=False))
            if result.get("reason") == "route" and result["legs"]:
                small = mini.draw(result, round(self.settings["mini"]["width"] * rect[3] / 1080), f"{self.settings['hotkey']} 收起　{time.strftime('%H:%M')} 讀的")
                self.route = small, time.monotonic()
            elif result.get("ok"):  # 又開始放卡了，上一趟的路線用不到
                self.route = None
        except Exception:
            log.error("%s", traceback.format_exc())
        if result.get("reason") == "no-board" and self.has_route():
            return self.post(ticket, result, None, rect)  # 只是在開關小地圖，不算讀失敗
        self.read = (result, shot)
        self.last = {"time": time.strftime("%H:%M"), "ok": bool(result.get("ok")), "reason": result.get("reason"),
                     "title": result.get("title"), "moves": len(result.get("moves") or [])}
        self.post(ticket, result, picture, rect)

    def post(self, *item) -> None:
        self.results.put(item)
        win.user32.PostMessageW(self.overlay.hwnd, win.WM_APP, 0, 0)

    def finish(self) -> None:
        ticket, result, picture, rect = self.results.get_nowait()
        if result is not None:
            self.busy = False
        if ticket != self.request:
            return
        if result is None:  # 開場提示時間到
            return self.close()
        if picture is None and result.get("reason") == "no-board":  # 神廟地圖沒開：小地圖收起或打開
            return self.close() if self.was_mini else self.show_mini()
        if picture is None:
            return self.note(f"有新版本 {self.engine.update}：打開桌面的「神廟浮窗」按更新" if self.engine.update else "解算時出錯了，再按一次看看", rect)
        self.seen = json.dumps([result.get(k) for k in ("reason", "board", "hand", "lit", "unique", "player", "cleared", "inventory")], sort_keys=True)
        if self.seen == self.before:  # 盤面沒變：玩家是要關閉
            return self.close()
        self.overlay.show(picture, rect[0], rect[1])
        self.shown = True
        self.set_mode("route" if result.get("reason") == "route" else "")

    def quit(self) -> None:
        self.close()
        panel = win.find_window(None, win.PANEL_TITLE)
        if panel:
            win.user32.PostMessageW(panel, win.WM_CLOSE, 0, 0)
        self.tray.stop()
        self.engine.close()
        win.user32.DestroyWindow(self.overlay.hwnd)


def running_same_version() -> bool:
    try:
        return json.loads(RUNNING.read_text(encoding="utf-8"))["version"] == read_version()["version"]
    except (OSError, ValueError, KeyError):
        return False


def main() -> None:
    if "--check" in sys.argv:  # 更新前的試跑：載入全部程式、讀設定、確認頁面都在
        import webview  # noqa: F401

        from . import panel  # noqa: F401
        win.parse_hotkey(load_settings()["hotkey"])
        assert all((ROOT / "web" / name).is_file() for name in ("overlay.html", "overlay.mjs", "panel.html"))
        assert (ROOT / "run.pyw").is_file() and (ROOT / "temple_overlay" / "ocr.ps1").is_file()
        read_version()
        return None
    os.environ.pop("__COMPAT_LAYER", None)
    if win.program_name() == "python.exe":  # 用會開黑色視窗的方式啟動的（舊捷徑、舊版更新）：換成沒有的
        launch(*sys.argv[1:])
        return None
    win.set_dpi_aware()
    if "--updated" not in sys.argv and running_same_version() and win.ask_to_show_panel():
        return None  # 已經在執行，而且是同一版：叫它打開視窗就好
    if not win.take_over():
        return win.message_box("舊的神廟浮窗關不掉。\n到右下角圖示按右鍵選「結束」，再開一次。")
    logging.basicConfig(filename=ROOT / "log.txt", filemode="w", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(message)s")
    log.addHandler(errors)
    for old in Path(tempfile.gettempdir()).glob(PROFILES + "*"):  # 上次被強制關閉時留下的瀏覽器暫存
        shutil.rmtree(old, ignore_errors=True)
    try:
        app = App()
    except Exception as error:
        log.error("%s", traceback.format_exc())
        if win.message_box(f"神廟浮窗啟動失敗：{error}\n\n按「確定」打開回報頁，內容已經填好，送出就可以了。", ask=True):
            os.startfile(report.link(*report.write(read_version()["version"], {}, None, errors.text), longest=1900))
        return None
    RUNNING.write_text(json.dumps({"pid": os.getpid(), "port": app.engine.port, "version": app.version["version"]}), encoding="utf-8")
    log.info("啟動 %s，熱鍵 %s", app.version["version"], app.settings["hotkey"])
    if "--quiet" not in sys.argv:
        app.send(win.WM_SHOW_PANEL)
    win.run_messages()
    log.info("結束")
    return None
