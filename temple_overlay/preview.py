"""不開遊戲也能試：python -m temple_overlay.preview 截圖.png 輸出.png"""
from __future__ import annotations

import io
import json
import sys
import time

from PIL import Image

from .engine import Engine, load_settings


def compose(engine: Engine, source: Image.Image) -> tuple[dict, Image.Image]:
    buffer = io.BytesIO()
    source.convert("RGB").save(buffer, "PNG", compress_level=1)
    result, picture = engine.solve(buffer.getvalue(), *source.size)
    layer = Image.open(io.BytesIO(picture)).convert("RGBA")
    return result, Image.alpha_composite(source.convert("RGBA"), layer).convert("RGB")


if __name__ == "__main__":
    engine = Engine(load_settings())
    try:
        for src, out in zip(sys.argv[1::2], sys.argv[2::2]):
            begin = time.monotonic()
            result, image = compose(engine, Image.open(src))
            image.save(out)
            print(f"{time.monotonic() - begin:.2f}s", src, json.dumps(result, ensure_ascii=False))
    finally:
        engine.close()
