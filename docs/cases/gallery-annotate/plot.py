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
逐项一致。`datasets::mtcars` 的 wt / mpg 两列由 `ggio.datasets.load_dataset("mtcars")` 提供（32 行，R 的行序）。
"""

from gg4py.datasets import load_dataset
from ggcore.data import ColumnTable
from ggcore.plot import aes, annotate, geom_point, ggplot

SIZE = [7.6, 5.2]


def data():
    """`mtcars` 的重量与油耗两列（32 行，R 行序）。"""
    table = load_dataset("mtcars")
    return ColumnTable(
        [
            ("wt", table.column("wt")),
            ("mpg", table.column("mpg")),
        ]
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
