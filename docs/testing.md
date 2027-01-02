# 测试与门禁

读完这一篇，你能知道每道门禁检查什么、CI 在 PR 和 `main` 上分别跑什么，以及失败时去哪看证据。

## 一条命令跑全量

```bash
pixi run check
```

它的依赖链是 `build → test:site → bytes:check → parity:ci`，最后收口到
`src/build/check.py`：

| 检查 | 内容 |
| --- | --- |
| `ruff check src/build tests` | Python 静态检查 |
| `tsc --noEmit` | 站点 TypeScript 类型检查 |
| `tsc --noEmit -p tsconfig.render.json` | 渲染器单独开 `noUncheckedIndexedAccess` 复查 |
| `pytest -q tests` | Python 单测（产物口径、字体子集、案例来源、对拍工具） |

## 各任务覆盖什么

### test:site（Playwright）

- **9 个视口**（360 / 390 / 430 / 600 / 820 / 1024 / 1366 / 1440 / 1920）无横向滚动，
  打开详情后同样无溢出；
- 卡片、族、标签 chips（`全部` + 实际出现的标签）数量，三个数都从 `dist/data/gallery.json`
  读，不写死（SIL-1172，2026-12-17 实测 248 / 52 / 58）；
- 按标签筛选与清除、中英文搜索、空状态；
- `?case=` 深链直接打开详情、`?lang=en` 切换语言且标题逐条不含 CJK；
- 「运行」入口只在编辑态出现；导出 SVG / PNG 的尺寸与画布一致；
- 字体加载与截图基线（`tests/__screenshots__/`）。截图基线只防回归，不承担
  「与原型一致」的断言。

### test:editor（Playwright）

- 9 例 IR 摘要与构建期的 CPython 摘要一致（两端逐字节相同）；
- `dataset-remote-midwest` 冒烟：浏览器真实 XHR 从同源 `datasets/` 拉取大数据集，
  IR 摘要与 CPython 一致；
- UI 运行状态机走到 `ok`，图与 IR 同尺寸；
- COOP/COEP 下死循环 1 s 中断、恢复 ≤ 3 s；
- 无隔离头时 8 s watchdog → terminate → 重建后可继续运行；
- 5 种错误面：语法错误、除零、`import skia`、没有 `build()`、空代码；
- 保存 → 刷新 → 恢复默认的持久化链路。

### parity / parity:ci

`parity:ci` 是固定种子（1078）的 28 条抽样（含 8 条锚点），`parity` 是全量
（`docs/cases/` 的实际条数，当前 248 条）。
两侧过同一个 resvg 光栅器比较，判定口径见 [渲染器](rendering.md#像素对拍)。

### datasets:parity

`pixi run datasets:parity`：迁移后调用 `ggio.datasets.load_dataset()` 的 gallery
示例，在 CPython 与 Node-Pyodide 两端各跑一遍编辑器同一条
`ggcore.script.run_script`，逐条比 IR 的 sha256 / 字节数 / 节点数。另带
`dataset-remote-diamonds` 冒烟：大数据集在 Pyodide 侧从本地静态服务
`dist/runtime/datasets/` 按内容寻址拉取，返回的 IR 必须与 CPython 读包内文件一致。
不需要 Chromium，已挂进 `pixi run check`。

### bytes:check

按 `.br` 实测字节核对两条传输预算，逐项打印明细，超出即失败。数字见
[传输预算](performance.md)。

### docs:check

校验 README（`README.md` 英文默认版与 `README.zh-CN.md` 中文版）、`docs/*.md` 与各分篇之间
的相对链接都存在、分篇文件名是小写短横线、两版 README 都有真正的说明段并索引了每个分篇、
且前几行内互相有指向对方文件的 Markdown 语言切换链接、文档里出现的命令都是 `pixi run ...`
形式。它只看本仓库文件，不联网，也不检查外链。

### check:case（单案例改动的轻量门禁）

`pixi run check:case <case-id>`（SIL-1479）：给「只改 `docs/cases/<case>/{meta.toml,plot.py}`」
这类小改动（重写 `notes` 解读 + 删 `plot.py` 开头 docstring）用的短门禁，替代在这些
PR 上反复跑全量 `check`。依赖 `build:data`，逐项检查：

- 改动面相对 `origin/main` 只有这两个文件；
- `meta.toml` 除 `notes` 外没动；`notes` 2–4 句、≤160 字，无 URL / 实现口径词 /
  英文 API 词 / hex 色值；
- `plot.py` 等于 main 的 `plot.py` 只删掉开头模块 docstring，其余一字不动；
- 该 case 的 IR 与 main 上同 case 的 IR 逐字节一致（删 docstring 不改出图）；
- `notes` 不引入新的 CJK 字形（首屏 512000 B 预算只剩约 1.6 KB，每个新字 ≈ 250 B）；
- 已开 PR 时顺带核对标题以 `SIL-1479 <case>:` 开头。

实现者提交前、审计复核各跑一次；全量 `pixi run check` 交给 CI，队长每 stage 收口跑一次。

## CI 怎么跑

`.github/workflows/ci.yml` 在 PR 与 push 到 `main` 时都运行，`runs-on: ubuntu-24.04`
（`ubuntu-latest` 已是 26.04，Playwright 1.58 不支持其系统库安装）。

| 步骤 | PR | main |
| --- | --- | --- |
| `sync:gg4py`（缓存 `.cache/gg4py`） | ✓ | ✓ |
| `setup:node` + `setup:browsers:ci` | ✓ | ✓ |
| `build` + `build:br` | ✓ | ✓ |
| `check`（test:site / bytes:check / parity:ci / lint / tsc / pytest） | ✓ | ✓ |
| `parity`（全量，当前 248 条） | | ✓ |
| `test:editor` | | ✓ |

PR 上用 28 条抽样压时间，`main` 上追加全量对拍与编辑器端到端。失败时上传
`test-results/` 与 `.cache/parity/` 供排查。

CI 不需要 `GG4PY_READ_TOKEN`：内核是公共仓库，`sync:gg4py` 只做匿名 HTTPS 克隆。
若将来转私仓，再给 workflow 配只读 token。

## 本地跑单测

```bash
pixi run test-py        # pytest
pixi run lint-py        # ruff
pixi run test:site
pixi run test:editor
```

`test:site` / `test:editor` 依赖 `build`、`setup:node` 和 Chromium（`setup:browsers`），
第一次跑会自动装。

## 并行与已知限制

同一 checkout 内请串行跑 `check`：`build:data` 会重建 `.cache/thumb-ref/` 与
`dist/`，两路并行会在 `shutil.rmtree` 处失败。不同 checkout 之间可以并行，详见
[传输预算](performance.md#并行跑-pixi-run-check)。
