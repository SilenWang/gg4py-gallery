"""批次 4/8（清单第 31–40 例）的示例契约测试。

示例形状与内核 case 一致：`docs/cases/<case>/{plot.py,meta.toml,expected.svg}`。
本文件只校验本批的 10 个示例（第 32/34/40 例的 `theme_ipsum` 用 theme_minimal 近似），
不遍历其他批次的目录，避免并行 PR 互相影响。没有内核检出时整组 skip。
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

pytestmark = pytest.mark.skipif(
    not ((KERNEL / "src" / "ggcore").is_dir()),
    reason="没有内核检出：先跑 pixi run sync:gg4py",
)

#: 本批（批次 4/8，清单第 31–40 例）落库的 10 个示例。
BATCH = {
    "gallery-donut-basic",
    "gallery-grouped-stacked-barplot",
    "gallery-pie-labelled",
    "gallery-variable-width-barplot",
    "gallery-circular-barplot",
    "gallery-diverging-barplot",
    "gallery-lollipop-basic",
    "gallery-lollipop-horizontal",
    "gallery-lollipop-conditional",
    "gallery-lollipop-highlight",
}

ROOT_SIZE = re.compile(r"""width=['"](?P<w>[\d.]+)pt['"]\s+height=['"](?P<h>[\d.]+)pt['"]""")


def test_batch_files_present() -> None:
    for name in BATCH:
        case = CASES / name
        assert case.is_dir(), f"{name} 目录缺失"
        for filename in ("plot.py", "meta.toml", "expected.svg"):
            assert (case / filename).is_file(), f"{name}/{filename} 缺失"


def test_meta_has_family_features_title() -> None:
    for name in BATCH:
        meta = tomllib.loads((CASES / name / "meta.toml").read_text(encoding="utf-8"))
        assert meta.get("family"), name
        assert isinstance(meta.get("features"), list) and meta["features"], name
        assert meta.get("title"), name
        assert str(meta.get("source", "")).startswith("local:"), name


def test_plot_sources_are_self_contained() -> None:
    for name in BATCH:
        source = (CASES / name / "plot.py").read_text(encoding="utf-8")
        ast.parse(source)
        for forbidden in ("_fixtures", "sys.path", "__file__", "read_csv"):
            assert forbidden not in source, f"{name} 依赖了 {forbidden}"


def test_every_example_builds_and_size_matches_reference() -> None:
    from ggcore import ir  # noqa: PLC0415
    from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
    from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415

    metrics = default_metrics()
    for name in sorted(BATCH):
        case = CASES / name
        scene = build_scene(load_plot(case), metrics=metrics)
        payload = ir.encode(scene)
        assert payload, name
        match = ROOT_SIZE.search((case / "expected.svg").read_text(encoding="utf-8"))
        assert match is not None, f"{name}/expected.svg 根节点缺 pt 尺寸"
        declared = (float(match.group("w")), float(match.group("h")))
        assert declared == (float(scene.size[0]), float(scene.size[1])), name
        # 复用生产口径：pt → px 的缩略图改写不能抛错。
        build_data.rewrite_thumb_size(case / "expected.svg", Path("/tmp") / f"{name}.svg", declared)
