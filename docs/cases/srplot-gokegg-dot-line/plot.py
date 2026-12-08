"""图形示例：GO/KEGG 富集点线图（SRplot 111 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_GO_KEGG_bar_dot_plot_111_en
demo 数据 17 行 × 5 列（Term / Category / Count / Pvalue / Regulation）。

原图口径：每组（BP、KEGG）内按 Up 在上、Down 在下，再按 Pvalue 升序排列；
横轴是 -log10(Pvalue)，线从 0 拉到该值（线长即显著性），末端的点大小映射
基因数 Count，颜色按 Up / Down。组间留一行空隙，与页面 "Up is on top,
Down is on bottom" 及 P order 默认一致。

连线用 `geom_linerange(xmin = 0, xmax = -log10(P))`：内核 53fe6b85 的
`geom_segment` 在多行时会二次变换端点（见 srplot-horizontal-lollipop-066），
linerange 是横向区间的正确入口。数据全部内联，浏览器编辑器不读磁盘。
"""

import math

from ggcore.plot import (
    aes,
    geom_linerange,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_size_area,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_line, element_text, theme
from ggio.frame import to_column_table

SIZE = [8.6, 6.2]

#: 页面 demo 数据（111_GO_KEGG_bardot_plot_en.xlsx），17 行 × 5 列。
#: 字段顺序：Term / Category / Count / Pvalue / Regulation。
ROWS = [
    ("trans-synaptic signaling", "BP", 90, 8.22912e-80, "Up"),
    ("chemical synaptic transmission", "BP", 90, 3.482e-79, "Up"),
    ("nervous system development", "BP", 208, 3.6054e-72, "Up"),
    ("neuron differentiation", "BP", 129, 2.11643e-55, "Up"),
    ("neurogenesis", "BP", 145, 1.73622e-54, "Up"),
    ("PI3K-Akt signaling pathway", "BP", 111, 3.64964e-55, "Down"),
    ("cell-cell signaling", "BP", 152, 1.30652e-52, "Down"),
    ("ECM-receptor interaction", "KEGG", 44, 2.18609e-15, "Up"),
    ("Systemic lupus erythematosus", "KEGG", 54, 8.39815e-12, "Up"),
    ("Viral myocarditis", "KEGG", 28, 1.09071e-8, "Up"),
    ("Cell adhesion molecules (CAMs)", "KEGG", 48, 7.85629e-8, "Up"),
    ("PI3K-Akt signaling pathway", "KEGG", 90, 2.20274e-7, "Up"),
    ("Cell cycle", "KEGG", 53, 5.74914e-13, "Down"),
    ("Staphylococcus aureus infection", "KEGG", 28, 2.44963e-9, "Down"),
    ("Focal adhesion", "KEGG", 63, 2.53862e-8, "Down"),
    ("Pathways in cancer", "KEGG", 102, 1.40718e-7, "Down"),
    ("Small cell lung cancer", "KEGG", 33, 3.20094e-7, "Down"),
]

UP_COLOUR = "#F8766D"
DOWN_COLOUR = "#00BFC4"
CATEGORY_ORDER = {"BP": 0, "KEGG": 1}
REGULATION_ORDER = {"Up": 0, "Down": 1}


def _ordered_positions(rows):
    """组内先 Up 后 Down、再按 Pvalue 升序；组间留一行空隙。

    返回与排序后行同序的数值 y（从上往下递减），供连续轴 + 显式 breaks 用。
    """
    ordered = sorted(
        rows,
        key=lambda row: (CATEGORY_ORDER[row[1]], REGULATION_ORDER[row[4]], row[3]),
    )
    positions = []
    y = float(len(ordered) + 1)
    previous = None
    for row in ordered:
        if previous is not None and row[1] != previous:
            y -= 0.5
        positions.append(y)
        y -= 1.0
        previous = row[1]
    return ordered, positions


_ORDERED, _POSITIONS = _ordered_positions(ROWS)


def _table(rows):
    """rows 是 (row, pos) 对：只取画线/画点需要的列。"""
    return to_column_table(
        {
            "term": [row[0] for row, _ in rows],
            "logp": [-math.log10(row[3]) for row, _ in rows],
            "count": [row[2] for row, _ in rows],
            "regulation": [row[4] for row, _ in rows],
            "zero": [0.0 for _ in rows],
            "pos": [pos for _, pos in rows],
        }
    )


_DRAWN = list(zip(_ORDERED, _POSITIONS))
UP = [(row, pos) for row, pos in _DRAWN if row[4] == "Up"]
DOWN = [(row, pos) for row, pos in _DRAWN if row[4] == "Down"]


def build():
    p = (
        ggplot(_table(_DRAWN), aes(y="pos"))
        + geom_linerange(
            mapping=aes(xmin="zero", xmax="logp"),
            data=_table(UP),
            colour=UP_COLOUR,
            linewidth=7.0,
        )
        + geom_linerange(
            mapping=aes(xmin="zero", xmax="logp"),
            data=_table(DOWN),
            colour=DOWN_COLOUR,
            linewidth=7.0,
        )
        + geom_point(aes(x="logp", y="pos", colour="regulation", size="count"))
        + scale_colour_manual(values={"Up": UP_COLOUR, "Down": DOWN_COLOUR})
        + scale_size_area(max_size=12.0, breaks=[30, 60, 90, 120, 180])
        + scale_y_continuous(
            breaks=_POSITIONS,
            labels=[row[0] for row in _ORDERED],
            limits=(0.4, len(_ORDERED) + 2.2),
            expand=(0, 0),
        )
        + scale_x_continuous(limits=(0, 90), breaks=[0, 20, 40, 60, 80], expand=(0, 0))
        + labs(x="-log10(Pvalue)", y=None, colour=None, size="Count")
        + theme_bw()
        + theme(
            **{
                "panel.grid.major.y": element_blank(),
                "panel.grid.minor": element_blank(),
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.y": element_text(size=7.4),
                "legend.position": "right",
            }
        )
    )
    return {"plot": p, "size": SIZE}
