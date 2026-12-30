"""`pixi run build:data`：`docs/cases/` 的全部 case → `dist/data/{ir,thumb,gallery.json}`。

技术方案 §8。输入**只有本仓库的 `docs/cases/`**（R Graph Gallery / SRplot 复刻
成品图，SIL-1089 批次收口）。内核检出 `gg4py` 仍在，但只提供 `ggcore` 渲染器 /
运行时与 fixtures；内核自己的 532 条回归语料留在 gg4py 做像素核对，不进图库的
构建产物、不进 `gallery.json`、不上首页。输出口径：

| 产物 | 口径 |
| --- | --- |
| `ir/<case>.cbor` | `ggcore.plotspec.build_scene` + `ggcore.ir.encode`（TableMetrics，与浏览器同一份度量） |
| `thumb/<case>.svg` | `expected.svg` 的副本，**根节点 `width`/`height` 由 pt 改写成 px**（1 pt = 1 px，技术方案 §9）；未改写的原件另存 `.cache/thumb-ref/` 供对拍 |
| `gallery.json` | 元数据 + 编辑器源码路径 + IR/缩略图路径 + `size`（px，= IR 的 pt 尺寸） |
| `code/<case>.py` | 编辑器源码（详情/编辑器打开时按需 fetch，不进首屏） |

条数由 `docs/cases/` 推导（SIL-1172）；任何一条产不出来、或总数跌破
`BASELINE_CASES` 就整体失败，不允许静默少图。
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

import case_numbers  # noqa: E402
import case_source  # noqa: E402
from family_labels import (  # noqa: E402
    FAMILY_LABELS,
    FEATURED,
    TAG_LABELS,
    normalize_features,
    tags_for,
)
from title_heads import TITLE_HEADS  # noqa: E402

DIST = ROOT / "dist"
DATA = DIST / "data"
#: 案例数由 `docs/cases/` 推导（SIL-1172）；只保留一条基线下限守住「不静默少图」。
BASELINE_CASES = case_source.BASELINE_CASES
#: 图库的唯一素材来源：本仓库的成品示例 case（浏览器里直接跑）。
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


def _titles(
    meta_title: str, case_id: str, family_en: str
) -> tuple[dict[str, str], dict[str, str]]:
    """meta.toml 只有一个标题（多数是「API：中文说明」）。拆成 zh/en 两组标题与简介。

    英文标题的三条规则（不机器翻译）：

    1. head 命中 `title_heads.TITLE_HEADS` 的术语表时用登记的说法；
    2. 否则 head 含中文就退回家族的英文标签（`family_en`），纯 ASCII 原样保留；
    3. tail 含中文就用 case id 的语义部分（去掉 `upstream-`、连字符换空格）。

    第 3 条是**全量同一条规则**：`gallery-2d-density` 因此得到
    "Density: gallery 2d density"，与其余案例同口径。不为个别案例加英文特例——
    单点覆盖会让标题出现两套写法；真要改就整个回退规则一起改，全量断言
    （`tests/test_case_source.py::test_every_english_title_has_no_cjk`）仍是门禁。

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
    features = normalize_features(list(meta.get("features", [])))
    zh = notes or f"{family_label['zh']}：{meta.get('title', '')}"
    # 中文「解读」只写散文（SIL-1175）：特性词是内核 API 词表（`stat-*` / `scale-*` /
    # `theme-*`），放进中文句子里只能显示英文原词，而且详情顶部的标签 pill 已经用
    # 中文表达了同样的能力。完整词表保留在英文 `Features:` 行，搜索仍按词命中。
    parts = [f"{family_label['en']} · {', '.join(geoms) or 'plot'}"]
    if features:
        parts.append("Features: " + ", ".join(features))
    return {"zh": zh, "en": " — ".join(parts)}


