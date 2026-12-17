# 传输预算

读完这一篇，你能知道站点守着哪两条字节预算、`.br` 预压缩怎么生效，以及当前实测数字。

## 两条预算

`pixi run bytes:check` 逐项打印明细，超出即失败：

| 预算 | 口径 | 上限 | 实测（2026-12-17） |
| --- | --- | --- | --- |
| 图库首屏 | `index.html` + `app.css` + `app.js` + `gallery.json`（br）+ 3 个 woff2 | 500 KB（512,000 B） | **491,453 B（479.9 KB）** |
| 编辑器 boot | Pyodide 核心 + lock + `gg4py.tar` + `editor.js` + worker（br） | 7 MB（7,340,032 B） | **7,007,189 B（6.68 MB）** |

首屏口径只算「打开首页、不滚动、不点卡片」时要下载的字节。缩略图是 `loading="lazy"`
的，不计入；编辑器 bundle 与 Pyodide 运行时也不计入，它们是点击之后才下载的。
编辑器 boot 口径到「Pyodide 可用」为止，numpy / contourpy 轮子按需加载，不计入。

## `.br` 预压缩

`pixi run build:br` 给站点壳层资源写旁路文件（q11）：

```
index.html        20.9K →   5.0K   （76%）
assets/app.js     106.8K →  30.0K   （72%）
assets/app.css    51.1K →   8.9K   （83%）
assets/editor.js 457.3K → 129.1K   （72%）
assets/worker.js   9.2K →   3.1K   （66%）
data/gallery.json 380.5K →  71.6K   （81%）
```

运行时的 `.br` 由 `build:runtime` 自己写（收益 ≥ 2% 才写）。`data/ir/*` 与
`data/thumb/*` 不预压缩，交给托管方的动态压缩。

消费方有两处，规则一致：请求带 `Accept-Encoding: br` 且同名 `.br` 存在 → 回 `.br`
字节并声明 `Content-Encoding: br`；否则回原文件。两种表示都带
`Vary: Accept-Encoding`，缓存不会混用。`src/build/serve.py`（本地与对拍）与支持
`brotli_static` / `precompressed` 的托管都走这条口径；Cloudflare Pages 在边缘自动
Brotli，不读 `.br` 旁路文件。

`tests/test_artifacts.py` 验证 `.br` 解压后与原文逐字节相同、两种请求各自拿到正确表示。

## 其他实测数字（2026-12-17）

| 指标 | 数字 |
| --- | --- |
| case / family / 标签 | **248 / 52 / 58** |
| `build:data` 耗时 | 13.5 s（248 条，IR 8.69 MB） |
| IR 合计 | **8.69 MB**（248 个 cbor） |
| 缩略图合计 | 18.38 MB（248 个 svg） |
| `gallery.json` | 380.5 KB 原始 · **71.6 KB brotli**（编辑器源码拆到 `data/code/`） |
| `app.js` / `editor.js` / `app.css` | 106.8 KB · 457.3 KB · 51.1 KB（minified；app.js / app.css 的增量来自字体子集清单变大） |
| CJK 子集 | 1202 码点 · 290.2 KB（预算 400 KB，源 36.1 MB） |
| 自托管字体合计 | 364.4 KB = Roboto 42.1 + Roboto Mono 32.0 + CJK 290.2 |
| `gg4py.tar` | 4,904,960 B（115 个条目：111 个 `.pyc` + 4 个数据文件；br 后 1,396,196 B） |

克隆内核（`sync:gg4py`）的时间不计入以上任何数字。

## 并行跑 `pixi run check`

`check` 的 `build:data` / `bytes:check` 会写 checkout 内的 `.cache/`（含
`thumb-ref/`）与 `dist/`，所以并行范围只到 checkout 为止：

- **跨 checkout 并行**：互不干扰。两个独立 checkout 各跑一份 `check`，测试服务端口
  互不冲突。
- **同一 checkout 并行**：请串行。第二路会在 `build:data` 挂：两路共用同一份
  `.cache/` 与 `dist/`，先后执行的 `shutil.rmtree(.cache/thumb-ref)` 让后一路抛
  `FileNotFoundError`（`src/build/build_data.py`）。

工作区里每个任务各占一个 worktree，日常并行验证不受影响；在同一个目录里连跑两次
请排队。
