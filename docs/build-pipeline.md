# 构建产线

读完这一篇，你能知道 `pixi run build` 每一步把什么变成什么，以及 `dist/` 里每个文件的来历。

## 任务链

```mermaid
flowchart LR
  S[sync:gg4py] --> D[build:data]
  D --> F[build:fonts]
  D --> RT[build:runtime]
  D --> G[build:guides]
  F --> SI[build:site]
  SI --> B[build]
  RT --> B
  G --> B
  B --> BR[build:br]
  BR --> DEV[dev]
```

`pixi run build` 的依赖链会自动先跑 `sync:gg4py`、`build:data`、`build:fonts`、
`build:site`、`build:runtime`、`build:guides`。`build` 本身只做产物完整性检查，
不重复生成字节。

## build:data

输入 `docs/cases/<case>/{plot.py,meta.toml,expected.svg,data/}`，对每条 case 做三件事：

1. `ggcore.plotspec.build_scene` + `ggcore.ir.encode` → `dist/data/ir/<case>.cbor`；
   度量用 `ggcore.metrics.fallback.TableMetrics`，与浏览器 / Pyodide 同一份口径。
2. `expected.svg` 复制到 `dist/data/thumb/<case>.svg`，只把根节点宽高从 pt 改写成 px
   （1 pt = 1 px）；同时把**未改写**的原件留到 `.cache/thumb-ref/` 供像素对拍。
3. `plot.py` 转成编辑器源码：去掉 `sys.path` / `__file__` 引导、把 `_fixtures` 内联成
   自包含数据、补 contour 族的 `contourpy` 依赖；注释与空行保留。

输出：

| 文件 | 内容 |
| --- | --- |
| `dist/data/gallery.json` | 全部案例元数据（条数由 `docs/cases/` 推导）+ family/tag 注册表 + 10 条 featured |
| `dist/data/ir/<case>.cbor` | 每条图构建期算好的 IR |
| `dist/data/thumb/<case>.svg` | 列表占位缩略图 |
| `dist/data/code/<case>.py` | 编辑器源码，详情打开时按需 fetch |

`gallery.json` 单条字段：`id / family / tags / source / title{zh,en} / desc / insight /
geoms / needs / codePath / ir / thumb / size / ci`。代码不内联，是因为每份源码约
200 KB 原文，会让首屏预算直接超标。

英文标题不做机器翻译：`head`（冒号前）命中 `src/build/title_heads.py` 的人工术语表就
用登记的说法；未登记且含中文时退回家族的英文标签；`tail` 含中文时用 case id 的语义
部分。`build_data` 断言每条结果的英文标题不含 CJK。

回退规则对全部案例同一条口径（例如 `gallery-2d-density` → `Density: gallery 2d density`），
不给个别案例加英文特例；要改就整体改，全量断言仍是门禁（SIL-1175）。

`pixi run examples:build` 是批次用的轻量任务：只把 `docs/cases/*/` 转成
`dist/examples/{ir,thumb}`，不碰共享 `gallery.json`，避免并行批次互相覆盖。

## build:fonts

`src/build/emit_fonts.py` 做两件事：

1. 从钉住内核的 `ggcore.metrics.rules` 生成 `src/site/render/fonts.generated.ts`
   （字族名与回退顺序必须与内核度量逐字相同；产物不入库）。
2. 从全部 case 文本与 UI 文案收集字形，把 36,144,788 B 的 `NotoSansCJKsc-VF.ttf`
   子集化成 `src/site/style/cjk.generated.css` + woff2。guide 页独有字形另出一份
   极小的 `noto-sans-cjk-sc-guide.woff2`（同字族、独立 `unicode-range`），只在
   `/guide.html` 用到时下载，不计入 `/` 的首屏预算（SIL-1460）。

字形来源少一处就会出现豆腐块：`gallery.json` 的字符串、`data/ir/*.cbor` 解码后的
text 串、缩略图 `data/thumb/*.svg` 的文本节点，以及 `web/index.html`、`web/guide.html`、`i18n.ts`、
`guide-text.ts`、`family_labels.py`、`title_heads.py` 里的 UI 文案。构建期断言每个 CJK 字符都在
对应子集 cmap 里，缺一个就失败并列出来。

## build:site

esbuild 打两个入口：

- `dist/assets/app.js`：图库 bundle（含 worker 客户端，不含 CodeMirror / Pyodide）；
- `dist/assets/editor.js`：CodeMirror 6，只在点「编辑」时按需 `import()`。

