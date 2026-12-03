"""图形示例：面积图叠加折线与点（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/164-area-chart-ggplot2.html
原图（第二个变体）：`xValue <- 1:10`、`yValue <- abs(cumsum(rnorm(10)))`，
`geom_area(fill = "#69b3a2", alpha = 0.4)` +
`geom_line(color = "#69b3a2", size = 2)` +
`geom_point(size = 3, color = "#69b3a2")` + `theme_ipsum()` + 标题 “Evolution of something”。

口径：`rnorm()` 固定种子；R 的 `size = 2` 是 mm 口径，ggplot2 4.x 对应
`linewidth = 2`，这里直传 `2.0`；`theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_area, geom_line, geom_point, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DATA_CSV = """xValue,yValue
1,0.801481
2,1.002344
3,0.428003
4,0.7012
5,0.892967
6,1.640021
7,0.496096
8,1.358375
9,2.468307
10,2.390149
"""

SIZE = [7, 4]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "xValue": [float(row["xValue"]) for row in rows],
            "yValue": [float(row["yValue"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="xValue", y="yValue"))
        + geom_area(fill="#69b3a2", alpha=0.4)
        + geom_line(colour="#69b3a2", linewidth=2.0)
        + geom_point(size=3, colour="#69b3a2")
        + theme_minimal()
        + labs(title="Evolution of something")
    )
    return {"plot": p, "size": SIZE}
