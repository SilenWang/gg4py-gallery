"""图形示例：平行坐标图（SBIM Graph Gallery「Basic parallel coordinates chart」复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/parallel_plot/1_parallel.html
页面原始代码：`ggparcoord(data, columns = 1:4, groupColumn = 5) + theme_bw()`——
iris 的 4 个数值变量各占一条纵轴，150 个观测每个画一条折线，按 Species 着色。

复刻口径（对照 ggparcoord 源码语义，全部数据侧预计算）：

- 默认 `scale = "std"`：每变量 z 标准化（减均值除以样本标准差，分母 n-1）。
- 默认 `order = columns`：轴按原始列序 Sepal.Length → Petal.Width。
- ggparcoord 内部总是追加 `labs(x = "variable", y = "value")`；它不设置 y 轴
  范围，y 轴即 ggplot2 默认连续轴对数据全距两端各留 5% 边距（此处数据侧算好
  后以 `scale_y_continuous(limits=…, expand=(0,0))` 固定）。
- x 轴在 R 里是因子离散轴；此处以数值轴 1..4 + breaks/labels + 固定 limits
  复刻（与 gallery-parallel-ggally 同口径）；ggparcoord 纵轴上的小刻度记号不画，
  轴用 geom_segment 画出。
- iris 数据由 `ggio.datasets.load_dataset("iris")` 提供（150 行，R 列名）。
"""

from gg4py.datasets import load_dataset
from ggcore.layout import assemble_table
from ggcore.plot import (
    aes,
    geom_line,
    geom_segment,
    ggplot,
    labs,
    scale_colour_hue,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme_bw
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")


def build():
    iris = load_dataset("iris")
    n = iris.nrows
    raw = {name: [float(value) for value in iris.column(name).values] for name in VARIABLES}
    species_values = [str(value) for value in iris.column("Species").values]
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
        for j, name in enumerate(VARIABLES):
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
            "x": [float(j + 1) for j in range(len(VARIABLES))],
            "y": [y_lim[0]] * len(VARIABLES),
            "xend": [float(j + 1) for j in range(len(VARIABLES))],
            "yend": [y_lim[1]] * len(VARIABLES),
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
        + geom_line(linewidth=0.5)
        + scale_colour_hue()
        + scale_x_continuous(
            breaks=(1.0, 2.0, 3.0, 4.0),
            labels=VARIABLES,
            limits=(0.55, 4.45),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=y_lim, expand=(0.0, 0.0))
        + labs(x="variable", y="value")
        + theme_bw()
    )
    return {"plot": figure, "size": SIZE}