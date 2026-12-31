"""神廟浮窗的 App 視窗。獨立一個程式：關掉就把記憶體還回去，浮窗本體繼續在右下角執行。"""
from __future__ import annotations

import ctypes
import sys
import threading

from . import win
from .engine import WEB


class Buttons:
    """標題列是自己畫的，縮小和關閉由網頁呼叫。"""

    def __init__(self) -> None:
        self._window = None

    def minimize(self) -> None:
        self._window.minimize()

    def close(self) -> None:
        self._window.destroy()


def set_look() -> None:
    """沒有 Windows 外框的視窗：圓角、細邊線（Windows 11），工作列也能縮小。"""
    hwnd = win.find_window(None, win.PANEL_TITLE)
    if not hwnd:
        return
    dwm = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute
    dwm.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
    for which, value in ((33, 2), (34, 0x2C363F)):  # 圓角；邊線顏色 #3f362c
        dwm(hwnd, which, ctypes.byref(ctypes.c_uint(value)), 4)
    get, put = win.user32.GetWindowLongW, win.user32.SetWindowLongW
    get.argtypes, put.argtypes = [ctypes.c_void_p, ctypes.c_int], [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]
    put(hwnd, -16, get(hwnd, -16) | 0x000A0000)  # WS_SYSMENU | WS_MINIMIZEBOX


def set_icon() -> None:
    hwnd = win.find_window(None, win.PANEL_TITLE)
    load = win.user32.LoadImageW
    load.restype, load.argtypes = ctypes.c_void_p, [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    for which, size in ((0, 16), (1, 32)):
        icon = load(None, str(WEB / "icon.ico"), 1, size, size, 0x10)
        if hwnd and icon:
            win.user32.PostMessageW(hwnd, 0x0080, which, icon)  # WM_SETICON


def close_with(pid: int, window) -> None:
    """浮窗本體結束（或當掉）時，這個視窗也跟著關。"""
    process = ctypes.WinDLL("kernel32").OpenProcess
    process.restype, process.argtypes = ctypes.c_void_p, [ctypes.c_uint, ctypes.c_int, ctypes.c_uint]
    handle = process(0x00100000, 0, pid)  # SYNCHRONIZE
    if handle:
        ctypes.WinDLL("kernel32").WaitForSingleObject(ctypes.c_void_p(handle), ctypes.c_uint(0xFFFFFFFF))
    window.destroy()


def main() -> None:
    import webview

    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p("temple-overlay.panel"))
    buttons = Buttons()
    window = webview.create_window(win.PANEL_TITLE, f"http://127.0.0.1:{int(sys.argv[1])}/panel.html", js_api=buttons, width=440, height=680,
                                   resizable=False, frameless=True, easy_drag=False, background_color="#141210", hidden="--hidden" in sys.argv)
    buttons._window = window
    window.events.shown += set_icon
    window.events.shown += set_look
    webview.start(lambda: threading.Thread(target=close_with, args=(int(sys.argv[2]), window), daemon=True).start(), gui="edgechromium")


if __name__ == "__main__":
    main()
