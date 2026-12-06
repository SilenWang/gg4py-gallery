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
/*.br                  Content-Type: application/octet-stream
                       Content-Disposition: attachment
                       Cache-Control: public, max-age=604800
```

为什么这样配：

- **COOP/COEP**：Pyodide 的 SharedArrayBuffer 中断要求 `crossOriginIsolated`。缺这两个
  头时站点自动退化为 `worker.terminate()` 恢复（8 s watchdog），功能不缺失。
- **缓存不设 `immutable`**：产物文件名没有内容哈希，换内核 commit 时同名文件内容会变；
  用 0 / 604800 秒 + ETag/304。
- **Content-Encoding**：Cloudflare 在边缘重新压缩，**不读** `.br` 旁路文件；
  `/*.br` 规则把它按二进制附件下发，避免压缩字节被当正文。自托管时（nginx
  `brotli_static on;` / Caddy `precompressed br` / 本仓库 `serve.py`）直接回放这些
  `.br`，这就是 `bytes:check` 换算字节的口径。

### `bytes:check` 的口径不等于 Cloudflare 线上的传输量

`bytes:check` 量的是**本地 `.br`（brotli q11）**的线，编辑器 boot 6,743,991 B /
预算 7,340,032 B。Cloudflare 上实际下发的字节是另一回事：

- 免费计划默认用 **zstd**（Pro/Business 才是 Brotli），且边缘只压 content-type
  白名单里的类型。`gg4py.tar` 的 `application/x-tar` 与 `python_stdlib.zip` 的
  `application/zip` **都不在白名单**，会按原样下发。
- 按本仓 8 个 boot 文件实测组合：tar/zip 原样 + 其余 zstd L3 是 **10,557,359 B**，
  zstd L19 是 **9,797,439 B**——即在 `pages.dev` 上 boot 预期落在 **9.8–10.6 MB**，
  比 7 MB 预算多 2.3–3.1 MB。这是**按本地重算的预估，不是线上实测**。

所以门禁守的是「产物别膨胀」，不是「线上达标」。两者都要看：闸门继续卡本地 `.br`，
线上数字在首次部署后实测并记进本文件（见下节验收）。要不要按线上口径重定预算，
属于产品决定，不在部署改动的范围内。

## Cloudflare Pages

1. 本地或 CI 跑 `pixi run build && pixi run build:br`，确认 `pixi run bytes:check` 通过。
2. Pages 项目 → Direct Upload：上传 `dist/`。
3. 无需配置构建命令与输出目录（产物已构建好）；绑定自定义域后即可访问。
4. 验收：首屏 `dist/index.html` 响应带 `Cross-Origin-Opener-Policy: same-origin` 与
   `Cross-Origin-Embedder-Policy: require-corp`，页面里 `crossOriginIsolated === true`。

### 自动部署（push main 即上线）

`.github/workflows/deploy.yml` 会在每次推送到 `main` 时构建并直传 Pages，也可以
在 Actions 页面手动 `workflow_dispatch`。本地要复跑同一件事：

```bash
export CLOUDFLARE_API_TOKEN=...      # 权限：Account → Cloudflare Pages → Edit
export CLOUDFLARE_ACCOUNT_ID=...
pixi run deploy                       # 构建 + 预压缩 + 直传 dist/
```

首次在新账号上落地时，项目还不存在，先建一次：

```bash
pixi run deploy:init                  # 只在项目不存在时需要
```

流程里有四道闸：`sync:gg4py`（钉 `GG4PY_REV`）→ `build` + `build:br` →
`bytes:check`（超预算就停在发布前）→ `deploy`。部署后还会验一遍
`gg4py-gallery.pages.dev` 的三个响应头，缺任何一个直接失败。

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
- 自动部署只需要两个 GitHub Secret：`CLOUDFLARE_API_TOKEN`（权限
  **Account → Cloudflare Pages → Edit**，不要用 Global API Key）与
  `CLOUDFLARE_ACCOUNT_ID`。
