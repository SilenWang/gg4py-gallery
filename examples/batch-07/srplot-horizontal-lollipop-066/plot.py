"""SRplot 066：横向棒棒糖图（GO 富集 −log10(p)，点按亚类着色）。

数据是页面 demo 的 30 条 GO 条目。灰色横线从 0 拉到 −log10(p)，点按
BP/CC/MF 着色；条目顺序与 demo 一致（第一条在最上面）。

灰线用 `geom_linerange(xmin = 0, xmax = −log10(p))`：内核 53fe6b85 的
`geom_segment` 在 30 行时端点被二次变换，30 段全部压到面板底部（实测 Δy
11.3pt，应有 342.3pt，且 x 终点只到 236.7 而非 459.4）；行数越少越轻，
n=1 正常。linerange 是同一几何的正确入口。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_linerange,
    geom_point,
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


# 数值 y 从下往上，倒序后第一条 GO 落在最上面（与页面一致）。
_POS = [float(index) for index in range(len(TERMS), 0, -1)]

DATA = ColumnTable(
    [
        # 横线要 xend / yend = 两端：数值位置 + 零列比离散轴的 xend 稳。
        ("pos", Column("float", _POS)),
        ("zero", Column("float", [0.0] * len(TERMS))),
        # yend 用同值的另一列（x / y 与 xend / yend 指向同一列会被合并）。
        ("pos_end", Column("float", _POS)),
        ("pval", Column("float", [pval for _, pval, _, _ in TERMS])),
        ("subgroup", _factor([group for _, _, _, group in TERMS], SUBGROUPS)),
    ]
)

COLOURS = {
    "Biological process": "#E64B35",
    "Cellular component": "#4DBBD5",
    "Molecular function": "#00A087",
}

SIZE = [7, 6]


def build():
    p = (
        ggplot(DATA, aes(y="pos"))
        + geom_linerange(aes(xmin="zero", xmax="pval"), colour="#BFBFBF", linewidth=0.7)
        + geom_point(aes(x="pval", y="pos", colour="subgroup"), size=3.6)
        + scale_colour_manual(values=COLOURS)
        + scale_y_continuous(
            breaks=range(1, len(TERMS) + 1),
            labels=[term for term, _, _, _ in reversed(TERMS)],
            limits=(0.4, len(TERMS) + 0.6),
            expand=(0, 0),
        )
        + scale_x_continuous(limits=(0, 6.9), expand=(0, 0))
        + labs(x="Pathway", y="-log10(P)", colour="")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.y": element_text(size=7.5),
                "legend.position": "top",
                "legend.direction": "horizontal",
            }
        )
    )
    return {"plot": p, "size": SIZE}
