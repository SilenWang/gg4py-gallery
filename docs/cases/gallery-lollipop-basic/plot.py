"""Ranking / 棒棒糖图：最基础的「点 + 杆」条形图。

复刻自 R Graph Gallery「Most basic lollipop plot」
（https://r-graph-gallery.com/300-basic-lollipop-plot.html）：`geom_point()` 画圆点、
`geom_segment()` 从 0 拉一根竖杆。原文数据是 `abs(rnorm(30))`；示例固定为
种子 20261124 抽出的 30 个绝对值，保证代码在任何时候重跑都一样。

R 侧逻辑：

    data <- data.frame(x = seq(1, 30), y = abs(rnorm(30)))
    ggplot(data, aes(x = x, y = y)) +
      geom_point() +
      geom_segment(aes(x = x, xend = x, y = 0, yend = y))
"""

from ggcore.plot import aes, geom_linerange, geom_point, ggplot
from ggio.frame import to_column_table

DATA = {
    "x": list(range(1, 31)),
    "y": [
        1.449, 1.440, 0.017, 0.869, 1.504, 0.958, 1.005, 0.411, 1.716, 0.176,
        0.550, 1.030, 0.215, 1.388, 1.251, 0.642, 1.218, 0.900, 0.653, 0.746,
        1.057, 0.311, 1.042, 0.404, 0.206, 0.801, 0.188, 0.617, 2.823, 0.772,
    ],
    # 杆的起点：R 原文的 `y = 0`。
    "zero": [0.0] * 30,
}

SIZE = [8, 5]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(x="x", y="y", ymin="zero", ymax="y"),
        )
        # 杆用 `geom_linerange()`（`(x, 0)-(x, y)`）；语义与 `geom_segment()` 相同，
        # 但内核 53fe6b8 的 segment 渲染会把坐标做两次标度变换（见 PR 说明）。
        + geom_linerange(colour="#252525", linewidth=0.5)
        + geom_point(size=2.4, colour="#252525")
    )
    return {"plot": p, "size": SIZE}
