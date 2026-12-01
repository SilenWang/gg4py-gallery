"""`pixi run build:site`：esbuild 打包 TS/CSS，复制 HTML 与字体到 `dist/`。

产物（全部相对 dist/）：

    index.html
    assets/app.js      # 图库页 bundle（含 worker 客户端，不含 CodeMirror/Pyodide）
    assets/editor.js   # CodeMirror 6，按需 import（点「编辑」才下载）
    assets/worker.js   # Pyodide worker（module worker，从 web/worker.js 复制）
    assets/app.css     # tokens + 原型 CSS + 生产增量
    assets/fonts/*.woff2
    data/              # 由 build:data 产出，这里不碰
    runtime/           # 由 build:runtime 产出，这里不碰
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
    # 静态托管的响应头配置（COOP/COEP、缓存）：与 dist/ 一起发布，任意支持
    # `_headers` 的托管（Cloudflare Pages / Netlify）直接生效。
    shutil.copyfile(WEB / "_headers", DIST / "_headers")
    # worker 由浏览器按 `new URL("./worker.js", import.meta.url)` 直接加载：
    # 它是 module worker，esbuild 不打包它（否则 `import.meta.url` 与
    # `new Worker(...)` 的语义会被改写）。
    shutil.copyfile(WEB / "worker.js", assets / "worker.js")
    for font in sorted((WEB / "fonts").glob("*.woff2")):
        shutil.copyfile(font, fonts / font.name)
    # 构建期生成的 CJK 子集（build:fonts → .cache/fonts/）；入 dist 后就叫
    # `fonts/noto-sans-cjk-sc-subset.woff2`，与 cjk.generated.css 的 URL 对应。
    generated_fonts = ROOT / ".cache" / "fonts"
    generated = sorted(generated_fonts.glob("*.woff2"))
    if not generated:
        print("缺少 CJK 子集：先跑 `pixi run build:fonts`", file=sys.stderr)
        return 1
    for font in generated:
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
    # 编辑器是独立入口：图库页只在点「编辑」时 import() 它（技术方案 §5 边界规则 3）。
    run(
        "esbuild",
        str(SITE / "editor" / "index.ts"),
        "--bundle",
        "--format=esm",
        "--target=chrome120",
        "--minify",
        f"--outfile={assets / 'editor.js'}",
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
    editor = (assets / "editor.js").stat().st_size
    css = (assets / "app.css").stat().st_size
    font_bytes = sum(item.stat().st_size for item in fonts.glob("*.woff2"))
    print(
        f"site: app.js {js / 1024:.1f} KB · editor.js {editor / 1024:.1f} KB · "
        f"app.css {css / 1024:.1f} KB · fonts {font_bytes / 1024:.1f} KB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
