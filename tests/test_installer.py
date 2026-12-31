"""安裝檔：安裝、從「GitHub」更新、檔案不對、換版失敗、移除。要先跑 build.py。

用測試專用的名字和暫存資料夾，不會動到正在用的浮窗、桌面和登錄檔。GitHub 用本機的假網站代替。
"""
import hashlib
import http.server
import json
import os
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SETUP = ROOT / "dist" / "temple-overlay-setup.exe"
pytestmark = pytest.mark.skipif(not SETUP.is_file(), reason="還沒有安裝檔，先跑 build.py")
TEST = f"-i{os.getpid()}"
ENV = {**os.environ, "TEMPLE_OVERLAY_TEST": TEST}


def wait(test, limit=30):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        try:
            value = test()
        except (OSError, ValueError, KeyError):
            value = None
        if value:
            return value
        time.sleep(0.2)
    raise AssertionError("等太久")


@pytest.fixture
def github():
    """假的 GitHub：release 可以隨時改。"""
    release, asked = {"tag_name": "v0.1"}, []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = SETUP.read_bytes() if self.path == "/setup" else json.dumps(release).encode()
            asked.append(self.path)
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            asked.append(self.path)
            self.send_response(302)
            self.send_header("Location", f"{release['url']}/releases/tag/{release['tag_name']}")
            self.end_headers()

        def log_message(self, *_args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    release["url"] = f"http://127.0.0.1:{server.server_address[1]}"
    release["asked"] = asked
    yield release
    server.shutdown()


def test_install_update_and_remove(tmp_path, github):
    app = tmp_path / "裝在 這裡" / "temple-overlay"
    running = app / f"running{TEST}.json"
    version = json.loads((ROOT / "version.json").read_text(encoding="utf-8"))["version"]

    def setup(*args):
        return subprocess.run([str(SETUP), "/quiet", f"/dir:{app}", *args], env=ENV, timeout=40, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode

    def info():
        return json.loads(running.read_text(encoding="utf-8"))

    def call(path, body=None):
        request = urllib.request.Request(f"http://127.0.0.1:{info()['port']}{path}", None if body is None else json.dumps(body).encode(), {"X-Temple": "1"})
        return json.loads(urllib.request.urlopen(request, timeout=40).read())

    def start():
        subprocess.Popen([str(app / "python" / "pythonw.exe"), "-X", "utf8", str(app / "run.pyw")], cwd=app, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # 資料夾裡有別的東西：不裝，也不動它
    app.mkdir(parents=True)
    (app / "照片.txt").write_text("不能刪", encoding="utf-8")
    assert setup() == 2 and (app / "照片.txt").is_file()
    (app / "照片.txt").unlink()

    # 安裝完直接執行
    assert setup() == 0
    assert wait(lambda: call("/api/state"))["version"]["version"] == version
    assert not (app / "settings.json").exists()  # 安裝檔不帶任何人的設定
    call("/api/settings", {"strategy": "farm"})

    # 變成舊版，再看假的 GitHub
    first = info()
    call("/api/quit", {})
    (app / "version.json").write_text(json.dumps({"version": "0.9.0", "notes": []}), encoding="utf-8")
    source = app / "temple_overlay" / "updates.py"
    code = re.sub(r'LATEST = "[^"]*"', f'LATEST = "{github["url"]}/api"', source.read_text(encoding="utf-8"))
    source.write_text(re.sub(r'PAGE = "[^"]*"', f'PAGE = "{github["url"]}/latest"', code), encoding="utf-8")
    app_code = app / "temple_overlay" / "app.py"
    app_code.write_text(app_code.read_text(encoding="utf-8").replace("CHECK_EVERY = 10 * 60", "CHECK_EVERY = 1"), encoding="utf-8")
    asset = {"name": SETUP.name, "browser_download_url": github["url"] + "/setup", "digest": "sha256:" + "0" * 64}
    time.sleep(1)
    start()
    old = wait(lambda: info() if info()["pid"] != first["pid"] else None)

    # 還沒發布：一直看，但不去問有次數限制的 API。App 開著的時候發布：自己會發現
    wait(lambda: github["asked"].count("/latest") >= 2)
    assert call("/api/state")["update"] == "" and "/api" not in github["asked"]
    github.update(tag_name="v" + version, body="說明\n- 第一點\n- 第二點", assets=[asset])
    state = wait(lambda: s if (s := call("/api/state"))["update"] else None)
    assert state["update"] == version and state["latest"]["notes"] == ["第一點", "第二點"]

    # 內容跟 GitHub 記錄的不一樣：不更新，舊的繼續跑
    assert "不完整" in call("/api/update", {})["error"]
    assert info() == old and call("/api/state")["version"]["version"] == "0.9.0"
    asset["digest"] = "sha256:" + hashlib.sha256(SETUP.read_bytes()).hexdigest()
    call("/api/quit", {})
    time.sleep(1)

    # 有檔案被佔用、換不了：舊版開回來
    with (app / "LICENSE").open("rb"):
        assert setup("/update") == 2
    old = wait(lambda: info() if info()["pid"] != old["pid"] else None)
    state = wait(lambda: s if (s := call("/api/state"))["update"] else None)
    assert state["version"]["version"] == "0.9.0"

    # 正常更新：新版接手，設定還在，沒有留下舊檔案
    assert call("/api/update", {}) == {"ok": True}
    new = wait(lambda: info() if info()["version"] == version else None)
    state = wait(lambda: call("/api/state"))
    assert new["pid"] != old["pid"] and state["strategy"] == "farm" and state["update"] == ""
    assert sorted(p.name for p in app.parent.iterdir()) == ["temple-overlay"]

    # 移除：執行中的也會先關掉
    assert subprocess.run([str(app / "uninstall.exe"), "/quiet"], env=ENV, timeout=30).returncode == 0
    wait(lambda: not app.exists())
