"""`pixi run check` 的收口：lint + 单测。

`build` / `test:site` / `bytes:check` / `parity:ci` 已由 pixi 的 depends-on 跑过，
这里不重复；只跑它们覆盖不到的静态检查与 Python 单测。

    lint  = ruff（src/build、tests、tools/datasets）+ tsc --noEmit（src/site、tests）
          + tsc --noEmit -p tsconfig.render.json（渲染器单独开 noUncheckedIndexedAccess）
          + tsc --noEmit -p tsconfig.functions.json（Pages Function，SIL-1394）
    单测  = pytest tests/
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def step(name: str, command: list[str]) -> bool:
    print(f"\n▶ {name}")
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0:
        print(f"✘ {name} 失败（退出码 {result.returncode}）")
        return False
    print(f"✔ {name}")
    return True


def main() -> int:
    checks = [
        ("ruff", ["ruff", "check", "src/build", "tests", "tools/datasets"]),
        ("tsc", ["node_modules/.bin/tsc", "--noEmit"]),
        # 渲染器单独一遍：noUncheckedIndexedAccess 只在它身上开（tsconfig.render.json）。
        ("tsc:render", ["node_modules/.bin/tsc", "--noEmit", "-p", "tsconfig.render.json"]),
        # Pages Function（functions/mcp.ts，SIL-1394）：worker 侧口径单独一遍。
        ("tsc:functions", ["node_modules/.bin/tsc", "--noEmit", "-p", "tsconfig.functions.json"]),
        ("pytest", [sys.executable, "-m", "pytest", "-q", "tests"]),
        # 文档口径：README / docs 的相对链接、分篇命名与 `pixi run` 命令约定。
        ("docs:check", [sys.executable, "src/build/check_docs.py"]),
    ]
    for name, command in checks:
        if not step(name, command):
            return 1
    print("\n✔ check 全绿")
    return 0


if __name__ == "__main__":
    sys.exit(main())
