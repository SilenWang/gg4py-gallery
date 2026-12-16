"""图形示例：分组折线小多图 + 标注（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-grouped-line-chart-small-multiple.html
原页「Grouped line chart with small multiple」用 patchwork / ggtext 画小多图
分组折线，并用富文本标签做说明。

口径（SIL-1248 seq 115，内核证据 `examples/sil1209/eq_anno.py` 的 `plot_115()`，
经安装的 gg4py v0.1.2 渲染通过；T3 档）：富文本标签压平为单一字重 / 单一颜色
的标注文字（上游 markdown 标签不解析，SIL-1248 report §4.1 的降级口径，
行 115 已人工签收）。结构：`facet_wrap("group", ncol=3)` 小多图，每组一条
`geom_line()` + `geom_point()`，`annotate()` 加「peak season」标注。3 组
（alpha / beta / gamma）× 12 个月的合成数据为固定种子 numpy default_rng(115)
的逐值内联（与内核证据 `_faceted_lines_data()` 同一条）。数据全部内联，
浏览器可运行。
"""

from ggcore.plot import (
    aes,
    annotate,
    facet_wrap,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
)
from ggcore.theme import element_blank, element_text, margin, theme, theme_minimal
from ggio.frame import to_column_table

#: 3 组 × 12 个月的合成数据（固定种子 numpy default_rng(115) 的逐值内联，
#: 与内核证据 examples/sil1209/eq_anno.py 的 _faceted_lines_data() 同一条）。
DATA = {
    "group": [
        "alpha", "alpha", "alpha", "alpha", "alpha", "alpha",
        "alpha", "alpha", "alpha", "alpha", "alpha", "alpha",
        "beta", "beta", "beta", "beta", "beta", "beta",
        "beta", "beta", "beta", "beta", "beta", "beta",
        "gamma", "gamma", "gamma", "gamma", "gamma", "gamma",
        "gamma", "gamma", "gamma", "gamma", "gamma", "gamma",
    ],
    "month": [
        1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0,
        1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0,
        1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0,
    ],
    "value": [
        31.44, 29.45, 33.38, 37.89, 38.82, 39.74, 43.2, 45.08, 46.63, 48.54, 52.45, 53.55,
        41.36, 47.1, 48.66, 50.85, 53.86, 55.11, 58.35, 61.09, 61.41, 64.2, 67.46, 69.83,
        22.05, 24.29, 26.34, 26.99, 31.16, 33.59, 35.2, 37.73, 40.1, 43.89, 42.41, 46.87,
    ],
}

BLUE = "#3B6FB6"
RED = "#C44E52"
GREEN = "#55A868"
INK = "#222222"

SIZE = [7.6, 4.6]


def build():
    data = to_column_table(DATA)
    figure = (
        ggplot(data, aes(x="month", y="value", colour="group"))
        + geom_line(linewidth=0.7)
        + geom_point(size=1.4)
        + facet_wrap("group", ncol=3)
        + scale_colour_manual(
            values={"alpha": BLUE, "beta": RED, "gamma": GREEN}, name=None
        )
        + annotate(
            "text",
            x=9.6,
            y=56.0,
            label="peak season",
            colour=RED,
            size=2.8,
            fontface="bold",
        )
        + labs(title="Grouped line chart with small multiples", x="month", y="value")
        + theme_minimal(base_size=9)
        + theme(
            **{
                "plot.margin": margin(3, 3, 3, 3),
                "strip.background": element_blank(),
                "strip.text": element_text(face="bold", size=9, colour=INK),
            }
        )
    )
    return {"plot": figure, "size": SIZE}