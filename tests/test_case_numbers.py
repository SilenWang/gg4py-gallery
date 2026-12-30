"""稳定编号（SIL-1452）的门禁单测。

两条线：
1. **仓库级**：`docs/cases/` 与 `docs/case_numbers.toml` 必须通过 `validate`
   （编号唯一、不重复占号、台账与 meta.toml 双向一致）——这是 `build:data`
   与 `pixi run numbers:check` 的同一套规则，pytest 再守一道。
2. **生命周期**（tmp_path 迷你仓）：分配 → 删除归档（编号进 [retired] 占位）
   → 拒绝复用退役编号 → 新案例领更大编号。编号只增不减、删除留占位。

不需要内核检出：编号是纯仓库数据，不跑 ggcore。
"""

from __future__ import annotations

import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "build"))

import case_numbers  # noqa: E402


def _meta(case_dir: Path, **fields: object) -> None:
    """写一个最小 meta.toml（只有编号相关的字段对本模块有意义）。"""
    case_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"{key} = {value!r}" if isinstance(value, str) else f"{key} = {value}"
             for key, value in fields.items()]
    (case_dir / "meta.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _read_registry(root: Path) -> dict:
    """读台账原文（tomllib 的整数键是字符串，这里转回 int 便于断言）。"""
    data = tomllib.loads((root / "docs" / "case_numbers.toml").read_text(encoding="utf-8"))
    return {
        "max_assigned": data["max_assigned"],
        "assigned": {int(key): value for key, value in data.get("assigned", {}).items()},
        "retired": {int(key): value for key, value in data.get("retired", {}).items()},
    }


def test_repo_numbers_pass_validate():
    """仓库现状必须过全部门禁规则（缺号 / 重复占号 / 台账不一致都算失败）。"""
    errors = case_numbers.validate(ROOT)
    assert errors == [], "编号校验失败：\n" + "\n".join(errors)


def test_repo_numbers_unique_and_start_at_one():
    """编号唯一、从 1 开始连续（首批一次性编号的口径），且与台账一致。"""
    numbers, errors = case_numbers.collect_case_numbers(ROOT / "docs" / "cases")
    assert errors == []
    assert len(numbers) == len(case_numbers.case_dirs(ROOT / "docs" / "cases"))
    assert len(set(numbers.values())) == len(numbers), "编号被重复占用"
    assert min(numbers.values()) == 1
    registry = case_numbers.load_registry(ROOT / "docs" / "case_numbers.toml")
    assert registry is not None
    assert registry["assigned"] == {no: case_id for case_id, no in numbers.items()}
    assert registry["max_assigned"] == max(numbers.values())


def _mini_repo(tmp_path: Path) -> Path:
    """两个案例的迷你仓：case-a（无编号）、case-b（无编号）。"""
    root = tmp_path / "repo"
    (root / "docs" / "cases").mkdir(parents=True)
    _meta(root / "docs" / "cases" / "case-a", family = "scatter", title = "A")
    _meta(root / "docs" / "cases" / "case-b", family = "bar", title = "B")
    return root


def test_assign_then_sync_then_refuse_reuse(tmp_path: Path):
    """分配 → 删除归档 → 复用被拒 → 新案例领更大编号。"""
    root = _mini_repo(tmp_path)

    # 首次分配：按目录名顺序领 1、2。
    assert case_numbers.cmd_assign(root) == 0
    registry = _read_registry(root)
    assert registry["assigned"] == {1: "case-a", 2: "case-b"}
    assert registry["max_assigned"] == 2
    assert (root / "docs" / "cases" / "case-a" / "meta.toml").read_text(
        encoding="utf-8"
    ).startswith("no = 1\n")

    # 删除 case-b 后 sync：编号 2 进 [retired] 占位，不复用、不重排。
    shutil.rmtree(root / "docs" / "cases" / "case-b")
    assert case_numbers.cmd_sync(root, today="2026-01-02") == 0
    registry = _read_registry(root)
    assert 2 not in registry["assigned"]
    assert registry["retired"][2] == {"case": "case-b", "removed": "2026-01-02"}
    assert registry["max_assigned"] == 2

    # 有人手动把新案例的编号写成已退役的 2：assign 必须拒绝。
    _meta(root / "docs" / "cases" / "case-c", no = 2, family = "bar", title = "C")
    assert case_numbers.cmd_assign(root) == 1

    # 清掉非法编号后重新分配：领 3（跳过退役的 2），不复用。
    _meta(root / "docs" / "cases" / "case-c", family = "bar", title = "C")
    assert case_numbers.cmd_assign(root) == 0
    registry = _read_registry(root)
    assert registry["assigned"] == {1: "case-a", 3: "case-c"}
    assert registry["max_assigned"] == 3
    assert case_numbers.validate(root) == []


def test_assign_refuses_duplicate_numbers(tmp_path: Path):
    """两个案例占同一个编号：assign 拒绝写入。"""
    root = _mini_repo(tmp_path)
    _meta(root / "docs" / "cases" / "case-a", no = 7, family = "scatter", title = "A")
    _meta(root / "docs" / "cases" / "case-b", no = 7, family = "bar", title = "B")
    assert case_numbers.cmd_assign(root) == 1
    # 拒绝后不得留下半截台账。
    assert not (root / "docs" / "case_numbers.toml").exists()