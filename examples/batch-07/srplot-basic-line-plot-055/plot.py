"""SRplot 055：多序列折线（折线 + 点，x 轴标签旋转）。

数据是页面 demo 的原始值（person × Mon..Sun 的步数），参数按页面默认值复刻：
NPG 配色、实心符号、45° 的 x 轴标签。示例数据内联在代码里——编辑器在浏览器
里运行，没有磁盘可读（技术方案 §8 的编辑器源码口径）。
"""

from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_shape_manual,
    scale_y_continuous,
)
from ggcore.data import Column, ColumnTable
from ggcore.theme import element_blank, element_line, element_text, theme, theme_bw

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _factor(values, levels):
    """R 的 `factor(values, levels = levels)`：离散轴的顺序就是 levels 的顺序。"""
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


DATA = ColumnTable(
    [
        ("day", _factor(DAYS * 3, DAYS)),
        (
            "person",
            _factor(["John"] * 7 + ["Bill"] * 7 + ["Anna"] * 7, ["John", "Bill", "Anna"]),
        ),
        (
            "steps",
            Column(
                "float",
                [
                    820, 932, 901, 934, 1290, 1330, 1520,  # John
                    830, 632, 1240, 856, 1295, 1654, 1754,  # Bill
                    620, 1032, 1011, 1245, 1352, 1751, 1846,  # Anna
                ],
            ),
        ),
    ]
)

COLOURS = {"John": "#E64B35", "Bill": "#4DBBD5", "Anna": "#00A087"}
# 符号码与 ggplot2 的 pch 一致：19 = 实心圆、15 = 实心方、17 = 实心三角。
SHAPES = {"John": 19, "Bill": 15, "Anna": 17}

SIZE = [6, 4.2]


def build():
    p = (
        ggplot(
            DATA,
            aes(x="day", y="steps", colour="person", shape="person", group="person"),
        )
        + geom_line(linewidth=0.9)
        + geom_point(size=2.6)
        + scale_colour_manual(values=COLOURS)
        + scale_shape_manual(values=SHAPES)
        + scale_y_continuous(limits=(0, 2000), expand=(0, 0))
        + labs(x="day of week", y="steps", colour="person", shape="person")
        + theme_bw()
        + theme(
            **{
                "axis.text.x": element_text(angle=45, hjust=1, vjust=1),
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
