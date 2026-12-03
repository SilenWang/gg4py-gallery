"""图形示例（`docs/cases/`）的契约测试：SIL-1092 起的分批复刻。

每个示例目录必须和内核 case 同形：`plot.py` + `meta.toml` + `expected.svg`，
`plot.py` 能被内核的 `load_plot` 直接渲染成 IR，参考图的 pt 尺寸与 IR 一致。
没有内核检出时整组 skip（与 `test_case_source.py` 同口径）。
"""

from __future__ import annotations

import ast
import re
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / ".cache" / "gg4py"
CASES = ROOT / "docs" / "cases"
sys.path.insert(0, str(ROOT / "src" / "build"))

import build_data  # noqa: E402
import case_source  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (KERNEL / "docs" / "cases").is_dir(),
    reason="没有内核检出：先跑 pixi run sync:gg4py",
)

#: 本批（批次 2/8，清单第 11–20 例）必须存在的示例。
BATCH = {
    "gallery-violin-boxplot-sample-size",
    "gallery-violin-grouped",
    "gallery-violin-horizontal",
    "gallery-histogram-basic",
    "gallery-histogram-several-groups",
    "gallery-boxplot-basic",
    "gallery-boxplot-parameters",
    "gallery-boxplot-colors",
    "gallery-boxplot-grouped",
    "gallery-boxplot-variable-width",
}

ROOT_SIZE = re.compile(r"""width=['"](?P<w>[\d.]+)pt['"]\s+height=['"](?P<h>[\d.]+)pt['"]""")


def example_dirs() -> list[Path]:
    return sorted(path for path in CASES.iterdir() if (path / "meta.toml").is_file())


def test_batch_files_present() -> None:
    ids = {path.name for path in example_dirs()}
    assert ids >= BATCH, f"缺少示例：{sorted(BATCH - ids)}"
    for name in BATCH:
        case = CASES / name
        for filename in ("plot.py", "meta.toml", "expected.svg"):
            assert (case / filename).is_file(), f"{name}/{filename} 缺失"


def test_meta_has_family_features_title() -> None:
    """只管本批：`source = "local:..."` 是本批的口径，其他批次各有自己的来源写法。"""
    for name in sorted(BATCH):
        meta = tomllib.loads((CASES / name / "meta.toml").read_text(encoding="utf-8"))
        assert meta.get("family"), name
        assert isinstance(meta.get("features"), list), name
        assert meta.get("title"), name
        assert str(meta.get("source", "")).startswith("local:"), name


def test_plot_sources_are_self_contained() -> None:
    """编辑器源码不能依赖磁盘 / `_fixtures` / `sys.path`（浏览器里没有）。"""
    for case in example_dirs():
        source = (case / "plot.py").read_text(encoding="utf-8")
        ast.parse(source)
        assert "_fixtures" not in source, case.name
        assert "sys.path" not in source, case.name
        assert "__file__" not in source, case.name


def test_every_example_builds_and_size_matches_reference() -> None:
    sys.path.insert(0, str(build_data.kernel_root() / "src"))
    from ggcore import ir  # noqa: PLC0415
    from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
    from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415

    fixtures = case_source.load_fixtures(KERNEL)
    metrics = default_metrics()
    for case in example_dirs():
        source, _ = case_source.editor_source(case, fixtures)
        compile(source, f"{case.name}.py", "exec")
        scene = build_scene(load_plot(case), metrics=metrics)
        payload = ir.encode(scene)
        assert payload, case.name
        match = ROOT_SIZE.search((case / "expected.svg").read_text(encoding="utf-8"))
        assert match is not None, f"{case.name} 的 expected.svg 没有 pt 尺寸"
        declared = (float(match.group("w")), float(match.group("h")))
        assert declared == pytest.approx(tuple(float(v) for v in scene.size)), case.name


def test_feature_tokens_fold_into_kernel_taxonomy() -> None:
    """卡片说明只出现一套词：本地示例的 R 函数名必须折回内核 taxonomy。"""
    taxonomy = tomllib.loads(
        (KERNEL / "docs" / "cases" / "taxonomy.toml").read_text(encoding="utf-8")
    )
    known = set(taxonomy["features"])
    offenders: list[str] = []
    for case in example_dirs():
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        leftovers = [token for token in build_data._features(meta) if token not in known]
        if leftovers:
            offenders.append(f"{case.name}: {leftovers}")
    assert not offenders, "\n".join(offenders)
