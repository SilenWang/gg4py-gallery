# 原型来源

`gg4py-frontend.zip`（SIL-908 评论附件，2026-12-01）解包后的内容，原样保留：

| 文件 | 作用 |
| --- | --- |
| `index.html` | 唯一页面：app bar / hero / 图库 / 详情弹窗 / 编辑区 |
| `assets/styles.css` | 视觉与响应式契约（4 个断点，含 reduce-motion） |
| `assets/app.js` | 图库交互、详情导航、内联编辑器、`window.GG4PY_WASM` 扩展点 |
| `assets/charts.js` | 手绘 SVG mock（生产实现要整体替换） |
| `assets/data.js` | 10 条演示数据与假数据集（生产实现换成构建期数据） |
| `assets/i18n.js` | zh/en 两份文案 |
| `DESIGN-HANDOFF.md` | 第三方交付说明 |
| `DESIGN-MANIFEST.json` | 机器可读的界面/断点/token 清单 |

**视觉契约**：生产实现以这份 HTML/CSS 为像素基线；`assets/charts.js`、`assets/data.js`
只是占位，不进入生产代码。

## 2026-12-31 双页结构增补（SIL-1460）

OpenDesign 项目 `gg4py-gallery页面`（`f6b0270c-f7c5-4e07-a741-425c60ffe856`）
2026-12-31 12:02 最终稿的 `index.html`、`guide.html`、`assets/{styles.css,i18n.js,guide.js}`
快照并入本目录：

- `index.html`：`body[data-page="gallery"]`；导航改四项（图库 / 设计理念 / 安装 / MCP）
  + CTA「开始使用」→ `guide.html#install`；移除 hero 安装块、hero 按钮组与 `#idea` 整节；
  页脚同步四项导航 + GitHub。
- `guide.html` + `assets/guide.js`：新增指南页（设计理念 4 条原则 / 安装 pip·pixi·conda /
  MCP 服务），保留原型自带的 `data-od-id` 标注与 CDN 字体（仅原型壳层用，生产
  `web/guide.html` 已剥离并经 `build_site.py` 改写为自托管资产）。
- `assets/styles.css`：只增 guide 专属块及 1024 / 720 断点下对应规则，SIL-1186
  的换一张 / 更多面板 / 详情全屏 / 标签 pill 等增补保持不动。
- `assets/i18n.js`：补 `guide.*` / `install.*` / `mcp.*` / `nav.{mcp,main,footer}` /
  `meta.guide*` / `principle.4.*` 等键；`guide.toc.2.desc` 按最终安装页签修正为
  zh「pip 作为库，pixi / conda 频道安装」/ en `pip as a library, pixi and conda channels`。
- `assets/app.js`：移除已不存在元素 `#copy-install` / `#install-code` 的复制绑定。

## 2026-12-31 顶栏 CTA 移除（SIL-1461）

OpenDesign 项目 `gg4py-gallery页面` 2026-12-31 13:17 更新稿（run
`44dd4ef9-b922-4250-8a39-dd5bb7c0eb11`）：`index.html` / `guide.html` 的顶栏
`.app-actions` 移除 `.app-cta`「开始使用」链接（只保留语言切换），`assets/i18n.js`
删除 `nav.cta` 的中英文文案；其余文件与 SIL-1460 相同。`guide.toc.2.desc` 保持
SIL-1460 的修正文案，不回退。
