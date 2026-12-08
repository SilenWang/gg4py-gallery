"""图形示例：二维密度图 / 2D histogram（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/2d-density-plot-with-ggplot2.html
原图（「2d Histogram with geom_bin2d()」一节的第二个代码块）：

    ggplot(data, aes(x=x, y=y)) +
      geom_bin2d(bins = 70) +
      scale_fill_continuous(type = "viridis") +
      theme_bw()

口径：原页三簇 `rnorm(20000, …)` 没有种子，示例用固定种子 2202 复刻同样的
双变量正态散布，三簇各 20000 行在 `data()` 里现场生成（浏览器编辑器不读磁盘）。
`scale_fill_continuous(type = "viridis")` 在核心里不读 `type`（会落回默认蓝
渐变），改成等价的 `scale_fill_viridis_c()`；`bins = 70` 与 `theme_bw()`
照上游保留。上游页面另外三种 2d density（geom_hex、geom_density_2d 等值线、
raster 密度）不在本例重复。
"""

import numpy as np
from ggcore.plot import aes, geom_bin2d, ggplot, labs, scale_fill_viridis_c
from ggcore.theme import theme_bw
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]


def data():
    """三簇双变量正态样本（各 20000 行，固定种子 2202）。"""
    rng = np.random.default_rng(2202)
    clusters = (
        (10.0, 1.9, 10.0, 1.2),
        (14.5, 1.9, 14.5, 1.9),
        (9.5, 1.9, 15.5, 1.9),
    )
    xs = []
    ys = []
    for mean_x, sd_x, mean_y, sd_y in clusters:
        xs.append(rng.normal(mean_x, sd_x, 20000))
        ys.append(rng.normal(mean_y, sd_y, 20000))
    return to_column_table({"x": np.concatenate(xs), "y": np.concatenate(ys)})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="x", y="y"))
        + geom_bin2d(bins=70)
        + scale_fill_viridis_c()
        + labs(fill="count")
        + theme_bw()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
