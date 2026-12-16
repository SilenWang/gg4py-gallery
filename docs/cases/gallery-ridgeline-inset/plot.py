"""图形示例：山脊图 + 内嵌小图与富文本标注（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-ridgeline-plot-with-inside-plot-and-annotations.html
原页（Ansgar Wolsing，TidyTuesday）用 ggdist 的 `stat_halfeye()` 画旧金山租金
按形容词分组的分布，图例是一张 patchwork `inset_element()` 嵌进主图的小图，
标注走 ggtext 富文本（粗体 + 彩色 span）与 `geom_curve()` 箭头。

口径（SIL-1248 seq 14，内核证据 `examples/sil1209/rich.py` 的 `plot_14()`，
render+check 通过 4 例；B3-RICH 富文本 runs + 自适应字号（SIL-1229））：
与证据脚本同构——4 组合成样本（确定性正态分位点，无随机数）各自的高斯核
KDE 闭合到自己的基线，`geom_polygon()` 叠成山脊；μ 标注与 R² 标注走富文本
runs（`annotate` 的 `rich=True`，`size.unit="pt"`：粗体年份 + 彩色 μ 值，
上标 `R<sup>2</sup>`），不与 R 的 ggdist / ggtext / patchwork 逐像素对拍。
内嵌小图（原页的 legend inset）降级为同一坐标系里的手绘 inset：
`annotate("rect")` 画灰底描边框，框内一张 2024 组的迷你 KDE 多边形
（per-layer data 的 `geom_polygon`）+ 一行富文本小标题；原页的
`geom_curve()` 箭头与 50%/95%/80% 区间说明不复刻。T3 降级口径见
meta.notes（SIL-1248 report §4.1）。
"""

import math
import statistics

