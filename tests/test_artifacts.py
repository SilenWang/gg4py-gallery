"""静态产物的部署口径（技术方案 §11 / §15）：`_headers` 与 `.br` 回放。

构建脚本已经断言过一遍；这里对**线上约定的行为**再验一次：

1. `dist/_headers` 带 COOP/COEP（缺了 Pyodide 只能靠 terminate 恢复）；
2. `build:br` 的旁路文件是**有效的 brotli**，解压后与原文逐字节相同；
3. `serve.py`（本地与对拍用的静态服务）在 `Accept-Encoding: br` 时回放 `.br`
   并声明 `Content-Encoding: br`，不带该头时回原文件——这就是 README「部署」
   一节写的预压缩规则。
4. `index.html` 与 `app.css` 引用的每个资产都带同一个 `?v=<内容摘要>`：
   否则 7 天强缓存会拿旧 bundle 配新 HTML（SIL-1188）。
"""

from __future__ import annotations

import http.client
import re
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import brotli
import pytest

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT / "src" / "build"))

import serve  # noqa: E402

HEADERS = DIST / "_headers"
ASSET_REF = re.compile(r"(?:src|href)=\"(assets/[^\"?]+)(\?v=([A-Za-z0-9]+))?\"")
CSS_FONT_REF = re.compile(r"url\(\"?fonts/[^\"?)]+\?v=([A-Za-z0-9]+)\"?\)")


def _skip_without_dist() -> None:
    if not (DIST / "index.html").is_file():
        pytest.skip("先跑 `pixi run build`")


def test_headers_declare_isolation() -> None:
    _skip_without_dist()
    text = HEADERS.read_text(encoding="utf-8")
    assert "Cross-Origin-Opener-Policy: same-origin" in text
    assert "Cross-Origin-Embedder-Policy: require-corp" in text
    # 缓存不能是 immutable：产物文件名没有内容哈希（注释里可以出现这个词）。
    cache_lines = [
        line.strip() for line in text.splitlines() if line.strip().lower().startswith("cache-control:")
    ]
    assert cache_lines, "_headers 没有 Cache-Control 规则"
    assert all("immutable" not in line for line in cache_lines)


def test_precompressed_assets_are_valid_brotli() -> None:
    _skip_without_dist()
    for name in ("index.html", "assets/app.css", "assets/app.js", "data/gallery.json"):
        path = DIST / name
        br = path.with_name(path.name + ".br")
        assert br.is_file(), f"缺少 {br.relative_to(ROOT)}（先跑 `pixi run build:br`）"
        assert brotli.decompress(br.read_bytes()) == path.read_bytes(), f"{name}.br 与原文不一致"


def test_assets_carry_one_content_version() -> None:
    """`/assets/*` 是 7 天强缓存：引用的 URL 必须随内容换版（SIL-1188）。"""
    _skip_without_dist()
    html = (DIST / "index.html").read_text(encoding="utf-8")
    refs = ASSET_REF.findall(html)
    assert refs, "index.html 没有 assets/ 引用"
    unversioned = [path for path, query, _ in refs if not query]
    versions = {version for _, _, version in refs}
    assert not unversioned, f"index.html 里有不带 ?v= 的资产：{unversioned}"
    assert len(versions) == 1, f"index.html 的资产版本不一致：{sorted(versions)}"

    css_versions = set(CSS_FONT_REF.findall((DIST / "assets" / "app.css").read_text(encoding="utf-8")))
    assert css_versions == versions, f"app.css 字体版本 {sorted(css_versions)} ≠ HTML {sorted(versions)}"


class _Server:
    def __enter__(self) -> str:
        handler = serve.Handler
        handler.isolation = True
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **kw: handler(*a, directory=str(DIST), **kw))
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return f"127.0.0.1:{self.httpd.server_address[1]}"

    def __exit__(self, *exc: object) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def _get(host: str, path: str, encoding: str | None) -> http.client.HTTPResponse:
    connection = http.client.HTTPConnection(host, timeout=10)
    headers = {} if encoding is None else {"Accept-Encoding": encoding}
    connection.request("GET", path, headers=headers)
    return connection.getresponse()


def test_serve_replays_br_only_when_accepted() -> None:
    _skip_without_dist()
    import brotli as _brotli

    raw = (DIST / "assets" / "app.css").read_bytes()
    with _Server() as host:
        response = _get(host, "/assets/app.css", "gzip, br")
        body = response.read()
        assert response.status == 200
        assert response.getheader("Content-Encoding") == "br"
        assert response.getheader("Vary") == "Accept-Encoding"
        assert _brotli.decompress(body) == raw

        plain = _get(host, "/assets/app.css", None)
        assert plain.getheader("Content-Encoding") is None
        assert plain.read() == raw
