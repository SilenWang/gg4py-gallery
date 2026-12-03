"""图形示例：箱线图参数（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/263-ggplot2-boxplot-parameters.html
原图：`geom_boxplot(color = "blue", fill = "blue", alpha = 0.2, notch = TRUE,
notchwidth = 0.8, outlier.colour = "red", outlier.fill = "red", outlier.size = 3)`。

口径：gg4py 的 `geom_boxplot(notch = TRUE)` 没有 IR 表达（缺口多边形），这里去掉
notch，其余参数（描边 / 填充 / 透明度 / 离群点样式）保留；mpg 的 class / hwy
两列内联（`data/mpg.csv` 存全文）。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_boxplot, ggplot, labs
from ggio.frame import to_column_table

DATA_CSV = """class,hwy
compact,29
compact,29
compact,31
compact,30
compact,26
compact,26
compact,27
compact,26
compact,25
compact,28
compact,27
compact,25
compact,25
compact,25
compact,25
midsize,24
midsize,25
midsize,23
suv,20
suv,15
suv,20
suv,17
suv,17
2seater,26
2seater,23
2seater,26
2seater,25
2seater,24
suv,19
suv,14
suv,15
suv,17
midsize,27
midsize,30
midsize,26
midsize,29
midsize,26
minivan,24
minivan,24
minivan,22
minivan,22
minivan,24
minivan,24
minivan,17
minivan,22
minivan,21
minivan,23
minivan,23
pickup,19
pickup,18
pickup,17
pickup,17
pickup,19
pickup,19
pickup,12
pickup,17
pickup,15
suv,17
suv,17
suv,12
suv,17
suv,16
suv,18
suv,15
pickup,16
pickup,12
pickup,17
pickup,17
pickup,16
pickup,12
pickup,15
pickup,16
pickup,17
pickup,15
suv,17
suv,17
suv,18
suv,17
suv,19
suv,17
suv,19
suv,19
suv,17
pickup,17
pickup,17
pickup,16
pickup,16
pickup,17
pickup,15
pickup,17
subcompact,26
subcompact,25
subcompact,26
subcompact,24
subcompact,21
subcompact,22
subcompact,23
subcompact,22
subcompact,20
subcompact,33
subcompact,32
subcompact,32
subcompact,29
subcompact,32
subcompact,34
subcompact,36
subcompact,36
subcompact,29
midsize,26
midsize,27
midsize,30
midsize,31
midsize,26
midsize,26
midsize,28
subcompact,26
subcompact,29
subcompact,28
subcompact,27
subcompact,24
subcompact,24
subcompact,24
suv,22
suv,19
suv,20
suv,17
suv,12
suv,19
suv,18
suv,14
suv,15
suv,18
suv,18
suv,15
suv,17
suv,16
suv,18
suv,17
suv,19
suv,19
suv,17
compact,29
compact,27
midsize,31
midsize,32
midsize,27
midsize,26
midsize,26
midsize,25
midsize,25
suv,17
suv,17
suv,20
suv,18
midsize,26
midsize,26
midsize,27
midsize,28
midsize,25
suv,25
suv,24
suv,27
suv,25
suv,26
suv,23
subcompact,26
subcompact,26
subcompact,26
subcompact,26
compact,25
compact,27
compact,25
compact,27
suv,20
suv,20
suv,19
suv,17
suv,20
suv,17
midsize,29
midsize,27
midsize,31
midsize,31
midsize,26
midsize,26
midsize,28
compact,27
compact,29
compact,31
compact,31
compact,26
compact,26
compact,27
compact,30
compact,33
compact,35
compact,37
compact,35
suv,15
suv,18
pickup,20
pickup,20
pickup,22
pickup,17
pickup,19
pickup,18
pickup,20
compact,29
compact,26
compact,29
compact,29
compact,24
compact,44
compact,29
compact,26
compact,29
compact,29
compact,29
compact,29
compact,23
compact,24
subcompact,44
subcompact,41
subcompact,29
subcompact,26
subcompact,28
subcompact,29
midsize,29
midsize,29
midsize,28
midsize,29
midsize,26
midsize,26
midsize,26"""

SIZE = [8, 5]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "class": [row["class"] for row in rows],
            "hwy": [float(row["hwy"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="class", y="hwy"))
        + geom_boxplot(
            colour="blue",
            fill="blue",
            alpha=0.2,
            outlier_colour="red",
            outlier_fill="red",
            outlier_size=3,
        )
        + labs(x="")
    )
    return {"plot": p, "size": SIZE}
