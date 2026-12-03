"""图形示例：带主题的基础折线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/line-chart-ggplot2.html
原图：`xValue <- 1:10`、`yValue <- cumsum(rnorm(10))`，
`geom_line(color = "#69b3a2", size = 2, alpha = 0.9, linetype = 2)` +
`theme_ipsum()` + 标题 “Evolution of something”。

口径：`rnorm()` 固定种子；`size = 2`（mm）按 2 pt 折算成 linewidth；
`theme_ipsum()` 用 `theme_minimal()` 近似。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_line, ggplot, labs
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DATA_CSV = """xValue,yValue
1,-1.636724
2,-0.03987
3,0.344626
4,-0.233194
5,0.751704
6,-0.274803
7,2.110657
8,2.761508
9,2.730996
10,3.585017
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
        + geom_line(
            colour="#69b3a2",
            linewidth=2 / 2.845276,
            alpha=0.9,
            linetype="dashed",
        )
        + theme_minimal()
        + labs(title="Evolution of something")
    )
    return {"plot": p, "size": SIZE}
