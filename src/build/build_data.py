"""`pixi run build:data`：532 条 case → `dist/data/{ir,thumb,gallery.json}`。

技术方案 §8。输入只有内核检出的 `docs/cases/<case>/{plot.py,meta.toml,expected.svg}`，
输出口径：

| 产物 | 口径 |
| --- | --- |
| `ir/<case>.cbor` | `ggcore.plotspec.build_scene` + `ggcore.ir.encode`（TableMetrics，与浏览器同一份度量） |
| `thumb/<case>.svg` | `expected.svg` 原样复制（**只做索引**，不做像素断言） |
| `gallery.json` | 元数据 + 编辑器源码 + IR/缩略图路径 |

任何一条产不出来就整体失败：532 条是硬口径，不允许静默少图。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import case_source  # noqa: E402
from family_labels import FAMILY_LABELS, FEATURED  # noqa: E402
from title_heads import TITLE_HEADS  # noqa: E402

DIST = ROOT / "dist"
DATA = DIST / "data"
EXPECTED_CASES = 532


def kernel_root() -> Path:
    override = os.environ.get("GG4PY_SRC", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return ROOT / ".cache" / "gg4py"


def _titles(
    meta_title: str, case_id: str, family_en: str
) -> tuple[dict[str, str], dict[str, str]]:
    """meta.toml 只有一个标题（多数是「API：中文说明」）。拆成 zh/en 两组标题与简介。

    英文标题的三条规则（不机器翻译）：

    1. head 命中 `title_heads.TITLE_HEADS` 的术语表时用登记的说法；
    2. 否则 head 含中文就退回家族的英文标签（`family_en`），纯 ASCII 原样保留；
    3. tail 含中文就用 case id 的语义部分（去掉 `upstream-`、连字符换空格）。

    结果保证不含 CJK —— `build_data` 生成每条 entry 时还会再断言一次。
    """
    raw = meta_title.strip()
    for sep in ("：", ":"):
        if sep in raw:
            head, tail = raw.split(sep, 1)
            break
    else:
        head, tail = raw, ""

    head, tail = head.strip(), tail.strip()
    slug = case_id.removeprefix("upstream-").replace("-", " ").replace("_", " ")

    head_en = TITLE_HEADS.get(head)
    if head_en is None:
        head_en = family_en if case_source.has_cjk(head) else head
    tail_en = tail if tail and not case_source.has_cjk(tail) else slug

    if not head:
        zh_title = raw
        en_title = raw if not case_source.has_cjk(raw) else family_en
    elif not tail:
        zh_title = raw
        en_title = head_en
    else:
        zh_title = f"{head}：{tail}"
        en_title = f"{head_en}: {tail_en}"

    zh_desc = tail or raw
    en_desc = tail_en or en_title
    return (
        {"zh": zh_title, "en": en_title},
        {"zh": zh_desc, "en": en_desc},
    )


def _insight(meta: dict, family_label: dict[str, str], geoms: list[str]) -> dict[str, str]:
    notes = str(meta.get("notes", "")).strip()
    features = [str(item) for item in meta.get("features", [])]
    zh = notes or f"{family_label['zh']}：{meta.get('title', '')}"
    if features:
        zh = f"{zh}（特性：{', '.join(features)}）" if zh else "特性：" + ", ".join(features)
    parts = [f"{family_label['en']} · {', '.join(geoms) or 'plot'}"]
    if features:
        parts.append("Features: " + ", ".join(features))
    return {"zh": zh, "en": " — ".join(parts)}


def main() -> int:
    kernel = kernel_root()
    sys.path.insert(0, str(kernel / "src"))
    try:
        from ggcore import ir  # noqa: PLC0415
        from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
        from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415
    except ModuleNotFoundError as error:
        print(f"无法导入 ggcore（{error}）：先跑 `pixi run sync:gg4py`", file=sys.stderr)
        return 1

    cases_dir = kernel / "docs" / "cases"
    cases = sorted(p for p in cases_dir.iterdir() if (p / "meta.toml").is_file())
    if not cases:
        print(f"{cases_dir} 下没有 case", file=sys.stderr)
        return 1

    import tomllib  # noqa: PLC0415

    fixtures = case_source.load_fixtures(kernel)
    metrics = default_metrics()

    ir_dir = DATA / "ir"
    thumb_dir = DATA / "thumb"
    for directory in (ir_dir, thumb_dir):
        if directory.exists():
            shutil.rmtree(directory)
        directory.mkdir(parents=True)

    entries = []
    failures: list[str] = []
    ir_bytes = 0
    started = time.time()

    for case in cases:
        meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
        family = str(meta.get("family", ""))
        try:
            source, _ = case_source.editor_source(case, fixtures)
            code = compile(source, f"{case.name}.py", "exec")
            del code
            needs = case_source.needs_for(source, family)
            geoms = case_source.geoms_for(source)

            # 与内核 `tools/gates/pyodide/run_cases.py` 完全同口径：`load_plot` 不传
            # metrics（部分 case 的 build() 自己决定要不要量文字），`build_scene` 传
            # TableMetrics。多传一次 metrics 会让这些 case 走另一条分支，IR 差 1,720 B。
            scene = build_scene(load_plot(case), metrics=metrics)
            payload = ir.encode(scene)
            (ir_dir / f"{case.name}.cbor").write_bytes(payload)
            ir_bytes += len(payload)

            expected = case / "expected.svg"
            if not expected.is_file():
                raise FileNotFoundError("expected.svg 缺失")
            shutil.copyfile(expected, thumb_dir / f"{case.name}.svg")
        except Exception as error:  # 单条失败也要报全，不能只报第一条
            failures.append(f"{case.name}: {type(error).__name__}: {error}")
            continue

        label = case_source.family_label(family, FAMILY_LABELS)
        title, desc = _titles(str(meta.get("title", case.name)), case.name, label["en"])
        if case_source.has_cjk(title["en"]):
            raise RuntimeError(f"{case.name}: 英文标题仍含中文：{title['en']!r}")
        entries.append(
            {
                "id": case.name,
                "family": family,
                "title": title,
                "desc": desc,
                "insight": _insight(meta, label, geoms),
                "geoms": geoms,
                "needs": needs,
                "code": source,
                "ir": f"data/ir/{case.name}.cbor",
                "thumb": f"data/thumb/{case.name}.svg",
                "ci": bool(meta.get("ci", False)),
            }
        )

    if failures:
        print(f"{len(failures)} / {len(cases)} 条 case 产出失败：", file=sys.stderr)
        for line in failures[:40]:
            print("  " + line, file=sys.stderr)
        return 1

    # 族顺序跟内核 taxonomy 一致；没登记的族追加在后面，不丢图。
    order: dict[str, int] = {}
    taxonomy = cases_dir / "taxonomy.toml"
    if taxonomy.is_file():
        order = {
            name: index
            for index, name in enumerate(
                tomllib.loads(taxonomy.read_text(encoding="utf-8")).get("families", [])
            )
        }
    entries.sort(key=lambda item: (order.get(item["family"], 10_000), item["family"], item["id"]))

    counts: dict[str, int] = {}
    families: list[dict] = []
    for item in entries:
        counts[item["family"]] = counts.get(item["family"], 0) + 1
    for family in sorted(counts, key=lambda key: (order.get(key, 10_000), key)):
        label = case_source.family_label(family, FAMILY_LABELS)
        families.append({"key": family, "zh": label["zh"], "en": label["en"], "count": counts[family]})

    featured = [case_id for case_id in FEATURED if any(e["id"] == case_id for e in entries)]
    missing_featured = [case_id for case_id in FEATURED if case_id not in featured]
    if missing_featured:
        print(f"警告：featured 里这些 case 不存在：{missing_featured}", file=sys.stderr)

    payload = {
        "source": {
            "repository": os.environ.get("GG4PY_REPO", ""),
            "rev": os.environ.get("GG4PY_REV", ""),
            "cases": len(entries),
        },
        "families": families,
        "featured": featured,
        "cases": entries,
    }
    gallery = DATA / "gallery.json"
    gallery.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    if len(entries) != EXPECTED_CASES:
        print(f"case 数 {len(entries)} ≠ {EXPECTED_CASES}（口径不符）", file=sys.stderr)
        return 1

    elapsed = time.time() - started
    print(
        f"{len(entries)} cases · {len(families)} families · "
        f"IR {ir_bytes / 1e6:.2f} MB · gallery.json {gallery.stat().st_size / 1e6:.2f} MB · "
        f"缩略图 {len(list(thumb_dir.glob('*.svg')))} · {elapsed:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
