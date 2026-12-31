"""關掉神廟地圖之後，放在畫面左邊的小地圖：只有房間格、路線和你上次站的位置。"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from .engine import VENDOR

FINE = 3  # 先畫大再縮小，線條才平滑
ENTRANCE, GATE = 76, 81  # 入口的路徑、它外面的圓圈
GOLD, BLUE, DARK = (255, 212, 125, 255), (151, 208, 255, 255), (43, 33, 20, 255)


def _spot(i: int) -> tuple[int, int]:
    """跟遊戲地圖同方向：第幾格 → 菱形座標。"""
    column, row = (4, 9) if i == GATE else (i % 9, i // 9)
    return column - row, column + row


def draw(result: dict, width: int, note: str) -> Image.Image:
    board = {int(i): name for i, name in result["board"].items()}
    art = {int(i): name for i, name in result.get("art", {}).items()}
    legs, done, player = [list(leg) for leg in result.get("legs", [])], set(result.get("cleared", [])), result.get("player")
    tiles = {*board, *(i for leg in legs for i in leg)}
    if legs and legs[0][0] == ENTRANCE and player != ENTRANCE:
        legs[0].insert(0, GATE)
    spots = [_spot(i) for i in {*tiles, *(leg[0] for leg in legs)}]
    left, right = min(x for x, _ in spots), max(x for x, _ in spots)
    top, bottom = min(y for _, y in spots), max(y for _, y in spots)
    dx = min(width * FINE / (right - left + 2.4), 34 * FINE * width / 330)  # 房間少的時候也不要放得太大
    dy = dx * 0.857
    image = Image.new("RGBA", (round(dx * (right - left + 2.4)), round(dy * (bottom - top + 3.9))), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)

    def at(i: int) -> tuple[float, float]:
        x, y = _spot(i)
        return (x - left + 1.2) * dx, (y - top + 1.7) * dy

    def diamond(i: int) -> list[tuple[float, float]]:
        x, y = at(i)
        return [(x, y - dy * 0.95), (x + dx * 0.95, y), (x, y + dy * 0.95), (x - dx * 0.95, y)]

    thin = max(1, round(dx * 0.035))
    for i in sorted(tiles):
        road = board.get(i, "").startswith("path")
        pen.polygon(diamond(i), fill=(62, 51, 36, 215) if road else (28, 26, 24, 200) if i in done else (40, 35, 29, 230))
        if not road:
            pen.line([*diamond(i), diamond(i)[0]], fill=(74, 69, 62, 255) if i in done else (138, 113, 70, 255), width=thin)
    for i, name in art.items():
        if i not in tiles:
            continue
        with Image.open(VENDOR / "assets" / f"{name}.webp") as file:
            icon = file.convert("RGBA")
        icon.thumbnail((round(dx * 1.12), round(dx * 1.12)), Image.Resampling.LANCZOS)
        if i in done:
            icon = Image.merge("RGBA", (*[icon.convert("L")] * 3, icon.getchannel("A").point(lambda v: v * 2 // 5)))
        x, y = at(i)
        image.alpha_composite(icon, (round(x - icon.width / 2), round(y - icon.height / 2)))
    color = GOLD if result.get("must") else BLUE
    for thick, fill in ((dx * 0.3, (20, 14, 5, 225)), (dx * 0.15, color)):
        for leg in legs:
            if len(leg) > 1:
                pen.line([at(i) for i in leg], fill=fill, width=round(thick), joint="curve")
    if player is not None:
        x, y = at(player)
        r = dx * 0.24
        pen.ellipse((x - r, y - r, x + r, y + r), fill=(134, 235, 150, 255), outline=(10, 40, 15, 255), width=round(dx * 0.07))
    font = ImageFont.truetype("segoeuib.ttf", round(dx * 0.5))
    for n, leg in enumerate(legs, 1):
        x, y = at(leg[-1])
        y -= dy * 0.62
        r = dx * 0.37
        pen.ellipse((x - r, y - r, x + r, y + r), fill=color, outline=DARK, width=thin)
        pen.text((x, y), str(n), DARK, font, anchor="mm")
    image = image.resize((round(image.width / FINE), round(image.height / FINE)), Image.Resampling.LANCZOS)
    size = width / 330
    ImageDraw.Draw(image).text((image.width / 2, image.height - 11 * size), note, (230, 219, 200, 255), ImageFont.truetype("msjhbd.ttc", round(13 * size)),
                               anchor="mm", stroke_width=max(1, round(2 * size)), stroke_fill=(10, 8, 6, 255))
    return image
