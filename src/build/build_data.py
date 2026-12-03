"""`pixi run build:data`：611 条 case → `dist/data/{ir,thumb,gallery.json,gallery-index.json}`。

技术方案 §8。输入是两处同形的 `docs/cases/<case>/{plot.py,meta.toml,expected.svg}`：

- 内核检出（`GG4PY_REV`）的 `docs/cases/`，532 条回归语料；
- 本仓库的 `docs/cases/`，79 条站点示例（R Graph Gallery / SRplot 复刻）。

两处目录同名即构建失败（不允许后一份静默覆盖前一份）。输出口径：

| 产物 | 口径 |
| --- | --- |
| `ir/<case>.cbor` | `ggcore.plotspec.build_scene` + `ggcore.ir.encode`（TableMetrics，与浏览器同一份度量） |
| `thumb/<case>.svg` | `expected.svg` 的副本，**根节点 `width`/`height` 由 pt 改写成 px**（1 pt = 1 px，技术方案 §9）；未改写的原件另存 `.cache/thumb-ref/` 供对拍 |
| `gallery.json` | 元数据 + 编辑器源码 + IR/缩略图路径 + `size`（px，= IR 的 pt 尺寸） |
| `gallery-index.json` | 同一份元数据的首屏索引（`code` 置空）；完整源码在详情第一次打开时按需取 |

任何一条产不出来就整体失败：611 条是硬口径，不允许静默少图。
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import case_source  # noqa: E402
from family_labels import FAMILY_LABELS, FEATURE_ALIASES, FEATURED  # noqa: E402
from title_heads import TITLE_HEADS  # noqa: E402

DIST = ROOT / "dist"
DATA = DIST / "data"
#: 内核 532 + 本仓库 79（批次 1–8 的站点示例）。少一条即失败，不允许静默少图。
EXPECTED_CASES = 611
#: 本仓库持有的站点示例（与内核 `docs/cases/` 同形）。
LOCAL_CASES = ROOT / "docs" / "cases"
#: 未改写的 `expected.svg` 副本（对拍参考）：`dist/data/thumb` 里的宽高已改成 px，
#: 对拍若直接读它就变成「站点 SVG 和它自己的缩略图比」，门禁失去意义。
THUMB_REF = ROOT / ".cache" / "thumb-ref"


_ROOT_SIZE = re.compile(r"""width=['"](?P<w>[\d.]+)pt['"]\s+height=['"](?P<h>[\d.]+)pt['"]""")


def rewrite_thumb_size(source: Path, target: Path, size: tuple[float, float]) -> None:
    """把 svglite 参考图的根节点尺寸从 pt 改写成 px（1 pt = 1 px）。

    只动根节点的 `width`/`height`：`viewBox` 仍是 pt 坐标，所以浏览器按
    1 px = 1 用户单位渲染，内在尺寸与详情里现场渲染的 `<svg>` 完全一致
    （issue「同一 case 在图库/详情尺寸一致」的验收口径）。

    `size` 取 IR 的 `Scene.size`（构建期同一份几何），不解析字符串里的 pt 值：
    两者本应相等，取 IR 是为了让不一致立刻暴露（下面会断言）。
    """
    payload = source.read_text(encoding="utf-8")
    match = _ROOT_SIZE.search(payload)
    if match is None:
        raise ValueError(f"{source.name} 根节点没有 pt 尺寸")
    declared = (float(match.group("w")), float(match.group("h")))
    if any(abs(a - b) > 1e-6 for a, b in zip(declared, size, strict=True)):
        raise ValueError(f"{source.name} 的 pt 尺寸 {declared} 与 IR 的 {size} 不一致")
    width, height = (num(value) for value in size)
    target.write_text(
        payload[: match.start()]
        + f"width='{width}px' height='{height}px'"
        + payload[match.end() :],
        encoding="utf-8",
    )


def num(value: float) -> str:
    """整数值不带小数点（288 而不是 288.0）。"""
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def kernel_root() -> Path:
    override = os.environ.get("GG4PY_SRC", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return ROOT / ".cache" / "gg4py"


def case_dirs(kernel: Path) -> list[Path]:
    """内核 + 本仓库的 case 目录（按 id 排序，同名直接失败）。"""
    found: dict[str, Path] = {}
    for base in (kernel / "docs" / "cases", LOCAL_CASES):
        for path in base.iterdir():
            if not (path / "meta.toml").is_file():
                continue
            if path.name in found:
                raise RuntimeError(
                    f"case id 冲突：{path.name} 同时出现在 {found[path.name]} 与 {path}"
                )
            found[path.name] = path
    return [found[name] for name in sorted(found)]


def _features(meta: dict) -> list[str]:
    """卡片说明里的特性词统一折回内核 taxonomy（见 `family_labels.FEATURE_ALIASES`）。

    本地示例沿用了 R 函数名（`geom_violin` / `varwidth` / `scale_fill_manual`…），
    直接展示会和内核 case 的 `stat-ydensity` / `scale-discrete` 形成两套词。
    别名值为 `None` 表示该信息已由 family / geoms 表达，不再重复。
    """
    out: list[str] = []
    for item in meta.get("features", []):
        token = str(item)
        token = FEATURE_ALIASES.get(token, token)
        if token is not None and token not in out:
            out.append(token)
    return out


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
    features = _features(meta)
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
    try:
        cases = case_dirs(kernel)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    if not cases:
        print(f"{cases_dir} 与 {LOCAL_CASES} 下都没有 case", file=sys.stderr)
        return 1

    import tomllib  # noqa: PLC0415

    fixtures = case_source.load_fixtures(kernel)
    metrics = default_metrics()

    ir_dir = DATA / "ir"
    thumb_dir = DATA / "thumb"
    if THUMB_REF.exists():
        shutil.rmtree(THUMB_REF)
    THUMB_REF.mkdir(parents=True)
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
            shutil.copyfile(expected, THUMB_REF / f"{case.name}.svg")
            size = (float(scene.size[0]), float(scene.size[1]))
            rewrite_thumb_size(expected, thumb_dir / f"{case.name}.svg", size)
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
                "origin": "kernel" if case.parent == cases_dir else "local",
                "family": family,
                "title": title,
                "desc": desc,
                "insight": _insight(meta, label, geoms),
                "geoms": geoms,
                "needs": needs,
                "code": source,
                "ir": f"data/ir/{case.name}.cbor",
                "thumb": f"data/thumb/{case.name}.svg",
                # px 内在尺寸 = IR 的 pt 尺寸：卡片 / 精选 / 详情占位都按它写
                # `<img width height>`，与现场渲染的 `<svg>` 同一口径。
                "size": [
                    int(value) if float(value).is_integer() else float(value) for value in size
                ],
                "ci": bool(meta.get("ci", False)),
            }
        )

    if failures:
        print(f"{len(failures)} / {len(cases)} 条 case 产出失败：", file=sys.stderr)
        for line in failures[:40]:
            print("  " + line, file=sys.stderr)
        return 1

    # 族顺序跟内核 taxonomy 一致；本仓库若补了 taxonomy 就接在后面；
    # 仍未登记的族追加在末尾，不丢图。
    taxonomy: list[str] = []
    for path in (cases_dir / "taxonomy.toml", LOCAL_CASES / "taxonomy.toml"):
        if path.is_file():
            for name in tomllib.loads(path.read_text(encoding="utf-8")).get("families", []):
                if name not in taxonomy:
                    taxonomy.append(name)
    order: dict[str, int] = {name: index for index, name in enumerate(taxonomy)}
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

    # 首屏只读索引：结构相同、`code` 置空。完整源码留在 gallery.json，详情第一次
    # 打开时整份取一次（`main.ts` 的 hydrateCodes）；IR / 缩略图同样按需。
    index = {**payload, "cases": [{**entry, "code": ""} for entry in entries]}
    gallery_index = DATA / "gallery-index.json"
    gallery_index.write_text(
        json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    if len(entries) != EXPECTED_CASES:
        print(f"case 数 {len(entries)} ≠ {EXPECTED_CASES}（口径不符）", file=sys.stderr)
        return 1

    elapsed = time.time() - started
    print(
        f"{len(entries)} cases · {len(families)} families · "
        f"IR {ir_bytes / 1e6:.2f} MB · gallery.json {gallery.stat().st_size / 1e6:.2f} MB · "
        f"index {gallery_index.stat().st_size / 1e6:.2f} MB · "
        f"缩略图 {len(list(thumb_dir.glob('*.svg')))} · {elapsed:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
