"""`pixi run dev`：本地静态服务。

- `dist/` 为站点根；
- 发送 COOP/COEP（stage 3 的 Pyodide 需要 `crossOriginIsolated`，本阶段先按生产口径）；
  `--no-isolation` 可关掉这三条头，用来验证「静态托管不能改响应头时靠 terminate
  恢复」（技术方案 §10.2 / §14）；
- 若存在 `.br` 预压缩产物则回放（stage 4 生成，本阶段通常没有）；
- 不做目录列表，`/` 落到 `index.html`，`?case=` 深链由前端处理。
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import http.server
import os
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".cbor": "application/cbor",
    ".woff2": "font/woff2",
    ".png": "image/png",
}


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, **MIME}
    #: `--no-isolation` 时为 False：不发送 COOP/COEP，`crossOriginIsolated` 因此为 false。
    isolation = True

    def end_headers(self) -> None:  # noqa: D102
        if self.isolation:
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self) -> None:  # noqa: N802
        path = self.translate_path(self.path)
        br = Path(path + ".br")
        accepts = "br" in self.headers.get("Accept-Encoding", "")
        if accepts and br.is_file() and not Path(path).is_file():
            data = br.read_bytes()
            self.send_response(200)
            self.send_header("Content-Encoding", "br")
            self.send_header("Content-Type", self.guess_type(str(Path(path))))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        super().do_GET()

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        if os.environ.get("GALLERY_QUIET") != "1":
            super().log_message(format, *args)


def free_port(start: int) -> int:
    for port in range(start, start + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) != 0:
                return port
    raise RuntimeError("找不到空闲端口")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument(
        "--no-isolation",
        action="store_true",
        help="不发送 COOP/COEP：验证无 SharedArrayBuffer 时 terminate 兜底（技术方案 §10.2）",
    )
    args = parser.parse_args()

    if not (DIST / "index.html").is_file():
        print("dist/index.html 不存在：先跑 `pixi run build`")
        return 1

    port = args.port or free_port(8000)
    if args.no_isolation:
        # `SimpleHTTPRequestHandler.__init__` 只认 `directory=`；isolation 是类属性。
        Handler.isolation = False
    handler = functools.partial(Handler, directory=str(DIST))
    with http.server.ThreadingHTTPServer((args.host, port), handler) as server:
        print(f"http://{args.host}:{port}/  (根目录 dist/)")
        with contextlib.suppress(KeyboardInterrupt):
            server.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
