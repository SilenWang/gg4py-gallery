"""`pixi run build:site`：esbuild 打包 TS/CSS，复制 HTML 与字体到 `dist/`。

产物（全部相对 dist/）：

    index.html
    assets/app.js      # 单一 ESM bundle（图库页，不含 Pyodide）
    assets/app.css     # tokens + 原型 CSS + 生产增量
    assets/fonts/*.woff2
    data/              # 由 build:data 产出，这里不碰
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
WEB = ROOT / "web"
SITE = ROOT / "src" / "site"


def run(*args: str) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def main() -> int:
    assets = DIST / "assets"
    fonts = assets / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)

    shutil.copyfile(WEB / "index.html", DIST / "index.html")
    for font in sorted((WEB / "fonts").glob("*.woff2")):
        shutil.copyfile(font, fonts / font.name)

    run(
        "esbuild",
        str(SITE / "main.ts"),
        "--bundle",
        "--format=esm",
        "--target=chrome120",
        "--minify",
        f"--outfile={assets / 'app.js'}",
        "--log-level=warning",
    )
    run(
        "esbuild",
        str(SITE / "style" / "main.css"),
        "--bundle",
        "--minify",
        f"--outfile={assets / 'app.css'}",
        # 字体由本脚本复制到 dist/assets/fonts/；不让 esbuild 去解析/改写 URL。
        "--external:fonts/*",
        "--log-level=warning",
    )

    js = (assets / "app.js").stat().st_size
    css = (assets / "app.css").stat().st_size
    font_bytes = sum(item.stat().st_size for item in fonts.glob("*.woff2"))
    print(f"site: app.js {js / 1024:.1f} KB · app.css {css / 1024:.1f} KB · fonts {font_bytes / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
