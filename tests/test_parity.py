"""对拍 harness 的回归：自产基线（`ci = false`）两侧必须走同一套归一化。

SIL-1089 收口审计定位的假失败：`gallery-diverging-barplot` 的 `expected.svg` 是
站点渲染器自产的（与现场 SVG 同构，带 `data-baseline`），旧 harness 却对参考图
走 `normalize_reference_fonts`、对现场 SVG 走 `normalize_text_baselines`，单侧把
文字平移半个字高 → 图差 4.79% / 均值 1.30% 超阈值，而原始 resvg 光栅化两侧
逐像素差 0。新口径由 `parity.normalize_pair` 按 `ci` 选择路径：自产基线两侧同路。

本文件直接对真实本地案例跑产线的归一化与光栅化，覆盖 `ci = false` 的案例；旧
行为（单侧折基线）在这里会以像素差超阈值失败，因此能挡住同类假失败。
"""

from __future__ import annotations

import shutil
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "docs" / "cases"
sys.path.insert(0, str(ROOT / "tests"))

import parity  # noqa: E402
import svgimage  # noqa: E402

#: SIL-1089 审计里唯一失败的那条；不存在时退回任意一条 `ci = false` 的本地案例。
PREFERRED = "gallery-diverging-barplot"


def _self_baseline_case() -> tuple[dict[str, object], Path]:
    """找一条 `ci = false` 的本地案例：参考图是站点渲染器自产的。"""
    preferred = CASES / PREFERRED / "meta.toml"
    metas = [preferred] if preferred.is_file() else []
    metas += [path for path in sorted(CASES.glob("*/meta.toml")) if path != preferred]
    for meta_path in metas:
        meta = tomllib.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("ci", False):
            continue
        case_dir = meta_path.parent
        return {"id": case_dir.name, "family": str(meta.get("family", "")), "ci": False}, case_dir
    pytest.skip("没有 ci = false 的本地案例")


def _fonts() -> str:
    prefix = Path(sys.prefix) / "fonts"
    if not prefix.is_dir():
        pytest.skip("没有受管字体目录（$CONDA_PREFIX/fonts）：在 pixi 环境里跑")
    if shutil.which("resvg") is None:
        pytest.skip("没有 resvg：在 pixi 环境里跑")
    return str(prefix)


def _diff(path: Path, other: Path) -> tuple[float, float]:
    import numpy as np
    from PIL import Image

    with Image.open(path) as left, Image.open(other) as right:
        a = np.asarray(left.convert("RGB"), dtype=np.int16)
        b = np.asarray(right.convert("RGB"), dtype=np.int16)
    delta = np.abs(a - b)
    diff = float((delta.max(axis=2) > parity.PIXEL_THRESHOLD).mean())
    return diff, float(delta.mean() / 255)


def test_self_baseline_case_is_local(tmp_path: Path) -> None:
    case, case_dir = _self_baseline_case()
    assert case["ci"] is False
    svg = (case_dir / "expected.svg").read_text(encoding="utf-8")
    # 站点渲染器的产物特征：参考图里就有 data-baseline / gg-svg，没有 svglite 的
    # `font-family: sans;` 写法。
    assert 'class="gg-svg' in svg, f"{case['id']} 不是站点自产基线"
    assert "data-baseline" in svg, f"{case['id']} 没有文本基线属性"


def test_normalize_pair_is_symmetric_for_self_baseline(tmp_path: Path) -> None:
    """自产基线：参考图与现场 SVG 同内容 → 归一化后的两份输出必须一致。"""
    case, case_dir = _self_baseline_case()
    fonts = _fonts()
    expected = case_dir / "expected.svg"
    # 现场 SVG 与 expected.svg 出自同一渲染器；SIL-1089 审计确认原始 resvg
    # 光栅化逐像素差 0，所以这里用同一份文件模拟现场输出。
    actual = tmp_path / "actual.svg"
    shutil.copyfile(expected, actual)

    ref_out = tmp_path / "ref.svg"
    act_out = tmp_path / "act.svg"
    parity.normalize_pair(case, expected, actual, ref_out, act_out, fonts)
    assert ref_out.read_text(encoding="utf-8") == act_out.read_text(encoding="utf-8")

    # 守卫：旧行为（参考图只换 svglite 族名、现场 SVG 折基线）会破坏对称。
    old_ref = tmp_path / "old-ref.svg"
    old_act = tmp_path / "old-act.svg"
    svgimage.normalize_reference_fonts(expected, old_ref)
    svgimage.normalize_text_baselines(actual, old_act, fonts)
    assert old_ref.read_text(encoding="utf-8") != old_act.read_text(encoding="utf-8")


def test_self_baseline_pixels_pass_and_old_path_fails(tmp_path: Path) -> None:
    """像素层面复现 SIL-1102：新路径 0 图差，旧路径均值超 1% 阈值。"""
    case, case_dir = _self_baseline_case()
    fonts = _fonts()
    expected = case_dir / "expected.svg"
    actual = tmp_path / "actual.svg"
    shutil.copyfile(expected, actual)

    ref_out = tmp_path / "ref.svg"
    act_out = tmp_path / "act.svg"
    parity.normalize_pair(case, expected, actual, ref_out, act_out, fonts)
    ref_size = parity.rasterize(ref_out, tmp_path / "ref.png", fonts)
    act_size = parity.rasterize(act_out, tmp_path / "act.png", fonts)
    assert ref_size == act_size
    diff, mean = _diff(tmp_path / "ref.png", tmp_path / "act.png")
    assert diff <= parity.MAX_DIFF and mean <= parity.MAX_MEAN, (
        f"{case['id']} 自产基线归一化后仍有图差：{diff:.2%} / 均值 {mean:.2%}"
    )

    old_ref = tmp_path / "old-ref.svg"
    old_act = tmp_path / "old-act.svg"
    svgimage.normalize_reference_fonts(expected, old_ref)
    svgimage.normalize_text_baselines(actual, old_act, fonts)
    parity.rasterize(old_ref, tmp_path / "old-ref.png", fonts)
    parity.rasterize(old_act, tmp_path / "old-act.png", fonts)
    old_diff, old_mean = _diff(tmp_path / "old-ref.png", tmp_path / "old-act.png")
    # 旧行为必须被阈值挡住——否则这条回归测试就失去了守门意义。
    assert old_diff > parity.MAX_DIFF or old_mean > parity.MAX_MEAN, (
        f"旧行为没有被挡住（图差 {old_diff:.2%} / 均值 {old_mean:.2%}），"
        "回归测试无法复现 SIL-1102"
    )


def test_compare_passes_for_self_baseline_reference(tmp_path: Path) -> None:
    """产线 `compare` 走完整链路：构建产物里的参考图 vs 同内容现场 SVG。"""
    case, case_dir = _self_baseline_case()
    reference = parity.THUMB_REF / f"{case['id']}.svg"
    if not reference.is_file():
        pytest.skip("先跑 `pixi run build`（缺 .cache/thumb-ref）")
    fonts = _fonts()
    actual = tmp_path / "actual.svg"
    shutil.copyfile(case_dir / "expected.svg", actual)
    result = parity.compare(case, actual, fonts)
    assert result.ok, result.detail
    assert result.diff == 0.0
