# MCP 只读服务

站点在 `/mcp` 暴露一个只读 MCP 端点：Agent 可以检索 248 条图库案例、取案例源码与
成图指南、读钉住内核的语法文档，为「在本地装 gg4py 并复跑案例」提供全部素材。
服务端不执行任何 gg4py 代码、不渲染、不存储会话——所有运行都发生在 Agent 本地。

## 端点与协议

- 线上地址：`https://gg4py.link/mcp` 与 `https://gg4py-gallery.pages.dev/mcp`
  （两者是同一个 Pages 项目的两个域名，行为一致）。
- 协议：**MCP 2026-07-28 无状态**。一条 JSON-RPC 消息一次 POST；无 session、无
  GET 流、无 SSE；发现入口是 `server/discover`（该版本已移除 `initialize` 握手）。
- `GET /mcp` 返回 **405** + `Allow: POST`；除 POST / OPTIONS 外一律 405。
- 可选请求头：`MCP-Protocol-Version`（发了就必须是 `2026-07-28`，否则 400）、
  `Mcp-Method` / `Mcp-Name`（发了就必须与正文一致，否则 400）。响应头统一回填
  `MCP-Protocol-Version`。
- **Origin 三态**：白名单（`https://gg4py.link`、`https://gg4py-gallery.pages.dev`、
  `http://localhost:8788`）放行并回填 `Access-Control-Allow-Origin`；其余 Origin 一律
  403；不带 Origin 的非浏览器客户端（curl、Agent）放行。OPTIONS 预检同口径。

请求示例：

```bash
curl -sS -X POST https://gg4py.link/mcp \
  -H 'Content-Type: application/json' \
  -H 'MCP-Protocol-Version: 2026-07-28' \
  -d '{"jsonrpc":"2.0","id":1,"method":"server/discover"}'
```

`server/discover` 返回 `protocolVersion`、`supportedProtocolVersions`、`serverInfo`
（`gg4py-gallery` 1.0.0）、`capabilities`、`instructions` 以及 `catalogVersion` /
`gg4pyRev` 两个版本字段。

## 本地运行

`functions/mcp.ts` 是 Cloudflare Pages Function，与 `dist/` 静态产物一起由 wrangler
服务；本地用与线上传部署同一套 wrangler 入口：

```bash
pixi run build      # 产出 dist/（MCP 只读 dist/data/ 下的构建产物）
pixi run dev:mcp    # wrangler pages dev dist → http://localhost:8788/mcp
```

`dev:mcp` 只保证 node 依赖就绪；首次跑之前必须先 `build` 出 `dist/`。门禁测试
`pixi run test:mcp` 起的就是同一个入口（随机端口），逐项打 HTTP 验收协议契约。

## 工具清单

`tools/list` 恰好返回下面 6 个工具，全部带只读注解
（`readOnlyHint: true`、`destructiveHint: false`、`idempotentHint: true`）。
没有 `render_*` / `validate_*`，也没有任何写工具——服务端只读构建产物。

| 工具 | 入参 | 说明 |
| --- | --- | --- |
| `get_started` | 无 | gg4py 安装矩阵（extras、Python 3.12+、平台/字体依赖）、环境自检与标准工作流（装环境 → 选图 → 看要点 → 取代码 → 本地运行） |
| `get_syntax_guide` | `doc`（可选） | 钉住内核的安装 / 基本语法文档；省略 `doc` 返回目录，给了 `doc` 返回单篇全文 |
| `list_families` | 无 | 全部图形族：key、中英文名、case 数、指南覆盖状态 `guideStatus` |
| `search_cases` | `query` / `family` / `tag` / `limit` | 关键词（匹配 id、标题、描述、族、标签、geoms）或族 / 标签精确过滤；只返回精简摘要（不带源码），默认 8 条、上限 20 条 |
| `get_case` | `id`（必填） | 单案例完整信息：完整源码、元数据、依赖、本地运行命令、成图要点、预览图 URL 与站点深链；不返回 SVG 原文 / IR 二进制 |
| `get_drawing_guide` | `family`（必填） | 某族的成图指南：数据形态、美学映射、关键参数、常见坑、代表变体案例；未知或未覆盖的族返回可选族列表与 missing 说明 |

