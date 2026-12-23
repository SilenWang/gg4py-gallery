"""`pixi run build:runtime`：把浏览器运行时的资产落到 `dist/runtime/`。

产物（全部相对 dist/runtime/，不入库）：

    pyodide/                  Pyodide 314.0.7 运行时 + numpy / contourpy 轮子
    gg4py.tar                 ggcore / ggio 的确定性 tar（.pyc 预编译）
    manifest.json             逐文件字节 / sha256 / 线上字节；boot 账本
    editor-digests.json       9 个代表案例在 **CPython** 上的 IR 摘要（测试对照物）
    *.br                      brotli q11 预压缩（收益 ≥ 2% 才生成）

四件事：

1. **运行时与轮子全部同源自托管**。页面里一个 CDN 都不碰；`pyodide-lock.json`
   给出每个轮子的文件名与 sha256，按它下载并校验。轮子缓存在 `.cache/`，重跑
   不重复下载。
2. **`.pyc` 必须在 Pyodide 里编**（`src/build/compile_pyc.mjs`）。构建机的
   CPython 是 3.12，浏览器里是 pyodide@314 的 3.14；桌面编出的字节码会被判定
   为版本不对而白丢。tar 里 `.py` 全部换成 `.pyc`，数据文件（度量表）原样保留。
3. **tar 是确定性的**：条目排序、mtime=0、uid/gid=0、USTAR；同一份源码 → 同一个
   字节，manifest 的 sha256 因此只在源码变化时改变。
4. **editor-digests.json 用内核 CPython runner 算**（`ggcore.script.run_script`），
   不是站点自己渲染的结果。`tests/editor.spec.ts` 拿它与浏览器侧的 sha256 对照，
   「两端 IR 逐字节相同」才是可验收的断言，而不是自证。
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
RUNTIME = DIST / "runtime"
CACHE = ROOT / ".cache"
GG4PY = CACHE / "gg4py"
NPM_DIR = CACHE / "pyodide-npm"
WHEEL_CACHE = CACHE / "pyodide-wheels"
BROTLI_CACHE = CACHE / "brotli"
COMPILE_TOOL = Path(__file__).resolve().with_name("compile_pyc.mjs")

#: 与内核 `tools/pyodide/stage_assets.py` 同一个 pin（技术方案 §3）。
PYODIDE_VERSION = "314.0.7"
#: 运行时核心：`loadPyodide` 的 boot 路径只读这几个。
CORE_FILES = (
    "pyodide.mjs",
    "pyodide.js",
    "pyodide.asm.mjs",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
)
#: 编辑器允许的包（技术方案 §10.5）；contourpy 依赖 numpy，一起装。
WHEELS = ("numpy", "contourpy")
#: 打进源码包的包：ggcore / ggio，以及顶层再导出 `gg4py.datasets` 的 gg4py 包
#: （SIL-1356：gallery 示例用 `from gg4py.datasets import load_dataset`，浏览器 tar
#: 里必须有 gg4py 包，否则该 import 在 Pyodide 里 ModuleNotFoundError）。
PACKAGES = ("ggcore", "ggio", "gg4py")
#: 内核数据集 manifest 与数据目录（SIL-1356）：带 `url` 的大数据集不进首屏
#: `gg4py.tar`，按内容寻址落到 `dist/runtime/datasets/`，浏览器按需同源拉取。
DATASET_MANIFEST = GG4PY / "src" / "ggio" / "datasets" / "manifest.json"
DATASET_DATA = GG4PY / "src" / "ggio" / "datasets" / "data"
#: brotli：q11 + 收益门槛（省下的字节抵不上构建时间与一份重复存储）。
BROTLI_QUALITY = 11
MIN_BROTLI_GAIN = 0.02
MIN_BROTLI_BYTES = 32 * 1024
#: boot 账本的文件：运行时核心 + lock + 源码包（不含懒加载的轮子）。
BOOT_FILES = (
    "pyodide/pyodide.mjs",
    "pyodide/pyodide.asm.mjs",
    "pyodide/pyodide.asm.wasm",
    "pyodide/python_stdlib.zip",
    "pyodide/pyodide-lock.json",
    "gg4py.tar",
)

#: 9 个代表案例：覆盖点/线/柱/箱线/直方/面积/分面/极坐标/渐变。顺序即测试顺序。
DIGEST_CASES = (
    "gallery-scatterplot-basic",
    "gallery-line-multi-groups",
    "gallery-grouped-stacked-barplot",
    "gallery-boxplot-basic",
    "gallery-histogram-basic",
    "gallery-area-chart",
    "gallery-histogram-several-groups",
    "srplot-donut-chart",
    "srplot-waterfall",
)


#: 浏览器真实 XHR 的远程数据集冒烟（SIL-1356 返工）：`midwest` 不在首屏 tar 里，
#: 只能经 `ggio.datasets` 的 `pyxhr` 从同源 `datasets/<name>-<sha8>.csv` 拉取。
#: CPython 侧摘要由 `write_editor_digests()` 现算，浏览器侧由 `test:editor` 比对。
REMOTE_SMOKE_ID = "dataset-remote-midwest"
REMOTE_SMOKE_SOURCE = """\
from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot
from ggio.frame import to_column_table


