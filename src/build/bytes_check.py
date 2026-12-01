"""`pixi run bytes:check`：图库首屏与编辑器 boot 两条传输预算（技术方案 §11）。

首屏 = 打开 `/` 且不滚动、不点卡片时要下载的全部字节：

| 资源 | 压缩口径 |
| --- | --- |
| `index.html` | brotli q11 |
| `assets/app.css` / `assets/app.js` | brotli q11 |
| `assets/fonts/*.woff2` | 已压缩，按原始字节 |
| `data/gallery.json` | brotli q11 |

缩略图是 `loading="lazy"` 的（技术方案 §4.4），不计入首屏。

编辑器 boot = 第一次点「运行」到 Pyodide 可用、Numpy 尚未加载时的字节：
`dist/runtime/manifest.json` 里的运行时核心 + lock + `gg4py.tar`，加上按需
`import()` 的 `assets/editor.js`（CodeMirror）与 worker。轮子按需加载，不计入。

预算：首屏 500 KB / 编辑器 boot 7 MB；超出即失败，逐项打印明细。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import brotli

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
BUDGET = 500 * 1024
EDITOR_BUDGET = 7 * 1024 * 1024
RUNTIME_MANIFEST = DIST / "runtime" / "manifest.json"

TEXT_ASSETS = ("index.html", "assets/app.css", "assets/app.js", "data/gallery.json")
#: boot 到「Pyodide 可用」的运行时文件（与 build_runtime.py 的 BOOT_FILES 同一口径）。
RUNTIME_BOOT_FILES = (
    "pyodide/pyodide.mjs",
    "pyodide/pyodide.asm.mjs",
    "pyodide/pyodide.asm.wasm",
    "pyodide/python_stdlib.zip",
    "pyodide/pyodide-lock.json",
    "gg4py.tar",
)
#: 编辑器额外按需加载的站点资产。
EDITOR_ASSETS = ("assets/editor.js", "assets/worker.js")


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


def editor_boot_rows() -> list[tuple[str, int, int]]:
    rows = runtime_boot_rows()
    for name in EDITOR_ASSETS:
        path = DIST / name
        if not path.is_file():
            raise SystemExit(f"缺少 {name}：先跑 `pixi run build:site`")
        rows.append((name, path.stat().st_size, wire_size(path)))
    return rows


def wire_size(path: Path) -> int:
    """线上字节：文本资源按 brotli q11 估算，预压缩过的字体按原大小。"""
    if path.suffix == ".woff2":
        return path.stat().st_size
    return len(brotli.compress(path.read_bytes(), quality=11))


def main() -> int:
    missing = [name for name in TEXT_ASSETS if not (DIST / name).is_file()]
    missing += [
        str(path.relative_to(ROOT))
        for path in sorted((DIST / "assets" / "fonts").glob("*.woff2"))
        if not path.is_file()
    ]
    if missing:
        print("缺少产物：" + ", ".join(missing), file=sys.stderr)
        return 1

    rows: list[tuple[str, int, int]] = []
    for name in TEXT_ASSETS:
        path = DIST / name
        rows.append((name, path.stat().st_size, wire_size(path)))
    for path in sorted((DIST / "assets" / "fonts").glob("*.woff2")):
        rows.append((f"assets/fonts/{path.name}", path.stat().st_size, path.stat().st_size))

    total_raw = sum(raw for _, raw, _ in rows)
    total_wire = sum(wire for _, _, wire in rows)

    print(f"{'资源':<34}{'原始':>10}{'线上':>10}")
    for name, raw, wire in rows:
        print(f"{name:<34}{raw / 1024:>9.1f}K{wire / 1024:>9.1f}K")
    print(f"{'合计':<34}{total_raw / 1024:>9.1f}K{total_wire / 1024:>9.1f}K")
    print(f"预算 {BUDGET / 1024:.0f} KB · {'通过' if total_wire <= BUDGET else '超出'}")

    print()
    print("编辑器 boot（Pyodide 核心 + lock + gg4py.tar + CodeMirror + worker）")
    editor_rows = editor_boot_rows()
    editor_raw = sum(raw for _, raw, _ in editor_rows)
    editor_wire = sum(wire for _, _, wire in editor_rows)
    print(f"{'资源':<34}{'原始':>10}{'线上':>10}")
    for name, raw, wire in editor_rows:
        print(f"{name:<34}{raw / 1024:>9.1f}K{wire / 1024:>9.1f}K")
    print(f"{'合计':<34}{editor_raw / 1024:>9.1f}K{editor_wire / 1024:>9.1f}K")
    print(
        f"预算 {EDITOR_BUDGET / 1024 / 1024:.0f} MB · "
        f"{'通过' if editor_wire <= EDITOR_BUDGET else '超出'}"
    )

    return 0 if total_wire <= BUDGET and editor_wire <= EDITOR_BUDGET else 1


if __name__ == "__main__":
    sys.exit(main())
