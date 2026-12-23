"""图形示例：mtcars 小多图（facet_wrap 分面散点）。

源：https://r-graph-gallery.com/223-faceting-with-ggplot2.html
原图（页面 facet_wrap 一节的第一段）：

    ggplot(mtcars, aes(x = mpg, y = wt, color = as.factor(cyl))) +
      geom_point(size = 3) +
      facet_wrap(~cyl) +
      theme(legend.position = "none")

口径：`datasets::mtcars` 的 mpg / wt / cyl 三列由 `ggio.datasets.load_dataset("mtcars")` 提供（32 行，R 的行序）；
`as.factor(cyl)` 落成字符串列（水平 4 → 6 → 8，与 R 的因子顺序一致）；
`facet_wrap(~cyl)` 三个面板共用 x / y 刻度；原文这一节没有 `theme_ipsum()`，
沿用默认 `theme_grey()`，图例按原文隐藏。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, facet_wrap, geom_point, ggplot
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [8, 4]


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
        ggplot(data(), aes(x="mpg", y="wt", colour="cyl"))
        + geom_point(size=3)
        + facet_wrap("cyl")
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
