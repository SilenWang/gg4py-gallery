"""`pixi run build:site`：esbuild 打包 TS/CSS，复制 HTML 与字体到 `dist/`。

产物（全部相对 dist/）：

    index.html
    guide.html         # 指南页（设计理念 / 安装 / MCP），不请求图库数据
    assets/app.js      # 图库页 bundle（含 worker 客户端，不含 CodeMirror/Pyodide）
    assets/guide.js    # guide 页 bundle（i18n + 标签页 + 复制 + 目录高亮）
    assets/editor.js   # CodeMirror 6，按需 import（点「编辑」才下载）
    assets/worker.js   # Pyodide worker（module worker，从 web/worker.js 复制）
    assets/app.css     # tokens + 原型 CSS + 生产增量
    assets/fonts/*.woff2
    mcp-docs/          # /mcp-docs 静态说明页（SIL-1394，从 web/mcp-docs/ 原样复制）
    data/              # 由 build:data 产出，这里不碰
    runtime/           # 由 build:runtime 产出，这里不碰

`/assets/*` 是 7 天强缓存，文件名又没有内容哈希：如果 `index.html` 原样引用
`assets/app.js`，浏览器会拿旧 bundle 配新 HTML，新控件全部没有处理器（SIL-1188）。
所以构建期算出全部资产的 sha256，把 `?v=<12 位>` 写进 `index.html` 的每个
`assets/*` 引用，`app.css` 里的字体 URL 同样带上；入口 bundle 的 `?v=` 再由
`src/site/asset.ts` 传给按需加载的 `editor.js` / `worker.js`。URL 一变，旧缓存
就不命中，下一次打开页面必然拿到同一个版本的整套资产。
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import og_image  # noqa: E402
import seo  # noqa: E402

DIST = ROOT / "dist"
WEB = ROOT / "web"
SITE = ROOT / "src" / "site"

#: `index.html` 里的站点资产引用（href/src 都是相对 `assets/` 的写法）。
HTML_ASSET = re.compile(r"(?P<path>assets/[A-Za-z0-9._/-]+\.(?:js|css|woff2))")
#: `app.css` 里的自托管字体；esbuild 会把原样的 `url("fonts/…")` 留在产物里。
CSS_FONT = re.compile(r"url\((?P<q>[\"']?)(?P<path>fonts/[A-Za-z0-9._-]+\.woff2)(?P=q)\)")


def run(*args: str) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def asset_version(paths: list[Path]) -> str:
    """全部资产内容 + 文件名的摘要；任一资产变了版本就变。"""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def stamp_html(html: str, version: str) -> str:
    return HTML_ASSET.sub(lambda match: f"{match.group('path')}?v={version}", html)


def stamp_css(css: str, version: str) -> str:
    return CSS_FONT.sub(
        lambda match: f"url({match.group('q')}{match.group('path')}?v={version}{match.group('q')})",
        css,
    )


def main() -> int:
    assets = DIST / "assets"
    fonts = assets / "fonts"
    fonts.mkdir(parents=True, exist_ok=True)

    # 静态托管的响应头配置（COOP/COEP、缓存）：与 dist/ 一起发布，任意支持
    # `_headers` 的托管（Cloudflare Pages / Netlify）直接生效。
    shutil.copyfile(WEB / "_headers", DIST / "_headers")
    # SIL-1394：/mcp-docs 静态说明页（端点介绍、客户端配置、本地 dev:mcp 用法）。
    # 原样复制、不做资产打桩（页面不引用 assets/*，`?v=` 口径不涉及）；/mcp 路径
    # 本身由根目录 functions/mcp.ts 接管，两者互不占用。
    mcp_docs = WEB / "mcp-docs"
    if mcp_docs.is_dir():
        shutil.copytree(mcp_docs, DIST / "mcp-docs", dirs_exist_ok=True)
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
    # SIL-1460：guide 页独立入口，不把详情弹窗 / 渲染器 / 图库数据带进来。
    run(
        "esbuild",
        str(SITE / "guide.ts"),
        "--bundle",
        "--format=esm",
        "--target=chrome120",
        "--minify",
        f"--outfile={assets / 'guide.js'}",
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

    # 版本号取打包后的字节：内容变了 URL 就变，7 天强缓存不会把老客户端钉住。
    version = asset_version(
        [
            assets / "app.js",
            assets / "guide.js",
            assets / "editor.js",
            assets / "worker.js",
            assets / "app.css",
            *sorted(fonts.glob("*.woff2")),
        ]
    )
    css_path = assets / "app.css"
    css_path.write_text(stamp_css(css_path.read_text(encoding="utf-8"), version), encoding="utf-8")

    # SIL-1472：SEO / GEO。JSON-LD 注入 HTML 占位符，静态爬虫资产写进 dist/；
    # 计数与版本从构建产物读取，不写死。
    meta = seo.load_meta()
    json_ld = {
        "index.html": seo.index_json_ld(meta),
        "guide.html": seo.guide_json_ld(meta),
    }
    for page in ("index.html", "guide.html"):
        html = stamp_html((WEB / page).read_text(encoding="utf-8"), version)
        placeholder = "<!-- seo:jsonld -->"
        if placeholder not in html:
            print(f"{page} 缺少 {placeholder} 占位符", file=sys.stderr)
            return 1
        html = html.replace(
            placeholder,
            f'<script type="application/ld+json">{json_ld[page]}</script>',
            1,
        )
        (DIST / page).write_text(html, encoding="utf-8")

    seo.generate(meta)
    og_image.main(meta)

    js = (assets / "app.js").stat().st_size
    guide = (assets / "guide.js").stat().st_size
    editor = (assets / "editor.js").stat().st_size
    css = (assets / "app.css").stat().st_size
    font_bytes = sum(item.stat().st_size for item in fonts.glob("*.woff2"))
    print(
        f"site: v{version} · app.js {js / 1024:.1f} KB · guide.js {guide / 1024:.1f} KB · "
        f"editor.js {editor / 1024:.1f} KB · "
        f"app.css {css / 1024:.1f} KB · fonts {font_bytes / 1024:.1f} KB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
