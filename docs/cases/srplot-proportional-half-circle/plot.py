"""比例半圆面积图：SRplot「两组半圆形比例面积图」复刻（geom_arc 半圆几何）。

源：https://www.bioinformatics.com.cn/plot_basic_2group_proportional_circle_area_chart_022_en

原页是「半圆形比例面积图」：以半圆代表数据，半圆的**面积**正比于数值（不是
半径），直观比较占比。页面不公开源码；本例按内核已验证示例
`examples/sil1209/geom_1221.py` 的 `plot_123` 复刻（SIL-1221 B2-GEOM；SIL-1248
seq 123 证据：geom_1221.py 实跑 render+check 通过，8 例之一）：`geom_arc` 画
5 个半圆（start=0、end=π），半径按面积的平方根缩放（`r = 0.45 · sqrt(value /
max)`，保证半圆面积 ∝ 数值），底部 `geom_segment` 画基线弦，`coord_fixed()`
保持比例，半圆内标数值，白色细描边分隔；数据逐值内联，浏览器不跑 RNG、
不读磁盘。同页家族的比例圆版示例见 `docs/cases/srplot-proportional-area`
（seq 122，geom_circle），方块版见 `docs/cases/srplot-x4-proportional-squares`。

T3 降级（SIL-1221 / SIL-1248 report §4.1）：ggforce 不在 refs-ext 参考清单里，
不与 R 包逐点数值对拍；以内核几何夹具（半圆面积比 = 数值比、张角 = π）+
双渲染器门槛 + 人工视觉签收为准。原页的「两组上下（up/down）半圆」版式不
公开源码，本例按内核证据的横排类别版还原半圆几何这一教学点。
"""

from math import pi, sqrt

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_arc,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 216 pt。
SIZE = [4.0, 3.0]

#: 5 个类别与其数值（逐值内联，与内核 geom_1221.py 的 CATEGORIES /
#: CIRCLE_VALUES 一致）。
CATEGORIES = ["A", "B", "C", "D", "E"]
VALUES = [10.0, 22.0, 35.0, 48.0, 60.0]

#: 配色（内核 geom_1221.py PALETTE 的前 5 色，同源）。
COLOURS = {
    "A": "#4C78A8",
    "B": "#F58518",
    "C": "#54A24B",
    "D": "#E45756",
    "E": "#72B7B2",
}

#: 最大半圆半径（数据单位）；半径按 sqrt(value/max) 缩放，半圆面积 ∝ 数值。
MAX_RADIUS = 0.45


def build():
    largest = max(VALUES)
    rows: dict[str, list] = {
        "x": [],
        "y": [],
        "r": [],
        "category": [],
        "label": [],
        "xmin": [],
        "xmax": [],
    }
    for index, (category, value) in enumerate(zip(CATEGORIES, VALUES, strict=True)):
        radius = MAX_RADIUS * sqrt(value / largest)
        rows["x"].append(float(index + 1))
        rows["y"].append(1.0)
        rows["r"].append(radius)
        rows["category"].append(category)
        rows["label"].append(f"{value:.0f}")
        rows["xmin"].append(float(index + 1) - radius)
        rows["xmax"].append(float(index + 1) + radius)
    data = to_column_table(rows)
    plot = (
        ggplot(data, aes(x="x", y="y", r="r", fill="category", label="label"))
        + geom_arc(start=0.0, end=pi, colour="white", linewidth=0.6, key_glyph="polygon")
        + geom_segment(
            data=data,
            mapping=aes(x="xmin", y="y", xend="xmax", yend="y"),
            colour="#4D4D4D",
            linewidth=0.4,
            inherit_aes=False,
        )
        + geom_text(size=2.8, show_legend=False)
        + coord_fixed()
        + scale_x_continuous(limits=(0.4, 5.6), expand=(0, 0))
        + scale_y_continuous(limits=(0.3, 1.7), expand=(0, 0))
        + scale_fill_manual(values=COLOURS, name=None)
        + labs(title="Proportional half circle area", x=None, y=None)
        + theme_void()
    )
    return {"plot": plot, "size": SIZE}