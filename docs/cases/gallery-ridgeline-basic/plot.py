"""图形示例：山脊图（density 多边形按组加 y 偏移，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/294-basic-ridgeline-plot.html
原页用 ggridges 的 `geom_density_ridges()` 画 diamonds 按 cut 分组的密度山脊。

口径（SIL-1248 seq 11，内核证据 `examples/sil1209/eq_geoms.py` 的 `plot_11()`，
等价 geom 写法，check 通过 + ggsave 重绘 SVG/PNG）：不引入 ggridges，每组的
密度曲线闭合到自己的基线，4 个 `geom_polygon` 叠成山脊；KDE 用固定带宽的
高斯核，样本是确定性的正态分位点（`statistics.NormalDist.inv_cdf`，无随机数，
跨平台一致）。T3 兜底：只承诺形状与布局，不与 ggridges 逐像素对拍。
"""

import math
import statistics

from ggcore.plot import (
    aes,
    geom_polygon,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 发色顺序与内核 sil1209 产线同规则（超出调色板长度时循环）。
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6"]

SIZE = [4, 3]


def normal_samples(count: int, mean: float, sd: float) -> list[float]:
    """确定性的正态分位点样本（无随机数，跨平台一致）。"""
    dist = statistics.NormalDist()
    return [mean + sd * dist.inv_cdf((index + 0.5) / count) for index in range(count)]


def palette_for(keys) -> dict[str, str]:
    """按给定顺序发色；超过调色板长度时循环。"""
    ordered = list(keys)
    return {key: PALETTE[index % len(PALETTE)] for index, key in enumerate(ordered)}


def _linspace(low: float, high: float, count: int) -> list[float]:
    if count <= 1:
        return [low]
    step = (high - low) / (count - 1)
    return [low + step * index for index in range(count)]


def _kde(samples: list[float], grid: list[float], bandwidth: float) -> list[float]:
    """高斯核密度（固定带宽）。"""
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


def ridge_rows(groups: dict[str, list[float]], *, spacing: float, peak: float, grid_count: int = 96, bandwidth_scale: float = 0.9):
    """每组密度多边形（正向密度 + 反向基线），按组加 y 偏移。"""
    low = min(min(values) for values in groups.values()) - 0.35
    high = max(max(values) for values in groups.values()) + 0.35
    grid = _linspace(low, high, grid_count)
    rows: dict[str, list] = {"x": [], "y": [], "group": []}
    for index, (name, values) in enumerate(groups.items()):
        bandwidth = max(0.18, bandwidth_scale * statistics.pstdev(values))
        density = _kde(values, grid, bandwidth)
        top = max(density)
        base = index * spacing
        for point, value in zip(grid, density, strict=True):
            rows["x"].append(point)
            rows["y"].append(base + value / top * peak)
            rows["group"].append(name)
        for point in reversed(grid):
            rows["x"].append(point)
            rows["y"].append(base)
            rows["group"].append(name)
    y_low = min(rows["y"]) - 0.12
    y_high = max(rows["y"]) + 0.12
    # 端点留 1e-9：linspace 的最后一个点可能比 bounds 高 1 ulp，被 scale 当越界删掉。
    return rows, (low - 1e-9, high + 1e-9), (y_low, y_high)


GROUPS = {
    "setosa": normal_samples(20, 3.2, 0.55),
    "versicolor": normal_samples(20, 4.6, 0.75),
    "virginica": normal_samples(20, 6.1, 0.60),
    "other": normal_samples(20, 7.4, 0.85),
}

FILLS = palette_for(GROUPS)


def build():
    rows, xlim, ylim = ridge_rows(GROUPS, spacing=1.0, peak=1.05)
    p = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="group"))
        + geom_polygon(colour="black", linewidth=0.3)
        + scale_fill_manual(values=FILLS)
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}