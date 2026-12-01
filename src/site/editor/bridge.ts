/** `window.GG4PY_WASM.render(...)` 适配层（技术方案 §10.4 的原型扩展点）。
 *
 * 原型用这个入口做假渲染；生产实现把它接到真实 worker：`runtime.run()` 拿回 IR
 * 字节，再由详情页（或调用方给的 `target`）用 `src/site/render` 的同一个渲染器
 * 画成 DOM SVG。返回值是 Promise；失败时 reject 一份 `RunFailure`，调用方负责
 * 回退缩略图并显示错误。
 */

import { renderScene } from "../render";
import type { RunFailure, RunSuccess } from "./runtime";
import { runtime } from "./runtime";

export interface WasmRenderOptions {
  code: string;
  exampleId?: string;
  target?: HTMLElement | string | null;
}

export interface WasmRenderResult {
  ir: Uint8Array;
  digest: string;
  bytes: number;
  nodes: number;
  ms: number;
  width: number | null;
  height: number | null;
  state: string;
}

function resolveTarget(target: WasmRenderOptions["target"]): HTMLElement | null {
  if (!target) return null;
  if (typeof target === "string") return document.querySelector<HTMLElement>(target);
  return target;
}

function plotScale(): number {
  const raw = getComputedStyle(document.documentElement).getPropertyValue("--plot-scale");
  const value = Number.parseFloat(raw);
  return Number.isFinite(value) && value > 0 ? value : 1;
}

/** 安装到 window；重复调用是幂等的（测试里 reload 后重新装）。 */
export function installWasmBridge(): void {
  window.GG4PY_WASM = {
    async render(options: WasmRenderOptions): Promise<WasmRenderResult> {
      if (!options || typeof options.code !== "string") {
        throw { kind: "fatal", message: "render() 需要 { code }", elapsedMs: 0 } as RunFailure;
      }
      const result: RunSuccess = await runtime.run(
        options.code,
        `/app/${options.exampleId ?? "editor"}.py`,
      );
      let width: number | null = null;
      let height: number | null = null;
      const target = resolveTarget(options.target);
      if (target !== null) {
        const rendered = renderScene(target, result.ir, { scale: plotScale() });
        if (rendered) {
          width = rendered.width;
          height = rendered.height;
        }
      }
      return {
        ir: result.ir,
        digest: result.digest,
        bytes: result.bytes,
        nodes: result.nodes,
        ms: result.runMs,
        width,
        height,
        state: runtime.currentState,
      };
    },
    stats() {
      return { state: runtime.currentState, isolated: runtime.isolated, metrics: runtime.metrics };
    },
    reset() {
      runtime.reset();
    },
  };
}
