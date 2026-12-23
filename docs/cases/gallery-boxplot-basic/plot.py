"""图形示例：基础箱线图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/262-basic-boxplot-with-ggplot2.html
原图：`ggplot(mtcars, aes(x = as.factor(cyl), y = mpg)) + geom_boxplot(fill = "slateblue", alpha = 0.2)`。

口径：mtcars 的 cyl / mpg 两列由 `ggio.datasets.load_dataset("mtcars")` 提供，
默认 `theme_grey()`。
"""

from gg4py.datasets import load_dataset
from ggcore.plot import aes, geom_boxplot, ggplot, labs
from ggio.frame import to_column_table

SIZE = [5, 4]


def data():
    """`mtcars` 的气缸数（离散）与每加仑英里数（32 行）。"""
    table = load_dataset("mtcars")
    return to_column_table(
        {
            "cyl": [str(int(v)) for v in table.column("cyl").values],
            "mpg": table.column("mpg").values,
        }
    )


def build():
    p = (
        ggplot(data(), aes(x="cyl", y="mpg"))
        + geom_boxplot(fill="slateblue", alpha=0.2)
        + labs(x="cyl")
    )
    return {"plot": p, "size": SIZE}