from ggcore.plot import (
    aes,
    annotate,
    geom_polygon,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 四组年份与合成样本的 (均值, 标准差)（与内核证据 `examples/sil1209/rich.py`
#: 的 GROUPS_14 同值：确定性正态分位点，无随机数，跨平台一致）。
GROUP_SPECS = {
    "2021": (2.4, 0.55),
    "2022": (3.1, 0.62),
    "2023": (3.8, 0.58),
    "2024": (4.4, 0.70),
}

#: 配色与内核证据 PALETTE_14 同值。
PALETTE = {
    "2021": "#4e79a7",
    "2022": "#f28e2b",
    "2023": "#59a14f",
    "2024": "#e15759",
}

INK = "#222222"
BOX_FILL = "#F7F7F7"
BOX_EDGE = "#4D4D4D"

SIZE = [5.6, 4.6]


def _normal(count: int, mu: float, sd: float) -> list[float]:
    """确定性的正态分位点样本（无随机数，跨平台一致）。"""
    dist = statistics.NormalDist()
    return [mu + sd * dist.inv_cdf((index + 0.5) / count) for index in range(count)]


def _linspace(low: float, high: float, count: int) -> list[float]:
    if count <= 1:
        return [low]
    step = (high - low) / (count - 1)
    return [low + step * index for index in range(count)]


def _kde(samples: list[float], grid: list[float], bandwidth: float) -> list[float]:
    """高斯核密度（固定带宽，与内核证据 rich.py 同实现）。"""
    count = len(samples)
    scale = 1.0 / (count * bandwidth * math.sqrt(2.0 * math.pi))
    out = []
    for point in grid:
        total = 0.0
        for sample in samples:
            z = (point - sample) / bandwidth
            total += math.exp(-0.5 * z * z)
        out.append(scale * total)
    return out


GROUPS = {name: _normal(60, mu, sd) for name, (mu, sd) in GROUP_SPECS.items()}


def _ridge_frame():
    """四组 KDE 多边形行 + x/y 范围（与内核证据 rich.py 的 `_ridge_frame()` 同构）。

    顶部多留一条标签带（y_high = 峰顶 + 1.70）：μ 标注竖排在左侧，
    内嵌小图排在右上带内，不压在填充上。
    """
    low = min(min(values) for values in GROUPS.values()) - 0.35
    high = max(max(values) for values in GROUPS.values()) + 0.35
    grid = _linspace(low, high, 96)
    rows: dict[str, list] = {"x": [], "y": [], "group": []}
    for index, (name, values) in enumerate(GROUPS.items()):
        bandwidth = max(0.18, 0.9 * statistics.pstdev(values))
        density = _kde(values, grid, bandwidth)
        top = max(density)
        base = float(index)
        for point, value in zip(grid, density, strict=True):
            rows["x"].append(point)
            rows["y"].append(base + value / top * 1.05)
            rows["group"].append(name)
        for point in reversed(grid):
            rows["x"].append(point)
            rows["y"].append(base)
            rows["group"].append(name)
    y_low = min(rows["y"]) - 0.15
    y_high = max(rows["y"]) + 1.70
    # 端点留 1e-9：linspace 的最后一个点可能比 bounds 高 1 ulp，被 scale 当越界删掉。
    return rows, (low - 1e-9, high + 1e-9), (y_low, y_high)


def _inset_frame(xlim, ylim):
    """内嵌小图：右上标签带里的一个灰底框 + 2024 组的迷你 KDE 多边形。

    返回 (框坐标 ix0/iy0/ix1/iy1, 多边形数据表)。原页的 legend inset 是
    patchwork `inset_element()` 嵌的第二张图；这里降级为同一坐标系里的手绘
    inset（不新增内核 API、不用 patchwork）。
    """
    span = xlim[1] - xlim[0]
    ix0 = xlim[0] + 0.60 * span
    ix1 = xlim[0] + 0.97 * span
    iy1 = ylim[1] - 0.12
    iy0 = iy1 - 1.00

    # 框内迷你密度：2024 组自己的 KDE，缩放进框内（基线留 0.10，峰高占框高 55%）。
    values = GROUPS["2024"]
    mu = statistics.fmean(values)
    sd = statistics.pstdev(values)
    grid = _linspace(mu - 2.8 * sd, mu + 2.8 * sd, 48)
    density = _kde(values, grid, max(0.18, 0.9 * sd))
    top = max(density)
    pad = 0.08 * (ix1 - ix0)
    baseline = iy0 + 0.10
    peak = baseline + 0.55 * (iy1 - iy0)
    xs: list[float] = []
    ys: list[float] = []
    for point, value in zip(grid, density, strict=True):
        xs.append(ix0 + pad + (point - grid[0]) / (grid[-1] - grid[0]) * (ix1 - ix0 - 2 * pad))
        ys.append(baseline + value / top * (peak - baseline))
    for point in reversed(grid):
        xs.append(ix0 + pad + (point - grid[0]) / (grid[-1] - grid[0]) * (ix1 - ix0 - 2 * pad))
        ys.append(baseline)
    return (ix0, iy0, ix1, iy1), to_column_table({"x": xs, "y": ys})


def build():
    rows, xlim, ylim = _ridge_frame()
    (ix0, iy0, ix1, iy1), inset_data = _inset_frame(xlim, ylim)

    figure = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="group"))
        + geom_polygon(colour="white", linewidth=0.3)
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )

    # 内嵌小图的底框（先框后曲线，曲线压在框上）。
    figure = figure + annotate(
        "rect",
        xmin=ix0,
        xmax=ix1,
        ymin=iy0,
        ymax=iy1,
        fill=BOX_FILL,
        colour=BOX_EDGE,
        linewidth=0.3,
    )
    figure = figure + geom_polygon(
        aes(x="x", y="y"),
        data=inset_data,
        inherit_aes=False,
        fill=PALETTE["2024"],
        colour="white",
        linewidth=0.3,
    )

    # μ 标注：竖排在标签带左侧（B3-RICH 富文本 runs：粗体年份 + 彩色 μ 值）。
    peaks = {name: statistics.fmean(values) for name, values in GROUPS.items()}
    for index, (name, mean) in enumerate(peaks.items()):
        figure = figure + annotate(
            "text",
            x=xlim[0] + 0.05,
            y=4.35 + index * 0.35,
            label=f'**{name}** <span style="color:{PALETTE[name]}">μ {mean:.1f}</span>',
            size=6.0,
            **{"size.unit": "pt"},
            colour=INK,
            hjust=0.0,
            rich=True,
        )

    # R² 标注（上标走富文本 runs）。
    figure = figure + annotate(
        "text",
        x=ix0,
        y=4.35,
        label="**R<sup>2</sup>** = 0.93",
        size=7.0,
        **{"size.unit": "pt"},
        colour=INK,
        hjust=0.0,
        rich=True,
    )

    # 内嵌小图的小标题。
    figure = figure + annotate(
        "text",
        x=(ix0 + ix1) / 2.0,
        y=iy1 - 0.14,
        label="**2024** detail",
        size=5.0,
        **{"size.unit": "pt"},
        colour=INK,
        hjust=0.5,
        rich=True,
    )
    return {"plot": figure, "size": SIZE}