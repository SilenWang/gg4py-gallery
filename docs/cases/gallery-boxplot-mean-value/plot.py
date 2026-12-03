"""图形示例：箱线图叠加均值点（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/269-ggplot2-boxplot-with-average-value.html
原图：`geom_boxplot(alpha = 0.7)` 外套
`stat_summary(fun.y = mean, geom = "point", shape = 20, size = 14, color = "red")`，
配色 `scale_fill_brewer(palette = "Set1")`。

口径：原图用 `sample()` 每次重抽，这里固定种子（`data/boxplot-mean.csv` 为同一份
数值）；`stat_summary(geom = "point")` 在 gg4py 里写成等价的
`geom_point(stat = "summary", fun = "mean")`（内核 `stat-summary-point` 的写法，
`stat_summary` 的 geom 参数会丢掉 `colour`），`size = 14` 按点径缩到 7。
"""

import csv
from io import StringIO

from ggcore.plot import (
    aes,
    geom_boxplot,
    geom_point,
    ggplot,
    scale_fill_brewer,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

DATA_CSV = """names,value
A,2
A,2
A,2
A,4
A,3
A,4
A,4
A,2
A,3
A,2
A,4
A,5
A,2
A,2
A,2
A,5
A,5
A,4
A,2
A,4
B,4
B,5
B,10
B,10
B,6
B,10
B,6
B,5
C,7
C,4
C,1
C,7
C,3
C,4
C,2
C,4
C,3
C,6
C,7
C,6
C,1
C,3
C,2
C,1
C,7
C,5
C,2
C,3
C,6
C,5
C,6
C,7
C,7
C,5
C,7
C,5
C,2
C,7
D,5
D,4
D,4
D,6
D,6
D,4
D,7
D,3
D,8
D,7
D,7
D,5
D,8
D,3
D,5
D,7
D,7
D,6
D,6
D,5
D,4
D,7
D,7
D,5
D,8
D,8
D,8
D,7
D,5
D,5
D,8
D,4
D,7
D,6
D,5
D,3
D,3
D,7
D,7
D,3
D,3
D,6
D,6
D,6
D,5
D,5
D,5
D,7
D,7
D,4
D,8
D,8
D,7
D,6
D,3
D,6
D,3
D,6
D,5
D,6
D,3
D,7
D,6
D,8
D,7
D,8
D,4
D,7
D,7
D,7
D,8
D,5
D,5
D,8
D,7
D,4
D,8
D,3
D,8
D,7
"""

SIZE = [7, 5]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "names": [row["names"] for row in rows],
            "value": [float(row["value"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="names", y="value", fill="names"))
        + geom_boxplot(alpha=0.7)
        + geom_point(stat="summary", fun="mean", shape=19, size=7, colour="red")
        + scale_fill_brewer(palette="Set1")
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
