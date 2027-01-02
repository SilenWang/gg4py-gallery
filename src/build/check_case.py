"""`pixi run check:case <case-id>`（SIL-1479）：单案例改动的轻量门禁。

每个「重写解读 + 删 plot.py 开头 docstring」的 PR 只改两个文件，全量
`pixi run check`（浏览器、像素对拍、MCP 冒烟）跟这两行文本无关，跑三遍太贵。
把这类改动能踩的坑都收进一条命令：

1. 改动面：相对 main 只有 `docs/cases/<case>/{meta.toml,plot.py}` 两个文件；
2. notes 规则：只有 `notes` 变了；2–4 句、≤160 字；无 URL / 实现口径 /
   英文 API 词 / 色值；不引入新的 CJK 字形（首屏 512000 B 预算只剩 ~1.6 KB，
   一个新字 ≈ 250 B，新增字形会把 `bytes:check` 顶爆）；
3. plot.py：等于 main 的 plot.py 只删掉开头模块 docstring（代码一字不动）；
4. IR：删 docstring 不改出图 —— 该 case 的 IR 与 main 上同 case 的 IR 逐字节一致。

用法：`pixi run check:case <case-id>`（依赖 `build:data`，会先重建 `dist/`）。
PR 存在且 `gh` 可用时顺带核对 PR 标题 `SIL-1479 <case>: …`（PR 还没开则只提示）。
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "build"))

import emit_fonts  # noqa: E402

DIST = ROOT / "dist"
CASES = ROOT / "docs" / "cases"
KERNEL_SRC = ROOT / ".cache" / "gg4py" / "src"

#: notes（解读）的长度口径：2–4 句、60–160 字（与子任务口径一致）。
NOTES_MAX_CHARS = 160
NOTES_MIN_CHARS = 40
SENTENCE_ENDS = "。！？"

#: 实现口径 / API 词：中文解读里不该出现（SIL-1175 的同一口径）。
FORBIDDEN_TOKENS = (
    "复刻",
    "口径",
    "降级",
    "对拍",
    "内核",
    "ggcore",
    "theme_",
    "seed",
    "default_rng",
    "stat-",
    "stat_",
    "scale-",
    "scale_",
    "geom-",
    "geom_",
    "coord-",
    "coord_",
    "facet-",
    "facet_",
    "guide-",
    "guide_",
    "0x",
)
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b")
URLISH = re.compile(r"https?://|www\.", re.IGNORECASE)

EXPECTED_FILES = ("meta.toml", "plot.py")


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return result.stdout


def base_commit() -> str:
    """改动比较的基线：origin/main（没有就 main）与 HEAD 的 merge-base。"""
    for ref in ("origin/main", "main"):
        probe = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", ref],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return git("merge-base", "HEAD", ref).strip() or git("rev-parse", "HEAD").strip()
    raise SystemExit("check:case 需要 main：先 `git fetch origin`")


def strip_module_docstring(text: str) -> tuple[str, int]:
    """把模块开头的 docstring（及紧随的空行）删掉，返回（新文本, 删掉的行数）。

    只认「独立成行的三引号 docstring」：docstring 必须在第 1 行起、整行独占，
    否则抛 ValueError（这类文件不在本批的改动范围内）。
    """
    tree = ast.parse(text)
    body = tree.body
    if not (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        return text, 0
    node = body[0]
    lines = text.splitlines(keepends=True)
    start, end = node.lineno - 1, node.end_lineno
    first, last = lines[start], lines[end - 1]
    if node.col_offset != 0 or first[:1].isspace():
        raise ValueError("docstring 不是从行首开始")
    tail = last[node.end_col_offset :].strip()
    if tail:
        raise ValueError(f"docstring 结束行还有别的内容：{tail!r}")
    rest = lines[:start] + lines[end:]
    while rest and not rest[0].strip():
        rest.pop(0)
    return "".join(rest), end - start


def notes_errors(notes: str, base_notes: str, title: str) -> list[str]:
    """notes（中文解读）的内容自检：字数、句数、禁词、URL、色值。"""
    errors: list[str] = []
    clean = notes.strip()
    if clean == base_notes.strip():
        errors.append("notes 与 main 相同：解读没有重写")
    if clean == title.strip():
        errors.append("notes 与 title 相同：只重复了标题")
    if len(clean) > NOTES_MAX_CHARS:
        errors.append(f"notes {len(clean)} 字 > 上限 {NOTES_MAX_CHARS}")
    if len(clean) < NOTES_MIN_CHARS:
        errors.append(f"notes 只有 {len(clean)} 字 < 下限 {NOTES_MIN_CHARS}（要讲清基本元素/内容/适用场景）")
    sentences = sum(clean.count(mark) for mark in SENTENCE_ENDS)
    if sentences < 2:
        errors.append(f"notes 只有 {sentences} 句（口径 2–4 句）")
    if len(clean) >= NOTES_MIN_CHARS and not any(emit_fonts._needs_cjk(ch) for ch in clean):
        errors.append("notes 里没有中文：解读要写成中文散文")
    if URLISH.search(clean):
        errors.append("notes 里出现 URL（来源链接由 source 字段渲染）")
    if HEX_COLOUR.search(clean):
        errors.append(f"notes 里出现色值 {HEX_COLOUR.search(clean).group(0)}（中文解读不写 hex）")
    lowered = clean.lower()
    for token in FORBIDDEN_TOKENS:
        if token.lower() in lowered:
            errors.append(f"notes 里出现实现口径词 {token!r}")
    return errors


def new_cjk_glyphs(case: str, notes: str, base_notes: str) -> tuple[list[str], list[str]]:
    """相对「改动前」（当前 dist 去掉该 case 新 notes + 该 case 旧 notes）的新增/消失 CJK 字形。

    首屏 512000 B 预算只剩 ~1.6 KB，新增 CJK 字形（≈250 B/字）会把
    `bytes:check` 顶爆；消失的字形会让子集缩小，是好事。
    """
    gallery_path = DIST / "data" / "gallery.json"
    data = json.loads(gallery_path.read_text(encoding="utf-8"))
    chars: set[str] = set()

    # 只把该 case 的 `insight`（= notes 渲染出来的那段）排除掉：标题、描述、features
    # 里的字都还在语料里（例：「蝴蝶」「镜像」出现在标题里，不该算新字形）。
    def walk_without_insight(node: object) -> None:
        if isinstance(node, str):
            chars.update(node)
        elif isinstance(node, dict):
            for key, value in node.items():
                if key == "insight" and node.get("id") == case:
                    continue
                walk_without_insight(value)
        elif isinstance(node, list):
            for value in node:
                walk_without_insight(value)

    walk_without_insight(data)
    chars |= emit_fonts._code_strings()
    chars |= emit_fonts._ir_strings()
    chars |= emit_fonts._thumb_strings()
    chars |= emit_fonts._file_strings(
        "web/index.html",
        "src/site/i18n.ts",
        "src/build/family_labels.py",
        "src/build/title_heads.py",
    )
    others = {ch for ch in chars if emit_fonts._needs_cjk(ch)}
    notes_cjk = {ch for ch in notes if emit_fonts._needs_cjk(ch)}
    base_cjk = {ch for ch in base_notes if emit_fonts._needs_cjk(ch)}
    before = others | base_cjk
    after = others | notes_cjk
    return sorted(after - before), sorted(before - after)


def case_ir(case_dir: Path) -> bytes:
    """按 `build_data.py` 的同一口径（`load_plot` 不传 metrics、`build_scene` 传
    `TableMetrics`）算出该案例的 IR 字节。"""
    sys.path.insert(0, str(KERNEL_SRC))
    from ggcore import ir  # noqa: PLC0415
    from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
    from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415

    return ir.encode(build_scene(load_plot(case_dir), metrics=default_metrics()))


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def check(case: str) -> int:
    case_dir = CASES / case
    if not (case_dir / "meta.toml").is_file() or not (case_dir / "plot.py").is_file():
        print(f"✘ 没有这个 case：docs/cases/{case}/{{meta.toml,plot.py}} 不存在", file=sys.stderr)
        return 1
    mb = base_commit()
    failures: list[str] = []

    # 1) 改动面 --------------------------------------------------------------
    changed = set(git("diff", "--name-only", mb).split())
    changed |= set(git("ls-files", "--others", "--exclude-standard").split())
    expected = {f"docs/cases/{case}/{name}" for name in EXPECTED_FILES}
    extra = sorted(changed - expected)
    missing = sorted(expected - changed)
    if extra or missing:
        if extra:
            failures.append("改动面超出这 2 个文件：" + ", ".join(extra))
        if missing:
            failures.append("这两个文件里还有没改的：" + ", ".join(missing))
        print("  ✘ 改动面：" + ", ".join(sorted(changed)) if changed else "  ✘ 改动面：空")
    else:
        print(f"  ✓ 改动面：恰好 {case}/{{meta.toml,plot.py}}")

    # 2) meta.toml + notes ---------------------------------------------------
    base_meta_text = git("show", f"{mb}:docs/cases/{case}/meta.toml")
    base_meta = tomllib.loads(base_meta_text)
    cur_meta = tomllib.loads((case_dir / "meta.toml").read_text(encoding="utf-8"))
    if [key for key in set(base_meta) | set(cur_meta) if key != "notes" and base_meta.get(key) != cur_meta.get(key)]:
        diff_keys = sorted(
            key for key in set(base_meta) | set(cur_meta)
            if key != "notes" and base_meta.get(key) != cur_meta.get(key)
        )
        failures.append("meta.toml 除 notes 外还被改了：" + ", ".join(diff_keys))
        print("  ✘ meta.toml：" + ", ".join(diff_keys))
    else:
        print("  ✓ meta.toml：只有 notes 变了")
    notes = str(cur_meta.get("notes", ""))
    base_notes = str(base_meta.get("notes", ""))
    title = str(cur_meta.get("title", case))
    errors = notes_errors(notes, base_notes, title)
    if errors:
        failures += errors
        for line in errors:
            print("  ✘ notes：" + line)
    else:
        sentences = sum(notes.count(mark) for mark in SENTENCE_ENDS)
        print(f"  ✓ notes：{len(notes.strip())} 字 / {sentences} 句；无 URL / 实现口径 / API 词 / 色值")

    # 3) plot.py：只删开头 docstring ------------------------------------------
    base_plot = git("show", f"{mb}:docs/cases/{case}/plot.py")
    cur_plot = (case_dir / "plot.py").read_text(encoding="utf-8")
    try:
        expected_plot, removed = strip_module_docstring(base_plot)
    except (ValueError, SyntaxError) as error:
        failures.append(f"main 的 plot.py 解析失败：{error}")
        print(f"  ✘ plot.py：main 侧解析失败（{error}）")
    else:
        if cur_plot == base_plot:
            failures.append("plot.py 没改：开头 docstring 还没删")
            print("  ✘ plot.py：没改（开头 docstring 还在）")
        elif cur_plot != expected_plot:
            failures.append("plot.py 与「main 删掉开头 docstring」不一致（动了别的行）")
            print("  ✘ plot.py：不是「只删开头 docstring」的等价结果")
        else:
            print(f"  ✓ plot.py：= main 删掉开头 docstring（删 {removed} 行），其余一字未动")

    # 4) IR：与 main 上同 case 的 IR 逐字节一致 ---------------------------------
    ir_path = DIST / "data" / "ir" / f"{case}.cbor"
    if not ir_path.is_file():
        failures.append(f"缺少 {ir_path.relative_to(ROOT)}：先跑 `pixi run build:data`")
        print("  ✘ IR：dist 里没有该 case 的 IR")
    else:
        cur_ir = ir_path.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_case = Path(tmp) / case
            shutil.copytree(case_dir, tmp_case)
            (tmp_case / "plot.py").write_text(base_plot, encoding="utf-8")
            (tmp_case / "meta.toml").write_text(base_meta_text, encoding="utf-8")
            base_ir = case_ir(tmp_case)
        if sha256(cur_ir) != sha256(base_ir):
            failures.append("IR 与 main 不一致：删 docstring 不该改出图")
            print(f"  ✘ IR：head {sha256(cur_ir)[:12]}… ≠ main {sha256(base_ir)[:12]}…")
        else:
            print(f"  ✓ IR：与 main 逐字节一致（sha256 {sha256(cur_ir)[:12]}…，{len(cur_ir)} B）")

    # 5) 新 CJK 字形（首屏预算） -------------------------------------------------
    if (DIST / "data" / "gallery.json").is_file():
        new_glyphs, dropped = new_cjk_glyphs(case, notes, base_notes)
        if new_glyphs:
            failures.append(
                f"notes 引入 {len(new_glyphs)} 个新 CJK 字形：{''.join(new_glyphs)}"
                "（首屏 512000 B 预算只剩 ~1.6 KB，每个新字 ≈ 250 B，bytes:check 会失败）"
            )
            print(f"  ✘ 新字形：{len(new_glyphs)} 个 → {''.join(new_glyphs)}")
        else:
            extra_drop = f"；消失 {len(dropped)} 个（子集变小）" if dropped else ""
            print(f"  ✓ 新字形：0 个（CJK 子集不增大{extra_drop}）")

    # 6) PR 标题（有 gh 且已开 PR 时核对；没开就只提醒） ---------------------------
    title_prefix = f"SIL-1479 {case}:"
    if shutil.which("gh"):
        pr = subprocess.run(
            ["gh", "pr", "view", "--json", "title,state,url"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if pr.returncode == 0:
            payload = json.loads(pr.stdout)
            if not str(payload.get("title", "")).startswith(title_prefix):
                failures.append(
                    f"PR 标题应以 {title_prefix!r} 开头，现为 {payload.get('title')!r}"
                )
                print(f"  ✘ PR 标题：{payload.get('title')!r}")
            else:
                print(f"  ✓ PR 标题：{payload['title']}（{payload.get('state')}）")
        else:
            print(f"  · PR 还没开：标题要用 `{title_prefix} 重写解读并移除 plot.py 开头注释`")
    else:
        print(f"  · 没有 gh：PR 标题记得用 `{title_prefix} 重写解读并移除 plot.py 开头注释`")

    if failures:
        print(f"\n✘ check:case {case} 未通过（{len(failures)} 项）", file=sys.stderr)
        for line in failures:
            print("  - " + line, file=sys.stderr)
        return 1
    print(f"\n✔ check:case {case} 全绿")
    return 0


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print("用法：pixi run check:case <case-id>", file=sys.stderr)
        return 1
    return check(sys.argv[1])


if __name__ == "__main__":
    raise SystemExit(main())
