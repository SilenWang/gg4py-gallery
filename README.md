# gg4py-gallery

gg4py 的展示站：浏览 611 张图（内核 532 + 站点示例 79），点开任意一张就能改代码、在浏览器里重新出图。

- 图库页是纯静态产物，不加载 Pyodide。
- 详情页的「运行」走 Pyodide worker，调用与桌面端同一个 `ggcore.script.run_script`。
- 渲染链路是 IR → DOM SVG（零 wasm），与 `gg4py/web/viewer` 同源。
- 字体全部自托管：Roboto / Roboto Mono 的 latin 子集 + 一份从全部 case 文本
  收集字形的 CJK 子集（`unicode-range`），没有 Google Fonts CDN。

技术方案见 [docs/technical-plan.md](docs/technical-plan.md)。
第三方 UI 原型（视觉契约）见 [design/prototype/](design/prototype/)。

## 快速开始

```bash
pixi install                 # 依赖（python 3.12 / nodejs 22 / esbuild / brotli / fonttools）
pixi run setup:node          # npm 依赖（@playwright/test、typescript）
pixi run sync:gg4py          # 拉内核到 .cache/gg4py 并检出 GG4PY_REV
pixi run build               # 数据产线 + 字体子集 + 站点打包 + 运行时 → dist/
pixi run build:br            # 站点壳层资源的 .br 预压缩（bytes:check 与 dev 依赖它）
pixi run dev                 # 本地静态服务（端口从 8000 起取第一个空闲的，看启动打印）
```

`pixi run build` 之后 `dist/` 就是一个完整的静态站，任何静态托管都能直接发布
（`dist/_headers` 带 COOP/COEP 与缓存规则，见「部署」）。

`gg4py` 是 public 仓库：`sync:gg4py` 走匿名 HTTPS 克隆，不需要 token；CI 里也
不预置 `GG4PY_READ_TOKEN`（只有内核转私仓时才需要）。

## 任务

| 任务 | 作用 |
| --- | --- |
| `sync:gg4py` | 把 `SilenWang/gg4py` 检出到 `.cache/gg4py`，校验 `GG4PY_REV` |
| `build:data` | 内核 + 本仓库 `docs/cases/` → `dist/data/{gallery.json,gallery-index.json,ir/,thumb/}`，611 条硬口径 |
| `build:fonts` | 内核字体常量 + **CJK 子集**（`unicode-range`），见「字体」 |
| `build:site` | esbuild 打包图库 bundle / 编辑器 bundle + 复制 HTML、worker、`_headers` 与自托管字体 |
| `build:runtime` | Pyodide 314.0.7 + numpy/contourpy 轮子 + `gg4py.tar`（`.pyc`）→ `dist/runtime/` |
| `build` | `build:data` → `build:fonts` → `build:site` → `build:runtime`，最后校验产物 |
| `build:br` | 给 `index.html` / `assets/*.js|css` / `data/gallery*.json` 写 `.br`（q11） |
| `dev` | 本地静态服务（COOP/COEP、`.br` 回放；`--no-isolation` 可关隔离头） |
| `test:site` | Playwright：9 视口、611 卡、筛选/搜索/深链、zh/en、字体、截图基线 |
| `test:editor` | Playwright：9 例 IR digest vs CPython、死循环中断/看门狗、5 种错误面、保存/刷新/恢复 |
| `bytes:check` | 图库首屏（≤ 500 KB）与编辑器 boot（≤ 7 MB）传输预算，读 `.br` 实测 |
| `parity` / `parity:ci` | 像素对拍：内核 532 条全量 / 28 条固定抽样（同一份 resvg 光栅器） |
| `check` | `build` + `test:site` + `bytes:check` + `parity:ci` + ruff / tsc / tsc:render / pytest |
| `setup:node` | npm 依赖 |
| `setup:browsers` / `setup:browsers:ci` | Chromium 装到仓库内 `.playwright-browsers/`；CI 版带系统库 |

## 内核依赖

`pixi.toml` 的 `GG4PY_REV` 是唯一接受的版本（当前
`53fe6b850b9213ea4459d9ba28a5cafdb14f18ff`）。本地已有一份 gg4py 检出时可以：

