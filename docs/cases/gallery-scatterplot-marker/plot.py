"""图形示例：把变量映射到标记颜色（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/274-map-a-variable-to-ggplot2-scatterplot.html
原图：`ggplot(iris, aes(x = Sepal.Length, y = Sepal.Width, color = Species)) +
geom_point(size = 6)`。

口径：`iris` 三列逐值内联，完整数据见 `data/iris.csv`；`theme_ipsum()` 用
`theme_minimal()` 近似。
"""

from ggcore.plot import aes, geom_point, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.2]

#: `datasets::iris` 的 `Sepal.Length,Sepal.Width,Species`（150 行，按 R 的行序）。
IRIS_ROWS = """\
5.1,3.5,setosa
4.9,3.0,setosa
4.7,3.2,setosa
4.6,3.1,setosa
5.0,3.6,setosa
5.4,3.9,setosa
4.6,3.4,setosa
5.0,3.4,setosa
4.4,2.9,setosa
4.9,3.1,setosa
5.4,3.7,setosa
4.8,3.4,setosa
4.8,3.0,setosa
4.3,3.0,setosa
5.8,4.0,setosa
5.7,4.4,setosa
5.4,3.9,setosa
5.1,3.5,setosa
5.7,3.8,setosa
5.1,3.8,setosa
5.4,3.4,setosa
5.1,3.7,setosa
4.6,3.6,setosa
5.1,3.3,setosa
4.8,3.4,setosa
5.0,3.0,setosa
5.0,3.4,setosa
5.2,3.5,setosa
5.2,3.4,setosa
4.7,3.2,setosa
4.8,3.1,setosa
5.4,3.4,setosa
5.2,4.1,setosa
5.5,4.2,setosa
4.9,3.1,setosa
5.0,3.2,setosa
5.5,3.5,setosa
4.9,3.6,setosa
4.4,3.0,setosa
5.1,3.4,setosa
5.0,3.5,setosa
4.5,2.3,setosa
4.4,3.2,setosa
5.0,3.5,setosa
5.1,3.8,setosa
4.8,3.0,setosa
5.1,3.8,setosa
4.6,3.2,setosa
5.3,3.7,setosa
5.0,3.3,setosa
7.0,3.2,versicolor
6.4,3.2,versicolor
6.9,3.1,versicolor
5.5,2.3,versicolor
6.5,2.8,versicolor
5.7,2.8,versicolor
6.3,3.3,versicolor
4.9,2.4,versicolor
6.6,2.9,versicolor
5.2,2.7,versicolor
5.0,2.0,versicolor
5.9,3.0,versicolor
6.0,2.2,versicolor
6.1,2.9,versicolor
5.6,2.9,versicolor
6.7,3.1,versicolor
5.6,3.0,versicolor
5.8,2.7,versicolor
6.2,2.2,versicolor
5.6,2.5,versicolor
5.9,3.2,versicolor
6.1,2.8,versicolor
6.3,2.5,versicolor
6.1,2.8,versicolor
6.4,2.9,versicolor
6.6,3.0,versicolor
6.8,2.8,versicolor
6.7,3.0,versicolor
6.0,2.9,versicolor
5.7,2.6,versicolor
5.5,2.4,versicolor
5.5,2.4,versicolor
5.8,2.7,versicolor
6.0,2.7,versicolor
5.4,3.0,versicolor
6.0,3.4,versicolor
6.7,3.1,versicolor
6.3,2.3,versicolor
5.6,3.0,versicolor
5.5,2.5,versicolor
5.5,2.6,versicolor
6.1,3.0,versicolor
5.8,2.6,versicolor
5.0,2.3,versicolor
5.6,2.7,versicolor
5.7,3.0,versicolor
5.7,2.9,versicolor
6.2,2.9,versicolor
5.1,2.5,versicolor
5.7,2.8,versicolor
6.3,3.3,virginica
5.8,2.7,virginica
7.1,3.0,virginica
6.3,2.9,virginica
6.5,3.0,virginica
7.6,3.0,virginica
4.9,2.5,virginica
7.3,2.9,virginica
6.7,2.5,virginica
7.2,3.6,virginica
6.5,3.2,virginica
6.4,2.7,virginica
6.8,3.0,virginica
5.7,2.5,virginica
5.8,2.8,virginica
6.4,3.2,virginica
6.5,3.0,virginica
7.7,3.8,virginica
7.7,2.6,virginica
6.0,2.2,virginica
6.9,3.2,virginica
5.6,2.8,virginica
7.7,2.8,virginica
6.3,2.7,virginica
6.7,3.3,virginica
7.2,3.2,virginica
6.2,2.8,virginica
6.1,3.0,virginica
6.4,2.8,virginica
7.2,3.0,virginica
7.4,2.8,virginica
7.9,3.8,virginica
6.4,2.8,virginica
6.3,2.8,virginica
6.1,2.6,virginica
7.7,3.0,virginica
6.3,3.4,virginica
6.4,3.1,virginica
6.0,3.0,virginica
6.9,3.1,virginica
6.7,3.1,virginica
6.9,3.1,virginica
5.8,2.7,virginica
6.8,3.2,virginica
6.7,3.3,virginica
6.7,3.0,virginica
6.3,2.5,virginica
6.5,3.0,virginica
6.2,3.4,virginica
5.9,3.0,virginica"""


def data():
    """`iris` 的花萼长宽 + 物种（150 行，数值原样）。"""
    sepal_length: list[float] = []
    sepal_width: list[float] = []
    species: list[str] = []
    for line in IRIS_ROWS.splitlines():
        length, width, name = line.split(",")
        sepal_length.append(float(length))
        sepal_width.append(float(width))
        species.append(name)
    return to_column_table(
        {"sepal_length": sepal_length, "sepal_width": sepal_width, "Species": species}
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
