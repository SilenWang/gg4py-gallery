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