同时复制 `index.html`、`guide.html`、`worker.js`、`_headers` 与自托管字体，并生成 `app.css` / `guide.js`。

打包完再算一次资产摘要：`index.html` 里每个 `assets/*` 引用写成
`assets/app.js?v=<摘要>`，`app.css` 里的字体 URL 和 bundle 内按需加载的
`editor.js` / `worker.js` 用同一个版本号。`/assets/*` 是 7 天强缓存，URL 不带版本
就会出现「新 HTML + 旧 bundle」——SIL-1188 的三个新控件失效就是这个原因。

## build:runtime

产物落 `dist/runtime/`：

| 文件 | 内容 |
| --- | --- |
| `pyodide/` | Pyodide 314.0.7 核心 + numpy / contourpy 轮子 |
| `gg4py.tar` | `ggcore` / `ggio` / `gg4py` 的确定性 tar，`.pyc` 预编译；带 `url` 的大数据集排除在外 |
| `datasets/` | 内核 manifest 里带 `url` 的大数据集，按内容寻址落盘（`datasets/<name>-<sha8>.csv`），同源按需拉取 |
| `manifest.json` | 逐文件字节、sha256、线上字节与 boot 账本；`datasets` 列出懒加载资产 |
| `editor-digests.json` | 9 条代表案例在 CPython 上的 IR 摘要（测试对照物） |

三个容易踩的点：

- **`.pyc` 必须在 Pyodide 里编**：构建机 CPython 是 3.12，浏览器里是 pyodide@314 的
  3.14，桌面编出的字节码会被判定版本不对。
- **tar 是确定性的**：条目排序、mtime=0、uid/gid=0、USTAR，同一份源码得到同一个字节。
- **摘要来自 CPython**：`editor-digests.json` 用内核 CPython runner 算，不是站点自己
  渲染的结果，这样「两端 IR 逐字节相同」才是可验收的断言。

## build:guides

`src/build/build_guides.py` 组装指南数据（SIL-1393），依赖 `sync:gg4py` 与 `build:data`：

| 产物 | 内容 |
| --- | --- |
| `dist/data/guides.json` | `docs/guides/<family>.toml` 的 52 份族指南（summary / data_shape / columns / aesthetics / key_params / pitfalls / variants）+ 每族 case 的 insight（与 gallery.json 同一份口径） |
| `dist/data/syntax.json` | 钉住内核的 `docs/guide/manifest.json` 透传 + 构建期读取的每篇正文 `content`：documents 的条数与顺序与 manifest 一致；正文从 `.cache/gg4py/` 构建期读取，不抄进本仓库 |
| `dist/data/gallery.json` | 注入 `catalogVersion` |

`catalogVersion` 是 sha256（指南内容 + 语法目录 + 内核 rev）前 16 位 hex，确定性：
同一份输入永远得到同一个值（无时间戳）。`build:data` 每次重写 gallery.json，所以注入
发生在 `build:guides`；`build` 门禁校验三个文件的 catalogVersion 同值、guides 与
gallery.json 的族集合一致、variants 只含本族的真实 case id、syntax documents 与内核
manifest 同条数同顺序且每条有非空 `content` 正文。

## build:br

给站点壳层资源写 `.br` 预压缩副本：

```
index.html · guide.html · assets/app.js · assets/guide.js · assets/app.css · assets/editor.js · assets/worker.js · data/gallery.json
```

不压缩 `data/ir/*`、`data/thumb/*`（懒加载，交给托管方的动态压缩更省事）。运行时资产
的 `.br` 由 `build:runtime` 自己写，收益不足 2% 的不写。清单与 `bytes:check` 共用
`src/build/wire.py`，两边不会各写一份。

## 交付历史

- **Stage 1**（`69d2ed2`）：仓库骨架、数据产线、原型移植（图库/详情/筛选/搜索/i18n/
  深链）、自托管字体、Playwright 门禁。
- **Stage 2**（`c49f291`）：IR → DOM SVG 渲染器 + 像素对拍，详情改为现场渲染，
  全站 1 pt = 1 px。
- **Stage 3**（`11fd62f`）：`build:runtime`、CodeMirror 编辑器、Pyodide worker、
  超时中断与错误面、编辑持久化、`test:editor`。
- **Stage 4**（`932670a`）：CJK 子集与字体栈、`.br` 预压缩与传输预算、GitHub Actions、
  Cloudflare Pages 响应头与部署文档。

四个 stage 都已合入 `main`；分支前缀只用于回溯合并点。
