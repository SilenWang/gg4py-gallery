"""`pixi run pages:exists`：判断 Cloudflare Pages 项目是否已存在。

`wrangler pages project list --json` 的返回可能是数组，也可能包一层
`{"result": [...]}`；两种都接受。凭据从 `CLOUDFLARE_API_TOKEN` /
`CLOUDFLARE_ACCOUNT_ID` 读，由 wrangler 自己消费。

退出码分三档，调用方据此决定要不要 `pixi run deploy:init`：

    0  项目已存在
    1  项目不存在
    2  查询本身失败（缺凭据、网络、API 报错）——此时不应该去创建项目
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRANGLER = ROOT / "node_modules" / ".bin" / "wrangler"
PROJECT = "gg4py-gallery"


def main() -> int:
    try:
        result = subprocess.run(
            [str(WRANGLER), "pages", "project", "list", "--json"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        print(f"查询 Pages 项目失败：{detail[-500:]}", file=sys.stderr)
        return 2

    stdout = result.stdout.strip()
    # wrangler 偶尔会在 JSON 前打印提示行，取第一个 `[` 或 `{` 起的内容。
    start = min(
        (i for i in (stdout.find("["), stdout.find("{")) if i >= 0),
        default=-1,
    )
    if start < 0:
        print(f"wrangler 没有返回 JSON：{stdout[:200]}", file=sys.stderr)
        return 2
    try:
        payload = json.loads(stdout[start:])
    except json.JSONDecodeError:
        print(f"wrangler 返回的不是合法 JSON：{stdout[:200]}", file=sys.stderr)
        return 2
    items = payload.get("result", payload) if isinstance(payload, dict) else payload
    # wrangler 4.171.0 的 `--json` 输出的是**表格列名**而不是 API 字段名：
    # `{"Project Name": ..., "Project Domains": ..., "Git Provider": ...}`。
    # 同时保留 `name` 兜底，避免上游哪天改回 API 结构后这里再静默失效。
    exists = any(
        (item.get("Project Name") or item.get("name")) == PROJECT
        for item in items or []
    )
    print(f"{PROJECT}: {'已存在' if exists else '不存在'}")
    return 0 if exists else 1


if __name__ == "__main__":
    raise SystemExit(main())
