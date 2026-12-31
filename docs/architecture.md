# 站点架构

读完这一篇，你能看清构建期与运行期的分工、模块边界，以及在仓库里该改哪个目录。

## 一张图看懂

```mermaid
flowchart LR
  subgraph build["构建期（pixi run build）"]
    G["gg4py @ GG4PY_REV<br/>ggcore / ggio"] --> D["gallery.json<br/>IR · 缩略图 · 字体子集"]
    P["design/prototype<br/>HTML/CSS/i18n"] --> S["site bundle<br/>esbuild"]
  end
  D --> W["dist/（静态站）"]
  S --> W
  W -->|"首屏"| L["图库页<br/>不加载 Pyodide"]
  L -->|"点卡片"| V["详情：renderScene(IR)"]
  V -->|"改代码 / 运行"| E["worker：Pyodide<br/>run_script → IR"]
  E --> V
```

站点是纯静态站，没有后端。图库页在构建期就把数据、IR 和缩略图算好，浏览器只做
渲染；编辑器运行时（Pyodide）只在用户点「运行」时按需下载。

## 两条边界

1. **构建期只读内核源码**：`src/build/` 通过 `GG4PY_SRC`（默认 `.cache/gg4py`）
   导入 `ggcore`，不在仓库里存内核副本。内核由 `pixi.toml` 的 `GG4PY_REV` 钉住
   一个 release tag（发布前可临时钉 40 位 commit）；同步脚本解析并校验 HEAD，
   构建脚本不接受分支名 / 短 SHA。
2. **运行期只交换 IR 字节**：`src/site/render/` 只接收 IR，不认识 Python；
   `src/site/editor/` 只产出 IR，不认识 DOM。图库缩略图、详情现场渲染、编辑器运行
   结果因此共用同一份几何，不存在第二套坐标。

## 仓库目录

```
pixi.toml                 唯一依赖与任务入口
.github/workflows/ci.yml  PR / main 门禁链
src/build/                构建期 Python（同步内核、gallery.json、IR、字体、打包、预压缩、门禁）
src/site/                 站点 TS/CSS（esbuild 打包成单一 ESM bundle）
  render/                 IR → DOM SVG（内核 viewer 的移植）
  editor/                 CodeMirror + worker 协议 + 状态机
web/{index,guide}.html      原型改写后的两个页面（图库 / 指南）
web/_headers              静态托管的响应头（COOP/COEP、缓存）
web/fonts/                自托管 woff2，不依赖 Google Fonts CDN
tests/                    Playwright 点测 + Python 单测 + 截图基线
design/prototype/         第三方 UI 原型，原样保留（视觉契约）
docs/                     本文档与案例数据
dist/                     构建产物（gitignored）
.cache/                   内核检出与中间产物（gitignored）
```

## 前端结构

- `web/index.html`（图库页）：app bar / hero / 精选 / 图库网格 / 详情弹窗 / footer；
  原 hero 安装块与 `#idea` 整节已迁出，导航指向 `guide.html`（SIL-1460；顶栏「开始使用」CTA 已于 SIL-1461 移除）。
- `web/guide.html`（指南页）：设计理念（4 条原则 + 第一张图）/ 安装
  （pip / pixi / conda 三页签）/ MCP 服务（端点、3 个接入页签、6 个只读工具）；
  不请求 `data/gallery.json`，也不加载编辑器 bundle。
- `src/site/main.ts` 负责图库数据加载、搜索筛选、深链、复制与滚动状态；
  `src/site/guide.ts` 是 guide 页独立入口（i18n、页签、复制、TOC 高亮、app-bar）。
- `src/site/gallery.ts` 建卡片与标签 chips；`src/site/detail.ts` 管详情弹窗、
  现场渲染、导出、编辑与保存；`src/site/i18n.ts` 是 zh/en 两份文案。
- 视觉来自 `design/prototype/` 的 HTML/CSS 与 token，不引入前端框架。

## 产物

`dist/` 是完整的静态站：

| 路径 | 内容 |
| --- | --- |
| `index.html` / `guide.html` / `_headers` | 两个页面与托管响应头 |
| `assets/{app.js,guide.js,editor.js,app.css}` | 图库 bundle、指南 bundle、按需编辑器 bundle、样式 |
| `assets/fonts/*.woff2` | Roboto / Roboto Mono / CJK 子集（guide 独有字形另有一份极小 woff2，不计 `/` 首屏） |
| `data/gallery.json` | 全部案例元数据，条数由 `docs/cases/` 推导（代码拆到 `data/code/`，详情打开时取） |
| `data/ir/*.cbor` | 构建期算好的 IR |
| `data/thumb/*.svg` | 缩略图 |
| `runtime/` | Pyodide、轮子、`gg4py.tar`、manifest 与 CPython 摘要 |

`dist/` 发布到任意静态托管即可，详见 [部署](deployment.md)。构建细节见
[构建产线](build-pipeline.md)。
