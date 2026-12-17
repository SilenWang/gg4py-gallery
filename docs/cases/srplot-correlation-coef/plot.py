"""SRplot 复刻：相关系数图（corrplot 风格相关矩阵，页面 082）。

源：https://www.bioinformatics.com.cn/plot_basic_corrplot_corrlation_plot_082_en
页面不公开源码；按页面内嵌 demo 数据（082_sample_data_en.xlsx：mtcars
32 行 × 11 列）与表单默认值还原。页面简介「Using matrix to show
correlation coefficient」，即 corrplot 包形态。

口径（表单默认值）：

- 图幅 6 × 6 in（figure width / height 默认 6.0）。
- 相关方法 pearson（默认），数值保留 2 位小数（corr_number 默认 2）。
- 矩阵形状 full（默认，11 × 11 全矩阵），method = circle（默认）：
  每格一个圆，半径 ∝ |r|（|r| = 1 时半径 0.48 格，60 段折线离散），
  填充色映射 r，格内叠加相关系数文本。
- 填充色：表单三色 lower #69011F（负）/ middle #FFFFFF（0）/
  higher #053061（正），midpoint 0、limits (-1, 1)。
- 不出图例（corrplot 形态无图例；表单亦无图例字段）。
- 变量名走坐标轴文本（左 = 行名、下 = 列名，corrplot 默认方位），
  无刻度线、无网格（theme_minimal 去网格/刻度）。
- 相关系数文本黑色（corrplot addCoef.col 默认口径）、3.5 mm（表单
  label_size = 0.8 为相对值，换算成固定字号，T3 口径见 meta.notes）。

相关矩阵数据侧预计算（内核无统计节点，SIL-1196 判定「数据侧可预
计算」）：demo 即 mtcars，11 × 11 Pearson 矩阵按页面 demo 原值算好
（6 位小数）内联在 CORR；圆几何在 build() 里由 r 现算（确定性）。
数据内联，浏览器编辑器不读磁盘。
"""

import math

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    guides,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 6 × 6 in（页面表单默认 figure width / height）。
SIZE = [6.0, 6.0]

#: demo 变量名（082_sample_data_en.xlsx 表头，即 mtcars 的 11 列，原序）。
VARIABLES = [
    "mpg", "cyl", "disp", "hp", "drat", "wt", "qsec", "vs", "am", "gear", "carb",
]

#: 页面 demo（mtcars，32 行）数据侧预计算的 11 × 11 Pearson 相关矩阵
#: （6 位小数；行序 = VARIABLES，CORR[i][j] = 变量 i 与 j 的 r）。
CORR = [
    [1, -0.852162, -0.847551, -0.776168, 0.681172, -0.867659, 0.418684, 0.664039, 0.599832, 0.480285, -0.550925],
    [-0.852162, 1, 0.902033, 0.832447, -0.699938, 0.782496, -0.591242, -0.810812, -0.522607, -0.492687, 0.526988],
    [-0.847551, 0.902033, 1, 0.790949, -0.710214, 0.88798, -0.433698, -0.710416, -0.591227, -0.555569, 0.394977],
    [-0.776168, 0.832447, 0.790949, 1, -0.448759, 0.658748, -0.708223, -0.723097, -0.243204, -0.125704, 0.749812],
    [0.681172, -0.699938, -0.710214, -0.448759, 1, -0.712441, 0.091205, 0.440278, 0.712711, 0.69961, -0.09079],
    [-0.867659, 0.782496, 0.88798, 0.658748, -0.712441, 1, -0.174716, -0.554916, -0.692495, -0.583287, 0.427606],
    [0.418684, -0.591242, -0.433698, -0.708223, 0.091205, -0.174716, 1, 0.744535, -0.229861, -0.212682, -0.656249],
    [0.664039, -0.810812, -0.710416, -0.723097, 0.440278, -0.554916, 0.744535, 1, 0.168345, 0.206023, -0.569607],
    [0.599832, -0.522607, -0.591227, -0.243204, 0.712711, -0.692495, -0.229861, 0.168345, 1, 0.794059, 0.057534],
    [0.480285, -0.492687, -0.555569, -0.125704, 0.69961, -0.583287, -0.212682, 0.206023, 0.794059, 1, 0.274073],
    [-0.550925, 0.526988, 0.394977, 0.749812, -0.09079, 0.427606, -0.656249, -0.569607, 0.057534, 0.274073, 1],
]

#: 表单默认填充三色（lower 负 / middle 0 / higher 正）。
COLOR_LOWER = "#69011F"
COLOR_MIDDLE = "#FFFFFF"
COLOR_HIGHER = "#053061"

#: 圆的折线段数（与姊妹 case gallery-correlogram-corrgram 的 60 段同口径）。
CIRCLE_SEGMENTS = 60
#: |r| = 1 时的圆半径（格边长单位；格子边长 1，corrplot 满格圆口径取 0.48）。
CIRCLE_RADIUS = 0.48
#: 相关系数文本：黑色（corrplot addCoef.col 默认口径），3.5 mm。
TEXT_INK = "#000000"
TEXT_SIZE_MM = 3.5


def _circle_points(cx: float, cy: float, radius: float) -> list[tuple[float, float]]:
    """以 (cx, cy) 为心、radius 为半径的 60 段圆折线（多边形自动闭合）。"""
    angles = [
        2.0 * math.pi * index / CIRCLE_SEGMENTS for index in range(CIRCLE_SEGMENTS)
    ]
    return [
        (cx + radius * math.cos(angle), cy + radius * math.sin(angle))
        for angle in angles
    ]


def build():
    n = len(VARIABLES)
    # 行 i 在上、列 j 在左：格子 (i, j) 中心 (j + 0.5, n - i - 0.5)。
    circles: dict[str, list] = {"x": [], "y": [], "group": [], "r": []}
    texts: dict[str, list] = {"x": [], "y": [], "label": []}
    for row in range(n):
        cy = n - row - 0.5
        for col in range(n):
            value = float(CORR[row][col])
            cx = col + 0.5
            group = row * n + col
            radius = CIRCLE_RADIUS * abs(value)
            for px, py in _circle_points(cx, cy, radius):
                circles["x"].append(px)
                circles["y"].append(py)
                circles["group"].append(group)
                circles["r"].append(value)
            texts["x"].append(cx)
            texts["y"].append(cy)
            texts["label"].append(f"{value:.2f}")
    positions = [index + 0.5 for index in range(n)]
    layers = (
        ggplot()
        + geom_polygon(
            data=to_column_table(circles),
            mapping=aes(x="x", y="y", group="group", fill="r"),
        )
        + geom_text(
            data=to_column_table(texts),
            mapping=aes(x="x", y="y", label="label"),
            colour=TEXT_INK,
            size=TEXT_SIZE_MM,
        )
        + scale_fill_gradient2(
            low=COLOR_LOWER,
            mid=COLOR_MIDDLE,
            high=COLOR_HIGHER,
            midpoint=0.0,
            limits=(-1.0, 1.0),
        )
        + scale_x_continuous(
            breaks=positions,
            labels=VARIABLES,
            limits=(0.0, float(n)),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(
            breaks=positions,
            labels=list(reversed(VARIABLES)),
            limits=(0.0, float(n)),
            expand=(0.0, 0.0),
        )
        + coord_fixed()
        + theme_minimal()
        + theme(
            **{
                "panel.grid": element_blank(),
                "axis.ticks": element_blank(),
            }
        )
        # corrplot 形态无图例。
        + guides(fill="none")
    )
    return {"plot": layers, "size": list(SIZE)}