"""SRplot 复刻：气球图（balloon plot，页面 048）。

源：https://www.bioinformatics.com.cn/plot_basic_ballon_plot_048_en
页面不公开源码；按页面内嵌 demo 数据（048_ballon_sample_data.xlsx：
14 基因 × 6 列 A-1/A-2/A-3/B-1/B-2/B-3）与表单默认值还原。页面简介
「Ballons size and colors were used to show the values」，ref ggpubr。

口径（表单默认值）：

- 图幅 4 × 5 in（figure width 4.0 / height 5.0 默认值）。
- 气泡形状 circle（shape 单选默认 pch 21：可填充圆），边框色 #000000
  （border color 默认值）。
- 大小映射数值 value：bubble size min 1 / max 10 → scale_size range
  (1.0, 10.0)。
- 填充色映射同一 value：表单三色 lower #F5F6C7 / middle #3DA9B7 /
  higher #2A3B7C，midpoint 取数据范围中点 6.49（值域 1.2–11.78）；
  图例标题 "value"（表单 legend title 默认值）。
- 坐标轴：x 为列名 A-1…B-3、y 为基因名 gene1…gene14（gene1 在最上）；
  离散轴按字母序重排会错位（SIL-1098 口径），两轴都用数值序号钉住
  顺序 + breaks/labels 还原名字。页面无轴标题字段，labs(x=None, y=None)。
- theme_bw，去掉面板网格（气球图惯例，T3 口径见 meta.notes）；
  刻度/图例文字 12 pt（ticks fontsize / legend fontsize 默认值）。

数据内联（页面 demo 值四舍五入到 2 位小数，消除 xlsx 浮点噪声），
浏览器编辑器不读磁盘。
"""

from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    guides,
    labs,
    scale_fill_gradient2,
    scale_size_continuous,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_text, theme
from ggio.frame import to_column_table

#: 4 × 5 in（页面表单默认 figure width / height）。
SIZE = [4.0, 5.0]

#: 列名（demo 表头，输入框第 2–7 列）。
COLUMNS = ["A-1", "A-2", "A-3", "B-1", "B-2", "B-3"]

#: 基因名（demo 第 1 列，行序即 y 轴自上而下顺序）。
GENES = [
    "gene1",
    "gene2",
    "gene3",
    "gene4",
    "gene5",
    "gene6",
    "gene7",
    "gene8",
    "gene9",
    "gene10",
    "gene11",
    "gene12",
    "gene13",
    "gene14",
]

#: 页面 demo 数据（048_ballon_sample_data.xlsx）：14 × 6，行序 = GENES。
MATRIX = [
    [5.7, 11.7, 9.9, 5.7, 4.5, 3.2],
    [9.43, 10.67, 9.39, 3.4, 2.5, 2.3],
    [10.59, 9.89, 8.5, 4.2, 5.75, 2.5],
    [10.38, 10.2, 8.5, 5.1, 2.8, 2.4],
    [5.75, 10.85, 10.9, 3.9, 4.2, 2.8],
    [9.82, 10.45, 8.5, 2.5, 3.4, 3.5],
    [8.9, 11.02, 10.33, 5.75, 2.4, 5.75],
    [10.59, 10.67, 9.94, 6.55, 5.75, 5.55],
    [2.5, 5.2, 3.5, 9.21, 9.76, 11.47],
    [3.5, 4.2, 2.5, 9.21, 11.78, 5.75],
    [4.5, 3.2, 2.7, 9.89, 10.72, 8.81],
    [3.5, 2.2, 1.9, 10.85, 9.76, 9.73],
    [3.5, 4.2, 3.5, 11.33, 9.76, 10.49],
    [5.1, 1.2, 5.75, 11.22, 9.76, 8.81],
]

#: 表单默认填充三色（lower / middle / higher）。
COLOR_LOWER = "#F5F6C7"
COLOR_MIDDLE = "#3DA9B7"
COLOR_HIGHER = "#2A3B7C"

#: 表单 bubble size min / max 默认值。
SIZE_RANGE = (1.0, 10.0)

_FLAT_VALUES = [value for row in MATRIX for value in row]
#: 渐变 midpoint：数据范围中点（表单未给 midpoint 字段）。
MIDPOINT = (min(_FLAT_VALUES) + max(_FLAT_VALUES)) / 2


def build():
    # 第一行 gene1 在最上面：y 用「行数 - 1 - 行号」钉住自上而下顺序。
    xs: list[float] = []
    ys: list[float] = []
    values: list[float] = []
    for row_index, row in enumerate(MATRIX):
        y = float(len(GENES) - 1 - row_index)
        for col_index, value in enumerate(row):
            xs.append(float(col_index))
            ys.append(y)
            values.append(value)
    data = {"x": xs, "y": ys, "value": values}
    figure = (
        ggplot(to_column_table(data), aes(x="x", y="y"))
        + geom_point(
            mapping=aes(size="value", fill="value"),
            shape=21,
            colour="#000000",
        )
        + scale_x_continuous(
            breaks=[float(index) for index in range(len(COLUMNS))],
            labels=COLUMNS,
        )
        + scale_y_continuous(
            breaks=[float(index) for index in range(len(GENES))],
            labels=list(reversed(GENES)),
        )
        + scale_size_continuous(range=SIZE_RANGE)
        + scale_fill_gradient2(
            name="value",
            low=COLOR_LOWER,
            mid=COLOR_MIDDLE,
            high=COLOR_HIGHER,
            midpoint=MIDPOINT,
        )
        + labs(x=None, y=None)
        # 大小与填充映射同一 value：页面只有一个图例字段（legend title
        # = "value"），抑制 size 图例、保留填充图例（T3 口径，meta.notes）。
        + guides(size="none")
        + theme_bw()
        + theme(
            **{
                "panel.grid": element_blank(),
                "axis.text": element_text(size=12),
                "legend.text": element_text(size=12),
                "legend.title": element_text(size=12),
            }
        )
    )
    return {"plot": figure, "size": SIZE}