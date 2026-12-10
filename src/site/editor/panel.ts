/** 详情弹窗里的编辑器面板：CodeMirror（按需加载）+ 运行按钮 + 错误面 + 输出。
 *
 * 状态机（技术方案 §4.3 / §10.2）：idle → booting → running → ok / error / timeout。
 * 任何状态都有退路：
 *
 *   - booting 超时（60 s）→ 终止并重建；
 *   - running 超时：有 SharedArrayBuffer 先 SIGINT（1 s），否则 8 s watchdog；
 *     仍无响应 → `terminate()` + 重建，页面保留上一张图；
 *   - 运行失败 → 保留上一张图，显示 message + 用户行号 + 可折叠 traceback。
 *
 * CodeMirror 是独立 bundle（`dist/assets/editor.js`），只在第一次进编辑态时
 * `import()`；加载失败时退回 Stage 1 的 textarea（渐进增强，不白屏）。
 */

import { assetUrl } from "../asset";
import { t } from "../i18n";
import type { RunFailure, RunSuccess, RunState } from "./runtime";
import { runtime } from "./runtime";

const EDITOR_MODULE = assetUrl("./editor.js");

interface EditorModule {
  mount: (
    parent: HTMLElement,
    options: { doc: string; onChange: (text: string) => void; onRun: () => void },
  ) => {
    getValue: () => string;
    setValue: (text: string) => void;
    focus: () => void;
    destroy: () => void;
  };
}

export interface EditorPanelOptions {
  currentId: () => string | null;
  getCode: () => string;
  onRunSuccess: (result: RunSuccess) => void;
  onEditChange: (text: string) => void;
}

type StatusKind = "" | "ok" | "error";

export class EditorPanel {
  private readonly host = document.getElementById("d-cm") as HTMLElement;
  private readonly fallback = document.getElementById("d-code-input") as HTMLTextAreaElement;
  private readonly highlight = document.getElementById("d-highlight") as HTMLElement;
  private readonly runButton = document.getElementById("d-run") as HTMLButtonElement;
  private readonly output = document.getElementById("d-run-output") as HTMLElement;
  private readonly errorBox = document.getElementById("d-run-error") as HTMLElement;
  private readonly errorMessage = document.getElementById("d-run-message") as HTMLElement;
  private readonly errorLine = document.getElementById("d-run-line") as HTMLElement;
  private readonly errorTrace = document.getElementById("d-run-trace") as HTMLElement;
  private readonly stream = document.getElementById("d-run-stream") as HTMLDetailsElement;
  private readonly streamLabel = document.getElementById("d-run-stream-label") as HTMLElement;
  private readonly streamText = document.getElementById("d-run-text") as HTMLElement;
  private readonly status = document.getElementById("d-code-status") as HTMLElement;

  private editor: {
    getValue: () => string;
    setValue: (text: string) => void;
    focus: () => void;
    destroy: () => void;
  } | null = null;
  private loadToken = 0;
  private editing = false;
  private currentText = "";
  private unsubscribe: (() => void) | null = null;

  constructor(private readonly options: EditorPanelOptions) {
    this.runButton.addEventListener("click", () => void this.run());
    this.unsubscribe = runtime.subscribe({
      onState: (state, detail) => this.renderState(state, detail),
      onStage: (stage, detail) => this.renderStage(stage, detail),
      onProgress: (loaded, total) => this.renderProgress(loaded, total),
      onOutput: (kind, text) => this.appendOutput(kind, text),
    });
  }

  get isEditing(): boolean {
    return this.editing;
  }

  /** 进入编辑态：显示 CodeMirror（异步挂载），失败时退回 textarea。 */
  async enter(code: string): Promise<void> {
    this.editing = true;
    this.currentText = code;
    const token = ++this.loadToken;
    this.host.hidden = false;
    this.host.innerHTML = "";
    this.fallback.hidden = true;
    this.highlight.parentElement?.setAttribute("hidden", "");
    this.fallback.value = code;
    try {
      const mod = (await import(/* @vite-ignore */ EDITOR_MODULE)) as EditorModule;
      if (token !== this.loadToken || !this.editing) return;
      this.editor = mod.mount(this.host, {
        doc: code,
        onChange: (text) => {
          this.currentText = text;
          this.fallback.value = text;
          this.options.onEditChange(text);
        },
        onRun: () => void this.run(),
      });
    } catch (error) {
      console.warn("CodeMirror 加载失败，退回 textarea", error);
      if (token !== this.loadToken || !this.editing) return;
      this.host.hidden = true;
      this.fallback.hidden = false;
      this.fallback.focus();
    }
  }

  /** 退出编辑态：隐藏编辑器并销毁 CodeMirror（下次进入重建，避免残留选区）。 */
  leave(): void {
    this.editing = false;
    this.loadToken += 1;
    this.editor?.destroy();
    this.editor = null;
    this.host.hidden = true;
    this.host.innerHTML = "";
    this.fallback.hidden = true;
    this.highlight.parentElement?.removeAttribute("hidden");
  }

