"""图形示例：竖向堆叠柱状图（SRplot 075 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_vertical_stack_bar_plot_075_en
原图：八种细胞类型 × 三个细胞周期相位（G1 / S / G2）的占比堆叠。

口径：`geom_col(position = position_stack())`，三相位固定配色，x 轴标签旋转 35°。
"""

from ggcore.plot import (
    aes,
    geom_col,
    ggplot,
    labs,
    position_stack,
    scale_fill_manual,
    theme_bw,
)
from ggcore.theme import element_blank, element_text, theme
from ggio.frame import to_column_table

SIZE = [7.6, 4.8]

CELL_TYPES = [
    "T cell",
    "B cell",
    "NK cell",
    "Monocyte",
    "Macrophage",
    "Dendritic",
    "Neutrophil",
    "Platelet",
]
PHASES = ["G1", "S", "G2"]
#: 三相位 × 八种细胞的占比（每组三值相加约等于 100）。
SHARES = [
    [58, 62, 55, 64, 51, 60, 66, 57],
    [26, 23, 29, 22, 31, 25, 21, 27],
    [16, 15, 16, 14, 18, 15, 13, 16],
]
#: 按相位名绑定颜色：离散 fill 轴的图例 / 段色都按字母序走，列表按行序绑定会错配。
FILLS = {"G1": "#7FB3D5", "S": "#F5B041", "G2": "#58D68D"}


def build():
    rows = {"cell": [], "phase": [], "share": []}
    for phase, shares in zip(PHASES, SHARES, strict=True):
        for cell, share in zip(CELL_TYPES, shares, strict=True):
            rows["cell"].append(cell)
            rows["phase"].append(phase)
            rows["share"].append(float(share))
    p = (
        ggplot(to_column_table(rows), aes(x="cell", y="share", fill="phase"))
        + geom_col(position=position_stack(), width=0.66)
        + scale_fill_manual(values=FILLS, name="Phase")
        + labs(title="Cell cycle phase composition", x=None, y="Share of cells (%)")
        + theme_bw()
        + theme(
            **{
                "panel.grid.major.x": element_blank(),
                "legend.position": "right",
                # 八种细胞类型横向排不下，旋转 35° 并右对齐。
                "axis.text.x": element_text(angle=35, hjust=1.0),
            }
        )
    )
    return {"plot": p, "size": SIZE}