def build():
    midwest = load_dataset("midwest")
    table = to_column_table(
        {
            "popdensity": [float(v) for v in midwest.column("popdensity").values[:5]],
            "percollege": [float(v) for v in midwest.column("percollege").values[:5]],
        }
    )
    return {
        "plot": ggplot(table, aes(x="popdensity", y="percollege")) + geom_point(),
        "size": [4.0, 3.0],
    }
"""

MIRRORS = (
    "https://cdn.jsdelivr.net/pyodide/v{version}/full/{file}",
    "https://registry.npmmirror.com/pyodide/{version}/files/full/{file}",
    "https://raw.githubusercontent.com/pyodide/pyodide/{version}/dist/{file}",
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(*args: str) -> None:
    subprocess.run(args, cwd=ROOT, check=True)


def ensure_npm_package() -> Path:
    """pyodide 的 npm 包：缺失时用 pixi 管理的 node/npm 装到 `.cache/`。"""
    package = NPM_DIR / "node_modules" / "pyodide"
    if (package / "pyodide-lock.json").is_file():
        return package
    print(f"npm: pyodide@{PYODIDE_VERSION} → {package.relative_to(ROOT)}")
    NPM_DIR.mkdir(parents=True, exist_ok=True)
    run(
        "npm",
        "install",
        "--no-save",
        "--no-package-lock",
        "--no-fund",
        "--no-audit",
        "--prefix",
        str(NPM_DIR),
        f"pyodide@{PYODIDE_VERSION}",
    )
    if not (package / "pyodide-lock.json").is_file():
        raise SystemExit(f"npm 装完仍找不到 {package}/pyodide-lock.json")
    return package


def stage_core(package: Path, target: Path) -> list[dict]:
    target.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []
    for name in CORE_FILES:
        source = package / name
        if not source.is_file():
            raise SystemExit(f"pyodide@{PYODIDE_VERSION} 缺少 {name}")
        data = source.read_bytes()
        (target / name).write_bytes(data)
        files.append(
            {
                "file": f"pyodide/{name}",
                "bytes": len(data),
                "sha256": sha256_bytes(data),
            }
        )
    return files


def fetch_wheel(lock: dict, name: str, target: Path) -> dict:
    """按 `pyodide-lock.json` 下载轮子并校验 sha256（缓存到 `.cache/`）。"""
    package = lock["packages"][name]
    file_name = package["file_name"]
    expected = package["sha256"]
    WHEEL_CACHE.mkdir(parents=True, exist_ok=True)
    cached = WHEEL_CACHE / file_name
    if cached.is_file() and sha256_bytes(cached.read_bytes()) == expected:
        data = cached.read_bytes()
    else:
        errors: list[str] = []
        data = b""
        for mirror in MIRRORS:
            url = mirror.format(version=PYODIDE_VERSION, file=file_name)
            try:
                with urllib.request.urlopen(url, timeout=180) as response:
                    candidate = response.read()
            except Exception as exc:  # 逐个镜像报错，诊断链完整
                errors.append(f"{url}: {exc}")
                continue
            got = sha256_bytes(candidate)
            if got != expected:
                errors.append(f"{url}: sha256 {got[:12]} != {expected[:12]}")
                continue
            data = candidate
            break
        if not data:
            raise SystemExit(
                f"取不到 {file_name}：\n  " + "\n  ".join(errors) if errors else file_name
            )
        cached.write_bytes(data)
    (target / file_name).write_bytes(data)
    return {
        "file": f"pyodide/{file_name}",
        "package": name,
        "version": package["version"],
        "bytes": len(data),
        "sha256": expected,
    }


def dataset_entries() -> dict[str, dict]:
    """读内核数据集 manifest 的条目表；没有 manifest 时返回空表。"""
    if not DATASET_MANIFEST.is_file():
        return {}
    raw = json.loads(DATASET_MANIFEST.read_text(encoding="utf-8"))
    entries = raw.get("datasets", raw) if isinstance(raw, dict) else None
    if not isinstance(entries, dict):
        raise SystemExit(f"数据集 manifest {DATASET_MANIFEST} 的 datasets 必须是对象")
    return entries


def large_dataset_entries() -> dict[str, dict]:
    """带 `url` 的大数据集：不随首屏 tar，按内容寻址落到 `dist/runtime/datasets/`。"""
    return {
        name: entry
        for name, entry in dataset_entries().items()
        if isinstance(entry, dict) and entry.get("url")
    }


def source_files() -> list[tuple[str, bytes]]:
    """`src/{ggcore,ggio}` 的打包清单：排序 + 跳过缓存/备份；路径从仓库根算起。

    manifest 里带 `url` 的大数据集文件不进首屏 tar（它们在 wheel 里仍随包发货，
    本地 CPython 离线可用；浏览器侧由 `stage_datasets()` 落到 `datasets/`）。
    """
    excluded = {
        f"src/ggio/datasets/data/{entry['file']}"
        for entry in large_dataset_entries().values()
        if entry.get("file")
    }
    entries: list[tuple[str, bytes]] = []
    for package in PACKAGES:
        root = GG4PY / "src" / package
        if not root.is_dir():
            raise SystemExit(f"{root} 不存在：先跑 `pixi run sync:gg4py`")
        for path in sorted(root.rglob("*")):
            if not path.is_file():
                continue
            if "__pycache__" in path.parts or path.suffix in (".pyc", ".orig"):
                continue
            relative = path.relative_to(GG4PY).as_posix()
            if relative in excluded:
                continue
            entries.append((relative, path.read_bytes()))
    if not entries:
        raise SystemExit(f"{GG4PY}/src 下没有可打包的源码")
    return entries


def compile_bytecode(runtime: Path, optimize: int = 0) -> tuple[dict[str, bytes], dict]:
    """在 Pyodide 里编 `.pyc`；返回 `{tar 条目名: 字节}`（与源码同一套路径）。"""
    with tempfile.TemporaryDirectory(prefix="gg4py-pyc-") as tmp:
        proc = subprocess.run(
            [
                "node",
                str(COMPILE_TOOL),
                "--assets",
                str(runtime / "pyodide"),
                "--src",
                str(GG4PY / "src"),
                "--out",
                tmp,
                "--optimize",
                str(optimize),
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise SystemExit(f"compile_pyc.mjs 失败：\n{proc.stderr.strip()}")
        meta = json.loads(proc.stdout.strip().splitlines()[-1])
        root = Path(tmp)
        entries = {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted((root / "src").rglob("*.pyc"))
        }
    if not entries:
        raise SystemExit("compile_pyc.mjs 没有产出任何 .pyc")
    return entries, meta


def build_archive(target: Path, runtime: Path, *, bytecode: bool = True, optimize: int = 0) -> dict:
    """确定性 tar：条目排序、mtime=0、uid/gid=0。`.py` 换成 Pyodide 编的 `.pyc`。"""
    entries = source_files()
    compiled: dict[str, bytes] = {}
    meta: dict = {}
    if bytecode:
        compiled, meta = compile_bytecode(runtime, optimize)

    packed: list[tuple[str, bytes]] = []
    missing: list[str] = []
    for name, data in entries:
        if bytecode and name.endswith(".py"):
            pyc = compiled.get(name[:-3] + ".pyc")
            if pyc is None:  # pragma: no cover - 只有工具漏编某个文件时才会发生
                missing.append(name)
                packed.append((name, data))
            else:
                packed.append((name[:-3] + ".pyc", pyc))
        else:
            packed.append((name, data))
    if missing:  # pragma: no cover
        raise SystemExit(f"这些文件没有编出 .pyc：{missing[:5]}")
    packed.sort(key=lambda entry: entry[0])

    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for name, data in packed:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mtime = 0
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            info.type = tarfile.REGTYPE
            archive.addfile(info, io.BytesIO(data))
    payload = buffer.getvalue()
    target.write_bytes(payload)
    return {
        "file": target.name,
        "bytes": len(payload),
        "sha256": sha256_bytes(payload),
        "entries": len(packed),
        "source_bytes": sum(len(data) for _, data in entries),
        "bytecode": bytecode,
        "bytecode_optimize": optimize if bytecode else None,
        "bytecode_files": meta.get("files"),
        "bytecode_compile_ms": meta.get("compile_ms"),
        "pyodide": meta.get("pyodide"),
    }


def stage_datasets(target: Path) -> list[dict]:
    """把 manifest 里带 `url` 的大数据集按内容寻址落到 `dist/runtime/datasets/`。

    文件名与 manifest 的 `url` 必须一致（`datasets/<name>-<sha8>.csv`），构建时
    校验 sha256 / size；绝对 `http(s)://` url 指向外部托管时不在此落盘。
    """
    entries = large_dataset_entries()
    if not entries:
        return []
    target.mkdir(parents=True, exist_ok=True)
    files: list[dict] = []
    for name, entry in sorted(entries.items()):
        file_name = entry.get("file")
        url = entry.get("url")
        if not isinstance(file_name, str) or not isinstance(url, str):
            raise SystemExit(f"数据集 {name!r} 的 file / url 必须是字符串")
        source = DATASET_DATA / file_name
        if not source.is_file():
            raise SystemExit(f"数据集 {name!r} 缺少数据文件 {source}")
        data = source.read_bytes()
        digest = sha256_bytes(data)
        expected_sha = entry.get("sha256")
        if isinstance(expected_sha, str) and expected_sha.lower() != digest:
            raise SystemExit(
                f"数据集 {name!r} 的 sha256 与 manifest 不符：实际 {digest}，manifest {expected_sha}"
            )
        if entry.get("size") is not None and entry["size"] != len(data):
            raise SystemExit(
                f"数据集 {name!r} 的 size 与 manifest 不符：实际 {len(data)}，manifest {entry['size']}"
            )
        if url.lower().startswith(("http://", "https://")):
            continue
        expected = f"datasets/{name}-{digest[:8]}{source.suffix}"
        if url != expected:
            raise SystemExit(
                f"数据集 {name!r} 的 manifest url {url!r} 不是内容寻址路径 {expected!r}"
            )
        destination = target / expected.removeprefix("datasets/")
        destination.write_bytes(data)
        files.append(
            {
                "file": expected,
                "dataset": name,
                "bytes": len(data),
                "sha256": digest,
            }
        )
    return files


def brotli_bytes(data: bytes, quality: int = BROTLI_QUALITY) -> bytes:
    """brotli q11，按内容 sha256 缓存（wasm 一次 ~20 s，只有首次构建付一次）。"""
    key = sha256_bytes(data + f"\0brotli{quality}".encode())
    cached = BROTLI_CACHE / f"{key}.br"
    if cached.is_file():
        return cached.read_bytes()
    import brotli

    payload = brotli.compress(data, quality=quality)
    BROTLI_CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(payload)
    return payload


def stage_brotli(path: Path) -> dict:
    """给已落盘的文件生成 `<name>.br`；收益不足则不生成。"""
    data = path.read_bytes()
    info: dict = {"bytes": len(data), "wire_bytes": len(data), "encoding": None}
    if len(data) < MIN_BROTLI_BYTES:
        return info
    payload = brotli_bytes(data)
    gain = 1.0 - len(payload) / len(data)
    info["gain"] = round(gain, 4)
    if gain < MIN_BROTLI_GAIN:
        return info
    path.with_name(path.name + ".br").write_bytes(payload)
    info.update({"wire_bytes": len(payload), "encoding": "br"})
    return info


def write_editor_digests(target: Path) -> dict:
    """9 个代表案例在 **内核 CPython runner** 上的 IR 摘要（不是站点自证）。"""
    sys.path.insert(0, str(GG4PY / "src"))
    from ggcore.script import run_script  # noqa: PLC0415 - 依赖同步后的内核检出

    gallery = json.loads((DIST / "data" / "gallery.json").read_text(encoding="utf-8"))
    by_id = {case["id"]: case for case in gallery["cases"]}
    missing = [case_id for case_id in DIGEST_CASES if case_id not in by_id]
    if missing:
        raise SystemExit(f"gallery.json 缺少对照案例：{missing}")

    cases: list[dict] = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for case_id in DIGEST_CASES:
            case = by_id[case_id]
            source = (DIST / case["codePath"]).read_text(encoding="utf-8")
            result = run_script(source, filename=f"{case_id}.py")
            cases.append(
                {
                    "id": case_id,
                    "digest": result.meta["digest"],
                    "bytes": result.meta["bytes"],
                    "nodes": result.meta["nodes"],
                    "needs": result.meta["needs"],
                }
            )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        smoke_result = run_script(REMOTE_SMOKE_SOURCE, filename=f"{REMOTE_SMOKE_ID}.py")
    payload = {
        "source": "CPython 3.12 + ggcore.script.run_script（内核检出）",
        "kernel_rev": os.environ.get("GG4PY_REV", ""),
        "cases": cases,
        "remote_smoke": {
            "id": REMOTE_SMOKE_ID,
            "source": REMOTE_SMOKE_SOURCE,
            "digest": smoke_result.meta["digest"],
            "bytes": smoke_result.meta["bytes"],
            "nodes": smoke_result.meta["nodes"],
        },
    }
    target.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("digests: " + ", ".join(f"{item['id']}={item['digest'][:8]}" for item in cases))
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="落浏览器运行时资产到 dist/runtime/")
    parser.add_argument("--no-bytecode", action="store_true", help="源码原样打包（对照用）")
    parser.add_argument("--optimize", type=int, default=0, help=".pyc 优化级；默认 0")
    parser.add_argument("--no-brotli", action="store_true", help="不生成 .br（对照用）")
    args = parser.parse_args(argv)

    if not (DIST / "data" / "gallery.json").is_file():
        print("缺少 dist/data/gallery.json：先跑 `pixi run build:data`", file=sys.stderr)
        return 1
    if not (GG4PY / "src" / "ggcore").is_dir():
        print(f"{GG4PY} 不是 gg4py 检出：先跑 `pixi run sync:gg4py`", file=sys.stderr)
        return 1

    if RUNTIME.exists():
        shutil.rmtree(RUNTIME)
    RUNTIME.mkdir(parents=True, exist_ok=True)

    package = ensure_npm_package()
    lock = json.loads((package / "pyodide-lock.json").read_text(encoding="utf-8"))
    files = stage_core(package, RUNTIME / "pyodide")
    files.extend(fetch_wheel(lock, name, RUNTIME / "pyodide") for name in WHEELS)
    archive = build_archive(
        RUNTIME / "gg4py.tar", RUNTIME, bytecode=not args.no_bytecode, optimize=args.optimize
    )
    dataset_files = stage_datasets(RUNTIME / "datasets")

    # 预压缩：运行时里值得压的那几个 + 源码包 + 大数据集。轮子是 zip，不压。
    for entry in files + dataset_files:
        info = (
            {"bytes": entry["bytes"], "wire_bytes": entry["bytes"], "encoding": None}
            if args.no_brotli
            else stage_brotli(RUNTIME / entry["file"])
        )
        entry.update({"wire_bytes": info["wire_bytes"], "encoding": info["encoding"]})
    files.extend(dataset_files)
    archive_info = (
        {"bytes": archive["bytes"], "wire_bytes": archive["bytes"], "encoding": None}
        if args.no_brotli
        else stage_brotli(RUNTIME / archive["file"])
    )
    archive.update(
        {
            "wire_bytes": archive_info["wire_bytes"],
            "encoding": archive_info["encoding"],
            "gain": archive_info.get("gain"),
        }
    )

    table = {entry["file"]: entry for entry in files}
    table[archive["file"]] = archive
    boot = [table[name] for name in BOOT_FILES if name in table]
    missing_boot = [name for name in BOOT_FILES if name not in table]
    if missing_boot:
        raise SystemExit(f"boot 文件不在 manifest 里：{missing_boot}")

    manifest = {
        "pyodide_version": PYODIDE_VERSION,
        "abi": lock.get("info", {}),
        "files": files,
        "datasets": [entry["file"] for entry in dataset_files],
        "archive": archive,
        #: boot = 运行时核心 + lock + 源码包（轮子按需加载，不计入）。
        "boot_bytes": sum(entry["bytes"] for entry in boot),
        "boot_wire_bytes": sum(entry["wire_bytes"] for entry in boot),
        "total_bytes": sum(entry["bytes"] for entry in files) + archive["bytes"],
        "wire_bytes": sum(entry["wire_bytes"] for entry in files) + archive["wire_bytes"],
        "encoding": {
            "brotli_quality": BROTLI_QUALITY,
            "files": sum(1 for entry in files if entry["encoding"])
            + (1 if archive["encoding"] else 0),
            "enabled": not args.no_brotli,
        },
        "note": "generated by `pixi run build:runtime`; not committed. Same-origin only.",
    }
    (RUNTIME / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")

    digests = write_editor_digests(RUNTIME / "editor-digests.json")

    for entry in files:
        flag = "br" if entry.get("encoding") else "  "
        print(f"{entry['bytes']:>10,d} {entry['wire_bytes']:>10,d} {flag}  {entry['file']}")
    print(
        f"{archive['bytes']:>10,d} {archive['wire_bytes']:>10,d} "
        f"{'br' if archive.get('encoding') else '  '}  {archive['file']} "
        f"({archive['entries']} files, bytecode={archive['bytecode']})"
    )
    if dataset_files:
        print(
            "datasets: "
            + ", ".join(
                f"{entry['dataset']}={entry['file']} ({entry['bytes']:,d} B)"
                for entry in dataset_files
            )
        )
    print(
        f"boot: {manifest['boot_bytes']:,d} B raw · {manifest['boot_wire_bytes']:,d} B wire "
        f"· digests {len(digests['cases'])} 例"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