#: `meta.toml` 的 source 是批次内部口径（`local:` / `SRplot ...` / `svglite ...`）；
#: 详情页只想要「来源名 + 可点的原链接」。这里把它拆成稳定的 `{label, url}`：
#: 拆不出 URL 时仍保留 label（例如本地复刻的 SRplot 条目），页面显示纯文本。
_RGG_LOCAL = re.compile(r"^local:r-graph-gallery/(?P<slug>[A-Za-z0-9_.-]+)$")
_SRPLOT_LOCAL = re.compile(r"^local:srplot/")
_SRPLOT_URL = re.compile(r"https?://(?:www\.)?bioinformatics\.com\.cn/[A-Za-z0-9_./-]+")
#: SRplot 的页面 slug 大小写混用（`plot_basic_2D_pie_plot_002_en`）；只收小写会
#: 在 `2D` 处截断，拼出一个 404 的参考链接。保留原样大小写。
_SRPLOT_SLUG = re.compile(r"^SRplot:\s*(?P<slug>[A-Za-z0-9_]+)")
#: SBIM Graph Gallery 的页面 URL（`SBIM Graph Gallery: <页名> (url)`）。字符类不含
#: `)` / `）`，URL 末尾的括号不会被吃进来。
_SBIM_URL = re.compile(r"https://rshiny2\.sbim-stlouis\.org/SBIMGallery/[A-Za-z0-9_./-]+")


def _source(meta: dict) -> dict[str, str | None] | None:
    raw = str(meta.get("source", "")).strip()
    if not raw:
        return None
    match = _RGG_LOCAL.match(raw)
    if match:
        return {
            "label": "R Graph Gallery",
            "url": f"https://r-graph-gallery.com/{match.group('slug')}.html",
        }
    if _SRPLOT_LOCAL.match(raw):
        return {"label": "SRplot", "url": None}
    match = _SRPLOT_SLUG.match(raw)
    if match:
        return {
            "label": "SRplot",
            "url": f"https://www.bioinformatics.com.cn/{match.group('slug')}",
        }
    match = _SRPLOT_URL.search(raw)
    if match:
        return {"label": "SRplot", "url": match.group(0)}
    if raw.startswith(("SRplot", "svglite")):
        return {"label": "SRplot", "url": None}
    if raw.startswith("R Graph Gallery"):
        return {"label": "R Graph Gallery", "url": None}
    if raw.startswith("SBIM Graph Gallery"):
        match = _SBIM_URL.search(raw)
        if match:
            return {"label": "SBIM Graph Gallery", "url": match.group(0)}
        return {"label": "SBIM Graph Gallery", "url": None}
    return {"label": raw, "url": None}


