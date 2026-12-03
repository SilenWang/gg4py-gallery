"""批次 7/8 的示例自检：`pixi run python examples/batch-07/check.py`。

逐例走与 `build:data` 完全同一条内核链路（`load_plot` → `build_scene` →
`ir.encode`），确认 10 个示例都能出 IR；不碰 `dist/`，也不改共享索引。

内核目录解析与 `src/build/build_data.py` 一致：`GG4PY_SRC` 优先，否则
`.cache/gg4py`（`pixi run sync:gg4py` 的检出）。
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REQUIRED_META = ("family", "title", "source", "data", "notes")
#: `build_data.rewrite_thumb_size()` 认得的根节点尺寸写法（pt，1 pt = 1 px）。
PT_ROOT = re.compile(r"""width=['"](?P<w>[\d.]+)pt['"]\s+height=['"](?P<h>[\d.]+)pt['"]""")


def kernel_root() -> Path:
    override = os.environ.get("GG4PY_SRC", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return ROOT / ".cache" / "gg4py"


def load_module(case: Path):
    spec = importlib.util.spec_from_file_location(f"batch07_{case.name}", case / "plot.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"无法加载 {case / 'plot.py'}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    kernel = kernel_root()
    if not (kernel / "src" / "ggcore").is_dir():
        print(f"{kernel} 不是 gg4py 检出：先跑 `pixi run sync:gg4py`", file=sys.stderr)
        return 1
    sys.path.insert(0, str(kernel / "src"))

    from ggcore import ir  # noqa: PLC0415
    from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
    from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415

    metrics = default_metrics()
    cases = sorted(p for p in HERE.iterdir() if (p / "meta.toml").is_file())
    failures: list[str] = []
    ir_bytes = 0
    for case in cases:
        try:
            meta = tomllib.loads((case / "meta.toml").read_text(encoding="utf-8"))
            missing = [key for key in REQUIRED_META if not str(meta.get(key, "")).strip()]
            if missing:
                raise ValueError(f"meta.toml 缺字段：{', '.join(missing)}")
            module = load_module(case)
            if not callable(getattr(module, "build", None)):
                raise ValueError("plot.py 没有 build()")
            scene = build_scene(load_plot(case), metrics=metrics)
            payload = ir.encode(scene)
            expected = case / "expected.svg"
            if not expected.is_file():
                raise FileNotFoundError("expected.svg 缺失（build:data 的三件套要求）")
            match = PT_ROOT.search(expected.read_text(encoding="utf-8"))
            if match is None:
                raise ValueError("expected.svg 根节点没有 `width='…pt' height='…pt'`")
            declared = (float(match.group("w")), float(match.group("h")))
            if any(abs(a - b) > 1e-6 for a, b in zip(declared, scene.size, strict=True)):
                raise ValueError(f"expected.svg 的 pt 尺寸 {declared} 与 IR 的 {scene.size} 不一致")
            ir_bytes += len(payload)
            print(f"ok   {case.name:32s} {scene.size[0]:g}×{scene.size[1]:g}pt  IR {len(payload)} B")
        except Exception as error:  # noqa: BLE001 - 逐例报全，不能只报第一条
            failures.append(f"{case.name}: {type(error).__name__}: {error}")

    print(f"\n{len(cases) - len(failures)}/{len(cases)} 例出 IR · 合计 {ir_bytes / 1e3:.1f} KB")
    if failures:
        print("\n失败：", file=sys.stderr)
        for line in failures:
            print("  " + line, file=sys.stderr)
        return 1
    if len(cases) != 10:
        print(f"本批应有 10 例，实际 {len(cases)} 例", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
