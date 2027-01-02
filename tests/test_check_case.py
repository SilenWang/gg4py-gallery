"""`check:case`（SIL-1479）的单测：docstring 剥离与 notes 规则。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "build"))

import check_case  # noqa: E402


def test_strip_module_docstring_removes_only_the_leading_docstring() -> None:
    source = '"""标题。\n\n细节。\n"""\n\nimport x\n\nA = 1\n'
    stripped, removed = check_case.strip_module_docstring(source)
    assert stripped == "import x\n\nA = 1\n"
    assert removed == 4


def test_strip_module_docstring_without_docstring_is_noop() -> None:
    source = "import x\nA = 1\n"
    assert check_case.strip_module_docstring(source) == (source, 0)


def test_strip_module_docstring_rejects_inline_content() -> None:
    with pytest.raises(ValueError):
        check_case.strip_module_docstring('"""a"""; import x\n')


def test_notes_errors_flags_url_colour_and_implementation_jargon() -> None:
    errors = check_case.notes_errors(
        "R Graph Gallery 复刻：见 https://example.org 里 #FF0000 的那条线，还有 geom_line 的参数。",
        "旧的 notes",
        "标题",
    )
    assert any("URL" in line for line in errors)
    assert any("色值" in line for line in errors)
    assert any("复刻" in line for line in errors)
    assert any("geom_" in line for line in errors)


def test_notes_errors_accepts_a_reader_facing_note() -> None:
    note = (
        "箱线图：横轴是气缸数，纵轴是每加仑里程，每个箱子给出一组车的中位数、四分位与离群点。"
        "箱子随气缸数增加整体下移，说明气缸越多越费油。想比较分组分布差异时用它。"
    )
    assert check_case.notes_errors(note, "旧的 notes", "箱线图：按气缸数分组的油耗") == []


def test_notes_errors_rejects_unchanged_notes_and_title_copy() -> None:
    title = "折线图：带颜色的虚线演化"
    assert check_case.notes_errors("旧的 notes", "旧的 notes", title)
    assert check_case.notes_errors(title, "旧的 notes", title)