```bash
GG4PY_SRC=../gg4py pixi run build:data
```

检出不在 `GG4PY_REV` 上会直接失败；开发期确实要跑别的版本时显式
`GG4PY_ALLOW_DRIFT=1`（会打印警告）。本仓库不保存内核副本。`sync:gg4py` 只需要
对 `SilenWang/gg4py` 的只读 HTTPS 访问，公共仓库匿名克隆即可。

## 数据产线

`src/build/build_data.py` 对每条 case 做三件事（技术方案 §8）：

1. `ggcore.plotspec.build_scene` + `ggcore.ir.encode` → `data/ir/<case>.cbor`；
   度量用 `ggcore.metrics.fallback.TableMetrics`，与浏览器/ Pyodide 同一份口径。
2. `expected.svg` 原样复制 → `data/thumb/<case>.svg`，只把根节点宽高从 pt 改写成
   px（1 pt = 1 px）。缩略图只用于图库占位与列表展示；像素对拍**不读**它，读的是
   `.cache/thumb-ref/` 里未改写的原件（见「像素对拍」）。
3. `plot.py` 改成编辑器源码：去掉 `sys.path` / `__file__` 引导、把 `_fixtures`
   内联成自包含数据、补 contour 族的 `contourpy` 依赖；注释与空行保留。

`gallery.json` 的每条包含 `id / family / title{zh,en} / desc / insight / geoms /
needs / code / ir / thumb`。

英文标题不做机器翻译，按三条规则派生：`head`（冒号前）命中
`src/build/title_heads.py` 的 54 条人工术语表（`上游快照` → `Upstream snapshot`）
就用登记的说法；未登记且含中文时退回家族的英文标签；`tail` 含中文时用 case id 的
语义部分（去掉 `upstream-`、连字符换空格）。`build_data` 对每条结果断言不含 CJK，
`tests/test_case_source.py` 对内核 532 条全量复验，`tests/test_examples.py` 覆盖本仓库 79 条。

有一对 case（`matrix-facet-polar-legend-right` 与 `matrix-facet-wrap-coord-polar`）
中英文标题完全相同，因为内核 `meta.toml` 里这两条的 `title` 本来就一样——这是上游
数据，不是 `title_heads.py` 的映射缺陷（54 条表项已覆盖全部「横排」变体）。

## 字体

`src/build/emit_fonts.py`（`pixi run build:fonts`）做两件事：

1. **渲染器的字体常量**：从钉住内核的 `ggcore.metrics.rules` 生成
   `src/site/render/fonts.generated.ts`（字族名与回退顺序必须与内核度量逐字相同）。
2. **CJK 子集**：从全部 case 文本与 UI 文案收集字形，把 36,144,788 B 的
   `NotoSansCJKsc-VF.ttf` 子集化成 `.cache/fonts/noto-sans-cjk-sc-subset.woff2`
   （实测 **214.4 KB / 889 码点**，预算 0.4 MB），并生成
   `src/site/style/cjk.generated.css`（`@font-face` + 精确到码点的 `unicode-range`）。

字形来源（少一处就会在页面或图里出豆腐块）：

- `dist/data/gallery.json` 的全部字符串（标题、描述、insight、代码——图里的中文
  标签就写在代码里）；
- `dist/data/ir/*.cbor` 解码后的 text 串（图表实际要画的文本）；
- `dist/data/thumb/*.svg` 的文本节点；
- `web/index.html`、`src/site/i18n.ts`、`family_labels.py`、`title_heads.py`（UI 文案）。

构建期断言每个收集到的 CJK 字符都在子集 cmap 里，缺一个就失败并列出来；
`tests/test_fonts.py` 对产物再验一遍大小、cmap 覆盖与 `unicode-range` 完整性。
非 CJK 缺字只有 3 个 emoji（✅😀🚀），按受管回退栈（DejaVu Sans / Noto Color
Emoji）处理。

三处 UI 字体栈（display / body / mono）与渲染器的图内文本栈指向同一份字节：

```css
--font-display: Roboto, "Noto Sans CJK SC", Arial, sans-serif;
--font-body:    Roboto, "Noto Sans CJK SC", Arial, sans-serif;
--font-mono:    "Roboto Mono", "Noto Sans CJK SC", ui-monospace, Menlo, monospace;
```

