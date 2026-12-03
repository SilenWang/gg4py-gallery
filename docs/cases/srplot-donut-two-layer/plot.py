"""双层圆环图（SRplot 004）：同一份两行宽表，中间留孔。

与 003 同一组数据；`geom_col()` 的柱宽取 0.75，离散 r 轴上每环不再贴满，
圆心因此空出圆孔，形成 donut。
"""

from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_text,
    ggplot,
    scale_fill_manual,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

PEOPLE = ["Ann", "Bob", "Carl", "David"]
DAY1 = [10.0, 20.0, 30.0, 40.0]
DAY2 = [11.1, 27.8, 22.2, 38.9]
NPG = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]


def midpoints(shares):
    out, total = [], 0.0
    for share in shares:
        out.append(total + share / 2.0)
        total += share
    return out


DATA = {
    "layer": ["inner"] * 4 + ["outer"] * 4,
    "who": PEOPLE + PEOPLE,
    "share": DAY1 + DAY2,
    "ypos": midpoints(DAY1) + midpoints(DAY2),
    "label": [f"{value:.0f}%" for value in DAY1] + [f"{value:.1f}%" for value in DAY2],
}


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="layer", y="share", fill="who"))
        + geom_col(width=0.75, colour="white", linewidth=0.6 / 2.845276)
        + coord_polar(theta="y")
        + scale_fill_manual(values=dict(zip(PEOPLE, NPG, strict=True)))
        + geom_text(aes(x="layer", y="ypos", label="label"), colour="white", size=3.5)
        + theme_void()
        + theme(**{"legend.position": "right"})
    )
    return {"plot": p, "size": [6.0, 5.0]}
