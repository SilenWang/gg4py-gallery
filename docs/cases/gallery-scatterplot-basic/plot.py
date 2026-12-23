"""图形示例：最基础散点图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/272-basic-scatterplot-with-ggplot2.html
原图：`ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width)) + geom_point()`。

口径：`datasets::iris` 的花萼两列由 `ggio.datasets.load_dataset("iris")` 提供
（150 行，数值原样）；默认 `theme_grey()`。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot, labs
from ggio.frame import to_column_table

SIZE = [7.0, 5.2]


def data():
    """`iris` 的花萼长宽两列（150 行）。"""
    table = load_dataset("iris")
    return to_column_table(
        {
            "sepal_length": table.column("Sepal.Length").values,
            "sepal_width": table.column("Sepal.Width").values,
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="sepal_length", y="sepal_width"))
        + geom_point()
        + labs(x="Sepal length", y="Sepal width")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
