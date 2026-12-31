import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from temple_overlay import report
from temple_overlay.engine import Engine, find_edge, load_settings
from temple_overlay.preview import compose

FIXTURES = Path(__file__).parent / "fixtures"


def fields(url):
    query = parse_qs(urlsplit(url).query)
    return query["title"][0], query["body"][0]


def test_every_real_result_fits_in_one_link():
    engine = Engine(load_settings())
    try:
        for file in sorted(FIXTURES.glob("*.webp")):
            result, _ = compose(engine, Image.open(file))
            url = report.link(*report.write("1.5.0", {"策略": "rush", "天賦": "atlasReady progress prerogative", "Edge": report.edge_version(find_edge())}, result, ""))
            title, body = fields(url)
            assert len(url) <= report.LONGEST and "…" not in body, (file.name, len(url), body)
            assert title.startswith("[回報] ") and body.count("```") == 2
            if result.get("board"):
                assert all(f"{i}:{room}" in body for i, room in result["board"].items())
    finally:
        engine.close()


def test_error_is_included_without_the_windows_user_name():
    error = 'Traceback\n  File "C:\\Users\\王 小明\\AppData\\app.py", line 1\n  C:/Users/Some.One/x C:\\\\Users\\\\Bob\\\\y\nValueError: 壞了'
    title, body = report.write("1.5.0", {}, None, error)
    assert title == "[回報] 啟動失敗（1.5.0）"
    assert "ValueError: 壞了" in body and not any(name in body for name in ("王", "小明", "Some", "Bob"))


def test_long_report_is_cut_to_the_limit():
    url = report.link("[回報] x", "```\n" + "錯誤\n" * 5000)
    assert len(url) <= report.LONGEST and fields(url)[1].endswith("…\n```")


def test_clipboard():
    """在另一個看不見的 Windows 工作區測，不會蓋掉正在用的剪貼簿。"""
    code = """
import ctypes, io
from ctypes import wintypes
from PIL import Image, ImageGrab
from temple_overlay import win
u = win.user32
u.CreateWindowStationW.restype = wintypes.HANDLE
u.CreateWindowStationW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
u.SetProcessWindowStation.argtypes = [wintypes.HANDLE]
station = u.CreateWindowStationW(None, 0, 0x37F, None)
assert station and u.SetProcessWindowStation(station), ctypes.get_last_error()
assert win.copy(Image.new("RGB", (31, 20), (200, 30, 10)))
picture = ImageGrab.grabclipboard()
assert picture.size == (31, 20) and picture.convert("RGB").getpixel((5, 5)) == (200, 30, 10)
assert win.copy("神廟 ok")
u.GetClipboardData.restype = wintypes.HANDLE
assert u.OpenClipboard(None)
assert ctypes.wstring_at(win.kernel32.GlobalLock(u.GetClipboardData(13))) == "神廟 ok"
"""
    done = subprocess.run([sys.executable, "-X", "utf8", "-c", code], cwd=FIXTURES.parents[1], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert done.returncode == 0, done.stderr
