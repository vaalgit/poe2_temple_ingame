"""更新流程：在暫存資料夾開一份複本，用測試專用的名字，不會動到正在用的浮窗，也不會蓋住遊戲。"""
import http.client
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


def wait(test, limit=20):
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


def panels(port):
    find = "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'run.pyw panel %d ' -and $_.Name -match 'python' } | ForEach-Object ProcessId" % port
    return subprocess.run(["powershell", "-NoProfile", "-Command", find], capture_output=True, text=True).stdout.split()


def image(pid):
    line = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, errors="replace").stdout
    return line.split('"')[1]


@pytest.fixture
def copy(tmp_path):
    for name in ("temple_overlay", "web", "vendor"):
        shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__", "*.test.mjs"))
    for name in ("settings.default.json", "version.json"):
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / "run.pyw", tmp_path / "run.pyw")
    env = {**os.environ, "TEMPLE_OVERLAY_TEST": f"-t{os.getpid()}", "TEMPLE_OVERLAY_VENV": str(ROOT / ".venv")}
    subprocess.Popen([sys.executable, "-X", "utf8", "-m", "temple_overlay", "--quiet"], cwd=tmp_path, env=env)
    running = tmp_path / f"running{env['TEMPLE_OVERLAY_TEST']}.json"

    def info():
        return json.loads(running.read_text(encoding="utf-8"))

    def call(path, body=None, headers=None):
        url = f"http://127.0.0.1:{info()['port']}{path}"
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(url, data, {"X-Temple": "1"} if headers is None else headers)
        return json.loads(urllib.request.urlopen(request, timeout=40).read())

    wait(lambda: call("/api/state"))
    yield tmp_path, info, call
    last = info()["port"]
    call("/api/quit", {})
    wait(lambda: not panels(last))  # 視窗要跟著關，不能留在背景


def publish(folder, version):
    data = json.loads((folder / "version.json").read_text(encoding="utf-8"))
    (folder / "version.json").write_text(json.dumps({**data, "version": version, "notes": ["測試"]}), encoding="utf-8")


def test_update_prompt_and_restart(copy):
    folder, info, call = copy
    folder_env = {**os.environ, "TEMPLE_OVERLAY_TEST": f"-t{os.getpid()}", "TEMPLE_OVERLAY_VENV": str(ROOT / ".venv")}
    old = info()
    # 再雙擊一次圖示：同一版不會重開，只打開視窗
    assert subprocess.run([sys.executable, "-X", "utf8", "-m", "temple_overlay"], cwd=folder, env=folder_env, timeout=20).returncode == 0
    assert info() == old
    wait(lambda: panels(old["port"]))
    assert call("/api/state")["update"] == ""
    assert image(old["pid"]).lower() == "pythonw.exe"  # 用舊捷徑的方式啟動，也會換成沒有黑色視窗的版本
    # 設定改了會存檔
    assert call("/api/settings", {"hotkey": "Ctrl+Shift+T", "strategy": "farm"})["hotkey"] == "Ctrl+Shift+T"
    assert json.loads((folder / "settings.json").read_text(encoding="utf-8"))["strategy"] == "farm"
    assert call("/api/settings", {"hotkey": "滑鼠"})["error"]

    # 回報：轉到填好的 GitHub 頁面。測試時不開瀏覽器，也不動剪貼簿
    assert call("/api/report", {}) == {"image": False}
    page = http.client.HTTPConnection("127.0.0.1", info()["port"], timeout=5)
    page.request("GET", "/report")
    answer = page.getresponse()
    assert answer.status == 302 and answer.getheader("Location").startswith("https://github.com/vaalgit/poe2_temple_ingame/issues/new?title=")
    page.close()
    # 別的網頁送來的請求不理
    with pytest.raises(urllib.error.HTTPError):
        call("/api/quit", {}, headers={})
    # 壞掉的新版：有提示，但更新會被擋下來，舊的繼續跑
    app = folder / "temple_overlay" / "app.py"
    good = app.read_text(encoding="utf-8")
    app.write_text("這不是程式 (", encoding="utf-8")
    publish(folder, "9.0")
    assert wait(lambda: call("/api/state")["update"]) == "9.0"
    assert call("/api/report", {}) == {"newer": "9.0"} and call("/api/report", {"anyway": True}) == {"image": False}
    assert "跑不起來" in call("/api/update", {})["error"]
    assert info() == old and call("/api/state")["version"]["version"] == old["version"]
    # 正常的新版：新的接手，設定還在
    app.write_text(good, encoding="utf-8")
    assert call("/api/update", {}) == {"ok": True}
    new = wait(lambda: info() if info()["pid"] != old["pid"] else None)
    state = wait(lambda: call("/api/state"))
    assert new["version"] == state["version"]["version"] == "9.0"
    assert state["update"] == "" and state["hotkey"] == "Ctrl+Shift+T"
    time.sleep(4)
    assert panels(new["port"]) and not panels(old["port"])  # 新視窗有開，舊視窗有關
    assert image(new["pid"]).lower() == image(int(panels(new["port"])[0])).lower() == "pythonw.exe"
