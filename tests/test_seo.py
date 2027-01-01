"""SIL-1472：搜索（SEO）与 AI 问答（GEO）静态可发现性资产。

对构建产物做黑盒断言：爬虫拿到的必须是 `dist/` 里的静态文件，不依赖 JS：

1. `robots.txt` 放行抓取、排除 /mcp 与 /mcp-docs、指向 sitemap；
2. `sitemap.xml` 只列可索引页面，且与页面 canonical 一致；
3. `llms.txt` / `llms-full.txt` 覆盖示例清单与 FAQ，条数随 gallery.json 变化；
4. 两个页面都有 canonical、description、Open Graph / Twitter Card；
5. JSON-LD 可解析（首页 WebSite + SoftwareApplication，指南页 FAQPage），
   且 FAQPage 的问题与回答与页面上可见的 `.faq-item` 正文逐条一致；
6. 分享图存在且为 1200×630 PNG。
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SITE = "https://gg4py.link"


def _skip_without_dist() -> None:
    if not (DIST / "index.html").is_file():
        pytest.skip("先跑 `pixi run build`")


def _gallery() -> dict:
    return json.loads((DIST / "data" / "gallery.json").read_text(encoding="utf-8"))


def _json_ld(html: str) -> list[dict]:
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.S
    )
    assert blocks, "页面缺少 JSON-LD"
    return [json.loads(block) for block in blocks]


def _graph(html: str) -> list[dict]:
    nodes: list[dict] = []
    for payload in _json_ld(html):
        nodes.extend(payload.get("@graph", [payload]))
    return nodes


class _FaqParser(HTMLParser):
    """提取 `#faq .faq-item` 的 h3（问题）与 p（回答）纯文本。"""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_faq = False
        self.depth = 0
        self.in_item = False
        self.capture: str | None = None
        self.buffer: list[str] = []
        self.items: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "section" and attr.get("id") == "faq":
            self.in_faq = True
            self.depth = 1
            return
        if self.in_faq:
            if tag == "section":
                self.depth += 1
            if tag == "article" and "faq-item" in (attr.get("class") or ""):
                self.in_item = True
                self.items.append({})
            if self.in_item and tag in ("h3", "p"):
                self.capture = tag
                self.buffer = []

    def handle_endtag(self, tag: str) -> None:
        if not self.in_faq:
            return
        if tag == "section":
            self.depth -= 1
            if self.depth == 0:
                self.in_faq = False
            return
        if self.in_item and tag == self.capture:
            key = "question" if tag == "h3" else "answer"
            self.items[-1][key] = "".join(self.buffer).strip()
            self.capture = None
        if tag == "article":
            self.in_item = False

    def handle_data(self, data: str) -> None:
        if self.capture is not None:
            self.buffer.append(data)


def _faq_items(html: str) -> list[dict[str, str]]:
    parser = _FaqParser()
    parser.feed(html)
    return parser.items


def test_robots_sitemap_and_llms_are_static_assets() -> None:
    _skip_without_dist()
    robots = (DIST / "robots.txt").read_text(encoding="utf-8")
    assert "User-agent: *" in robots
    assert "Allow: /" in robots
    assert "Disallow: /mcp\n" in robots
    assert "Disallow: /mcp-docs/" in robots
    assert f"Sitemap: {SITE}/sitemap.xml" in robots

    root = ET.fromstring((DIST / "sitemap.xml").read_text(encoding="utf-8"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [node.text for node in root.findall("sm:url/sm:loc", ns)]
    assert locs == [f"{SITE}/", f"{SITE}/guide.html"]
    # 可索引页面与 canonical 一一对应。
    assert f'<link rel="canonical" href="{SITE}/">' in (DIST / "index.html").read_text(
        encoding="utf-8"
    )
    assert f'<link rel="canonical" href="{SITE}/guide.html">' in (
        DIST / "guide.html"
    ).read_text(encoding="utf-8")

    llms = (DIST / "llms.txt").read_text(encoding="utf-8")
    assert llms.startswith("# gg4py\n\n> ")
    for needle in (
        f"[图库首页]({SITE}/)",
        f"[设计理念、安装与 MCP 指南]({SITE}/guide.html)",
        f"[llms-full.txt]({SITE}/llms-full.txt)",
        f"[sitemap.xml]({SITE}/sitemap.xml)",
        f"{SITE}/mcp",
    ):
        assert needle in llms
    assert "Python 版 ggplot2" in llms


def test_llms_full_covers_faq_and_every_case() -> None:
    _skip_without_dist()
    gallery = _gallery()
    full = (DIST / "llms-full.txt").read_text(encoding="utf-8")
    assert full.startswith("# gg4py")
    for case in gallery["cases"]:
        case_id = str(case["id"])
        assert f"`{case_id}`" in full, f"llms-full.txt 缺少示例 {case_id}"
        assert f"data/code/{case_id}.py" in full
    guide = (DIST / "guide.html").read_text(encoding="utf-8")
    for item in _faq_items(guide):
        assert item["question"] in full
        assert item["answer"] in full
    # 计数来自 gallery.json，不是写死的。
    assert f"{len(gallery['cases'])} 个" in full
    assert f"{len(gallery['families'])} 个图形族" in full


def test_open_graph_twitter_and_meta_on_both_pages() -> None:
    _skip_without_dist()
    for page in ("index.html", "guide.html"):
        html = (DIST / page).read_text(encoding="utf-8")
        assert '<meta name="description" content="gg4py' in html
        for prop in (
            "og:type",
            "og:title",
            "og:description",
            "og:url",
            "og:image",
            "og:image:width",
            "og:image:height",
            "og:image:alt",
            "og:locale",
        ):
            assert f'property="{prop}"' in html, f"{page} 缺少 {prop}"
        for name in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            assert f'name="{name}"' in html, f"{page} 缺少 {name}"
        assert 'content="summary_large_image"' in html
        assert f'content="{SITE}/assets/og/og-cover.png"' in html
        assert "<!-- seo:jsonld -->" not in html


def test_json_ld_home_and_guide_faq_matches_visible_text() -> None:
    _skip_without_dist()
    index = _graph((DIST / "index.html").read_text(encoding="utf-8"))
    types = {node.get("@type") for node in index}
    assert {"WebSite", "SoftwareApplication"} <= types

    app = next(node for node in index if node.get("@type") == "SoftwareApplication")
    assert app["name"] == "gg4py"
    assert app["applicationCategory"] == "DeveloperApplication"
    assert app["programmingLanguage"] == "Python"
    assert app["codeRepository"] == "https://github.com/SilenWang/gg4py"
    assert app["softwareVersion"] == json.loads(
        (ROOT / "package.json").read_text(encoding="utf-8")
    )["version"]
    assert "Python 版 ggplot2" in app["alternateName"]

    guide_html = (DIST / "guide.html").read_text(encoding="utf-8")
    guide = _graph(guide_html)
    assert {"WebPage", "FAQPage", "BreadcrumbList"} <= {
        node.get("@type") for node in guide
    }
    faq = next(node for node in guide if node.get("@type") == "FAQPage")
    schema_items = [
        (entry["name"], entry["acceptedAnswer"]["text"]) for entry in faq["mainEntity"]
    ]
    visible_items = [
        (item["question"], item["answer"]) for item in _faq_items(guide_html)
    ]
    assert len(schema_items) >= 5
    assert schema_items == visible_items, "FAQPage 与页面上可见的 FAQ 文案不一致"


def test_og_image_is_1200x630_png() -> None:
    _skip_without_dist()
    path = DIST / "assets" / "og" / "og-cover.png"
    assert path.is_file()
    with Image.open(path) as image:
        assert image.format == "PNG"
        assert image.size == (1200, 630)
