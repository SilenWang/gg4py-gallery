"""图形示例：竖向点图（SRplot 074 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_vertical_dot_bar_plot_074_en
原图：六条通路各有一个计数，计数展开成 1、2、3… 的整数点。

口径：y 轴是离散类别，`geom_point` 在整数位置画点；`scale_y_discrete(limits=)`
保持页面顺序。
"""

from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_discrete,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.0, 4.4]

#: 通路 → 富集基因数（1 行样例里是 6 个计数）。
COUNTS = {
    "Apoptosis": 8,
    "Cell cycle": 7,
    "DNA repair": 6,
    "Immune response": 5,
    "Metabolism": 4,
    "Transport": 3,
}
CATEGORIES = list(COUNTS)


def build():
    category: list[str] = []
    step: list[int] = []
    for name in CATEGORIES:
        for position in range(1, COUNTS[name] + 1):
            category.append(name)
            step.append(position)
    p = (
        ggplot(to_column_table({"category": category, "step": step}), aes(x="step", y="category"))
        + geom_point(size=3.0, colour="#2C6E9B")
        # `limits` 自上而下列出类别，保持参考页的顺序。
        + scale_y_discrete(limits=CATEGORIES)
        + scale_x_continuous(breaks=list(range(0, 10)))
        + labs(title="Enriched genes per pathway", x="Gene count", y=None)
        + theme_bw()
        + theme(**{"panel.grid.major.y": element_blank(), "panel.grid.minor": element_blank()})
    )
    return {"plot": p, "size": SIZE}
