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
- iris 数据 150 行内联在 `DATA_CSV`（公开数据集，seaborn-data 镜像，
  列名改回 R 风格 Sepal.Length 等）。
"""

import csv
from io import StringIO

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
from ggcore.layout import assemble_table
from ggcore.theme import theme_grey
from ggio.frame import to_column_table

SIZE = [7.2, 5.4]

#: iris 150 行（公开数据集，列名改回 R 风格）。
DATA_CSV = """\
Sepal.Length,Sepal.Width,Petal.Length,Petal.Width,Species
5.1,3.5,1.4,0.2,setosa
4.9,3.0,1.4,0.2,setosa
4.7,3.2,1.3,0.2,setosa
4.6,3.1,1.5,0.2,setosa
5.0,3.6,1.4,0.2,setosa
5.4,3.9,1.7,0.4,setosa
4.6,3.4,1.4,0.3,setosa
5.0,3.4,1.5,0.2,setosa
4.4,2.9,1.4,0.2,setosa
4.9,3.1,1.5,0.1,setosa
5.4,3.7,1.5,0.2,setosa
4.8,3.4,1.6,0.2,setosa
4.8,3.0,1.4,0.1,setosa
4.3,3.0,1.1,0.1,setosa
5.8,4.0,1.2,0.2,setosa
5.7,4.4,1.5,0.4,setosa
5.4,3.9,1.3,0.4,setosa
5.1,3.5,1.4,0.3,setosa
5.7,3.8,1.7,0.3,setosa
5.1,3.8,1.5,0.3,setosa
5.4,3.4,1.7,0.2,setosa
5.1,3.7,1.5,0.4,setosa
4.6,3.6,1.0,0.2,setosa
5.1,3.3,1.7,0.5,setosa
4.8,3.4,1.9,0.2,setosa
5.0,3.0,1.6,0.2,setosa
5.0,3.4,1.6,0.4,setosa
5.2,3.5,1.5,0.2,setosa
5.2,3.4,1.4,0.2,setosa
4.7,3.2,1.6,0.2,setosa
4.8,3.1,1.6,0.2,setosa
5.4,3.4,1.5,0.4,setosa
5.2,4.1,1.5,0.1,setosa
5.5,4.2,1.4,0.2,setosa
4.9,3.1,1.5,0.2,setosa
5.0,3.2,1.2,0.2,setosa
5.5,3.5,1.3,0.2,setosa
4.9,3.6,1.4,0.1,setosa
4.4,3.0,1.3,0.2,setosa
5.1,3.4,1.5,0.2,setosa
5.0,3.5,1.3,0.3,setosa
4.5,2.3,1.3,0.3,setosa
4.4,3.2,1.3,0.2,setosa
5.0,3.5,1.6,0.6,setosa
5.1,3.8,1.9,0.4,setosa
4.8,3.0,1.4,0.3,setosa
5.1,3.8,1.6,0.2,setosa
4.6,3.2,1.4,0.2,setosa
5.3,3.7,1.5,0.2,setosa
5.0,3.3,1.4,0.2,setosa
7.0,3.2,4.7,1.4,versicolor
6.4,3.2,4.5,1.5,versicolor
6.9,3.1,4.9,1.5,versicolor
5.5,2.3,4.0,1.3,versicolor
6.5,2.8,4.6,1.5,versicolor
5.7,2.8,4.5,1.3,versicolor
6.3,3.3,4.7,1.6,versicolor
4.9,2.4,3.3,1.0,versicolor
6.6,2.9,4.6,1.3,versicolor
5.2,2.7,3.9,1.4,versicolor
5.0,2.0,3.5,1.0,versicolor
5.9,3.0,4.2,1.5,versicolor
6.0,2.2,4.0,1.0,versicolor
6.1,2.9,4.7,1.4,versicolor
5.6,2.9,3.6,1.3,versicolor
6.7,3.1,4.4,1.4,versicolor
5.6,3.0,4.5,1.5,versicolor
5.8,2.7,4.1,1.0,versicolor
6.2,2.2,4.5,1.5,versicolor
5.6,2.5,3.9,1.1,versicolor
5.9,3.2,4.8,1.8,versicolor
6.1,2.8,4.0,1.3,versicolor
6.3,2.5,4.9,1.5,versicolor
6.1,2.8,4.7,1.2,versicolor
6.4,2.9,4.3,1.3,versicolor
6.6,3.0,4.4,1.4,versicolor
6.8,2.8,4.8,1.4,versicolor
6.7,3.0,5.0,1.7,versicolor
6.0,2.9,4.5,1.5,versicolor
5.7,2.6,3.5,1.0,versicolor
5.5,2.4,3.8,1.1,versicolor
5.5,2.4,3.7,1.0,versicolor
5.8,2.7,3.9,1.2,versicolor
6.0,2.7,5.1,1.6,versicolor
5.4,3.0,4.5,1.5,versicolor
6.0,3.4,4.5,1.6,versicolor
6.7,3.1,4.7,1.5,versicolor
6.3,2.3,4.4,1.3,versicolor
5.6,3.0,4.1,1.3,versicolor
5.5,2.5,4.0,1.3,versicolor
5.5,2.6,4.4,1.2,versicolor
6.1,3.0,4.6,1.4,versicolor
5.8,2.6,4.0,1.2,versicolor
5.0,2.3,3.3,1.0,versicolor
5.6,2.7,4.2,1.3,versicolor
5.7,3.0,4.2,1.2,versicolor
5.7,2.9,4.2,1.3,versicolor
6.2,2.9,4.3,1.3,versicolor
5.1,2.5,3.0,1.1,versicolor
5.7,2.8,4.1,1.3,versicolor
6.3,3.3,6.0,2.5,virginica
5.8,2.7,5.1,1.9,virginica
7.1,3.0,5.9,2.1,virginica
6.3,2.9,5.6,1.8,virginica
6.5,3.0,5.8,2.2,virginica
7.6,3.0,6.6,2.1,virginica
4.9,2.5,4.5,1.7,virginica
7.3,2.9,6.3,1.8,virginica
6.7,2.5,5.8,1.8,virginica
7.2,3.6,6.1,2.5,virginica
6.5,3.2,5.1,2.0,virginica
6.4,2.7,5.3,1.9,virginica
6.8,3.0,5.5,2.1,virginica
5.7,2.5,5.0,2.0,virginica
5.8,2.8,5.1,2.4,virginica
6.4,3.2,5.3,2.3,virginica
6.5,3.0,5.5,1.8,virginica
7.7,3.8,6.7,2.2,virginica
7.7,2.6,6.9,2.3,virginica
6.0,2.2,5.0,1.5,virginica
6.9,3.2,5.7,2.3,virginica
5.6,2.8,4.9,2.0,virginica
7.7,2.8,6.7,2.0,virginica
6.3,2.7,4.9,1.8,virginica
6.7,3.3,5.7,2.1,virginica
7.2,3.2,6.0,1.8,virginica
6.2,2.8,4.8,1.8,virginica
6.1,3.0,4.9,1.8,virginica
6.4,2.8,5.6,2.1,virginica
7.2,3.0,5.8,1.6,virginica
7.4,2.8,6.1,1.9,virginica
7.9,3.8,6.4,2.0,virginica
6.4,2.8,5.6,2.2,virginica
6.3,2.8,5.1,1.5,virginica
6.1,2.6,5.6,1.4,virginica
7.7,3.0,6.1,2.3,virginica
6.3,3.4,5.6,2.4,virginica
6.4,3.1,5.5,1.8,virginica
6.0,3.0,4.8,1.8,virginica
6.9,3.1,5.4,2.1,virginica
6.7,3.1,5.6,2.4,virginica
6.9,3.1,5.1,2.3,virginica
5.8,2.7,5.1,1.9,virginica
6.8,3.2,5.9,2.3,virginica
6.7,3.3,5.7,2.5,virginica
6.7,3.0,5.2,2.3,virginica
6.3,2.5,5.0,1.9,virginica
6.5,3.0,5.2,2.0,virginica
6.2,3.4,5.4,2.3,virginica
5.9,3.0,5.1,1.8,virginica
"""

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")

#: 纵轴范围：四变量 z 值的全距再留一点边距（min -2.43 / max 3.08）。
Y_LIM = (-2.6, 3.3)


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    n = len(rows)
    raw = {name: [float(row[name]) for row in rows] for name in VARIABLES}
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
    for i, row in enumerate(rows):
        for j, name in enumerate(VARIABLES):
            mean, sd = stats[name]
            axis.append(float(j + 1))
            value.append((float(row[name]) - mean) / sd)
            obs.append(i)
            species.append(row["Species"])
    table = to_column_table(
        {"axis": axis, "value": value, "obs": obs, "species": species}
    )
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
