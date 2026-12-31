import io
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image

from temple_overlay import app as app_module
from temple_overlay import win
from temple_overlay.engine import Engine, load_settings
from temple_overlay.preview import compose

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def engine():
    engine = Engine({**load_settings(), "strategy": "rush"})
    yield engine
    engine.close()


def test_hotkey():
    assert win.parse_hotkey("F6") == (0x4000, 0x75)
    assert win.parse_hotkey("Ctrl+Shift+t") == (0x4000 | 2 | 4, ord("T"))
    with pytest.raises(ValueError):
        win.parse_hotkey("滑鼠")


def test_full_board(engine):
    source = Image.open(FIXTURES / "board.webp")
    result, picture = compose(engine, source)
    assert result["ok"], result
    assert result["hand"] == ["golem", "path", "golem", "path", "generator", "vault"]
    board = result["board"]
    assert len(board) == 27
    assert (board["13"], board["31"], board["69"]) == ("architect1", "legion3", "smithy2")
    # 解算器選的格子都是空的，而且真的畫在畫面上那一格
    g = result["geometry"]
    for move in result["moves"]:
        i = move["i"]
        assert str(i) not in board
        x, y = g["x"] + (i % 9 - i // 9) * g["dx"], g["y"] + (i % 9 + i // 9) * g["dy"]
        box = (round(x) - 12, round(y) - 12, round(x) + 12, round(y) + 12)
        assert picture.crop(box).tobytes() != source.convert("RGB").crop(box).tobytes()


def test_covered_board_gives_no_advice(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "covered.webp"))
    assert not result["ok"] and result["reason"] == "covered"


def test_architect_console_places_rewards(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "console-lit.webp"))
    assert result["ok"] and result["reason"] == "console", result
    assert result["hand"] == ["access", "tablets", "gems", "uniques", "extraction", "uniques"]
    assert result["lit"] == [0, 2]
    assert [(m["card"], m["i"]) for m in result["moves"]] == [("access", 2)]  # 離阿茲里門口比較近的那格
    assert {m["i"] for m in result["optional"]} == {0} and not result["risky"]


def test_architect_console_without_selected_card(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "console-idle.webp"))
    assert result["ok"] and result["reason"] == "console-pick-card", result
    assert [(m["card"], m["i"]) for m in result["moves"]] == [("access", 4)] and not result["optional"]


def test_architect_console_after_royal_access_is_placed(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "console-placed-lit.webp"))
    assert result["ok"] and result["board"]["2"] == "access1" and not result["moves"], result
    assert {m["i"] for m in result["optional"]} == {0}
    result, _ = compose(engine, Image.open(FIXTURES / "console-placed-idle.webp"))
    assert result["ok"] and not result["moves"] and not result["optional"], result


def test_route_without_a_boss_is_optional(engine):
    """進神殿後按 F6：這趟打不到頭目，說可以直接離開，另外畫想多打時的路。"""
    result, _ = compose(engine, Image.open(FIXTURES / "inside.webp"))
    assert result["ok"] and result["reason"] == "route" and result["boss"] is None and result["must"] == [], result
    assert result["legs"] == [[76, 77], [77, 76, 67, 58, 59, 50], [50, 41]]


def test_no_route_when_already_at_the_architect(engine):
    """真實盤面把左邊的卡遮掉：人已經站在建築師之室，不用再走。"""
    shot = Image.open(FIXTURES / "console-idle.webp").convert("RGB")
    shot.paste((8, 7, 6), (0, 200, round(shot.width * 0.185), round(shot.height * 0.74)))
    result, _ = compose(engine, shot)
    assert result["reason"] == "route" and result["boss"] == "architect" and result["player"] == 13, result
    assert result["stops"] == [] and len(result["cleared"]) == 8


def test_route_starts_where_the_player_stands(engine):
    """綠色小人蓋住腳下那格也讀得到；打過的房間（灰色圖示）不再列。"""
    result, _ = compose(engine, Image.open(FIXTURES / "walking.webp"))
    assert result["ok"] and result["player"] == 58 and result["board"]["58"] == "path15", result
    assert result["cleared"] == [77] and result["legs"] == [[58, 59, 50], [50, 41]]
    assert result["inventory"] == ["reroll", "upgrade"]


