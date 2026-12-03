"""四象限散点图（SRplot 010）：以 (0, 0) 为界，四个象限各自配色。

参考线是 `geom_vline(xintercept = 0)` / `geom_hline(yintercept = 0)`；
点按所在的符号组合归到 Q1–Q4，颜色取 SRplot 表单的 color1–color4。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_hline,
    geom_point,
    geom_vline,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme, theme_minimal
from ggio.frame import to_column_table

#: 页面 demo：gene + y + x（4 行 × 3 列）。
DATA = {
    "gene": ["gene1", "gene2", "gene3", "gene4"],
    "x": [1.0, 0.5, -2.0, -1.0],
    "y": [1.0, -1.0, -2.0, 3.0],
    "quadrant": ["Q1", "Q4", "Q3", "Q2"],
}

QUADRANT_COLOURS = {
    "Q1": "#FF0000",
    "Q2": "#FFA500",
    "Q3": "#0000FF",
    "Q4": "#00B050",
}


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="x", y="y", colour="quadrant"))
        + geom_vline(xintercept=0.0, colour="black", linewidth=0.8 / 2.845276)
        + geom_hline(yintercept=0.0, colour="black", linewidth=0.8 / 2.845276)
        + geom_point(size=6, shape=15)
        + scale_colour_manual(values=QUADRANT_COLOURS)
        + annotate("text", x=-2.7, y=3.7, label="Q2", size=5, colour="#666666")
        + annotate("text", x=1.7, y=3.7, label="Q1", size=5, colour="#666666")
        + annotate("text", x=-2.7, y=-2.7, label="Q3", size=5, colour="#666666")
        + annotate("text", x=1.7, y=-2.7, label="Q4", size=5, colour="#666666")
        + scale_x_continuous(limits=(-3.0, 2.0), expand=(0, 0))
        + scale_y_continuous(limits=(-3.0, 4.0), expand=(0, 0))
        + labs(x="X", y="Y", title="Four quadrant scatter plot")
        + theme_minimal()
        + theme(**{"legend.position": "right", "legend.title": None})
    )
    return {"plot": p, "size": [6.0, 6.0]}
