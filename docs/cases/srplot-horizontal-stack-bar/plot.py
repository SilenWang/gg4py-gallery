"""图形示例：横向堆叠柱状图（SRplot 076 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_horizontal_stack_bar_plot_076_en
原图：七个样本 × 三种成分的占比，横向堆叠。

口径：`geom_col(position = position_stack())` + `coord_flip()`，填充色带 85% 透明度。
"""

from ggcore.plot import (
    aes,
    coord_flip,
    geom_col,
    ggplot,
    labs,
    position_stack,
    scale_fill_manual,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.4, 4.6]

SAMPLES = ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]
PARTS = ["Protein", "Lipid", "Carbohydrate"]
#: 三成分 × 七个样本的占比（每行相加为 100）。
SHARES = [
    [42, 38, 45, 36, 48, 40, 44],
    [33, 36, 30, 38, 28, 34, 31],
    [25, 26, 25, 26, 24, 26, 25],
]
#: 按成分名绑定颜色（离散 fill 轴按字母序，列表按行序绑定会错配）。
FILLS = {"Protein": "#E8743B", "Lipid": "#4A90D9", "Carbohydrate": "#59A14F"}


def build():
    rows = {"sample": [], "part": [], "share": []}
    for part, shares in zip(PARTS, SHARES, strict=True):
        for sample, share in zip(SAMPLES, shares, strict=True):
            rows["sample"].append(sample)
            rows["part"].append(part)
            rows["share"].append(float(share))
    p = (
        ggplot(to_column_table(rows), aes(x="sample", y="share", fill="part"))
        + geom_col(position=position_stack(), width=0.68, alpha=0.85)
        + coord_flip()
        + scale_fill_manual(values=FILLS, name="Component")
        + labs(title="Sample composition", x=None, y="Share (%)")
        + theme_bw()
        + theme(**{"panel.grid.major.y": element_blank(), "legend.position": "right"})
    )
    return {"plot": p, "size": SIZE}
