"""SRplot 062：横向条形图（30 个 GO 条目，按 BP/CC/MF 分组配色 + 数值标签）。

数据是页面 demo（GO × gene_number × group）。`coord_flip()` 把纵向柱翻横，
条目顺序按 demo 原顺序（BP 10 条 → CC 10 条 → MF 10 条），数值标在条端。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_flip,
    geom_col,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_line, element_text, margin, theme, theme_bw

TERMS = [
    ("cellular process", 95, "BP"),
    ("metabolic process", 76, "BP"),
    ("organic substance metabolic process", 75, "BP"),
    ("primary metabolic process", 73, "BP"),
    ("nitrogen compound metabolic process", 72, "BP"),
    ("cellular metabolic process", 72, "BP"),
    ("regulation of biological process", 72, "BP"),
    ("biological regulation", 72, "BP"),
    ("macromolecule metabolic process", 67, "BP"),
    ("cellular macromolecule metabolic process", 52, "BP"),
    ("endomembrane system", 97, "CC"),
    ("nucleoplasm", 89, "CC"),
    ("cytoskeleton", 61, "CC"),
    ("cell projection", 59, "CC"),
    ("neuron part", 57, "CC"),
    ("plasma membrane bounded cell projection", 57, "CC"),
    ("mitochondrion", 50, "CC"),
    ("organelle membrane", 49, "CC"),
    ("vesicle", 46, "CC"),
    ("endoplasmic reticulum", 43, "CC"),
    ("nucleic acid binding", 96, "MF"),
    ("cation binding", 93, "MF"),
    ("metal ion binding", 92, "MF"),
    ("anion binding", 87, "MF"),
    ("small molecule binding", 80, "MF"),
    ("transferase activity", 73, "MF"),
    ("enzyme binding", 73, "MF"),
    ("nucleotide binding", 68, "MF"),
    ("nucleoside phosphate binding", 68, "MF"),
    ("carbohydrate derivative binding", 68, "MF"),
]


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


# 离散 y 轴从下往上摆，倒序后第一条 GO 落在最上面（与页面一致）。
_LEVELS = [term for term, _, _ in reversed(TERMS)]

DATA = ColumnTable(
    [
        ("term", _factor([term for term, _, _ in TERMS], _LEVELS)),
        ("group", _factor([group for _, _, group in TERMS], ["BP", "CC", "MF"])),
        ("genes", Column("float", [float(count) for _, count, _ in TERMS])),
        ("label", Column("str", [str(count) for _, count, _ in TERMS])),
    ]
)

COLOURS = {"BP": "#E64B35", "CC": "#4DBBD5", "MF": "#00A087"}

SIZE = [6, 6]


def build():
    p = (
        ggplot(DATA, aes(x="term", y="genes", fill="group"))
        + geom_col(width=0.7)
        + coord_flip()
        + geom_text(aes(label="label"), hjust=-0.15, size=2.4)
        + scale_fill_manual(values=COLOURS)
        + scale_y_continuous(limits=(0, 108), expand=(0, 0))
        + labs(x="gene_number", y="", fill="group")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.y": element_text(size=7.5),
                # 两个最长的 GO 名左端会越过画布（实测 −3.75pt / −0.85pt），左留白补 24pt。
                "plot.margin": margin(5.5, 5.5, 5.5, 24),
                "legend.position": "right",
            }
        )
    )
    return {"plot": p, "size": SIZE}
