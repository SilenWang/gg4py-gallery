"""生成分享图 `dist/assets/og/og-cover.png`（1200×630）。

Open Graph / Twitter Card 的预览图必须是位图；这里用 Pillow 直接画一张品牌封面，
不引入设计源文件，构建期可重复生成（同一输入 → 同一字节，没有随机数）。
字体取 pixi 环境里的 Noto Sans CJK SC / DejaVu Sans Bold（两者都随
`font-ttf-noto-cjk` / `font-ttf-dejavu` 进环境，不读系统字体）。
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
TARGET = DIST / "assets" / "og" / "og-cover.png"

WIDTH, HEIGHT = 1200, 630
INK = (23, 26, 33)
MUTED = (91, 99, 112)
ACCENT = (26, 115, 232)
GRID = (226, 230, 236)
SURFACE = (248, 249, 251)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(Path(sys.prefix) / "fonts" / name), size)


def draw_brand(draw: ImageDraw.ImageDraw, x: int, y: int) -> None:
    draw.line([(x, y), (x, y + 46)], fill=INK, width=3)
    draw.line([(x, y + 46), (x + 58, y + 46)], fill=INK, width=3)
    for cx, cy in ((x + 18, y + 30), (x + 34, y + 16), (x + 50, y + 31)):
        draw.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=ACCENT)


def draw_chart(draw: ImageDraw.ImageDraw) -> None:
    left, top, right, bottom = 740, 150, 1100, 468
    draw.rounded_rectangle(
        (left - 32, top - 28, right + 26, bottom + 30),
        radius=28,
        fill=SURFACE,
        outline=GRID,
        width=2,
    )
    for step in range(4):
        y = top + int((bottom - top) * step / 3)
        draw.line([(left, y), (right, y)], fill=GRID, width=2)
    draw.line([(left, top), (left, bottom)], fill=(160, 168, 180), width=3)
    draw.line([(left, bottom), (right, bottom)], fill=(160, 168, 180), width=3)
    points = [
        (left + 26, bottom - 56),
        (left + 74, bottom - 118),
        (left + 126, bottom - 96),
        (left + 178, bottom - 184),
        (left + 232, bottom - 152),
        (left + 288, bottom - 246),
        (left + 334, bottom - 280),
    ]
    draw.line(points, fill=(26, 115, 232), width=4, joint="curve")
    for cx, cy in points:
        draw.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=(255, 255, 255))
        draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=ACCENT)


def main(meta: dict | None = None) -> int:
    if meta is None:
        meta = {"case_count": 269}
    image = Image.new("RGB", (WIDTH, HEIGHT), (255, 255, 255))
    draw = ImageDraw.Draw(image)
    title_font = font("DejaVuSans-Bold.ttf", 104)
    lead_font = font("NotoSansCJKsc-VF.ttf", 32)
    note_font = font("NotoSansCJKsc-VF.ttf", 22)
    foot_font = font("DejaVuSans-Bold.ttf", 24)

    draw.rectangle((0, 0, WIDTH, 8), fill=ACCENT)
    draw_brand(draw, 80, 74)
    draw.text((80, 150), "gg4py", font=title_font, fill=INK)
    draw.text((84, 288), "Python 版 ggplot2 · 图形语法重实现", font=lead_font, fill=INK)
    draw.text(
        (84, 346),
        f"ggplot2 4.0.3 grammar · {meta['case_count']} runnable charts",
        font=note_font,
        fill=MUTED,
    )
    draw.text(
        (84, 384),
        "自有 IR · DOM SVG 渲染 · 核心只依赖 numpy",
        font=note_font,
        fill=MUTED,
    )
    draw.line((84, 470, 616, 470), fill=GRID, width=2)
    draw.text((84, 500), "gg4py.link", font=foot_font, fill=ACCENT)
    draw.text((258, 502), "·  点开即可改代码，在浏览器里重新出图", font=note_font, fill=MUTED)

    draw_chart(draw)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    image.save(TARGET, format="PNG", optimize=True)
    print(f"og: {TARGET.relative_to(ROOT)} · {WIDTH}×{HEIGHT} · {TARGET.stat().st_size} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
