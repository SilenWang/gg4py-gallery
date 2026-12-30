"""图库案例的稳定编号（SIL-1452）。

编号是**提交进仓库、随代码评审**的静态数据，不在构建/运行期临时分配：

- 每个案例的 `docs/cases/<case>/meta.toml` 首行 `no = N` 是编号的唯一事实来源；
- 台账 `docs/case_numbers.toml` 记录 `max_assigned`（只增不减）与 `[retired]`
  占位：案例删除后编号移入 `[retired]`，**不复用、不重排**；
- 新案例跑 `pixi run numbers:assign` 领 `max_assigned + 1`；删案例后跑
  `pixi run numbers:sync` 把编号归档进 `[retired]`；
- 门禁三处同一套校验（本模块 `validate`）：`pixi run numbers:check`、
  `tests/test_case_numbers.py`、`build:data`（编号不合法直接拒绝出图）。

UI 口径：卡片右上角与详情页显示 `#NNN`（补零到 3 位）；`?case=<纯数字>` 深链
按编号直达详情。详情底部的「上一个 / 下一个」仍是展示顺序导航，与编号无关。
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / "docs" / "cases"
REGISTRY = ROOT / "docs" / "case_numbers.toml"

#: 台账结构版本：字段布局变化时递增，校验脚本据此拒绝读不懂的台账。
SCHEMA = 1

_REGISTRY_HEADER = """\
# 图库案例稳定编号台账（SIL-1452）。机器维护，随代码提交评审；不要手改。
#
# 规则（门禁：`pixi run numbers:check` / tests/test_case_numbers.py / build:data）：
#   - 编号从 1 起只增不减：新案例领 `max_assigned + 1`（`pixi run numbers:assign`）；
#   - 案例删除后编号移入下方 [retired] 占位（`pixi run numbers:sync`）：不复用、不重排；
#   - 每个案例 meta.toml 的 `no` 与 [assigned] 必须一一对应；
#   - `max_assigned` 是历史上分配过的最大编号，只增不减。
#
# 新增案例：`pixi run numbers:assign`，把 meta.toml 与台账的改动随案例一起提交。
# 删除案例：删掉案例目录后 `pixi run numbers:sync`，编号自动进 [retired]。
"""


class RegistryError(RuntimeError):
    """台账缺失或结构不合法（assign 之前必须先修好）。"""


def _toml_str(value: str) -> str:
    """TOML 基本字符串：JSON 的字符串转义是它的子集，直接复用。"""
    return json.dumps(value, ensure_ascii=False)


def case_dirs(cases_dir: Path = CASES) -> list[Path]:
    """全部案例目录（含 meta.toml 的），按目录名排序——一次性批量编号的口径。"""
    return sorted(
        (path for path in cases_dir.iterdir() if path.is_dir() and (path / "meta.toml").is_file()),
        key=lambda path: path.name,
    )


def load_registry(path: Path = REGISTRY) -> dict | None:
    """读台账；文件不存在返回 None，结构不合法抛 `RegistryError`。"""
    if not path.is_file():
        return None
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    schema = data.get("schema")
    if schema != SCHEMA:
        raise RegistryError(f"{path}: schema = {schema!r}，本工具只认 schema = {SCHEMA}")
    try:
        assigned = {int(key): str(value) for key, value in data.get("assigned", {}).items()}
        retired: dict[int, dict] = {}
        for key, value in data.get("retired", {}).items():
            retired[int(key)] = dict(value)
        max_assigned = int(data["max_assigned"])
    except (KeyError, TypeError, ValueError) as error:
        raise RegistryError(f"{path}: 台账结构不合法：{error}") from error
    return {"max_assigned": max_assigned, "assigned": assigned, "retired": retired}


def write_registry(registry: dict, path: Path = REGISTRY) -> None:
    """按固定版式写台账（编号升序），保证 diff 只反映真实变化。"""
    assigned: dict[int, str] = registry["assigned"]
    retired: dict[int, dict] = registry["retired"]
    lines = [
        _REGISTRY_HEADER,
        f"schema = {SCHEMA}",
        f"max_assigned = {registry['max_assigned']}",
        "",
        "[assigned]",
    ]
    lines += [f"{no} = {_toml_str(assigned[no])}" for no in sorted(assigned)]
    lines += ["", "[retired]"]
    for no in sorted(retired):
        record = retired[no]
        parts = [f"case = {_toml_str(str(record.get('case', '')))}"]
        if record.get("removed"):
            parts.append(f"removed = {_toml_str(str(record['removed']))}")
        if record.get("note"):
            parts.append(f"note = {_toml_str(str(record['note']))}")
        lines.append(f"{no} = {{ {', '.join(parts)} }}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def collect_case_numbers(cases_dir: Path = CASES) -> tuple[dict[str, int], list[str]]:
    """case id → 编号；同时返回「缺号 / 坏号」的错误清单。"""
    numbers: dict[str, int] = {}
    errors: list[str] = []
    for case in case_dirs(cases_dir):
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        no = meta.get("no")
        if isinstance(no, bool) or not isinstance(no, int):
            errors.append(f"{case.name}: meta.toml 缺 `no`（正整数）或取值不合法")
            continue
        if no < 1:
            errors.append(f"{case.name}: `no` 必须是正整数（当前 {no}）")
            continue
        numbers[case.name] = no
    return numbers, errors


def validate(root: Path = ROOT) -> list[str]:
    """编号体系的全部校验规则；返回错误清单（空 = 通过）。

    规则：
    1. 每个案例 meta.toml 都有正整数 `no`，且互不重复（不重复占号）；
    2. 台账 [assigned] 与 meta.toml 的 `no` 双向一致；
    3. [retired] 与 [assigned] 无交集——退役编号不得被再占用；
    4. [retired] 占位记录必须写明原案例 id 与删除日期，且该案例目录确已不存在；
    5. `max_assigned` = 历史上分配过的最大编号（assigned ∪ retired），只增不减；
    6. 编号从 1 开始（首批 1..N 连续）。
    """
    cases_dir = root / "docs" / "cases"
    registry_path = root / "docs" / "case_numbers.toml"
    errors: list[str] = []

    numbers, number_errors = collect_case_numbers(cases_dir)
    errors.extend(number_errors)

    try:
        registry = load_registry(registry_path)
    except RegistryError as error:
        errors.append(str(error))
        return errors
    if registry is None:
        errors.append("docs/case_numbers.toml 不存在：先跑 `pixi run numbers:assign`")
        return errors

    assigned = registry["assigned"]
    retired = registry["retired"]

    # 1) 不重复占号：同一个编号不能落在两个案例上。
    seen: dict[int, str] = {}
    for case_id, no in sorted(numbers.items()):
        if no in seen:
            errors.append(f"编号 {no} 被重复占用：{seen[no]} 与 {case_id}")
        seen[no] = case_id

    # 2) 台账 [assigned] 与 meta.toml 双向一致。
    for no, case_id in sorted(assigned.items()):
        if numbers.get(case_id) != no:
            errors.append(f"台账：编号 {no} 登记为 {case_id}，但 meta.toml 对不上")
    for case_id, no in sorted(numbers.items(), key=lambda kv: (kv[1], kv[0])):
        if assigned.get(no) != case_id:
            errors.append(f"台账：{case_id} 的编号 {no} 未登记进 [assigned]（或登记给了别的案例）")

    # 3) 退役编号不得被再占用。
    for no in sorted(set(retired) & set(assigned)):
        errors.append(f"编号 {no} 同时在 [retired] 与 [assigned]：退役编号不得复用")

    # 4) 占位记录完整，且指向的案例确已删除。
    for no, record in sorted(retired.items()):
        case_id = str(record.get("case", ""))
        if not case_id:
            errors.append(f"[retired] 编号 {no}：缺 case 字段（占位记录要写明原案例 id）")
        elif (cases_dir / case_id).is_dir():
            errors.append(f"[retired] 编号 {no} 登记为已删除（{case_id}），但该案例目录仍存在")
        if not record.get("removed"):
            errors.append(f"[retired] 编号 {no}：缺 removed 删除日期")

    # 5) / 6) max_assigned 与「从 1 起」。
    ever = set(assigned) | set(retired)
    if ever:
        if registry["max_assigned"] != max(ever):
            errors.append(
                f"max_assigned = {registry['max_assigned']} 与历史上分配过的最大编号 "
                f"{max(ever)} 不一致"
            )
        if min(ever) != 1:
            errors.append(f"编号必须从 1 开始（当前最小 {min(ever)}）")
    return errors


def _report(errors: list[str]) -> int:
    if errors:
        for error in errors:
            print(f"✘ {error}", file=sys.stderr)
        print(f"编号校验未通过：{len(errors)} 个问题", file=sys.stderr)
        return 1
    return 0


def cmd_check(root: Path = ROOT) -> int:
    """`pixi run numbers:check`：只校验，不写任何东西。"""
    errors = validate(root)
    code = _report(errors)
    if code == 0:
        registry = load_registry(root / "docs" / "case_numbers.toml")
        assert registry is not None  # validate 通过时必在
        print(
            f"✔ 编号校验通过：{len(registry['assigned'])} 个在用编号，"
            f"{len(registry['retired'])} 个退役占位，max_assigned = {registry['max_assigned']}"
        )
    return code


def cmd_assign(root: Path = ROOT) -> int:
    """`pixi run numbers:assign`：给缺号案例按目录名顺序分配 `max_assigned + 1` 起的新号。

    已有编号一律不动（编号只增不减、不重排）；与台账冲突（复用退役号、
    同号挂两个案例）时拒绝写入并报错。
    """
    cases_dir = root / "docs" / "cases"
    registry_path = root / "docs" / "case_numbers.toml"
    try:
        registry = load_registry(registry_path) or {
            "max_assigned": 0,
            "assigned": {},
            "retired": {},
        }
    except RegistryError as error:
        print(f"✘ {error}", file=sys.stderr)
        return 1

    # 缺号的案例正是本次要分配的；坏号（有 `no` 但取值非法）才停下来手修。
    numbers: dict[str, int] = {}
    pending: list[Path] = []
    invalid: list[str] = []
    for case in case_dirs(cases_dir):
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        no = meta.get("no")
        if no is None:
            pending.append(case)
        elif isinstance(no, bool) or not isinstance(no, int) or no < 1:
            invalid.append(f"{case.name}: `no` 取值不合法（{no!r}），先手修再分配")
        else:
            numbers[case.name] = no
    if invalid:
        for line in invalid:
            print(f"✘ {line}", file=sys.stderr)
        return 1

    # 已有编号与台账冲突时拒绝：宁可停下来，也不把冲突写大。
    assigned = registry["assigned"]
    retired = registry["retired"]
    conflicts: list[str] = []
    seen: dict[int, str] = {}
    for case_id, no in sorted(numbers.items()):
        if no in seen:
            conflicts.append(f"编号 {no} 被重复占用：{seen[no]} 与 {case_id}")
        seen[no] = case_id
        if no in retired:
            conflicts.append(f"{case_id} 的编号 {no} 已退役（[retired]），不得复用")
        elif no in assigned and assigned[no] != case_id:
            conflicts.append(f"编号 {no} 已登记给 {assigned[no]}，{case_id} 不得重复占用")
    if conflicts:
        for conflict in conflicts:
            print(f"✘ {conflict}", file=sys.stderr)
        return 1

    pending.sort(key=lambda path: path.name)
    if not pending:
        if not registry_path.is_file():
            # 空仓也要有台账：规则（从 1 起、只增不减）从第一条编号开始生效。
            write_registry(registry, registry_path)
        code = cmd_check(root)
        if code == 0:
            print("所有案例都已有编号，无需分配。")
        return code

    next_no = max(
        [registry["max_assigned"], max(numbers.values(), default=0), max(retired, default=0)]
    ) + 1
    for case in pending:
        case_id = case.name
        while next_no in assigned or next_no in retired:
            next_no += 1
        assigned[next_no] = case_id
        meta_path = cases_dir / case_id / "meta.toml"
        text = meta_path.read_text(encoding="utf-8")
        if not text.endswith("\n"):
            text += "\n"
        meta_path.write_text(f"no = {next_no}\n{text}", encoding="utf-8")
        print(f"  {case_id} → no = {next_no}")
        next_no += 1

    registry["max_assigned"] = max(set(assigned) | set(retired))
    write_registry(registry, registry_path)
    code = _report(validate(root))
    if code == 0:
        print(f"✔ 分配完成并通过校验（max_assigned = {registry['max_assigned']}）")
    return code


def cmd_sync(root: Path = ROOT, today: str | None = None) -> int:
    """`pixi run numbers:sync`：目录已删的案例，其编号移入 [retired] 占位。

    编号从此不复用：[retired] 里的条目就是占位记录（原案例 id + 删除日期）。
    """
    cases_dir = root / "docs" / "cases"
    registry_path = root / "docs" / "case_numbers.toml"
    try:
        registry = load_registry(registry_path)
    except RegistryError as error:
        print(f"✘ {error}", file=sys.stderr)
        return 1
    if registry is None:
        print("✘ 台账不存在：先跑 `pixi run numbers:assign`", file=sys.stderr)
        return 1

    assigned = registry["assigned"]
    moved: list[tuple[int, str]] = []
    for no in sorted(assigned):
        case_id = assigned[no]
        if not (cases_dir / case_id).is_dir():
            moved.append((no, case_id))
    if not moved:
        code = cmd_check(root)
        if code == 0:
            print("没有待归档的编号：台账与案例目录一致。")
        return code

    for no, case_id in moved:
        record = {"case": case_id, "removed": today or date.today().isoformat()}
        registry["retired"][no] = record
        del assigned[no]
        print(f"  编号 {no}（{case_id}）→ [retired]，removed = {record['removed']}")
    registry["max_assigned"] = max(set(assigned) | set(registry["retired"]))
    write_registry(registry, registry_path)
    code = _report(validate(root))
    if code == 0:
        print(f"✔ 归档完成并通过校验（max_assigned = {registry['max_assigned']}）")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="case_numbers",
        description="图库案例稳定编号：分配（assign）、删除归档（sync）、校验（check）。",
    )
    parser.add_argument("command", choices=("assign", "sync", "check"))
    args = parser.parse_args(argv)
    if args.command == "assign":
        return cmd_assign()
    if args.command == "sync":
        return cmd_sync()
    return cmd_check()


if __name__ == "__main__":
    raise SystemExit(main())