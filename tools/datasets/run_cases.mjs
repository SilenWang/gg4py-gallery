// SIL-1356 · 在 Node 的 Pyodide 里跑 `run_cases.py`，用于 gallery 迁移示例的双端
// IR 逐字节对比（与 CPython 侧共用同一个 runner，不经过浏览器就能复跑）。
//
// 浏览器编辑器走的是同一个 `ggcore.script.run_script`；这里只是把运行时换成
// `dist/runtime/` 里的 Pyodide 314 + `gg4py.tar`。大数据集（diamonds）按同源
// `datasets/` 路径走 `ggio.datasets` 的 `pyodide.http.pyxhr`：Node 没有
// XMLHttpRequest，本脚本在加载 Pyodide 前提供一个同步的最小实现（curl），
// 让 `pyxhr` 的真实调用链被走到；浏览器里由真实 XHR 承担。

import { execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const REPO = resolve(HERE, "..", "..");
const RUNTIME = join(REPO, "dist", "runtime");

function parseArgs(argv) {
  const args = { out: null, codeDir: null, baseUrl: null };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === "--out") args.out = argv[++i];
    else if (flag === "--code-dir") args.codeDir = argv[++i];
    else if (flag === "--base-url") args.baseUrl = argv[++i];
    else throw new Error(`unknown argument: ${flag}`);
  }
  if (!args.out || !args.codeDir) throw new Error("--out and --code-dir are required");
  return args;
}

/** 同步 XHR 的最小 Node 替身：浏览器里由真实 XMLHttpRequest 承担。 */
function installXMLHttpRequestPolyfill() {
  class NodeXMLHttpRequest {
    constructor() {
      this.status = 0;
      this.responseText = "";
      this._headers = {};
    }
    open(method, url, async) {
      this._method = method;
      this._url = url;
      this._async = async;
    }
    setRequestHeader(key, value) {
      this._headers[key] = value;
    }
    send() {
      const args = ["-sS", "-L", "-X", this._method || "GET", this._url];
      for (const [key, value] of Object.entries(this._headers)) {
        args.push("-H", `${key}: ${value}`);
      }
      const result = execFileSync("curl", args, { maxBuffer: 64 * 1024 * 1024 });
      this.status = 200;
      this.responseText = result.toString("utf8");
    }
    getResponseHeader() {
      return null;
    }
  }
  NodeXMLHttpRequest.new = (...args) => new NodeXMLHttpRequest(...args);
  globalThis.XMLHttpRequest = NodeXMLHttpRequest;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  installXMLHttpRequestPolyfill();

  const { loadPyodide } = await import(
    pathToFileURL(join(RUNTIME, "pyodide", "pyodide.mjs")).href
  );
  const pyodide = await loadPyodide({ indexURL: join(RUNTIME, "pyodide") + "/" });
  await pyodide.loadPackage(["numpy"]);

  const archive = readFileSync(join(RUNTIME, "gg4py.tar"));
  pyodide.unpackArchive(new Uint8Array(archive), "tar", { extractDir: "/app" });

  pyodide.FS.mkdirTree("/app/cases");
  for (const name of readdirSync(args.codeDir)) {
    if (!name.endsWith(".py")) continue;
    pyodide.FS.writeFile(
      `/app/cases/${name}`,
      readFileSync(join(args.codeDir, name)),
    );
  }
  pyodide.FS.writeFile(
    "/app/run_cases.py",
    readFileSync(join(HERE, "run_cases.py")),
    { encoding: "utf8" },
  );
  pyodide.FS.mkdirTree("/out");

  pyodide.globals.set("GG_BASE_URL", args.baseUrl ?? "");
  pyodide.runPython(`
import os, sys
sys.path.insert(0, "/app/src")
sys.path.insert(0, "/app")
if GG_BASE_URL:
    os.environ["GGIO_DATASETS_BASE_URL"] = GG_BASE_URL
import run_cases
GG_EXIT = run_cases.main(["--code-dir", "/app/cases", "--out", "/out/cases.json"])
`);

  const payload = pyodide.FS.readFile("/out/cases.json", { encoding: "utf8" });
  mkdirSync(dirname(resolve(args.out)), { recursive: true });
  writeFileSync(resolve(args.out), payload);
  const report = JSON.parse(payload);
  console.log(
    `pyodide: ${Object.keys(report.cases).length} cases, ` +
      `${Object.keys(report.failed).length} failed, ${report.total_bytes} B`,
  );
  for (const [name, message] of Object.entries(report.failed).slice(0, 3)) {
    console.error(`  ${name}: ${String(message).slice(0, 300)}`);
  }
  if (pyodide.globals.get("GG_EXIT") !== 0) process.exitCode = 1;
}

main().catch((error) => {
  console.error(`run_cases.mjs: ${error.message}`);
  process.exit(1);
});
