"""Ranking / 横向棒棒糖图：`theme_light()` + 横向坐标的成品样式。

复刻自 R Graph Gallery「Custom lollipop chart」的 Horizontal version 一节
（https://r-graph-gallery.com/301-custom-lollipop-chart.html）：浅蓝杆 + 蓝色圆点，
`theme_light()` 去掉主网格与面板边框，长标签横着读。原文用 `coord_flip()` 把
分类轴翻到 y；这里直接按横版映射（`xmin` / `xmax` 是长度轴），出图一致。

R 侧逻辑：

    ggplot(data, aes(x = x, y = y)) +
      geom_segment(aes(x = x, xend = x, y = 0, yend = y), color = "skyblue") +
      geom_point(color = "blue", size = 4, alpha = 0.6) +
      theme_light() +
      coord_flip() +
      theme(panel.grid.major.y = element_blank(),
            panel.border = element_blank(),
            axis.ticks.y = element_blank())
"""

from ggcore.plot import (
    aes,
    geom_linerange,
    geom_point,
    ggplot,
    scale_x_continuous,
    theme_light,
)
from ggcore.theme import element_blank, margin, theme
from ggio.frame import to_column_table

DATA = {
    "x": [chr(code) for code in range(ord("A"), ord("Z") + 1)],
    "y": [
        0.657, 0.510, 0.799, 0.816, 2.344, 1.125, 1.360, 0.081, 0.399, 0.208,
        2.763, 1.093, 1.212, 1.537, 2.150, 1.227, 0.255, 1.309, 1.067, 0.926,
        1.268, 0.332, 1.089, 0.363, 0.383, 0.100,
    ],
    # 杆的起点：R 原文的 `y = 0`。
    "zero": [0.0] * 26,
}

SIZE = [8, 6]


def build():
    table = to_column_table(DATA)
    p = (
        ggplot(table)
        # 横版：类别在 y，长度轴在 x。
        + geom_linerange(
            mapping=aes(y="x", xmin="zero", xmax="y"),
            colour="skyblue",
            linewidth=0.9,
        )
        + geom_point(
            mapping=aes(x="y", y="x"),
            colour="blue",
            size=4,
            alpha=0.6,
        )
        + scale_x_continuous(limits=(0, 3), expand=(0, 0.05))
        + theme_light()
        + theme(
            **{
                "panel.grid.major.y": element_blank(),
                "panel.border": element_blank(),
                "axis.ticks.y": element_blank(),
                # 底部 x 轴标题与左侧 y 轴标题都需要留边距，避免贴边/压刻度。
                "plot.margin": margin(10, 15, 30, 40),
            }
        )
    )
    return {"plot": p, "size": SIZE}