`web/index.html` 用 `<link rel="preload">` 预载 Roboto 与 CJK 子集两个 woff2。
字体产物不入库；换内核或改文案后重跑 `pixi run build:fonts` 即可。

## 传输预算与预压缩（`.br`）

两条预算（技术方案 §11），`pixi run bytes:check` 逐项打印并给出通过/超出：

| 预算 | 口径 | 上限 | 实测（2026-12-02） |
| --- | --- | --- | --- |
| 图库首屏 | `index.html` + `app.css` + `app.js` + `gallery-index.json`（br）+ 3 个 woff2 | 500 KB（512,000 B） | **417,319 B（407.5 KB）** |
| 编辑器 boot | Pyodide 核心 + lock + `gg4py.tar` + `editor.js` + worker（br） | 7 MB（7,340,032 B） | **6,744,066 B（6.43 MB）** |

首屏只取 `gallery-index.json`（611 条元数据，无源码）；完整 `gallery.json`（含编辑器
源码）在第一次打开详情时整份取一次，和 IR / 缩略图同样按需，不计入首屏预算。

`.br` 旁路文件（`pixi run build:br`，q11）：

```
index.html                17.2K →   4.3K
assets/app.js             96.7K →  27.7K
assets/app.css            40.9K →   7.5K
assets/editor.js         457.8K → 129.2K
assets/worker.js           9.2K →   3.1K
data/gallery-index.json  441.0K →  50.4K
data/gallery.json       1800.2K → 161.6K
```

运行时的 `.br` 由 `build:runtime` 自己写（`dist/runtime/**`）。`src/build/serve.py`
的回放规则与 README 下面「部署」一致：请求带 `Accept-Encoding: br` 且同名 `.br`
存在 → 回 `.br` 字节并声明 `Content-Encoding: br`；否则回原文件。两种表示都带
`Vary: Accept-Encoding`（缓存不会混用）。`tests/test_artifacts.py` 验证 `.br` 解压后与原文逐字节相同、两种请求
各自拿到正确表示。

## CI（GitHub Actions）

`.github/workflows/ci.yml`，PR 与 push 到 `main` 都跑。完整命令链：

```yaml
# runs-on: ubuntu-24.04（ubuntu-latest 已是 26.04，Playwright 1.58 不支持其系统库安装）
- uses: actions/checkout@v4
- uses: prefix-dev/setup-pixi@v0        # pixi.lock，cache: true
- uses: actions/cache@v4                # .cache/gg4py（key = hashFiles('pixi.toml')）
- run: pixi run sync:gg4py              # public 仓匿名克隆，无 token
- uses: actions/cache@v4                # .playwright-browsers（key = hashFiles('package.json')）
- run: pixi run setup:node
- run: pixi run setup:browsers:ci       # playwright install --with-deps chromium
- run: pixi run build
- run: pixi run build:br
- run: pixi run check                   # test:site + bytes:check + parity:ci + ruff/tsc/pytest
- run: pixi run parity                  # 仅 main：内核 532 条全量
- run: pixi run test:editor             # 仅 main：编辑器端到端
```

PR 上跑 28 条抽样（`parity:ci`，固定种子 1078 + 8 条锚点），`main` 上追加内核 532 条
全量和编辑器端到端；站点示例 79 条不进像素对拍（参考图由站点自己生成）。失败时上传 `test-results/` 与 `.cache/parity/`。
CI 不需要 `GG4PY_READ_TOKEN`：内核是公共仓库，`sync:gg4py` 只做匿名 HTTPS 克隆；
若将来转私仓，再给 workflow 配置一个只读 token 并让 clone URL 带上它。

## 部署（Cloudflare Pages，或任意静态托管）

`dist/` 是完整产物，`dist/_headers` 是随产物发布的响应头配置（Cloudflare Pages
与 Netlify 都认这个语法）：

