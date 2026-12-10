/** 浏览器运行时客户端：worker 生命周期、协议、watchdog、中断与状态机。
 *
 * 页面侧只管三件事（技术方案 §10.2）：
 *
 *   1. **按需启动**：第一次运行才创建 worker、下载 Pyodide；图库首屏不加载。
 *   2. **超时兜底**：运行 8 s / boot 60 s 的 watchdog，超时 `terminate()` 并重建；
 *      重建资产走 HTTP 缓存。
 *   3. **中断增强**：`crossOriginIsolated` 时把 SharedArrayBuffer 交给 worker
 *      （`pyodide.setInterruptBuffer`），运行 1 s 写 SIGINT 打断普通死循环；
 *      没有隔离头时不假设它能用，terminate 仍是主策略。
 *
 * 这里不认识 DOM，也不认识 CodeMirror；详情弹窗的 UI 在 `panel.ts`。
 */

import { assetUrl } from "../asset";

export type RunState = "idle" | "booting" | "running" | "ok" | "error" | "timeout";

export interface RunSuccess {
  ir: Uint8Array;
  digest: string;
  bytes: number;
  nodes: number;
  runMs: number;
  workerMs: number;
  needs: string[];
  stdout: string;
  stderr: string;
  truncated: boolean;
}

export interface RunFailure {
  kind: "error" | "timeout" | "fatal";
  message: string;
  line?: number | null;
  traceback?: string;
  elapsedMs: number;
}

export interface RuntimeMetrics {
  bootMs: number | null;
  lastRunMs: number | null;
  lastRecovery: {
    path: "interrupt" | "watchdog";
    triggerMs: number;
    recoveredMs: number;
    rebuildMs?: number;
  } | null;
}

export interface RuntimeEvents {
  onState?: (state: RunState, detail?: string) => void;
  onStage?: (stage: string, detail: string) => void;
  onProgress?: (loaded: number, total: number) => void;
  onOutput?: (kind: "stdout" | "stderr", text: string) => void;
}

/** 运行 watchdog：技术方案 §10.2 的 8 s。 */
export const RUN_TIMEOUT_MS = 8000;
/** boot watchdog：技术方案 §10.2 的 60 s。 */
export const BOOT_TIMEOUT_MS = 60000;
/** 加载（boot 后的轮子下载 / 解包）上限：这一段时间不是用户代码，不能按 8 s 算。 */
export const LOAD_TIMEOUT_MS = 60000;
/** 死循环的中断时机：1 s 后写 SIGINT，给 2 s 回旋 → ≤ 3 s 恢复。 */
export const INTERRUPT_AFTER_MS = 1000;
export const INTERRUPT_GRACE_MS = 2000;
/** stdout / stderr 上限（技术方案 §10.3）。 */
export const STDOUT_MAX_LINES = 2000;
export const STDOUT_MAX_BYTES = 64 * 1024;

interface OutputBucket {
  chunks: string[];
  bytes: number;
  lines: number;
  truncated: boolean;
}

interface PendingRun {
  id: number;
  startedAt: number;
  resolve: (result: RunSuccess) => void;
  reject: (failure: RunFailure) => void;
  stdout: OutputBucket;
  stderr: OutputBucket;
  /** worker 报 `stage: "run"` 的时刻：8 s watchdog 与 1 s 中断都从这里算起。 */
  execStartedAt: number | null;
  interrupted: boolean;
  interruptAt: number | null;
  loadTimer: number | null;
  runTimer: number | null;
  interruptTimer: number | null;
  graceTimer: number | null;
}

/** 超过 2000 行 / 64 KB 就截断，并把「已截断」交给 UI（技术方案 §10.3）。 */
export function appendOutput(bucket: OutputBucket, text: string): void {
  if (bucket.truncated) return;
  const lines = text.split("\n").length;
  if (bucket.lines + lines > STDOUT_MAX_LINES || bucket.bytes + text.length > STDOUT_MAX_BYTES) {
    const room = Math.max(0, STDOUT_MAX_BYTES - bucket.bytes);
    if (room > 0) bucket.chunks.push(text.slice(0, room));
    bucket.bytes += room;
    bucket.truncated = true;
    return;
  }
  bucket.chunks.push(text);
  bucket.bytes += text.length;
  bucket.lines += lines;
}

function emptyBucket(): OutputBucket {
  return { chunks: [], bytes: 0, lines: 0, truncated: false };
}

