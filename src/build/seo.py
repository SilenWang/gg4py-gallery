"""SIL-1472：静态站的搜索（SEO）与 AI 问答（GEO）可发现性资产。

`build:site` 在产出 HTML 之后调用本模块，所有产物都在 `dist/`，不新增后端：

| 产物 | 用途 |
| --- | --- |
| `robots.txt` | 允许抓取；排除只读 MCP 端点与 noindex 说明页；指向 sitemap |
| `sitemap.xml` | 两个可索引页面（`/` 与 `/guide.html`） |
| `llms.txt` | 面向大模型的站点索引（llmstxt.org 约定） |
| `llms-full.txt` | 常见问题全文 + 全部图库示例清单一页读完 |
| `assets/og/og-cover.png` | Open Graph / Twitter Card 分享图（1200×630） |
| HTML 里的 JSON-LD | 首页 WebSite + SoftwareApplication；指南页 WebPage + FAQPage |

口径：
- 站点根固定为 `https://gg4py.link`（与 `web/guide.html` 的 MCP 端点、`_headers`
  的自定义域一致；`*.pages.dev` 在 `_headers` 里已经是 noindex）。
- FAQ 文案只在这里维护一份；可见正文在 `web/guide.html` / `src/site/guide-text.ts`，
  `tests/test_seo.py` 会逐条核对可见文案与 FAQPage 结构化数据一致。
- 示例清单从 `dist/data/gallery.json` 读取（`build:site` 依赖 `build:fonts` →
  `build:data`，产物一定已存在）；条数随 `docs/cases/` 变化，不写死。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"

SITE = "https://gg4py.link"
GITHUB = "https://github.com/SilenWang/gg4py"
PYPI = "https://pypi.org/project/gg4py/"
SITE_NAME = "gg4py 图库"

# 可见 FAQ 的顺序与 id 与 web/guide.html 的 `#faq` 保持一致。
FAQ_IDS = ("python-ggplot2", "quickstart", "charts", "browser", "ai", "install")


def load_meta() -> dict:
    gallery_path = DIST / "data" / "gallery.json"
    if not gallery_path.is_file():
        raise SystemExit("缺少 dist/data/gallery.json：先跑 `pixi run build:data`")
    gallery = json.loads(gallery_path.read_text(encoding="utf-8"))
    package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    return {
        "version": str(package.get("version", "0.0.0")),
        "cases": gallery.get("cases", []),
        "families": gallery.get("families", []),
        "case_count": len(gallery.get("cases", [])),
        "family_count": len(gallery.get("families", [])),
    }


def faq(meta: dict) -> list[tuple[str, str, str]]:
    """(id, 问题, 回答)：中文 FAQ，也是 FAQPage JSON-LD 的唯一来源。"""
    return [
        (
            "python-ggplot2",
            "gg4py 是 Python 版的 ggplot2 吗？和 plotnine 有什么区别？",
            "gg4py 是 ggplot2 4.0.3 图形语法的 Python 重实现，可以看作 Python 版 ggplot2 的替代品。"
            "它沿用 ggplot() + aes() + geom_*() + labs() 的图层语法，但语法核心、IR 与渲染器"
            "都是从零实现的，核心只依赖 numpy，不依赖 pandas 或任何绘图库。"
            "plotnine 是对 ggplot2 的 Python 移植封装，而 gg4py 自带自有 IR 与桌面（skia）/ "
            "浏览器（DOM SVG）两套渲染器，并按 1 pt = 1 px 与 311 份 ggplot2 上游 SVG 快照逐像素校准。",
        ),
        (
            "quickstart",
            "在 Python 里怎么用 ggplot2 风格画图？",
            "先执行 pip install 'gg4py[render]' 安装（需要 Python 3.12+），然后使用 "
            "from gg4py import aes, geom_point, ggplot, ggsave, labs。"
            "例如 ggplot(data, aes(x='wt', y='mpg')) + geom_point() + labs(title='First plot')，"
            "再用 ggsave(p, 'first-plot.png', width=6, height=4, dpi=150) 导出 PNG、SVG 或 PDF。"
            "也可以用 pixi 或 conda 从 https://prefix.dev/sylens 频道安装。",
        ),
        (
            "charts",
            "gg4py 支持哪些图表？有示例代码吗？",
            "图库收录大量可直接运行的示例，覆盖散点图、折线图、柱状图、箱线图、小提琴图、"
            "热力图、密度图、地图与统计图等数十个图形族；每个示例都附完整 Python 代码与数据，"
            "打开 https://gg4py.link/ 即可按标签筛选并查看，代码还能在浏览器里直接修改重绘。",
        ),
        (
            "browser",
            "gg4py 可以在浏览器里运行吗？需要后端吗？",
            "可以。展示站是纯静态站点，没有后端；打开图库页不会加载 Pyodide，只有点击「运行」时"
            "才按需下载 Pyodide 314 与 gg4py 运行时，在 Web Worker 中执行 ggcore.script.run_script，"
            "并用 DOM SVG 渲染结果。也可以把语法核心当普通 Python 库在本地运行。",
        ),
        (
            "ai",
            "怎么让 AI 助手获取 gg4py 的示例和用法？",
            "站点提供只读 MCP 端点 https://gg4py.link/mcp（6 个工具：get_started、get_syntax_guide、"
            "list_families、search_cases、get_case、get_drawing_guide），以及面向大模型的 "
            "https://gg4py.link/llms.txt 与 https://gg4py.link/llms-full.txt；AI 助手可以检索"
            "图库示例源码、图形族指南和语法文档，再由本地安装的 gg4py 运行。",
        ),
        (
            "install",
            "gg4py 怎么安装？",
            "三条路径任选其一：pip install 'gg4py[render]'（推荐，包含 PNG / SVG / PDF 导出）；"
            "pixi workspace channel add --prepend https://prefix.dev/sylens 后执行 pixi add gg4py；"
            "或 conda install -c https://prefix.dev/sylens -c conda-forge gg4py。"
            "环境要求 Python 3.12 及以上。",
        ),
    ]


def _json_ld(payload: dict) -> str:
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # `</script>` 不能出现在内联 JSON 里。
    return text.replace("</", "<\\/")


def index_json_ld(meta: dict) -> str:
    description = "gg4py 是 ggplot2 图形语法的 Python 重实现，核心只依赖 numpy。"
    payload: dict = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": f"{SITE}/#website",
                "url": f"{SITE}/",
                "name": SITE_NAME,
                "alternateName": "gg4py Gallery",
                "description": (
                    f"gg4py 图库：{meta['case_count']} 个可运行图表示例，"
                    f"覆盖 {meta['family_count']} 个图形族。"
                ),
                "inLanguage": ["zh-CN", "en"],
            },
            {
                "@type": "SoftwareApplication",
                "@id": f"{SITE}/#software",
                "name": "gg4py",
                "alternateName": "Python 版 ggplot2",
                "description": description,
                "applicationCategory": "DeveloperApplication",
                "operatingSystem": "Linux x86-64, Web browser",
                "programmingLanguage": "Python",
                "softwareVersion": meta["version"],
                "url": f"{SITE}/",
                "downloadUrl": PYPI,
                "codeRepository": GITHUB,
                "featureList": ["ggplot2 4.0.3 图形语法", "PNG / SVG / PDF 导出与浏览器在线重绘"],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            },
        ],
    }
    return _json_ld(payload)


def guide_json_ld(meta: dict) -> str:
    questions = [
        {
            "@type": "Question",
            "name": question,
            "acceptedAnswer": {"@type": "Answer", "text": answer},
        }
        for _, question, answer in faq(meta)
    ]
    payload = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": f"{SITE}/guide.html#webpage",
                "url": f"{SITE}/guide.html",
                "name": "gg4py 指南 — 设计理念、安装与 MCP",
                "description": (
                    "gg4py 的设计理念与使用方法：pip / pixi 安装、第一张图、MCP 只读服务与 6 个工具、"
                    "常见问题。"
                ),
                "inLanguage": "zh-CN",
                "isPartOf": {"@id": f"{SITE}/#website"},
                "about": {"@id": f"{SITE}/#software"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "图库", "item": f"{SITE}/"},
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "指南",
                        "item": f"{SITE}/guide.html",
                    },
                ],
            },
            {"@type": "FAQPage", "@id": f"{SITE}/guide.html#faq", "mainEntity": questions},
        ],
    }
    return _json_ld(payload)


def robots_txt() -> str:
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "# 只读 MCP 端点与 noindex 的说明页不参与搜索收录\n"
        "Disallow: /mcp\n"
        "Disallow: /mcp-docs/\n"
        "\n"
        f"Sitemap: {SITE}/sitemap.xml\n"
        "\n"
        "# AI / LLM 可读摘要\n"
        f"# {SITE}/llms.txt\n"
    )


def sitemap_xml() -> str:
    urls = [f"{SITE}/", f"{SITE}/guide.html"]
    rows = "".join(f"  <url><loc>{url}</loc></url>\n" for url in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{rows}"
        "</urlset>\n"
    )


def llms_txt(meta: dict) -> str:
    return (
        "# gg4py\n"
        "\n"
        "> gg4py 是 ggplot2 4.0.3 图形语法的 Python 重实现（Python 版 ggplot2 替代品）："
        "自有 IR 与桌面（skia）/ 浏览器（DOM SVG）两套渲染器，核心只依赖 numpy。"
        f"图库收录 {meta['case_count']} 个可直接运行的示例，覆盖 {meta['family_count']} 个图形族。\n"
        "\n"
        "关键事实：\n"
        "- 语言与版本：Python 3.12+，当前版本 "
        f"{meta['version']}\n"
        "- 安装：pip install 'gg4py[render]'；或 pixi / conda 频道 https://prefix.dev/sylens\n"
        "- 导出：ggsave 支持 PNG / SVG / PDF；浏览器编辑器在 Pyodide 314 中运行 gg4py\n"
        "- 与 plotnine 的区别：gg4py 从零实现语法核心、IR 与渲染器，不是 matplotlib / plotnine 的封装\n"
        f"- 代码仓库：{GITHUB}\n"
        f"- PyPI：{PYPI}\n"
        "\n"
        "## 页面\n"
        f"- [图库首页]({SITE}/)：{meta['case_count']} 个可运行示例，按标签浏览，点开可改代码重绘\n"
        f"- [设计理念、安装与 MCP 指南]({SITE}/guide.html)：为什么重实现、pip / pixi / conda 安装、"
        "第一张图、MCP 只读服务\n"
        f"- [常见问题]({SITE}/guide.html#faq)：与 plotnine 的区别、画图示例、浏览器运行、AI 接入、安装\n"
        "\n"
        "## 接口\n"
        f"- [MCP 只读端点]({SITE}/mcp)：POST JSON-RPC，6 个工具（get_started、get_syntax_guide、"
        "list_families、search_cases、get_case、get_drawing_guide）\n"
        f"- [MCP 服务说明]({SITE}/mcp-docs/)：协议形态、客户端配置与只读边界\n"
        f"- [llms-full.txt]({SITE}/llms-full.txt)：常见问题全文与全部示例清单\n"
        f"- [sitemap.xml]({SITE}/sitemap.xml)\n"
    )


def llms_full_txt(meta: dict) -> str:
    lines = [
        "# gg4py — 完整文本",
        "",
        "> gg4py 是 ggplot2 4.0.3 图形语法的 Python 重实现（Python 版 ggplot2 替代品），"
        f"核心只依赖 numpy。当前版本 {meta['version']}，需要 Python 3.12+。",
        "",
        "## 常见问题",
        "",
    ]
    for _, question, answer in faq(meta):
        lines += [f"### {question}", "", answer, ""]

    lines += [
        "## 安装",
        "",
        "- pip：`pip install 'gg4py[render]'`（推荐；含 PNG / SVG / PDF 导出）",
        "- pixi：`pixi workspace channel add --prepend https://prefix.dev/sylens` 后 `pixi add gg4py`",
        "- conda：`conda install -c https://prefix.dev/sylens -c conda-forge gg4py`",
        "",
        "## 最小示例",
        "",
        "```python",
        "from gg4py import aes, geom_point, ggplot, ggsave, labs, to_column_table",
        "",
        "data = to_column_table({'wt': [1.9, 2.6, 3.2, 3.5, 4.1], 'mpg': [31.0, 26.0, 21.0, 18.0, 15.0]})",
        "p = (",
        "    ggplot(data, aes(x='wt', y='mpg'))",
        "    + geom_point(size=3)",
        "    + labs(title='First plot')",
        ")",
        "ggsave(p, 'first-plot.png', width=6, height=4, dpi=150)",
        "```",
        "",
        f"## 图库示例（{meta['case_count']} 个，覆盖 {meta['family_count']} 个图形族）",
        "",
        "每行格式：示例 ID — 标题 — 图形族 — 标签 — 源码地址。",
        "",
    ]
    family_zh = {
        str(item.get("key")): str(item.get("zh") or item.get("key"))
        for item in meta["families"]
    }
    for case in meta["cases"]:
        case_id = str(case.get("id"))
        title = case.get("title") or {}
        title_text = title.get("zh") if isinstance(title, dict) else str(title)
        family = str(case.get("family") or "")
        tags = ", ".join(str(tag) for tag in case.get("tags", []) if tag)
        code_path = str(case.get("codePath") or "")
        code_url = f"{SITE}/{code_path}" if code_path else f"{SITE}/?case={case_id}"
        lines.append(
            f"- `{case_id}` — {title_text} — {family_zh.get(family, family)}（{family}）"
            f" — 标签：{tags} — 源码：{code_url}"
        )
    lines.append("")
    return "\n".join(lines)


def write_text(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def generate(meta: dict) -> None:
    write_text(DIST / "robots.txt", robots_txt())
    write_text(DIST / "sitemap.xml", sitemap_xml())
    write_text(DIST / "llms.txt", llms_txt(meta))
    write_text(DIST / "llms-full.txt", llms_full_txt(meta))


if __name__ == "__main__":
    generate(load_meta())
    print("seo: robots.txt · sitemap.xml · llms.txt · llms-full.txt")
    sys.exit(0)
