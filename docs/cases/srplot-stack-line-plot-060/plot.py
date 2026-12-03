"""SRplot 060：堆叠折线图（4 序列、每序列独立符号）。

与 059 同一份页面 demo 矩阵。页面画的是堆叠后的累加上沿：把每条序列的
累加值算在数据里（data1 在底层），再画普通折线 + 实心点。

为什么不用 `geom_line(position = position_stack())`：当前内核（53fe6b85）对
line 层做 position_stack 时各序列拿到的偏移不一致（实测 4 条线落在 18/25/32/13，
其中一条序列的颜色整条丢失），同一份数据在 area 层（059）是逐值正确的。
因此这里显式算累加值；等内核修好 line 的 stack 再换回 position_stack。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, theme, theme_bw

XTICKS = ["A", "B", "C", "D", "E"]
SERIES = ["data1", "data2", "data3", "data4"]
MATRIX = {
    "data1": [7, 8, 6, 11, 7],
    "data2": [2, 3, 4, 3, 2],
    "data3": [7, 8, 7, 2, 2],
    "data4": [18, 5, 7, 8, 13],
}


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


_X: list[float] = []
_SERIES: list[str] = []
_VALUE: list[float] = []
_running = [0.0] * len(XTICKS)
for series in SERIES:
    # 累加：data1 在最底层，data4 的上沿是总量（页面口径）。
    _running = [
        total + float(value) for total, value in zip(_running, MATRIX[series], strict=True)
    ]
    _X.extend(float(position) for position in range(1, len(XTICKS) + 1))
    _SERIES.extend([series] * len(XTICKS))
    _VALUE.extend(_running)

DATA = ColumnTable(
    [
        ("x", Column("float", _X)),
        ("series", _factor(_SERIES, SERIES)),
        ("value", Column("float", _VALUE)),
    ]
)

COLOURS = {
    "data1": "#E64B35",
    "data2": "#4DBBD5",
    "data3": "#00A087",
    "data4": "#3C5488",
}
SHAPES = {"data1": 19, "data2": 15, "data3": 17, "data4": 25}

SIZE = [6, 4.4]


def build():
    p = (
        ggplot(DATA, aes(x="x", y="value", colour="series", shape="series", group="series"))
        + geom_line(linewidth=0.9)
        + geom_point(size=2.8)
        + scale_colour_manual(values=COLOURS)
        + scale_shape_manual(values=SHAPES)
        + scale_x_continuous(
            breaks=range(1, len(XTICKS) + 1),
            labels=XTICKS,
            limits=(0.5, len(XTICKS) + 0.5),
            expand=(0, 0),
        )
        + scale_y_continuous(limits=(5, 36), expand=(0, 0))
        + labs(x="sample", y="value", colour="series", shape="series")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "legend.position": "right",
            }
        )
    )
    return {"plot": p, "size": SIZE}
