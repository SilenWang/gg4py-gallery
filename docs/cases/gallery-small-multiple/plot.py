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
