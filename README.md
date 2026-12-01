# gg4py-gallery

gg4py 的展示站：浏览 532 张图，点开任意一张就能改代码、在浏览器里重新出图。

- 图库页是纯静态产物，不加载 Pyodide。
- 详情页的「运行」走 Pyodide worker，调用与桌面端同一个 `ggcore.script.run_script`。
- 渲染链路是 IR → DOM SVG（零 wasm），与 `gg4py/web/viewer` 同源。

技术方案见 [docs/technical-plan.md](docs/technical-plan.md)。
第三方 UI 原型（视觉契约）见 [design/prototype/](design/prototype/)。

## 快速开始

```bash
pixi install                 # 依赖（python 3.12 / nodejs 22 / esbuild / brotli）
pixi run setup:node          # npm 依赖（@playwright/test、typescript）
pixi run sync:gg4py          # 拉内核到 .cache/gg4py 并检出 GG4PY_REV
pixi run build               # 数据产线 + 站点打包 → dist/
pixi run dev                 # http://127.0.0.1:8000/（COOP/COEP + br 回放）
```

`pixi run build` 之后 `dist/` 就是一个完整的静态站，任何静态托管都能直接发布。

## 任务

| 任务 | 作用 |
| --- | --- |
| `sync:gg4py` | 把 `SilenWang/gg4py` 检出到 `.cache/gg4py`，校验 `GG4PY_REV` |
| `build:data` | `docs/cases/*/` → `dist/data/{gallery.json,ir/,thumb/}`，532 条硬口径 |
| `build:site` | esbuild 打包图库 bundle / 编辑器 bundle + 复制 HTML、worker 与自托管字体 |
| `build:runtime` | Pyodide 314.0.7 + numpy/contourpy 轮子 + `gg4py.tar`（`.pyc`）→ `dist/runtime/` |
| `build` | `build:data` → `build:site` → `build:runtime`，最后校验产物 |
| `dev` | 本地静态服务（COOP/COEP、`.br` 回放；`--no-isolation` 可关隔离头） |
| `test:site` | Playwright：9 视口、532 卡、筛选/搜索/深链、zh/en、截图基线 |
| `test:editor` | Playwright：9 例 IR digest vs CPython、死循环中断/看门狗、5 种错误面、保存/刷新/恢复 |
| `bytes:check` | 图库首屏（≤ 500 KB）与编辑器 boot（≤ 7 MB）传输预算 |
| `check` | `build` + `test:site` + `bytes:check` + `parity:ci` + ruff / tsc / pytest |
| `setup:node` / `setup:browsers` | npm 依赖；Chromium 装到仓库内 `.playwright-browsers/` |

## 内核依赖

`pixi.toml` 的 `GG4PY_REV` 是唯一接受的版本（当前
`53fe6b850b9213ea4459d9ba28a5cafdb14f18ff`）。本地已有一份 gg4py 检出时可以：

```bash
GG4PY_SRC=../gg4py pixi run build:data
```

检出不在 `GG4PY_REV` 上会直接失败；开发期确实要跑别的版本时显式
`GG4PY_ALLOW_DRIFT=1`（会打印警告）。本仓库不保存内核副本。

## 数据产线

`src/build/build_data.py` 对每条 case 做三件事（技术方案 §8）：

1. `ggcore.plotspec.build_scene` + `ggcore.ir.encode` → `data/ir/<case>.cbor`；
   度量用 `ggcore.metrics.fallback.TableMetrics`，与浏览器/ Pyodide 同一份口径。
2. `expected.svg` 原样复制 → `data/thumb/<case>.svg`（缩略图只做索引，不做像素断言）。
3. `plot.py` 改成编辑器源码：去掉 `sys.path` / `__file__` 引导、把 `_fixtures`
   内联成自包含数据、补 contour 族的 `contourpy` 依赖；注释与空行保留。

`gallery.json` 的每条包含 `id / family / title{zh,en} / desc / insight / geoms /
needs / code / ir / thumb`。

