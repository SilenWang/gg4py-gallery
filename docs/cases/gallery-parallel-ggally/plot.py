"""图形示例：平行坐标图（GGally `ggparcoord()` 复刻，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/parallel-plot-ggally.html
「Most basic」一节：`ggparcoord(iris, columns = 1:4, groupColumn = 5)`——
iris 的 4 个数值变量各占一条纵轴，150 个观测每个画一条折线，按 Species 着色。

口径（SIL-1248 seq 161，「缺统计节点 / 数据侧可预计算」）：

- 内核没有平行坐标专用节点，缩放与摆轴在数据侧预计算：每变量 z 标准化
  （`ggparcoord()` 默认 `scale = "std"`：减均值除以标准差），长表按
  「观测 × 轴」展开，x 轴位置 1..4 对应四个变量。
- 着色走 ggplot2 默认 hue 离散色板（gg4py `hue_pal` 与 R 逐字节一致），
  Species 三水平 setosa / versicolor / virginica。
- T3 降级（SIL-1248 report §4.1）：只复刻 basic 例的静态折线 + 纵轴；
  页面其余的 viridis 配色 / `showPoints` 点 / 高亮组 / 四种 scale 对比图
  不复刻；ggparcoord 纵轴上的小刻度记号也不画（轴用 geom_segment 画出）。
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
from ggcore.theme import theme_grey
from ggio.frame import to_column_table

SIZE = [7.2, 5.4]

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")

#: 纵轴范围：四变量 z 值的全距再留一点边距（min -2.43 / max 3.08）。
Y_LIM = (-2.6, 3.3)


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
    table = to_column_table({"axis": axis, "value": value, "obs": obs, "species": species})
    axes = assemble_table(
        {
            "x": [float(j + 1) for j in range(len(VARIABLES))],
            "y": [Y_LIM[0]] * len(VARIABLES),
            "xend": [float(j + 1) for j in range(len(VARIABLES))],
            "yend": [Y_LIM[1]] * len(VARIABLES),
        }
    )
    figure = (
        ggplot(table, aes(x="axis", y="value", group="obs", colour="species"))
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
        + scale_y_continuous(limits=Y_LIM, expand=(0.0, 0.0))
        + labs(x="", y="")
        + theme_grey(base_size=10)
    )
    return {"plot": figure, "size": SIZE}
