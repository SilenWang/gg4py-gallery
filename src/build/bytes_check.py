"""`pixi run bytes:check`：图库首屏传输预算（技术方案 §11）。

首屏 = 打开 `/` 且不滚动、不点卡片时要下载的全部字节：

| 资源 | 压缩口径 |
| --- | --- |
| `index.html` | brotli q11 |
| `assets/app.css` / `assets/app.js` | brotli q11 |
| `assets/fonts/*.woff2` | 已压缩，按原始字节 |
| `data/gallery.json` | brotli q11 |

缩略图是 `loading="lazy"` 的（技术方案 §4.4），不计入首屏。

预算 500 KB；超出即失败，并逐项打印明细。
"""

from __future__ import annotations

import sys
from pathlib import Path

import brotli

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
BUDGET = 500 * 1024

TEXT_ASSETS = ("index.html", "assets/app.css", "assets/app.js", "data/gallery.json")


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

    return 0 if total_wire <= BUDGET else 1


if __name__ == "__main__":
    sys.exit(main())
