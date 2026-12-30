# 部署

读完这一篇，你能把构建好的 `dist/` 发布到静态托管，并验收隔离头、预压缩和缓存是否按预期生效。

## 产物

`pixi run build && pixi run build:br` 之后，`dist/` 就是一个完整的静态站，任何静态托管
都能直接发布。`dist/_headers` 是随产物一起发布的响应头配置（Cloudflare Pages 与
Netlify 都认这个语法）：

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
/data/code/*           Cache-Control: public, max-age=3600
/runtime/*             Cache-Control: public, max-age=604800
/runtime/datasets/*    Cache-Control: public, max-age=31536000
/*.br                  Content-Type: application/octet-stream
                       Content-Disposition: attachment
                       Cache-Control: public, max-age=604800
```

为什么这样配：

- **COOP/COEP**：Pyodide 的 SharedArrayBuffer 中断要求 `crossOriginIsolated`。缺这两个
  头时站点自动退化为 `worker.terminate()` 恢复（8 s watchdog），功能不缺失。
- **`/runtime/datasets/*` 单独给一年缓存**：文件名是内容寻址（`<name>-<sha8>.csv`），
  字节不会漂移；其余 `/runtime/*` 仍随内核 commit 变化。
- **缓存不设 `immutable`**：产物文件名没有内容哈希，换内核 commit 时同名文件内容会变；
  用 0 / 604800 秒 + ETag/304。`/assets/*` 能放心用 7 天强缓存，是因为 `build:site`
  给 `index.html` 的每个 `assets/*` 引用加了 `?v=<资产内容摘要>`（`app.css` 的字体
  URL 与入口 bundle 里的 `editor.js` / `worker.js` 同版本），版本一变就是新 URL。
  没有这层版本号时，老客户端会用缓存的旧 `app.js` 配新的 `index.html`，新控件全部
  没有处理器（SIL-1188）。
- **Content-Encoding**：Cloudflare 在边缘重新压缩，**不读** `.br` 旁路文件；
  `/*.br` 规则把它按二进制附件下发，避免压缩字节被当正文。自托管时（nginx
  `brotli_static on;` / Caddy `precompressed br` / 本仓库 `serve.py`）直接回放这些
  `.br`，这就是 `bytes:check` 换算字节的口径。

### `bytes:check` 的口径不等于 Cloudflare 线上的传输量

`bytes:check` 量的是**本地 `.br`（brotli q11）**的线，编辑器 boot 6,743,991 B /
预算 7,340,032 B。线上是同一份 `.br` 吗？不是。**线上字节由边缘实时压缩决定**，
而边缘用哪种算法取决于计划与账号，不能靠官方文档的默认值去推。

`https://gg4py-gallery.pages.dev`（`main` @ `6a3df80`）实测：

| 请求头 | 结果 |
| --- | --- |
| `Accept-Encoding: br` | `content-encoding: br`，wasm ≈3.49 MB（边缘重压，每次略有出入） |
| `Accept-Encoding: zstd` | **不压缩**，wasm 原样 9,598,218 B |
| `Accept-Encoding: gzip, deflate, br, zstd`（真实浏览器） | `content-encoding: br` |

也就是说：**官方文档写 Free 计划默认 zstd，但这个项目线上实际给的是 Brotli**。
浏览器同时支持 br 与 zstd 时拿到 br；只声明 zstd 的客户端一个字节都不省。
写任何字节预估都要以「本账号实测的 `content-encoding`」为准，不要照抄计划默认值。

另一条与计划无关的硬事实：**content-type 白名单外的文件不会被压缩**，
`gg4py.tar`（`application/x-tar`）与 `python_stdlib.zip`（`application/zip`）
在三种 `Accept-Encoding` 下都是原样下发。tar 占 boot 的 3,973,120 B，是这条差异
最主要的原因。

所以门禁守的是「产物别膨胀」，不是「线上达标」。两者都要看：闸门继续卡本地 `.br`，
线上数字以本节的实测表为准。要不要按线上口径重定预算，属于产品决定。

### 线上实测数字（2026-12-07，`main` @ `93087f9`）

8 个 boot 文件，`Accept-Encoding: br` 下逐文件实测。**边缘每次重压会有约 2.4 KB
的波动**（`pyodide.asm.wasm` 两次独立多轮取样合起来落在
3,488,348–3,490,788 B），下表取自同一次取样，逐行相加与合计严格相等；
复跑时对不上几 KB 属正常。

| 文件 | 原始 | 线上传输 |
| --- | --- | --- |
| `runtime/pyodide/pyodide.asm.wasm` | 9,598,218 | 3,489,087 |
| `runtime/gg4py.tar` | 3,973,120 | 3,973,120（白名单外，原样） |
| `runtime/pyodide/python_stdlib.zip` | 2,545,637 | 2,545,637（白名单外，原样） |
| `assets/editor.js` | 468,177 | 158,658 |
| `runtime/pyodide/pyodide.asm.mjs` | 1,250,344 | 266,946 |
| 其余 3 个（`pyodide.mjs`、`pyodide-lock.json`、`worker.js`） | 146,470 | 36,182 |
| **合计** | **17,981,966** | **10,469,630（9.98 MiB）** |

**编辑器 boot：线上 10,469,630 B，预算 7,340,032 B，超 2.98 MiB。** 首屏
（`index.html` + `app.css` + `app.js` + `gallery.json` + 3 个 woff2）实测
**352,617 B**，预算 512,000 B，通过。

自定义域 `gg4py.link` 上复跑同一组（2026-12-07，与上面同一次部署）：boot
**10,469,692 B**、首屏 **352,797 B**，与 `pages.dev` 的差异在边缘重压波动范围内；
逐文件 `content-encoding` 一致（`gg4py.tar` 与 `python_stdlib.zip` 仍为原样）。

结论：首屏达标；编辑器 boot 在免费计划的 Brotli 下不达标，主要被 `gg4py.tar`
的 3.97 MB 原样传输拖着。页面功能不受影响（浏览器实测 `crossOriginIsolated` 为真、
Pyodide 可用、改代码能重新出图），只是首次点「运行」多下约 3 MB。

## Cloudflare Pages

1. 本地或 CI 跑 `pixi run build && pixi run build:br`，确认 `pixi run bytes:check` 通过。
2. Pages 项目 → Direct Upload：上传 `dist/`。
3. 无需配置构建命令与输出目录（产物已构建好）；绑定自定义域后即可访问。
4. 验收：首屏 `dist/index.html` 响应带 `Cross-Origin-Opener-Policy: same-origin` 与
   `Cross-Origin-Embedder-Policy: require-corp`，页面里 `crossOriginIsolated === true`。

### Pages Functions（`/mcp`）

`functions/mcp.ts` 是仓库里唯一的 Pages Function（只读 MCP 端点，见
[mcp.md](mcp.md)）。它跟着 `pixi run deploy` 一起上线：wrangler 在部署时自动拾取
仓库根目录的 `functions/` 并转译打包，**不需要单独的构建步骤**，也不新增 CI 步骤；
本地用 `pixi run dev:mcp` 起同一个入口调试。`functions/**` 在部署白名单里，
改动合入 `main` 即触发部署，部署后的冒烟会带 MCP 检查（见下文「本地复跑」）。

### 发布流程（合入只更新预发，人工审核后一次上线）

线上分两层，都是同一个 Cloudflare Pages 项目 `gg4py-gallery` 的 Direct Upload
部署（纯静态站、无后端）：

| 层 | 触发 | 地址 | 作用 |
| --- | --- | --- | --- |
| 预发 staging | 合入 `main` 且命中构建输入白名单（`.github/workflows/preview.yml`），或手动 `workflow_dispatch` | `https://staging.gg4py-gallery.pages.dev` | Agent 批次合入后的统一审核入口，**不是生产** |
| 生产 production | **只由人触发**（`.github/workflows/deploy.yml`：Actions → Deploy → Run workflow，或推 `release-*` tag） | `https://gg4py.link`、`https://gg4py-gallery.pages.dev` | 读者实际访问的线上 |

改造前 `deploy.yml` 是「push `main` 命中白名单即发生产」：每合入一个图形，线上
就跟着变，人还没逐个核对的图会直接暴露给读者。现在 push `main` 只更新预发，
生产发布必须由人显式触发一次（一次操作）。

#### 审核入口（在哪审、审什么）

1. 批次 PR 都合入 `main` 后，等 Preview workflow 变绿，打开
   `https://staging.gg4py-gallery.pages.dev`（Cloudflare Pages 的分支别名，始终
   指向 `staging` 分支最新一次部署；预览部署会自动带 `noindex`，不进搜索）。
2. 核对本批次：新增图形的卡片数 / 族 / 缩略图 / 详情页 / 编辑器「运行」，以及
   预发冒烟结果（响应头 COOP/COEP/nosniff + MCP 6 个只读工具）。Preview 与生产
   跑同一份 `pixi run bytes:check` 预算闸门，超预算在预发阶段就会卡住。
3. 审核通过 → 走下面「上线（一次操作）」发布 `main` 当前提交（或指定的发布 tag）。
4. 审核不通过 → 生产不用动，直接在 `main` 上修复或 revert 对应 PR，预发随下一次
   合入更新。

审核期间 `https://gg4py.link` 与生产别名 `gg4py-gallery.pages.dev` 保持上一个
已发布版本，不会随 merge 变化。

#### 上线（一次操作，两种等价入口）

两种方式都构建 `main` 历史里的指定提交、过四道闸（`sync:gg4py` → `build` +
`build:br` → `bytes:check` → `deploy`），部署后对 `gg4py.link` 与
`gg4py-gallery.pages.dev` 各跑响应头 + MCP 冒烟：

1. **GitHub 按钮**：Actions → **Deploy** → **Run workflow**
   - `ref` 默认 `main`（要发布的提交；回滚时填上一个发布 tag / 旧 commit）；
   - `note` 填本次审核范围（批次 / issue / PR 列表），会写进运行摘要留档；
   - 点 Run workflow —— 一次操作。
2. **打 tag（一个命令）**：release tag 必须指向 `main` 历史里的提交，推上去即触发
   同一套流程：
   ```bash
   git tag release-2026-12-30-batch04 <main-commit>
   git push origin release-2026-12-30-batch04
   ```
   workflow 里有一道校验：发布目标必须是 `origin/main` 的祖先，不在 `main`
   历史里直接停在构建前（防止误发分支）。

两条路都记 GitHub deployment（`environment: production`，URL `https://gg4py.link`）。
若想再加一道双人复核，可在仓库 Settings → Environments → `production` 配
Required reviewers：手动触发的发布还需人再点一次批准；不配也不影响「只能人手
触发」这一层。

本地应急发布仍可 `export CLOUDFLARE_API_TOKEN=… CLOUDFLARE_ACCOUNT_ID=…` 后跑
`pixi run build && pixi run build:br && pixi run bytes:check && pixi run deploy`：
它直接写生产（`--branch=main`），绕过 GitHub 审核流，只在 Actions 不可用时应急。

#### 回滚

MCP 与站点都无状态，回滚不需要清任何数据；回滚站点产物即回滚整个线上（含
`functions/mcp.ts`）。两种方式按场景选：

1. **瞬时回滚（Cloudflare 控制台）**：Workers & Pages → `gg4py-gallery` →
   Deployments → 找到上一个 production deployment（按部署时间 / commit 识别）→
   `Rollback to this deployment`，生产立即切回该次部署。
   - 只有**生产部署**（`--branch=main` 产生的）能作为回滚目标；预发
     （`staging` 分支）与预览部署不是合法回滚目标。
   - Cloudflare 保留最近 100 个部署与 30 天内的部署，更老的会被清理、不能再回滚
     ——重要批次请打 `release-*` tag 留代码侧回滚点。
   - 回滚到旧部署后，仍可再回滚到更新的部署（不需要重新发布）。
2. **从仓库重建（可复现、带审核留痕）**：Actions → Deploy → Run workflow，
   `ref` 填上一个 `release-*` tag 或旧 commit SHA（必须是 `main` 历史里的提交）。
   `pixi.lock` 与 `GG4PY_REV` 都钉死，重建字节与当时一致；这会产生一条新的
   production deployment（不切换旧 deployment ID）。等价本地操作：
   `git checkout <旧 tag> && pixi run build && pixi run build:br && pixi run deploy`。

查看历史 production 部署也可本地跑（node 依赖就绪后）：
`node_modules/.bin/wrangler pages deployment list --project-name=gg4py-gallery`。

#### 哪些改动会更新预发

只有 `preview.yml` 是 push 触发的；`deploy.yml`（生产）没有任何 push 触发。
`preview.yml` 用 `paths` 白名单而不是 `paths-ignore` 黑名单。两种写法的取舍：

- 命中白名单才更新预发，所以**新增一个构建输入却忘了写进列表，后果是静默跳过
  更新**（工作流根本不创建，不会有红灯提醒）。
- 黑名单反过来：忘了 ignore 一个新目录，后果只是白跑一次 30 分钟的预览构建。

也就是说白名单并不比黑名单「更安全」，它换来的是清单可读、收口明确：构建输入
只有下面这几项，枚举得完；代价必须配一条维护纪律：**新增任何构建输入（目录或
顶层文件）时同步改 `.github/workflows/preview.yml` 的 `paths`**，漏了就手动
`workflow_dispatch` 补一次。

| 路径 | 为什么进白名单 |
| --- | --- |
| `src/**` | 构建脚本、站点 TS/CSS（esbuild 入口），以及 `build:fonts` 读的文案表 |
| `web/**` | `index.html`、`_headers`、`worker.js`、woff2 字体 |
| `functions/**` | MCP Pages Function（`functions/mcp.ts`）；wrangler 部署时转译打包，直接进线上产物（SIL-1395 起） |
| `docs/cases/**` | 图库唯一数据源：IR、缩略图、`gallery.json`、编辑器源码 |
| `docs/guides/**` | 52 族成图指南 TOML（`build:guides` 的输入 → `dist/data/guides.json`） |
| `pixi.toml` / `pixi.lock` | `GG4PY_REV` 与全部依赖；内核 pin 在 `activation.env` |
| `package.json` | codemirror / typescript / wrangler 版本 |
| `tsconfig.json` | esbuild 读的 TS 转译选项 |
| `.github/workflows/preview.yml` | 改预发流程本身，值得跑一次验证 |

以下**不会**更新预发：`README*.md`、`docs` 顶层 `*.md`（`cases/` 与 `guides/` 除外）、
`tests/**`、`.github/workflows/ci.yml`、`design/**`、`ruff.toml`、
`tsconfig.render.json`、`tsconfig.functions.json`、`.github/workflows/deploy.yml`。
它们只影响文档、门禁或生产发布流程，不改变 `dist/` 的任何字节。特别是
`design/prototype/`：它是视觉契约，站点实际加载的是 `src/site/style/` 下的移植
副本，改原型不会自动进产物。

**纯文档 / 测试类 PR 合入 `main` 后预发与生产都不会自动更新，这是有意的。** 需要
让这类改动带动一次预览（例如验证域名、缓存或响应头）时，到 Actions 页面手动
`workflow_dispatch` 跑一次 Preview；要上线生产仍走「上线（一次操作）」。

生产发布次数由人的审核节奏决定，与案例 PR 数量无关——一个批次合入 10 个案例 PR
只更新预发 10 次，生产只在你点一次发布时变一次。

#### 本地复跑

本地要复跑同一件事：

```bash
export CLOUDFLARE_API_TOKEN=...      # 权限：Account → Cloudflare Pages → Edit
export CLOUDFLARE_ACCOUNT_ID=...
pixi run deploy                       # 构建 + 预压缩 + 直传 dist/（生产 --branch=main）
pixi run deploy:preview               # 同上，但直传预发 staging（审核用）
```

首次在新账号上落地时，项目还不存在，先建一次：

```bash
pixi run deploy:init                  # 只在项目不存在时需要
```

流程里有四道闸：`sync:gg4py`（钉 `GG4PY_REV`）→ `build` + `build:br` →
`bytes:check`（超预算就停在发布前）→ `deploy`。部署后有两段冒烟，都在
`gg4py.link` 与 `gg4py-gallery.pages.dev` 上各跑一遍（预发 workflow 在
`staging.gg4py-gallery.pages.dev` 上跑同一组）：

1. **响应头**：COOP / COEP / nosniff 三个头各验一遍，缺任何一个直接失败。
2. **MCP**（SIL-1395 起）：POST `/mcp` 的 `server/discover` 与 `tools/list`，
   确认端点可达、恰好 6 个只读工具；再确认 `GET /mcp` 返回 405 + `Allow: POST`。
   端点契约本身（结构化错误、Origin 三态、版本一致性）由本地门禁
   `pixi run test:mcp` 覆盖，见 [mcp.md](mcp.md)。

注意这道冒烟把**域名**也算进了门禁：`gg4py.link` 解析出问题时 Deploy 会变红，
但站点本身没坏。看到冒烟步骤失败先看是哪个地址——两个地址都失败才是部署问题。

缓存分 3 个 `actions/cache` 步骤，覆盖 `.cache/` 下 4 个子目录（`gg4py`、
`pyodide-npm` + `pyodide-wheels`、`brotli`），外加 `setup-pixi` 自己的环境缓存。

为什么不用 Pages 的 Git 集成：构建需要 pixi（近 900 MB 的环境、内核克隆、Pyodide
轮子与 brotli 预压缩），Pages 构建镜像没有 pixi，构建缓存也只认 npm/yarn/pnpm/bun
的目录，不缓存 `.cache/pyodide-*` 与 `.cache/brotli`；另外 Git 集成与 Direct Upload
双向不可逆。走 Actions 则四个缓存目录都能上 `actions/cache`。

### 自定义域

项目先落在 `gg4py-gallery.pages.dev`，验收通过后再在 Pages 项目里
Add custom domain 填 `gg4py.link`——Cloudflare 会自动写 DNS 记录并签证书，
这条记录由 Pages 管理，不需要手工加。`gg4py.link` 是 apex 域，在 Cloudflare
自己的 DNS 上走 CNAME flattening，不必改成 A 记录。

面板上写着「需要长达 48 小时」，那是 Cloudflare 给的最坏估计。2026-12-07 实测
从点下 Add custom domain 到域名返回 200 是**分钟级**：页面添加时 Cloudflare
就自动签发并托管证书，剩下的只是 DNS 传播。中间会短暂出现 `HTTP 522`
（边缘连不上源站），是初始化中的正常状态，不是配置错误。

证书由 Cloudflare 自动签发且会轮换，**不要在文档里写死 CA**：同一天先后观测到
Let's Encrypt 与 Google Trust Services 两张不同 CA 的证书。要核验只看
`openssl s_client -connect gg4py.link:443 -servername gg4py.link` 能否拿到
与域名匹配的证书、以及 `notAfter` 是否在未来。

域名生效后复跑的验收清单：

```bash
B=https://gg4py.link
curl -sSI "$B/" | grep -i -E 'cross-origin|cache-control'
curl -s -o /dev/null -w '%{http_code}\n' "$B/"
curl -sSI "$B/assets/app.js.br" | grep -i cache-control   # 只应有一个 max-age=604800
```

`gg4py.link` 上测得与 `pages.dev` 一致：COOP/COEP/CORP/nosniff 齐全、
`/` 为 `max-age=0, must-revalidate`、`/assets/*` 为 604800、`/data/ir/*` 为 3600、
所有 `.br` 只有一个 `max-age=604800`（detach 生效）。

浏览器实测（Playwright Chromium，`https://gg4py.link/`）：`crossOriginIsolated`
为 `true`、`SharedArrayBuffer` 可用、页面共 79 张卡片（1280×800 视口滚到卡片区
时可见 6 张、完整可见 3 张，其余随滚动按需渲染）、控制台 0 条错误；详情页
点「编辑」→「运行」返回「运行完成 · 83 ms · IR 5754 B」，图正常重绘。

`*.pages.dev` 不能删除——它是项目自带的入口，跟着项目走，不是一条可移除的绑定。
官方给的做法只有三条：挂 Cloudflare Access（挡掉公开访问）、用账号级 Bulk Redirect
把它 301 到 `gg4py.link`、或迁移到 Workers。

本项目：**保留它当回滚入口，但把它从搜索里摘掉**。`deploy.yml` 每次部署后在
`gg4py.link` 与 `*.pages.dev` 上各验一遍响应头，所以它是故障时判断「站点坏了还是
域名坏了」的对照物。同时 `web/_headers` 里有一条绝对 URL 规则：

```
https://gg4py-gallery.pages.dev/*
  X-Robots-Tag: noindex
```

注意这是**必须显式加的**：Cloudflare 只给预览部署自动加 `noindex`，生产别名的
`*.pages.dev` 没有（2026-12-07 实测两个域名都没有该头）。绝对 URL 规则按官方语法
只匹配该子域，不影响自定义域。

务必区分两件事：**不要**在 Pages 项目的 Custom domains 里对 `gg4py.link` 点
Remove domain——那会让站点退回只有 `pages.dev` 可访问。

## 其他静态托管

把 `dist/` 原样发布即可。GitHub Pages 不能设响应头，站点会自动走 terminate 兜底；
预压缩与 COOP/COEP 只在支持 `_headers` / `brotli_static` 的托管上生效。

## 自托管冒烟

预压缩只在自托管（或本地 `serve.py`）路径下生效，用 GET 验证，不要用 `curl -I`：

```bash
pixi run dev   # 启动后看打印的端口
```

```bash
PORT=<pixi run dev 打印的端口>
curl -s -o /dev/null -D - -H 'Accept-Encoding: br' \
  "http://127.0.0.1:$PORT/assets/app.js"
```

应看到 `Content-Encoding: br` 与 `Vary: Accept-Encoding`；同一请求用 `-I` 会回未压缩
响应，因为 `serve.py` 只实现 `do_GET`，HEAD 的结果不能用来判断预压缩是否生效。

`pixi run dev --no-isolation` 可以关掉隔离头，用来验证「静态托管不能改响应头时靠
terminate 恢复」的退化路径。

## 账号与域名

仓库只提供 `dist/` 产物与 `_headers` 配置；Cloudflare 账号、API Token 与域名绑定
不在代码仓库范围内。

- 生产域名：`gg4py.link`（在 Cloudflare 注册，DNS 由 Cloudflare 托管）。
- 项目名固定为 `gg4py-gallery`，先得到 `gg4py-gallery.pages.dev`，再绑自定义域。
- 预发与生产发布（GitHub Actions）共用两个 GitHub Secret：`CLOUDFLARE_API_TOKEN`（权限
  **Account → Cloudflare Pages → Edit**，不要用 Global API Key）与
  `CLOUDFLARE_ACCOUNT_ID`。
