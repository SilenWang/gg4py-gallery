from ggcore.plot import aes, geom_area_pattern, ggplot, labs
from ggcore.theme import theme_bw
from ggio.frame import to_column_table

#: 源站是 `set.seed(0); y = x + rnorm(10, 100, 20)`；这里按同一分布重建的 10 个值。
AREA_X = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
AREA_Y = [95.4, 121.3, 116.2, 134.5, 128.9, 140.1, 137.6, 152.3, 149.8, 163.4]

SIZE = [4, 4]


def build():
    table = to_column_table({"xValue": AREA_X, "yValue": AREA_Y})
    p = (
        ggplot(table, aes(x="xValue", y="yValue"))
        + geom_area_pattern(
            pattern="gradient",
            pattern_fill="white",
            pattern_fill2="red",
            colour="black",
            linewidth=0.5,
        )
        + labs(title="Area chart with gradient", x="", y="")
        + theme_bw()
    )
    return {"plot": p, "size": SIZE}