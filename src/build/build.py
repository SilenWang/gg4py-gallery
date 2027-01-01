"""`pixi run build` 的收口：校验 `dist/` 的产物口径，并打印摘要。

数据与站点分别由 `build:data` / `build:site` 产出（pixi 的 depends-on 保证顺序）；
这里只做完整性检查，不重复生成任何一个字节。SIL-1393 起还校验指南产线：
`build:guides` 的 guides.json / syntax.json 必须存在、族集合与 gallery.json 一致、
variants 不悬空、syntax documents 与内核 manifest 同序且每条有非空 content 正文、
三个文件的 catalogVersion 同值。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_guides  # noqa: E402
import case_source  # noqa: E402
from build_data import kernel_root  # noqa: E402


def case_count() -> int:
    """图库口径的案例数：`docs/cases/` 里带 `meta.toml` 的目录（SIL-1172）。"""
    cases_dir = ROOT / "docs" / "cases"
    return len([path for path in cases_dir.iterdir() if (path / "meta.toml").is_file()])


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
        DIST / "data" / "guides.json",
        DIST / "data" / "syntax.json",
        DIST / "robots.txt",
        DIST / "sitemap.xml",
        DIST / "llms.txt",
        DIST / "llms-full.txt",
        DIST / "assets" / "og" / "og-cover.png",
    ]
    missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
    if missing:
        print("缺少产物：" + ", ".join(missing), file=sys.stderr)
        return 1

    gallery = json.loads((DIST / "data" / "gallery.json").read_text(encoding="utf-8"))
    cases = gallery.get("cases", [])
    ir_files = list((DIST / "data" / "ir").glob("*.cbor"))
    thumbs = list((DIST / "data" / "thumb").glob("*.svg"))
    problems = []
    expected = case_count()
    if expected < case_source.BASELINE_CASES:
        problems.append(f"docs/cases 只有 {expected} 条 < 基线 {case_source.BASELINE_CASES}")
    if len(cases) != expected:
        problems.append(f"gallery.json {len(cases)} 条 ≠ docs/cases {expected}")
    if len(ir_files) != expected:
        problems.append(f"IR {len(ir_files)} 个 ≠ docs/cases {expected}")
    if len(thumbs) != expected:
        problems.append(f"缩略图 {len(thumbs)} 个 ≠ docs/cases {expected}")
    # 目录改名/删一条而产物没重建时，条数可能对得上，id 集合不会。
    case_ids = {
        path.name
        for path in (ROOT / "docs" / "cases").iterdir()
        if (path / "meta.toml").is_file()
    }
    gallery_ids = {str(item.get("id")) for item in cases}
    if gallery_ids != case_ids:
        missing = sorted(case_ids - gallery_ids)[:5]
        extra = sorted(gallery_ids - case_ids)[:5]
        problems.append(f"gallery.json 与 docs/cases 的 id 不一致：缺 {missing} 多 {extra}")

    ir_bytes = sum(path.stat().st_size for path in ir_files)
    thumb_bytes = sum(path.stat().st_size for path in thumbs)
    headers = (DIST / "_headers").read_text(encoding="utf-8")
    for header in (
        "Cross-Origin-Opener-Policy: same-origin",
        "Cross-Origin-Embedder-Policy: require-corp",
    ):
        if header not in headers:
            problems.append(f"_headers 缺少 {header}")

    # SIL-1393：指南产线门禁（guides.json / syntax.json / catalogVersion）。
    guides = json.loads((DIST / "data" / "guides.json").read_text(encoding="utf-8"))
    syntax = json.loads((DIST / "data" / "syntax.json").read_text(encoding="utf-8"))
    guide_families = guides.get("families", [])
    if len(guide_families) != build_guides.GUIDE_FAMILIES:
        problems.append(
            f"guides.json 族数 {len(guide_families)} ≠ {build_guides.GUIDE_FAMILIES}"
        )
    gallery_family_keys = {str(item.get("key")) for item in gallery.get("families", [])}
    guide_family_keys = {str(item.get("key")) for item in guide_families}
    if guide_family_keys != gallery_family_keys:
        missing = sorted(gallery_family_keys - guide_family_keys)[:5]
        extra = sorted(guide_family_keys - gallery_family_keys)[:5]
        problems.append(f"guides 与 gallery.json 的族集合不一致：缺 {missing} 多 {extra}")
    case_family = {str(item.get("id")): item.get("family") for item in cases}
    for item in guide_families:
        key = str(item.get("key"))
        for case_id in item.get("variants", []):
            owner = case_family.get(str(case_id))
            if owner is None:
                problems.append(f"指南 {key}：variant {case_id} 不在 gallery")
            elif owner != key:
                problems.append(f"指南 {key}：variant {case_id} 属于族 {owner}")
    manifest_path = kernel_root() / "docs" / "guide" / "manifest.json"
    if not manifest_path.is_file():
        problems.append(f"内核 manifest 缺失：{manifest_path}")
    else:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if [doc.get("id") for doc in syntax.get("documents", [])] != [
            doc.get("id") for doc in manifest.get("documents", [])
        ]:
            problems.append("syntax.json 的 documents 与内核 manifest 不一致（条数或顺序）")
        for doc in syntax.get("documents", []):
            content = doc.get("content")
            if not isinstance(content, str) or not content.strip():
                problems.append(f"syntax.json document {doc.get('id')!r} 缺非空 content 正文")
    version = gallery.get("catalogVersion")
    if not version:
        problems.append("gallery.json 缺 catalogVersion（build:guides 没跑）")
    else:
        if guides.get("catalogVersion") != version:
            problems.append("catalogVersion：guides.json 与 gallery.json 不一致")
        if syntax.get("catalogVersion") != version:
            problems.append("catalogVersion：syntax.json 与 gallery.json 不一致")

    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    print(
        f"dist: {len(cases)} cases · IR {ir_bytes / 1e6:.2f} MB · "
        f"缩略图 {thumb_bytes / 1e6:.2f} MB · "
        f"gallery.json {(DIST / 'data' / 'gallery.json').stat().st_size / 1e6:.2f} MB · "
        f"guides {len(guide_families)} 族 · syntax {len(syntax.get('documents', []))} docs · "
        f"catalogVersion {version}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
