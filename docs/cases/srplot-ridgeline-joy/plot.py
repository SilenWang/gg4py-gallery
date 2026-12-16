"""图形示例：山脊图 joyplot（6 组密度多边形强重叠，SRplot 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_ridgeline_plot_045_en
SRplot「ridgeline plot, joyplot」：两列数据（组名、数值）画彼此重叠的密度
山脊，页面上的 scale 参数控制重叠程度（原页调 ggridges，页面不公开源码）。

口径（SIL-1248 seq 131，内核证据 `examples/sil1209/eq_geoms.py` 的
`plot_131()`，等价 geom 写法，check 通过 + 12 例经 ggsave 重绘 SVG/PNG）：
不引入 ggridges；按内核证据 6 组（g1–g6）各画一条闭合到自己基线的密度
多边形，spacing = 0.72 让相邻山脊强重叠（joyplot 的层叠特征），peak = 1.10，
每组自己的 80 点网格，带宽 0.8 × 组内标准差（下限 0.18）的高斯核；填充用
内核顺序蓝 SEQ_BLUES（#08306B → #C6DBEF 共 6 色）。样本为确定性正态分位点
（`statistics.NormalDist.inv_cdf`，无随机数，跨平台一致）。T3 兜底：只承诺
形状与布局，不与 SRplot 页面逐像素对拍。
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

#: 内核证据的顺序蓝调色板（joyplot 填充，6 组各一色）。
SEQ_BLUES = ["#08306B", "#2171B5", "#4292C6", "#6BAED6", "#9ECAE1", "#C6DBEF"]

SIZE = [4, 3]

#: 与内核证据同口径：6 组，每组 24 个确定性正态分位点（均值, 标准差）。
GROUPS = {
    "g1": (2.0, 0.55),
    "g2": (3.3, 0.65),
    "g3": (4.5, 0.60),
    "g4": (5.7, 0.70),
    "g5": (6.9, 0.60),
    "g6": (8.1, 0.75),
}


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
):
    """每组密度多边形（正向密度 + 反向基线），按组加 y 偏移。

    与内核 `examples/sil1209/eq_geoms.py` 的 `_ridge_polygons` 同算法；
    joyplot 用更小的 spacing（0.72）与更大的 peak（1.10）制造强重叠。
    """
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


def build():
    groups = {name: normal_samples(24, mean, sd) for name, (mean, sd) in GROUPS.items()}
    rows, xlim, ylim = ridge_polygons(
        groups, spacing=0.72, peak=1.10, grid_count=80, bandwidth_scale=0.8
    )
    fills = {name: SEQ_BLUES[index] for index, name in enumerate(GROUPS)}
    p = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="group"))
        + geom_polygon(colour="black", linewidth=0.3)
        + scale_fill_manual(values=fills)
        + scale_x_continuous(limits=xlim, expand=(0.0, 0.0))
        + scale_y_continuous(limits=ylim, expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}