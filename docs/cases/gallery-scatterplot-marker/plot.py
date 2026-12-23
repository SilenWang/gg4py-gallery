"""图形示例：把变量映射到标记颜色（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/274-map-a-variable-to-ggplot2-scatterplot.html
原图：`ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
geom_point(size = 6)`。

口径：`iris` 三列由 `ggio.datasets.load_dataset("iris")` 提供；`theme_ipsum()` 用
`theme_minimal()` 近似。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.2]


def data():
    """`iris` 的花萼长宽 + 物种（150 行）。"""
    table = load_dataset("iris")
    return to_column_table(
        {
            "sepal_length": table.column("Sepal.Length").values,
            "sepal_width": table.column("Sepal.Width").values,
            "Species": list(table.column("Species").values),
        }
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="sepal_length", y="sepal_width", colour="Species"))
        + geom_point(size=6)
        + labs(x="Sepal length", y="Sepal width")
        + theme_minimal()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
