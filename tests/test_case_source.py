"""数据产线的单测：编辑器源码转换、needs 推导、gallery.json 口径。

这些断言都是 `pixi run build:data` 的契约（技术方案 §8）：图库只消费本仓库
`docs/cases` 的成品图，内核 532 条回归语料的自校验留在 gg4py。
条数由目录推导（SIL-1172），只保留 `case_source.BASELINE_CASES` 作为下限。
跑之前需要 `pixi run sync:gg4py`；没有内核检出时整组 skip，而不是假装通过。
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / ".cache" / "gg4py"
LOCAL_CASES = ROOT / "docs" / "cases"
sys.path.insert(0, str(ROOT / "src" / "build"))

import case_source  # noqa: E402

CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

pytestmark = pytest.mark.skipif(
    not (KERNEL / "docs" / "cases").is_dir(),
    reason="没有内核检出：先跑 pixi run sync:gg4py",
)


def cases() -> list[Path]:
    """内核 case（532 条回归语料）。"""
    return sorted(
        path
        for path in (KERNEL / "docs" / "cases").iterdir()
        if (path / "meta.toml").is_file()
    )


def all_cases() -> list[Path]:
    """图库实际消费的 case：只有本仓库 docs/cases。"""
    return sorted(
        path for path in LOCAL_CASES.iterdir() if (path / "meta.toml").is_file()
    )


@pytest.fixture(scope="module")
def fixtures():
    return case_source.load_fixtures(KERNEL)


def test_local_examples_count() -> None:
    assert len(all_cases()) >= case_source.BASELINE_CASES


def test_every_case_converts_without_local_dependencies(fixtures) -> None:
    """图库每条 case 都可解析，且不再依赖 _fixtures / sys.path / __file__。"""
    failures: list[str] = []
    for case in all_cases():
        try:
            source, _ = case_source.editor_source(case, fixtures)
            ast.parse(source)
            compile(source, f"{case.name}.py", "exec")
        except Exception as error:  # noqa: BLE001 - 要把所有失败一起报出来
            failures.append(f"{case.name}: {type(error).__name__}: {error}")
    assert not failures, "\n".join(failures)


def test_conversion_is_deterministic(fixtures) -> None:
    case = KERNEL / "docs" / "cases" / "geom-point-basic"
    assert case_source.editor_source(case, fixtures) == case_source.editor_source(case, fixtures)


def test_path_bootstrap_removed() -> None:
    case = next(
        path
        for path in cases()
        if "sys.path.insert" in (path / "plot.py").read_text(encoding="utf-8")
    )
    source, _ = case_source.editor_source(case, case_source.load_fixtures(KERNEL))
    assert "sys.path" not in source
    assert "__file__" not in source
    ast.parse(source)


def test_fixtures_inlined() -> None:
    case = KERNEL / "docs" / "cases" / "upstream-guide-axis-capped-ends"
    source, used = case_source.editor_source(case, case_source.load_fixtures(KERNEL))
    assert "mtcars" in used
    assert "_fixtures" not in source
    assert "mtcars = {" in source
    ast.parse(source)


def test_needs_always_include_numpy_and_contour_cases_include_contourpy(fixtures) -> None:
    for case in all_cases():
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        source, _ = case_source.editor_source(case, fixtures)
        needs = case_source.needs_for(source, str(meta.get("family", "")))
        assert needs[0] == "numpy", case.name
        if "contour" in str(meta.get("family", "")):
            assert "contourpy" in needs, case.name


def test_geoms_cover_syntax_and_spec_forms(fixtures) -> None:
    syntax = case_source.geoms_for("p = ggplot(d) + geom_point() + geom_line()")
    assert syntax == ["geom_point", "geom_line"]

    spec_case = KERNEL / "docs" / "cases" / "geom-point-basic"
    source, _ = case_source.editor_source(spec_case, fixtures)
    assert case_source.geoms_for(source) == ["geom_point"]


def test_titles_split_into_zh_and_en() -> None:
    import build_data  # noqa: PLC0415

    title, desc = build_data._titles(
        "geom_point：基础散点 + 分组着色", "geom-point-basic", "Scatter"
    )
    assert title["zh"] == "geom_point：基础散点 + 分组着色"
    assert title["en"].startswith("geom_point: ")
    assert title["en"].isascii()
    assert desc["zh"] == "基础散点 + 分组着色"

    title, _ = build_data._titles("facet：grid r ~ c", "facet-grid-ab", "Facets")
    assert title["en"] == "facet: grid r ~ c"


def test_english_title_falls_back_to_case_slug_globally() -> None:
    """tail 含中文时全量统一回退到 case id（SIL-1175），不为个别案例特判。"""
    import build_data  # noqa: PLC0415

    title, _ = build_data._titles(
        "密度图：70 × 70 分箱的二维直方图", "gallery-2d-density", "Density"
    )
    assert title["en"] == "Density: gallery 2d density"


def test_2d_stat_features_are_not_folded() -> None:
    """2D 统计词明确不登记（SIL-1175）：原词保留，不误挂 1D 能力标签。"""
    from family_labels import (  # noqa: PLC0415
        FEATURE_ALIASES,
        normalize_features,
        tags_for,
    )

    tokens = ["stat-bin-2d", "stat-density-2d"]
    assert not set(tokens) & FEATURE_ALIASES.keys()
    assert normalize_features(tokens) == tokens
    # 族标签已经说明「二维分箱」；折成 stat-bin / stat-density 会多出
    # geom-histogram / geom-density 的「直方图 / 密度」标签，属于误标。
    assert tags_for("geom-bin2d", tokens) == ["geom-bin2d"]


def test_chinese_insight_has_no_raw_feature_tokens() -> None:
    """中文「解读」只写散文（SIL-1175）：API 特性词只留在英文 Features 行。"""
    import build_data  # noqa: PLC0415

    insight = build_data._insight(
        {"title": "密度图", "features": ["stat-bin-2d", "scale-fill-viridis"]},
        {"zh": "二维分箱", "en": "Bin 2D"},
        ["geom_bin2d"],
    )
    assert "stat-bin-2d" not in insight["zh"]
    assert "特性" not in insight["zh"]
    assert insight["zh"].startswith("二维分箱：密度图")
    # 英文保留完整词表：详情与搜索仍能按 `stat-bin-2d` 命中。
    assert "stat-bin-2d" in insight["en"]
    assert "scale-viridis" in insight["en"]


def test_title_head_table_covers_chinese_heads() -> None:
    """所有中文 head 都有登记；新 case 引入未登记 head 时这里会指出来。"""
    from title_heads import TITLE_HEADS  # noqa: PLC0415

    unregistered: list[str] = []
    for case in all_cases():
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        raw = str(meta.get("title", "")).strip()
        head = re.split("[：:]", raw, maxsplit=1)[0].strip()
        if case_source.has_cjk(head) and head not in TITLE_HEADS:
            unregistered.append(f"{case.name}: {head}")
    assert not unregistered, "\n".join(unregistered)
    assert all(not case_source.has_cjk(value) for value in TITLE_HEADS.values())


def test_every_english_title_has_no_cjk() -> None:
    """图库全部 case 的 title.en 不含中文（审计的阻塞项，门禁化）。"""
    import build_data  # noqa: PLC0415
    from family_labels import FAMILY_LABELS  # noqa: PLC0415

    offenders: list[str] = []
    for case in all_cases():
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        family = str(meta.get("family", ""))
        family_en = FAMILY_LABELS.get(family, {"en": family}).get("en", family)
        title, _ = build_data._titles(str(meta.get("title", case.name)), case.name, family_en)
        if CJK.search(title["en"]):
            offenders.append(f"{case.name}: {title['en']!r}")
    assert not offenders, "\n".join(offenders)


def test_gallery_json_matches_local_cases() -> None:
    gallery = ROOT / "dist" / "data" / "gallery.json"
    if not gallery.is_file():
        pytest.skip("还没有 dist：先跑 pixi run build:data")
    data = json.loads(gallery.read_text(encoding="utf-8"))
    # 条数口径只有一个来源：docs/cases 里带 meta.toml 的目录。
    expected = len(all_cases())
    assert len(data["cases"]) == expected
    assert len(data["families"]) == len({item["family"] for item in data["cases"]})
    # 多标签：每条 case 至少有族标签，且标签注册表覆盖全部实际用到的标签。
    assert len(data["tags"]) >= len(data["families"])
    tag_keys = {item["key"] for item in data["tags"]}
    for item in data["cases"]:
        assert item["tags"], item["id"]
        assert item["tags"][0] == item["family"], item["id"]
        assert len(item["tags"]) == len(set(item["tags"])), item["id"]
        assert set(item["tags"]) <= tag_keys, item["id"]
        source = item.get("source")
        if source is not None:
            assert source["label"], item["id"]
            assert source.get("url") is None or source["url"].startswith("http"), item["id"]
    counts = Counter(tag for item in data["cases"] for tag in item["tags"])
    assert {item["key"]: item["count"] for item in data["tags"]} == dict(counts)
    assert len({item["id"] for item in data["cases"]}) == expected
    # 图库不能混入内核回归语料：id 集合必须与本地 docs/cases 完全一致。
    assert {item["id"] for item in data["cases"]} == {path.name for path in all_cases()}
    assert all(item["ir"].startswith("data/ir/") for item in data["cases"])
    assert all(item["thumb"].startswith("data/thumb/") for item in data["cases"])
    assert all(item["title"]["zh"] and item["title"]["en"] for item in data["cases"])
    leaked = [item["id"] for item in data["cases"] if CJK.search(item["title"]["en"])]
    assert not leaked, f"{len(leaked)} 条 title.en 含中文：{leaked[:10]}"
    assert len(list((ROOT / "dist" / "data" / "ir").glob("*.cbor"))) == expected
    assert len(list((ROOT / "dist" / "data" / "thumb").glob("*.svg"))) == expected


def test_gallery_json_includes_local_examples() -> None:
    """本仓库 docs/cases 的每一例都必须在图库：代码非空、IR/缩略图路径在。"""
    gallery = ROOT / "dist" / "data" / "gallery.json"
    if not gallery.is_file():
        pytest.skip("还没有 dist：先跑 pixi run build:data")
    data = json.loads(gallery.read_text(encoding="utf-8"))
    by_id = {item["id"]: item for item in data["cases"]}
    local = {path.name for path in all_cases() if path.parent == LOCAL_CASES}
    assert len(local) == len(all_cases())
    missing = sorted(local - by_id.keys())
    assert not missing, f"{len(missing)} 例本地示例没进 gallery.json：{missing[:10]}"
    for case_id in sorted(local):
        item = by_id[case_id]
        code = (ROOT / "dist" / item["codePath"]).read_text(encoding="utf-8")
        assert code.strip(), f"{case_id} 编辑器代码为空"
        assert (ROOT / "dist" / item["ir"]).is_file(), f"{case_id} IR 缺失"
        assert (ROOT / "dist" / item["thumb"]).is_file(), f"{case_id} 缩略图缺失"


def test_source_url_keeps_srplot_slug_case() -> None:
    """SRplot 页面 slug 大小写混用，链接不能再被小写正则截断（`2D` → 404）。"""
    from build_data import _source

    parsed = _source(
        {"source": "SRplot: plot_basic_2D_pie_plot_002_en（页面无源码，按 demo 数据复刻）"}
    )
    assert parsed == {
        "label": "SRplot",
        "url": "https://www.bioinformatics.com.cn/plot_basic_2D_pie_plot_002_en",
    }


def test_source_parses_sbim_graph_gallery() -> None:
    """SBIM Graph Gallery 来源拆成 label + 可点原页链接（SIL-1455）。"""
    from build_data import _source

    parsed = _source(
        {
            "source": "SBIM Graph Gallery: Dose finding DLT Plot "
            "(https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/"
            "4_dose_finding/DLT_plot/dlt_plot.html)"
        }
    )
    assert parsed == {
        "label": "SBIM Graph Gallery",
        "url": "https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/"
        "4_dose_finding/DLT_plot/dlt_plot.html",
    }
    # 全角括号包裹的 URL 同样能解出，末尾括号不被吃进来。
    parsed = _source(
        {
            "source": "SBIM Graph Gallery: Waterfall Plot "
            "（https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/"
            "2_visualisation/waterfall_plot/waterfall_plot.html）"
        }
    )
    assert parsed["url"] == (
        "https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/"
        "2_visualisation/waterfall_plot/waterfall_plot.html"
    )
    # 只有前缀、抓不到 URL：保留 label，url 为 None（页面显示纯文本）。
    parsed = _source({"source": "SBIM Graph Gallery: 某个没有链接的页面"})
    assert parsed == {"label": "SBIM Graph Gallery", "url": None}


def test_sbim_cases_all_resolve_source_url() -> None:
    """21 个 sbim-* 案例的 source 都能解出可点的 SBIM 页面链接（SIL-1455）。"""
    import build_data  # noqa: PLC0415

    sbim = [case for case in all_cases() if case.name.startswith("sbim-")]
    assert len(sbim) >= 21
    for case in sbim:
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        parsed = build_data._source(meta)
        assert parsed is not None, case.name
        assert parsed["label"] == "SBIM Graph Gallery", case.name
        url = parsed.get("url")
        assert url is not None and url.startswith(
            "https://rshiny2.sbim-stlouis.org/SBIMGallery/"
        ), f"{case.name}: {parsed}"
