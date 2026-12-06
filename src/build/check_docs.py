"""`pixi run docs:check`：README 与 docs 分篇的链接、命名与命令口径校验。

只读本仓库文件，不联网。检查项：

1. 分篇文件名是小写短横线（`^[a-z0-9]+(-[a-z0-9]+)*\\.md$`）；
2. 每篇有一个 H1，且 H1 后的第一段非空（读者能从中得到什么；语言切换行不算说明段）；
3. 相对链接目标存在（外链、`mailto:`、mention 与纯锚点跳过）；
4. 文档里不出现绕过 pixi 的包管理命令（`npm install` / `pip install` / `npx` 等）；
5. 中英两版 README 的索引都覆盖 `docs/` 顶层的每个分篇；
6. 中英两版 README 的前几行里，互相有目标为另一版文件的 Markdown 语言切换链接。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
#: 顶层文档入口：默认英文 README 与中文版，两版都要有索引与语言切换链接。
ENTRY = ROOT / "README.md"
ZH_ENTRY = ROOT / "README.zh-CN.md"
ENTRIES = (ENTRY, ZH_ENTRY)

LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
H1 = re.compile(r"^#\s+(.+)$")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE = re.compile(r"^```")
#: 语言切换链接必须出现在文件前几行（H1、空行、切换行）。
SWITCH_WINDOW = 5
FORBIDDEN = (
    "npm install",
    "npm ci",
    "npm run",
    "npx ",
    "pip install",
    "pip3 install",
    "cargo install",
    "conda install",
    "yarn add",
    "pnpm add",
)
#: 站内展示的 gg4py 安装命令属于页面文案，不是本仓库的开发指引。
FORBIDDEN_ALLOW = ("pip install gg4py",)


def markdown_files() -> list[Path]:
    """两版 README + docs 顶层的 md（`docs/cases/` 是数据，不是文档）。"""
    return [*ENTRIES, *sorted(p for p in DOCS.glob("*.md") if p.is_file())]


def body_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def is_language_switch_line(text: str) -> bool:
    """整行只由 Markdown 链接与分隔符组成（如 `[English](README.md) | [简体中文](README.zh-CN.md)`）。"""
    if not LINK.search(text):
        return False
    return not LINK.sub("", text).strip(" \t|·/,-–—")


def first_paragraph(lines: list[str]) -> str:
    """H1 之后的第一段正文（跳过空行、后续标题与语言切换行）。"""
    seen_h1 = False
    paragraph: list[str] = []
    for line in lines:
        if not seen_h1:
            seen_h1 = bool(H1.match(line))
            continue
        text = line.strip()
        if not text:
            if paragraph:
                break
            continue
        if text.startswith("#") or text.startswith("```"):
            break
        if not paragraph and is_language_switch_line(text):
            continue
        paragraph.append(text)
    return " ".join(paragraph)


def check_names(path: Path, problems: list[str]) -> None:
    if path in ENTRIES:
        return
    if not SLUG.match(path.stem):
        problems.append(f"{path.relative_to(ROOT)}: 文件名不是小写短横线")


def check_heading(path: Path, problems: list[str]) -> None:
    lines = body_lines(path)
    if not any(H1.match(line) for line in lines):
        problems.append(f"{path.relative_to(ROOT)}: 缺少 H1")
        return
    if not first_paragraph(lines):
        problems.append(f"{path.relative_to(ROOT)}: H1 后没有说明段落")


def check_links(path: Path, problems: list[str]) -> None:
    for line_number, line in enumerate(body_lines(path), start=1):
        for target in LINK.findall(line):
            if target.startswith(("http://", "https://", "mailto:", "mention://", "#")):
                continue
            local = target.split("#", 1)[0]
            if not local:
                continue
            resolved = (path.parent / local).resolve()
            if not resolved.exists():
                problems.append(
                    f"{path.relative_to(ROOT)}:{line_number}: 链接目标不存在：{target}"
                )


def check_commands(path: Path, problems: list[str]) -> None:
    in_fence = False
    for line_number, line in enumerate(body_lines(path), start=1):
        if FENCE.match(line.strip()):
            in_fence = not in_fence
            continue
        if not in_fence:
            continue
        stripped = line.strip().lstrip("$ ").strip()
        allowed = any(phrase in stripped for phrase in FORBIDDEN_ALLOW)
        for phrase in FORBIDDEN:
            if not allowed and stripped.startswith(phrase):
                problems.append(
                    f"{path.relative_to(ROOT)}:{line_number}: 绕过 pixi 的命令：{phrase}"
                )


def check_index(files: list[Path], problems: list[str]) -> None:
    sections = [path for path in files if path not in ENTRIES]
    for entry in ENTRIES:
        text = entry.read_text(encoding="utf-8")
        for path in sections:
            link = f"docs/{path.name}"
            if link not in text:
                problems.append(f"{entry.relative_to(ROOT)}: 索引缺少 {link}")


def check_language_switch(problems: list[str]) -> None:
    """两版 README 的前几行里，必须有一条指向另一版文件的 Markdown 链接。"""
    for entry, other in ((ENTRY, ZH_ENTRY), (ZH_ENTRY, ENTRY)):
        targets = [
            target
            for line in body_lines(entry)[:SWITCH_WINDOW]
            for target in LINK.findall(line)
        ]
        if other.name not in targets:
            problems.append(
                f"{entry.relative_to(ROOT)}: 前 {SWITCH_WINDOW} 行缺少指向 {other.name} 的语言切换链接"
            )


def main() -> int:
    files = markdown_files()
    problems: list[str] = []
    for path in files:
        check_names(path, problems)
        check_heading(path, problems)
        check_links(path, problems)
        check_commands(path, problems)
    check_index(files, problems)
    check_language_switch(problems)

    if problems:
        print(f"docs:check 失败（{len(problems)} 项）：", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    sections = len([path for path in files if path not in ENTRIES])
    print(f"docs:check 通过 · {sections} 篇分篇 · 链接、命名与命令口径均符合约定")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
