"""`pixi run bytes:check`：图库首屏与编辑器 boot 两条传输预算（技术方案 §11）。

首屏 = 打开 `/` 且不滚动、不点卡片时要下载的全部字节：

| 资源 | 压缩口径 |
| --- | --- |
| `index.html` | `.br` 预压缩产物（`build:br`，q11） |
| `assets/app.css` / `assets/app.js` | 同上 |
| `assets/fonts/*.woff2` | 已压缩，按原始字节（Roboto + CJK 子集） |
| `data/gallery.json` | 同上（`.br`） |

缩略图是 `loading="lazy"` 的（技术方案 §4.4），不计入首屏。

guide 页（`/guide.html`）是独立入口（SIL-1460）：`guide.html` + `assets/guide.js`
（共用 `assets/app.css` 与字体，已在首屏账本里）单独列账，不计入 `/` 首屏；
同样要求 `build:br` 产出 `.br` 并校验存在性。

编辑器 boot = 第一次点「运行」到 Pyodide 可用、Numpy 尚未加载时的字节：
`dist/runtime/manifest.json` 里的运行时核心 + lock + `gg4py.tar`，加上按需
`import()` 的 `assets/editor.js` 与 worker。轮子按需加载，不计入。

预算：首屏 500 KB / 编辑器 boot 7 MB；超出即失败，逐项打印明细。清单与
`build:br` 共用 `src/build/wire.py`，两边不会各写一份。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import wire  # noqa: E402

DIST = ROOT / "dist"
BUDGET = 500 * 1024
EDITOR_BUDGET = 7 * 1024 * 1024
RUNTIME_MANIFEST = DIST / "runtime" / "manifest.json"

#: boot 到「Pyodide 可用」的运行时文件（与 build_runtime.py 的 BOOT_FILES 同一口径）。
RUNTIME_BOOT_FILES = (
    "pyodide/pyodide.mjs",
    "pyodide/pyodide.asm.mjs",
    "pyodide/pyodide.asm.wasm",
    "pyodide/python_stdlib.zip",
    "pyodide/pyodide-lock.json",
    "gg4py.tar",
)


def runtime_boot_rows() -> list[tuple[str, int, int]]:
    """从 manifest 读运行时 boot 账本（wire 字节已在构建期按 br q11 算好）。"""
    if not RUNTIME_MANIFEST.is_file():
        raise SystemExit("缺少 dist/runtime/manifest.json：先跑 `pixi run build:runtime`")
    manifest = json.loads(RUNTIME_MANIFEST.read_text(encoding="utf-8"))
    table = {entry["file"]: entry for entry in manifest["files"]}
    table[manifest["archive"]["file"]] = manifest["archive"]
    rows: list[tuple[str, int, int]] = []
    for name in RUNTIME_BOOT_FILES:
        entry = table.get(name)
        if entry is None:
            raise SystemExit(f"运行时 manifest 缺少 {name}")
        rows.append((f"runtime/{name}", int(entry["bytes"]), int(entry["wire_bytes"])))
    return rows


def guide_rows() -> list[tuple[str, int, int]]:
    rows: list[tuple[str, int, int]] = []
    for name in wire.GUIDE_ASSETS:
        path = DIST / name
        if not path.is_file():
            raise SystemExit(f"缺少 {name}：先跑 `pixi run build:site`")
        if not wire.br_path(path).is_file():
            raise SystemExit(f"缺少预压缩产物 {name}.br：先跑 `pixi run build:br`")
        rows.append((name, path.stat().st_size, wire.wire_size(path)))
    guide_font = DIST / wire.GUIDE_FONT
    if guide_font.is_file():
        rows.append((wire.GUIDE_FONT, guide_font.stat().st_size, guide_font.stat().st_size))
    return rows


def editor_boot_rows() -> list[tuple[str, int, int]]:
    rows = runtime_boot_rows()
    missing = [name for name in wire.EDITOR_ASSETS if not (DIST / name).is_file()]
    if missing:
        raise SystemExit("缺少 " + ", ".join(missing) + "：先跑 `pixi run build:site`")
    stale = [name for name in wire.EDITOR_ASSETS if not wire.br_path(DIST / name).is_file()]
    if stale:
        raise SystemExit("缺少预压缩产物 " + ", ".join(stale) + "：先跑 `pixi run build:br`")
    for name in wire.EDITOR_ASSETS:
        path = DIST / name
        rows.append((name, path.stat().st_size, wire.wire_size(path)))
    return rows


def main() -> int:
    problems: list[str] = []

    first_screen = list(wire.FIRST_SCREEN) + [
        f"{wire.FONT_DIR}/{path.name}"
        for path in sorted((DIST / wire.FONT_DIR).glob(wire.FONT_GLOB))
        if f"{wire.FONT_DIR}/{path.name}" != wire.GUIDE_FONT
    ]
    missing = [name for name in first_screen if not (DIST / name).is_file()]
    if missing:
        print("缺少产物：" + ", ".join(missing), file=sys.stderr)
        return 1
    stale = [
        name
        for name in wire.FIRST_SCREEN
        if not wire.br_path(DIST / name).is_file()
    ]
    if stale:
        problems.append("缺少预压缩产物 " + ", ".join(stale) + "（先跑 `pixi run build:br`）")

    rows: list[tuple[str, int, int]] = []
    for name in wire.FIRST_SCREEN:
        path = DIST / name
        rows.append((name, path.stat().st_size, wire.wire_size(path)))
    for name in first_screen[len(wire.FIRST_SCREEN) :]:
        path = DIST / name
        rows.append((name, path.stat().st_size, path.stat().st_size))

    total_raw = sum(raw for _, raw, _ in rows)
    total_wire = sum(wire_bytes for _, _, wire_bytes in rows)

    print(f"{'资源':<40}{'原始':>11}{'线上':>11}")
    for name, raw, wire_bytes in rows:
        print(f"{name:<40}{raw / 1024:>10.1f}K{wire_bytes / 1024:>10.1f}K")
    print(f"{'合计':<40}{total_raw / 1024:>10.1f}K{total_wire / 1024:>10.1f}K")
    print(
        f"预算 {BUDGET / 1024:.0f} KB（{BUDGET} B）· "
        f"实测 {total_wire} B · {'通过' if total_wire <= BUDGET else '超出'}"
    )

    print()
    print("guide 页（独立入口；共用 app.css 与字体，不计入 / 首屏）")
    guide = guide_rows()
    guide_raw = sum(raw for _, raw, _ in guide)
    guide_wire = sum(wire_bytes for _, _, wire_bytes in guide)
    print(f"{'资源':<40}{'原始':>11}{'线上':>11}")
    for name, raw, wire_bytes in guide:
        print(f"{name:<40}{raw / 1024:>10.1f}K{wire_bytes / 1024:>10.1f}K")
    print(f"{'合计':<40}{guide_raw / 1024:>10.1f}K{guide_wire / 1024:>10.1f}K")

    print()
    print("编辑器 boot（Pyodide 核心 + lock + gg4py.tar + CodeMirror + worker）")
    editor_rows = editor_boot_rows()
    editor_raw = sum(raw for _, raw, _ in editor_rows)
    editor_wire = sum(wire_bytes for _, _, wire_bytes in editor_rows)
    print(f"{'资源':<40}{'原始':>11}{'线上':>11}")
    for name, raw, wire_bytes in editor_rows:
        print(f"{name:<40}{raw / 1024:>10.1f}K{wire_bytes / 1024:>10.1f}K")
    print(f"{'合计':<40}{editor_raw / 1024:>10.1f}K{editor_wire / 1024:>10.1f}K")
    print(
        f"预算 {EDITOR_BUDGET / 1024 / 1024:.0f} MB（{EDITOR_BUDGET} B）· "
        f"实测 {editor_wire} B · {'通过' if editor_wire <= EDITOR_BUDGET else '超出'}"
    )

    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    return 0 if total_wire <= BUDGET and editor_wire <= EDITOR_BUDGET else 1


if __name__ == "__main__":
    sys.exit(main())