## 数据来源

MCP 不直连内核仓库，也不读 `docs/` 源文件，只读 `pixi run build` 产出的
`dist/` 数据文件——与网页渲染器同一份产物，两边不会漂移：

| 文件 | 内容 | 上游 |
| --- | --- | --- |
| `dist/data/gallery.json` | 案例与族索引、标签、`catalogVersion`、`rev` | `docs/cases/**` |
| `dist/data/guides.json` | 52 族成图指南 + 未覆盖族清单 | `docs/guides/**` |
| `dist/data/syntax.json` | 语法文档清单与全文（manifest + content） | 内核 `docs/guide/manifest.json`（`GG4PY_REV` 钉住） |
| `dist/data/code/<id>.py` | 每条案例的编辑器源码 | `docs/cases/*/*.py` |

因此 MCP 的行为随构建产物走：改案例 / 改指南 → `build` 后 `dev:mcp` 立即可见；
换内核版本 → 改 `pixi.toml` 的 `GG4PY_REV` 再 build。

## 版本与一致性

三层版本，`server/discover` 与 `tools/list` 都会带出后两层：

- **协议版本** `2026-07-28`：`PROTOCOL_VERSION`，响应头与 discover 结果一致。
- **服务版本** `gg4py-gallery` 1.0.0：`serverInfo`。
- **数据版本** `catalogVersion` + `gg4pyRev`：直接取自 `dist/data/gallery.json`，
  与站点展示、`docs:check` 口径同源；`test:mcp` 校验三处（discover、tools/list、
  gallery.json）同值。

## 结构化错误

工具级错误走 JSON-RPC `-32602`，`error.data.code` 给机器可读原因：

| code | 场景 |
| --- | --- |
| `unknown_case_id` | `get_case` 的 id 不在图库 |
| `unknown_family` | `search_cases` / `get_drawing_guide` 的族 key 不存在 |
| `unknown_syntax_doc` | `get_syntax_guide` 的 `doc` 不在 manifest |
| `invalid_argument` | 参数类型 / 取值不合法 |
| `guide_not_covered` | 族存在但指南未覆盖（附可选族列表） |

协议级错误沿用 JSON-RPC 码：`-32700`（解析失败）、`-32600`（非法请求 / Origin
拒绝 / 头不一致）、`-32601`（方法不存在）、`-32602`（参数错误）。

## 部署与回滚

- `pixi run deploy`（`wrangler pages deploy dist`）会自动带上仓库根目录的
  `functions/`：wrangler 在部署时转译打包 `functions/mcp.ts`，不需要单独构建，
  也不新增 CI 步骤。
- CI（`.github/workflows/deploy.yml`）在部署后除响应头检查外，还跑一段 MCP 冒烟：
  两个域名上各 POST `server/discover` 与 `tools/list`（验协议可达、恰好 6 个工具），
  并确认 `GET /mcp` 返回 405 + `Allow: POST`。
- **回滚**：MCP 无状态——没有 session、没有服务端存储，回滚不需要清理任何数据。
  `/mcp` 的行为完全由当次部署的 `dist/` 产物与 `functions/mcp.ts` 决定，回滚站点
  产物即回滚 MCP：检出目标版本后 `pixi run build && pixi run deploy` 即可；
  若只是想让线上回到上一次发布，用 Actions 的 `workflow_dispatch` 重跑 Deploy
  （部署的是 main 当前状态，不是历史版本）。

## 门禁

`pixi run test:mcp`（已挂进 `pixi run check`）起本地 `wrangler pages dev dist`，
27 项检查覆盖：工具清单恰好 6 个且全只读、`search_cases` 默认 8 / 上限 20 与
过滤口径、`get_case` 源码与 `dist/data/code/<id>.py` 逐字一致、52 族指南全覆盖、
syntax 文档与 `syntax.json` 一致、各结构化错误、Origin 三态与 OPTIONS 预检、
`GET /mcp` 405、版本一致性、以及站点 COOP/COEP 等响应头不被 Functions 破坏。