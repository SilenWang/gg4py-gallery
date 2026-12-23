"""图形示例：自定义散点标记（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/273-custom-your-scatterplot-ggplot2.html
原图：`geom_point(color = "orange", fill = "#69b3a2", shape = 21, alpha = 0.5,
size = 6, stroke = 2)`。

口径：`iris` 两列由 `ggio.datasets.load_dataset("iris")` 提供；原页第二段的
`hrbrthemes::theme_ipsum()` 用 `theme_minimal()` 近似。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_point, ggplot, labs
from ggcore.theme import theme_minimal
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
        + geom_point(
            colour="orange",
            fill="#69b3a2",
            shape=21,
            alpha=0.5,
            size=6,
            stroke=2,
        )
        + labs(x="Sepal length", y="Sepal width")
        + theme_minimal()
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
