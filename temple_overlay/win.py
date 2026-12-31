"""Windows 視窗部分：找遊戲視窗、截圖、熱鍵、可穿透點擊的透明浮窗。

只接收熱鍵和截圖，不送出任何按鍵或點擊，也不讀遊戲的記憶體或檔案。
"""
from __future__ import annotations

import ctypes
import io
import os
import time
from ctypes import wintypes

import mss
from PIL import Image

GAME_TITLE = "Path of Exile 2"
WM_DESTROY, WM_CLOSE, WM_TIMER, WM_HOTKEY, WM_APP = 0x0002, 0x0010, 0x0113, 0x0312, 0x8000
WM_SHOW_PANEL, WM_REBIND = WM_APP + 1, WM_APP + 2

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
TEST = os.environ.get("TEMPLE_OVERLAY_TEST", "")  # 測試時用另一組名字，不會動到正在用的浮窗，也不看遊戲
MUTEX, CLASS = "temple-overlay-single-instance" + TEST, "TempleOverlay" + TEST
PANEL_TITLE = "神廟浮窗 App" + TEST

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASS(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("x", wintypes.LONG), ("y", wintypes.LONG),
                ("used", wintypes.DWORD), ("important", wintypes.DWORD)]


def _declare() -> None:
    H, P = wintypes.HANDLE, ctypes.c_void_p
    for dll, name, res, args in (
        (user32, "DefWindowProcW", LRESULT, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
        (user32, "CreateWindowExW", wintypes.HWND, [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, H, H, H, P]),
        (user32, "GetForegroundWindow", wintypes.HWND, []),
        (user32, "FindWindowW", wintypes.HWND, [wintypes.LPCWSTR, wintypes.LPCWSTR]),
        (user32, "SetForegroundWindow", wintypes.BOOL, [wintypes.HWND]),
        (user32, "SendMessageTimeoutW", LRESULT, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                                  wintypes.UINT, wintypes.UINT, P]),
        (kernel32, "CloseHandle", wintypes.BOOL, [H]),
        (user32, "GetAsyncKeyState", ctypes.c_short, [ctypes.c_int]),
        (user32, "KillTimer", wintypes.BOOL, [wintypes.HWND, ctypes.c_size_t]),
        (kernel32, "GlobalAlloc", H, [wintypes.UINT, ctypes.c_size_t]),
        (kernel32, "GlobalLock", P, [H]),
        (kernel32, "GlobalUnlock", wintypes.BOOL, [H]),
        (user32, "OpenClipboard", wintypes.BOOL, [wintypes.HWND]),
        (user32, "SetClipboardData", H, [wintypes.UINT, H]),
        (user32, "GetWindowTextW", ctypes.c_int, [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]),
        (user32, "GetClientRect", wintypes.BOOL, [wintypes.HWND, P]),
        (user32, "ClientToScreen", wintypes.BOOL, [wintypes.HWND, P]),
        (user32, "ShowWindow", wintypes.BOOL, [wintypes.HWND, ctypes.c_int]),
        (user32, "SetWindowPos", wintypes.BOOL, [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                                 ctypes.c_int, ctypes.c_int, wintypes.UINT]),
        (user32, "PostMessageW", wintypes.BOOL, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
        (user32, "RegisterHotKey", wintypes.BOOL, [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]),
        (user32, "UnregisterHotKey", wintypes.BOOL, [wintypes.HWND, ctypes.c_int]),
        (user32, "SetTimer", ctypes.c_size_t, [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, P]),
        (user32, "GetDC", H, [wintypes.HWND]),
        (user32, "ReleaseDC", ctypes.c_int, [wintypes.HWND, H]),
        (user32, "UpdateLayeredWindow", wintypes.BOOL, [wintypes.HWND, H, P, P, H, P, wintypes.DWORD, P, wintypes.DWORD]),
        (user32, "DestroyWindow", wintypes.BOOL, [wintypes.HWND]),
        (gdi32, "CreateCompatibleDC", H, [H]),
        (gdi32, "CreateDIBSection", H, [H, P, wintypes.UINT, P, H, wintypes.DWORD]),
        (gdi32, "SelectObject", H, [H, H]),
        (gdi32, "DeleteObject", wintypes.BOOL, [H]),
        (gdi32, "DeleteDC", wintypes.BOOL, [H]),
        (kernel32, "GetModuleHandleW", H, [wintypes.LPCWSTR]),
        (kernel32, "CreateMutexW", H, [P, wintypes.BOOL, wintypes.LPCWSTR]),
    ):
        fn = getattr(dll, name)
        fn.restype, fn.argtypes = res, args


_declare()


def program_name() -> str:
    """真正在執行的程式檔名：python.exe 會帶黑色視窗，pythonw.exe 不會。"""
    name = ctypes.create_unicode_buffer(1024)
    kernel32.GetModuleFileNameW(None, name, 1024)
    return os.path.basename(name.value).lower()


def set_dpi_aware() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except OSError:
        user32.SetProcessDPIAware()


def already_running() -> bool:
    global _mutex
    ctypes.set_last_error(0)
    _mutex = kernel32.CreateMutexW(None, False, MUTEX)
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def find_window(cls: str | None, title: str | None) -> int | None:
    return user32.FindWindowW(cls, title)


def front(hwnd: int) -> None:
    user32.ShowWindow(hwnd, 9)  # 縮小的話先還原
    user32.SetForegroundWindow(hwnd)


def ask_to_show_panel() -> bool:
    """請已經在執行的浮窗打開 App 視窗。它沒有回應就回 False。"""
    hwnd = find_window(CLASS, None)
    user32.AllowSetForegroundWindow(-1)
    answer = ctypes.c_size_t()
    done = hwnd and user32.SendMessageTimeoutW(hwnd, WM_SHOW_PANEL, 0, 0, 2, 3000, ctypes.byref(answer))
    return bool(done) and answer.value == 1


def take_over(limit: float = 12) -> bool:
    """已經有一個神廟浮窗在執行時，請它自己結束，再由這一個接手。"""
    end = time.monotonic() + limit
    asked = None
    while already_running():
        if time.monotonic() > end:
            return False
        kernel32.CloseHandle(_mutex)
        hwnd = find_window(CLASS, None)
        if hwnd and hwnd != asked:
            user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            asked = hwnd
        time.sleep(0.2)
    return True


def message_box(text: str, ask: bool = False) -> bool:
    """ask：多一個「取消」。按「確定」回 True。"""
    return user32.MessageBoxW(None, text, "神廟浮窗", 0x41 if ask else 0x40) == 1


def copy(data: str | Image.Image) -> bool:
    """文字或圖片放進剪貼簿。"""
    if isinstance(data, str):
        kind, raw = 13, data.encode("utf-16-le") + b"\0\0"  # CF_UNICODETEXT
    else:
        out = io.BytesIO()
        data.convert("RGB").save(out, "BMP")
        kind, raw = 8, out.getvalue()[14:]  # CF_DIB：去掉檔頭的 BMP
    for _ in range(20):  # 別的程式可能正在用剪貼簿
        if user32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return False
    try:
        user32.EmptyClipboard()
        memory = kernel32.GlobalAlloc(2, len(raw))
        ctypes.memmove(kernel32.GlobalLock(memory), raw, len(raw))
        kernel32.GlobalUnlock(memory)
        return bool(user32.SetClipboardData(kind, memory))
    finally:
        user32.CloseClipboard()


def game_rect() -> tuple[int, int, int, int] | None:
    """遊戲在最前面時，回傳畫面範圍 (左, 上, 寬, 高)；否則 None。"""
    if TEST:
        return None
    hwnd = user32.GetForegroundWindow()
    title = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(hwnd, title, 64)
    if title.value != GAME_TITLE:
        return None
    rect, corner = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    user32.ClientToScreen(hwnd, ctypes.byref(corner))
    return (corner.x, corner.y, rect.right, rect.bottom) if rect.right > 600 and rect.bottom > 400 else None


def escape_pressed() -> bool:
    """上次問過之後，Esc 有沒有被按過。只看這一個鍵，不會擋住遊戲收到它。"""
    return bool(user32.GetAsyncKeyState(0x1B) & 0x8001)


def wait_until_hidden() -> None:
    """等畫面真的更新完，重新截圖才不會拍到自己的浮窗。"""
    dwm = ctypes.WinDLL("dwmapi")
    for _ in range(3):
        dwm.DwmFlush()


def grab(rect: tuple[int, int, int, int]) -> bytes:
    left, top, width, height = rect
    with mss.mss() as screen:
        shot = screen.grab({"left": left, "top": top, "width": width, "height": height})
    out = io.BytesIO()
    Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX").save(out, "PNG", compress_level=1)
    return out.getvalue()


def parse_hotkey(text: str) -> tuple[int, int]:
    """'F6'、'Ctrl+Shift+T' → (修飾鍵, 按鍵代碼)。"""
    modifiers = {"alt": 1, "ctrl": 2, "shift": 4, "win": 8}
    *mods, key = [part.strip().lower() for part in text.split("+")]
    flags = 0x4000  # 按住不放只算一次
    for mod in mods:
        flags |= modifiers[mod]
    if key[:1] == "f" and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        return flags, 0x6F + int(key[1:])
    if len(key) == 1 and key.isalnum():
        return flags, ord(key.upper())
    raise ValueError(f"看不懂的熱鍵：{text}")


class Overlay:
    """全透明、滑鼠點得過去、不搶焦點的最上層視窗，內容是一張圖。"""

    def __init__(self, handler) -> None:
        self.handler = handler
        self.visible = False
        self._proc = WNDPROC(self._message)  # 要留著，不然會被回收
        instance = kernel32.GetModuleHandleW(None)
        cls = WNDCLASS(lpfnWndProc=self._proc, hInstance=instance, lpszClassName=CLASS)
        user32.RegisterClassW(ctypes.byref(cls))
        # LAYERED | TRANSPARENT | TOOLWINDOW | TOPMOST | NOACTIVATE
        style = 0x80000 | 0x20 | 0x80 | 0x8 | 0x8000000
        self.hwnd = user32.CreateWindowExW(style, CLASS, "神廟浮窗", 0x80000000, 0, 0, 1, 1, None, None, instance, None)
        if not self.hwnd:
            raise ctypes.WinError(ctypes.get_last_error())

    def _message(self, hwnd, message, wparam, lparam):
        if message == WM_DESTROY:
            user32.PostQuitMessage(0)
            return 0
        if self.handler(message, wparam):
            return 1 if message == WM_SHOW_PANEL else 0
        return user32.DefWindowProcW(hwnd, message, wparam, lparam)

    def show(self, image: Image.Image, left: int, top: int) -> None:
        width, height = image.size
        pixels = image.convert("RGBa").tobytes("raw", "BGRa")
        screen = user32.GetDC(None)
        memory = gdi32.CreateCompatibleDC(screen)
        header = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32)
        bits = ctypes.c_void_p()
        bitmap = gdi32.CreateDIBSection(memory, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
        try:
            ctypes.memmove(bits, pixels, len(pixels))
            old = gdi32.SelectObject(memory, bitmap)
            size, source, target = wintypes.SIZE(width, height), wintypes.POINT(0, 0), wintypes.POINT(left, top)
            blend = BLENDFUNCTION(0, 0, 255, 1)
            done = user32.UpdateLayeredWindow(self.hwnd, screen, ctypes.byref(target), ctypes.byref(size), memory,
                                              ctypes.byref(source), 0, ctypes.byref(blend), 2)
            error = ctypes.get_last_error()
            gdi32.SelectObject(memory, old)
            if not done:
                raise ctypes.WinError(error)
        finally:
            gdi32.DeleteObject(bitmap)
            gdi32.DeleteDC(memory)
            user32.ReleaseDC(None, screen)
        user32.ShowWindow(self.hwnd, 8)  # 顯示但不搶焦點
        user32.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
        self.visible = True

    def hide(self) -> None:
        user32.ShowWindow(self.hwnd, 0)
        self.visible = False


def run_messages() -> None:
    message = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(message))
        user32.DispatchMessageW(ctypes.byref(message))
