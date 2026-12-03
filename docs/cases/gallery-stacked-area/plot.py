"""图形示例：七组堆叠面积图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/136-stacked-area-chart.html
原图（最终版）：`time = rep(1:7, each = 7)`、`value = runif(49, 10, 100)`、
`group = rep(LETTERS[1:7], times = 7)`，
`geom_area(alpha = 0.6, size = 0.5, colour = "white")` +
`scale_fill_viridis(discrete = TRUE)` + `theme_ipsum()` + 标题 “The race between ...”。

口径：`runif()` 固定种子；R 的 `size = 0.5` 是 mm 口径，ggplot2 4.x 对应
`linewidth = 0.5`，这里直传 `0.5`（7 层堆叠之间的白色分隔线）；`theme_ipsum()`
用 `theme_minimal()` 近似。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_area, ggplot, labs, scale_fill_viridis_d
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

DATA_CSV = """time,value,group
1,61.814459,A
1,57.528417,B
1,48.984078,C
1,78.787743,D
1,48.042179,E
1,22.588557,F
1,67.372072,G
2,14.20177,A
2,99.562309,B
2,73.4654,C
2,14.709514,D
2,27.536107,E
2,97.080069,F
2,80.780224,G
3,65.793181,A
3,46.528173,B
3,83.60429,C
3,80.228151,D
3,16.493317,E
3,78.696563,F
3,33.349581,G
4,78.750316,A
4,12.800077,B
4,81.037305,C
4,26.096293,D
4,89.785573,E
4,96.03856,F
4,56.013188,G
5,28.382473,A
5,32.980159,B
5,88.736638,C
5,70.106638,D
5,77.162664,E
5,82.975817,F
5,33.545492,G
6,67.520483,A
6,15.642645,B
6,58.188757,C
6,58.770564,D
6,12.147024,E
6,57.443809,F
6,68.463987,G
7,32.06571,A
7,40.47222,B
7,75.901639,C
7,91.864868,D
7,23.393178,E
7,10.88698,F
7,71.190106,G
"""

SIZE = [7, 4]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "time": [float(row["time"]) for row in rows],
            "value": [float(row["value"]) for row in rows],
            "group": [row["group"] for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="time", y="value", fill="group"))
        + geom_area(alpha=0.6, colour="white", linewidth=0.5)
        + scale_fill_viridis_d()
        + theme_minimal()
        + labs(title="The race between ...")
    )
    return {"plot": p, "size": SIZE}
