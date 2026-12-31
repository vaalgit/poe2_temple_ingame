"""從同一張截圖讀「遠古聖物密庫」說明框裡的傳奇名稱。用 Windows 內建的文字辨識，不連網路、不存圖。"""
from __future__ import annotations

import base64
import io
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageChops

SCRIPT = Path(__file__).with_name("ocr.ps1")
SLANT, ZOOM = 0.23, 2  # 說明框的字是斜體，要先扶正、放大才認得出來


def unique_name(png: bytes) -> str:
    """讀不到就回空字串。"""
    image = Image.open(io.BytesIO(png)).convert("RGB")
    # 說明框固定在左邊卡片的右側
    image = image.crop((round(image.width * 0.17), 0, round(image.width * 0.46), image.height))
    red, green, blue = image.split()
    light = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    light = light.resize((light.width * ZOOM, light.height * ZOOM), Image.Resampling.BICUBIC)
    extra = round(SLANT * light.height)
    light = light.transform((light.width + extra, light.height), Image.Transform.AFFINE, (1, -SLANT, 0, 0, 1, 0), Image.Resampling.BICUBIC)
    light = light.point(lambda v: 255 - min(255, max(0, (v - 40) * 2)))
    out = io.BytesIO()
    light.save(out, "PNG", compress_level=1)
    try:
        run = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT)],
                             input=base64.b64encode(out.getvalue()), capture_output=True, timeout=8, creationflags=0x08000000)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    text = re.sub(r"[ \t]", "", run.stdout.decode("utf-8", "replace"))
    found = re.search(r"傳奇物品[:：﹕]?(.+)", text)
    return found.group(1).strip() if found else ""
