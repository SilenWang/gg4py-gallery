"""图形示例：单变量密度曲线（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/21-distribution-plot-using-ggplot2.html
原图：`geom_density(fill = "#69b3a2", color = "#e9ecef", alpha = 0.8)`，
数据筛掉 `price >= 300`。

口径：原页外部 `1_OneNum.csv` 不下载，用固定种子的对数正态样本复刻同样的
右偏分布（中位数约 90，长尾截到 300）；`theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import numpy as np
from ggcore.plot import aes, geom_density, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [7.6, 5.0]


def data():
    """固定种子的对数正态房价样本，筛掉 300 以上的长尾（同参考图的 `price < 300`）。"""
    rng = np.random.default_rng(21)
    price = rng.lognormal(mean=4.5, sigma=0.5, size=1500)
    price = price[price < 300.0]
    return to_column_table({"price": [float(item) for item in price]})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="price"))
        + geom_density(fill="#69b3a2", colour="#e9ecef", alpha=0.8)
        + labs(title="Night price distribution of Airbnb apartments", x="price", y="density")
        + theme_minimal()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
