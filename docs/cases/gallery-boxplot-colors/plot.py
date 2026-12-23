"""图形示例：分组箱线图配色（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/264-control-ggplot2-boxplot-colors.html
原图四联版式，这里取右下角一张：`aes(fill = class)` +
`geom_boxplot(alpha = 0.9)` + `scale_fill_viridis(discrete = TRUE)`，图例去掉。

口径：`theme_ipsum()` 用 `theme_minimal()` 近似；mpg 的 class / hwy 两列由
`ggio.datasets.load_dataset("mpg")` 提供。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import (
    aes,
    geom_boxplot,
    ggplot,
    labs,
    scale_fill_viridis_d,
)
from ggcore.theme import theme, theme_minimal

SIZE = [8, 5]


def data():
    return load_dataset("mpg")


def build():
    p = (
        ggplot(data(), aes(x="class", y="hwy", fill="class"))
        + geom_boxplot(alpha=0.9)
        + scale_fill_viridis_d()
        + theme_minimal()
        + theme(**{"legend.position": "none"})
        + labs(x="")
    )
    return {"plot": p, "size": SIZE}
