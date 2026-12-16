"""图形示例：环形棒棒糖图（coord_polar 极坐标 + 标签，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-circular-lollipop-plot-with-ggplot2.html
原页用 `coord_polar()` 把棒棒糖图绕成一圈，数据是密码强度榜（501 行），
每根「杆」外端的标签用富文本（ggtext：粗体密码 + 彩色 Rank 行）标注。

口径（SIL-1248 seq 117，内核证据 `examples/sil1209/eq_anno.py` 的 `plot_117()`，
B1-EQ-ANNO 等价标注（SIL-1212），T3 档）：与证据脚本同构——12 个月合成值，
`geom_segment()` 从圆心画杆（0 → value）、`geom_point()` 画端点、`geom_text()`
带 `nudge_y` 在杆外侧放数值标签，`coord_polar(theta="x")` 绕成环形。数据沿用
证据脚本的合成口径（固定 12 个月值，无外部数据，重跑逐字节一致）。T3 降级
口径（SIL-1248 report §4.1，行 85/112/114-117 一致）：原页的富文本标签
（粗体 + 彩色 span 混排）不解析，压平为单一字重 / 单一颜色的 `geom_text`
（数值标签，粗体近黑）；原页的密码榜数据、灰色底带（geom_rect）与 4 个
定向标签不复刻，不与 R 原页逐像素对拍，人工视觉签收。
"""

from ggcore.plot import (
    aes,
    coord_polar,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    theme_minimal,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 12 个月与合成值（与内核证据 `examples/sil1209/eq_anno.py` 的 `plot_117()`
#: 同值：固定、无随机数、无外部数据，重跑逐字节一致）。
MONTHS = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]
VALUES = [14.0, 18.0, 23.0, 31.0, 42.0, 55.0, 61.0, 57.0, 44.0, 33.0, 22.0, 16.0]

DATA = {
    "month": MONTHS,
    "value": VALUES,
    # 标签预格式化为整数（证据脚本用 label="value" 原样浮点；这里去掉尾数，
    # 渲染语义不变）。
    "label": [f"{value:g}" for value in VALUES],
}

#: 杆 / 点 / 文字配色与内核证据 plot_117() 同值。
STEM = "#C9D4E3"
POINT = "#C44E52"
INK = "#222222"

SIZE = [5.6, 5.6]


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="month", y="value"))
        # 杆：圆心（0）→ 数值端点；极坐标下成为放射状线段。
        + geom_segment(
            aes(x="month", xend="month", y=0.0, yend="value"),
            colour=STEM,
            linewidth=0.9,
        )
        # 端点。
        + geom_point(colour=POINT, size=2.4)
        # 数值标签：nudge_y 把文字沿半径向外推，避开端点。
        + geom_text(
            aes(x="month", y="value", label="label"),
            colour=INK,
            size=2.6,
            fontface="bold",
            nudge_y=4.0,
        )
        + coord_polar(theta="x")
        + labs(title="Circular lollipop", x=None, y=None)
        + theme_minimal(base_size=10)
        + theme(**{"axis.text.y": element_blank(), "panel.grid.minor": element_blank()})
    )
    return {"plot": p, "size": SIZE}