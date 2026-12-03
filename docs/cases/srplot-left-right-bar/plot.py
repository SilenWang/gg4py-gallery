"""图形示例：左右双向条形图（SRplot 100 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_left_right_bar_plot_100_en
原图：九个基因的 log2 倍数变化，正值向右、负值向左，方向决定填充色。

口径：`geom_rect` 按数值 y 位置画每根条（`xmin` / `xmax` 取 0 与数值的较小 / 较大者），
标签用 `scale_y_continuous(breaks = 0..8, labels = GENES)` 钉住——离散轴交给数值位置
决定，不依赖离散轴自身的排序（否则标签按字母序、条按行序落位，会整列错位）。
"""

from ggcore.plot import (
    aes,
    geom_rect,
    geom_vline,
    ggplot,
    labs,
    scale_fill_manual,
    scale_y_continuous,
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
    rows = {"xmin": [], "xmax": [], "ymin": [], "ymax": [], "direction": []}
    for i, change in enumerate(FOLD_CHANGE):
        rows["xmin"].append(min(0.0, change))
        rows["xmax"].append(max(0.0, change))
        rows["ymin"].append(i - 0.3)
        rows["ymax"].append(i + 0.3)
        rows["direction"].append("Up" if change > 0 else "Down")
    p = (
        ggplot(
            to_column_table(rows),
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="direction"),
        )
        + geom_rect()
        + geom_vline(xintercept=0.0, linewidth=0.6, colour="#555555")
        + scale_fill_manual(values=FILLS, name=None)
        # 标签钉在数值位置上：第 i 行就是第 i 个基因，不受离散轴排序影响。
        + scale_y_continuous(
            breaks=[float(i) for i in range(len(GENES))],
            labels=GENES,
        )
        + labs(title="Differential expression", x="log2 fold change", y=None)
        + theme_bw()
        + theme(**{"panel.grid.major.y": element_blank(), "legend.position": "top"})
    )
    return {"plot": p, "size": SIZE}
