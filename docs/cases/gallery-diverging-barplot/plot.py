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
    "group": GROUPS,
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
    codes = np.asarray([order[name] for name in DATA["group"]], dtype=np.int32)
    group = Column("categorical", codes, levels=tuple(GROUPS))
    return ColumnTable(
        [(name, group if name == "group" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(
            table(),
            aes(x="group", y="est_change", fill="fill", color="colour"),
        )
        + geom_col(width=0.82)
        + geom_hline(yintercept=0, colour="#333333", linewidth=0.6)
        + geom_text(
            aes(label="label", vjust="label_vjust"),
            size=3.4,
            fontface="bold",
        )
        + scale_x_discrete(limits=GROUPS)
        + scale_fill_identity()
        + scale_color_identity()
        + coord_cartesian(clip="off")
        + theme_void()
        + theme(
            **{
                "axis.text": element_text(colour="#7F7F7F"),
                "plot.margin": margin(10, 20, 30, 20),
            }
        )
    )
    return {"plot": p, "size": SIZE}
