"""图形示例：线性拟合 + 置信区间（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/50-51-52-scatter-plot-with-ggplot2.html
原图：`geom_point()` + `geom_smooth(method = lm, color = "red",
fill = "#69b3a2", se = TRUE)`。

口径：`my_x = 1:100 + rnorm(100, sd = 9)`、`my_y = 1:100 + rnorm(100, sd = 16)`
用固定种子生成；原页 `theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import numpy as np
from ggcore.plot import aes, geom_point, geom_smooth, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [7.6, 5.2]


def data():
    """`my_x = 1:100 + N(0, 9)`、`my_y = 1:100 + N(0, 16)`（固定种子）。"""
    rng = np.random.default_rng(42)
    base = np.arange(1.0, 101.0)
    my_x = base + rng.normal(0.0, 9.0, base.size)
    my_y = base + rng.normal(0.0, 16.0, base.size)
    return to_column_table({"my_x": my_x, "my_y": my_y})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="my_x", y="my_y"))
        + geom_point(colour="#69b3a2")
        + geom_smooth(method="lm", formula="y ~ x", colour="red", fill="#69b3a2", se=True)
        + labs(x="my_x", y="my_y")
        + theme_minimal()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