function now(): number {
  return performance.now();
}

export class RuntimeClient {
  private worker: Worker | null = null;
  private booted = false;
  private bootPromise: Promise<void> | null = null;
  private bootTimer: number | null = null;
  private bootResolve: (() => void) | null = null;
  private bootReject: ((failure: RunFailure) => void) | null = null;
  private pending: PendingRun | null = null;
  private runId = 0;
  private state: RunState = "idle";
  private readonly listeners = new Set<RuntimeEvents>();
  private readonly interruptBuffer: SharedArrayBuffer | null =
    typeof SharedArrayBuffer !== "undefined" && window.crossOriginIsolated
      ? new SharedArrayBuffer(4)
      : null;
  private readonly interruptView: Int32Array | null =
    this.interruptBuffer === null ? null : new Int32Array(this.interruptBuffer);
  private metricsState: RuntimeMetrics = { bootMs: null, lastRunMs: null, lastRecovery: null };

  get currentState(): RunState {
    return this.state;
  }

  get metrics(): RuntimeMetrics {
    return this.metricsState;
  }

  get isolated(): boolean {
    return this.interruptView !== null;
  }

  subscribe(events: RuntimeEvents): () => void {
    this.listeners.add(events);
    return () => this.listeners.delete(events);
  }

  private emit(key: keyof RuntimeEvents, ...args: unknown[]): void {
    for (const listener of this.listeners) {
      const fn = listener[key] as ((...values: unknown[]) => void) | undefined;
      fn?.(...args);
    }
  }

  /** 跑一段源码；失败时 reject 一份 `RunFailure`（状态已同步到 UI）。 */
  async run(code: string, filename = "/app/editor_script.py"): Promise<RunSuccess> {
    if (this.pending !== null) {
      throw { kind: "fatal", message: "上一次运行还没有结束。", elapsedMs: 0 } as RunFailure;
    }
    await this.ensureBoot();
    const id = ++this.runId;
    this.setState("running");
    const startedAt = now();

    return new Promise<RunSuccess>((resolve, reject) => {
      const pending: PendingRun = {
        id,
        startedAt,
        resolve,
        reject,
        stdout: emptyBucket(),
        stderr: emptyBucket(),
        execStartedAt: null,
        interrupted: false,
        interruptAt: null,
        loadTimer: null,
        runTimer: null,
        interruptTimer: null,
        graceTimer: null,
      };
      this.pending = pending;

      // 加载阶段（numpy / contourpy 的首次下载）不算「运行」：给 60 s 上限，
      // 真正执行代码后（worker 的 `stage: "run"`）才启动 8 s watchdog 与 1 s 中断。
      pending.loadTimer = window.setTimeout(
        () => this.onWatchdog(pending, true),
        LOAD_TIMEOUT_MS,
      );

      this.worker?.postMessage({ type: "run-source", id, code, filename });
    });
  }

  /** 主动终止并重建（详情关闭、页面卸载或测试复位时用）。 */
  reset(): void {
    this.terminate();
    this.setState("idle");
  }

  private setState(state: RunState, detail?: string): void {
    if (this.state === state && detail === undefined) return;
    this.state = state;
    this.emit("onState", state, detail);
  }

  private ensureWorker(): Worker {
    if (this.worker !== null) return this.worker;
    const worker = new Worker(assetUrl("./worker.js"), { type: "module" });
    worker.onmessage = (event: MessageEvent) => this.handle(event.data ?? {});
    worker.onerror = (event) => {
      this.failAll({ kind: "fatal", message: event.message || "worker error", elapsedMs: 0 });
      this.terminate();
    };
    worker.onmessageerror = () => {
      this.failAll({ kind: "fatal", message: "worker 消息无法反序列化", elapsedMs: 0 });
    };
    this.worker = worker;
    if (this.interruptBuffer !== null) {
      worker.postMessage({ type: "interrupt-buffer", buffer: this.interruptBuffer });
    }
    return worker;
  }

  private ensureBoot(): Promise<void> {
    if (this.booted) return Promise.resolve();
    if (this.bootPromise !== null) return this.bootPromise;
    this.setState("booting");
    const worker = this.ensureWorker();
    this.bootPromise = new Promise<void>((resolve, reject) => {
      this.bootResolve = resolve;
      this.bootReject = reject;
      this.bootTimer = window.setTimeout(
        () => this.bootFailed(`启动超时（${BOOT_TIMEOUT_MS / 1000} s）`),
        BOOT_TIMEOUT_MS,
      );
      worker.postMessage({ type: "boot" });
    });
    return this.bootPromise;
  }

