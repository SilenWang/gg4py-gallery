# gg4py-gallery 技术方案

v1 · 2026-12-02 · 依据 [SIL-908](https://multica.ai) 的可行性评估与审计结论，
以及第三方交付的 UI 原型（`design/prototype/`）。

## 1. 结论

| 决策 | 选择 | 理由 |
| --- | --- | --- |
| 站点形态 | 纯静态站，无后端 | 图库是构建期产物；编辑器只在浏览器里跑 |
| 图库数据 | 构建期生成 `gallery.json` + IR + 缩略图 | gg4py `viewer:gallery` 已验证 532 条 11.4 s 出页 |
| 渲染 | IR → DOM SVG（TypeScript，零 wasm） | `viewer:cases` 532/532 通过，无 CanvasKit 的 9.6 MB 代价 |
| 代码执行 | Pyodide 314 + `ggcore.script.run_script` | 与 CPython 逐字节一致（532/532，4,746,134 B） |
| 编辑器 | CodeMirror 6（单文件 bundle） | gg4py `editor:build` 已有产线，gzip 151 KB |
| 页面框架 | 原型的 HTML/CSS/信息架构，**不引入前端框架** | 原型是 vanilla 双页实现（图库 + 指南），保持像素契约的成本最低 |
| 内核依赖 | 钉住 gg4py 的 release tag（发布前可临时钉 40 位 commit），构建期同步 | 内核无需改动；钉版本可复现，避免两套几何 |
| 部署 | 任意静态托管（首选 Cloudflare Pages） | `dist/` 即产物，不绑定平台；public 仓库免授权直连 |

一句话：**图库页不加载 Pyodide；点「运行」时才付 6.5 MB 的运行时成本。**

## 2. 目标与非目标

目标：

1. 532 张 case 可浏览：中文标题、family、geom、搜索、筛选、深链。
   > **图库内容口径修订（SIL-1089）**：仅本仓 79 条成品图；532 是内核 gg4py
   > 的回归语料，留在内核仓库做像素核对，不进图库产物、首页或 `gallery.json`。
   > **计数口径（SIL-1172）**：条数由 `docs/cases/` 推导，以 `dist/data/gallery.json`
   > 为准；下文出现的 79 都是一次性的历史快照，新增案例不需要改文案或断言。
2. 任意一张图可查看完整 gg4py 代码，可编辑、运行、保存（localStorage）、复制。
3. 图库缩略图与详情页渲染使用同一套 IR，不维护第二份几何。
4. 桌面、平板、手机 9 个视口无横向滚动，视觉与原型一致。
5. 公开可访问的静态站。

非目标（本期不做）：

- 不改 `ggcore` / `ggio`（可行性结论：内核侧工作量 0）。
- 不做 skia / CanvasKit 浏览器渲染。
- 不做多文件项目、依赖安装、pandas / Arrow 输入。
- 不做服务端执行、账号体系、云端保存。
- 不做 1M 点级别的大数据交互（有上限提示即可）。

## 3. 事实底座（SIL-908 已审计）

| 事实 | 数字 | 来源 |
| --- | --- | --- |
| Pyodide 与 CPython IR 一致 | 532 case / 0 failed / 4,746,134 B / 逐条 sha256 相同 | `pixi run gate:pyodide` |
| 浏览器渲染对拍 | 532/532 pass，图差中位 0.54%、最大 4.22% | `pixi run viewer:cases` |
| 编辑器端到端 | 首图 2.7–3.8 s，warm 70–90 ms，9 例 digest 一致 | `pixi run editor:check` |
| 图库静态产线 | 532 卡 11.4 s，无 Chromium | `pixi run viewer:gallery` |
| Pyodide 首屏传输 | boot 6,541,801 B / 全量 19,610,572 B | `pixi run pyodide:bytes` |
| CJK 字体问题 | 36,144,788 B 无条件下载；子集 0.333 MB 后 4G 首图 34.7 s → 23.2 s | 审计实测 |
| 无限循环 | 30 s 后 `running=true`，无恢复入口 | 审计实测 |
| 元数据 | 532 case / 58 family / 475 条中文标题 | 审计抽检 |

## 4. 原型 → 生产映射

### 4.1 保留（视觉契约）

- `:root` 设计 token：颜色、字号、间距、圆角、阴影、motion。
- app bar / hero / featured 卡 / 图库网格 / 标签 chips / 搜索 / 空状态 / footer；
  guide 页的 idea 原则区 / 安装页签 / MCP 服务区（SIL-1460 起从首页迁出）。
- `<dialog class="detail">` 的布局：左图右码、legend、insight、meta、上一个/下一个。
- i18n 结构（`data-i18n` / `data-i18n-html` / `data-i18n-aria`，zh + en）。
- 响应式断点：1024 / 720 / 400，`prefers-reduced-motion`。

### 4.2 替换（占位 → 真实实现）

| 原型 | 生产实现 |
| --- | --- |
| `assets/charts.js` 手绘 SVG mock | `src/site/render/`：IR → DOM SVG |
| `assets/data.js` 的 10 条假数据 | `dist/data/gallery.json`（532 条，构建期生成；**图库内容口径修订：仅本仓 79 条**） |
| `textarea` + 高亮 overlay | CodeMirror 6（交互位与按钮不变） |
| `window.GG4PY_WASM` 扩展点 | `src/site/editor/bridge.ts` 适配到真实 worker |
| Google Fonts CDN（Roboto / Roboto Mono） | 自托管 woff2（COOP/COEP 下 CDN 会失效） |

### 4.3 新增（原型没有、生产必需）

- 运行状态：`idle / booting / running / ok / error / timeout`，显示耗时与 IR 字节数。
- 中断与超时：watchdog + `worker.terminate()` 重建；可选 `setInterruptBuffer`。
- stdout 截断与 stderr 展示。
- 每例编辑持久化、恢复默认、脏标记（原型已有 badge，保留）。
- 深链：`?case=<id>` 直接打开详情。
- 分享/复制当前代码；「在全部 79 条中查看」入口。

### 4.4 信息架构

原型首页展示 10 张精选。生产页在同一个网格里展示全部 532 条
（**图库内容口径修订：仅本仓 79 条**）：

- 首屏仍是 hero + featured（10 条 curated，与原型一致）；
- 图库区默认「全部」，chips 按图库现有 family 过滤，搜索匹配中英文标题、case id、geom；
- 卡片缩略图 `loading="lazy"` + `content-visibility: auto`，不一次性解码全部卡片；
- 卡片点击 → 详情弹窗（`?case=`），弹窗里「编辑」→ 内联编辑器。

## 5. 架构

```mermaid
flowchart LR
  subgraph build["构建期（pixi run build）"]
    G["gg4py @ pin<br/>docs/cases · src/ggcore"] --> D["gallery.json<br/>IR · 缩略图 · 字体子集"]
    P["design/prototype<br/>HTML/CSS/i18n"] --> S["site bundle<br/>esbuild"]
  end
  D --> W["dist/（静态站）"]
  S --> W
  W -->|"首屏"| L["图库页<br/>0 Pyodide"]
  L -->|"点卡片"| V["详情：renderScene(IR)"]
  V -->|"改代码 / 运行"| E["worker：Pyodide<br/>run_script → IR"]
  E --> V
```

边界规则：

1. `src/site/render/` 只接收 IR 字节，不认识 Python。
2. `src/site/editor/` 只产出 IR 字节，不认识 DOM。
3. 图库页不 import worker / Pyodide 相关模块（esbuild 分两个 entry）。
4. 构建脚本只读 `GG4PY_SRC`，不依赖 gg4py 仓库的运行环境。

## 6. 仓库与 pixi

```
gg4py-gallery/
├─ pixi.toml
├─ docs/technical-plan.md
├─ design/prototype/          # 原型原样保留（视觉契约）
├─ src/
│  ├─ build/                  # 构建期 Python：case 发现、gallery.json、字体子集
│  └─ site/                   # 站点源码（TS）
│     ├─ main.ts              # 图库、筛选、搜索、详情、i18n 接线
│     ├─ guide.ts             # guide 页：页签、复制、TOC 高亮、app bar
│     ├─ render/              # IR → DOM SVG
│     ├─ editor/              # CodeMirror + worker 协议 + 状态机
│     └─ style/               # 原型 CSS 拆分 + token
├─ web/
│  ├─ index.html              # 原型 index.html 改写（图库页）
│  ├─ guide.html              # 指南页（设计理念 / 安装 / MCP）
│  └─ worker.js               # Pyodide worker（从 gg4py web/runtime 移植）
├─ tests/                     # Playwright + 对拍
└─ dist/                      # 构建产物（gitignored）
```

`pixi.toml` 任务（名称为契约，实现可微调）：

| 任务 | 作用 |
| --- | --- |
| `dev` | 本地静态服务（COOP/COEP + br 回放） |
| `build` | `build:data` → `build:site` → `build:runtime` |
| `build:data` | gg4py → `dist/data`（gallery.json / IR / 缩略图） |
| `build:site` | esbuild 打包 TS + CSS |
| `build:runtime` | Pyodide 资产 + `gg4py.tar` + 字体子集 |
| `test:site` | Playwright：9 视口、筛选、深链、截图基线 |
| `test:editor` | Playwright：运行、超时、错误、保存、恢复 |
| `parity` / `parity:ci` | 79 全量 / 28 抽样像素对拍（图库内容口径修订：仅本仓 79 条） |
| `bytes:check` | 首屏与运行时传输预算 |
| `check` | lint + 单测 + `test:site` + `parity:ci` + `bytes:check` |

## 7. 内核依赖策略

- `pixi.toml` 记录 `GG4PY_REV`（gg4py 的 release tag，形如 `v0.1.2`），构建脚本只接受
  tag，**不再接受裸 commit**；tag 指向的 commit 由 `sync:gg4py` 每次解析，用于校验
  检出一致性，并可在注释里留作溯源，但不作为钉值。
- 构建期 `sync:gg4py` 把 `SilenWang/gg4py` 拉到 `.cache/gg4py`（gitignored）；
  本地可用 `GG4PY_SRC=../gg4py` 直接指定已检出的仓库。
- `gg4py` 是 public 仓库：CI 与本地都走匿名 HTTPS 克隆，不需要 token；只有在
  内核转私仓时才加只读 `GG4PY_READ_TOKEN`（当前 workflow 不预置）。
- 不在仓库里提交内核副本。
- 升级内核 = 改一行 tag + 重跑 `parity` 全量；不一致就停在 PR 上。

## 8. 数据产线

输入：`docs/cases/<case>/plot.py` + `meta.toml` + `expected.svg`。

输出（`dist/data/`）：

| 文件 | 内容 | 体积（参考） |
| --- | --- | --- |
| `gallery.json` | 532 条元数据 + 编辑器源码（**图库内容口径修订：仅本仓 79 条**） | 约 1–2 MB（br 后更小） |
| `ir/<case>.cbor` | 构建期算好的 IR | 合计 4.75 MB |
| `thumb/<case>.svg` | `expected.svg` 原样复制 | 合计 6.1 MB，按需加载 |
| `fonts/` | CJK 子集 + UI 字体 | 约 0.4 MB |

`gallery.json` 单条结构：

```json
{
  "id": "geom-point-basic",
  "family": "geom",
  "title": { "zh": "散点图", "en": "Scatter" },
  "geoms": ["point"],
  "needs": ["numpy"],
  "code": "import gg4py as gg\n...",
  "ir": "data/ir/geom-point-basic.cbor",
  "thumb": "data/thumb/geom-point-basic.svg"
}
```

编辑器源码转换（已在 SIL-908 用 `exp/case_to_editor.py` 验证 532/532）：

1. 去掉 `sys.path.insert` / `Path(__file__)` 的本地路径依赖（18 条）。
2. `_fixtures` 依赖换成内置数据（15 条）。
3. contour 类补 `needs = ["numpy", "contourpy"]`（静态扫描看不见懒加载）。
4. 保留原始注释与空行；与 `docs/cases` 的差异必须可解释。

缩略图口径：`dist/data/thumb/` 只用于图库占位与列表展示，**不参与像素断言**；
像素对拍读 `.cache/thumb-ref/` 里未改写的 `expected.svg` 原件，与站点现场渲染的
DOM SVG 过同一个 resvg 光栅器后比较（见 §12）。详情页一律显示现场渲染结果。

## 9. 渲染器

从 `gg4py/web/viewer/src/{ir,render,curves,interact,main}.ts` 移植为库：

```ts
renderScene(host: HTMLElement, ir: Uint8Array, opts?: {
  scale?: number;      // 1 pt = ? px，全站默认 1
  theme?: "light";
  onError?: (e: Error) => void;
}): { width: number; height: number };
```

- 全站统一 `1 pt = 1 px`（`--plot-scale: 1`），导出 PNG 同一倍数，图库/详情/编辑器一致。
- 字体：图内文本与三条 UI 栈（display / body / mono）共用一份自托管 CJK 子集
  （`Noto Sans CJK SC`，889 码点 / 214.4 KB，`unicode-range` 精确到码点），度量沿用
  `TableMetrics`；子集由全部 case 文本 + UI 文案收集字形，构建期断言无缺字。

- 渲染器目录（`src/site/render/`）单独用 `tsconfig.render.json` 开
  `noUncheckedIndexedAccess` 复查（`check` 里的 `tsc:render`），其余站点代码本来就按
  `true` 写。
- 已知差异：`TableMetrics` 与 `ShaperMetrics` 对 6/532 条 case 的 `text.width` 最多差
  11.83 pt，但位置漂移 ≤0.0025 pt；**不要用 `text.width` 做等价断言**。
- 交互：本期只做悬停高亮与键盘可访问（SVG 自带 `<title>`），不做缩放/平移。

## 10. 编辑器

### 10.1 worker 协议

| 消息 | 方向 | 载荷 |
| --- | --- | --- |
| `boot` | page → worker | — |
| `stage` / `fetch-progress` | worker → page | 加载阶段、字节进度 |
| `run-source` | page → worker | `{ id, code, needs, timeout_ms }` |
| `run-ok` | worker → page | `{ id, ir, ms, ir_bytes, stdout }`（IR transferable） |
| `run-error` | worker → page | `{ id, error: { message, line, traceback } }` |
| `interrupt` | page → worker | 仅在 `crossOriginIsolated` 时启用 |

### 10.2 超时与恢复（硬要求）

- 主策略：页面侧 watchdog（默认 8 s，boot 60 s）→ `worker.terminate()` → 重建。
- 重建时资产走 HTTP 缓存，目标 **≤ 3 s 恢复可运行**。
- 有 COOP/COEP 时额外启用 `setInterruptBuffer`，让普通死循环 1 s 内返回；
  没有隔离头时也必须能靠 terminate 恢复（静态托管不保证能改响应头）。
- 因为要开 COOP/COEP，第三方字体 CDN、跨域图片一律不用，全部同源自托管。

### 10.3 错误与输出

- 错误面：`message` + 用户栈帧行号 + 折叠的 traceback；`error_text` 供 UI 直接渲染。
- stdout 上限 2000 行 / 64 KB，超出显示「已截断」。
- 空代码、无 `build()`、语法错误、`import skia`、除零都要有明确文案（覆盖测试）。

### 10.4 编辑与保存

- CodeMirror 6：Python 高亮、4 空格缩进、`Mod-Enter` 运行。
- localStorage key `gg4py.gallery.edits.v1`，按 case id 存；「恢复默认」可清。
- 原型扩展点保持兼容：
  `window.GG4PY_WASM.render({ code, exampleId, target })` 由站点自己实现，
  返回值是 Promise；失败回退到缩略图并显示错误。

### 10.5 限额

- IR 超过 8 MB 或运行超过 8 s 视为「过大/超时」，提示拆分数据。
- 单次运行允许的包：`numpy`、`contourpy`（与 Pyodide 轮子一致）。

## 11. 性能预算

| 指标 | 预算 | 门禁 |
| --- | --- | --- |
| 图库首屏传输（含 CJK 子集，`.br` 口径） | ≤ 500 KB（512,000 B） | `bytes:check`（实测 443,521 B） |
| CJK 子集体积 | ≤ 400 KB | `build:fonts` + `tests/test_fonts.py`（实测 214.4 KB） |
| 图库卡片总数 | `docs/cases/` 的实际条数（基线 79，只能增不能删；v1 的 532 是含内核回归语料的旧口径） | `test:site` |
| 编辑器 boot 传输 | ≤ 7 MB（7,340,032 B） | `bytes:check`（实测 6,744,066 B） |
| warm 重跑 | ≤ 200 ms | `test:editor` |
| 4G（9 Mbps/170 ms）首次运行 | ≤ 25 s（记录，不作硬门禁） | 手动 |
| DOM SVG 对拍 | 0 fail，最大图差 ≤ 5% | `parity` |
| 图库页 DOM 元素 | 卡片只渲染可见行，不逐点建元素 | `test:site` |

## 12. 验收门禁

```bash
pixi run check          # lint + tsc + tsc:render + pytest + test:site + parity:ci + bytes:check
pixi run build          # 产出 dist/
pixi run build:br       # 站点壳层 .br 预压缩（bytes:check / dev 依赖）
pixi run test:editor    # 运行 / 超时 / 错误 / 保存
pixi run parity         # 79 条全量（合入前一次；图库内容口径修订：仅本仓 79 条）
pixi run bytes:check    # 两条预算（内部先跑 build:br）
```

每个 PR 必须贴：`pixi run check` 输出、关键数字（首屏字节、warm 耗时、对拍 pass 数）、
与原型截图对比（1440 / 1024 / 390 三个视口）。

## 13. 分期计划

| Stage | 交付 | 验收 |
| --- | --- | --- |
| 1 | 仓库骨架 + pixi 任务 + 数据产线 + 原型移植（图库/详情/筛选/搜索/i18n/深链），详情用缩略图 | 79 卡（图库内容口径修订：仅本仓 79 条）；9 视口无横向滚动；首屏 ≤500 KB；截图与原型一致 |
| 2 | 渲染器移植 + IR 现场渲染 + 1pt=1px + 对拍门禁 | `parity` 532/532；详情与图库同图同尺寸 |
| 3 | 编辑器：CodeMirror + Pyodide worker + 超时/中断/错误/保存 + `GG4PY_WASM` 适配 | 9 例 digest 一致；死循环 ≤3 s 恢复；错误面覆盖 5 种 |
| 4 | 字体子集 + 传输预算 + br + CI + 部署 + 文档 | `check` 全绿；线上首屏数字入 README |

Stage 1–2 只依赖 gg4py 的构建期能力；Stage 3 才引入 Pyodide。

## 14. 风险与对策

| 风险 | 影响 | 对策 |
| --- | --- | --- |
| 图库卡片首屏过重 | 图库变慢 | 懒加载 + `content-visibility` + 分页/虚拟行；首屏只解 featured |
| 强杀 worker 后重建慢 | 体验断档 | 预置「重建中」状态，缓存资产，目标 ≤3 s |
| 静态托管不能设 COOP/COEP | 无法用 SAB 中断 | terminate 作为主策略，SAB 只做增强 |
| 字体子集漏字（新增 case） | 图内豆腐块 | 子集由全部 case 的文本自动收集；构建期比对缺字 |
| 内核转私仓后 CI 克隆失败 | 构建失败 | 当前 public 匿名克隆；转私仓时加只读 `GG4PY_READ_TOKEN`；本地 `GG4PY_SRC` 兜底 |
| 缩略图与详情渲染不同 | 观感跳变 | 缩略图只做列表占位，详情必现场渲染；`parity` 用 `expected.svg` 原件对拍现场渲染，缩略图不参与断言；同一 case 尺寸一致 |
| 用户写死循环/大内存 | 浏览器卡死 | watchdog + terminate；输出截断；IR 上限 |

## 15. 未决事项

1. ~~部署形态~~：已定——`dist/` + `_headers`（COOP/COEP、缓存、编码），
   Cloudflare Pages Direct Upload 优先，任意静态托管可直接用 `dist/`；README「部署」
   写了完整步骤与可复跑的验收。账号与域名仍需人工开通（不在代码仓库范围内）。
2. ~~仓库可见性~~：已定——`gg4py-gallery` 与内核 `gg4py` 均已转为 public，匿名 HTTPS
   克隆，CI 不需要 `GG4PY_READ_TOKEN`。随之确定的暴露范围：站点发布的
   `dist/runtime/gg4py.tar` 里是 `ggcore` / `ggio` 的 86 个 `.pyc`（非明文），可反编译；
   内核源码本来就已公开，站点只增加一份字节码形态的分发，不额外泄露源码。
3. 是否保留 `/editor` 独立全页路由：本期用详情弹窗内编辑，深链 `?case=`；
   若后续出现「大屏写作」需求再加路由。
