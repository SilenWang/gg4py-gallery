"""`pixi run build` 的收口：校验 `dist/` 的产物口径，并打印摘要。

数据与站点分别由 `build:data` / `build:site` 产出（pixi 的 depends-on 保证顺序）；
这里只做完整性检查，不重复生成任何一个字节。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
EXPECTED_CASES = 611


def main() -> int:
    required = [
        DIST / "index.html",
        DIST / "_headers",
        DIST / "assets" / "app.js",
        DIST / "assets" / "app.css",
        DIST / "assets" / "fonts" / "roboto-latin.woff2",
        DIST / "assets" / "fonts" / "roboto-mono-latin.woff2",
        DIST / "assets" / "fonts" / "noto-sans-cjk-sc-subset.woff2",
        DIST / "data" / "gallery.json",
        DIST / "data" / "gallery-index.json",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    if missing:
        print("缺少产物：" + ", ".join(missing), file=sys.stderr)
        return 1

    gallery = json.loads((DIST / "data" / "gallery.json").read_text(encoding="utf-8"))
    cases = gallery.get("cases", [])
    index = json.loads((DIST / "data" / "gallery-index.json").read_text(encoding="utf-8"))
    ir_files = list((DIST / "data" / "ir").glob("*.cbor"))
    thumbs = list((DIST / "data" / "thumb").glob("*.svg"))
    problems = []
    if len(cases) != EXPECTED_CASES:
        problems.append(f"gallery.json {len(cases)} 条 ≠ {EXPECTED_CASES}")
    if len(index.get("cases", [])) != EXPECTED_CASES:
        problems.append(f"gallery-index.json {len(index.get('cases', []))} 条 ≠ {EXPECTED_CASES}")
    if [item.get("id") for item in cases] != [item.get("id") for item in index.get("cases", [])]:
        problems.append("gallery-index.json 与 gallery.json 的 case 顺序不一致")
    if any(item.get("code") for item in index.get("cases", [])):
        problems.append("gallery-index.json 不应携带编辑器源码")
    if any(not str(item.get("code", "")).strip() for item in cases):
        problems.append("gallery.json 有 case 的编辑器源码为空")
    origins = [item.get("origin") for item in cases]
    if origins.count("kernel") != 532 or origins.count("local") != 79:
        problems.append(
            f"case 来源 {origins.count('kernel')} kernel / {origins.count('local')} local ≠ 532 / 79"
        )
    if len(ir_files) != EXPECTED_CASES:
        problems.append(f"IR {len(ir_files)} 个 ≠ {EXPECTED_CASES}")
    if len(thumbs) != EXPECTED_CASES:
        problems.append(f"缩略图 {len(thumbs)} 个 ≠ {EXPECTED_CASES}")

    ir_bytes = sum(path.stat().st_size for path in ir_files)
    thumb_bytes = sum(path.stat().st_size for path in thumbs)
    headers = (DIST / "_headers").read_text(encoding="utf-8")
    for header in (
        "Cross-Origin-Opener-Policy: same-origin",
        "Cross-Origin-Embedder-Policy: require-corp",
    ):
        if header not in headers:
            problems.append(f"_headers 缺少 {header}")
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    print(
        f"dist: {len(cases)} cases · IR {ir_bytes / 1e6:.2f} MB · "
        f"缩略图 {thumb_bytes / 1e6:.2f} MB · "
        f"gallery.json {(DIST / 'data' / 'gallery.json').stat().st_size / 1e6:.2f} MB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
