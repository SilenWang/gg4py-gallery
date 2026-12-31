"""CJK 子集的门禁：262 个字体字节要覆盖全部 case 文本与 UI 文案（技术方案 §9/§11）。

`build:fonts` 已经在构建期断言过一遍；这里对**产物**再验一次，防止子集或
`unicode-range` 的生成逻辑被改坏而构建脚本自己没发现：

1. 子集大小 ≤ 0.4 MB（issue 的目标预算）；
2. 每个收集到的 CJK 字符都在子集 cmap 里；
3. `cjk.generated.css` 的 `unicode-range` 覆盖子集全部码点（漏一个就会在
   浏览器里落到宿主字体上，`unicode-range` 之外的字符不会用这份字体）；
4. 字族名与渲染器 `fonts.generated.ts` 的默认栈一致——图内文本和三条 UI 栈
   必须指向同一份字节。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "build"))

import emit_fonts  # noqa: E402

FONT = ROOT / ".cache" / "fonts" / "noto-sans-cjk-sc-subset.woff2"
FONT_GUIDE = ROOT / ".cache" / "fonts" / "noto-sans-cjk-sc-guide.woff2"
CSS = ROOT / "src" / "site" / "style" / "cjk.generated.css"
GENERATED_TS = ROOT / "src" / "site" / "render" / "fonts.generated.ts"


def _skip_without_build() -> None:
    if not FONT.is_file() or not CSS.is_file():
        pytest.skip("先跑 `pixi run build:fonts`")


def _cmap() -> set[int]:
    from fontTools.ttLib import TTFont

    covered = {int(code) for code in TTFont(str(FONT)).getBestCmap()}
    if FONT_GUIDE.is_file():
        covered |= {int(code) for code in TTFont(str(FONT_GUIDE)).getBestCmap()}
    return covered


def _css_ranges() -> list[tuple[int, int]]:
    text = CSS.read_text(encoding="utf-8")
    matches = re.findall(r"unicode-range:\s*(.+?);", text, re.S)
    assert matches, "cjk.generated.css 缺少 unicode-range"
    ranges: list[tuple[int, int]] = []
    for match in matches:
        for part in match.split(","):
            value = part.strip().removeprefix("U+")
            if "-" in value:
                low, high = value.split("-")
                ranges.append((int(low, 16), int(high, 16)))
            else:
                ranges.append((int(value, 16), int(value, 16)))
    return ranges


def test_subset_within_budget() -> None:
    _skip_without_build()
    assert FONT.stat().st_size <= emit_fonts.BUDGET, "CJK 子集超过 0.4 MB 预算"
    if FONT_GUIDE.is_file():
        assert FONT_GUIDE.stat().st_size <= emit_fonts.BUDGET, "guide CJK 子集超过 0.4 MB 预算"


def test_subset_covers_every_collected_cjk_char() -> None:
    _skip_without_build()
    covered = _cmap()
    missing = sorted(ch for ch in emit_fonts.collect_glyphs() if emit_fonts._needs_cjk(ch) and ord(ch) not in covered)
    assert missing == [], "子集缺 CJK 字：" + "".join(missing)


def test_unicode_range_covers_whole_subset() -> None:
    _skip_without_build()
    ranges = _css_ranges()
    uncovered = sorted(code for code in _cmap() if not any(low <= code <= high for low, high in ranges))
    assert uncovered == [], "unicode-range 漏掉的码点：" + " ".join(f"U+{code:04X}" for code in uncovered)


def test_family_name_matches_renderer_stack() -> None:
    _skip_without_build()
    text = CSS.read_text(encoding="utf-8")
    assert f'font-family: "{emit_fonts.FAMILY}"' in text
    if GENERATED_TS.is_file():
        generated = GENERATED_TS.read_text(encoding="utf-8")
        assert f'"{emit_fonts.FAMILY}"' in generated, (
            "渲染器的回退栈里没有 Noto Sans CJK SC：图内文本与 UI 会指向两份字体"
        )
