"""图形示例：平行坐标图（SBIM Graph Gallery「Customized chart」复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/parallel_plot/2_parallel.html
页面原始代码：
`ggparcoord(columns = 1:4, groupColumn = 5, order = "anyClass", showPoints = TRUE,
title = "Parallel Coordinate Plot for the Iris Data", alphaLines = 0.3) +
scale_color_viridis(discrete = TRUE) + theme_ipsum() +
theme(plot.title = element_text(size = 10))`

复刻口径（对照 ggparcoord 源码语义，全部数据侧预计算）：

- `order = "anyClass"`：轴序不是原始列序，而是对每个变量算「该类 vs 其余」的
  单变量 F 统计量（`lm(x ~ factor(类别 == 该类))` 的 F），取每变量跨类最大 F，
  按最大 F 降序排轴。此处用纯 Python 复算 F（不硬编码轴序）。
- 默认 `scale = "std"`：每变量 z 标准化（减均值除以样本标准差，分母 n-1）。
- `showPoints = TRUE`：每个观测在每个变量位置画一个点（ggparcoord 用裸
  `geom_point()`，不透明；内核点默认尺寸与 ggplot2 或有细微差别）。
- `alphaLines = 0.3`：折线 `geom_line(alpha = 0.3)`；ggparcoord 非 spline 分支
  线宽用 ggplot2 默认（0.5）。
- ggparcoord 内部总追加 `labs(x = "variable", y = "value")` 且从不设 y 轴范围；
  y 轴即 ggplot2 默认连续轴对数据全距两端各留 5% 边距（数据侧算好后以
  `scale_y_continuous(limits=…, expand=(0,0))` 固定）。
- `theme_ipsum()` 按仓库既有口径降级为 `theme_minimal()`（见 notes）。
- iris 数据由 `ggio.datasets.load_dataset("iris")` 提供（150 行，R 列名）。
"""

from gg4py.datasets import load_dataset
from ggcore.layout import assemble_table
from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_colour_viridis_d,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")


def _anyclass_order(raw: dict[str, list[float]], species: list[str], n: int) -> tuple[str, ...]:
    """ggparcoord `order = "anyClass"` 的轴序：每变量取「该类 vs 其余」单变量 F 的
    跨类最大值，按最大 F 降序。F = SSB / (SSW / (n - 2))，SSB 为两组均值差平方和，
    SSW 为组内离差平方和（与 `lm(x ~ factor(类别 == 该类))` 的 F 一致）。"""
    classes = sorted(set(species))
    max_f: dict[str, float] = {}
    for name in VARIABLES:
        column = raw[name]
        overall_mean = sum(column) / n
        best = 0.0
        for cls in classes:
            inside = [value for value, label in zip(column, species) if label == cls]
            outside = [value for value, label in zip(column, species) if label != cls]
            count_in = len(inside)
            count_out = len(outside)
            mean_in = sum(inside) / count_in
            mean_out = sum(outside) / count_out
            ssb = count_in * (mean_in - overall_mean) ** 2 + count_out * (
                mean_out - overall_mean
            ) ** 2
            ssw = sum((value - mean_in) ** 2 for value in inside) + sum(
                (value - mean_out) ** 2 for value in outside
            )
            best = max(best, ssb / (ssw / (n - 2)))
        max_f[name] = best
    return tuple(sorted(VARIABLES, key=lambda name: -max_f[name]))


def build():
    iris = load_dataset("iris")
    n = iris.nrows
    raw = {name: [float(value) for value in iris.column(name).values] for name in VARIABLES}
    species_values = [str(value) for value in iris.column("Species").values]
    order = _anyclass_order(raw, species_values, n)
    # 数据侧预计算：每变量 z 标准化（ggparcoord 默认 scale = "std"）。
    stats = {}
    for name in VARIABLES:
        column = raw[name]
        mean = sum(column) / n
        sd = (sum((value - mean) ** 2 for value in column) / (n - 1)) ** 0.5
        stats[name] = (mean, sd)
    axis: list[float] = []
    value: list[float] = []
    obs: list[int] = []
    species: list[str] = []
    for i in range(n):
        for j, name in enumerate(order):
            mean, sd = stats[name]
            axis.append(float(j + 1))
            value.append((raw[name][i] - mean) / sd)
            obs.append(i)
            species.append(species_values[i])
    # ggparcoord 不设 y 轴范围：ggplot2 默认连续轴对全距两端各留 5% 边距。
    low = min(value)
    high = max(value)
    pad = 0.05 * (high - low)
    y_lim = (low - pad, high + pad)
    table = to_column_table({"axis": axis, "value": value, "obs": obs, "Species": species})
    axes = assemble_table(
        {
            "x": [float(j + 1) for j in range(len(order))],
            "y": [y_lim[0]] * len(order),
            "xend": [float(j + 1) for j in range(len(order))],
            "yend": [y_lim[1]] * len(order),
        }
    )
    figure = (
        ggplot(table, aes(x="axis", y="value", group="obs", colour="Species"))
        + geom_segment(
            data=axes,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#999999",
            linewidth=0.5,
            inherit_aes=False,
        )
        + geom_line(linewidth=0.5, alpha=0.3)
        + geom_point()
        + scale_colour_viridis_d()
        + scale_x_continuous(
            breaks=(1.0, 2.0, 3.0, 4.0),
            labels=order,
            limits=(0.55, 4.45),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=y_lim, expand=(0.0, 0.0))
        + labs(title="Parallel Coordinate Plot for the Iris Data", x="variable", y="value")
        + theme_minimal()
        + theme(**{"plot.title": element_text(size=10)})
    )
    return {"plot": figure, "size": SIZE}