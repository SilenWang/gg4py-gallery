"""2D 饼图（SRplot 002）：TSS 区域占比。

`geom_bar(stat = "identity")` + `coord_polar(theta = "y")` 是 ggplot2 里做饼图的
标准写法；配色取 SRplot 默认 NPG 十色的前六色，扇区里标百分比。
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

#: 页面 demo 的 6 类原始数值，合计正好 100（页面不做归一）。
CLASSES = ["TSS200", "TSS1500", "5'UTR", "Gene body", "3'UTR", "1st exon"]
SHARES = [20.93, 21.68, 21.45, 20.86, 6.36, 8.72]
MIDPOINTS = [10.465, 31.77, 53.335, 74.49, 88.1, 95.64]

NPG = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

DATA = {
    "x": ["pie"] * len(CLASSES),
    "class": CLASSES,
    "share": SHARES,
    "ypos": MIDPOINTS,
    "label": [f"{share:.2f}%" for share in SHARES],
}


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="x", y="share", fill="class"))
        + geom_bar(stat="identity", width=1, colour="white", linewidth=0.6 / 2.845276)
        + coord_polar(theta="y")
        + scale_fill_manual(values=dict(zip(CLASSES, NPG, strict=True)))
        + geom_text(aes(x="x", y="ypos", label="label"), colour="white", size=4)
        + theme_void()
        + theme(**{"legend.position": "right"})
    )
    return {"plot": p, "size": [6.0, 5.0]}
