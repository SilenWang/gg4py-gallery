"""像素对拍：站点现场渲染的 DOM SVG vs 内核 `expected.svg`（未改写的原件）。

    pixi run parity                 # 全量（docs/cases 实际条数；合入前一次）
    pixi run parity:ci              # 28 条固定抽样（挂进 check）
    pixi run parity -- --case gallery-scatterplot-basic

每次运行都把报告写到 `.cache/parity/report.json`（没有 `--report` 开关）。

一条 case 的链路：

    dist/data/ir/<case>.cbor → 站点 bundle 里的 renderScene（Chromium 里跑）
    → 取回独立 SVG（白底） → resvg --dpi 72 → 与 .cache/thumb-ref/<case>.svg
    （构建期从 expected.svg 复制的原件）同一条 resvg 管线光栅化 → 像素差分

参考图**不读** `dist/data/thumb`：那里的根节点宽高在构建期已经从 pt 改写成 px
（图库占位与现场 `<svg>` 同口径），拿它当基准就是「站点 SVG 和它自己的缩略图
比」，门禁自证。

归一化路径按 `ci` 分两档（`normalize_pair`）：

- `ci = true`：参考图是内核的 svglite 原件。参考侧只把 `sans` / `Arial` 换成受管
  字体族名（resvg 不认通用族名，否则参考图会整段丢字），现场 SVG 把
  `dominant-baseline` 折成显式基线——文字位置分别以两侧写下的 `y` 为准。
- `ci = false`：参考图是站点渲染器自产的（`meta.toml` 的本地案例，`expected.svg` 里带
  `class="gg-svg"` 与 `data-baseline`），与现场 SVG 出自同一个渲染器。两侧必须
  走**同一套**文本归一化，否则单侧基线平移会造出整段文字错位的假失败
  （SIL-1102：`gallery-diverging-barplot` 均值图差 1.30%，原始 resvg 逐像素 0）。

为什么取 DOM 里的 SVG 而不是截图：参考图是 R svglite 的 SVG，两侧必须过**同一个
光栅器**，否则字体/抗锯齿的差异会盖住几何差异（技术方案 §8 / 内核的
`docs/notes/diff.md` 同一口径）。Chromium 只用来跑渲染器。

抽样口径（`parity:ci`，28 条）：

- 随机抽样用**固定种子**（`CI_SAMPLE_SEED = 1078`），同一份案例库每次挑同一批，
  失败可复现；不是 `random.sample` 的默认熵源。
- 另外钉住 8 条锚点 case：文字 / 中文 / 图例 / 渐变 / 栅格 / 720pt 大图——这些
  是字体度量、页面尺寸和 defs 复用最容易回归的地方。
- 抽样数仍是 28（锚点占用名额，其余从剩下的 case 里按种子抽），口径见
  `docs/technical-plan.md` §12。
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import random
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
#: 未改写的 `expected.svg` 副本（`build:data` 写入）；对拍只读这里。
THUMB_REF = ROOT / ".cache" / "thumb-ref"
WORK = ROOT / ".cache" / "parity"
CAPTURE_SRC = ROOT / "tests" / "capture.ts"
CAPTURE_JS = WORK / "capture.mjs"

#: 案例总数由 `docs/cases/` 推导（SIL-1172），不写死。
TOTAL_CASES = len(sorted((ROOT / "docs" / "cases").glob("*/meta.toml")))
CI_SAMPLE_SIZE = 28
# 固定种子：抽样名单必须可复现（技术方案 §12 的 28 条口径）。
CI_SAMPLE_SEED = 1078
# 单像素「不一样」的最大通道差（与内核 ggdiff 同一口径：4/255 的抗锯齿舍入）。
PIXEL_THRESHOLD = 4
# 验收上限：最大图差 ≤ 5%（issue 原文）。
MAX_DIFF = 0.05
MAX_MEAN = 0.01

#: `parity:ci` 的锚点（全部取自图库案例）：覆盖基本图 / 中文文本 / 旋转文字 /
#: 图例 + 渐变 + 极坐标 / 渐变填充 / 720 宽大图 / 分面。
ANCHORS = (
    "gallery-scatterplot-basic",  # 504×374 的基本图
    "gallery-density-basic",  # IR 里带中文文本（字体回退）
    "srplot-basic-line-plot-055",  # 坐标轴文字旋转（叶子的 transform）
    "gallery-circular-barplot",  # 图例 + 渐变填充 + 极坐标（648×648）
    "srplot-waterfall",  # gradient-fill（多色渐变）
    "srplot-dumbbell-chart",  # 720×864 大图（dpi 口径）
    "gallery-histogram-several-groups",  # 分面（多 panel 排版，864×576）
    "gallery-scatterplot-labels",  # 文字标签 + 标签底色
)

sys.path.insert(0, str(ROOT / "src" / "build"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import serve  # noqa: E402
import svgimage  # noqa: E402


@dataclass
class Result:
    case: str
    family: str
    status: str
    diff: float | None = None
    mean: float | None = None
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "pass"

    def as_dict(self) -> dict[str, object]:
        return {
            "case": self.case,
            "family": self.family,
            "status": self.status,
            "image_diff_fraction": self.diff,
            "mean_diff": self.mean,
            "detail": self.detail,
        }


@dataclass
class Batch:
    results: list[Result] = field(default_factory=list)

    @property
    def failed(self) -> list[Result]:
        return [item for item in self.results if not item.ok]


def load_cases() -> list[dict[str, object]]:
    path = DIST / "data" / "gallery.json"
    if not path.is_file():
        raise SystemExit("dist/data/gallery.json 不存在：先跑 `pixi run build`")
    data = json.loads(path.read_text(encoding="utf-8"))
    return list(data["cases"])


def ci_sample(cases: list[dict[str, object]]) -> list[dict[str, object]]:
    """固定种子 + 锚点：名单可复现，且每次都覆盖风险组。"""
    by_id = {str(case["id"]): case for case in cases}
    anchors = [by_id[case_id] for case_id in ANCHORS if case_id in by_id]
    rest = sorted(
        (case for case in cases if str(case["id"]) not in {str(a["id"]) for a in anchors}),
        key=lambda case: str(case["id"]),
    )
    pick = random.Random(CI_SAMPLE_SEED)
    chosen = anchors + pick.sample(rest, max(0, CI_SAMPLE_SIZE - len(anchors)))
    return sorted(chosen, key=lambda case: str(case["id"]))


def build_capture() -> None:
    """把 `tests/capture.ts` 打成 node 脚本（与站点同一个 node/esbuild 环境）。"""
    WORK.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "esbuild",
            str(CAPTURE_SRC),
            "--bundle",
            "--platform=node",
            "--format=esm",
            "--target=node22",
            "--external:@playwright/test",
            f"--outfile={CAPTURE_JS}",
            "--log-level=warning",
        ],
        cwd=ROOT,
        check=True,
    )


class QuietHandler(serve.Handler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        del format, args


class DistServer:
    def __enter__(self) -> str:
        handler = functools.partial(QuietHandler, directory=str(DIST))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def __exit__(self, *exc: object) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def capture(ids: list[str], out_dir: Path) -> dict[str, str]:
    """在 Chromium 里跑站点渲染器，落盘 `<out>/<id>.svg`；返回失败 id → 原因。"""
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    job = WORK / "cases.json"
    job.write_text(json.dumps({"ids": ids}), encoding="utf-8")

    with DistServer() as base:
        result = subprocess.run(
            [
                "node",
                str(CAPTURE_JS),
                "--base-url",
                base,
                "--cases",
                str(job),
                "--out",
                str(out_dir),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
    if result.returncode != 0:
        message = (result.stderr or result.stdout or "").strip()
        try:
            failures = json.loads(message.splitlines()[-1])
        except (ValueError, IndexError):
            raise SystemExit(f"取样器失败：\n{message}") from None
        return {str(item["id"]): str(item["error"]) for item in failures}
    return {}


def fonts_dir() -> str:
    prefix = Path(sys.prefix) / "fonts"
    if prefix.is_dir():
        return str(prefix)
    raise SystemExit("找不到受管字体目录（$CONDA_PREFIX/fonts）：parity 要在 pixi 环境里跑")


def rasterize(svg: Path, png: Path, fonts: str) -> tuple[int, int]:
    result = subprocess.run(
        [
            "resvg",
            "--dpi",
            "72",
            "--skip-system-fonts",
            "--use-fonts-dir",
            fonts,
            "--background",
            "#ffffff",
            str(svg),
            str(png),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout or "resvg 失败").strip())
    from PIL import Image

    with Image.open(png) as image:
        return image.size


def is_self_baseline(case: dict[str, object]) -> bool:
    """参考图是否由本站渲染器自产（`meta.toml` 的 `ci = false` 本地案例）。

    图库里 `ci = false` 的案例是自产基线：`expected.svg` 就是站点渲染器对同一份
    IR 写的（带 `class="gg-svg"` 与 `data-baseline`），没有独立的 R/svglite 参考。
    其余 `ci = true` 的案例是 svglite 基线。
    """
    return not bool(case.get("ci", False))


def normalize_pair(
    case: dict[str, object],
    expected: Path,
    actual: Path,
    ref_out: Path,
    act_out: Path,
    fonts: str,
) -> None:
    """把参考图与现场 SVG 归一化到可比的同一口径，写到 `ref_out` / `act_out`。

    内核 svglite 基线（`ci = true`）：参考图换字体族名、现场 SVG 折
    `dominant-baseline`——两侧的文字几何分别以各自写下的 `y` 为准。

    自产基线（`ci = false`）：`expected.svg` 与现场 SVG 出自**同一个渲染器**，
    两份文本标签逐字节同构。这里必须让两侧走同一套处理，否则任何单侧改写都会
    平移整段文字（SIL-1102：只看参考图换族名、现场 SVG 折基线，`gallery-diverging-
    barplot` 均值图差 1.30% 的假失败；原始 resvg 光栅化两侧逐像素差 0）。
    """
    if is_self_baseline(case):
        svgimage.normalize_text_baselines(expected, ref_out, fonts)
        svgimage.normalize_text_baselines(actual, act_out, fonts)
    else:
        svgimage.normalize_reference_fonts(expected, ref_out)
        svgimage.normalize_text_baselines(actual, act_out, fonts)
    # resvg 不认 `image-rendering="pixelated"`：先把位图铺成设备像素，
    # 两侧再走同一条光栅管线（见 tests/svgimage.py）。
    svgimage.snap_pixelated_images(ref_out, ref_out)
    svgimage.snap_pixelated_images(act_out, act_out)


def compare(case: dict[str, object], actual: Path, fonts: str) -> Result:
    import numpy as np
    from PIL import Image

    case_id = str(case["id"])
    family = str(case["family"])
    # 参考图取**未改写**的 `expected.svg` 副本：`dist/data/thumb` 的宽高在构建期
    # 已从 pt 改成 px，拿它当基准就是「站点 SVG 和自己的缩略图比」，门禁自证。
    expected = THUMB_REF / f"{case_id}.svg"
    if not expected.is_file():
        return Result(case_id, family, "fail", detail="缺少参考图 .cache/thumb-ref/*.svg")
    if not actual.is_file():
        return Result(case_id, family, "fail", detail="渲染器没有产出 SVG")

    pair = WORK / "rasters"
    pair.mkdir(parents=True, exist_ok=True)
    snapped_ref = pair / f"ref-snap-{case_id}.svg"
    snapped_act = pair / f"act-snap-{case_id}.svg"
    try:
        normalize_pair(case, expected, actual, snapped_ref, snapped_act, fonts)
        ref_size = rasterize(snapped_ref, pair / f"ref-{case_id}.png", fonts)
        act_size = rasterize(snapped_act, pair / f"act-{case_id}.png", fonts)
    except (RuntimeError, svgimage.SvgImageError) as error:
        return Result(case_id, family, "fail", detail=str(error))
    if ref_size != act_size:
        return Result(
            case_id,
            family,
            "fail",
            detail=f"像素尺寸不一致：参考 {ref_size} vs 渲染 {act_size}",
        )

    with (
        Image.open(pair / f"ref-{case_id}.png") as ref,
        Image.open(pair / f"act-{case_id}.png") as act,
    ):
        left = np.asarray(ref.convert("RGB"), dtype=np.int16)
        right = np.asarray(act.convert("RGB"), dtype=np.int16)
    delta = np.abs(left - right)
    diff = float((delta.max(axis=2) > PIXEL_THRESHOLD).mean())
    mean = float(delta.mean() / 255)
    status = "pass" if diff <= MAX_DIFF and mean <= MAX_MEAN else "fail"
    detail = "" if status == "pass" else f"图差 {diff:.2%} / 均值 {mean:.2%} 超阈值"
    return Result(case_id, family, status, diff=diff, mean=mean, detail=detail)


def run(cases: list[dict[str, object]], label: str) -> Batch:
    ids = [str(case["id"]) for case in cases]
    build_capture()
    started = time.time()
    failures = capture(ids, WORK / "svg")
    fonts = fonts_dir()
    batch = Batch()
    pending = [case for case in cases if str(case["id"]) not in failures]
    for case in cases:
        case_id = str(case["id"])
        if case_id in failures:
            batch.results.append(
                Result(case_id, str(case["family"]), "error", detail=failures[case_id])
            )
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(compare, case, WORK / "svg" / f"{case['id']}.svg", fonts) for case in pending]
        batch.results = [future.result() for future in futures] + batch.results
    batch.results.sort(key=lambda item: item.case)
    report(batch, label, time.time() - started, ids)
    return batch


def report(batch: Batch, label: str, seconds: float, ids: list[str]) -> None:
    passed = sum(1 for item in batch.results if item.ok)
    diffs = [item.diff for item in batch.results if item.diff is not None]
    worst = max(batch.failed, key=lambda item: item.diff or 0.0, default=None)
    print(f"\n{label}：{passed}/{len(batch.results)} pass · {seconds:.1f}s")
    if diffs:
        ordered = sorted(diffs)
        median = ordered[len(ordered) // 2]
        print(
            f"图差：中位 {median:.2%} · 最大 {max(ordered):.2%} "
            f"（阈值 {MAX_DIFF:.0%}，单像素通道差 > {PIXEL_THRESHOLD}）"
        )
    if worst is not None:
        print(f"最大失败：{worst.case} {worst.diff and f'{worst.diff:.2%}'} {worst.detail}")
    for item in batch.failed[:12]:
        diff = f"{item.diff:.2%}" if item.diff is not None else "-"
        print(f"  ✘ {item.case:<38} {diff:>7} {item.detail}")
    if len(batch.failed) > 12:
        print(f"  … 另有 {len(batch.failed) - 12} 条失败，见报告 JSON")

    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "report.json").write_text(
        json.dumps(
            {
                "label": label,
                "cases": len(ids),
                "passed": passed,
                "failed": len(batch.failed),
                "seconds": round(seconds, 1),
                "thresholds": {"max_diff": MAX_DIFF, "max_mean": MAX_MEAN, "pixel": PIXEL_THRESHOLD},
                "results": [item.as_dict() for item in batch.results],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="IR → DOM SVG 像素对拍")
    parser.add_argument("--ci", action="store_true", help=f"{CI_SAMPLE_SIZE} 条固定抽样（check 用）")
    parser.add_argument("--case", action="append", default=[], help="只跑指定 case（可重复）")
    args = parser.parse_args()

    cases = load_cases()
    if args.case:
        wanted = set(args.case)
        selected = [case for case in cases if str(case["id"]) in wanted]
        missing = wanted - {str(case["id"]) for case in selected}
        if missing:
            print(f"没有这些 case：{', '.join(sorted(missing))}", file=sys.stderr)
            return 1
        label = f"对拍 {len(selected)} 条"
    elif args.ci:
        selected = ci_sample(cases)
        label = f"对拍 {len(selected)} 条（固定种子 {CI_SAMPLE_SEED}）"
    else:
        selected = cases
        label = f"对拍 {len(selected)} 条（全量）"

    if len(selected) == TOTAL_CASES:
        ir_count = len(list((DIST / "data" / "ir").glob("*.cbor")))
        if ir_count != TOTAL_CASES:
            print(f"dist/data/ir 只有 {ir_count} 个 IR：先跑 `pixi run build`", file=sys.stderr)
            return 1

    batch = run(selected, label)
    return 0 if not batch.failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
