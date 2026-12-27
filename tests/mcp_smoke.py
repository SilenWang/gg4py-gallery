"""`pixi run test:mcp`：只读 HTTP MCP 服务的门禁测试（SIL-1395）。

起本地 `wrangler pages dev dist`（与 `pixi run dev:mcp` 同一入口），对 `/mcp`
逐项打 HTTP。不依赖生产域名、不需要任何凭据，也不改 MCP 工具的行为 / 契约
（只按 Stage 2 交付的契约断言）。覆盖：

- `server/discover` / `tools/list`：协议版本 2026-07-28、恰好 6 个只读工具
  （无 `render_*` / `validate_*` / 写工具，全部 `readOnlyHint`）；
- 6 个工具：`get_started`、`search_cases`（关键词 / 族 / 标签，默认 8 条、上限 20）、
  `get_case`（源码与 `dist/data/code/<id>.py` 逐字一致）、`get_drawing_guide`
  （52 族全覆盖 + 未知族 `missing`）、`get_syntax_guide`（目录 + 单篇全文，
  `gg4pyRev` 与 `GG4PY_REV` pin 一致）；
- 未知 id / family / doc 的结构化错误（-32602 + `data.code`）；
- `GET /mcp` → 405 + `Allow: POST`；
- `Origin` 三态（白名单放行 / 其他 403 / 无 Origin 放行）与 OPTIONS 预检；
- 不支持的 `MCP-Protocol-Version` 头 → 400；批量数组 → 400；
- 旧版兼容（SIL-1408）：`initialize` 握手（协商默认 2025-06-18、头优先、头回填、
  无 `Mcp-Session-Id`）、legacy 版本头不再 400、完整 legacy 序列四步全通；
- 版本一致性：`catalogVersion` 三处产物与响应同值，`gg4pyRev` == `pixi.toml` 的 pin；
- 站点响应头不被 Function 破坏：COOP / COEP / nosniff，`/data/gallery.json` 仍可达。

案例 id、族 key、标签全部从 `dist/data/` 产物里读，不写死。
最后打印「N 例 · 通过 M」，任何失败退出码非 0。
"""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
WRANGLER = ROOT / "node_modules" / ".bin" / "wrangler"
MCP_LOG = ROOT / ".cache" / "mcp-smoke.log"
MCP_PATH = "/mcp"
PROTOCOL_VERSION = "2026-07-28"
#: SIL-1408 旧版兼容：默认 legacy 协商版本（functions/mcp.ts 同口径）。
DEFAULT_LEGACY_VERSION = "2025-06-18"
#: SIL-1408 旧版兼容：入站接受的 legacy 版本头全集（functions/mcp.ts 同口径）。
LEGACY_HEADER_VERSIONS = ("2024-11-05", "2025-03-26", DEFAULT_LEGACY_VERSION, "2025-11-25")
#: `tools/list` 必须恰好是这 6 个只读工具（SIL-1394 契约）。
EXPECTED_TOOLS = {
    "get_started",
    "get_syntax_guide",
    "list_families",
    "search_cases",
    "get_case",
    "get_drawing_guide",
}
#: Origin 白名单（functions/mcp.ts 同口径）：无 Origin 放行，其余 403。
ALLOWED_ORIGINS = (
    "https://gg4py.link",
    "https://gg4py-gallery.pages.dev",
    "http://localhost:8788",
)
DENIED_ORIGIN = "https://evil.example.com"
READY_TIMEOUT_S = 180.0
REQUEST_TIMEOUT_S = 30.0


