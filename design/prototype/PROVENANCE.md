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
