"""图形示例：散点 + 轴边地毯（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/276-scatterplot-with-rug-ggplot2.html
原图：`ggplot(iris, aes(x = Sepal.Length, y = Petal.Length)) + geom_point() +
geom_rug(col = "steelblue", alpha = 0.1, size = 1.5)`。

口径：`iris` 的花萼长 / 花瓣长两列逐值内联，完整数据见 `data/iris.csv`。
"""

from ggcore.plot import aes, geom_point, geom_rug, ggplot, labs
from ggio.frame import to_column_table

SIZE = [7.0, 5.2]

#: `datasets::iris` 的 `Sepal.Length,Petal.Length`（150 行，按 R 的行序）。
LENGTH_ROWS = """\
5.1,1.4
4.9,1.4
4.7,1.3
4.6,1.5
5.0,1.4
5.4,1.7
4.6,1.4
5.0,1.5
4.4,1.4
4.9,1.5
5.4,1.5
4.8,1.6
4.8,1.4
4.3,1.1
5.8,1.2
5.7,1.5
5.4,1.3
5.1,1.4
5.7,1.7
5.1,1.5
5.4,1.7
5.1,1.5
4.6,1.0
5.1,1.7
4.8,1.9
5.0,1.6
5.0,1.6
5.2,1.5
5.2,1.4
4.7,1.6
4.8,1.6
5.4,1.5
5.2,1.5
5.5,1.4
4.9,1.5
5.0,1.2
5.5,1.3
4.9,1.4
4.4,1.3
5.1,1.5
5.0,1.3
4.5,1.3
4.4,1.3
5.0,1.6
5.1,1.9
4.8,1.4
5.1,1.6
4.6,1.4
5.3,1.5
5.0,1.4
7.0,4.7
6.4,4.5
6.9,4.9
5.5,4.0
6.5,4.6
5.7,4.5
6.3,4.7
4.9,3.3
6.6,4.6
5.2,3.9
5.0,3.5
5.9,4.2
6.0,4.0
6.1,4.7
5.6,3.6
6.7,4.4
5.6,4.5
5.8,4.1
6.2,4.5
5.6,3.9
5.9,4.8
6.1,4.0
6.3,4.9
6.1,4.7
6.4,4.3
6.6,4.4
6.8,4.8
6.7,5.0
6.0,4.5
5.7,3.5
5.5,3.8
5.5,3.7
5.8,3.9
6.0,5.1
5.4,4.5
6.0,4.5
6.7,4.7
6.3,4.4
5.6,4.1
5.5,4.0
5.5,4.4
6.1,4.6
5.8,4.0
5.0,3.3
5.6,4.2
5.7,4.2
5.7,4.2
6.2,4.3
5.1,3.0
5.7,4.1
6.3,6.0
5.8,5.1
7.1,5.9
6.3,5.6
6.5,5.8
7.6,6.6
4.9,4.5
7.3,6.3
6.7,5.8
7.2,6.1
6.5,5.1
6.4,5.3
6.8,5.5
5.7,5.0
5.8,5.1
6.4,5.3
6.5,5.5
7.7,6.7
7.7,6.9
6.0,5.0
6.9,5.7
5.6,4.9
7.7,6.7
6.3,4.9
6.7,5.7
7.2,6.0
6.2,4.8
6.1,4.9
6.4,5.6
7.2,5.8
7.4,6.1
7.9,6.4
6.4,5.6
6.3,5.1
6.1,5.6
7.7,6.1
6.3,5.6
6.4,5.5
6.0,4.8
6.9,5.4
6.7,5.6
6.9,5.1
5.8,5.1
6.8,5.9
6.7,5.7
6.7,5.2
6.3,5.0
6.5,5.2
6.2,5.4
5.9,5.1"""


def data():
    """`iris` 的花萼长与花瓣长两列（150 行，数值原样）。"""
    sepal_length: list[float] = []
    petal_length: list[float] = []
    for line in LENGTH_ROWS.splitlines():
        sepal, petal = line.split(",")
        sepal_length.append(float(sepal))
        petal_length.append(float(petal))
    return to_column_table({"sepal_length": sepal_length, "petal_length": petal_length})


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="sepal_length", y="petal_length"))
        + geom_point()
        + geom_rug(colour="steelblue", alpha=0.1, length=0.04)
        + labs(x="Sepal length", y="Petal length")
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
