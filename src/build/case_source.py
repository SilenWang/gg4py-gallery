"""编辑器源码转换：把 `docs/cases/<case>/plot.py` 变成浏览器里可运行的源码。

技术方案 §8 的三条规则（已在 SIL-908 用 `exp/case_to_editor.py` 对内核 532 条
回归语料验证通过；图库只消费本仓库 `docs/cases/` 的成品图）：

1. 去掉 `sys.path.insert` / `Path(__file__)` 的本地路径依赖；
2. `_fixtures` 依赖换成内置数据与函数（编辑器里没有磁盘，也没有这个模块）；
3. contour 类补 `needs = ["numpy", "contourpy"]`（静态扫描看不见懒加载）。

转换只做文本级的最小替换：注释、空行、原有顺序全部保留，diff 能一眼看懂。
结果必须能被 `ast.parse`，且可执行代码里不得再出现 `_fixtures` / `sys.path` /
`__file__`（兜底检查会剔除注释与 docstring 再查：内核回归语料 v0.1.2 起有 case
的 docstring 以文字提及 `_fixtures.py`，文字不是磁盘依赖，SIL-1251）。
"""

from __future__ import annotations

import ast
import importlib.util
import io
import pprint
import re
import tokenize
from pathlib import Path

__all__ = ["BASELINE_CASES", "needs_for", "editor_source", "load_fixtures"]

#: 图库案例数下限（SIL-1172）。条数由 `docs/cases/` 推导，新增案例不用改任何
#: 常量；只有目录被删/漏读、跌破这个基线时才失败——守的是「不静默少图」。
#: 要调整基线就改这一处，构建脚本与测试都读它。SIL-1298 收口把基线从 79 上调到
#: 248（既有 112 + SIL-1250 的 136），把当前总量钉成下限：此后任何误删/漏读
#: 都会直接跌破基线失败，而不是静默少图。
BASELINE_CASES = 248

