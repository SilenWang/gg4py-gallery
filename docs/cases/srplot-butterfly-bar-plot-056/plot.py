"""SRplot 056：蝴蝶条形图（左右镜像的横向柱）。

数据是页面 demo（geneA..geneE 的左右两值），左值取负后与右值共轴，
`coord_flip()` 把纵向柱翻成横向；条形末端标数值，中间一列是 y 轴上的名字。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_flip,
    geom_col,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_text, theme, theme_bw

GENES = ["geneA", "geneB", "geneC", "geneD", "geneE"]
LEFT = [-9, -7, -5, -3, -1]
RIGHT = [9, 7, 5, 3, 1]


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


DATA = ColumnTable(
    [
        ("name", _factor(GENES * 2, list(reversed(GENES)))),
        ("side", _factor(["left"] * 5 + ["right"] * 5, ["left", "right"])),
        ("value", Column("float", LEFT + RIGHT)),
        ("label", Column("str", [str(abs(v)) for v in LEFT + RIGHT])),
        # 左条向左长：文字贴在条端外侧（hjust = 1）；右条反过来。
        ("hjust", Column("float", [1.0] * 5 + [0.0] * 5)),
    ]
)

SIZE = [6, 4]


def build():
    p = (
        ggplot(DATA, aes(x="name", y="value", fill="side"))
        + geom_col(width=0.62)
        + coord_flip()
        + geom_text(aes(label="label", hjust="hjust"), size=3.2)
        + scale_fill_manual(values={"left": "#C0504D", "right": "#E3B93B"})
        + scale_y_continuous(limits=(-10.5, 10.5), expand=(0, 0))
        + labs(x="", y="")
        + theme_bw()
        + theme(
            **{
                "panel.grid": element_blank(),
                "panel.border": element_blank(),
                "axis.line": element_blank(),
                "axis.ticks": element_blank(),
                "axis.text.x": element_blank(),
                "axis.text.y": element_text(size=11),
                "legend.position": "none",
            }
        )
    )
    return {"plot": p, "size": SIZE}