  private bootFailed(message: string): void {
    const reject = this.bootReject;
    this.clearBoot();
    reject?.({ kind: "fatal", message, elapsedMs: 0 });
    this.setState("error", message);
    // 重建一次：损坏的 worker 不应该让后续运行一直失败。
    this.terminate();
    this.setState("booting", "重建运行时");
    void this.ensureBoot().catch(() => {
      /* 失败已在状态机里体现；下一次运行会再试。 */
    });
  }

  private clearBoot(): void {
    if (this.bootTimer !== null) {
      window.clearTimeout(this.bootTimer);
      this.bootTimer = null;
    }
    this.bootResolve = null;
    this.bootReject = null;
    this.bootPromise = null;
  }

  private terminate(): void {
    const pending = this.pending;
    this.clearPendingTimers();
    this.worker?.terminate();
    this.worker = null;
    this.booted = false;
    this.clearBoot();
    this.pending = null;
    if (pending !== null) {
      this.setState("timeout", "运行时已被终止");
      pending.reject({
        kind: "timeout",
        message: "运行时已被终止。",
        elapsedMs: now() - pending.startedAt,
      });
    }
  }

  private clearPendingTimers(): void {
    const pending = this.pending;
    if (pending === null) return;
    for (const key of ["loadTimer", "runTimer", "interruptTimer", "graceTimer"] as const) {
      const timer = pending[key];
      if (timer !== null) window.clearTimeout(timer);
      pending[key] = null;
    }
  }

  private rejectPending(pending: PendingRun, failure: RunFailure): void {
    if (this.pending !== pending) return;
    this.clearPendingTimers();
    this.pending = null;
    this.setState(failure.kind === "timeout" ? "timeout" : "error", failure.message);
    pending.reject(failure);
  }

  private failAll(failure: RunFailure): void {
    if (this.pending !== null) this.rejectPending(this.pending, failure);
    const reject = this.bootReject;
    this.clearBoot();
    reject?.(failure);
  }

  /** `stage: "run"`：用户代码开始执行，从这里起算 watchdog 与中断。 */
  private startExecution(pending: PendingRun | null): void {
    if (pending === null || pending.execStartedAt !== null) return;
    pending.execStartedAt = now();
    if (pending.loadTimer !== null) {
      window.clearTimeout(pending.loadTimer);
      pending.loadTimer = null;
    }
    pending.runTimer = window.setTimeout(() => this.onWatchdog(pending), RUN_TIMEOUT_MS);
    if (this.interruptView !== null) {
      pending.interruptTimer = window.setTimeout(
        () => this.requestInterrupt(pending),
        INTERRUPT_AFTER_MS,
      );
    }
  }

  /** 1 s 到点：写 SIGINT（2）。生效后 Python 会抛 KeyboardInterrupt。 */
  private requestInterrupt(pending: PendingRun): void {
    if (this.pending !== pending || this.interruptView === null) return;
    pending.interrupted = true;
    pending.interruptAt = now();
    this.emit("onStage", "interrupt", "SIGINT");
    Atomics.store(this.interruptView, 0, 2);
    // interrupt 若被 C 代码吞掉（numpy 内部循环），再给 2 s 仍无回复就走 watchdog。
    pending.graceTimer = window.setTimeout(() => this.onWatchdog(pending), INTERRUPT_GRACE_MS);
    pending.interruptTimer = null;
  }

  /** 8 s（或中断后 2 s 宽限）到点：terminate + 重建。 */
  private onWatchdog(pending: PendingRun, loading = false): void {
    if (this.pending !== pending) return;
    const anchor = pending.execStartedAt ?? pending.startedAt;
    const triggerMs = now() - anchor;
    this.metricsState.lastRecovery = {
      path: pending.interrupted ? "interrupt" : "watchdog",
      triggerMs,
      recoveredMs: triggerMs,
    };
    this.rejectPending(pending, {
      kind: "timeout",
      message: loading
        ? `加载运行时超时（${LOAD_TIMEOUT_MS / 1000} s），已终止并重建。`
        : pending.interrupted
          ? "运行超时：中断没有生效，已终止并重建运行时。"
          : `运行超时（${RUN_TIMEOUT_MS / 1000} s），已终止并重建运行时。`,
      elapsedMs: triggerMs,
    });

    const rebuildStart = now();
    this.terminate();
    this.setState("booting", "重建运行时");
    void this.ensureBoot()
      .then(() => {
        const recovery = this.metricsState.lastRecovery;
        if (recovery !== null) {
          recovery.rebuildMs = now() - rebuildStart;
          recovery.recoveredMs = now() - anchor;
        }
      })
      .catch(() => {
        /* 重建失败已在状态机里体现。 */
      });
  }

