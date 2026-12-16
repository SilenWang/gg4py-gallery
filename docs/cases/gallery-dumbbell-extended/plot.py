"""图形示例：扩展哑铃图（按年份着色 + 变化量标注；R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-extended-dumbbell-plot-ggplot2.html
原页「Extended Dumbbell Plot in R with ggplot2」用 ggplot2 画扩展哑铃图，
说明文字用了富文本 / markdown 标签（ggtext）。

口径（SIL-1248 seq 114，内核证据 `examples/sil1209/eq_anno.py` 的 `plot_114()`，
经安装的 gg4py v0.1.2 渲染通过；T3 档）：富文本标签压平为单一字重 / 单一颜色
的 `geom_text`（上游 markdown 标签不解析，SIL-1248 report §4.1 的降级口径，
行 114 已人工签收）。结构：连接段 `geom_segment()`（x0 → x1）、两期点
`geom_point()` 按 `when` 着色、右端标变化量 `+x.x`。6 个国家 2000 / 2020 两期
数值为确定性内联值（与内核证据 `_dumbbell_data()` 同一条）。数据全部内联，
浏览器可运行。
"""

from ggcore.plot import (
    aes,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

#: 6 个国家两期（2000 / 2020）的数值（确定性内联值，与内核证据
#: examples/sil1209/eq_anno.py 的 _dumbbell_data() 同一条）。
COUNTRIES = ["Norway", "Japan", "Brazil", "India", "Nigeria", "Germany"]
START_2000 = [78.9, 84.6, 71.7, 62.5, 46.1, 78.7]
END_2020 = [82.9, 84.8, 75.9, 70.2, 54.7, 81.2]

#: 2020 点与变化量标注的颜色（内核证据脚本的 RED）。
RED = "#C44E52"

SIZE = [7.0, 4.6]


def build():
    delta = [round(float(b) - float(a), 1) for a, b in zip(START_2000, END_2020, strict=True)]
    points = to_column_table(
        {
            "country": COUNTRIES + COUNTRIES,
            "value": START_2000 + END_2020,
            "when": ["2000"] * len(COUNTRIES) + ["2020"] * len(COUNTRIES),
        }
    )
    spans = to_column_table({"country": COUNTRIES, "x0": START_2000, "x1": END_2020})
    labels = to_column_table(
        {
            "country": COUNTRIES,
            "x": [float(v) + 1.6 for v in END_2020],
            "label": [f"+{value:.1f}" for value in delta],
        }
    )
    figure = (
        ggplot(points, aes(x="value", y="country"))
        + geom_segment(
            data=spans,
            mapping=aes(x="x0", xend="x1", y="country", yend="country"),
            colour="#D0D0D0",
            linewidth=1.6,
        )
        + geom_point(aes(colour="when"), size=3.0)
        + geom_text(
            data=labels,
            mapping=aes(x="x", y="country", label="label"),
            colour=RED,
            size=2.6,
            fontface="bold",
            hjust=0.0,
        )
        + scale_colour_manual(values={"2000": "#B8C4D6", "2020": RED}, name=None)
        + labs(title="Extended dumbbell plot", x=None, y=None)
        + theme_minimal(base_size=10)
    )
    return {"plot": figure, "size": SIZE}