"""`pixi run build:guides`：族指南 + 语法指南目录 → `dist/data/{guides.json,syntax.json}`。

SIL-1393（MCP 数据产线 Stage 1）。输入全部只读：

| 输入 | 来源 |
| --- | --- |
| `docs/guides/<family>.toml` | 52 份族指南，由 `docs/cases/*/{plot.py,meta.toml}` 逐族归纳 |
| `dist/data/gallery.json` | case 元数据与 insight（`build:data` 产出，本任务只读不产） |
| `.cache/gg4py/docs/guide/manifest.json` | 内核语法指南目录与各文档正文：构建期从钉住内核的检出读取，不抄进本仓库 |

输出：

| 产物 | 内容 |
| --- | --- |
| `dist/data/guides.json` | 逐族指南（summary / data_shape / columns / aesthetics / key_params / pitfalls / variants）+ 每族 case 的 insight |
| `dist/data/syntax.json` | 内核 `docs/guide/manifest.json` 透传 + 构建期读取的每篇正文 `content`：documents 的条数与顺序与 manifest 一致 |
| `dist/data/gallery.json` | 注入 `catalogVersion`（`build:data` 每次重写它，注入只能发生在这里） |

`catalogVersion` = sha256（指南内容 + 语法目录 + 内核 rev）前 16 位 hex，确定性：
同一份输入永远得到同一个值（没有时间戳，字节可复现）；三个文件必须同值
（`build` 门禁校验）。指南的 `variants` 只允许是 gallery 里的真实 case id，
且必须恰好覆盖该族的全部 case——漂移在这里直接失败。
"""

from __future__ import annotations

import hashlib
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_data import kernel_root  # noqa: E402

DIST = ROOT / "dist"
DATA = DIST / "data"
GUIDES_DIR = ROOT / "docs" / "guides"
#: 族指南的份数：与 `docs/cases/` 的族数一致（SIL-1393 验收口径）；`build` 门禁读同一常量。
GUIDE_FAMILIES = 52
#: 指南 TOML 的必备字段与类型：缺字段、类型错、未知字段都整体失败，不静默宽容。
REQUIRED_KEYS = {
    "summary": str,
    "data_shape": str,
    "required_columns": list,
    "required_aesthetics": list,
    "optional_aesthetics": list,
    "key_params": list,
    "pitfalls": list,
    "variants": list,
}
#: 这三个列表不允许为空（其余列表字段允许空，例如数据全内联的 required_columns）。
NONEMPTY_KEYS = ("key_params", "pitfalls", "variants")


def load_guide(path: Path) -> dict:
    """解析一份族指南 TOML；字段口径不符直接失败。"""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    problems: list[str] = []
    for key, kind in REQUIRED_KEYS.items():
        if key not in data:
            problems.append(f"缺少 {key}")
        elif not isinstance(data[key], kind):
            problems.append(f"{key} 应为 {kind.__name__}")
        elif kind is list and not all(isinstance(item, str) and item.strip() for item in data[key]):
            problems.append(f"{key} 含空串或非字符串")
    for key in NONEMPTY_KEYS:
        if isinstance(data.get(key), list) and not data[key]:
            problems.append(f"{key} 不能为空")
    extra = sorted(set(data) - set(REQUIRED_KEYS))
    if extra:
        problems.append(f"未知字段 {extra}")
    if problems:
        raise ValueError(f"{path.name}: " + "、".join(problems))
    return data


def load_syntax(kernel: Path) -> dict:
    """内核语法指南目录：manifest 字段透传 + 构建期读取每篇正文。

    documents 的条数与顺序以 manifest 为准；每条 document 在透传字段之外追加
    `content`（SIL-1394 审计修复：`get_syntax_guide(doc=<id>)` 要返回正文）。
    正文只在构建期从 `.cache/gg4py/<path>` 读取，不提交进本仓库源码。
    """
    path = kernel / "docs" / "guide" / "manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"{path} 不存在：先跑 `pixi run sync:gg4py`")
    manifest = json.loads(path.read_text(encoding="utf-8"))
    documents = manifest.get("documents")
    if not isinstance(documents, list) or not documents:
        raise ValueError(f"{path}: documents 为空")
    ids = [str(doc.get("id")) for doc in documents]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: documents 的 id 重复")
    kernel_root = kernel.resolve()
    enriched: list[dict] = []
    for doc in documents:
        item = dict(doc)
        rel = str(item.get("path") or "")
        source = (kernel / rel).resolve()
        if not source.is_file() or not source.is_relative_to(kernel_root):
            raise ValueError(
                f"{path}: document {item.get('id')} 的正文 {rel} 不存在或越出内核目录"
            )
        content = source.read_text(encoding="utf-8")
        if not content.strip():
            raise ValueError(f"{path}: document {item.get('id')} 的正文为空")
        item["content"] = content
        enriched.append(item)
    return {
        "schemaVersion": manifest.get("schemaVersion"),
        "locale": manifest.get("locale"),
        "documents": enriched,
    }


