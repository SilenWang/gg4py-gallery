"""SRplot 067：分组箱线图（A/B 两组 × 3 个重复样本）。

数据是页面 demo 的 10 基因 × 6 样本矩阵；每个样本列（A1..B3）的 10 个值
画一个箱体，按 A/B 分组着色，等价于页面的「分组位置控制」横/竖两种布局。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_boxplot,
    ggplot,
    labs,
    scale_fill_manual,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, element_text, theme, theme_bw

SAMPLES = ["A1", "A2", "A3", "B1", "B2", "B3"]
MATRIX = {
    "A1": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "A2": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "A3": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "B1": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
    "B2": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
    "B3": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
}


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


_SAMPLE: list[str] = []
_GROUP: list[str] = []
_VALUE: list[float] = []
for sample in SAMPLES:
    _SAMPLE.extend([sample] * len(MATRIX[sample]))
    _GROUP.extend([sample[0]] * len(MATRIX[sample]))
    _VALUE.extend(float(value) for value in MATRIX[sample])

DATA = ColumnTable(
    [
        ("sample", _factor(_SAMPLE, SAMPLES)),
        ("group", _factor(_GROUP, ["A", "B"])),
        ("value", Column("float", _VALUE)),
    ]
)

SIZE = [6, 4.6]


def build():
    p = (
        ggplot(DATA, aes(x="sample", y="value", fill="group"))
        + geom_boxplot(width=0.62, position="dodge")
        + scale_fill_manual(values={"A": "#3C5488", "B": "#A6CEE3"})
        + scale_y_continuous(limits=(10, 21.5), expand=(0, 0))
        + labs(x="", y="")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.x": element_text(size=9),
            }
        )
    )
    return {"plot": p, "size": SIZE}
