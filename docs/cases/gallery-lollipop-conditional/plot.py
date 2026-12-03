"""Ranking / 条件配色的棒棒糖图：正弦序列按正负分色。

复刻自 R Graph Gallery「Lollipop chart with conditional color」
（https://r-graph-gallery.com/302-lollipop-chart-with-conditional-color.html）：
数据是 `sin(x) + rnorm(100, sd = 0.2)`，新增一列 `ifelse(y > 0, "type1", "type2")`
交给 `color` 映射；`geom_segment()` 的杆按条件上色，`theme_light()` 去边框。

示例数据固定为种子 20261124 抽出的 100 个点。

R 侧逻辑：

    x <- seq(0, 2 * pi, length.out = 100)
    data <- data.frame(x = x, y = sin(x) + rnorm(100, sd = 0.2)) |>
      mutate(mycolor = ifelse(y > 0, "type1", "type2"))
    ggplot(data, aes(x = x, y = y)) +
      geom_segment(aes(x = x, xend = x, y = 0, yend = y, color = mycolor),
                   size = 1.3, alpha = 0.9) +
      theme_light() +
      theme(legend.position = "none", panel.border = element_blank())
"""

from ggcore.plot import (
    aes,
    geom_linerange,
    ggplot,
    scale_colour_manual,
    theme_light,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

DATA = {
    "x": [
        0.000, 0.063, 0.127, 0.190, 0.254, 0.317, 0.381, 0.444, 0.508, 0.571,
        0.635, 0.698, 0.762, 0.825, 0.889, 0.952, 1.015, 1.079, 1.142, 1.206,
        1.269, 1.333, 1.396, 1.460, 1.523, 1.587, 1.650, 1.714, 1.777, 1.841,
        1.904, 1.967, 2.031, 2.094, 2.158, 2.221, 2.285, 2.348, 2.412, 2.475,
        2.539, 2.602, 2.666, 2.729, 2.793, 2.856, 2.919, 2.983, 3.046, 3.110,
        3.173, 3.237, 3.300, 3.364, 3.427, 3.491, 3.554, 3.618, 3.681, 3.745,
        3.808, 3.871, 3.935, 3.998, 4.062, 4.125, 4.189, 4.252, 4.316, 4.379,
        4.443, 4.506, 4.570, 4.633, 4.697, 4.760, 4.823, 4.887, 4.950, 5.014,
        5.077, 5.141, 5.204, 5.268, 5.331, 5.395, 5.458, 5.522, 5.585, 5.649,
        5.712, 5.775, 5.839, 5.902, 5.966, 6.029, 6.093, 6.156, 6.220, 6.283,
    ],
    "y": [
        0.098, 0.020, 0.385, 0.155, 0.120, 0.346, 0.358, 0.419, 0.523, 0.384,
        1.308, 0.731, 0.718, 0.497, 0.833, 0.824, 1.014, 1.293, 1.214, 1.127,
        0.770, 0.877, 1.008, 1.284, 0.818, 1.343, 0.817, 0.825, 0.778, 0.422,
        0.583, 1.002, 0.945, 0.823, 0.890, 0.639, 0.510, 1.114, 0.729, 0.579,
        0.517, 0.719, 0.702, 0.252, 0.697, 0.065, 0.049, 0.193, 0.716, 0.184,
        -0.261, 0.131, -0.367, -0.427, -0.472, -0.379, -0.335, -0.567, -0.314, -0.663,
        -0.287, -0.445, -1.098, -0.735, -0.577, -0.664, -0.857, -0.903, -1.171, -0.724,
        -1.064, -0.949, -1.043, -0.776, -1.236, -0.939, -1.110, -1.012, -1.081, -1.017,
        -0.828, -0.989, -0.631, -0.998, -0.705, -0.537, -0.378, -0.825, -0.456, -0.388,
        -0.294, -0.617, -0.558, -0.317, -0.194, -0.422, -0.262, -0.399, -0.289, -0.189,
    ],
}

DATA["mycolor"] = ["type1" if value > 0 else "type2" for value in DATA["y"]]
# 杆的起点：R 原文的 `y = 0`。
DATA["zero"] = [0.0] * len(DATA["y"])

SIZE = [8, 5]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(x="x", y="y", ymin="zero", ymax="y", colour="mycolor"),
        )
        + geom_linerange(linewidth=1.3, alpha=0.9)
        + scale_colour_manual(values={"type1": "#F8766D", "type2": "#00BFC4"})
        + theme_light()
        + theme(
            **{
                "legend.position": "none",
                "panel.border": element_blank(),
            }
        )
    )
    return {"plot": p, "size": SIZE}
