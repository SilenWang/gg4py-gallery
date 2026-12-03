"""图形示例：镜像密度图 + 矩形标签（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/density_mirror_ggplot2.html
原图：上半用 `aes(y = ..density..)`、下半用 `aes(y = -..density..)`，
组名用 `geom_label()` 写在色块里。

口径：两段固定种子的正态样本（1000 行/组），`theme_ipsum()` 用
`theme_minimal()` 近似。
"""

import numpy as np
from ggcore.plot import (
    aes,
    after_stat,
    annotate,
    geom_density,
    ggplot,
    labs,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]

UPPER = "#69b3a2"
LOWER = "#404080"


def data():
    """两段固定种子的正态样本：`var1` 在上、`var2`（均值 +2）在下。"""
    rng = np.random.default_rng(9)
    return (
        to_column_table({"var1": rng.normal(0.0, 1.0, 1000)}),
        to_column_table({"var2": rng.normal(2.0, 1.0, 1000)}),
    )


def plot() -> ggplot:
    first, second = data()
    return (
        ggplot(first, aes(x="var1", y=after_stat("density")))
        + geom_density(fill=UPPER, colour=UPPER)
        + annotate("label", x=4.5, y=0.25, label="variable1", colour=UPPER)
        + geom_density(
            data=second,
            mapping=aes(x="var2", y=after_stat("-density")),
            fill=LOWER,
            colour=LOWER,
        )
        + annotate("label", x=4.5, y=-0.25, label="variable2", colour=LOWER)
        + labs(x="value of x", y="density")
        + theme_minimal()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
