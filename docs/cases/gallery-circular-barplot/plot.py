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

from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_hline,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_colorsteps,
    guides,
    labs,
    scale_fill_gradientn,
    scale_x_discrete,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, element_text, theme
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

SIZE = [9, 9]


def build():
    p = (
        ggplot(
            to_column_table(DATA),
            aes(x="region", y="sum_length", fill="n"),
        )
        # 同心刻度：每 1000 ft 一圈。
        + geom_hline(
            yintercept=[0, 1000, 2000, 3000],
            colour="#E6E6E6",
            linewidth=0.6,
        )
        + geom_col(width=0.8, alpha=0.9)
        # 平均爬升：点 + 虚线杆。
        + geom_point(aes(y="mean_gain"), size=2.4, colour="#252525")
        + geom_segment(
            aes(xend="region", y=0, yend=3000),
            linetype="dashed",
            colour="#252525",
            linewidth=0.4,
        )
        # 坐标轴上的 1000 / 2000 / 3000 直接写在图里（原文用 annotate）。
        + geom_text(
            mapping=aes(x="region", y="y", label="label"),
            data=to_column_table(
                {
                    "region": ["North Cascades", "North Cascades", "North Cascades"],
                    "y": [1100, 2100, 3100],
                    "label": ["1000", "2000", "3000"],
                    "n": [301, 301, 301],
                }
            ),
            size=2.8,
            colour="#252525",
            hjust=0.5,
        )
        + scale_y_continuous(limits=(0, 4200), expand=(0, 0), breaks=(0, 1000, 2000, 3000))
        + geom_text(
            mapping=aes(x="region", y=3900, label="region"),
            size=3.1,
            colour="#252525",
            lineheight=0.95,
        )
        + scale_x_discrete(expand=(0.5, 0.5))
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
                "axis.text.x": element_text(colour="#252525", size=8.5),
                "panel.grid": element_blank(),
                "legend.position": "bottom",
            }
        )
        + labs(caption="Data: TidyTuesday 2020-11-24 (Washington Trails Association)")
    )
    return {"plot": p, "size": SIZE}
