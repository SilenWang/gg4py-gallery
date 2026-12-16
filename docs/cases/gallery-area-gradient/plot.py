"""图形示例：渐变填充面积图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/357-area-chart-with-gradient.html
原页用 r-ggpattern 的 `geom_area_pattern(pattern = "gradient")`（白 → 红自下而上）。

口径（SIL-1248 seq 23，内核证据 `examples/sil1209/geom_1234.py` 的 `plot_23()`，
render+check 通过）：内核没有 R 的嵌套 gradient 图案，语义等价映射成
`LinearGradient`（从下到上 `pattern_fill` → `pattern_fill2`），裁剪面相同；
T3 只承诺形状与配色。数据 10 个点按源站同一分布重建（不逐值复刻 R 的 RNG）。
"""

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