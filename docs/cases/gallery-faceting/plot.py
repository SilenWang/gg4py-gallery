"""图形示例：mtcars 小多图（facet_wrap 分面散点）。

源：https://r-graph-gallery.com/223-faceting-with-ggplot2.html
原图（页面 facet_wrap 一节的第一段）：

    ggplot(mtcars, aes(x = mpg, y = wt, color = as.factor(cyl))) +
      geom_point(size = 3) +
      facet_wrap(~cyl) +
      theme(legend.position = "none")

口径：`datasets::mtcars` 的 mpg / wt / cyl 三列逐值内联（32 行，R 的行序）；
`as.factor(cyl)` 落成字符串列（水平 4 → 6 → 8，与 R 的因子顺序一致）；
`facet_wrap(~cyl)` 三个面板共用 x / y 刻度；原文这一节没有 `theme_ipsum()`，
沿用默认 `theme_grey()`，图例按原文隐藏。
"""

import csv
from io import StringIO

from ggcore.plot import aes, facet_wrap, geom_point, ggplot
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [8, 4]

#: `datasets::mtcars` 的 mpg / wt / cyl（32 行，按 R 的行序）。
DATA = """\
mpg,wt,cyl
21,2.62,6
21,2.875,6
22.8,2.32,4
21.4,3.215,6
18.7,3.44,8
18.1,3.46,6
14.3,3.57,8
24.4,3.19,4
22.8,3.15,4
19.2,3.44,6
17.8,3.44,6
16.4,4.07,8
17.3,3.73,8
15.2,3.78,8
10.4,5.25,8
10.4,5.424,8
14.7,5.345,8
32.4,2.2,4
30.4,1.615,4
33.9,1.835,4
21.5,2.465,4
15.5,3.52,8
15.2,3.435,8
13.3,3.84,8
19.2,3.845,8
27.3,1.935,4
26,2.14,4
30.4,1.513,4
15.8,3.17,8
19.7,2.77,6
15,3.57,8
21.4,2.78,4
"""


def build():
    rows = list(csv.DictReader(StringIO(DATA)))
    table = to_column_table(
        {
            "mpg": [float(row["mpg"]) for row in rows],
            "wt": [float(row["wt"]) for row in rows],
            # `as.factor(cyl)`：分面与配色都按离散水平（4 / 6 / 8）。
            "cyl": [row["cyl"] for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="mpg", y="wt", colour="cyl"))
        + geom_point(size=3)
        + facet_wrap("cyl")
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
