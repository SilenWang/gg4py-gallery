"""SRplot 061：单组柱状图 + 趋势线 + 数值标签。

数据是页面 demo（Mon..Sun 的步数）。柱色按页面的 highlight 列分组（周六绿色、
其余浅蓝），红色虚线连接柱顶，数值写在柱顶上方。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_col,
    geom_line,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, theme, theme_bw

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
STEPS = [820, 932, 901, 934, 1290, 1330, 1320]
# 页面的 colors 列：1 = 普通、3 = 高亮（周六）。
FLAGS = ["1", "1", "1", "1", "1", "3", "1"]


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


DATA = ColumnTable(
    [
        ("x", Column("float", [float(index) for index in range(1, len(DAYS) + 1)])),
        ("steps", Column("float", STEPS)),
        ("flag", _factor(FLAGS, ["1", "3"])),
        ("label", Column("str", [str(value) for value in STEPS])),
    ]
)

SIZE = [6, 4.4]


def build():
    p = (
        ggplot(DATA, aes(x="x", y="steps"))
        + geom_col(aes(fill="flag"), width=0.62)
        + geom_line(linetype="dashed", colour="#E64B35", linewidth=0.9)
        + geom_text(aes(label="label"), vjust=-0.5, size=2.9)
        + scale_fill_manual(values={"1": "#4DBBD5", "3": "#00A087"})
        + scale_x_continuous(
            breaks=range(1, len(DAYS) + 1),
            labels=DAYS,
            limits=(0.4, len(DAYS) + 0.6),
            expand=(0, 0),
        )
        + scale_y_continuous(limits=(0, 1450), expand=(0, 0))
        + labs(x="days", y="steps")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "legend.position": "none",
            }
        )
    )
    return {"plot": p, "size": SIZE}