英文标题不做机器翻译，按三条规则派生：`head`（冒号前）命中
`src/build/title_heads.py` 的 54 条人工术语表（`上游快照` → `Upstream snapshot`）
就用登记的说法；未登记且含中文时退回家族的英文标签；`tail` 含中文时用 case id 的
语义部分（去掉 `upstream-`、连字符换空格）。`build_data` 对每条结果断言不含 CJK，
`tests/test_case_source.py` 对 532 条全量复验。

## 实测数字（2026-12-02，本机 linux-64）

| 指标 | 数字 |
| --- | --- |
| case / family | 532 / 58 |
| `build:data` 耗时 | 13.3 s |
| IR 合计 | **4,746,134 B**（532 个 cbor），与内核 `tools/gates/pyodide/run_cases.py` 逐条 sha256 相同 |
| 缩略图合计 | 5.22 MB（532 个 svg） |
| `gallery.json` | 1.48 MB 原始 · 106.2 KB brotli |
| 图库首屏传输 | **217.3 KB**（预算 500 KB） |
| 编辑器 boot 传输 | **6,586.0 KB**（6.43 MB，预算 7 MB） |
| `app.js` / `editor.js` / `app.css` | 92.4 KB · 457.8 KB · 34.4 KB（minified） |
| `gg4py.tar` | 3,973,120 B（90 个 `.pyc`，br 后 1,132,978 B） |
| 自托管字体 | 74.2 KB（Roboto + Roboto Mono latin woff2） |
| 编辑器运行 | 9 例 digest 与 CPython 一致；死循环 1 s 中断、~1.0 s 恢复；无隔离时 8 s watchdog + ~1.5 s 重建 |
| Playwright | `test:site` 24 passed；`test:editor` 6 passed |

## 与原型对齐的口径

`design/prototype/` 是视觉契约，但它的图库是 10 条假数据 + 手绘 SVG，所以**不做
逐像素对比**。对齐分两层：

- **计算样式比对（人工口径）**：在 1440 / 1024 / 390 三个视口用 Playwright 量
  `#hero-title` 字号、`.wrap` 最大宽与内边距、app bar 高度、`.filter-bar` 的
  sticky top、`.gallery-grid` 的列宽、`.card` 圆角，逐项与原型相同；原型自身在
  390 视口有 14 px 横向溢出，本站为 0。
- **截图基线（回归口径）**：`tests/__screenshots__/home-*.png` 是本站自己的基线，
  只用来防回归，不承担「与原型一致」的断言。

## 阶段状态

- **Stage 1（已合入，`69d2ed2`）**：仓库骨架、`pixi.toml`、数据产线、原型移植
  （图库/详情/筛选/搜索/i18n/深链）、自托管字体、Playwright 门禁。
- **Stage 2（已合入，`c49f291`）**：IR → DOM SVG 渲染器 + 像素对拍，详情改为现场
  渲染，全站 1 pt = 1 px。
- **Stage 3（本分支）**：`build:runtime`（Pyodide 314.0.7 + `.pyc` 源码包）、
  CodeMirror 6 编辑器、Pyodide worker、8 s / 60 s watchdog 与 SIGINT 中断、
  错误面与编辑持久化、`test:editor` 门禁。
- Stage 4：字体子集、CI、部署。

## 仓库结构

```
pixi.toml            唯一依赖与任务入口
src/build/           构建期 Python（同步内核、gallery.json、IR、站点打包、门禁）
src/site/            站点 TS/CSS（esbuild 打包成单一 ESM bundle）
web/index.html       原型改写后的唯一页面
web/fonts/           自托管 woff2（不依赖 Google Fonts CDN）
tests/               Playwright 点测 + Python 单测 + 截图基线
design/prototype/    第三方 UI 原型，原样保留（视觉契约）
dist/                构建产物（gitignored）
```

> 仓库采用 **pixi first**：所有依赖、脚本、构建都在 `pixi.toml` 里声明。
> 不引入第二套包管理入口。
