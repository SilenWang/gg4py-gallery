"""Ranking / 变宽条形图：柱宽表示样本量，用 `geom_rect()` 手工摆位置。

复刻自 R Graph Gallery「Barplot with variable width - ggplot2」
（https://r-graph-gallery.com/81-barplot-with-variable-width.html）。R 侧用
`cumsum()` 算出每根柱的左右边界：

    data <- data.frame(
      group = c("A ", "B ", "C ", "D "),
      value = c(33, 62, 56, 67),
      number_of_obs = c(100, 500, 459, 342)
    )
    data$right <- cumsum(data$number_of_obs) + 30 * (0:(nrow(data) - 1))
    data$left  <- data$right - data$number_of_obs

    ggplot(data, aes(ymin = 0)) +
      geom_rect(aes(xmin = left, xmax = right, ymax = value,
                    colour = group, fill = group)) +
      xlab("number of obs") + ylab("value") +
      theme_ipsum() + theme(legend.position = "none")

`theme_ipsum()` 不是 ggplot2 主包，按批次 1 的做法用本体 `theme_minimal()` 近似。
"""

from ggcore.plot import aes, geom_rect, ggplot, labs, theme_minimal
from ggcore.theme import theme
from ggio.frame import to_column_table

GROUPS = ["A", "B", "C", "D"]
VALUES = [33, 62, 56, 67]
OBS = [100, 500, 459, 342]

#: `right = cumsum(obs) + 30 * (0:3)`，`left = right - obs`（与 R 原文一致）。
RIGHT = [sum(OBS[: index + 1]) + 30 * index for index in range(len(OBS))]
LEFT = [right - obs for right, obs in zip(RIGHT, OBS)]

DATA = {
    "group": GROUPS,
    "xmin": LEFT,
    "xmax": RIGHT,
    "ymin": [0] * len(GROUPS),
    "ymax": VALUES,
}

SIZE = [8, 5]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        )
        + geom_rect(aes(colour="group", fill="group"), linewidth=0.5)
        + labs(x="number of obs", y="value")
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
