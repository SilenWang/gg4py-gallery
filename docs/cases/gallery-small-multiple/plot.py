"""图形示例：mtcars 小多图的 strip 文本定制（颜色 / 粗体 / 字号 / 旋转）。

源：https://r-graph-gallery.com/241-custom-layout-strip-ggplot2.html
原图（页面「Change the text」一节，thecodeC-1）：

    basic + theme(
      strip.text.x = element_text(colour = "red", face = "bold", size = 10, angle = 30)
    )

其中 `basic` 是同一页的第一张图：

    ggplot(mtcars, aes(wt, mpg)) + geom_point() + facet_wrap(~ cyl)

口径：`datasets::mtcars` 的 mpg / wt / cyl 三列逐值内联（32 行，R 的行序）；
`as.factor(cyl)` 落成字符串列（水平 4 → 6 → 8，与 R 的因子顺序一致）；
`facet_wrap(~cyl)` 三个面板共用 x / y 刻度。主题参数逐项照原文——红色、粗体、
10 pt、旋转 30°；默认 `theme_grey()` 的其余部分不动。页面另外三节（基础图、
strip.background、panel.spacing）不在本图。
"""

import csv
from io import StringIO

from ggcore.plot import aes, facet_wrap, geom_point, ggplot
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

SIZE = [7, 7]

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
            # `as.factor(cyl)`：分面按离散水平（4 / 6 / 8）。
            "cyl": [row["cyl"] for row in rows],
        }
    )
    p = (
        ggplot(table, aes(x="wt", y="mpg"))
        + geom_point()
        + facet_wrap("cyl")
        # theme() 的元素名带点，必须走关键字展开。
        + theme(
            **{
                "strip.text.x": element_text(
                    colour="red", face="bold", size=10, angle=30
                ),
            }
        )
    )
    return {"plot": p, "size": SIZE}
