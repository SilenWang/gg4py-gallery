"""基础漏斗图（SRplot 005）：五个转化阶段，块高 0.6，间隙色橙。

SRplot 的画法是「橙色底块 + 蓝色漏斗块」：蓝色条的宽度按数值递减，
橙色是块与块之间露出的底。阶段名与数值标在每块左右两侧，窄块也不会被裁字。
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
SPACE_COLOUR = "#FF7F0E"
BAR_HEIGHT = 0.6
SPACE_WIDTH = 0.9
TOP_WIDTH = 0.78


def rows():
    widest = max(VALUES)
    ys = [5.0 - index for index in range(len(VALUES))]
    widths = [value / widest * TOP_WIDTH for value in VALUES]
    return {
        "xmin": [-SPACE_WIDTH / 2] * len(VALUES),
        "xmax": [SPACE_WIDTH / 2] * len(VALUES),
        "ymin": [y - BAR_HEIGHT / 2 for y in ys],
        "ymax": [y + BAR_HEIGHT / 2 for y in ys],
        "bar_xmin": [-width / 2 for width in widths],
        "bar_xmax": [width / 2 for width in widths],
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
            fill=SPACE_COLOUR,
            colour=None,
        )
        + geom_rect(
            mapping=aes(xmin="bar_xmin", xmax="bar_xmax", ymin="ymin", ymax="ymax"),
            fill=BAR_COLOUR,
            colour=None,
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
        + scale_y_continuous(limits=(0.3, 5.7), expand=(0, 0))
        + theme_void()
    )
    return {"plot": p, "size": [6.0, 5.0]}
