"""图形示例：左右双向条形图（SRplot 100 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_left_right_bar_plot_100_en
原图：九个基因的 log2 倍数变化，正值向右、负值向左，方向决定填充色。

口径：`geom_col` 画正负方向 + `coord_flip()`；类别顺序由翻转前的 x 标度
（`scale_x_discrete(limits = GENES)`）决定。
"""

from ggcore.plot import (
    aes,
    coord_flip,
    geom_col,
    geom_hline,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.2, 4.8]

#: 9 行 × 2 列：基因 + log2 fold change（正上、负下）。
GENES = ["IL6", "TNF", "CXCL8", "MYC", "STAT3", "JUN", "FOS", "SOCS3", "DUSP1"]
FOLD_CHANGE = [3.4, 2.8, 2.1, 1.5, 0.9, -0.7, -1.4, -2.2, -3.1]
FILLS = {"Up": "#C0504D", "Down": "#4A90D9"}


def build():
    rows = {"gene": [], "fold_change": [], "direction": []}
    for gene, change in zip(GENES, FOLD_CHANGE, strict=True):
        rows["gene"].append(gene)
        rows["fold_change"].append(change)
        rows["direction"].append("Up" if change > 0 else "Down")
    p = (
        ggplot(
            to_column_table(rows),
            aes(x="gene", y="fold_change", fill="direction"),
        )
        + geom_col(width=0.68)
        + coord_flip()
        + geom_hline(yintercept=0.0, linewidth=0.6, colour="#555555")
        + scale_fill_manual(values=FILLS, name=None)
        # `coord_flip()` 之前基因在 x 轴上，类别顺序由 x 标度决定（翻转后渲染在 y 轴）。
        + scale_x_discrete(limits=GENES)
        + labs(title="Differential expression", x=None, y="log2 fold change")
        + theme_bw()
        + theme(**{"panel.grid.major.y": element_blank(), "legend.position": "top"})
    )
    return {"plot": p, "size": SIZE}
