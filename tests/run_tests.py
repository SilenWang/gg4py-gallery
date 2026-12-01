"""`pixi run test:site` / `test:editor` 的入口：给 Playwright 一个**唯一**端口。

Playwright 的 worker 进程会重新加载 `playwright.config.ts`，配置里现算随机端口会
让 `baseURL` 与 `webServer` 落在不同端口（Stage 3 踩过：webServer 8596、测试 8876）。
端口在父进程算一次、经环境变量传给 Playwright 与它的 worker，两处因此一致。

用法：

    python tests/run_tests.py site.spec.ts
    python tests/run_tests.py editor.spec.ts
"""

from __future__ import annotations

import os
import random
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def free_port(start: int = 8300, end: int = 9200) -> int:
    """在区间里随机挑一个当前没人监听的端口（`RANDOM` 在 deno_task_shell 里不可用）。"""
    candidates = list(range(start, end))
    random.shuffle(candidates)
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise SystemExit(f"{start}-{end} 没有空闲端口")


def main(argv: list[str]) -> int:
    if not argv:
        print("用法：python tests/run_tests.py <spec.ts> [playwright args…]", file=sys.stderr)
        return 2
    port = int(os.environ.get("GALLERY_TEST_PORT", "0")) or free_port()
    env = {**os.environ, "GALLERY_TEST_PORT": str(port)}
    command = [
        str(ROOT / "node_modules" / ".bin" / "playwright"),
        "test",
        "-c",
        "tests/playwright.config.ts",
        *argv,
    ]
    print(f"playwright: port {port} · {' '.join(argv)}", flush=True)
    return subprocess.run(command, cwd=ROOT, env=env).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