def test_route_counts_cleared_rooms_for_the_door(engine):
    """清了 5 間、門要 8 間：再列 3 間，最後打建築師。"""
    result, _ = compose(engine, Image.open(FIXTURES / "half-cleared.webp"))
    assert result["player"] == 34 and result["cleared"] == [25, 40, 41, 49, 62], result
    assert len(result["stops"]) == 4 and result["stops"][-1] == 13 and not set(result["stops"]) & set(result["cleared"])
    at = 34
    for leg in result["legs"]:
        assert leg[0] == at and 13 not in leg[:-1] and all(abs(a - b) in (1, 9) for a, b in zip(leg, leg[1:]))
        at = leg[-1]


def test_medallions_are_used_only_when_they_help(engine):
    shot = Image.open(FIXTURES / "medallions.webp")
    result, _ = compose(engine, shot)
    assert result["inventory"] == ["reroll", "upgrade"] and not result["reroll"], result
    before = engine.settings
    engine.settings = {**before, "strategy": "smithies"}
    try:
        assert compose(engine, shot)[0]["reroll"]
    finally:
        engine.settings = before


def test_architect_console_reads_the_unique_behind_the_tooltip(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "console-unique.webp"))
    assert result["ok"] and result["unique"] == "重擊之錘", result
    assert result["lit"] == [0] and {m["i"] for m in result["optional"]} == {0}


def test_architect_console_warns_when_every_tile_is_bad(engine):
    result, _ = compose(engine, Image.open(FIXTURES / "console-risky.webp"))
    assert result["ok"] and result["lit"] == [23] and result["risky"], result


def test_starts_under_a_windows_compat_layer(monkeypatch):
    """相容性設定會讓 Edge 換程序重開，以前會被當成啟動失敗。"""
    monkeypatch.setenv("__COMPAT_LAYER", "HIGHDPIAWARE")
    fresh = Engine({**load_settings(), "strategy": "rush"})
    try:
        result, _ = compose(fresh, Image.open(FIXTURES / "console-lit.webp"))
        assert result["ok"], result
    finally:
        fresh.close()


def test_not_a_temple(engine):
    result, _ = compose(engine, Image.new("RGB", (1920, 1080), (40, 60, 50)))
    assert not result["ok"] and result["reason"] == "no-board"


OLD_ONE = """
import sys
from temple_overlay import win
win.MUTEX, win.CLASS = "temple-overlay-test", "TempleOverlayTest"
assert not win.already_running()
def handler(message, wparam):
    if message == win.WM_CLOSE:
        win.user32.DestroyWindow(overlay.hwnd)
        return True
    return False
overlay = win.Overlay(handler)
print("ready", flush=True)
win.run_messages()
"""


def test_second_start_replaces_the_first(monkeypatch):
    """用測試專用的名字，不會動到正在用的浮窗。"""
    monkeypatch.setattr(win, "MUTEX", "temple-overlay-test")
    monkeypatch.setattr(win, "CLASS", "TempleOverlayTest")
    old = subprocess.Popen([sys.executable, "-X", "utf8", "-c", OLD_ONE], stdout=subprocess.PIPE, text=True, cwd=FIXTURES.parents[1])
    try:
        assert old.stdout.readline().strip() == "ready"
        assert win.take_over(8)
        assert old.wait(5) == 0
    finally:
        old.kill()


def pump(until, limit):
    """跑視窗訊息直到條件成立。"""
    import ctypes
    from ctypes import wintypes
    message, end = wintypes.MSG(), time.monotonic() + limit
    while time.monotonic() < end and not until():
        while win.user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 1):
            win.user32.DispatchMessageW(ctypes.byref(message))
        time.sleep(0.01)
    return until()


def png(source):
    out = io.BytesIO()
    source.convert("RGB").save(out, "PNG", compress_level=1)
    return out.getvalue()


