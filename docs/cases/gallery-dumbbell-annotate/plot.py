"""R Graph Gallery 哑铃图 + 自定义标注（Dumbell chart with custom annotations）。

源：https://r-graph-gallery.com/web-dumbell-chart.html
原页复刻 Cédric Scherer 的德甲球队哑铃图（annotations + 配色主题）。按
SIL-1248 seq 112 与内核 B1-EQ-ANNO 等价标注写法（SIL-1212，
`examples/sil1209/eq_anno.py` 的 `plot_112`）复刻：`geom_segment` 连线 +
`geom_point` 两端点 + `annotate("text", …)` 直接标注，不新增 geom、不用富文本。

降级口径（T3，已人工签收，report §4.1）：原页的粗体 + 彩色 span 混排富文本
压平为单一字重 / 单一颜色的 `annotate()` 文本（右对齐的轴说明
「life expectancy at birth (years）」）。数据是内核证据的合成两期对比
（6 国预期寿命：Norway 78.9→82.9 / Japan 84.6→84.8 / Brazil 71.7→75.9 /
India 62.5→70.2 / Nigeria 46.1→54.7 / Germany 78.7→81.2），不声称是真实统计；
原页的德甲球队数据不在本次复刻范围。

灰色连线（`#9AA0A6` / 1.1）连接 2000（蓝 `#3B6FB6`）与 2020（红 `#C44E52`）
两点；`theme_minimal(base_size = 10)`；图幅 7 × 4.6 in。expected.svg 是站点
渲染器对同一份 IR 的自产基线（ci = false）。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_colour_manual,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 图幅 7 × 4.6 in（与内核 plot_112 同幅）。
SIZE = [7.0, 4.6]

#: 6 国预期寿命（内核证据合成数据）：start = 2000，end = 2020。
COUNTRIES = ["Norway", "Japan", "Brazil", "India", "Nigeria", "Germany"]
START = [78.9, 84.6, 71.7, 62.5, 46.1, 78.7]
END = [82.9, 84.8, 75.9, 70.2, 54.7, 81.2]

#: 散点数据（两年 × 6 国，长表）；when 供颜色映射。
POINTS = {
    "country": COUNTRIES + COUNTRIES,
    "value": START + END,
    "when": ["2000"] * len(COUNTRIES) + ["2020"] * len(COUNTRIES),
}

#: 连线数据（每国一条：x0 = 2000，x1 = 2020）。
SEGMENTS = {
    "country": COUNTRIES,
    "x0": START,
    "x1": END,
}


def build():
    """哑铃图：灰线连两端点，右对齐文本标注轴说明。"""
    plot = (
        ggplot(to_column_table(POINTS), aes(x="value", y="country"))
        + geom_segment(
            data=to_column_table(SEGMENTS),
            mapping=aes(x="x0", xend="x1", y="country", yend="country"),
            colour="#9AA0A6",
            linewidth=1.1,
        )
        + geom_point(aes(colour="when"), size=3.2)
        + scale_colour_manual(values={"2000": "#3B6FB6", "2020": "#C44E52"}, name=None)
        + annotate(
            "text",
            x=91.0,
            y=5.2,
            label="life expectancy at birth (years)",
            colour="#9AA0A6",
            size=2.8,
            hjust=1.0,
        )
        + labs(title="Life expectancy: 2000 to 2020", x=None, y=None)
        + theme_minimal(base_size=10)
    )
    return {"plot": plot, "size": SIZE}
