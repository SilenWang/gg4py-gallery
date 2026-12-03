"""Ranking / 双向条形图：NYT 风格的「法案影响」分组收支图。

复刻自 R Graph Gallery「Diverging Barplot with R and ggplot2」
（https://r-graph-gallery.com/web-diverging-bar-plot-recreated-from-nytimes.html，
作者 Spencer Schien）。核心是 `scale_fill_identity()` / `scale_color_identity()`：
颜色直接写在数据列里，柱子与文字各取一份；`geom_hline()` 充当 x 轴，
标签用 `vjust` 决定落在柱子上方还是下方，`coord_cartesian(clip = "off")` 让
溢出的文字不被裁掉。

R 侧逻辑：

    ggplot(d, aes(household_group, est_change,
                  fill = ifelse(est_change > 0, chart_cols[2], chart_cols[1]),
                  color = ifelse(est_change > 0, chart_cols[2], chart_cols[1]))) +
      geom_col() + geom_hline(yintercept = 0) +
      geom_text(aes(label = label_percent(0.1)(est_change),
                    vjust = ifelse(est_change < 0, 1.5, -0.5))) +
      geom_text(aes(label = household_group,
                    y = ifelse(est_change > 0, -0.005, 0.005)), color = "grey50") +
      scale_fill_identity() + scale_color_identity() +
      coord_cartesian(clip = "off") + theme_void()
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_col,
    geom_hline,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    scale_x_discrete,
    theme_void,
)
from ggcore.theme import element_text, margin, theme
from ggio.frame import to_column_table

#: 原图色板：负向 / 正向。
NEG = "#d35400"
POS = "#58a497"

#: 住户分组（标签里的换行与原图一致）。
GROUPS = [
    "Bottom\n10%",
    "10th-\n20th",
    "20th-\n30%",
    "30th-\n40%",
    "40th-\n50%",
    "50th-\n60%",
    "60th-\n70%",
    "70th-\n80%",
    "80th-\n90%",
    "Top\n10%",
]

#: `est_change` 是原图读出的估计变化（比例）。
CHANGES = [-0.039, -0.012, -0.004, 0.001, 0.005, 0.008, 0.011, 0.013, 0.015, 0.023]


def percent(value: float) -> str:
    """R `label_percent(accuracy = 0.1)`：保留一位小数，负数带 `-`、正数带 `+`。"""
    text = f"{abs(value) * 100:.1f}%"
    return ("-" if value < 0 else "+") + text


DATA = {
    "grp": GROUPS,
    # 与 grp 同值的字符串列：label 用 categorical 列会退化成整数码。
    "grp_label": GROUPS,
    "est_change": CHANGES,
    "fill": [NEG if value < 0 else POS for value in CHANGES],
    "colour": [NEG if value < 0 else POS for value in CHANGES],
    "label": [percent(value) for value in CHANGES],
    # 值标签：负值放在柱子下方、正值放上方（R 的 vjust = 1.5 / -0.5）。
    "label_vjust": [1.5 if value < 0 else -0.5 for value in CHANGES],
    # 分组名当 x 轴标签：负值写在上方、正值写在下方（R 的 y = ±0.005）。
    "group_y": [-0.005 if value > 0 else 0.005 for value in CHANGES],
}

SIZE = [8, 6]


def table() -> ColumnTable:
    """分组用显式 factor 水平，保证升序不是字典序（R 里 `factor(levels = ...)`）。"""
    base = to_column_table(DATA)
    order = {name: index for index, name in enumerate(GROUPS)}
    codes = np.asarray([order[name] for name in DATA["grp"]], dtype=np.int32)
    group = Column("categorical", codes, levels=tuple(GROUPS))
    return ColumnTable(
        [(name, group if name == "grp" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(
            table(),
            aes(x="grp", y="est_change", fill="fill", color="colour"),
        )
        + geom_col(width=0.82)
        + geom_hline(yintercept=0, colour="#333333", linewidth=0.6)
        + geom_text(
            aes(label="label", vjust="label_vjust"),
            size=3.4,
            fontface="bold",
        )
        # 分组名贴着零线放（R 的第二个 geom_text(y = ±0.005)），不是底部轴标签。
        + geom_text(
            aes(label="grp_label", y="group_y"),
            size=3.1,
            colour="#7F7F7F",
            lineheight=1.0,
        )
        + scale_x_discrete(limits=GROUPS)
        + scale_fill_identity()
        + scale_color_identity()
        + coord_cartesian(clip="off")
        + theme_void()
        + theme(
            **{
                "plot.margin": margin(10, 20, 45, 20),
                "plot.title": element_text(size=15, face="bold", colour="#1A1A1A"),
                "plot.subtitle": element_text(size=10.5, colour="#4D4D4D"),
                "plot.caption": element_text(size=8.5, colour="#7F7F7F", hjust=0),
            }
        )
        + labs(
            title="How the Bill Would Affect Households at Different Income Ranks",
            subtitle="Estimated annual average change in resources between 2026-34",
            caption=(
                "Note: Estimated annual average effect of the Houseversion of the One Big Beautiful Bill Act "
                "on after-tax\nincome. Groups are based on income adjusted for household size. "
                "Source: Congressional Budget Office"
            ),
        )
    )
    return {"plot": p, "size": SIZE}