  private handle(message: Record<string, unknown>): void {
    const type = message.type as string;
    if (type === "stage") {
      const stageName = String(message.stage ?? "");
      if (stageName === "run") this.startExecution(this.pending);
      this.emit("onStage", stageName, String(message.detail ?? ""));
      return;
    }
    if (type === "fetch-progress") {
      this.emit("onProgress", Number(message.loaded ?? 0), Number(message.total ?? 0));
      return;
    }
    if (type === "ready") {
      // 第二次 boot 的 `ready` 带 `reused: true`、没有 timings：保留首次的耗时。
      const timings = (message.timings ?? {}) as { boot_ms?: number };
      if (typeof timings.boot_ms === "number") this.metricsState.bootMs = timings.boot_ms;
      this.booted = true;
      const resolve = this.bootResolve;
      this.clearBoot();
      resolve?.();
      if (this.pending === null) this.setState("idle");
      return;
    }
    if (type === "packages" || type === "packages-loaded" || type === "interrupt-ready") {
      return;
    }
    if (type === "stdout" || type === "stderr") {
      const text = String(message.text ?? "");
      const pending = this.pending;
      if (pending !== null) {
        appendOutput(type === "stdout" ? pending.stdout : pending.stderr, text);
      }
      this.emit("onOutput", type, text);
      return;
    }
    if (type === "run-ok") {
      const pending = this.pending;
      if (pending === null) return;
      const meta = (message.meta ?? {}) as Record<string, unknown>;
      const elapsed = now() - pending.startedAt;
      const result: RunSuccess = {
        ir: new Uint8Array(message.ir as ArrayBuffer),
        digest: String(meta.digest ?? ""),
        bytes: Number(meta.bytes ?? 0),
        nodes: Number(meta.nodes ?? 0),
        runMs: Number(meta.run_ms ?? elapsed),
        workerMs: Number(meta.worker_total_ms ?? elapsed),
        needs: Array.isArray(meta.needs) ? (meta.needs as string[]) : [],
        stdout: pending.stdout.chunks.join(""),
        stderr: pending.stderr.chunks.join(""),
        truncated: pending.stdout.truncated || pending.stderr.truncated,
      };
      this.metricsState.lastRunMs = elapsed;
      this.clearPendingTimers();
      this.pending = null;
      this.setState("ok");
      pending.resolve(result);
      return;
    }
    if (type === "run-error") {
      const pending = this.pending;
      if (pending === null) return;
      const error = (message.error ?? {}) as {
        message?: string;
        line?: number | null;
        traceback?: string;
      };
      const elapsed = now() - pending.startedAt;
      // 中断造成的 KeyboardInterrupt 归入 timeout，不混进普通错误面。
      const interrupted = pending.interrupted || /KeyboardInterrupt/.test(error.message ?? "");
      if (interrupted) {
        const anchor = pending.execStartedAt ?? pending.startedAt;
        this.metricsState.lastRecovery = {
          path: "interrupt",
          triggerMs: pending.interruptAt === null ? elapsed : pending.interruptAt - anchor,
          recoveredMs: elapsed,
        };
      }
      this.rejectPending(pending, {
        kind: interrupted ? "timeout" : "error",
        message: interrupted ? "运行超时，已中断。" : String(error.message ?? "运行失败"),
        line: error.line ?? null,
        traceback: String(error.traceback ?? ""),
        elapsedMs: elapsed,
      });
      return;
    }
    if (type === "fatal") {
      const text = String(message.message ?? "运行时错误");
      this.failAll({
        kind: "fatal",
        message: text,
        traceback: String(message.traceback ?? ""),
        elapsedMs: 0,
      });
      this.setState("error", text);
    }
  }
}

/** 全站一个运行时客户端：详情弹窗与 `window.GG4PY_WASM` 共用。 */
export const runtime = new RuntimeClient();