  value(): string {
    return this.editor?.getValue() ?? (this.host.hidden ? this.currentText : this.fallback.value);
  }

  setValue(code: string): void {
    this.currentText = code;
    this.fallback.value = code;
    this.editor?.setValue(code);
  }

  focus(): void {
    if (this.editor) this.editor.focus();
    else this.fallback.focus();
  }

  /** 运行当前代码（查看态运行最近保存的版本，编辑态运行编辑器里的内容）。 */
  async run(): Promise<void> {
    const code = this.options.getCode();
    if (!code.trim()) {
      this.showFailure({ kind: "error", message: t("code.err.empty"), elapsedMs: 0 });
      return;
    }
    this.clearOutput();
    this.errorBox.hidden = true;
    const id = this.options.currentId() ?? "editor";
    try {
      const result = await runtime.run(code, `/app/${id}.py`);
      this.options.onRunSuccess(result);
      this.renderSuccess(result);
    } catch (failure) {
      this.showFailure(failure as RunFailure);
    }
  }

  reset(): void {
    this.clearOutput();
    this.errorBox.hidden = true;
    this.setStatus(null);
  }

  private renderSuccess(result: RunSuccess): void {
    this.setStatus(
      t("code.status.ok", {
        ms: Math.round(result.runMs),
        bytes: result.bytes,
      }),
      "ok",
    );
    const hasOutput = result.stdout.length > 0 || result.stderr.length > 0;
    this.stream.hidden = !hasOutput;
    if (hasOutput) {
      this.streamLabel.textContent = result.truncated
        ? t("code.outputTruncated")
        : t("code.output");
      this.streamText.textContent = `${result.stdout}${result.stderr}`;
      this.stream.open = true;
    }
  }

  private showFailure(failure: RunFailure): void {
    this.errorBox.hidden = false;
    this.output.hidden = false;
    this.errorMessage.textContent = failure.message;
    this.errorLine.textContent =
      typeof failure.line === "number" && failure.line > 0
        ? t("code.errorLine", { line: failure.line })
        : "";
    const trace = failure.traceback ?? "";
    this.errorTrace.textContent = trace;
    this.errorTrace.parentElement!.hidden = trace.trim() === "" || trace.trim() === failure.message;
    const key =
      failure.kind === "timeout" ? "code.status.timeout" : failure.kind === "fatal" ? "code.status.fatal" : "code.status.failed";
    this.setStatus(t(key), "error");
  }

  private renderState(state: RunState, detail?: string): void {
    if (state === "booting") {
      this.runButton.disabled = true;
      this.runButton.textContent = t("code.runBooting");
      this.setStatus(detail ? `${t("code.status.booting")} · ${detail}` : t("code.status.booting"));
    } else if (state === "running") {
      this.runButton.disabled = true;
      this.runButton.textContent = t("code.runRunning");
      this.setStatus(t("code.status.running"));
    } else {
      this.runButton.disabled = false;
      this.runButton.textContent = t("code.run");
    }
  }

  private renderStage(stage: string, detail: string): void {
    if (runtime.currentState !== "booting") return;
    const label = stage === "interrupt" ? t("code.stage.interrupt") : t(`code.stage.${stage}`);
    const text = label.startsWith("code.stage.") ? stage : label;
    this.setStatus(detail ? `${text} · ${detail}` : text);
  }

  private renderProgress(loaded: number, total: number): void {
    if (runtime.currentState !== "booting") return;
    const mb = (value: number) => (value / (1024 * 1024)).toFixed(1);
    const percent = total > 0 ? ` ${Math.round((loaded / total) * 100)}%` : "";
    this.setStatus(`${t("code.status.booting")} · ${mb(loaded)}${total > 0 ? ` / ${mb(total)}` : ""} MB${percent}`);
  }

  private appendOutput(kind: "stdout" | "stderr", text: string): void {
    if (runtime.currentState !== "running") return;
    this.output.hidden = false;
    this.stream.hidden = false;
    this.streamLabel.textContent = kind === "stderr" ? t("code.stderr") : t("code.output");
    this.streamText.textContent = (this.streamText.textContent ?? "") + text;
  }

  private clearOutput(): void {
    this.output.hidden = true;
    this.stream.hidden = true;
    this.streamText.textContent = "";
  }

  private setStatus(key: string | null, kind: StatusKind = ""): void {
    if (key === null) {
      this.status.hidden = true;
      this.status.textContent = "";
      this.status.className = "code-status";
      return;
    }
    this.status.hidden = false;
    this.status.textContent = key;
    this.status.className =
      "code-status" + (kind === "ok" ? " is-ok" : kind === "error" ? " is-error" : "");
  }

  destroy(): void {
    this.unsubscribe?.();
    this.unsubscribe = null;
    this.editor?.destroy();
    this.editor = null;
  }
}
