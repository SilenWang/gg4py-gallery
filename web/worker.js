// SIL-1079 · Pyodide worker：把 gg4py 内核装进 wasm，按 `ggcore.script.run_script`
// 跑编辑器里的任意源码，只回两样东西：IR 字节（transferable）与一份元数据。
//
// 从内核 `web/runtime/worker.js` 移植，只保留站点需要的两条路径：
//
//   boot        —— loadPyodide + 下载/解包 gg4py.tar（.pyc 预编译）；numpy / contourpy
//                  一个都不在 boot 里，第一次真的要出图时才 `loadPackage`。
//   run-source  —— 跑一段用户源码，走 `ggcore.script.run_script`（与桌面端同一个
//                  函数，IR 才能逐字节一致），stdout / stderr 逐行回推，错误回一份
//                  只有用户栈帧的 traceback。
//
// 超时不在这里判：页面侧 watchdog 负责 `terminate()` 与重建（技术方案 §10.2）。
// `crossOriginIsolated` 时页面会把一个 SharedArrayBuffer 发过来，这里交给
// `pyodide.setInterruptBuffer`，普通死循环由 SIGINT（2）打断；没有隔离头时页面
// 只能靠 terminate，worker 侧不假设任何一方。
//
// 运行时的资产全部同源（`../runtime/`）；页面从不碰 CDN。

import { loadPyodide } from "../runtime/pyodide/pyodide.mjs";

const now = () => performance.now();
const RUNTIME = new URL("../runtime/", self.location.href).href;
const PYODIDE_DIR = `${RUNTIME}pyodide/`;
const ARCHIVE_URL = `${RUNTIME}gg4py.tar`;

let pyodide = null;
let booting = null;
let booted = false;
let busy = false;
let interruptBuffer = null;
let coreInfo = null;
const loaded = new Set();

function post(message, transfer) {
  if (transfer) self.postMessage(message, transfer);
  else self.postMessage(message);
}

function stage(name, detail = "") {
  post({ type: "stage", stage: name, detail, at: now() });
}

/** 读一份响应体，边读边把字节数报给页面（gg4py.tar 用）。 */
async function fetchWithProgress(url, label) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${label}: HTTP ${response.status}`);
  const total = Number(response.headers.get("content-length")) || 0;
  if (response.body === null) return new Uint8Array(await response.arrayBuffer());
  const reader = response.body.getReader();
  const chunks = [];
  let received = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    received += value.byteLength;
    post({ type: "fetch-progress", file: label, loaded: received, total });
  }
  const bytes = new Uint8Array(received);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return bytes;
}

const PY_CORE = `
import json, sys
sys.path.insert(0, "/app/src")
import ggcore
from ggcore import ir
GG_CORE = json.dumps({
    "ggcore": getattr(ggcore, "__version__", "unknown"),
    "ir_version": ir.IR_VERSION_STR,
    "cbor": ir.CBOR_BACKEND,
    "python": "%d.%d.%d" % sys.version_info[:3],
})
`;

const PY_NEEDS = `
import json
from ggcore.script import detect_needs
GG_NEEDS = json.dumps(detect_needs(GG_SOURCE))
`;

const PY_RUN = `
import ast, json
from ggcore.script import ScriptError, run_script

_error = None
_result = None
try:
    _result = run_script(GG_SOURCE, filename=GG_PATH)
except ScriptError as exc:
    _error = exc.as_dict()
except BaseException as exc:
    import traceback
    _error = {
        "message": "%s: %s" % (type(exc).__name__, exc),
        "traceback": traceback.format_exc(),
    }
