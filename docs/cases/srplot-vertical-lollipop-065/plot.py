"""SRplot 065：纵向棒棒糖图（GO 富集 −log10(p) + 点内 count）。

数据是页面 demo（30 条 GO × −log10(p) × count × 亚类）。每条从 0 拉一根
竖线到 −log10(p)，点按 BP/CC/MF 着色，count 写在点上（随 x 轴转 90°）。

竖线用 `geom_linerange(ymin = 0, ymax = y)`：内核 53fe6b85 的 `geom_segment`
画 `x == xend` 的零宽竖线会全部错位（实测塌在左下角），linerange 是同一几何的
正确入口（横向棒棒糖 066 的 `geom_segment` 则正常）。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_linerange,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, element_text, theme, theme_bw

TERMS = [
    ("single-organism metabolic process", 6.01, 33, "Biological process"),
    ("cellular response to stress", 5.24, 27, "Biological process"),
    ("phosphate-containing compound metabolic process", 5.0, 11, "Biological process"),
    ("cellular metabolic process", 4.96, 13, "Biological process"),
    ("phosphorus metabolic process", 4.93, 12, "Biological process"),
    ("nucleobase-containing compound catabolic process", 4.68, 15, "Biological process"),
    ("cellular response to stimulus", 4.59, 12, "Biological process"),
    ("positive regulation of protein metabolic process", 4.59, 13, "Biological process"),
    ("regulation of protein metabolic process", 4.58, 9, "Biological process"),
    ("aromatic compound catabolic process", 4.52, 16, "Biological process"),
    ("cytosol", 6.52, 18, "Cellular component"),
    ("intracellular organelle lumen", 4.98, 15, "Cellular component"),
    ("membrane-enclosed lumen", 4.85, 16, "Cellular component"),
    ("organelle lumen", 4.81, 13, "Cellular component"),
    ("vesicle", 4.61, 19, "Cellular component"),
    ("membrane-bounded vesicle", 4.32, 10, "Cellular component"),
    ("anchoring junction", 4.3, 12, "Cellular component"),
    ("adherens junction", 4.18, 12, "Cellular component"),
    ("extracellular organelle", 4.1, 19, "Cellular component"),
    ("extracellular membrane-bounded organelle", 4.1, 21, "Cellular component"),
    ("poly(A) RNA binding", 5.31, 18, "Molecular function"),
    ("RNA binding", 3.77, 15, "Molecular function"),
    ("protein phosphatase binding", 3.05, 19, "Molecular function"),
    ("protein binding", 2.55, 14, "Molecular function"),
    ("S100 protein binding", 2.55, 5, "Molecular function"),
    ("phosphatase binding", 2.43, 15, "Molecular function"),
    ("ubiquitin protein ligase binding", 2.41, 18, "Molecular function"),
    ("small conjugating protein ligase binding", 2.41, 18, "Molecular function"),
    ("enzyme binding", 2.34, 15, "Molecular function"),
    ("structural constituent of muscle", 2.31, 10, "Molecular function"),
]

SUBGROUPS = ["Biological process", "Cellular component", "Molecular function"]


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


_POS = [float(index) for index in range(1, len(TERMS) + 1)]

DATA = ColumnTable(
    [
        # 横轴用数值位置 + 标签映射：30 个条目按 demo 顺序排开（离散轴留给标签）。
        ("x", Column("float", _POS)),
        ("ymin", Column("float", [0.0] * len(TERMS))),
        ("ymax", Column("float", [pval for _, pval, _, _ in TERMS])),
        ("subgroup", _factor([group for _, _, _, group in TERMS], SUBGROUPS)),
        ("count", Column("str", [str(count) for _, _, count, _ in TERMS])),
    ]
)

COLOURS = {
    "Biological process": "#E64B35",
    "Cellular component": "#4DBBD5",
    "Molecular function": "#00A087",
}

SIZE = [7, 5.2]


def build():
    p = (
        ggplot(DATA, aes(x="x", ymin="ymin", ymax="ymax", colour="subgroup"))
        + geom_linerange(linewidth=0.7)
        + geom_point(aes(y="ymax"), size=3.4)
        # 参考图：count 是黑色水平字、压在点上（不是随轴旋转的分组色）。
        + geom_text(aes(y="ymax", label="count"), colour="black", size=2.6)
        + scale_colour_manual(values=COLOURS)
        + scale_x_continuous(
            breaks=range(1, len(TERMS) + 1),
            labels=[term for term, _, _, _ in TERMS],
            limits=(0.4, len(TERMS) + 0.6),
            expand=(0, 0),
        )
        + scale_y_continuous(limits=(0, 7.2), expand=(0, 0))
        + labs(x="GOterm", y="-log10(p)", colour="")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.x": element_text(angle=90, hjust=1, vjust=0.5, size=7),
                "legend.position": "top",
                "legend.direction": "horizontal",
            }
        )
    )
    return {"plot": p, "size": SIZE}
