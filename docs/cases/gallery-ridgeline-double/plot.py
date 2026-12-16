"""图形示例：双峰山脊图（每组 2023 / 2024 两条密度多边形错位叠加，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-double-ridgeline-plot.html
原页用 ggridges 的 `geom_ridgeline()` 画美国婴儿名字流行度的演化（女 / 男
两块山脊面板，cowplot 拼版并加大标题与注释）。

口径（SIL-1248 seq 12，内核证据 `examples/sil1209/eq_geoms.py` 的 `plot_12()`，
等价 geom 写法，check 通过 + 12 例经 ggsave 重绘 SVG/PNG）：不引入
ggridges / cowplot；按内核证据每组画两条（2023 / 2024）密度曲线——各自闭合
到自己的基线，2023 / 2024 的样本分别沿 x 轴平移 ∓0.25 / ±0.25，2024 的基线
比 2023 高 0.20，8 个 `geom_polygon` 拼成双峰山脊。KDE 用固定带宽的高斯核
（0.9 × 组内标准差，下限 0.18），每个组-年用自己的 72 点网格；样本为确定性
正态分位点（`statistics.NormalDist.inv_cdf`，无随机数，跨平台一致）。
T3 兜底：只承诺形状与布局，不与 ggridges / cowplot 逐像素对拍。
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

#: 与内核证据同口径：4 组，每组 22 个确定性正态分位点（均值, 标准差）。
GROUPS = {
    "A": (3.4, 0.62),
    "B": (4.8, 0.85),
    "C": (6.3, 0.70),
    "D": (7.6, 0.95),
}

#: 每组两条：2023 / 2024，样本分别沿 x 轴平移 ∓0.25 / ±0.25（内核证据同口径）。
YEARS = (("2023", -0.25), ("2024", 0.25))


def normal_samples(count: int, mean: float, sd: float) -> list[float]:
    """确定性的正态分位点样本（无随机数，跨平台一致）。"""
    dist = statistics.NormalDist()
    return [mean + sd * dist.inv_cdf((index + 0.5) / count) for index in range(count)]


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


def ridge_polygons(
    groups: dict[str, list[float]],
    *,
    spacing: float,
    peak: float,
    grid_count: int = 96,
    bandwidth_scale: float = 0.9,
    base_offsets: dict[str, float] | None = None,
):
    """每组密度多边形（正向密度 + 反向基线），按组加 y 偏移。

    与内核 `examples/sil1209/eq_geoms.py` 的 `_ridge_polygons` 同算法同参数；
    `base_offsets` 显式给每组的基线（双峰山脊用它让 2024 叠在 2023 上方 0.20）。
    """
    low = min(min(values) for values in groups.values()) - 0.35
    high = max(max(values) for values in groups.values()) + 0.35
    grid = _linspace(low, high, grid_count)
    rows: dict[str, list] = {"x": [], "y": [], "group": []}
    for index, (name, values) in enumerate(groups.items()):
        bandwidth = max(0.18, bandwidth_scale * statistics.pstdev(values))
        density = _kde(values, grid, bandwidth)
        top = max(density)
        base = (base_offsets or {}).get(name, index * spacing)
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


def double_ridge():
    """4 组 × 2 年 = 8 个多边形；x / y 界限取各组的并集（内核证据同口径）。"""
    frame: dict[str, list] = {"x": [], "y": [], "group": [], "year": []}
    x_low, x_high = math.inf, -math.inf
    y_low, y_high = math.inf, -math.inf
    for index, (name, (mean, sd)) in enumerate(GROUPS.items()):
        values = normal_samples(22, mean, sd)
        for year, shift in YEARS:
            samples = [value + shift for value in values]
            rows, xlim, ylim = ridge_polygons(
                {name: samples},
                spacing=1.0,
                peak=0.80,
                grid_count=72,
                base_offsets={name: index * 1.0 + (0.0 if year == "2023" else 0.20)},
            )
            frame["x"].extend(rows["x"])
            frame["y"].extend(rows["y"])
            frame["group"].extend([f"{name}-{year}"] * len(rows["x"]))
            frame["year"].extend([year] * len(rows["x"]))
            x_low, x_high = min(x_low, xlim[0]), max(x_high, xlim[1])
            y_low, y_high = min(y_low, ylim[0]), max(y_high, ylim[1])
    return frame, (x_low, x_high), (y_low, y_high)


def build():
    frame, xlim, ylim = double_ridge()
    p = (
        ggplot(to_column_table(frame), aes(x="x", y="y", group="group", fill="year"))
        + geom_polygon(colour="black", linewidth=0.3)
        + scale_fill_manual(values={"2023": PALETTE[0], "2024": PALETTE[1]})
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}