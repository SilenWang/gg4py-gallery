"""Part of a whole / 圆环图：`geom_rect()` + `coord_polar()` 的甜甜圈图。

复刻自 R Graph Gallery「Donut chart with ggplot2」的 Customization 一节
（https://r-graph-gallery.com/128-ring-or-donut-plot.html）：堆叠矩形转极坐标，
`xlim` 的左侧留白决定中间孔洞的大小，标签放在环上。

R 侧逻辑：

    data$fraction <- data$count / sum(data$count)
    data$ymax <- cumsum(data$fraction)
    data$ymin <- c(0, head(data$ymax, n = -1))
    ggplot(data, aes(ymax = ymax, ymin = ymin, xmax = 4, xmin = 3, fill = category)) +
      geom_rect() +
      geom_text(x = 2, aes(y = labelPosition, label = label, color = category), size = 6) +
      scale_fill_brewer(palette = 3) +
      scale_color_brewer(palette = 3) +
      coord_polar(theta = "y") +
      xlim(c(-1, 4)) +
      theme_void() +
      theme(legend.position = "none")
"""

from ggcore.plot import (
    aes,
    coord_polar,
    geom_rect,
    geom_text,
    ggplot,
    scale_color_brewer,
    scale_fill_brewer,
    scale_x_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

DATA = {
    "category": ["A", "B", "C"],
    "count": [10, 60, 30],
    "fraction": [0.1, 0.6, 0.3],
    "ymax": [0.1, 0.7, 1.0],
    "ymin": [0.0, 0.1, 0.7],
    "label_position": [0.05, 0.4, 0.85],
    "label": ["A\nvalue: 10", "B\nvalue: 60", "C\nvalue: 30"],
}

SIZE = [6, 6]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(ymax="ymax", ymin="ymin", xmax=4, xmin=3, fill="category"),
        )
        + geom_rect(colour="white", linewidth=0.5)
        + geom_text(
            aes(y="label_position", label="label", color="category"),
            x=2,
            size=4.5,
        )
        + scale_fill_brewer(palette="Set2")
        + scale_color_brewer(palette="Set2")
        + scale_x_continuous(limits=(-1, 4), expand=(0, 0))
        + coord_polar(theta="y")
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
