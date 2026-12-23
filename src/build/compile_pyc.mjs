// 在 **Pyodide 里**把内核 `src/{ggcore,ggio,gg4py}` 预编译成 `.pyc`（构建期，不在用户侧）。
//
// 为什么必须在 Pyodide 里编：`.pyc` 的魔法数跟 CPython 版本绑定，浏览器里跑的是
// pyodide@314.0.7 的 CPython 3.14，而构建机（pixi 环境）是 3.12——桌面编出来的
// 字节码在浏览器里会被判定为版本不对而退回源码重编，收益为零。这里用同一份运行时
// 在构建期编一次，产物进 `gg4py.tar`。
//
// 三条确定性要求（同一份源码 → 同一个字节）：
//   * `UNCHECKED_HASH` 失效模式：不把源文件的 mtime / size 写进 pyc；
//   * `stripdir=/app`：`co_filename` 是 `src/ggcore/x.py`，不含临时挂载点；
//   * 条目由 `build_runtime.py` 排序打包，时间戳固定。
//
// 用法：
//   node src/build/compile_pyc.mjs --assets dist/runtime/pyodide \
//        --src .cache/gg4py/src --out <dir> [--optimize 0|2]
//
// 输出：一行 JSON（文件数、字节数、编译耗时、pyodide 版本）。

import { mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, resolve, sep } from "node:path";
import { pathToFileURL } from "node:url";

function parseArgs(argv) {
  const args = { assets: null, src: null, out: null, optimize: 0 };
  for (let i = 0; i < argv.length; i += 1) {
    const flag = argv[i];
    if (flag === "--assets") args.assets = argv[++i];
    else if (flag === "--src") args.src = argv[++i];
    else if (flag === "--out") args.out = argv[++i];
    else if (flag === "--optimize") args.optimize = Number(argv[++i]);
    else throw new Error(`unknown argument: ${flag}`);
  }
  for (const key of ["assets", "src", "out"]) {
    if (!args[key]) throw new Error(`--${key} is required`);
  }
  return {
    assets: resolve(args.assets),
    src: resolve(args.src),
    out: resolve(args.out),
    optimize: args.optimize,
  };
}

/** `src/{ggcore,ggio,gg4py}` → [相对 `src/` 的路径, 字节]（跳过缓存与备份）。 */
function sourceTree(src) {
  const files = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir).sort()) {
      if (entry === "__pycache__") continue;
      const full = join(dir, entry);
      if (statSync(full).isDirectory()) {
        walk(full);
      } else if (!entry.endsWith(".pyc") && !entry.endsWith(".orig")) {
        files.push([full.slice(src.length + 1), readFileSync(full)]);
      }
    }
  };
  for (const pkg of ["ggcore", "ggio", "gg4py"]) walk(join(src, pkg));
  if (files.length === 0) throw new Error(`${src} 下没有可编译的源码`);
  return files;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const { loadPyodide } = await import(
    pathToFileURL(join(args.assets, "pyodide.mjs")).href
  );
  // node 下 indexURL 是文件系统路径（不是 file:// URL）：pyodide 用它拼
  // `<indexURL>pyodide.asm.mjs`，给 URL 会拼成 `path/file:/...`。
  const pyodide = await loadPyodide({ indexURL: args.assets + sep });

  // 挂载点 `/app` 与 worker 一致（`unpackArchive(..., {extractDir: "/app"})`），
  // 所以 pyc 里的 `co_filename` 就是页面里 traceback 会显示的那条路径。
  for (const pkg of ["ggcore", "ggio", "gg4py"]) pyodide.FS.mkdirTree(`/app/src/${pkg}`);
  for (const [rel, data] of sourceTree(args.src)) {
    const full = `/app/src/${rel}`;
    pyodide.FS.mkdirTree(dirname(full));
    pyodide.FS.writeFile(full, data);
  }

  const started = Date.now();
  const compiled = pyodide.runPython(`
import compileall, json, py_compile
ok = compileall.compile_dir(
    "/app/src",
    quiet=1,
    force=True,
    legacy=True,
    optimize=${args.optimize},
    invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH,
    stripdir="/app",
)
json.dumps({"ok": bool(ok)})
`);
  const compileMs = Date.now() - started;
  if (!JSON.parse(compiled).ok) throw new Error("compileall 失败");

  // 读回 pyc：`/app/src/<pkg>/...pyc` → `<out>/src/<pkg>/...pyc`。
  const listed = JSON.parse(
    pyodide.runPython(`
import json, os
out = []
for root, _dirs, files in os.walk("/app/src"):
    for name in sorted(files):
        if name.endswith(".pyc"):
            out.append(os.path.relpath(os.path.join(root, name), "/app"))
json.dumps(sorted(out))
`),
  );
  const out = [];
  for (const rel of listed) {
    const data = pyodide.FS.readFile(`/app/${rel}`);
    const target = join(args.out, rel);
    mkdirSync(dirname(target), { recursive: true });
    writeFileSync(target, Buffer.from(data));
    out.push({ file: rel, bytes: data.length });
  }

  process.stdout.write(
    JSON.stringify({
      files: out.length,
      bytes: out.reduce((sum, entry) => sum + entry.bytes, 0),
      optimize: args.optimize,
      compile_ms: compileMs,
      pyodide: pyodide.version,
    }) + "\n",
  );
}

await main();
