# gg4py-gallery

[English](README.md) | [简体中文](README.zh-CN.md)

gg4py 的图库展示站：浏览 248 张成品图，点开任意一张就能改代码、在浏览器里重新出图。

## 这个站是什么

### 1. gg4py 的图库展示站

站内收录 248 条用 gg4py 写的成品图，按 52 个图形族组织：散点、折线、条形/柱状、箱线图、
小提琴、密度、直方图、面积、平滑、和弦、桑基、网络、矩形树图等。每张卡片带中英文标题、说明、
几何对象与标签；支持标签筛选、中英文搜索和 `?case=<id>` 深链，详情页可以上一个/下一个
连续翻看，也能把当前图导出成 SVG / PNG。

图库只收本仓库 `docs/cases/` 里的 248 条成品图。内核 gg4py 自己的 532 条回归语料留在
内核仓库做像素核对，不进本站的构建产物、`gallery.json` 或首页。

### 2. 复刻自公开教学代码与示例网站的多种图形语法

这 248 条示例都有可查的出处：149 条参照 R Graph Gallery 的公开教学页面，99 条参照
SRplot（微生信）的示例页与参数表单，再逐条用 gg4py 的 ggplot2 兼容语法重写。每条示例
自带来源（`meta.toml` 的 `source`）、复刻说明和固定数据，详情页会给出「参考来源」；
页面没有公开源码的条目按示例数据与表单参数复刻，差异写在 `notes` 里。所以图库既是
成品图集合，也是一套能对照上游原图学习的图形语法样例。

### 3. 内嵌 gg4py 网页渲染引擎，改代码即时出图

站点把 gg4py 的浏览器运行时（Pyodide + `ggcore.script.run_script`）内嵌进详情页：
点「运行」才按需加载，代码在 worker 里执行，产出的 IR 交给站内的 IR → DOM SVG 渲染器
（零 wasm）画出来。图库缩略图、详情页现场渲染和编辑器运行结果共用同一份几何，全站
1 pt = 1 px。图库首屏是纯静态产物，不加载 Pyodide；编辑器是 CodeMirror 6，支持
`Mod-Enter` 运行、超时中断、错误定位、本地保存和恢复默认。

## 本地预览

```bash
pixi install   # 安装 pixi 环境（python / node / esbuild / 字体工具）
pixi run dev   # 同步内核 → 构建 → 预压缩 → 起本地静态服务
```

端口从 8000 起取第一个空闲的，看启动打印。完整步骤与任务清单见
[docs/getting-started.md](docs/getting-started.md)。

## 文档索引

| 文档 | 读者能从中得到什么 |
| --- | --- |
| [快速开始](docs/getting-started.md) | 在干净机器上把站跑起来所需的环境、命令、任务清单和常见问题 |
| [图库内容](docs/gallery-content.md) | 248 条示例的来源口径、目录结构，以及新增一条示例要改哪些文件 |
| [站点架构](docs/architecture.md) | 构建期与运行期的分工、模块边界和仓库目录 |
| [渲染器](docs/rendering.md) | IR → DOM SVG 的实现口径、1 pt = 1 px、字体、交互与像素对拍 |
| [编辑器与运行时](docs/editor-runtime.md) | 点「运行」之后的完整链路：worker 协议、超时中断、错误面、保存与导出 |
| [构建产线](docs/build-pipeline.md) | `pixi run build` 每一步的输入输出、产物形态与交付历史 |
| [测试与门禁](docs/testing.md) | 测试任务覆盖什么、CI 在 PR 与 main 上分别跑什么 |
| [传输预算](docs/performance.md) | 首屏与编辑器 boot 两条预算、`.br` 预压缩和实测数字 |
| [部署](docs/deployment.md) | 把 `dist/` 发布到静态托管的步骤、必需响应头与冒烟验收 |
| [MCP 服务](docs/mcp.md) | 只读 `/mcp` 端点：协议与入口、6 个工具、数据来源、版本一致性与回滚 |
| [技术方案（v1 定稿）](docs/technical-plan.md) | 站点形态、架构边界、验收门禁背后的设计决策 |

视觉契约是第三方 UI 原型，原样保留在 [design/prototype/](design/prototype/)
（来源与用途见该目录的 `PROVENANCE.md`）。

> 仓库采用 **pixi first**：所有依赖、脚本、构建和文档校验都在 `pixi.toml` 里声明，
> 不引入第二套包管理入口。
