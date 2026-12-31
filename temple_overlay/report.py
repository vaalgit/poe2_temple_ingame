"""回報問題：把版本、環境和最後一次讀到的盤面寫好，玩家在 GitHub 頁面按送出就好。

這裡只準備內容。不會自己送出，也不含帳號、角色名稱或 Windows 使用者名稱。
"""
from __future__ import annotations

import logging
import platform
import re
from pathlib import Path
from urllib.parse import quote

ISSUES = "https://github.com/vaalgit/poe2_temple_ingame/issues/new"
# 沒登入的人會先被帶去登入頁，網址太長的話登入後內容會不見
LONGEST = 3000


class LastError(logging.Handler):
    """記住最近一次的錯誤。"""
    text = ""

    def emit(self, record: logging.LogRecord) -> None:
        self.text = record.getMessage()


def clean(text: str) -> str:
    """路徑裡的 Windows 使用者名稱換成 ***。"""
    return re.sub(r"(?i)([\\/]+Users[\\/]+)[^\\/\"'\r\n]+", r"\1***", text)


def edge_version(edge: str) -> str:
    found = [p.name for p in Path(edge).parent.iterdir() if re.fullmatch(r"[\d.]+", p.name)]
    return max(found, key=lambda v: [int(n) for n in v.split(".") if n], default="?")


def _short(value) -> str:
    """盤面寫成 13:architect1,25:generator1，比 JSON 短很多。"""
    if isinstance(value, dict):
        return ",".join(f"{k}:{round(v) if isinstance(v, float) else v}" for k, v in value.items())
    if isinstance(value, list):
        return " ".join(f"({_short(v)})" if isinstance(v, (dict, list)) else str(v) for v in value)
    return str(value)


def write(version: str, facts: dict, result: dict | None, error: str) -> tuple[str, str]:
    """回傳 (標題, 內容)。"""
    if result is None:
        title = "啟動失敗" if error else "還沒讀過盤面"
    elif result.get("ok"):
        title = "建議或辨識不對"
    else:
        title = result.get("title") or "解算時出錯"
    lines = [f"- {name}：{value}" for name, value in {"版本": version, "Windows": platform.platform(), **facts}.items()]
    if result:
        lines += ["", "```", *(f"{k} {_short(v)}" for k, v in result.items() if v not in (None, "", [], {}) and k not in ("runs", "fit", "legs", "art")), "```"]
    if error:
        lines += ["", "```", *clean(error).strip().splitlines()[-8:], "```"]
    return f"[回報] {title}（{version}）", clean("\n".join(lines))


def link(title: str, body: str, longest: int = LONGEST) -> str:
    """填好內容的 GitHub 頁面。太長就從後面截掉。"""
    def url(text: str) -> str:
        return f"{ISSUES}?title={quote(title)}&body={quote(text, safe=':,()')}"

    if len(url(body)) <= longest:
        return url(body)
    low, high = 0, len(body)
    while low < high:
        middle = (low + high + 1) // 2
        low, high = (middle, high) if len(url(body[:middle] + "…\n```")) <= longest else (low, middle - 1)
    return url(body[:low] + "…\n```")
