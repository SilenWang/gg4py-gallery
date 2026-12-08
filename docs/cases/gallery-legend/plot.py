"""图形示例：图例标签文字（legend.text）的定制。

源：https://r-graph-gallery.com/239-custom-layout-legend-ggplot2.html
原图（页面最后一节「Legend appearance」的第三张，thecode5c-1）：

    basic <- ggplot(mtcars, aes(wt, mpg, colour = factor(cyl), shape = factor(vs))) +
      geom_point()

    # custom the text
    basic + theme(legend.text = element_text(size = 8, colour = "red"))

口径：`legend.text` 管图例右侧的标签文字（`factor(cyl)` 的水平 4/6/8 与
`factor(vs)` 的 0/1），`element_text()` 给颜色与字号。参数逐项照原文：8 pt 红字。
`datasets::mtcars` 的 wt / mpg / cyl / vs 四列逐值内联（32 行，R 行序）；
`factor(cyl)` / `factor(vs)` 落成字符串列（水平 4 → 6 → 8 与 0 → 1，与 R 的
因子顺序一致），图例标题按 R 的映射表达式写成 `factor(cyl)` / `factor(vs)`。

图例块的先后：原图自上而下是 `factor(vs)`（2 键）→ `factor(cyl)`（3 键）。
R 对同 `order` 的 guide 按 `rlang::hash()` 排，ggcore 按美学顺序排（`colour` 在
`shape` 前），默认会翻成 3 键在上。按 `docs/notes/guide.md` 的解法显式给定
`order`：`guides(shape = guide_legend(order = 1), colour = guide_legend(order = 2))`。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_point, ggplot, guide_legend, guides, labs
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

#: 与原页 thecode5c-1.png 同画幅：R 默认 7 × 7 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 7]

#: `datasets::mtcars` 的 wt / mpg / cyl / vs（32 行，按 R 的行序）。
DATA = """\
wt,mpg,cyl,vs
2.62,21,6,0
2.875,21,6,0
2.32,22.8,4,1
3.215,21.4,6,1
3.44,18.7,8,0
3.46,18.1,6,1
3.57,14.3,8,0
3.19,24.4,4,1
3.15,22.8,4,1
3.44,19.2,6,1
3.44,17.8,6,1
4.07,16.4,8,0
3.73,17.3,8,0
3.78,15.2,8,0
5.25,10.4,8,0
5.424,10.4,8,0
5.345,14.7,8,0
2.2,32.4,4,1
1.615,30.4,4,1
1.835,33.9,4,1
2.465,21.5,4,1
3.52,15.5,8,0
3.435,15.2,8,0
3.84,13.3,8,0
3.845,19.2,8,0
1.935,27.3,4,1
2.14,26,4,0
1.513,30.4,4,1
3.17,15.8,8,0
2.77,19.7,6,0
3.57,15,8,0
2.78,21.4,4,1
"""


def data():
    """`mtcars` 的重量、每加仑英里数、气缸数与发动机形状四列（32 行）。"""
    rows = list(csv.DictReader(StringIO(DATA)))
    return to_column_table(
        {
            "wt": [float(row["wt"]) for row in rows],
            "mpg": [float(row["mpg"]) for row in rows],
            # `factor(cyl)` / `factor(vs)`：图例按离散水平（4/6/8 与 0/1）。
            "cyl": [row["cyl"] for row in rows],
            "vs": [row["vs"] for row in rows],
        }
    )


def build() -> dict:
    p = (
        ggplot(data(), aes(x="wt", y="mpg", colour="cyl", shape="vs"))
        + geom_point()
        # R 的图例标题取自映射表达式 `factor(cyl)` / `factor(vs)`；显式给出同值。
        + labs(colour="factor(cyl)", shape="factor(vs)")
        # 图例块顺序：shape 在前（原文自上而下是 factor(vs) → factor(cyl)）。
        + guides(shape=guide_legend(order=1), colour=guide_legend(order=2))
        # theme() 的元素名带点，必须走关键字展开。
        + theme(
            **{
                # 图例标签：红色 8 pt（原文 legend.text = element_text(size = 8, colour = "red")）。
                "legend.text": element_text(size=8, colour="red"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
