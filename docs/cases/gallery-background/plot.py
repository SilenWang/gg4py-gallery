"""图形示例：图表背景与面板背景的配色（plot.background / panel.background）。

源：https://r-graph-gallery.com/240-custom-layout-background-ggplot2.html
原图（页面「Background color: plot.background and panel.background」一节，
thecode2-1）：

    basic <- ggplot( mtcars , aes(x=mpg, y=wt)) + geom_point()

    basic + theme(
        plot.background  = element_rect(fill = "green"),
        panel.background = element_rect(fill = "red", colour="blue")
    )

口径：`plot.background` 是整张图（连坐标轴标签与图例在内的画布）的底色，
`panel.background` 是坐标轴之间绘图区的底色；两者都是矩形，特征由
`element_rect()` 给。参数逐项照原文——整页绿底；面板红底、蓝边（原文没给
`linewidth`，边框线宽沿用父元素 `rect` 的取值）。`datasets::mtcars` 的 mpg / wt
两列逐值内联（32 行，R 行序）。

页面另外两节（`panel.grid.major` / `panel.grid.minor` 的线型与移除）不在本图，
本案例只复刻「背景色」这一节。
"""

import csv
from io import StringIO

from ggcore.plot import aes, geom_point, ggplot
from ggcore.theme import element_rect, theme
from ggio.frame import to_column_table

#: 与原页 thecode2-1.png 同画幅：R 默认 7 × 7 inch（1 pt = 1 px，全站口径）。
SIZE = [7, 7]

#: `datasets::mtcars` 的 mpg / wt（32 行，按 R 的行序）。
DATA = """\
mpg,wt
21,2.62
21,2.875
22.8,2.32
21.4,3.215
18.7,3.44
18.1,3.46
14.3,3.57
24.4,3.19
22.8,3.15
19.2,3.44
17.8,3.44
16.4,4.07
17.3,3.73
15.2,3.78
10.4,5.25
10.4,5.424
14.7,5.345
32.4,2.2
30.4,1.615
33.9,1.835
21.5,2.465
15.5,3.52
15.2,3.435
13.3,3.84
19.2,3.845
27.3,1.935
26,2.14
30.4,1.513
15.8,3.17
19.7,2.77
15,3.57
21.4,2.78
"""


def data():
    """`mtcars` 的每加仑英里数与重量两列（32 行，R 行序）。"""
    rows = list(csv.DictReader(StringIO(DATA)))
    return to_column_table(
        {
            "mpg": [float(row["mpg"]) for row in rows],
            "wt": [float(row["wt"]) for row in rows],
        }
    )


def build() -> dict:
    p = (
        ggplot(data(), aes(x="mpg", y="wt"))
        + geom_point()
        # theme() 的元素名带点，必须走关键字展开。
        + theme(
            **{
                # 整页背景：纯绿填充，不画描边（原文只给 fill）。
                "plot.background": element_rect(fill="green"),
                # 绘图区背景：红色填充 + 蓝色边框（原文 fill = "red", colour = "blue"）。
                "panel.background": element_rect(fill="red", colour="blue"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