```
/*
  Cross-Origin-Opener-Policy: same-origin
  Cross-Origin-Embedder-Policy: require-corp
  Cross-Origin-Resource-Policy: same-origin
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: geolocation=(), camera=(), microphone=()

/index.html            Cache-Control: public, max-age=0, must-revalidate
/data/gallery.json     Cache-Control: public, max-age=0, must-revalidate
/assets/*              Cache-Control: public, max-age=604800
/data/ir/*             Cache-Control: public, max-age=3600
/data/thumb/*          Cache-Control: public, max-age=3600
/runtime/*             Cache-Control: public, max-age=604800
/*.br                  Content-Type: application/octet-stream
                       Content-Disposition: attachment
                       Cache-Control: public, max-age=604800
```

为什么这样配：

- **COOP/COEP**：Pyodide 的 SharedArrayBuffer 中断（死循环 1 s 内返回）要求
  `crossOriginIsolated`。缺这两个头时站点自动退化为 `worker.terminate()` 恢复
  （8 s watchdog，实测 ~1.5 s 重建），功能不缺失——技术方案 §10.2 / §14。
- **缓存不设 `immutable`**：产物文件名没有内容哈希（`index.html` 引的是
  `assets/app.js`），换内核 commit 时同名文件内容会变；用 0/604800 秒 + ETag/304。
- **Content-Encoding**：Cloudflare Pages 在边缘自动 Brotli，不使用 `.br` 旁路
  文件；`/*.br` 规则把它按二进制附件下发，避免压缩字节被当正文。自托管时
  （nginx `brotli_static on;` / Caddy `precompressed br` / 本仓库 `serve.py`）直接
  回放这些 `.br`，这就是 `bytes:check` 换算线上字节的口径。

部署步骤（Cloudflare Pages）：

1. 本地或 CI 跑 `pixi run build && pixi run build:br`，确认 `pixi run bytes:check` 通过。
2. Pages 项目 → Direct Upload：上传 `dist/`（或用 wrangler：
   `npx wrangler pages deploy dist --project-name gg4py-gallery`）。
3. 无需配置构建命令与输出目录（产物已构建好）；绑定自定义域后即可访问。
4. 验收：首屏 `dist/index.html` 响应带 `Cross-Origin-Opener-Policy: same-origin`
   与 `Cross-Origin-Embedder-Policy: require-corp`，`crossOriginIsolated === true`。
5. 冒烟 `.br`（自托管时）——用 GET，不要用 `curl -I`：

   ```bash
   PORT=<pixi run dev 打印的端口>   # serve.py 从 8000 起找空闲端口，被占会顺延
   curl -s -o /dev/null -D - -H 'Accept-Encoding: br' \
     "http://127.0.0.1:$PORT/assets/app.js"
   ```

   应看到 `Content-Encoding: br`、`Content-Length: 27525`（即 26.9 KB 的 br 字节）
   与 `Vary: Accept-Encoding`；同样的请求加 `-I` 走 HEAD 会回未压缩的
   `Content-Length: 95576` 且没有 `Content-Encoding`，因为 `serve.py` 只有
   `do_GET`，`curl -I` 的结果不能用来判断预压缩是否生效。

其他静态托管：把 `dist/` 原样发布即可。GitHub Pages 不能设响应头，站点会自动走
terminate 兜底；预压缩与 COOP/COEP 只在支持 `_headers`/`brotli_static` 的托管上生效。

## 实测数字（2026-12-03，本机 linux-64）

| 指标 | 数字 |
| --- | --- |
| case / family | 611 / 58（内核 532 + 站点示例 79） |
| `build:data` 耗时 | 16.7 s |
| `build:fonts`（含子集化） | 1008 字符 → 1006 码点 |
| IR 合计 | **7,477,445 B**（611 个 cbor）；内核 532 条与 `run_cases.py` 逐条 sha256 相同 |
| 缩略图合计 | 9.77 MB（611 个 svg） |
| `gallery.json` / `gallery-index.json` | 1.84 MB / 0.45 MB 原始 · 165,478 B / 51,621 B brotli |
| 图库首屏传输 | **417,319 B = 407.5 KB**（预算 500 KB） |
| 编辑器 boot 传输 | **6,744,066 B = 6.43 MB**（预算 7 MB） |
| `app.js` / `editor.js` / `app.css` | 96.7 KB · 457.8 KB · 40.9 KB（minified） |
| `gg4py.tar` | 3,973,120 B（90 个 `.pyc`，br 后 1,132,978 B） |
| 自托管字体 | 325.2 KB = Roboto 42.1 + Roboto Mono 32.0 + **CJK 子集 249.3** |
| `parity`（全量，内核 532） | **532/532 pass** · 16.3 s · 图差中位 0.52% / 最大 4.21%（阈值 5%） |
| `parity:ci`（28 条） | 28/28 pass · 2.3 s · 中位 0.43% / 最大 1.68% |
| 编辑器运行 | 9 例 digest 与 CPython 一致；死循环 1 s 中断、~1.0 s 恢复；无隔离时 8 s watchdog + ~1.5 s 重建 |
| Playwright | `test:site` 28 passed（1.1 min）；`test:editor` 6 passed（49.9 s） |
| `pixi run check` | 全绿，1.5–2 分钟（build + 25 个站点用例 + 28 条对拍 + lint/tsc/pytest） |

