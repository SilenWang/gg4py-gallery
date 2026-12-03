"""矩形漏斗图（SRplot 007）：等高的矩形逐层收窄。

与 005 同一组数据，但块与块之间没有间隙：五只等高矩形首尾相接，
宽度按数值线性递减，整体拼出倒三角的轮廓。
"""

from ggcore.plot import (
    aes,
    geom_rect,
    geom_text,
    ggplot,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggio.frame import to_column_table

STAGES = ["visitor", "downloads", "customers", "invoice", "closed deal"]
VALUES = [39.0, 27.4, 20.6, 11.0, 2.0]
BAR_COLOUR = "#1F77B4"
TOP_WIDTH = 0.9


def rows():
    widest = max(VALUES)
    widths = [value / widest * TOP_WIDTH for value in VALUES]
    ys = [4.5 - index for index in range(len(VALUES))]
    return {
        "xmin": [-width / 2 for width in widths],
        "xmax": [width / 2 for width in widths],
        "ymin": [y - 0.5 for y in ys],
        "ymax": [y + 0.5 for y in ys],
        "name_x": [-0.55] * len(VALUES),
        "value_x": [0.55] * len(VALUES),
        "y": ys,
        "name": STAGES,
        "value": [f"{value:g}" for value in VALUES],
    }


def build():
    data = rows()
    table = to_column_table(data)
    p = (
        ggplot(table)
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill=BAR_COLOUR,
            colour="white",
            linewidth=0.6 / 2.845276,
        )
        + geom_text(
            mapping=aes(x="name_x", y="y", label="name"),
            hjust=1,
            colour="#333333",
            size=3.5,
        )
        + geom_text(
            mapping=aes(x="value_x", y="y", label="value"),
            hjust=0,
            colour="#333333",
            size=3.5,
        )
        + scale_x_continuous(limits=(-0.92, 0.92), expand=(0, 0))
        + scale_y_continuous(limits=(0.0, 5.0), expand=(0, 0))
        + theme_void()
    )
    return {"plot": p, "size": [6.0, 5.0]}
