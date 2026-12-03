"""SRplot 059：堆叠面积图（4 序列、填充色手动指定）。

数据是页面 demo（xticks A..E × data1..data4 的矩阵），宽表转长表后交给
`geom_area(position = position_stack())`；图例按页面位置放在右侧单列。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_area,
    ggplot,
    labs,
    position_stack,
    scale_fill_manual,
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
for series in SERIES:
    _X.extend(float(position) for position in range(1, len(XTICKS) + 1))
    _SERIES.extend([series] * len(XTICKS))
    _VALUE.extend(float(v) for v in MATRIX[series])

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

SIZE = [6, 4.4]


def build():
    p = (
        ggplot(DATA, aes(x="x", y="value", fill="series"))
        # 页面把 data1 放在最底层，对应 position_stack(reverse = TRUE)。
        + geom_area(position=position_stack(reverse=True))
        + scale_fill_manual(values=COLOURS)
        + scale_x_continuous(
            breaks=range(1, len(XTICKS) + 1),
            labels=XTICKS,
            limits=(0.5, len(XTICKS) + 0.5),
            expand=(0, 0),
        )
        + scale_y_continuous(limits=(0, 35), expand=(0, 0))
        + labs(x="Xname", y="Yname")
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