def _zigzag(value: int) -> int:
    """zigzag 编码（与 `src/site/nos.ts` 的解码端一一对应）：把带符号整数映到
    非负，绝对值越小码值越小——编号差值多为小值，利于 brotli 压缩。"""
    return value << 1 if value >= 0 else (-value << 1) - 1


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

    cases_dir = LOCAL_CASES
    if not cases_dir.is_dir():
        print(f"{cases_dir} 不存在", file=sys.stderr)
        return 1

    # 只看本仓库 docs/cases；目录名就是 case id。内核的 532 条回归语料不参与图库。
    cases = sorted(
        path for path in cases_dir.iterdir() if (path / "meta.toml").is_file()
    )
    if not cases:
        print(f"{cases_dir} 下没有 case", file=sys.stderr)
        return 1
    if len(cases) < BASELINE_CASES:
        print(
            f"case 数 {len(cases)} < 基线 {BASELINE_CASES}："
            f"{cases_dir} 被删/漏读，拒绝出图（不静默少图）",
            file=sys.stderr,
        )
        return 1

    # SIL-1452 稳定编号：编号不合法（缺号 / 重复占号 / 台账对不上）直接拒绝出图。
    # 门禁与 `pixi run numbers:check`、tests/test_case_numbers.py 同一套校验。
    number_errors = case_numbers.validate(ROOT)
    if number_errors:
        for line in number_errors:
            print(f"  {line}", file=sys.stderr)
        print(
            f"案例编号校验失败（{len(number_errors)} 个问题）：先跑 `pixi run numbers:check`",
            file=sys.stderr,
        )
        return 1

    import tomllib  # noqa: PLC0415

    fixtures = case_source.load_fixtures(kernel)
    metrics = default_metrics()

    ir_dir = DATA / "ir"
    thumb_dir = DATA / "thumb"
    code_dir = DATA / "code"
    if THUMB_REF.exists():
        shutil.rmtree(THUMB_REF)
    THUMB_REF.mkdir(parents=True)
    for directory in (ir_dir, thumb_dir, code_dir):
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
            (code_dir / f"{case.name}.py").write_text(source, encoding="utf-8")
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
                # SIL-1452 稳定编号：meta.toml 的 `no`（validate 已保证是正整数且
                # 与台账一致）。排序后会被摘出、打包进顶层 `nos`（zigzag 差值），
                # 线上不逐案例落盘——见下方 entries.sort 之后的打包处。
                "no": int(meta["no"]),
                "family": family,
                "tags": tags_for(family, list(meta.get("features", []))),
                "source": _source(meta),
                "title": title,
                "desc": desc,
                "insight": _insight(meta, label, geoms),
                "geoms": geoms,
                "needs": needs,
                # 编辑器源码单独落盘、详情打开时才取：它是 gallery.json 最大的一块
                # （案例多了原文有数百 KB），内联会让首屏传输预算 500 KB 直接超。
                "codePath": f"data/code/{case.name}.py",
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

    # 族顺序按 `family_labels.FAMILY_LABELS` 的登记顺序（不读内核 taxonomy：
    # 内核那条产线只服务 gg4py 自己的 532 条回归语料）。未登记的族追加在后面。
    order = {family: index for index, family in enumerate(FAMILY_LABELS)}
    entries.sort(key=lambda item: (order.get(item["family"], 10_000), item["family"], item["id"]))

    # SIL-1452 编号线上开销收敛：逐案例写 `"no":<编号>`（269 条）brotli 后仍占
    # 数百字节，500 KB 首屏预算放不下。改为顶层 `nos`：与 `cases` 同序的 zigzag
    # 差值（首值以 0 为基线），站点加载时由 `src/site/nos.ts` 解回。编号本身仍
    # 来自 meta.toml、经台账校验，页面 / 深链 / 台账行为不变。
    numbers = [int(entry.pop("no")) for entry in entries]
    packed_nos: list[int] = []
    previous = 0
    for no in numbers:
        packed_nos.append(_zigzag(no - previous))
        previous = no

    counts: dict[str, int] = {}
    families: list[dict] = []
    for item in entries:
        counts[item["family"]] = counts.get(item["family"], 0) + 1
    for family in sorted(counts, key=lambda key: (order.get(key, 10_000), key)):
        label = case_source.family_label(family, FAMILY_LABELS)
        families.append({"key": family, "zh": label["zh"], "en": label["en"], "count": counts[family]})

    # 标签注册表：族标签在前（沿用 family 顺序），能力标签随后（TAG_LABELS 顺序）。
    # 筛选栏只渲染实际出现过的标签，避免出现 0 条的空气泡。
    tag_order = {key: index for index, key in enumerate(TAG_LABELS)}
    tag_counts: dict[str, int] = {}
    for item in entries:
        for tag in item["tags"]:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    tags: list[dict] = []
    for tag in sorted(tag_counts, key=lambda key: (tag_order.get(key, 10_000), key)):
        label = case_source.family_label(tag, TAG_LABELS)
        tags.append({"key": tag, "zh": label["zh"], "en": label["en"], "count": tag_counts[tag]})

    # 首页 10 张精选必须是图库里的 case：少一条就整体失败，不能静默空块。
    entry_ids = {item["id"] for item in entries}
    featured = [case_id for case_id in FEATURED if case_id in entry_ids]
    missing_featured = [case_id for case_id in FEATURED if case_id not in entry_ids]
    if missing_featured:
        print(f"featured 里这些 case 不在图库：{missing_featured}", file=sys.stderr)
        return 1
    if len(featured) != 10:
        print(f"featured 应为 10 张，实际 {len(featured)} 张", file=sys.stderr)
        return 1

    payload = {
        "source": {
            "repository": os.environ.get("GG4PY_REPO", ""),
            "rev": os.environ.get("GG4PY_REV", ""),
            "cases": len(entries),
        },
        "families": families,
        "tags": tags,
        "featured": featured,
        "nos": packed_nos,
        "cases": entries,
    }
    gallery = DATA / "gallery.json"
    gallery.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    if len(entries) != len(cases):
        print(f"case 数 {len(entries)} ≠ 目录里的 {len(cases)}（有 case 没进图库）", file=sys.stderr)
        return 1

    elapsed = time.time() - started
    print(
        f"{len(entries)} cases · {len(families)} families · {len(tags)} tags · "
        f"IR {ir_bytes / 1e6:.2f} MB · gallery.json {gallery.stat().st_size / 1e6:.2f} MB · "
        f"缩略图 {len(list(thumb_dir.glob('*.svg')))} · {elapsed:.1f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