_FIXTURES_MODULE = "case_fixtures_for_editor"
_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def _module_from(path: Path):
    spec = importlib.util.spec_from_file_location(_FIXTURES_MODULE, path)
    if spec is None or spec.loader is None:  # pragma: no cover - 文件不可读时才发生
        raise RuntimeError(f"无法加载夹具模块：{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def load_fixtures(gg4py_src: Path):
    """加载内核的 `docs/cases/_fixtures.py`（single source，不在本仓库抄一份）。"""
    return _module_from(gg4py_src / "docs" / "cases" / "_fixtures.py")


def _fixture_block(names: list[str], fixtures) -> str:
    """把 `from _fixtures import a, b` 换成自包含的定义。"""
    chunks: list[str] = [
        "# --- 内置夹具（构建期注入，编辑器运行时不读磁盘）---",
    ]
    for name in names:
        value = getattr(fixtures, name, None)
        if value is None:
            raise KeyError(f"_fixtures 没有 {name}")
        if callable(value):
            import inspect

            source = inspect.getsource(value)
            # 函数里的 import 保持在函数体内（与内核实现同源）。
            chunks.append(source.rstrip("\n"))
        else:
            literal = pprint.pformat(value, width=96, sort_dicts=False)
            chunks.append(f"{name} = {literal}")
    return "\n".join(chunks) + "\n"


def _drops_path_bootstrap(source: str) -> tuple[str, list[str]]:
    """删掉 `sys.path.insert(...)` 及其只为它存在的 import。返回（新源码, 删除说明）。"""
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    drop: set[int] = set()  # 0-based 行号

    def mark(node: ast.AST) -> None:
        for number in range(node.lineno - 1, getattr(node, "end_lineno", node.lineno)):
            drop.add(number)

    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            call = node.value
            func = call.func
            if (
                isinstance(func, ast.Attribute)
                and func.attr == "insert"
                and isinstance(func.value, ast.Attribute)
                and func.value.attr == "path"
                and isinstance(func.value.value, ast.Name)
                and func.value.value.id == "sys"
            ):
                mark(node)

    if not drop:
        return source, []

    # 删掉 paths 引导之后，`import sys` / `from pathlib import Path` 若不再被引用就去掉。
    remaining = ast.parse("".join(line for i, line in enumerate(lines) if i not in drop))
    used = {node.id for node in ast.walk(remaining) if isinstance(node, ast.Name)}
    used |= {
        node.attr
        for node in ast.walk(remaining)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
    }

    removed: list[str] = []
    for node in ast.walk(remaining):
        if isinstance(node, ast.Import) and not isinstance(node, ast.ImportFrom):
            for alias in node.names:
                local = alias.asname or alias.name.split(".")[0]
                if local in {"sys"} and local not in used:
                    mark(node)
                    removed.append(f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom) and node.module == "pathlib":
            for alias in node.names:
                if alias.name == "Path" and "Path" not in used:
                    mark(node)
                    removed.append("from pathlib import Path")

    return "".join(line for i, line in enumerate(lines) if i not in drop), removed


def _inline_fixtures(source: str, fixtures) -> tuple[str, list[str]]:
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    replacements: list[tuple[int, int, str]] = []  # (start, end_exclusive, text)
    names_used: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "_fixtures":
            names = [alias.name for alias in node.names]
            names_used.extend(names)
            text = _fixture_block(names, fixtures)
            replacements.append((node.lineno - 1, node.end_lineno or node.lineno, text))

    if not replacements:
        return source, names_used

    out: list[str] = []
    cursor = 0
    for start, end, text in sorted(replacements):
        if start < cursor:  # pragma: no cover - 同一行不可能两个 import
            raise RuntimeError("夹具替换区间重叠")
        out.extend(lines[cursor:start])
        out.append(text)
        cursor = end
    out.extend(lines[cursor:])
    return "".join(out), names_used


def _strip_module_docstring_noise(source: str) -> str:
    """上游快照的 docstring 里带 "Scratch:" 前缀（内部注释，不进用户代码）。"""
    return re.sub(r'(?m)^("""|\'\'\')Scratch:\s*', r"\1", source, count=1)


def _executable_only(source: str) -> str:
    """把注释与 docstring 挖空，只留可执行代码；仅供兜底禁用词检查使用。

    内核回归语料（v0.1.2 起）的 case docstring 会说明出处、以文字提到
    `_fixtures.py`（如 sil1209-eq-beeswarm-basic）；文字不构成磁盘依赖，
    子串检查不该把它算进去（SIL-1251）。返回的源码本身不受影响。
    """
    lines = source.splitlines(keepends=True)

    def blank(r0: int, c0: int, r1: int, c1: int) -> None:
        if r0 == r1:
            line = lines[r0 - 1]
            lines[r0 - 1] = line[:c0] + " " * (c1 - c0) + line[c1:]
            return
        lines[r0 - 1] = lines[r0 - 1][:c0] + " " * (len(lines[r0 - 1]) - c0)
        for i in range(r0, r1 - 1):  # 0-based：行号 r0+1 .. r1-1 整行挖空
            lines[i] = " " * len(lines[i])
        lines[r1 - 1] = " " * c1 + lines[r1 - 1][c1:]

    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT:
            (r0, c0), (r1, c1) = tok.start, tok.end
            blank(r0, c0, r1, c1)

    for node in ast.walk(ast.parse(source)):
        if not isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            continue
        body = node.body
        if (
            body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            doc = body[0]
            blank(doc.lineno, doc.col_offset, doc.end_lineno, doc.end_col_offset)

    return "".join(lines)


def editor_source(case_dir: Path, fixtures) -> tuple[str, list[str]]:
    """返回（编辑器源码, 被内联的夹具名）。"""
    source = (case_dir / "plot.py").read_text(encoding="utf-8")
    source = _strip_module_docstring_noise(source)
    source, _ = _drops_path_bootstrap(source)
    source, fixtures_used = _inline_fixtures(source, fixtures)

    # 兜底：三条规则的结果必须真的成立，且语法合法。检查对象是可执行代码
    # （注释与 docstring 先挖空，见 `_executable_only`）。
    executable = _executable_only(source)
    for forbidden in ("_fixtures", "__file__", "sys.path"):
        if forbidden in executable:
            raise RuntimeError(f"{case_dir.name}: 转换后仍含 {forbidden!r}")
    ast.parse(source)
    return source, fixtures_used


def needs_for(source: str, family: str) -> list[str]:
    """编辑器运行时需要预加载的包：numpy 总是需要，contour 族额外要 contourpy。"""
    needs = ["numpy"]
    imports = {
        node.module.split(".")[0]
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom) and node.module
    }
    imports |= {
        alias.name.split(".")[0]
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    if "contourpy" in imports:
        needs.append("contourpy")
    # 懒加载看不见：内核在 `geom_contour` 内部才 import contourpy。
    if ("contour" in family or "geom_contour" in source) and "contourpy" not in needs:
        needs.append("contourpy")
    return needs


def geoms_for(source: str) -> list[str]:
    """提取几何对象（保序去重）。

    三种写法都认：
    - 语法层调用 `geom_point(...)`；
    - spec dict（新版 case）`{"geom": "point"}`；
    - 裸 grob / gtable 快照没有几何对象，返回空。
    """
    seen: dict[str, None] = {}
    for match in re.finditer(r"\bgeom_([a-z0-9_]+)\s*\(", source):
        seen.setdefault("geom_" + match.group(1), None)
    for match in re.finditer(r"""["']geom["']\s*:\s*["']([a-z0-9_]+)["']""", source):
        seen.setdefault("geom_" + match.group(1), None)
    return list(seen)


def family_label(family: str, labels: dict[str, dict[str, str]]) -> dict[str, str]:
    entry = labels.get(family)
    if entry:
        return {"zh": entry["zh"], "en": entry["en"]}
    # 未登记的族用 API 名兜底，不编造中文。
    return {"zh": family, "en": family.replace("-", " ").replace("_", " ")}


def has_cjk(text: str) -> bool:
    return bool(_CJK.search(text or ""))