### 并行跑 `pixi run check`

`check` 的 `build:data` / `bytes:check` 会写 checkout 内的 `.cache/`（含
`thumb-ref/`）与 `dist/`，所以并行范围只到 checkout 为止：

- **跨 checkout 并行**：互不干扰。两个独立 checkout 各跑一份 `check`，实测各自
  25 passed、测试服务端口互不冲突（9014 / 9151）。
- **同一 checkout 并行**：请串行。第二路会在 `build:data` 挂：两路共用同一份
  `.cache/` 与 `dist/`，先后执行的 `shutil.rmtree(.cache/thumb-ref)` 让后一路抛
  `FileNotFoundError`（`src/build/build_data.py:165`）。

工作区里每个任务各占一个 worktree，日常并行验证不受影响；在同一个目录里连跑两次
请排队。

## 像素对拍（parity）

`tests/parity.py` 的门禁口径：

- 站点侧：Chromium 里跑站点 bundle 的渲染器（`window.gg4py.renderMarkup`），把
  IR 渲染成 DOM SVG 后取回独立 SVG（白底）；
- 参考侧：`.cache/thumb-ref/<case>.svg`——构建期从 `expected.svg` 复制的**未改写**
  原件（不是 `dist/data/thumb`，那里的根节点宽高已改成 px，拿它当基准就是自证）；
- 两侧过**同一个** resvg 光栅器后逐像素比较，单像素通道差 > 4/255 记为不同，
  最大图差 ≤ 5%、平均差 ≤ 1% 才算通过。

`parity:ci` 是固定种子（1078）的 28 条抽样 + 8 条锚点（中文文本、旋转文字、图例、
渐变、位图、720pt 大图、分面），`parity` 是内核全量 532 条；本仓库 79 条示例的
`expected.svg` 由站点渲染器自己产出，不参与像素对拍。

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
- **Stage 3（已合入，`11fd62f`）**：`build:runtime`（Pyodide 314.0.7 + `.pyc` 源码
  包）、CodeMirror 6 编辑器、Pyodide worker、8 s / 60 s watchdog 与 SIGINT 中断、
  错误面与编辑持久化、`test:editor` 门禁。
- **Stage 4（已合入，`932670a`）**：CJK 子集与三条 UI 字体栈、`.br` 预压缩与两条预算实测、
  GitHub Actions 门禁、Cloudflare Pages `_headers` 与部署文档、README 实测数字。
  文档回填后 `main` HEAD 为 `c9c0e96`。

四个 stage 都已合入 `main`；分支前缀只用于回溯合并点。

## 仓库结构

```
pixi.toml                 唯一依赖与任务入口
.github/workflows/ci.yml  PR / main 门禁链
src/build/                构建期 Python（同步内核、gallery.json、IR、字体、打包、预压缩、门禁）
src/site/                 站点 TS/CSS（esbuild 打包成单一 ESM bundle）
web/index.html            原型改写后的唯一页面
web/_headers              静态托管的响应头（COOP/COEP、缓存）
web/fonts/                自托管 woff2（不依赖 Google Fonts CDN）
tests/                    Playwright 点测 + Python 单测 + 截图基线
design/prototype/         第三方 UI 原型，原样保留（视觉契约）
dist/                     构建产物（gitignored）
```

> 仓库采用 **pixi first**：所有依赖、脚本、构建都在 `pixi.toml` 里声明。
> 不引入第二套包管理入口。
