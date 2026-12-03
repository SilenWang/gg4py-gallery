"""`pixi run examples:build`：`docs/cases/<case>/` → `dist/examples/{ir,thumb}`。

R Graph Gallery / SRplot 复刻的图形示例（SIL-1092 起的批次）先落在本仓库的
`docs/cases/`，目录形状与内核 `docs/cases/<case>/` 一致：

    plot.py        # 返回 {"plot": ggplot(...), "size": [宽, 高]} 的浏览器可运行源码
    meta.toml      # family / features / title / source，口径同内核
    expected.svg   # 参考图（浏览器渲染器产出的同一张图，pt 尺寸与 IR 一致）
    data/*.csv     # 数据来源（plot.py 里内联同一份数值，浏览器编辑器不读磁盘）

这个任务只做两件事，都是 `build:data` 对内核 case 做的事：

1. `plot.py` → 编辑器源码（`case_source.editor_source`）→ 编译 → IR（CBOR）；
2. 校验 `expected.svg` 的根节点 pt 尺寸与 IR 的 `Scene.size` 一致，并把根节点
   改写成 px 作为缩略图（1 pt = 1 px，技术方案 §9）。

共享索引（`gallery.json` 的条数、族顺序、featured）由 leader 在批次收口时统一
接线，这里不写 `dist/data/gallery.json`，避免并行批次互相覆盖。
"""

from __future__ import annotations

import os
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_data  # noqa: E402
import case_source  # noqa: E402

CASES = ROOT / "docs" / "cases"
OUT = ROOT / "dist" / "examples"


def main() -> int:
    kernel = build_data.kernel_root()
    sys.path.insert(0, str(kernel / "src"))
    try:
        from ggcore import ir  # noqa: PLC0415
        from ggcore.metrics.fallback import default_metrics  # noqa: PLC0415
        from ggcore.plotspec import build_scene, load_plot  # noqa: PLC0415
    except ModuleNotFoundError as error:
        print(f"无法导入 ggcore（{error}）：先跑 `pixi run sync:gg4py`", file=sys.stderr)
        return 1

    cases = sorted(p for p in CASES.iterdir() if (p / "plot.py").is_file())
    if not cases:
        print(f"{CASES} 下没有示例", file=sys.stderr)
        return 1

    fixtures = case_source.load_fixtures(kernel)
    metrics = default_metrics()
    ir_dir = OUT / "ir"
    thumb_dir = OUT / "thumb"
    for directory in (ir_dir, thumb_dir):
        directory.mkdir(parents=True, exist_ok=True)
        for stale in directory.glob("*"):
            stale.unlink()

    started = time.time()
    failures: list[str] = []
    ir_bytes = 0
    thumbs = 0
    for case in cases:
        try:
            source, _ = case_source.editor_source(case, fixtures)
            compile(source, f"{case.name}.py", "exec")
            case_source.needs_for(source, str(tomllib.loads((case / "meta.toml").read_text())["family"]))
            scene = build_scene(load_plot(case), metrics=metrics)
            payload = ir.encode(scene)
            (ir_dir / f"{case.name}.cbor").write_bytes(payload)
            ir_bytes += len(payload)
            expected = case / "expected.svg"
            if not expected.is_file():
                raise FileNotFoundError("expected.svg 缺失（用浏览器渲染器出参考图）")
            build_data.rewrite_thumb_size(
                expected, thumb_dir / f"{case.name}.svg", (float(scene.size[0]), float(scene.size[1]))
            )
            thumbs += 1
        except Exception as error:  # 单条失败也要报全
            failures.append(f"{case.name}: {type(error).__name__}: {error}")

    if failures:
        print(f"{len(failures)} / {len(cases)} 条示例产出失败：", file=sys.stderr)
        for line in failures:
            print("  " + line, file=sys.stderr)
        return 1

    elapsed = time.time() - started
    print(
        f"examples: {len(cases)} cases · IR {ir_bytes / 1e6:.2f} MB · 缩略图 {thumbs} · "
        f"{elapsed:.1f}s · GG4PY_REV={os.environ.get('GG4PY_REV', '')[:12]}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
