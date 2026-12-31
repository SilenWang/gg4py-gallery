"""wire 字节的唯一口径：`build:br` 生成什么、`bytes:check` 量什么（技术方案 §11）。

两处必须读同一份清单，否则预压缩产物和预算表会各说各话。
"""

from __future__ import annotations

from pathlib import Path

#: 图库首屏传输：打开 `/` 且不滚动、不点卡片时会下载的全部资源。
FIRST_SCREEN = (
    "index.html",
    "assets/app.css",
    "assets/app.js",
    "data/gallery.json",
)
#: 编辑器 boot 额外按需加载的站点资产（第一次点「运行」）。
EDITOR_ASSETS = ("assets/editor.js", "assets/worker.js")
#: SIL-1460：guide 页自己的壳层资源；同样预压缩，但不计入 `/` 首屏预算。
GUIDE_ASSETS = ("guide.html", "assets/guide.js")
#: SIL-1460：guide 页独有字形（十来个字）单独一份 woff2，首页不下载、不计首屏。
GUIDE_FONT = "assets/fonts/noto-sans-cjk-sc-guide.woff2"
#: 字体已压缩，按原始字节计；glob 覆盖 Roboto / Roboto Mono / CJK 子集。
FONT_DIR = "assets/fonts"
FONT_GLOB = "*.woff2"
#: 需要 `.br` 旁路文件的可压缩文本资源（字体除外）。
COMPRESSIBLE = FIRST_SCREEN + EDITOR_ASSETS + GUIDE_ASSETS


def br_path(path: Path) -> Path:
    return path.with_name(path.name + ".br")


def wire_size(path: Path) -> int:
    """线上字节：有 `.br` 就读 `.br`，否则按原文件（调用方决定是否接受）。"""
    candidate = br_path(path)
    if candidate.is_file():
        return candidate.stat().st_size
    return path.stat().st_size
