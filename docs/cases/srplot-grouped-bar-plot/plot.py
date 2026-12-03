"""图形示例：多分组柱状图（SRplot 073 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_group_vertical_barplots_073_en
原图：六个通路 × 两组的分组柱，带误差线与数值标签。

口径：`geom_col(position = position_dodge())` + `geom_errorbar` + `geom_text`，
组名按字母序 `Control` / `Treated`，`scale_fill_manual(limits = GROUPS)` 钉住
图例顺序、色值绑定与 dodge 左右三者一致。
"""

from ggcore.plot import (
    aes,
    geom_col,
    geom_errorbar,
    geom_text,
    ggplot,
    labs,
    position_dodge,
    scale_fill_manual,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.4, 4.8]

CATEGORIES = ["PI3K", "MAPK", "JAK-STAT", "TGF-beta", "Wnt", "Notch"]
#: 两组按字母序排列：图例顺序、dodge 左右与色值绑定都跟着这个顺序走。
GROUPS = ["Control", "Treated"]
#: 两组 × 六个通路的柱高（富集分数）。
VALUES = [
    [68.4, 55.2, 47.8, 39.5, 31.2, 24.6],
    [82.1, 63.7, 58.9, 44.1, 41.8, 30.3],
]
#: 与 `VALUES` 同形的标准差。
SDS = [
    [4.1, 3.6, 3.2, 2.8, 2.4, 2.0],
    [5.0, 4.4, 3.9, 3.1, 3.0, 2.6],
]
FILLS = ["#4A90D9", "#E8743B"]
DODGE = 0.78


def build():
    rows = {"category": [], "group": [], "value": [], "lower": [], "upper": [], "label": []}
    for group, values, sds in zip(GROUPS, VALUES, SDS, strict=True):
        for category, value, sd in zip(CATEGORIES, values, sds, strict=True):
            rows["category"].append(category)
            rows["group"].append(group)
            rows["value"].append(value)
            rows["lower"].append(round(value - sd, 2))
            rows["upper"].append(round(value + sd, 2))
            rows["label"].append(f"{value:.1f}")
    dodge = position_dodge(width=DODGE)
    p = (
        ggplot(to_column_table(rows), aes(x="category", y="value", fill="group"))
        + geom_col(position=dodge, width=0.7)
        + geom_errorbar(
            aes(ymin="lower", ymax="upper"),
            position=dodge,
            width=0.18,
            linewidth=0.6,
            colour="#333333",
        )
        + geom_text(
            aes(label="label", group="group"),
            position=dodge,
            vjust=-2.6,
            size=2.9,
            colour="#333333",
        )
        # `limits` 钉住图例顺序与色值绑定：Control 蓝、Treated 橙（与 `GROUPS` 同序）。
        + scale_fill_manual(values=FILLS, name=None, limits=GROUPS)
        + labs(title="Pathway enrichment score", x=None, y="Enrichment score")
        + theme_bw()
        + theme(**{"panel.grid.major.x": element_blank(), "legend.position": "top"})
    )
    return {"plot": p, "size": SIZE}