def main() -> int:
    if not GUIDES_DIR.is_dir():
        print(f"{GUIDES_DIR} 不存在", file=sys.stderr)
        return 1

    guides: dict[str, dict] = {}
    for path in sorted(GUIDES_DIR.glob("*.toml")):
        try:
            guides[path.stem] = load_guide(path)
        except (ValueError, OSError) as error:
            print(f"指南校验失败：{error}", file=sys.stderr)
            return 1
    if len(guides) != GUIDE_FAMILIES:
        print(f"指南份数 {len(guides)} ≠ {GUIDE_FAMILIES}", file=sys.stderr)
        return 1

    gallery_path = DATA / "gallery.json"
    if not gallery_path.is_file():
        print(f"{gallery_path} 不存在：先跑 `pixi run build:data`", file=sys.stderr)
        return 1
    gallery = json.loads(gallery_path.read_text(encoding="utf-8"))
    rev = str(gallery.get("source", {}).get("rev", ""))
    gallery_cases = gallery.get("cases", [])

    # 指南的族集合必须与 gallery.json 的族注册表一致（build 门禁同一口径）。
    gallery_families = [str(item.get("key")) for item in gallery.get("families", [])]
    if set(gallery_families) != set(guides):
        missing = sorted(set(guides) - set(gallery_families))[:5]
        extra = sorted(set(gallery_families) - set(guides))[:5]
        print(f"指南与 gallery.json 的族集合不一致：缺 {missing} 多 {extra}", file=sys.stderr)
        return 1

    # variants 只允许真实 case id、必须恰好覆盖该族全部 case、且不得跨指南重复。
    problems: list[str] = []
    seen_variants: set[str] = set()
    for family in sorted(guides):
        variants = guides[family]["variants"]
        family_cases = {
            str(item.get("id")) for item in gallery_cases if item.get("family") == family
        }
        if sorted(variants) != sorted(family_cases):
            missing = sorted(family_cases - set(variants))[:5]
            extra = sorted(set(variants) - family_cases)[:5]
            problems.append(f"{family}: variants 与 gallery 不一致：缺 {missing} 多 {extra}")
        for case_id in variants:
            if case_id in seen_variants:
                problems.append(f"{family}: variant {case_id} 出现在多份指南")
            seen_variants.add(case_id)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    try:
        syntax = load_syntax(kernel_root())
    except (FileNotFoundError, ValueError) as error:  # JSONDecodeError 是 ValueError 子类
        print(f"语法目录校验失败：{error}", file=sys.stderr)
        return 1

    # catalogVersion：指南内容 + 语法目录 + 内核 rev 的确定性摘要（无时间戳）。
    digest_payload = {
        "families": {
            family: {key: guides[family][key] for key in sorted(REQUIRED_KEYS)}
            for family in sorted(guides)
        },
        "documents": syntax["documents"],
        "rev": rev,
    }
    catalog_version = hashlib.sha256(
        json.dumps(digest_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
    ).hexdigest()[:16]

    label_by_key = {str(item.get("key")): item for item in gallery.get("families", [])}
    families = []
    for key in gallery_families:
        guide = guides[key]
        label = label_by_key[key]
        families.append(
            {
                "key": key,
                "zh": label.get("zh", key),
                "en": label.get("en", key),
                "summary": guide["summary"],
                "data_shape": guide["data_shape"],
                "required_columns": guide["required_columns"],
                "required_aesthetics": guide["required_aesthetics"],
                "optional_aesthetics": guide["optional_aesthetics"],
                "key_params": guide["key_params"],
                "pitfalls": guide["pitfalls"],
                "variants": guide["variants"],
                # case 的 insight / geoms / needs 与 gallery.json 同一份口径，不另算一遍。
                "cases": [
                    {
                        "id": item["id"],
                        "title": item["title"],
                        "insight": item["insight"],
                        "geoms": item["geoms"],
                        "needs": item["needs"],
                    }
                    for item in gallery_cases
                    if item.get("family") == key
                ],
            }
        )

    DATA.mkdir(parents=True, exist_ok=True)
    payloads = {
        "guides.json": {
            "catalogVersion": catalog_version,
            "gg4pyRev": rev,
            "schemaVersion": 1,
            "families": families,
        },
        "syntax.json": {
            "catalogVersion": catalog_version,
            "gg4pyRev": rev,
            **syntax,
        },
    }
    for name, payload in payloads.items():
        (DATA / name).write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
        )
    # build:data 每次重写 gallery.json（不带 catalogVersion），注入只能发生在这里；
    # build 门禁校验三个文件同值。
    gallery["catalogVersion"] = catalog_version
    gallery_path.write_text(
        json.dumps(gallery, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    case_total = sum(len(family["cases"]) for family in families)
    print(
        f"guides: {len(families)} 族 · {case_total} cases · "
        f"syntax: {len(syntax['documents'])} documents · catalogVersion {catalog_version}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())