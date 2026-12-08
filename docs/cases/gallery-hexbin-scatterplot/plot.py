"""图形示例：二维密度瓦片 + 散点（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/198-scatter-and-density-plot-ggplot2.html
原图：

    ggplot(sample_data, aes(x_values, y_values)) +
      stat_density2d(geom = "tile", aes(fill = ..density..), contour = FALSE) +
      geom_point(colour = "white")

口径：原页 `1:100 + rnorm(100, sd = 20)` / `1:100 + rnorm(100, sd = 27)` 没有
种子，示例固定种子 198 复刻同样的双变量正态散布，在 `data()` 里现场生成
（不依赖磁盘）；默认 `theme_grey()` 与 `scale_fill_gradient(low = "#132B43",
high = "#56B1F7")`（fill 映射到 `after_stat("density")`）原样保留。
"""

import numpy as np
from ggcore.plot import aes, after_stat, geom_point, ggplot, labs, stat_density2d
from ggio.frame import to_column_table

SIZE = [7.0, 7.0]


def data():
    """`1:100 + N(0, 20)` / `1:100 + N(0, 27)`（固定种子 198，100 行）。"""
    rng = np.random.default_rng(198)
    base = np.arange(1.0, 101.0)
    x_values = base + rng.normal(0.0, 20.0, base.size)
    y_values = base + rng.normal(0.0, 27.0, base.size)
    return to_column_table({"x_values": x_values, "y_values": y_values})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="x_values", y="y_values"))
        + stat_density2d(
            mapping=aes(fill=after_stat("density")), geom="tile", contour=False
        )
        + geom_point(colour="white")
        # `after_stat("density")` 的图例标题在核心里会落成 Python repr
        # （`AfterStat(expr='density')`）；显式给 `fill` 标签，图上只写 `density`。
        + labs(x="x_values", y="y_values", fill="density")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
