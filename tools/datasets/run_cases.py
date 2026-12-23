"""SIL-1356 · 迁移后的 gallery 示例在 CPython / Pyodide 两端各跑一遍。

这个文件在两端执行同一份代码：输入是 `dist/data/code/<case>.py`（编辑器源码，
`build:data` 从 `docs/cases/<case>/plot.py` 转出来的同一份），走
`ggcore.script.run_script`——与浏览器编辑器点击「运行」完全同一条路，比较
IR 的 sha256、字节数与节点数。

只跑**引用了 `ggio.datasets.load_dataset` 的示例**（迁移面本身就是验收对象）；
数据集资产（内置小数据集随 `gg4py.tar`，大数据集走同源 `datasets/`）由
`build:runtime` 与 `--base-url` 提供。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from pathlib import Path


def runtime_name() -> str:
    return "pyodide" if sys.platform == "emscripten" else "cpython"


def discover(code_dir: Path) -> list[Path]:
    """编辑器源码里调用 `load_dataset(` 的案例，按 case id 排序。"""
    return sorted(
        (
            path
            for path in code_dir.glob("*.py")
            if "load_dataset(" in path.read_text(encoding="utf-8")
        ),
        key=lambda path: path.stem,
    )


#: 远程 URL / 大数据集回退的冒烟脚本：`diamonds` 不在浏览器首屏 tar 里，
#: Pyodide 侧必须经 `ggio.datasets` 的 `pyxhr` 从同源 `datasets/<name>-<sha8>.csv`
#: 拉取并校验 sha256 / size。两端各跑一遍并比 IR，证明回退拿到的字节与包内一致。
REMOTE_SMOKE_CASE = "dataset-remote-diamonds"
REMOTE_SMOKE_SOURCE = """\
from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot
from ggio.frame import to_column_table


def build():
    diamonds = load_dataset("diamonds")
    table = to_column_table(
        {
            "carat": [float(v) for v in diamonds.column("carat").values[:3]],
            "price": [float(v) for v in diamonds.column("price").values[:3]],
        }
    )
    return {
        "plot": ggplot(table, aes(x="carat", y="price")) + geom_point(),
        "size": [4.0, 3.0],
    }
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="gallery load_dataset 示例 → IR 摘要")
    parser.add_argument("--code-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-url", default=None, help="Pyodide 侧 datasets 的 base URL")
    args = parser.parse_args(argv)

    if args.base_url:
        os.environ["GGIO_DATASETS_BASE_URL"] = args.base_url

    from ggcore.script import run_script  # noqa: PLC0415

    cases: list[Path] = discover(args.code_dir)
    if not cases:
        print(f"{args.code_dir} 里没有调用 load_dataset 的案例", file=sys.stderr)
        return 2
    sources = [(path.stem, path.read_text(encoding="utf-8")) for path in cases]
    sources.append((REMOTE_SMOKE_CASE, REMOTE_SMOKE_SOURCE))

    entries: dict[str, dict[str, object]] = {}
    failed: dict[str, str] = {}
    total_bytes = 0
    started = time.perf_counter()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for name, source in sources:
            try:
                result = run_script(source, filename=f"{name}.py")
                meta = result.meta
                entries[name] = {
                    "sha256": meta["digest"],
                    "bytes": meta["bytes"],
                    "nodes": meta["nodes"],
                }
                total_bytes += int(meta["bytes"])
            except Exception as exc:  # 单条失败也要报全，不能只报第一条
                failed[name] = f"{type(exc).__name__}: {exc}"

    report = {
        "runtime": runtime_name(),
        "python": ".".join(str(part) for part in sys.version_info[:3]),
        "cases": entries,
        "failed": failed,
        "total_bytes": total_bytes,
        "elapsed_ms": round((time.perf_counter() - started) * 1000.0, 3),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"{report['runtime']}: {len(entries)} cases, {len(failed)} failed, {total_bytes} B, "
        f"{report['elapsed_ms']:.0f} ms"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
