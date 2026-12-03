"""SRplot 057：面积折线（填充 + 折线 + 点）。

数据是页面 demo（a..l 12 个 x 上的 Counts），灰色填充面积上叠折线与实心点，
对应页面的「area plot」默认样式。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_area,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, theme, theme_bw

XS = list("abcdefghijkl")

DATA = ColumnTable(
    [
        ("x", Column("float", list(range(1, len(XS) + 1)))),
        ("counts", Column("float", [1, 0.1, 1.2, 0.1, 4, 6, 10, 11, 16, 16, 7, 6])),
    ]
)

SIZE = [6, 4.2]


def build():
    p = (
        ggplot(DATA, aes(x="x", y="counts"))
        + geom_area(fill="#CCCCCC")
        + geom_line(linewidth=0.8)
        + geom_point(size=2.6)
        + scale_x_continuous(
            breaks=range(1, len(XS) + 1), labels=XS, limits=(0.5, len(XS) + 0.5), expand=(0, 0)
        )
        + scale_y_continuous(limits=(0, 17), expand=(0, 0))
        + labs(x="X", y="Counts")
        + theme_bw()
        + theme(**{"panel.border": element_blank(), "axis.line": element_line(colour="black")})
    )
    return {"plot": p, "size": SIZE}