GG_ERROR = json.dumps(_error)
GG_META = json.dumps(_result.meta if _result is not None else {})
GG_IR = _result.ir_bytes if _result is not None else b""
`;

async function boot() {
  if (booted) {
    post({ type: "ready", info: { pyodide: pyodide.version }, reused: true });
    return;
  }
  if (booting !== null) return booting;
  booting = (async () => {
    const started = now();
    stage("runtime", "pyodide runtime");

    // tar 与 wasm / stdlib 并行下载：两者互不依赖，串起来会多等一个 RTT。
    const archivePromise = fetchWithProgress(ARCHIVE_URL, "gg4py.tar");
    pyodide = await loadPyodide({ indexURL: PYODIDE_DIR });
    const runtimeMs = now() - started;
    stage("runtime-ready", `pyodide ${pyodide.version}`);

    // 编辑器要看到用户 print() 的东西：stdout / stderr 逐行回推。
    pyodide.setStdout({ batched: (text) => post({ type: "stdout", text }) });
    pyodide.setStderr({ batched: (text) => post({ type: "stderr", text }) });

    // 有 SharedArrayBuffer 时才安装中断通道；页面写 2（SIGINT）即可打断普通死循环。
    if (interruptBuffer !== null) {
      pyodide.setInterruptBuffer(new Int32Array(interruptBuffer));
      stage("interrupt", "setInterruptBuffer");
    }

    const archive = await archivePromise;
    stage("archive", "gg4py.tar");
    const unpackStart = now();
    pyodide.unpackArchive(archive, "tar", { extractDir: "/app" });
    // `ggio.datasets` 的相对 url（如 `datasets/diamonds-243996d7.csv`）按同源
    // 运行时根解析：被排除出首屏 tar 的大数据集由 `build:runtime` 落到
    // `dist/runtime/datasets/`，浏览器按需 `pyxhr` 拉取（SIL-1356）。
    pyodide.globals.set("GG_DATASETS_BASE_URL", RUNTIME);
    pyodide.runPython(
      'import os; os.chdir("/app"); os.environ["GGIO_DATASETS_BASE_URL"] = GG_DATASETS_BASE_URL',
    );
    const archiveMs = now() - unpackStart;

    booted = true;
    // **不在 boot 里 import ggcore**：ggcore 自己 import numpy，而 numpy 是懒加载的
    //（技术方案 §10.5）。内核的信息在第一次 run 时 `ensureCore()` 再读。
    post({
      type: "ready",
      info: { pyodide: pyodide.version },
      timings: {
        boot_ms: now() - started,
        runtime_ms: runtimeMs,
        archive_ms: archiveMs,
        archive_bytes: archive.byteLength,
      },
    });
  })();
  try {
    await booting;
  } finally {
    booting = null;
  }
}

async function ensureCore() {
  if (coreInfo !== null) return coreInfo;
  pyodide.runPython(PY_CORE);
  coreInfo = JSON.parse(pyodide.globals.get("GG_CORE"));
  stage("ggcore", `ggcore ${coreInfo.ggcore} · ${coreInfo.cbor}`);
  return coreInfo;
}

async function loadPackages(needs) {
  const missing = [...new Set(needs.map(String))].filter((name) => !loaded.has(name));
  if (missing.length === 0) return 0;
  const started = now();
  post({ type: "packages", packages: missing, at: now() });
  stage("packages", missing.join(" + "));
  await pyodide.loadPackage(missing);
  for (const name of missing) loaded.add(name);
  const elapsed = now() - started;
  post({ type: "packages-loaded", packages: [...loaded], ms: elapsed });
  return elapsed;
}

async function runSource({ id, code, filename }) {
  if (busy) {
    post({ type: "run-error", id, error: { message: "上一次运行还没有结束。", traceback: "" } });
    return;
  }
  busy = true;
  try {
    await boot();
    const started = now();
    pyodide.globals.set("GG_SOURCE", code);
    pyodide.globals.set("GG_PATH", filename || "/app/editor_script.py");

    // numpy 一定先装（ggcore 自己 import 它，不装连 detect_needs 都 import 不了），
    // 其余按静态扫描 + 显式 needs 补。
    const numpyMs = await loadPackages(["numpy"]);
    await ensureCore();
    pyodide.runPython(PY_NEEDS);
    const needs = JSON.parse(pyodide.globals.get("GG_NEEDS"));
    const extraMs = await loadPackages(["numpy", ...needs]);

    stage("run", "editor");
    const runStart = now();
    pyodide.runPython(PY_RUN);
    const runMs = now() - runStart;
    const error = JSON.parse(pyodide.globals.get("GG_ERROR"));

    if (error !== null) {
      post({
        type: "run-error",
        id,
        error,
        meta: { run_ms: runMs, needs, packages_ms: numpyMs + extraMs },
      });
      return;
    }

    const meta = JSON.parse(pyodide.globals.get("GG_META"));
    const proxy = pyodide.globals.get("GG_IR");
    const bytes = proxy instanceof Uint8Array ? proxy : proxy.toJs();
    if (typeof proxy.destroy === "function") proxy.destroy();
    const payload = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
    post(
      {
        type: "run-ok",
        id,
        ir: payload,
        meta: {
          ...meta,
          needs,
          run_ms: runMs,
          packages_ms: numpyMs + extraMs,
          worker_total_ms: now() - started,
          pyodide: pyodide.version,
        },
      },
      [payload],
    );
  } catch (error) {
    post({
      type: "run-error",
      id,
      error: {
        message: String((error && error.message) || error),
        traceback: typeof error === "object" && error !== null ? String(error.stack || "") : "",
      },
    });
  } finally {
    busy = false;
  }
}

self.onmessage = async (event) => {
  const message = event.data || {};
  try {
    if (message.type === "interrupt-buffer") {
      // 页面在 boot 之前发过来；loadPyodide 之后才 install（Pyodide 的要求）。
      interruptBuffer = message.buffer;
      if (pyodide !== null && !booted) {
        pyodide.setInterruptBuffer(new Int32Array(interruptBuffer));
      } else if (pyodide !== null) {
        pyodide.setInterruptBuffer(new Int32Array(interruptBuffer));
      }
      post({ type: "interrupt-ready" });
      return;
    }
    if (message.type === "boot") {
      await boot();
      return;
    }
    if (message.type === "run-source") {
      await runSource(message);
      return;
    }
    throw new Error(`unknown message: ${message.type}`);
  } catch (error) {
    post({
      type: "fatal",
      stage: message.type,
      message: String((error && error.message) || error),
      traceback: typeof error === "object" && error !== null ? String(error.stack || "") : "",
    });
  }
};
