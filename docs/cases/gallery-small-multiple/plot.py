"""图形示例：mtcars 小多图的 strip 文本定制（颜色 / 粗体 / 字号 / 旋转）。

源：https://r-graph-gallery.com/241-custom-layout-strip-ggplot2.html
原图（页面「Change the text」一节，thecodeC-1）：

    basic + theme(
      strip.text.x = element_text(colour = "red", face = "bold", size = 10, angle = 30)
    )

其中 `basic` 是同一页的第一张图：

    ggplot(mtcars, aes(wt, mpg)) + geom_point() + facet_wrap(~ cyl)

口径：`datasets::mtcars` 的 mpg / wt / cyl 三列由 `ggio.datasets.load_dataset("mtcars")` 提供（32 行，R 的行序）；
`as.factor(cyl)` 落成字符串列（水平 4 → 6 → 8，与 R 的因子顺序一致）；
`facet_wrap(~cyl)` 三个面板共用 x / y 刻度。主题参数逐项照原文——红色、粗体、
10 pt、旋转 30°；默认 `theme_grey()` 的其余部分不动。页面另外三节（基础图、
strip.background、panel.spacing）不在本图。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, facet_wrap, geom_point, ggplot
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

SIZE = [7, 7]


def data():
    """`mtcars` 的 mpg / wt / cyl（cyl 按 `as.factor` 落成离散字符串）。"""
    table = load_dataset("mtcars")
    return to_column_table(
        {
            "mpg": table.column("mpg").values,
            "wt": table.column("wt").values,
            "cyl": [str(int(v)) for v in table.column("cyl").values],
        }
    )


def build():
    p = (
        ggplot(data(), aes(x="wt", y="mpg"))
        + geom_point()
        + facet_wrap("cyl")
        # theme() 的元素名带点，必须走关键字展开。
        + theme(
            **{
                "strip.text.x": element_text(colour="red", face="bold", size=10, angle=30),
            }
        )
    )
    return {"plot": p, "size": SIZE}
