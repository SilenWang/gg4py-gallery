"""`pixi run build:fonts`：渲染器字体常量 + 全站唯一的 CJK 子集（技术方案 §9、§11）。

两件事，产物都是构建期生成、不入库：

1. **字体常量** `src/site/render/fonts.generated.ts`：渲染器
   （`src/site/render/render.ts`）只写一个 `font-family`，它的字族名与回退顺序
   必须与内核度量侧（`ggcore.metrics.rules.FONT_FAMILIES` /
   `DEFAULT_FONT_STACK`）逐字相同，否则 IR 里按内核字体量出来的 `width` 会在
   浏览器里落到别的字体上。与内核 `tools/viewer/emit_fonts.py` 同一口径。

2. **CJK 子集** `.cache/fonts/noto-sans-cjk-sc-subset.woff2` +
   `src/site/style/cjk.generated.css`：从全部 case 文本与 UI 文案收集字形，把
   `NotoSansCJKsc-VF.ttf`（36,144,788 B）子集化。没这一步，没有装 Noto CJK 的
   机器会去下载整包或落到宿主字体上（审计实测 4G 首图 34.7 s → 23.2 s）。

   字形来源（少一处就会在页面/图里出豆腐块）：

   - `dist/data/gallery.json` 的全部字符串（标题、描述、insight）；
   - `dist/data/code/*.py` 的编辑器源码（图里的中文标签就写在代码里）；
   - `dist/data/ir/*.cbor` 解码后的全部字符串（图表实际要画的文本）；
   - `dist/data/thumb/*.svg` 的文本节点（缩略图是构建期原样复制的参考图）；
   - `web/index.html`、`web/guide.html`、`src/site/i18n.ts` 与 `src/site/guide-text.ts`（UI 文案，zh + en）；
   - `src/build/family_labels.py` / `title_heads.py`（筛选 chips 与英文标题词表）。

   子集与 `@font-face` 的 `unicode-range` 由同一份码点表生成；构建期断言
   **每个收集到的字符都在子集 cmap 里**，缺一个就失败并列出来，不留运行时豆腐块。

   字族名用内核登记的名字 `Noto Sans CJK SC`：渲染器给图内文本拼的栈
   （`Arimo, Noto Sans CJK SC, Noto Color Emoji, DejaVu Sans`）与三条 UI 栈
   （display / body / mono，见 `tokens.css`）因此指向同一份自托管字节。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KERNEL_SRC = ROOT / ".cache" / "gg4py" / "src"
DIST = ROOT / "dist"
TARGET = ROOT / "src" / "site" / "render" / "fonts.generated.ts"
CSS_TARGET = ROOT / "src" / "site" / "style" / "cjk.generated.css"
FONT_OUT = ROOT / ".cache" / "fonts" / "noto-sans-cjk-sc-subset.woff2"
#: guide 页独有的十来个字单独一份极小子集，首页不下载（SIL-1460）。
GUIDE_FONT_OUT = ROOT / ".cache" / "fonts" / "noto-sans-cjk-sc-guide.woff2"
MANIFEST = ROOT / ".cache" / "fonts" / "manifest.json"

#: 子集来源字体：内核登记的 CJK 主字面（rules.json → NotoSansCJKsc-VF.ttf）。
SOURCE_FILENAME = "NotoSansCJKsc-VF.ttf"
FAMILY = "Noto Sans CJK SC"
#: issue 的目标上限（0.4 MB）；超出即失败，把增量暴露在 PR 上。
BUDGET = 400 * 1024

#: IR 是规范 CBOR；这里不解码结构，直接按 UTF-8 抽出所有可读字符。text 串本来就是
#: UTF-8，多收几个码点只会让子集大几百字节，漏收才会出豆腐块。


def _ensure_kernel() -> None:
    if not KERNEL_SRC.is_dir():
        raise SystemExit(
            f"缺少内核检出 {KERNEL_SRC.relative_to(ROOT)}（先跑 `pixi run sync:gg4py`）"
        )
    if str(KERNEL_SRC) not in sys.path:
        sys.path.insert(0, str(KERNEL_SRC))


def kernel_font_constants() -> int:
    _ensure_kernel()
    from ggcore.metrics.rules import DEFAULT_FONT_STACK, FONT_FAMILIES  # noqa: E402

    stack = list(dict.fromkeys(FONT_FAMILIES[filename] for filename in DEFAULT_FONT_STACK))
    lines = [
        "// 由 src/build/emit_fonts.py 从内核 rules.json 生成；不要手改。",
        "// 字族名与回退顺序必须与内核度量（ggcore.metrics.rules）一致。",
        "export const FONT_FAMILIES: Record<string, string> = {",
    ]
    lines += [f"  {json.dumps(name)}: {json.dumps(FONT_FAMILIES[name])}," for name in sorted(FONT_FAMILIES)]
    lines += [
        "};",
        f"export const DEFAULT_FAMILY: string = {json.dumps(stack[0])};",
        f"export const FALLBACK_FAMILIES: readonly string[] = {json.dumps(stack)};",
        "",
    ]
    TARGET.write_text("\n".join(lines), encoding="utf-8")
    print(f"fonts: {len(FONT_FAMILIES)} files / {len(stack)} families → {TARGET.relative_to(ROOT)}")
    return 0


def _gallery_strings() -> set[str]:
    path = DIST / "data" / "gallery.json"
    if not path.is_file():
        raise SystemExit("缺少 dist/data/gallery.json：先跑 `pixi run build:data`")
    chars: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            chars.update(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads(path.read_text(encoding="utf-8")))
    return chars


def _ir_strings() -> set[str]:
    """IR 里会画出来的文本：解码 CBOR，只收真正的 text 串。

    不能把 IR 字节当 UTF-8 扫——CBOR 的长度/浮点字节会凑出成百上千个假字符，
    子集会白白涨到 340 KB，还会掩盖真正的缺字。
    """
    import cbor2

    ir_dir = DIST / "data" / "ir"
    if not ir_dir.is_dir():
        raise SystemExit("缺少 dist/data/ir：先跑 `pixi run build:data`")
    chars: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, str):
            chars.update(node)
        elif isinstance(node, dict):
            for value in node.values():
                walk(value)
        elif isinstance(node, (list, tuple)):
            for value in node:
                walk(value)

    for path in sorted(ir_dir.glob("*.cbor")):
        walk(cbor2.loads(path.read_bytes()))
    return chars


def _thumb_strings() -> set[str]:
    """缩略图是 `expected.svg` 的原样副本：`<text>` 里的字也要在子集里。"""
    thumb_dir = DIST / "data" / "thumb"
    chars: set[str] = set()
    if not thumb_dir.is_dir():
        return chars
    for path in sorted(thumb_dir.glob("*.svg")):
        chars.update(path.read_text(encoding="utf-8"))
    return chars


def _code_strings() -> set[str]:
    """编辑器源码：从 gallery.json 拆出后，代码里的中文注释/标签仍要兜底。"""
    code_dir = DIST / "data" / "code"
    chars: set[str] = set()
    if not code_dir.is_dir():
        return chars
    for path in sorted(code_dir.glob("*.py")):
        chars.update(path.read_text(encoding="utf-8"))
    return chars


def _file_strings(*relative: str) -> set[str]:
    chars: set[str] = set()
    for name in relative:
        path = ROOT / name
        if path.is_file():
            chars.update(path.read_text(encoding="utf-8"))
    return chars


def _printable(chars: set[str]) -> set[str]:
    # 控制字符不进 cmap，也不该进 unicode-range。
    return {ch for ch in chars if ch.isprintable() or ch == " "}


def base_glyphs() -> set[str]:
    """图库首屏与编辑器要用的字符：全部 case 文本 + 公共 UI 文案。

    不含 `web/guide.html` / `guide-text.ts`：guide 页独有的字形放进
    `GUIDE_FONT_OUT` 的第二份子集，浏览器只在 `/guide.html` 用到时才下载，
    不污染 `/` 的首屏预算（SIL-1460）。
    """
    chars = _gallery_strings() | _code_strings() | _ir_strings() | _thumb_strings()
    chars |= _file_strings(
        "web/index.html",
        "src/site/i18n.ts",
        "src/build/family_labels.py",
        "src/build/title_heads.py",
    )
    return _printable(chars)


def guide_glyphs() -> set[str]:
    """guide 页新增的字形（与 base 的差集才是第二份子集的正文）。"""
    return _printable(_file_strings("web/guide.html", "src/site/guide-text.ts"))


def collect_glyphs() -> set[str]:
    """UI 文案 + 全部 case 文本（元数据、代码、IR、缩略图）的字符集合。"""
    return base_glyphs() | guide_glyphs()


#: 需要本子集兜底的码点：CJK 统一表意文字、CJK 标点、兼容表意、竖排/兼容形式、
#: 全角形式。落在这些区间的缺字是硬错误。
CJK_RANGES = (
    (0x2E80, 0x2FFF),
    (0x3000, 0x303F),
    (0x3040, 0x9FFF),
    (0xF900, 0xFAFF),
    (0xFE30, 0xFE4F),
    (0xFF00, 0xFFEF),
)


def _needs_cjk(ch: str) -> bool:
    code = ord(ch)
    return any(low <= code <= high for low, high in CJK_RANGES)


def unicode_ranges(codepoints: list[int]) -> str:
    """码点 → CSS `unicode-range` 值；连续段合并成 `U+4E00-4E05`。"""
    parts: list[str] = []
    start = prev = codepoints[0]
    for point in codepoints[1:]:
        if point == prev + 1:
            prev = point
            continue
        parts.append(f"U+{start:04X}" if start == prev else f"U+{start:04X}-{prev:04X}")
        start = prev = point
    parts.append(f"U+{start:04X}" if start == prev else f"U+{start:04X}-{prev:04X}")
    return ", ".join(parts)


def build_subset(chars: set[str], out: Path) -> tuple[int, set[int]] | None:
    from fontTools import subset
    from fontTools.ttLib import TTFont

    _ensure_kernel()
    from ggcore.metrics.catalog import FontCatalog  # noqa: E402

    source = FontCatalog().path(SOURCE_FILENAME)
    text = "".join(sorted(chars))

    options = subset.Options()
    options.flavor = "woff2"
    options.desubroutinize = False
    # 子集是给「画字」用的：CJK 不需要 OpenType 排版特性，丢掉能省一大截。
    options.layout_features = []
    options.hinting = False
    options.drop_tables += ["DSIG"]
    options.name_IDs = ["*"]
    options.notdef_outline = True

    out.parent.mkdir(parents=True, exist_ok=True)
    font = subset.load_font(str(source), options)
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(text=text)
    subsetter.subset(font)
    subset.save_font(font, str(out), options)

    subset_font = TTFont(str(out))
    covered = {int(code) for code in subset_font.getBestCmap()}
    missing = sorted({ch for ch in chars if ord(ch) not in covered})
    # 非 CJK 的缺字（emoji 等）交给 DejaVu Sans / Noto Color Emoji 兜底；CJK 缺字
    # 说明收集或子集链路坏了，直接失败，不留运行时豆腐块。
    hard_missing = [ch for ch in missing if _needs_cjk(ch)]
    if hard_missing:
        print(
            f"子集缺 CJK 字（{len(hard_missing)}）：{''.join(hard_missing)}",
            file=sys.stderr,
        )
        return None
    if missing:
        print(
            f"fonts: {len(missing)} 个非 CJK 字符不在子集里，按受管回退栈处理："
            + "".join(missing)
        )
    size = out.stat().st_size
    print(
        f"cjk: {len(chars)} 字符 → {len(covered)} 码点 · {size / 1024:.1f} KB "
        f"（预算 {BUDGET / 1024:.0f} KB，源 {source.stat().st_size / 1e6:.1f} MB）"
    )
    if size > BUDGET:
        print(f"子集 {out.name} {size} B 超出预算 {BUDGET} B", file=sys.stderr)
        return None
    return size, covered


def _font_face(name: str, covered: set[int]) -> list[str]:
    return [
        "@font-face {",
        f'  font-family: "{FAMILY}";',
        "  font-style: normal;",
        "  font-weight: 100 900;",
        "  font-display: swap;",
        f'  src: url("fonts/{name}") format("woff2");',
        f"  unicode-range: {unicode_ranges(sorted(covered))};",
        "}",
    ]


def main() -> int:
    status = kernel_font_constants()
    if status != 0:
        return status

    base = base_glyphs()
    extra = guide_glyphs() - base
    base_result = build_subset(base, FONT_OUT)
    if base_result is None:
        return 1
    base_bytes, base_covered = base_result
    extra_result = build_subset(extra, GUIDE_FONT_OUT) if extra else None
    if extra and extra_result is None:
        return 1
    extra_bytes, extra_covered = extra_result if extra_result else (0, set())

    lines = [
        "/* 由 src/build/emit_fonts.py 生成；不要手改。",
        f"   {FAMILY} 子集：首页 {len(base_covered)} 个码点，guide 页额外 {len(extra_covered)} 个。",
        "   图内文本（render.ts 的 font-family）与三条 UI 栈共用这一份字族。 */",
        *_font_face(FONT_OUT.name, base_covered),
    ]
    if extra_covered:
        lines += _font_face(GUIDE_FONT_OUT.name, extra_covered)
    lines.append("")
    CSS_TARGET.write_text("\n".join(lines), encoding="utf-8")

    _ensure_kernel()
    from ggcore.metrics.catalog import FontCatalog  # noqa: E402

    source_bytes = FontCatalog().path(SOURCE_FILENAME).stat().st_size
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(
        json.dumps(
            {
                "family": FAMILY,
                "source": SOURCE_FILENAME,
                "source_bytes": source_bytes,
                "file": FONT_OUT.name,
                "bytes": base_bytes,
                "glyphs": len(base_covered),
                "budget": BUDGET,
                "guide": {
                    "file": GUIDE_FONT_OUT.name,
                    "bytes": extra_bytes,
                    "glyphs": len(extra_covered),
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
