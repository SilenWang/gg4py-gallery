"""SIL-1356 · gallery 去硬编码迁移的双端 IR 逐字节对比。

同一条示例源码（`dist/data/code/<case>.py`，由 `build:data` 从 `plot.py` 转出）
分别在 CPython 与 Node-Pyodide 里跑 `ggcore.script.run_script`（与浏览器编辑器
「运行」同一个入口），逐条比较 IR 的 sha256 / 字节数 / 节点数。

用法：
    pixi run datasets:parity

依赖：`dist/data/code/`（`build:data`）与 `dist/runtime/`（`build:runtime`）；
`datasets:parity` 任务的 depends-on 已包含 `build:runtime`。远端大数据集
（`diamonds`）在 Pyodide 侧经 `ggio.datasets` 的 `pyxhr` 从本地静态服务
`dist/runtime/datasets/` 按内容寻址拉取，验证同源路径与 sha256 校验。
"""

from __future__ import annotations

import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
RUNTIME = DIST / "runtime"
CODE = DIST / "data" / "code"
WORK = ROOT / ".cache" / "datasets-parity"
CPYTHON_RUNNER = ROOT / "tools" / "datasets" / "run_cases.py"
NODE_RUNNER = ROOT / "tools" / "datasets" / "run_cases.mjs"


def kernel_root() -> Path:
    override = os.environ.get("GG4PY_SRC", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return ROOT / ".cache" / "gg4py"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class _Server:
    def __enter__(self) -> str:
        handler = partial(_QuietHandler, directory=str(RUNTIME))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return f"http://127.0.0.1:{self.httpd.server_address[1]}/"

    def __exit__(self, *exc: object) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def run_cpython(out: Path) -> dict:
    env = dict(os.environ)
    kernel_src = str(kernel_root() / "src")
    paths = [kernel_src] + [part for part in env.get("PYTHONPATH", "").split(os.pathsep) if part]
    env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
    subprocess.run(
        [
            sys.executable,
            str(CPYTHON_RUNNER),
            "--code-dir",
            str(CODE),
            "--out",
            str(out),
        ],
        check=True,
        cwd=ROOT,
        env=env,
    )
    return json.loads(out.read_text(encoding="utf-8"))


def run_pyodide(out: Path, base_url: str) -> dict:
    node = shutil.which("node")
    if node is None:
        raise SystemExit("datasets:parity: `node` 不在 PATH 上（应由 pixi 提供 nodejs）")
    subprocess.run(
        [
            node,
            str(NODE_RUNNER),
            "--code-dir",
            str(CODE),
            "--out",
            str(out),
            "--base-url",
            base_url,
        ],
        check=True,
        cwd=ROOT,
    )
    return json.loads(out.read_text(encoding="utf-8"))


def aggregate(report: dict) -> str:
    digest = hashlib.sha256()
    for name in sorted(report["cases"]):
        digest.update(name.encode())
        digest.update(str(report["cases"][name]["sha256"]).encode())
        digest.update(b"\x00")
    return digest.hexdigest()


def main() -> int:
    if not CODE.is_dir():
        raise SystemExit("缺少 dist/data/code：先跑 `pixi run build:data`")
    if not (RUNTIME / "pyodide" / "pyodide.mjs").is_file():
        raise SystemExit("缺少 dist/runtime：先跑 `pixi run build:runtime`")
    WORK.mkdir(parents=True, exist_ok=True)

    with _Server() as base_url:
        cpython = run_cpython(WORK / "cpython.json")
        pyodide = run_pyodide(WORK / "pyodide.json", base_url)

    problems: list[str] = []
    names = sorted(set(cpython["cases"]) | set(pyodide["cases"]))
    print(f"{'case':<42}{'bytes':>8}  {'sha256':<16} CPython / Pyodide")
    for name in names:
        left = cpython["cases"].get(name)
        right = pyodide["cases"].get(name)
        if left is None or right is None:
            problems.append(f"{name}: 只有一端产出（cpython={bool(left)} pyodide={bool(right)}）")
            print(f"{name:<42}{'-':>8}  {'-':<16} MISSING")
            continue
        same = (
            left["sha256"] == right["sha256"]
            and left["bytes"] == right["bytes"]
            and left["nodes"] == right["nodes"]
        )
        print(
            f"{name:<42}{left['bytes']:>8,d}  {left['sha256'][:16]:<16} "
            f"{'一致' if same else '不一致'}"
        )
        if not same:
            problems.append(
                f"{name}: IR 不同（cpython {left['bytes']} B {left['sha256']} / "
                f"pyodide {right['bytes']} B {right['sha256']}）"
            )

    for runtime_name, report in (("cpython", cpython), ("pyodide", pyodide)):
        for name, message in sorted(report["failed"].items()):
            problems.append(f"{name}: {runtime_name} 侧运行失败 —— {message}")

    total_bytes = sum(int(item["bytes"]) for item in cpython["cases"].values())
    print(
        f"cases: {len(names)} · 双端一致: {len(names) - len(problems)} · "
        f"CPython IR 合计 {total_bytes:,d} B"
    )
    print(f"cpython aggregate sha256: {aggregate(cpython)}")
    print(f"pyodide aggregate sha256: {aggregate(pyodide)}")
    print(
        f"runtime: CPython {cpython['python']} / Pyodide {pyodide['python']}"
        + (f"（{len(pyodide['failed'])} 失败）" if pyodide["failed"] else "")
    )

    if problems:
        for problem in problems:
            print("  ! " + problem, file=sys.stderr)
        return 1
    if not names:
        print("没有任何调用 load_dataset 的示例：迁移面为空", file=sys.stderr)
        return 1
    print("ok — 全部迁移示例的 IR 在 CPython 与 Pyodide 两端逐字节一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
