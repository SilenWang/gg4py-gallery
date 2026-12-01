/** IR → DOM SVG 的站点入口（技术方案 §9）。
 *
 * 同目录的 `ir.ts` / `render.ts` / `curves.ts` / `interact.ts` 是内核
 * `gg4py@53fe6b85` 的 `web/viewer/src/` 逐行移植（`GG4PY_REV` 钉在 pixi.toml），
 * 只改了三处：`width`/`height` 写 px（1 pt = 1 px）、根节点带上站点 CSS 的
 * `gg-svg chart-svg` 类名与 `data-size` / `data-plot-scale`、`scale` 参与线宽与
 * 字号换算。改动请先对回上游，避免两套实现分叉。
 *
 * 边界（§5）：这个模块只接收 IR 字节，不认识 Python；图库页从这里拿图，
 * 编辑器（stage 3）把 worker 产出的同一份 IR 交给它。
 *
 * 单位口径（§9）：IR 的 `Scene.size` 是 pt，渲染出的 `<svg>` 以 **1 pt = 1 px**
 * 写死 `width`/`height`（`scale` 只做整站统一倍数，默认 1），`viewBox` 保持
 * IR 坐标。容器用 CSS 等比缩放展示；同一 case 在图库占位、详情、编辑器里的
 * 内在尺寸因此始终是同一个数，不出现第二套几何。
 */

import { decodeScene } from "./ir";
import type { IrScene } from "./ir";
import { attachInteractions, type Interaction } from "./interact";
import { renderScene as renderIrScene } from "./render";
import type { RenderResult } from "./render";

export interface RenderOptions {
  /** 1 pt 对应多少 px；全站默认 1（`--plot-scale`）。 */
  scale?: number;
  /** 无障碍标签（图表的文字替代）。 */
  label?: string;
  /** 失败时回调；不传时抛给调用方。 */
  onError?: (error: Error) => void;
  /** 是否挂 hover / 图例交互；对拍与导出用 `false`。 */
  interactive?: boolean;
}

export interface RenderedScene {
  svg: SVGSVGElement;
  /** 内在宽高（px），= pt 尺寸 × scale。 */
  width: number;
  height: number;
  scene: IrScene;
  result: RenderResult;
  interaction: Interaction | null;
}

const SVG_NS = "http://www.w3.org/2000/svg";
const XLINK_NS = "http://www.w3.org/1999/xlink";

/**
 * 解码 IR 并渲染到 `host`（会先清空 `host`）。失败时调用 `onError` 并返回
 * `null`——调用方据此回退到缩略图，而不是把异常冒到 console 之外。
 */
export function renderScene(
  host: HTMLElement,
  irBytes: Uint8Array,
  options: RenderOptions = {},
): RenderedScene | null {
  const scale = options.scale ?? 1;
  try {
    const scene = decodeScene(irBytes);
    const result = renderIrScene(scene, { scale });
    const svg = result.svg;
    if (options.label) svg.setAttribute("aria-label", options.label);
    svg.setAttribute("role", "img");

    host.replaceChildren();
    if (options.interactive === false) {
      host.append(svg);
      return { svg, width: scene.size[0] * scale, height: scene.size[1] * scale, scene, result, interaction: null };
    }

    // 交互需要一个定位参照：tooltip 放在 host 里，绝对定位在图表之上。
    const tooltip = document.createElement("div");
    tooltip.className = "chart-tooltip";
    tooltip.hidden = true;
    host.append(svg, tooltip);
    const interaction = attachInteractions(result, tooltip);
    return {
      svg,
      width: scene.size[0] * scale,
      height: scene.size[1] * scale,
      scene,
      result,
      interaction,
    };
  } catch (error) {
    const failure = error instanceof Error ? error : new Error(String(error));
    if (options.onError) {
      options.onError(failure);
      return null;
    }
    throw failure;
  }
}

/** 渲染成可直接交给 resvg / 下载的独立 SVG 文本（白底，脱离页面 CSS）。
 *
 * 与 `renderScene` 同一份渲染器；对拍（`tests/parity.py`）取的就是这份标记，
 * 因此测的是页面上真正跑的那条腿，而不是另一套实现。
 */
export function renderToMarkup(
  irBytes: Uint8Array,
  options: RenderOptions = {},
): { markup: string; width: number; height: number } {
  const scale = options.scale ?? 1;
  const scene = decodeScene(irBytes);
  const result = renderIrScene(scene, { scale });
  const svg = result.svg;
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.setAttribute("xmlns", SVG_NS);
  clone.setAttribute("xmlns:xlink", XLINK_NS);

  // 参考图（R svglite）自带白底；DOM SVG 依赖页面 CSS 的底色，单独光栅化时
  // 透明底会和参考图整片判红。只影响导出/对拍，不改页面里的 SVG。
  const background = document.createElementNS(SVG_NS, "rect");
  const [w, h] = scene.size;
  background.setAttribute("x", "0");
  background.setAttribute("y", "0");
  background.setAttribute("width", String(w));
  background.setAttribute("height", String(h));
  background.setAttribute("fill", "#ffffff");
  const defs = clone.querySelector("defs");
  if (defs) defs.after(background);
  else clone.prepend(background);

  return {
    markup: new XMLSerializer().serializeToString(clone),
    width: w * scale,
    height: h * scale,
  };
}

export { decodeScene, IrError } from "./ir";
export type { IrScene } from "./ir";
export type { Interaction, LegendEntry } from "./interact";
export type { RenderResult } from "./render";
