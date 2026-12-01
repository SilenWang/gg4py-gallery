"""`pixi run build:fonts`：从内核的 `rules.json` 生成渲染器的字体常量。

渲染器（`src/site/render/render.ts`）只写一个 `font-family`，它的字族名与回退
顺序必须与内核度量侧（`ggcore.metrics.rules.FONT_FAMILIES` /
`DEFAULT_FONT_STACK`）逐字相同，否则 IR 里按内核字体量出来的 `width` 会在浏览器里
落到别的字体上。与内核 `tools/viewer/emit_fonts.py` 同一口径，但这里只生成 TS
常量（字体文件、子集与 `@font-face` 是 stage 4 的事）。

产物 `src/site/render/fonts.generated.ts` 不入库：它由构建期从钉住的
`GG4PY_REV` 生成，换内核版本时不需要手改第二份声明。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KERNEL_SRC = ROOT / ".cache" / "gg4py" / "src"
TARGET = ROOT / "src" / "site" / "render" / "fonts.generated.ts"


def main() -> int:
    if not KERNEL_SRC.is_dir():
        print(
            f"缺少内核检出 {KERNEL_SRC.relative_to(ROOT)}（先跑 `pixi run sync:gg4py`）",
            file=sys.stderr,
        )
        return 1
    sys.path.insert(0, str(KERNEL_SRC))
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


if __name__ == "__main__":
    sys.exit(main())
