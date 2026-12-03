"""图形示例：点条图（SRplot 077 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_horizontal_dot_bar_plot_077_en
原图：七条通路各有一个计数；一条从 0 拉起的细线 + 整数位置上的点，双编码。

口径：横条用 `geom_errorbarh(xmin = 0, xmax = count, height = 0)`，点阵用
`geom_point` 画 1..count 的整数位置。
"""

from ggcore.plot import (
    aes,
    geom_errorbarh,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_discrete,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.2, 4.6]

#: 7 行 × 2 列：通路 + 计数。
COUNTS = {
    "Apoptosis": 12,
    "Cell cycle": 10,
    "DNA repair": 9,
    "Immune response": 7,
    "Metabolism": 5,
    "Signaling": 2,
    "Transport": 4,
}
#: 行序按字母序：离散轴标签也按字母序排，两边必须同序，条/点才落在对的标签上。
CATEGORIES = list(COUNTS)


def build():
    bars = {"category": [], "zero": [], "count": []}
    dots = {"category": [], "step": []}
    for name in CATEGORIES:
        count = COUNTS[name]
        bars["category"].append(name)
        bars["zero"].append(0.0)
        bars["count"].append(float(count))
        for step in range(1, count + 1):
            dots["category"].append(name)
            dots["step"].append(step)
    p = (
        ggplot(to_column_table(bars), aes(y="category"))
        + geom_errorbarh(
            aes(xmin="zero", xmax="count", y="category"),
            height=0,
            linewidth=0.7,
            colour="#B9C8D6",
        )
        + geom_point(
            mapping=aes(x="step", y="category"),
            data=to_column_table(dots),
            size=3.0,
            colour="#2C6E9B",
        )
        + scale_y_discrete(limits=CATEGORIES)
        + scale_x_continuous(breaks=list(range(0, 14)))
        + labs(title="Gene count by pathway", x="Gene count", y=None)
        + theme_bw()
        + theme(**{"panel.grid.major.y": element_blank(), "panel.grid.minor": element_blank()})
    )
    return {"plot": p, "size": SIZE}
