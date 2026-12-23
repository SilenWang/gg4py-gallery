# 快速开始

读完这一篇，你能在干净机器上把 gg4py-gallery 跑起来，并知道每个 `pixi run` 任务负责什么。

## 前置

只需要一个 [pixi](https://pixi.sh)（CI 钉的是 `v0.76.1`）。Python、Node.js、esbuild、
字体工具、resvg 等依赖全部由 `pixi.toml` 声明，`pixi install` 会按 `pixi.lock`
装进 `.pixi/`，不需要另外装运行时或包管理器。

## 三步起站

```bash
pixi install          # 环境（python 3.12 / nodejs 22 / esbuild / brotli / fonttools）
pixi run setup:node   # npm 依赖（CodeMirror、TypeScript、Playwright）
pixi run dev          # 构建并起本地静态服务
```

`dev` 的依赖链是 `sync:gg4py → build:data → build:fonts → build:site → build:runtime
→ build → build:br → dev`：第一次跑会把内核 gg4py 克隆到 `.cache/gg4py`（公共仓库，
匿名 HTTPS，不需要 token），生成 `dist/`，再以 COOP/COEP 响应头和 `.br` 回放规则
起服务。端口从 8000 起取第一个空闲的，具体值看启动打印。

浏览器打开打印出的地址即可。首页右键「查看网页源代码」看不到图库数据——它是
运行时 `fetch("data/gallery.json")` 之后建的卡片。

## 常用任务

| 任务 | 作用 |
| --- | --- |
| `pixi run sync:gg4py` | 把内核检出到 `.cache/gg4py`，并校验 `GG4PY_REV` |
| `pixi run build:data` | `docs/cases/*/` → `dist/data/{gallery.json,ir/,thumb/,code/}` |
| `pixi run build:fonts` | 生成渲染器字体常量与 CJK 子集 |
| `pixi run build:site` | esbuild 打包图库 bundle / 编辑器 bundle，复制 HTML、worker、字体 |
| `pixi run build:runtime` | Pyodide 314 + numpy/contourpy 轮子 + `gg4py.tar` → `dist/runtime/` |
| `pixi run build` | 以上四步，再校验 `dist/` 产物 |
| `pixi run build:br` | 给站点壳层资源写 `.br` 预压缩副本 |
| `pixi run dev` | 本地静态服务（COOP/COEP、`.br` 回放） |
| `pixi run check` | 全量门禁：构建 + 站点测试 + 预算 + 对拍 + lint/tsc/pytest/文档校验 |
| `pixi run docs:check` | 只校验中英两版 README / docs 的相对链接、文件名、双语索引与命令口径 |

测试、对拍和预算任务单独说明见 [测试与门禁](testing.md) 与 [传输预算](performance.md)。

## 用本地已有的 gg4py 检出

不想重复克隆内核时，把 `GG4PY_SRC` 指向已有检出：

```bash
GG4PY_SRC=../gg4py pixi run build:data
```

检出的 HEAD 必须等于 `pixi.toml` 里 `GG4PY_REV` 这个 release tag / commit pin 指向的 commit，
否则任务直接失败。开发期
确实要跑别的版本时显式加 `GG4PY_ALLOW_DRIFT=1`，脚本会打印警告后继续。

## 常见问题

**`无法导入 ggcore`**：内核还没同步。先跑 `pixi run sync:gg4py`，或直接用
`pixi run build`（它的依赖链里包含这一步）。

**改了案例文案后页面出现豆腐块**：CJK 子集按案例文本和 UI 文案收集字形，新字形
不会自动进旧的子集。重跑 `pixi run build:fonts`（`build` 也会跑），缺字会在构建期
列出来并失败。

**同一目录连跑两次 `pixi run check` 报 `FileNotFoundError`**：`build:data` 会重建
`.cache/thumb-ref/` 与 `dist/`，两路并行会互相删目录。同一 checkout 内请串行；不同
checkout 之间可以并行，详见 [传输预算](performance.md#并行跑-pixi-run-check)。

**Playwright 起不来**：浏览器装在本仓库的 `.playwright-browsers/`，没装过就先跑
`pixi run setup:browsers`。CI 用 `pixi run setup:browsers:ci`（带系统库）。
