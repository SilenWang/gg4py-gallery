# 渲染器

读完这一篇，你能知道一张 gg4py 图从 IR 字节到网页 SVG 的完整口径，以及像素对拍为什么可信。

## IR → DOM SVG

`src/site/render/` 是内核 `gg4py@GG4PY_REV` 的 `web/viewer/src/` 逐行移植：

- `ir.ts` 解码规范 CBOR 的 Scene；
- `render.ts` 把图元写进 DOM SVG；
- `curves.ts` 处理曲线/路径；
- `interact.ts` 提供 hover 提示与图例开关；
- `index.ts` 是对外入口。

相对内核只改了三处：根节点 `width` / `height` 写 px（全站 1 pt = 1 px）、根节点带上
站点 CSS 的类名与 `data-size` / `data-plot-scale`、`scale` 参与线宽与字号换算。其余
几何与内核一致；改这里之前先对回上游，避免两套实现分叉。

浏览器端不碰 CanvasKit / skia，也不加载 wasm 渲染器——这就是「零 wasm」的含义。
Pyodide 是执行 Python 用的，和渲染是两个阶段。

## 1 pt = 1 px

IR 的 `Scene.size` 单位是 pt。站点把 `width` / `height` 按 1:1 写成 px，容器再用 CSS
等比缩放展示。同一 case 在图库占位、详情现场渲染、编辑器结果里的内在尺寸因此始终是
同一个数；导出的 SVG / PNG 也用这个尺寸。

```ts
import { renderScene } from "./render";

renderScene(host, irBytes, {
  scale: 1,          // 1 pt = 1 px（默认）
  label: "散点图",    // 图表的无障碍文字替代
  interactive: true, // 对拍与导出传 false
});
```

## 字体

图内文本与三条 UI 字体栈指向同一份自托管字节：

```css
--font-display: Roboto, "Noto Sans CJK SC", Arial, sans-serif;
--font-body:    Roboto, "Noto Sans CJK SC", Arial, sans-serif;
--font-mono:    "Roboto Mono", "Noto Sans CJK SC", ui-monospace, Menlo, monospace;
```

- 渲染器的字族名与回退顺序来自钉住内核的 `ggcore.metrics.rules`，构建期生成
  `src/site/render/fonts.generated.ts`（不入库）。
- CJK 子集从全部案例文本与 UI 文案收集字形，生成 `unicode-range` 精确到码点的
  `@font-face`；当前实测 861 码点 / 205.3 KB（构建打印为准），预算 400 KB。
- 构建期断言每个收集到的 CJK 字符都在子集 cmap 里，缺一个就失败并列出来。
- 字体全部自托管：COOP/COEP 下第三方字体 CDN 会失效，页面因此不引用 Google Fonts。

## 缩略图与现场渲染

- `dist/data/thumb/*.svg` 只用于图库占位与列表展示，根节点宽高在构建期从 pt 改写成
  px；它不是像素断言的基准。
- 详情页一律现场渲染：先放缩略图占位，再取 `data/ir/<case>.cbor` 渲染并替换；失败时
  回退缩略图并显示原因。
- 导出：SVG 直接序列化现场渲染的 DOM SVG；PNG 用浏览器原生 canvas 位图化，不引入
  后端或额外依赖。

## 交互

- hover 命中叶子元素时显示提示：所在视口、geom 层（按 IR 图元种类推断，IR 没有层名
  字段）、节点 id 与数据行号。
- 图例 key 的视口（名字形如 `<guide>-key-<i>`）可以点击隐藏/显示对应图例组，配对靠
  页面包围盒的纵向对齐。
- 无障碍：根 SVG 是 `role="img"` 并带 `aria-label`（用案例标题）；图例 key 是
  `role="button"` + `aria-pressed`。不做缩放/平移。

## 像素对拍

`pixi run parity`（248 条全量）与 `pixi run parity:ci`（28 条固定抽样）的口径：

- 站点侧：Chromium 里跑站点渲染器，把 IR 渲染成 DOM SVG 后取回独立 SVG（白底）；
- 参考侧：`.cache/thumb-ref/<case>.svg`——构建期从 `expected.svg` 复制的**未改写**
  原件（不是 `dist/data/thumb`，那里的宽高已改成 px，拿它当基准就是自证）；
- 两侧过**同一个** resvg 光栅器后逐像素比较：单通道差 > 4/255 记为不同，最大图差
  ≤ 5%、平均差 ≤ 1% 才算通过（全局阈值，见 `tests/parity.py` 的 `MAX_DIFF` /
  `MAX_MEAN`；`meta.toml` 的 `tolerance` 是预留字段，当前没有消费点）。

`parity:ci` 是固定种子（1078）的 28 条抽样（含 8 条锚点：文字、图例、渐变、位图、
720pt 大图、分面、极坐标；锚点全部取自图库案例），`parity` 是全量（当前 248 条）。
