"""安裝版的自動更新：到 GitHub 看有沒有新版，下載安裝檔並核對，再交給安裝檔換版。

只讀公開的發布頁，不送出任何個人資料。
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
import urllib.request
from pathlib import Path

LATEST = "https://api.github.com/repos/vaalgit/poe2_temple_ingame/releases/latest"
ASSET = "temple-overlay-setup.exe"
HEADERS = {"User-Agent": "temple-overlay", "Accept": "application/vnd.github+json"}


def number(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", version))


def newest(current: str) -> dict | None:
    """有比 current 新的版本才回傳 {version, notes, url, sha256}。"""
    with urllib.request.urlopen(urllib.request.Request(LATEST, headers=HEADERS), timeout=15) as answer:
        release = json.load(answer)
    version = release["tag_name"].lstrip("v")
    if number(version) <= number(current):
        return None
    asset = next(a for a in release["assets"] if a["name"] == ASSET)
    kind, _, digest = (asset.get("digest") or "").partition(":")
    if kind != "sha256" or not digest:
        raise ValueError("發布頁沒有附檔案的 SHA-256")
    notes = [line[2:].strip() for line in (release.get("body") or "").splitlines() if line.startswith("- ")]
    return {"version": version, "notes": notes, "url": asset["browser_download_url"], "sha256": digest}


def download(release: dict, prefix: str) -> Path:
    """下載安裝檔。內容跟 GitHub 記錄的 SHA-256 不一樣就不用。"""
    folder = Path(tempfile.mkdtemp(prefix=prefix + "update-"))
    file, check = folder / ASSET, hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(release["url"], headers={"User-Agent": HEADERS["User-Agent"]}), timeout=30) as answer, file.open("wb") as out:
        while part := answer.read(1 << 18):
            check.update(part)
            out.write(part)
    if check.hexdigest() != release["sha256"]:
        file.unlink()
        raise ValueError("下載的檔案不完整，再按一次更新")
    return file
