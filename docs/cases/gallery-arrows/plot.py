"""图形示例：ggplot2 散点图上的自定义箭头（geom_curve + arrow）。

源：https://r-graph-gallery.com/415-arrows-in-ggplot-graph.html
原图（「Customizing Arrow Style」一节，custom_arrow-1.png）在散点图上加一条
对角箭头：`set.seed(123)` 的 `df`（`x = 1:10`、`y = rnorm(10, mean = 5, sd = 2)`），
箭头层 `aes(x = 2, y = 2, xend = 8, yend = 8)`、
`arrow = arrow(length = unit(0.5, "cm"), type = "closed")`、`color = "red"`、
`size = 1.5`、`linetype = "dashed"`，主题 `theme_minimal()`。

口径：页面三张（最简单的箭头、定制箭头样式、弯曲箭头）里取参数最全的
「定制箭头样式」——箭头长度、闭合箭头、颜色、线宽与虚线全部改过，叠加
`theme_minimal()`，与 gallery-title 的取材口径一致。原文的 segment 层换成
等价的 `geom_curve(curvature = 0)`：对角线退化成直线，端点由面板直接求
（内核 53fe6b85 的 segment 在层内 `aes()` 的常量端点上会二次标度变换，见
srplot-horizontal-lollipop-066 的实测），箭头参数与虚线线型原样保留。原文
`size = 1.5` 是 ggplot2 4.0 的旧参数，等价于 `linewidth = 1.5 / 2.845276`。

数据：原文 `data.frame(x = 1:10, y = rnorm(10, mean = 5, sd = 2))` 在
`set.seed(123)` 下生成；示例把 `x = 1:10` 与这 10 个 y 值逐值内联（R 的行序），
浏览器编辑器不读磁盘、也不依赖 R 的随机数实现。
"""

from ggcore.plot import aes, arrow, geom_curve, geom_point, ggplot
from ggcore.theme import theme_minimal
from ggcore.units import unit
from ggio.frame import to_column_table

#: 与 R 默认画幅一致：7 × 5 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 5]

#: `set.seed(123); rnorm(10, mean = 5, sd = 2)` 的 10 个 y 值，按 x = 1:10 的行序。
DATA = {
    "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
    "y": [3.0218, 4.2644, 7.5759, 5.3879, 6.8405, 6.1542, 3.7271, 6.0839, 4.3668, 4.3552],
}


def data():
    """`df`：x = 1:10，y 为固定种子 123 的 10 个正态样本（逐值内联）。"""
    return to_column_table(DATA)


def build() -> dict:
    p = (
        ggplot(data(), aes(x="x", y="y"))
        + geom_point()
        # 对角箭头：(2, 2) → (8, 8)，curvature = 0 即直线。
        + geom_curve(
            aes(x=2.0, y=2.0, xend=8.0, yend=8.0),
            curvature=0,
            colour="red",
            # ggplot2 4.0 的 `size = 1.5`（pt）→ linewidth（mm）。
            linewidth=1.5 / 2.845276,
            linetype="dashed",
            arrow=arrow(length=unit(0.5, "cm"), type="closed"),
        )
        + theme_minimal()
    )
    return {"plot": p, "size": SIZE}
