"""Ranking / 环形条形图：11 个登山区域的累计步道长度、平均爬升与步道数。

复刻自 R Graph Gallery「Circular barplot with R and ggplot2」
（https://r-graph-gallery.com/web-circular-barplot-with-R-and-ggplot2.html，
作者 Tobias Stadler）。数据是 TidyTuesday 2020-11-24 的 `hike_data.rds`
（https://github.com/rfordatascience/tidytuesday/raw/main/data/2020/2020-11-24/hike_data.rds）
按 R 原文的聚合口径算出来的：

    region      <- word(location, 1, sep = " -- ")
    length_num  <- as.numeric(sapply(strsplit(length, " "), "[[", 1))
    plot_df     <- group_by(region) |>
                   summarise(sum_length = sum(length_num),
                             mean_gain  = round(mean(as.numeric(gain))),
                             n          = n())

作图链保持原文：`geom_hline()` 画同心刻度、`geom_col()` 画累计长度（fill = 步道数）、
`geom_point()` 画平均爬升、`geom_segment()` 画平均爬升的虚线杆，最后 `coord_polar()`。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_hline,
    geom_linerange,
    geom_point,
    geom_text,
    ggplot,
    guide_colorsteps,
    guides,
    labs,
    scale_fill_gradientn,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, element_line, element_text, margin, theme
from ggio.frame import to_column_table

DATA = {
    # 按 sum_length 升序（R 里 reorder(region, sum_length)；离散轴从下往上排）。
    "region": [
        "Issaquah Alps",
        "Central Washington",
        "Puget Sound\n& Islands",
        "Southwest\nWashington",
        "Eastern\nWashington",
        "Mount Rainier\nArea",
        "South Cascades",
        "Olympic\nPeninsula",
        "Snoqualmie\nRegion",
        "Central Cascades",
        "North Cascades",
    ],
    "sum_length": [
        383.1,
        453.3,
        810.3,
        825.0,
        1333.6,
        1601.8,
        1630.3,
        1699.9,
        1915.3,
        2130.9,
        3346.5,
    ],
    "mean_gain": [973, 814, 452, 1185, 1591, 1874, 1649, 1572, 2206, 2260, 2500],
    "n": [77, 80, 191, 123, 143, 196, 193, 209, 219, 226, 301],
}

#: 与 region 同值的字符串列：label 用 categorical 列会退化成整数码。
DATA["region_label"] = list(DATA["region"])

SIZE = [9, 9]


def table() -> ColumnTable:
    """region 固定成「按 sum_length 升序」的 factor 水平（R 的 reorder()）。"""
    base = to_column_table(DATA)
    order = {name: index for index, name in enumerate(DATA["region"])}
    codes = np.asarray([order[name] for name in DATA["region"]], dtype=np.int32)
    region = Column("categorical", codes, levels=tuple(DATA["region"]))
    return ColumnTable(
        [(name, region if name == "region" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(
            table(),
            aes(x="region", y="sum_length", fill="n"),
        )
        # 同心刻度：每 1000 ft 一圈（原文用 geom_hline，极坐标下成圆环）。
        + geom_hline(
            yintercept=[1000, 2000, 3000],
            colour="#BDBDBD",
            linewidth=0.45,
        )
        + geom_col(width=0.8, alpha=0.9)
        # 平均爬升：点 + 虚线杆。
        + geom_point(aes(y="mean_gain"), size=3, colour="#252525")
        # 原文这里是 `geom_segment(y = 0, yend = 3000, linetype = "dashed")`。
        # 内核 53fe6b8 的 segment 在线性坐标下会做两次标度变换，改用语义等价的
        # `geom_linerange()` 画同一条径向杆。
        + geom_linerange(
            mapping=aes(x="region", ymin=0, ymax=3000),
            linetype="dashed",
            colour="#252525",
            linewidth=0.4,
        )
        # 坐标轴上的 1000 / 2000 / 3000 直接写在图里（原文用 annotate）。
        + geom_text(
            mapping=aes(x="region", y="y", label="label"),
            data=to_column_table(
                {
                    "region": ["Issaquah Alps", "Issaquah Alps", "Issaquah Alps"],
                    "y": [1100, 2100, 3100],
                    "label": ["1000", "2000", "3000"],
                    "n": [77, 77, 77],
                }
            ),
            size=2.8,
            colour="#252525",
            hjust=0,
        )
        # 负的下界只用来留出中心孔洞（原文 limits = c(-1500, 3500)）。
        + scale_y_continuous(limits=(-1500, 4300), expand=(0, 0), breaks=(0, 1000, 2000, 3000))
        + geom_text(
            mapping=aes(x="region", y=3900, label="region_label"),
            size=3.1,
            colour="#252525",
            lineheight=0.95,
            vjust=0,
        )
        + scale_fill_gradientn(
            name="Amount of Tracks",
            colours=("#6C5B7B", "#C06C84", "#F67280", "#F8B195"),
        )
        + guides(fill=guide_colorsteps(barwidth=15, barheight=0.5, title_position="top"))
        + coord_polar()
        + theme_minimal()
        + theme(
            **{
                "axis.title": element_blank(),
                "axis.ticks": element_blank(),
                "axis.text.y": element_blank(),
                "axis.text.x": element_blank(),
                "panel.grid": element_blank(),
                "panel.grid.major": element_line(colour="#D5D5D5", linewidth=0.45),
                "legend.position": "bottom",
                "plot.title": element_text(size=15, face="bold", colour="#1A1A1A"),
                "plot.subtitle": element_text(size=9, colour="#4D4D4D"),
                "plot.caption": element_text(size=7, colour="#7F7F7F", hjust=0),
                # 原文 caption 两行，底部留够边距避免第二行被裁。
                "plot.margin": margin(10, 15, 30, 15),
            }
        )
        + labs(
            title="Hiking Locations in Washington",
            subtitle=(
                "This visualization shows the cummulative length of tracks, the amount of tracks "
                "and the mean gain in elevation per location."
            ),
            caption=(
                "Data Visualization by Tobias Stadler\n"
                "Source: TidyTuesday 2020-11-24 (Washington Trails Association)"
            ),
        )
    )
    return {"plot": p, "size": SIZE}
