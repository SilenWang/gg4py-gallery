# 编辑器与运行时

读完这一篇，你能知道点一次「运行」之后发生了什么、超时和错误怎么兜底，以及编辑内容存在哪。

## 按需加载

图库首屏是纯静态产物，不加载 Pyodide，也不加载 CodeMirror：

- 点卡片 → 详情现场渲染（`renderScene(IR)`），此时仍然没有 Python 运行时；
- 点「编辑」→ 异步 `import()` 出 `assets/editor.js`（CodeMirror 6 bundle）；
- 点「运行」→ 才创建 worker、下载 Pyodide 与 `gg4py.tar`。

所以「看图」是零运行时代价，「改代码跑一次」才付编辑器 boot 的字节（见
[传输预算](performance.md)）。

## 一条运行链路

```mermaid
sequenceDiagram
  participant U as 用户
  participant P as 页面 (panel/runtime)
  participant W as worker (Pyodide)
  participant R as 渲染器
  U->>P: 点「运行」
  P->>W: boot（首次）
  W-->>P: stage / fetch-progress
  P->>W: run-source { id, code }
  W->>W: ggcore.script.run_script → IR
  W-->>P: run-ok { ir, ms, ir_bytes, stdout }
  P->>R: renderScene(ir)
  R-->>U: DOM SVG 替换旧图
```

实际消息（`src/site/editor/runtime.ts` ↔ `web/worker.js`）：

| 消息 | 方向 | 载荷 |
| --- | --- | --- |
| `boot` | 页面 → worker | 触发加载 Pyodide |
| `stage` / `fetch-progress` | worker → 页面 | 加载阶段、文件与字节进度 |
| `packages` / `packages-loaded` | worker → 页面 | 按需装 numpy / contourpy |
| `run-source` | 页面 → worker | `{ id, code, filename }` |
| `run-ok` | worker → 页面 | IR、耗时、IR 字节、stdout |
| `run-error` | worker → 页面 | `{ message, traceback }` |
| `stdout` / `stderr` | worker → 页面 | 流式输出 |
| `interrupt-buffer` | 页面 → worker | SharedArrayBuffer，仅在 `crossOriginIsolated` 时启用 |
| `interrupt-ready` | worker → 页面 | 中断缓冲已注册（`web/worker.js` 的 `post({ type: "interrupt-ready" })`） |

worker 里执行的正是 `ggcore.script.run_script`——与桌面端同一个入口，所以浏览器产出的
IR 与 CPython 逐字节一致；`test:editor` 用构建期算好的 CPython 摘要对 9 条案例核验。

## 超时与恢复

- **运行 watchdog 8 s、boot watchdog 60 s**：超时先 `terminate()` 再重建 worker，
  资产走 HTTP 缓存，页面保留上一张图并提示可以重跑。
- **有 COOP/COEP 时**（`crossOriginIsolated === true`）：把 SharedArrayBuffer 交给
  worker（`pyodide.setInterruptBuffer`），普通死循环 1 s 内写 SIGINT 打断。
- **没有隔离头时**：terminate 是唯一主策略，功能不缺失，只是恢复慢一档。
- **加载阶段单独计时**：boot 后的轮子下载与解包不算用户代码，不按 8 s 判。

## 错误面

运行失败会保留上一张图，并显示：

- 具体消息与用户代码行号（`第 N 行`）；
- 可折叠的 traceback；
- stdout / stderr 分开展示，输出超过 2000 行 / 64 KB 时标注「已截断」。

已覆盖的失败类型（`test:editor` 里逐条断言）：语法错误、除零、`import skia`、
没有 `build()`、空代码。

## 编辑与保存

- CodeMirror 6：Python 高亮、4 空格缩进、`Mod-Enter` 运行；加载失败时自动退回
  页面自带的 textarea（渐进增强，不白屏）。
- 「保存」前做一次结构检查（空代码、括号不匹配、字符串未闭合、找不到绘图定义），
  不通过就阻止保存并提示原因。
- 保存写入 `localStorage` 的 `gg4py.gallery.edits.v1`，按 case id 存；刷新后自动恢复，
  卡片带「已修改」标记；「恢复默认」清掉该 case 的本地修改。
- 复制代码、导出当前图形（SVG / PNG）都在详情弹窗里，导出用的是现场渲染的同一份 SVG。

## 数据集

示例/编辑器代码统一用 `ggio.datasets.load_dataset("name")` 或
`load_dataset("https://…")`。worker 启动时把 `GGIO_DATASETS_BASE_URL` 指向同源
`<origin>/runtime/`：

- 小数据集（`mtcars` / `iris` / `mpg` / `economics`）在 `gg4py.tar` 里，完全离线；
- 大数据集（`diamonds` / `midwest` / `txhousing`）由 `build:runtime` 落到
  `dist/runtime/datasets/`，第一次 `load_dataset()` 时经 `pyxhr` 按需拉取并校验
  sha256 / size；
- 跨域 URL 受目标站点 CORS 约束；官方大数据集默认同源，不需要额外 CORS 配置。

## 限额与依赖

- 单次运行允许的 Python 包与 Pyodide 轮子一致：`numpy`、`contourpy`。
- IR 很大或运行很久会被 watchdog 判超时；提示拆分数据，而不是静默失败。
- 运行时资产（Pyodide 核心、轮子、`gg4py.tar`）全部同源自托管，页面不引用任何 CDN。
