"""图形示例：mtcars 散点图上的文字标注（geom_text / annotate）。

源：https://r-graph-gallery.com/233-add-annotations-on-ggplot2-chart.html
原图（页面「Adding text with geom_text() or geom_label()」一节的第一张，
thecodeA-1.png）：

    p <- ggplot(mtcars, aes(x = wt, y = mpg)) + geom_point()

    annotation <- data.frame(
      x = c(2, 4.5), y = c(20, 25), label = c("label 1", "label 2")
    )

    p + geom_text(data = annotation, aes(x = x, y = y, label = label),
                  color = "orange", size = 7, angle = 45, fontface = "bold")

原文在该代码块里给了等价写法（`# Note: possible to shorten with annotate:`）：

    p + annotate("text", x = c(2, 4.5), y = c(20, 25),
                 label = c("label 1", "label 2"),
                 color = "orange", size = 7, angle = 45, fontface = "bold")

口径：这里用后者——`annotate()` 是 ggplot2 对「用向量而不是映射加标注图层」的
标准入口，也是本案例的主题；参数（位置、文案、橙色、size 7、45°、粗体）与原文
逐项一致。`datasets::mtcars` 的 wt / mpg 两列逐值内联（32 行，R 的行序）。
"""

import csv
from io import StringIO

from ggcore.plot import aes, annotate, geom_point, ggplot
from ggio.frame import to_column_table

SIZE = [7.6, 5.2]

#: `datasets::mtcars` 的 wt / mpg（32 行，按 R 的行序）。
DATA = """\
wt,mpg
2.62,21
2.875,21
2.32,22.8
3.215,21.4
3.44,18.7
3.46,18.1
3.57,14.3
3.19,24.4
3.15,22.8
3.44,19.2
3.44,17.8
4.07,16.4
3.73,17.3
3.78,15.2
5.25,10.4
5.424,10.4
5.345,14.7
2.2,32.4
1.615,30.4
1.835,33.9
2.465,21.5
3.52,15.5
3.435,15.2
3.84,13.3
3.845,19.2
1.935,27.3
2.14,26
1.513,30.4
3.17,15.8
2.77,19.7
3.57,15
2.78,21.4
"""


def data():
    """`mtcars` 的重量与油耗两列（32 行，R 行序）。"""
    rows = list(csv.DictReader(StringIO(DATA)))
    return to_column_table(
        {
            "wt": [float(row["wt"]) for row in rows],
            "mpg": [float(row["mpg"]) for row in rows],
        }
    )


def build() -> dict:
    p = (
        ggplot(data(), aes(x="wt", y="mpg"))
        + geom_point()
        # 等价于原文的 geom_text(data = annotation, aes(x, y, label))：
        # 位置与文案逐行给出，其余是设值参数（不映射、不进图例）。
        + annotate(
            "text",
            x=[2, 4.5],
            y=[20, 25],
            label=["label 1", "label 2"],
            colour="orange",
            size=7,
            angle=45,
            fontface="bold",
        )
    )
    return {"plot": p, "size": SIZE}