def test_route_becomes_a_small_map_when_the_console_closes(monkeypatch):
    """地圖開著：大路線。按 Esc：馬上換成小地圖，不多讀畫面。地圖關著按 F6：小地圖收起、打開。"""
    console, world = png(Image.open(FIXTURES / "half-cleared.webp")), png(Image.new("RGB", (1909, 1055), (30, 26, 24)))
    monkeypatch.setattr(win, "CLASS", "TempleOverlayMini")
    now, rect, escape, grabs = [console], [(-6000, -6000, 1909, 1055)], [False], []
    monkeypatch.setattr(win, "game_rect", lambda: rect[0])
    monkeypatch.setattr(win, "grab", lambda r: grabs.append(r) or now[0])
    monkeypatch.setattr(win, "escape_pressed", lambda: escape.pop() if escape else False)
    monkeypatch.setattr(app_module.App, "make_tray", lambda self: Mock())
    monkeypatch.setattr(app_module, "load_settings", lambda: {**load_settings(), "hotkey": "Ctrl+Alt+Shift+F12"})
    app = app_module.App()
    shows = []
    show = app.overlay.show
    monkeypatch.setattr(app.overlay, "show", lambda image, x, y: shows.append((image.size, x, y)) or show(image, x, y))

    def press():
        win.user32.PostMessageW(app.overlay.hwnd, win.WM_HOTKEY, app_module.HOTKEY_ID, 0)
        count = len(grabs) + 1
        assert pump(lambda: len(grabs) == count and not app.busy, 15)

    try:
        assert pump(lambda: app.greeted, 3)
        press()
        assert app.mode == "route" and shows[-1][0] == (1909, 1055)
        pump(lambda: False, 0.4)
        assert app.mode == "route"  # 沒按 Esc 就一直留著
        now[0] = world
        escape.append(True)
        assert pump(lambda: app.mode == "mini", 2) and app.overlay.visible and len(grabs) == 1
        (width, height), x, y = shows[-1]
        assert 200 < width <= 330 and height < 420 and (x, y) == (-6000 + 8, -6000 + 98)
        last = app.last
        press()
        assert app.mode == "" and not app.overlay.visible  # 收起
        press()
        assert app.mode == "mini" and app.overlay.visible  # 打開
        assert app.last is last and app.read[0]["reason"] == "route"  # 開關小地圖不算讀失敗
        there, rect[0] = rect[0], None
        assert pump(lambda: not app.overlay.visible, 2)
        rect[0] = there
        assert pump(lambda: app.mode == "mini" and app.overlay.visible, 2)  # 切回遊戲還在
        now[0] = console
        press()
        assert app.mode == "route"  # 地圖打開再按：回到大路線
        now[0] = world  # 不是用 Esc 關的：按一次就換成小地圖
        press()
        assert app.mode == "mini"
        now[0] = png(Image.open(FIXTURES / "board.webp"))  # 下一趟開始放卡：舊路線不留
        press()
        assert app.mode == "" and app.shown and not app.has_route()
    finally:
        app.quit()


def test_one_key_press_reads_screen_once(monkeypatch):
    """每按一次只截一張圖。盤面沒變：關閉；盤面變了：更新，不用按兩次。視窗放在螢幕外，不影響正在用的畫面。"""
    grabs = []
    shot = io.BytesIO()
    Image.open(FIXTURES / "board.webp").save(shot, "PNG", compress_level=1)
    other = io.BytesIO()
    Image.open(FIXTURES / "console-lit.webp").save(other, "PNG", compress_level=1)
    shot_now = [shot.getvalue()]
    rect = [(-6000, -6000, 1920, 1080)]
    monkeypatch.setattr(win, "game_rect", lambda: rect[0])
    monkeypatch.setattr(win, "grab", lambda r: grabs.append(r) or shot_now[0])
    monkeypatch.setattr(app_module.App, "make_tray", lambda self: Mock())
    monkeypatch.setattr(app_module, "load_settings", lambda: {**load_settings(), "hotkey": "Ctrl+Alt+Shift+F11"})  # F6 可能正被使用中的浮窗佔住
    app = app_module.App()
    try:
        assert pump(lambda: app.greeted, 3)
        assert app.hotkey_on, "熱鍵註冊失敗"
        press = lambda: win.user32.PostMessageW(app.overlay.hwnd, win.WM_HOTKEY, app_module.HOTKEY_ID, 0)
        press()
        assert pump(lambda: app.shown, 15)
        assert app.overlay.visible and len(grabs) == 1
        pump(lambda: False, 1)
        assert len(grabs) == 1, "沒按鍵卻又讀了畫面"
        press()  # 盤面沒變：關閉
        assert pump(lambda: len(grabs) == 2 and not app.busy and not app.overlay.visible, 15)
        press()
        assert pump(lambda: app.shown, 15) and len(grabs) == 3
        seen, shot_now[0] = app.seen, other.getvalue()  # 放了卡，盤面變了：更新
        press()
        assert pump(lambda: len(grabs) == 4 and app.shown, 15) and app.overlay.visible and app.seen != seen
        press()
        press()  # 連按兩下：一定關閉
        assert pump(lambda: len(grabs) == 5 and not app.busy, 15)
        assert not app.overlay.visible
        press()
        assert pump(lambda: app.shown, 15)
        rect[0] = None  # 切到別的視窗：浮窗收起、熱鍵還回去
        assert pump(lambda: not app.overlay.visible and not app.hotkey_on, 2)
    finally:
        app.quit()
