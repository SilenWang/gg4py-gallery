"""双层 2D 饼图（SRplot 003）：内环 day1、外环 day2。

宽表 `items × Ann/Bob/Carl/David` 在示例里显式摊成长表：每行是
「环层 + 人 + 该环内占比」。两层各自按自身合计归一（day1 合计 10、day2 合计 18），
所以同一个 theta 标度下两环都画满一圈。
"""

from ggcore.plot import (
    aes,
    coord_polar,
    geom_bar,
    geom_text,
    ggplot,
    scale_fill_manual,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

PEOPLE = ["Ann", "Bob", "Carl", "David"]
#: day1 = [1, 2, 3, 4]，day2 = [2, 5, 4, 7]（SRplot demo，2 行 × 5 列）。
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
        + geom_bar(stat="identity", width=1.0, colour="white", linewidth=0.6 / 2.845276)
        + coord_polar(theta="y")
        + scale_fill_manual(values=dict(zip(PEOPLE, NPG, strict=True)))
        + geom_text(aes(x="layer", y="ypos", label="label"), colour="white", size=3.5)
        + theme_void()
        + theme(**{"legend.position": "right"})
    )
    return {"plot": p, "size": [6.0, 5.0]}
