"""SIL-1356 · gallery 去硬编码迁移与运行时数据集打包的契约测试。"""

from __future__ import annotations

import ast
import csv
import hashlib
import itertools
import json
import re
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
    "gallery-boxplot-continuous-variable",
    "gallery-boxplot-parameters",
    "gallery-faceting",
    "gallery-legend",
    "gallery-multi-chart-page",
    "gallery-parallel-ggally",
    "gallery-parallel-coords",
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


# ---------------------------------------------------------------------------
# 防回归：其他示例不得再内联内置数据集副本
# ---------------------------------------------------------------------------

_NUM = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")
_TOKEN = re.compile(r"""-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|"[^"]*"|'[^']*'|[A-Za-z_][A-Za-z_0-9]*""")


def _norm(value: str) -> str | None:
    text = str(value).strip()
    if not text:
        return None
    if _NUM.fullmatch(text):
        return f"{round(float(text), 9):.9g}"
    return text


def _builtin_tables() -> dict[str, tuple[list[str], list[list[str]]]]:
    base = KERNEL / "src" / "ggio" / "datasets"
    manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
    tables: dict[str, tuple[list[str], list[list[str]]]] = {}
    for name, info in manifest["datasets"].items():
        rows = list(csv.reader((base / "data" / info["file"]).open(encoding="utf-8")))
        tables[name] = (rows[0], rows[1:])
    return tables


def _rowset_cache(
    tables: dict[str, tuple[list[str], list[list[str]]]],
    name: str,
    indices: tuple[int, ...],
) -> dict[tuple[str, ...], int]:
    """某个数据集在指定列组合上的行集合（带 memo，测试期间只建一次）。"""
    columns, rows = tables[name]
    del columns
    key = (name, indices)
    cached = _ROWSET_CACHE.get(key)
    if cached is None:
        cached = {
            tuple(_norm(row[i]) for i in indices): 1  # type: ignore[misc]
            for row in rows
        }
        _ROWSET_CACHE[key] = cached
    return cached  # type: ignore[return-value]


_ROWSET_CACHE: dict[tuple[str, tuple[int, ...]], dict[tuple[str, ...], int]] = {}


def _numeric_pairs(
    tables: dict[str, tuple[list[str], list[list[str]]]],
) -> list[tuple[str, tuple[int, int], dict[tuple[str, ...], int], int]]:
    """无表头数值块（2 列）的可疑组合：只查列数 ≤6 的数据集，避免大表组合爆炸。"""
    out: list[tuple[str, tuple[int, int], dict[tuple[str, ...], int], int]] = []
    for name, (columns, rows) in tables.items():
        if len(columns) > 6 or len(rows) < 10:
            continue
        numeric = [
            index
            for index in range(len(columns))
            if all(_NUM.fullmatch((row[index] or "0").strip()) for row in rows)
        ]
        for indices in itertools.combinations(numeric, 2):
            out.append((name, indices, _rowset_cache(tables, name, indices), len(columns)))
    return out


def _csv_copy_hits(
    source: str,
    tables: dict[str, tuple[list[str], list[list[str]]]],
    pairs: list[tuple[str, tuple[int, int], dict[tuple[str, ...], int], int]],
) -> list[str]:
    """字符串块里的 CSV 数据（带头或纯数值行）是否复制了内置数据集。"""
    hits: list[str] = []
    try:
        tree = ast.parse(source)
    except SyntaxError:  # pragma: no cover - 示例源码都应该能解析
        return hits
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if "\n" not in node.value:
            continue
        lines = [line.strip() for line in node.value.splitlines() if line.strip()]
        if len(lines) < 3:
            continue
        header = [field.strip() for field in lines[0].split(",")]
        # 1) 带头 CSV：表头是内置数据集列的子集，数据行匹配 ≥5 行
        if len(header) >= 2:
            for name, (columns, rows) in tables.items():
                del rows
                if not all(column in columns for column in header):
                    continue
                indices = tuple(columns.index(column) for column in header)
                rowset = _rowset_cache(tables, name, indices)
                count = 0
                for line in lines[1:]:
                    fields = [field.strip() for field in line.split(",")]
                    if len(fields) != len(header):
                        break
                    if tuple(_norm(field) for field in fields) in rowset:
                        count += 1
                if count >= 5:
                    hits.append(f"{name}: 内联 CSV 表头 {header} 匹配 {count} 行")
        # 2) 无表头纯数值行：连续匹配内置数据集的某组数值列 ≥10 行
        first = [field.strip() for field in lines[0].split(",")]
        if len(first) != 2 or not all(_NUM.fullmatch(field) for field in first):
            continue
        values = [[field.strip() for field in line.split(",")] for line in lines]
        if not all(len(row) == 2 and all(_NUM.fullmatch(v) for v in row) for row in values):
            continue
        for name, indices, rowset, _ in pairs:
            count = sum(1 for row in values if tuple(_norm(v) for v in row) in rowset)
            if count >= 10:
                hits.append(f"{name}: 无表头数值块（列 {indices}）匹配 {count} 行")
    return hits


def _four_subseq_buckets(
    tables: dict[str, tuple[list[str], list[list[str]]]],
) -> dict[str, set[tuple[str, ...]]]:
    """各内置数据集（小表）的所有 4 列保序组合，用于识别 tuple/dict 字面量副本。"""
    buckets: dict[str, set[tuple[str, ...]]] = {}
    for name, (columns, rows) in tables.items():
        if len(columns) > 12 or len(rows) > 1000:
            continue
        seqs: set[tuple[str, ...]] = set()
        for row in rows:
            for indices in itertools.combinations(range(len(columns)), 4):
                keys = tuple(_norm(row[i]) for i in indices)
                if None not in keys:
                    seqs.add(keys)
        if seqs:
            buckets[name] = seqs
    return buckets


def _token_4_subseq_hits(source: str, buckets: dict[str, set[tuple[str, ...]]]) -> list[str]:
    """模块级 tuple/dict 字面量里按数据集列序出现 ≥3 组 4 列行（如 6 车 × 4 列）。"""
    tokens: list[str] = []
    for match in _TOKEN.finditer(source):
        token = match.group(0)
        if token[0] in {'"', "'"}:
            key = _norm(token[1:-1])
            if key is not None:
                tokens.append(key)
        elif token[0].isdigit() or (token[0] == "-" and len(token) > 1):
            tokens.append(str(_norm(token)))
        else:
            tokens.append(token)
    hits: list[str] = []
    for name, seqs in buckets.items():
        count = sum(
            1 for index in range(len(tokens) - 3) if tuple(tokens[index : index + 4]) in seqs
        )
        if count >= 3:
            hits.append(f"{name}: 源码字面量里出现 {count} 组 4 列行")
    return hits


@pytest.mark.skipif(not (KERNEL / "src" / "ggio").is_dir(), reason="没有内核检出")
def test_no_inline_builtin_dataset_copies() -> None:
    tables = _builtin_tables()
    pairs = _numeric_pairs(tables)
    buckets = _four_subseq_buckets(tables)
    problems: list[str] = []
    for case in sorted((ROOT / "docs" / "cases").iterdir()):
        plot = case / "plot.py"
        if not plot.is_file():
            continue
        source = plot.read_text(encoding="utf-8")
        for message in _csv_copy_hits(source, tables, pairs) + _token_4_subseq_hits(
            source, buckets
        ):
            problems.append(f"{case.name}: {message}")
    assert not problems, "仍在内联内置数据集副本：\n  " + "\n  ".join(problems)
