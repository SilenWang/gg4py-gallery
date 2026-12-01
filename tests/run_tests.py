"""`pixi run test:site` / `test:editor` 的入口：给 Playwright 一个**唯一**端口。

Playwright 的 worker 进程会重新加载 `playwright.config.ts`，配置里现算随机端口会
让 `baseURL` 与 `webServer` 落在不同端口（Stage 3 踩过：webServer 8596、测试 8876）。
端口在父进程算一次、经环境变量传给 Playwright 与它的 worker，两处因此一致。

并行口径（Stage 4）：共享工作区里两次 `pixi run check` 同时跑时，两个父进程各挑
一个空闲端口；极小的概率会挑到同一个（选端口与 serve.py 绑定之间有时间窗）。
这时 Playwright 报 "is already used"，这里**换端口重试**，而不是复用别人的服务：
`playwright.config.ts` 的 `reuseExistingServer` 恒为 `false`，任何情况下都不会
复用到另一个任务的旧 `dist`。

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
ATTEMPTS = 3
#: Playwright 在端口被占时的报错片段（不同版本措辞不同，宽松匹配）。
PORT_BUSY = ("is already used", "EADDRINUSE", "address already in use")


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
    command = [
        str(ROOT / "node_modules" / ".bin" / "playwright"),
        "test",
        "-c",
        "tests/playwright.config.ts",
        *argv,
    ]
    explicit = int(os.environ.get("GALLERY_TEST_PORT", "0"))
    for attempt in range(1, ATTEMPTS + 1):
        # 显式指定的端口只在第一次尝试时用；重试必须换一个新的空闲端口。
        port = explicit if explicit and attempt == 1 else free_port()
        env = {**os.environ, "GALLERY_TEST_PORT": str(port)}
        print(f"playwright: port {port} · {' '.join(argv)}", flush=True)
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        if result.returncode == 0:
            return 0
        output = result.stdout + result.stderr
        if attempt < ATTEMPTS and any(marker in output for marker in PORT_BUSY):
            print(
                f"playwright: 端口 {port} 被并行任务占用，换端口重试（{attempt}/{ATTEMPTS}）",
                file=sys.stderr,
            )
            continue
        return result.returncode
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
