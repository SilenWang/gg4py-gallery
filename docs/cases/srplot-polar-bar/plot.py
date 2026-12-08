"""SRplot 072：极坐标条形图（疫情数据，45 个地区）。

源：https://www.bioinformatics.com.cn/plot_basic_polar_barplot_072_en
原图：两列数据（name / value）→ `geom_col()` 画柱、`coord_polar()` 卷成圆的
极坐标条形图。页面表单默认：数值做平方根变换（「For epidemic data, transform by
default」）、柱端数值字号 5.0、文字距柱 3.0、中心孔 10.0、epidemic colors 渐变、
逆时针（counterclock）。

口径：柱绕圆心排一整圈（45 × 8°），柱高 = sqrt(number)，中心留出半径 10 的孔；
填充色按柱高走「红 → 橙 → 黄 → 绿 → 青 → 蓝」的疫情渐变；名字（a1…a45，页面
本意由使用者替换成国家/地区名）排在外圈。页面表单的字号 5.0 是 R `geom_text()`
的 mm 口径（≈14 pt），45 个名字排一圈会互相压字，这里收到 2.2 mm（≈6.3 pt）。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_text,
    ggplot,
    scale_fill_gradientn,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [8.0, 8.0]

#: 页面 demo 的 45 × 2 数据（`072_polar_bar_yiqing.txt` 原样，见 data/polar-bar-yiqing.csv）。
NAMES = [f"a{index}" for index in range(1, 46)]
NUMBERS = [
    30, 31, 33, 34, 44, 49, 51, 52, 59, 62, 68, 69, 70, 74, 77, 80, 83, 85,
    89, 96, 109, 117, 149, 158, 159, 187, 195, 263, 361, 399, 590, 614, 674,
    683, 690, 697, 703, 815, 1635, 2369, 2876, 3004, 7979, 10075, 15385,
]
#: 页面默认「square root transform」：柱高按 sqrt 记。
VALUES = np.sqrt(np.asarray(NUMBERS, dtype=float))
#: 中心孔 10（表单默认）；上界再留 15 给外圈名字。
BOTTOM = 10.0
TOP = float(VALUES.max()) + 15.0
#: 名字标签统一画在外圈半径上（表单的「distance of text to bar = 3」按柱端算，
#: 会把 45 个标签全部挤进中心环带；页面说明「Edit the names by yourself」，
#: 名字是这张图要读的轴标签，所以按外圈统一半径排一圈）。
NAME_RADIUS = TOP - 3.0
#: epidemic colors：示例图里的红→橙→黄→绿→青→蓝渐变。
COLOURS = (
    "#BB1540", "#D62728", "#FF7F0E", "#F2C130", "#7FBF3F", "#2CA02C", "#17BECF", "#1F77B4",
)
#: 名字字号（R 的 `geom_text()` size 是 mm：表单默认 5.0 ≈ 14 pt，45 个名字排
#: 一圈会互相压字，按整圈密度收到 2.2 mm ≈ 6.3 pt）。
NAME_SIZE = 2.2

DATA = {
    "country": NAMES,
    "number": NUMBERS,
    "value": VALUES.tolist(),
    "name_y": [NAME_RADIUS] * len(NAMES),
    "label": list(NAMES),
}


def table() -> ColumnTable:
    """`country` 固定成 a1…a45 的 factor 水平（保持 demo 数据的原始顺序）。"""
    base = to_column_table(DATA)
    codes = np.arange(len(NAMES), dtype=np.int32)
    country = Column("categorical", codes, levels=tuple(NAMES))
    return ColumnTable(
        [(name, country if name == "country" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(table(), aes(x="country", y="value", fill="value"))
        + geom_col(width=0.8, colour="#FFFFFF", linewidth=0.6 / 2.845276)
        + geom_text(
            aes(x="country", y="name_y", label="label"),
            size=NAME_SIZE,
            colour="#1A1A1A",
        )
        + scale_fill_gradientn(colours=COLOURS)
        + scale_y_continuous(limits=(-BOTTOM, TOP), expand=(0, 0))
        + coord_polar(start=0, direction=1)
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}
