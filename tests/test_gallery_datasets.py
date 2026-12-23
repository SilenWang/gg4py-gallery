"""SIL-1356 · gallery 去硬编码迁移与运行时数据集打包的契约测试。"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KERNEL = ROOT / ".cache" / "gg4py"
sys.path.insert(0, str(ROOT / "src" / "build"))
sys.path.insert(0, str(ROOT / "tools" / "datasets"))

import build_runtime  # noqa: E402
import sync_gg4py  # noqa: E402

#: 从「复制内置数据集」迁到 `load_dataset()` 的示例（SIL-1356 的迁移面）。
MIGRATED = {
    "gallery-annotate",
    "gallery-axis-manipulation",
    "gallery-background",
    "gallery-boxplot-basic",
    "gallery-boxplot-colors",
    "gallery-boxplot-parameters",
    "gallery-faceting",
    "gallery-legend",
    "gallery-multi-chart-page",
    "gallery-parallel-ggally",
    "gallery-reorder-violin",
    "gallery-scatter-repel",
    "gallery-scatter-repel-regression",
    "gallery-scatter-textpath",
    "gallery-scatterplot-basic",
    "gallery-scatterplot-custom",
    "gallery-scatterplot-labels",
    "gallery-scatterplot-marker",
    "gallery-scatterplot-rug",
    "gallery-small-multiple",
    "srplot-correlation-coef",
}


def test_migrated_cases_use_load_dataset() -> None:
    for name in sorted(MIGRATED):
        source = (ROOT / "docs" / "cases" / name / "plot.py").read_text(encoding="utf-8")
        assert "load_dataset(" in source, f"{name} 没有走统一入口"
        assert "ggio.datasets" in source or "gg4py.datasets" in source, name


def test_kernel_pin_accepts_tag_or_full_commit() -> None:
    assert sync_gg4py.RELEASE_TAG.fullmatch("v0.1.2")
    assert sync_gg4py.is_commit_pin("8527f98d6c9511abaf800ecd25a7c86003b944eb")
    for rejected in ("main", "8527f98", "v0.1", "V0.1.2", ""):
        assert not sync_gg4py.is_commit_pin(rejected), rejected


@pytest.mark.skipif(not (KERNEL / "src" / "ggio").is_dir(), reason="没有内核检出")
def test_runtime_packs_gg4py_and_excludes_large_datasets() -> None:
    entries = build_runtime.large_dataset_entries()
    assert {"diamonds", "midwest", "txhousing"} <= set(entries)
    names = {name for name, _ in build_runtime.source_files()}
    # 小数据集随首屏 tar；大数据集由 `stage_datasets()` 落到 dist/runtime/datasets/。
    assert "src/ggio/datasets/data/mtcars.csv" in names
    assert "src/ggio/datasets/data/iris.csv" in names
    assert "src/ggio/datasets/data/diamonds.csv" not in names
    assert "src/ggio/datasets/manifest.json" in names
    # 顶层再导出 `gg4py.datasets` 的包必须进 tar，否则浏览器 import 直接失败。
    assert "src/gg4py/datasets.py" in names


@pytest.mark.skipif(not (KERNEL / "src" / "ggio").is_dir(), reason="没有内核检出")
def test_stage_datasets_is_content_addressed(tmp_path: Path) -> None:
    staged = build_runtime.stage_datasets(tmp_path)
    assert staged, "没有带 url 的大数据集"
    for entry in staged:
        path = tmp_path / Path(entry["file"]).name
        assert path.is_file(), entry
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        assert len(data) == entry["bytes"]
        assert entry["file"] == f"datasets/{entry['dataset']}-{entry['sha256'][:8]}.csv"
