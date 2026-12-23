"""图形示例：散点 + 轴边地毯（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/276-scatterplot-with-rug-ggplot2.html
原图：`ggplot(iris, aes(x = Sepal.Length, y = Petal.Length)) + geom_point() +
geom_rug(col = "steelblue", alpha = 0.1, size = 1.5)`。

口径：`iris` 的花萼长 / 花瓣长两列由 `ggio.datasets.load_dataset("iris")` 提供。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, geom_rug, ggplot, labs
from ggio.frame import to_column_table

SIZE = [7.0, 5.2]


def data():
    """`iris` 的花萼与花瓣长度两列（150 行）。"""
    table = load_dataset("iris")
    return to_column_table(
        {
            "sepal_length": table.column("Sepal.Length").values,
            "petal_length": table.column("Petal.Length").values,
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="sepal_length", y="petal_length"))
        + geom_point()
        + geom_rug(colour="steelblue", alpha=0.1, length=0.04)
        + labs(x="Sepal length", y="Petal length")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