def pinned_gg4py_rev() -> str:
    """`pixi.toml` 的 `GG4PY_REV` pin（与 pixi activation env 同源）。"""
    manifest = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
    return str(manifest["activation"]["env"]["GG4PY_REV"])


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class LocalPages:
    """本地 `wrangler pages dev dist`：静态产物 + 根目录 functions/ 一起服务。"""

    def __init__(self) -> None:
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self._proc: subprocess.Popen[bytes] | None = None
        self._log = None

    def __enter__(self) -> LocalPages:
        self.start()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.stop()

    def start(self) -> None:
        if not WRANGLER.is_file():
            raise SystemExit("缺 wrangler：先跑 `pixi run setup:node`")
        MCP_LOG.parent.mkdir(parents=True, exist_ok=True)
        self._log = MCP_LOG.open("wb")
        env = {**os.environ, "WRANGLER_SEND_METRICS": "false"}
        self._proc = subprocess.Popen(
            [str(WRANGLER), "pages", "dev", "dist", "--ip", "127.0.0.1", "--port", str(self.port)],
            cwd=ROOT,
            env=env,
            stdout=self._log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self._wait_ready()

    def _wait_ready(self) -> None:
        deadline = time.monotonic() + READY_TIMEOUT_S
        last_error = "connection refused"
        while time.monotonic() < deadline:
            if self._proc is not None and self._proc.poll() is not None:
                raise SystemExit(
                    f"wrangler 提前退出（code {self._proc.returncode}），日志：{MCP_LOG}"
                )
            try:
                with urllib.request.urlopen(self.base + "/", timeout=5) as response:
                    response.read()
                    return
            except urllib.error.HTTPError:
                return  # 任意 HTTP 状态都说明服务已就绪
            except OSError as error:
                last_error = str(error)
            time.sleep(0.5)
        raise SystemExit(f"wrangler 在 {READY_TIMEOUT_S:.0f}s 内未就绪：{last_error}")

    def stop(self) -> None:
        if self._log is not None:
            self._log.close()
            self._log = None
        if self._proc is None:
            return
        proc = self._proc
        self._proc = None
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            proc.wait(timeout=10)

    def request(
        self,
        method: str,
        path: str,
        *,
        body: object | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        """返回 (状态码, 小写头 dict, 正文)。4xx/5xx 不抛异常。"""
        data = None
        request_headers = dict(headers or {})
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            request_headers.setdefault("Content-Type", "application/json")
        request = urllib.request.Request(
            self.base + path, data=data, headers=request_headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_S) as response:
                status, raw = response.status, response.read()
                headers_out = {k.lower(): v for k, v in response.headers.items()}
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read()
            headers_out = {k.lower(): v for k, v in error.headers.items()}
        return status, headers_out, raw

    def rpc(
        self,
        method: str,
        params: dict[str, object] | None = None,
        *,
        msg_id: int = 1,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], dict[str, object]]:
        """一条 JSON-RPC 请求（带合规的 MCP-Protocol-Version 头）。"""
        body: dict[str, object] = {
            "jsonrpc": "2.0",
            "id": msg_id,
            "method": method,
        }
        if params is not None:
            body["params"] = params
        all_headers = {"MCP-Protocol-Version": PROTOCOL_VERSION, **(headers or {})}
        status, headers_out, raw = self.request("POST", MCP_PATH, body=body, headers=all_headers)
        payload = json.loads(raw) if raw.strip() else {}
        assert isinstance(payload, dict), f"响应不是 JSON 对象：{raw[:200]!r}"
        return status, headers_out, payload


def tool_payload(
    server: LocalPages, name: str, arguments: dict[str, object] | None = None
) -> dict[str, object]:
    """`tools/call` 成功路径：解开 result.content[0].text 里的工具载荷。"""
    status, _, payload = server.rpc(
        "tools/call", {"name": name, "arguments": arguments or {}}
    )
    assert status == 200, f"{name}: HTTP {status}"
    assert "error" not in payload, f"{name}: 期望成功，得到 error：{payload.get('error')}"
    result = payload["result"]
    assert isinstance(result, dict), f"{name}: result 不是对象"
    content = result["content"]
    assert isinstance(content, list) and content, f"{name}: content 为空"
    first = content[0]
    assert isinstance(first, dict) and first.get("type") == "text", f"{name}: content[0] 非 text"
    parsed = json.loads(first["text"])
    assert isinstance(parsed, dict), f"{name}: 载荷不是对象"
    return parsed


def tool_error(server: LocalPages, name: str, arguments: dict[str, object]) -> dict[str, object]:
    """`tools/call` 的结构化错误路径：返回 error 对象（-32602 + data）。"""
    status, _, payload = server.rpc(
        "tools/call", {"name": name, "arguments": arguments}
    )
    assert status == 200, f"{name}: 工具错误应走 HTTP 200，实际 {status}"
    error = payload.get("error")
    assert isinstance(error, dict), f"{name}: 期望 JSON-RPC error，得到 {payload}"
    assert error.get("code") == -32602, f"{name}: error.code 应为 -32602，得到 {error.get('code')}"
    data = error.get("data")
    assert isinstance(data, dict), f"{name}: error.data 缺失"
    return data


def load_artifacts() -> dict[str, object]:
    """读 `dist/data/` 三件产物；案例 id / 族 / 标签的选取全部以它们为准。"""
    paths = {
        "gallery": DIST / "data" / "gallery.json",
        "guides": DIST / "data" / "guides.json",
        "syntax": DIST / "data" / "syntax.json",
    }
    missing = [str(path.relative_to(ROOT)) for path in paths.values() if not path.is_file()]
    if missing:
        raise SystemExit("缺少 dist/ 产物：" + ", ".join(missing) + "（先跑 `pixi run build`）")
    artifacts = {name: json.loads(path.read_text(encoding="utf-8")) for name, path in paths.items()}
    gallery = artifacts["gallery"]
    assert gallery.get("cases"), "gallery.json 没有 cases"
    return artifacts


class Smoke:
    """用例计数：任何异常都算失败，最后统一汇报。"""

    def __init__(self) -> None:
        self.passed = 0
        self.failures: list[str] = []

    def case(self, name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
        except Exception as error:  # 门禁脚本：任何异常都是失败
            self.failures.append(f"{name}：{error}")
            print(f"  ✘ {name}\n      {error}")
        else:
            self.passed += 1
            print(f"  ✔ {name}")

    def report(self) -> int:
        total = self.passed + len(self.failures)
        if self.failures:
            print(f"\n✘ test:mcp 失败：{total} 例 · 通过 {self.passed} · 失败 {len(self.failures)}")
            for failure in self.failures:
                print(f"  - {failure}")
            return 1
        print(f"\n✔ test:mcp 通过：{total} 例 · 通过 {self.passed}")
        return 0


def run_checks(server: LocalPages, artifacts: dict[str, object], smoke: Smoke) -> None:
    gallery = artifacts["gallery"]
    guides = artifacts["guides"]
    syntax = artifacts["syntax"]
    rev = pinned_gg4py_rev()
    cases = gallery["cases"]
    families = gallery["families"]
    case_ids = {str(item["id"]) for item in cases}
    catalog_version = gallery["catalogVersion"]

    def versions_ok(payload: dict[str, object]) -> None:
        assert payload.get("catalogVersion") == catalog_version, "catalogVersion 与 gallery.json 不一致"
        assert payload.get("gg4pyRev") == rev, "gg4pyRev 与 pixi.toml 的 GG4PY_REV pin 不一致"

    # --- 协议入口 -----------------------------------------------------------

    def discover() -> None:
        status, headers, payload = server.rpc("server/discover")
        assert status == 200, f"HTTP {status}"
        result = payload["result"]
        assert result["protocolVersion"] == PROTOCOL_VERSION, "protocolVersion 不对"
        assert result["serverInfo"]["name"] == "gg4py-gallery", "serverInfo.name 不对"
        assert "tools" in result["capabilities"], "capabilities 缺 tools"
        assert "不执行" in result["instructions"], "instructions 未声明服务端不执行代码"
        assert headers.get("mcp-protocol-version") == PROTOCOL_VERSION, "响应未回填协议版本头"
        versions_ok(result)

    def tools_list() -> None:
        status, _, payload = server.rpc("tools/list")
        assert status == 200, f"HTTP {status}"
        names = {tool["name"] for tool in payload["result"]["tools"]}
        assert names == EXPECTED_TOOLS, f"tools/list 不是恰好 6 个约定工具：{sorted(names)}"

    def tools_readonly() -> None:
        status, _, payload = server.rpc("tools/list")
        assert status == 200, f"HTTP {status}"
        for tool in payload["result"]["tools"]:
            name = tool["name"]
            assert not name.startswith(("render_", "validate_")), f"出现执行 / 校验工具：{name}"
            annotations = tool["annotations"]
            assert annotations["readOnlyHint"] is True, f"{name}: readOnlyHint 应为 true"
            assert annotations["destructiveHint"] is False, f"{name}: destructiveHint 应为 false"

    # --- 6 个工具 -----------------------------------------------------------

    def get_started() -> None:
        payload = tool_payload(server, "get_started")
        assert "不执行" in payload["serverPolicy"], "serverPolicy 未声明服务端不执行代码"
        extras = {item["extra"] for item in payload["install"]["extras"]}
        assert {"render", "data", "diff", "all", None} <= extras, f"extras 矩阵不全：{extras}"
        assert len(payload["workflow"]) == 5, "workflow 不是 5 步"
        assert payload["python"] == ">=3.12", "python 口径不是 >=3.12"
        versions_ok(payload)

    def search_default() -> None:
        payload = tool_payload(server, "search_cases")
        assert payload["returned"] == 8, f"默认应返回 8 条，实际 {payload['returned']}"
        assert payload["limit"] == 8, "默认 limit 应为 8"
        assert payload["total"] == len(cases), f"空查询 total 应为全部案例 {len(cases)}"
        for item in payload["results"]:
            assert "code" not in item, "search_cases 摘要里不应带源码"
            assert item["url"].startswith("http"), "摘要缺站点链接"

    def search_keyword() -> None:
        target = str(cases[0]["id"])
        payload = tool_payload(server, "search_cases", {"query": target})
        ids = {item["id"] for item in payload["results"]}
        assert target in ids, f"按案例 id 检索不到 {target}"

    def search_family() -> None:
        family = next(item for item in families if item["count"] >= 2)
        key = family["key"]
        payload = tool_payload(server, "search_cases", {"family": key})
        assert all(item["family"] == key for item in payload["results"]), "族过滤漏了别的族"
        assert payload["total"] == family["count"], f"族 {key} 的 total 与 gallery.json 不一致"

    def search_tag() -> None:
        tag_item = next(item for item in gallery["tags"] if item["count"] >= 2)
        tag = tag_item["key"]
        payload = tool_payload(server, "search_cases", {"tag": tag})
        # 摘要不带 tags 字段，按 gallery.json 逐条复核标签命中
        by_id = {str(item["id"]): item for item in cases}
        for item in payload["results"]:
            assert tag in by_id[item["id"]]["tags"], f"{item['id']} 不含标签 {tag}"
        assert payload["total"] == tag_item["count"], f"标签 {tag} 的 total 与 gallery.json 不一致"

    def search_limit_cap() -> None:
        payload = tool_payload(server, "search_cases", {"limit": 1000})
        assert payload["limit"] == 20, "limit 超过上限未按 20 截断"
        assert payload["returned"] == 20, f"上限应为 20 条，实际 {payload['returned']}"
        payload = tool_payload(server, "search_cases", {"limit": 3})
        assert payload["returned"] == 3, f"limit=3 应返回 3 条，实际 {payload['returned']}"

    def search_unknown_family() -> None:
        data = tool_error(server, "search_cases", {"family": "no-such-family"})
        assert data["code"] == "unknown_family", f"data.code 应为 unknown_family，得到 {data['code']}"

    def get_case_known() -> None:
        target = str(cases[0]["id"])
        payload = tool_payload(server, "get_case", {"id": target})
        expected_code = (DIST / "data" / "code" / f"{target}.py").read_text(encoding="utf-8")
        assert payload["code"] == expected_code, f"{target}: 源码与 dist/data/code/{target}.py 不一致"
        assert payload["codePath"] == f"data/code/{target}.py", "codePath 不对"
        assert payload["run"]["command"] == f"python {target}.py", "run.command 不对"
        assert target in payload["deepLink"], "deepLink 缺案例 id"
        assert payload["previewUrl"], "缺预览图 URL"
        versions_ok(payload)

    def get_case_unknown() -> None:
        data = tool_error(server, "get_case", {"id": "no-such-case"})
        assert data["code"] == "unknown_case_id", f"data.code 应为 unknown_case_id，得到 {data['code']}"

    def drawing_guide_all_families() -> None:
        assert len(families) == 52, f"族数应为 52，实际 {len(families)}"
        for family in families:
            key = family["key"]
            payload = tool_payload(server, "get_drawing_guide", {"family": key})
            assert payload["family"] == key, f"{key}: family 回显不对"
            assert payload["summary"], f"{key}: 缺 summary"
            assert payload["data_shape"], f"{key}: 缺 data_shape"
            assert payload["key_params"], f"{key}: key_params 为空"
            assert payload["pitfalls"], f"{key}: pitfalls 为空"
            variants = payload["variants"]
            assert variants, f"{key}: variants 为空"
            dangling = [case_id for case_id in variants if case_id not in case_ids]
            assert not dangling, f"{key}: variants 悬空 {dangling}"
            versions_ok(payload)

    def list_families() -> None:
        payload = tool_payload(server, "list_families")
        assert payload["total"] == len(families) == 52, f"total 应为 52，得到 {payload['total']}"
        keys = {item["key"] for item in payload["families"]}
        assert keys == {family["key"] for family in families}, "族 key 集合与 gallery.json 不一致"
        statuses = {item["guideStatus"] for item in payload["families"]}
        # 52 族指南全覆盖（Stage 1 交付），所以不存在 guide_not_covered。
        assert statuses == {"covered"}, f"guideStatus 应全为 covered，得到 {statuses}"

    def drawing_guide_unknown_family() -> None:
        payload = tool_payload(server, "get_drawing_guide", {"family": "no-such-family"})
        assert payload["missing"] is True, "未知族应返回 missing: true"
        assert payload["reason"] == "unknown_family", f"reason 不对：{payload['reason']}"
        assert len(payload["availableFamilies"]) == 52, "availableFamilies 应为 52 族"
        versions_ok(payload)

    def syntax_catalog() -> None:
        payload = tool_payload(server, "get_syntax_guide")
        documents = syntax["documents"]
        assert payload["total"] == len(documents), "documents 条数与 syntax.json 不一致"
        assert len(payload["documents"]) == len(documents), "目录条数与 syntax.json 不一致"
        for item in payload["documents"]:
            assert item["id"] and item["title"], f"目录项缺 id / title：{item}"
        versions_ok(payload)

    def syntax_install_fulltext() -> None:
        documents = syntax["documents"]
        install = next(doc for doc in documents if doc.get("id") == "install")
        payload = tool_payload(server, "get_syntax_guide", {"doc": "install"})
        document = payload["document"]
        assert document["id"] == "install", "doc id 不对"
        assert document["content"], "install 缺正文 content"
        assert document["content"] == install["content"], "正文与 syntax.json 不一致"
        versions_ok(payload)

    def syntax_unknown_doc() -> None:
        data = tool_error(server, "get_syntax_guide", {"doc": "no-such-doc"})
        assert data["code"] == "unknown_syntax_doc", f"data.code 不对：{data['code']}"

    # --- 版本一致性（产物层面） ------------------------------------------------

    def version_consistency() -> None:
        assert guides["catalogVersion"] == catalog_version, "guides.json 的 catalogVersion 不一致"
        assert syntax["catalogVersion"] == catalog_version, "syntax.json 的 catalogVersion 不一致"
        assert guides["gg4pyRev"] == rev, "guides.json 的 gg4pyRev 与 pin 不一致"
        assert syntax["gg4pyRev"] == rev, "syntax.json 的 gg4pyRev 与 pin 不一致"

    # --- HTTP 层：405 / Origin / 头校验 ---------------------------------------

    def get_mcp_405() -> None:
        status, headers, raw = server.request("GET", MCP_PATH)
        assert status == 405, f"GET /mcp 应 405，实际 {status}"
        assert headers.get("allow") == "POST", f"缺 Allow: POST，得到 {headers.get('allow')}"
        payload = json.loads(raw)
        assert payload["error"]["code"] == -32600, "405 正文应是 JSON-RPC error"

    def origin_allowed() -> None:
        for origin in ALLOWED_ORIGINS:
            status, headers, payload = server.rpc(
                "server/discover", headers={"Origin": origin}
            )
            assert status == 200, f"Origin {origin} 被拒（HTTP {status}）"
            assert headers.get("access-control-allow-origin") == origin, f"Origin {origin} 未回填 ACAO"
            assert "result" in payload, f"Origin {origin} 未返回 result"

    def origin_denied() -> None:
        status, _, _ = server.rpc("server/discover", headers={"Origin": DENIED_ORIGIN})
        assert status == 403, f"非白名单 Origin 应 403，实际 {status}"

    def origin_absent_allowed() -> None:
        status, _, payload = server.rpc("server/discover")
        assert status == 200, f"无 Origin 的非浏览器客户端应放行，实际 {status}"
        assert "result" in payload, "无 Origin 请求未返回 result"

    def options_preflight() -> None:
        status, headers, _ = server.request(
            "OPTIONS", MCP_PATH, headers={"Origin": "https://gg4py.link"}
        )
        assert status == 204, f"预检应 204，实际 {status}"
        assert "POST" in headers.get("allow", ""), "预检 Allow 缺 POST"
        assert headers.get("access-control-allow-origin") == "https://gg4py.link", "预检缺 ACAO"
        status, _, _ = server.request("OPTIONS", MCP_PATH, headers={"Origin": DENIED_ORIGIN})
        assert status == 403, f"预检非白名单 Origin 应 403，实际 {status}"

    def bad_protocol_version() -> None:
        status, _, payload = server.rpc(
            "server/discover", headers={"MCP-Protocol-Version": "1996-11-01"}
        )
        assert status == 400, f"不支持的版本头应 400，实际 {status}"
        supported = payload["error"]["data"]["supported"]
        assert PROTOCOL_VERSION in supported, "400 未给出支持的版本列表"

    def batch_rejected() -> None:
        batch = [{"jsonrpc": "2.0", "id": 1, "method": "server/discover"}]
        status, _, raw = server.request(
            "POST", MCP_PATH, body=batch, headers={"MCP-Protocol-Version": PROTOCOL_VERSION}
        )
        assert status == 400, f"批量数组应 400，实际 {status}"
        payload = json.loads(raw)
        assert payload["error"]["code"] == -32600, "批量拒绝的 error.code 不对"

    def site_headers_intact() -> None:
        status, headers, _ = server.request("GET", "/")
        assert status == 200, f"GET / 应 200，实际 {status}"
        assert headers.get("cross-origin-opener-policy") == "same-origin", "COOP 头丢失"
        assert headers.get("cross-origin-embedder-policy") == "require-corp", "COEP 头丢失"
        assert headers.get("x-content-type-options") == "nosniff", "nosniff 头丢失"
        status, _, raw = server.request("GET", "/data/gallery.json")
        assert status == 200, f"GET /data/gallery.json 应 200，实际 {status}"
        assert json.loads(raw).get("catalogVersion") == catalog_version, "gallery.json 内容不对"

    # --- SIL-1408 旧版兼容：initialize 握手与 legacy 版本头 -----------------------

    def initialize_legacy_roundtrip() -> None:
        """无版本头的 initialize：按正文协商 2025-06-18，头回填同值，不发 Mcp-Session-Id。"""
        body = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": DEFAULT_LEGACY_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "workbuddy", "version": "0.0.0"},
            },
        }
        status, headers, raw = server.request("POST", MCP_PATH, body=body)
        assert status == 200, f"initialize 应 200，实际 {status}"
        result = json.loads(raw)["result"]
        assert result["protocolVersion"] == DEFAULT_LEGACY_VERSION, (
            f"initialize 应协商 {DEFAULT_LEGACY_VERSION}，得到 {result['protocolVersion']}"
        )
        assert headers.get("mcp-protocol-version") == DEFAULT_LEGACY_VERSION, "响应头未回填协商版本"
        assert "mcp-session-id" not in headers, "initialize 不应发 Mcp-Session-Id"
        assert "tools" not in result, "initialize 结果不应携带 tools 列表"
        assert result["capabilities"]["tools"]["listChanged"] is False, "capabilities.tools.listChanged 不对"
        assert result["serverInfo"]["name"] == "gg4py-gallery", "serverInfo.name 不对"
        assert "不执行" in result["instructions"], "instructions 未声明服务端不执行代码"
        versions_ok(result)

    def initialize_header_wins() -> None:
        """头与正文版本不一致时以头为准（传输层协商，头优先）。"""
        body = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "initialize",
            "params": {"protocolVersion": DEFAULT_LEGACY_VERSION},
        }
        status, headers, raw = server.request(
            "POST", MCP_PATH, body=body, headers={"MCP-Protocol-Version": "2025-03-26"}
        )
        assert status == 200, f"initialize 应 200，实际 {status}"
        result = json.loads(raw)["result"]
        assert result["protocolVersion"] == "2025-03-26", "头版本应优先于正文版本"
        assert headers.get("mcp-protocol-version") == "2025-03-26", "响应头应回填头版本"
        assert "mcp-session-id" not in headers, "initialize 不应发 Mcp-Session-Id"

    def initialize_unknown_version_defaults() -> None:
        """initialize 带未知 / 缺失 protocolVersion：协商到默认 legacy 2025-06-18。"""
        for params in ({"protocolVersion": "1996-11-01"}, {}, None):
            body: dict[str, object] = {"jsonrpc": "2.0", "id": 3, "method": "initialize"}
            if params is not None:
                body["params"] = params
            status, headers, raw = server.request("POST", MCP_PATH, body=body)
            assert status == 200, f"initialize 应 200，实际 {status}"
            result = json.loads(raw)["result"]
            assert result["protocolVersion"] == DEFAULT_LEGACY_VERSION, (
                f"params={params} 应默认协商 {DEFAULT_LEGACY_VERSION}，得到 {result['protocolVersion']}"
            )
            assert headers.get("mcp-protocol-version") == DEFAULT_LEGACY_VERSION, "响应头未回填默认 legacy 版本"
            assert "mcp-session-id" not in headers, "initialize 不应发 Mcp-Session-Id"

    def legacy_sequence() -> None:
        """旧客户端完整序列：initialize → notifications/initialized → tools/list → tools/call。"""
        version = DEFAULT_LEGACY_VERSION
        hdr = {"MCP-Protocol-Version": version}
        # 1) initialize：协商版本 + 头回填，无 session 头。
        status, headers, raw = server.request(
            "POST",
            MCP_PATH,
            body={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": version,
                    "capabilities": {},
                    "clientInfo": {"name": "workbuddy", "version": "0.0.0"},
                },
            },
            headers=hdr,
        )
        assert status == 200, f"initialize 应 200，实际 {status}"
        init_result = json.loads(raw)["result"]
        assert init_result["protocolVersion"] == version, "initialize 协商版本不对"
        assert headers.get("mcp-protocol-version") == version, "initialize 响应头未回填版本"
        assert "mcp-session-id" not in headers, "initialize 不应发 Mcp-Session-Id"
        # 2) notifications/initialized：202、无正文（JSON-RPC 通知无响应）。
        status, headers, raw = server.request(
            "POST",
            MCP_PATH,
            body={"jsonrpc": "2.0", "method": "notifications/initialized"},
            headers=hdr,
        )
        assert status == 202, f"notifications/initialized 应 202，实际 {status}"
        assert raw.strip() == b"", "通知响应不应有正文"
        assert headers.get("mcp-protocol-version") == version, "通知响应头未回填版本"
        assert "mcp-session-id" not in headers, "通知响应不应发 Mcp-Session-Id"
        # 3) tools/list：legacy 头下照常返回 6 个工具。
        status, headers, raw = server.request(
            "POST", MCP_PATH, body={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, headers=hdr
        )
        assert status == 200, f"tools/list 应 200，实际 {status}"
        assert headers.get("mcp-protocol-version") == version, "tools/list 响应头版本不对"
        assert "mcp-session-id" not in headers, "tools/list 不应发 Mcp-Session-Id"
        names = {tool["name"] for tool in json.loads(raw)["result"]["tools"]}
        assert names == EXPECTED_TOOLS, f"tools/list 不是恰好 6 个约定工具：{sorted(names)}"
        # 4) tools/call：legacy 头下照常执行，payload 版本字段一致。
        status, headers, raw = server.request(
            "POST",
            MCP_PATH,
            body={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_started", "arguments": {}},
            },
            headers=hdr,
        )
        assert status == 200, f"tools/call 应 200，实际 {status}"
        assert headers.get("mcp-protocol-version") == version, "tools/call 响应头版本不对"
        assert "mcp-session-id" not in headers, "tools/call 不应发 Mcp-Session-Id"
        content = json.loads(raw)["result"]["content"]
        assert isinstance(content, list) and content, "content 为空"
        versions_ok(json.loads(content[0]["text"]))

    def legacy_header_versions_accepted() -> None:
        """legacy 版本头（2024-11-05 / 2025-03-26 / 2025-06-18 / 2025-11-25）不再 400，且原值回填。"""
        for version in LEGACY_HEADER_VERSIONS:
            status, headers, payload = server.rpc(
                "ping", headers={"MCP-Protocol-Version": version}
            )
            assert status == 200, f"版本头 {version} 应被接受，实际 {status}"
            assert headers.get("mcp-protocol-version") == version, f"版本头 {version} 未原值回填"

    smoke.case("server/discover 返回协议版本与身份", discover)
    smoke.case("tools/list 恰好 6 个约定工具", tools_list)
    smoke.case("6 个工具全部只读（无 render_* / validate_* / 写工具）", tools_readonly)
    smoke.case("get_started：extras 矩阵、工作流与版本字段", get_started)
    smoke.case("search_cases：默认 8 条、total 全量、摘要不带源码", search_default)
    smoke.case("search_cases：关键词命中", search_keyword)
    smoke.case("search_cases：族过滤与 total 一致", search_family)
    smoke.case("search_cases：标签过滤与 total 一致", search_tag)
    smoke.case("search_cases：默认 8、上限 20 截断", search_limit_cap)
    smoke.case("search_cases：未知族结构化错误", search_unknown_family)
    smoke.case("get_case：源码与 dist/data/code/<id>.py 一致", get_case_known)
    smoke.case("get_case：未知 id 结构化错误", get_case_unknown)
    smoke.case("get_drawing_guide：52 族全覆盖、variants 不悬空", drawing_guide_all_families)
    smoke.case("list_families：52 族且 guideStatus 全 covered", list_families)
    smoke.case("get_drawing_guide：未知族 missing + 可选族列表", drawing_guide_unknown_family)
    smoke.case("get_syntax_guide：目录与 syntax.json 一致", syntax_catalog)
    smoke.case("get_syntax_guide：install 单篇全文一致", syntax_install_fulltext)
    smoke.case("get_syntax_guide：未知 doc 结构化错误", syntax_unknown_doc)
    smoke.case("版本一致性：catalogVersion / gg4pyRev 三处同值", version_consistency)
    smoke.case("GET /mcp → 405 + Allow: POST", get_mcp_405)
    smoke.case("Origin 白名单三值放行并回填 ACAO", origin_allowed)
    smoke.case("Origin 非白名单 403", origin_denied)
    smoke.case("无 Origin 的非浏览器客户端放行", origin_absent_allowed)
    smoke.case("OPTIONS 预检：白名单 204、非白名单 403", options_preflight)
    smoke.case("不支持的 MCP-Protocol-Version 头 → 400", bad_protocol_version)
    smoke.case("批量数组 → 400", batch_rejected)
    smoke.case("站点 COOP/COEP/nosniff 与 gallery.json 不被破坏", site_headers_intact)
    smoke.case("initialize 旧版握手：协商 2025-06-18 + 头回填 + 无 session 头", initialize_legacy_roundtrip)
    smoke.case("initialize 头与正文版本不一致：头优先", initialize_header_wins)
    smoke.case("initialize 未知 / 缺失版本：默认 legacy 2025-06-18", initialize_unknown_version_defaults)
    smoke.case("旧客户端完整序列：initialize → initialized → tools/list → tools/call", legacy_sequence)
    smoke.case("legacy 版本头不再 400 且原值回填", legacy_header_versions_accepted)


def main() -> int:
    artifacts = load_artifacts()
    smoke = Smoke()
    with LocalPages() as server:
        print(f"wrangler pages dev 已就绪：{server.base}（日志 {MCP_LOG}）")
        run_checks(server, artifacts, smoke)
    return smoke.report()


if __name__ == "__main__":
    sys.exit(main())