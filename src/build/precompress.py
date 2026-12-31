"""`pixi run build:br`：给站点壳层资源生成 `.br` 预压缩副本（技术方案 §11）。

`build_runtime` 已经给 Pyodide 运行时写过 `.br`（收益 ≥ 2% 才写）；这里补上
图库首屏与编辑器入口：

    index.html · guide.html · assets/app.js · assets/guide.js · assets/app.css
    assets/editor.js · assets/worker.js · data/gallery.json

不压缩 `data/ir/*`、`data/thumb/*`：它们是懒加载资源，交给托管方的动态压缩
（Cloudflare 自动 Brotli）更省事，也不必为 79 × 2 个文件多存一份。

`.br` 的消费方有两个，规则写在 README「部署」里：

- `src/build/serve.py`（本地 / 对拍）：请求带 `Accept-Encoding: br` 且同名 `.br`
  存在时直接回放，响应带 `Content-Encoding: br` 与 `Vary: Accept-Encoding`；
- 任意支持预压缩静态资源的托管（nginx `brotli_static on`、Caddy `precompressed br`）。

Cloudflare Pages 不读 `.br` 旁路文件（它在边缘动态压缩），所以 `.br` 只影响自托管
与本地口径，不影响线上字节数——`bytes:check` 用它们换算的正是这条路径下的 wire 字节。
"""

from __future__ import annotations

import sys
from pathlib import Path

import brotli

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"

#: 与 `bytes_check.TEXT_ASSETS` / `EDITOR_ASSETS` 同一份清单。
TARGETS = (
    "index.html",
    "guide.html",
    "assets/app.js",
    "assets/guide.js",
    "assets/app.css",
    "assets/editor.js",
    "assets/worker.js",
    "data/gallery.json",
)
QUALITY = 11


def main() -> int:
    missing = [name for name in TARGETS if not (DIST / name).is_file()]
    if missing:
        print("缺少产物：" + ", ".join(missing), file=sys.stderr)
        print("先跑 `pixi run build`", file=sys.stderr)
        return 1

    total_raw = total_wire = 0
    print(f"{'资源':<28}{'原始':>10}{'br':>10}{'压缩率':>9}")
    for name in TARGETS:
        path = DIST / name
        payload = brotli.compress(path.read_bytes(), quality=QUALITY)
        target = path.with_name(path.name + ".br")
        target.write_bytes(payload)
        raw = path.stat().st_size
        total_raw += raw
        total_wire += len(payload)
        saved = 1 - len(payload) / raw
        print(f"{name:<28}{raw / 1024:>9.1f}K{len(payload) / 1024:>9.1f}K{saved:>8.0%}")
    print(f"{'合计':<28}{total_raw / 1024:>9.1f}K{total_wire / 1024:>9.1f}K")
    return 0


if __name__ == "__main__":
    sys.exit(main())
