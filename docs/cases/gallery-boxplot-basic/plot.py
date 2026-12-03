"""图形示例：基础箱线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/262-basic-boxplot-with-ggplot2.html
原图：`ggplot(mtcars, aes(x = as.factor(cyl), y = mpg)) + geom_boxplot(fill = "slateblue", alpha = 0.2)`。

口径：mtcars 的 cyl / mpg 两列按 R 4.5.3 的 `datasets::mtcars` 逐值内联
（`data/mtcars.csv` 存全文），默认 `theme_grey()`。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_boxplot, ggplot, labs
from ggio.frame import to_column_table

DATA_CSV = """cyl,mpg
6,21
6,21
4,22.8
6,21.4
8,18.7
6,18.1
8,14.3
4,24.4
4,22.8
6,19.2
6,17.8
8,16.4
8,17.3
8,15.2
8,10.4
8,10.4
8,14.7
4,32.4
4,30.4
4,33.9
4,21.5
8,15.5
8,15.2
8,13.3
8,19.2
4,27.3
4,26
4,30.4
8,15.8
6,19.7
8,15
4,21.4"""

SIZE = [5, 4]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "cyl": [row["cyl"] for row in rows],
            "mpg": [float(row["mpg"]) for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="cyl", y="mpg"))
        + geom_boxplot(fill="slateblue", alpha=0.2)
        + labs(x="cyl")
    )
    return {"plot": p, "size": SIZE}
