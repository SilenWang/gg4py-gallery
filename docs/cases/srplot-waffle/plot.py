"""SRplot 华夫图（waffle chart）：12×12 网格、6 类占比。

源：SRplot「waffle chart」页（https://www.bioinformatics.com.cn/plot_basic_waffle_chart_plot_050_en，
页面无公开源码；按两列 name/value 输入、从大到小铺格的版式复刻）。按
SIL-1248 seq 132 与内核 B1-EQ-GEOM 等价 geom 写法（SIL-1211），只用核心
`geom_tile`，不新增 geom：原页的扩展 geom_waffle 用 12×12 = 144 格的最大余数
展开替代。数据是内核证据的确定性计数（One 40 / Two 30 / Three 22 / Four 18 /
Five 14 / Six 10，合计 134 → 最大余数法归一到 144 格：One 43 / Two 32 /
Three 24 / Four 19 / Five 15 / Six 11），不声称是真实统计。

填格顺序照内核的 `sil1209_waffle` 夹具函数（与内核 `docs/cases/sil1209-eq-waffle-srplot`
同源）：按行从上到下、每行从左到右，tile 中心在 (column + 0.5, side − row − 0.5)；
144 个中心逐值内联进本文件，浏览器编辑器不读磁盘。tile 1 × 1、深灰描边
`#F2F2F2` / 0.6；颜色取内核证据调色板（SIL1209_PALETTE）前六色；`coord_fixed()`
保证格子是正方形；图幅 4 × 3 in，`theme_void()` 无图例，轴限 0–12（expand = 0）。

内核侧为 T1（svglite 参考像素对拍通过，见内核 docs/notes/sil1209-examples.md）；
gallery 侧按批次口径用站点渲染器自产基线（ci = false）。
"""

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_tile,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 图幅 4 × 3 in（与内核复刻同幅）。
SIZE = [4.0, 3.0]

#: 确定性计数（合计 134；最大余数法归一到 144 格，逐格列见 TILE）。
COUNTS = {
    "One": 40, "Two": 30, "Three": 22, "Four": 18, "Five": 14, "Six": 10,
}

#: 网格边长：12 × 12 = 144 格。
SIDE = 12

#: 类别颜色：内核证据调色板（SIL1209_PALETTE）前六色。
FILLS = {
    "One": "#4C78A8", "Two": "#F58518", "Three": "#54A24B",
    "Four": "#E45756", "Five": "#72B7B2", "Six": "#B279A2",
}

#: 144 个 tile 中心（COUNTS 的最大余数展开 43/32/24/19/15/11）：
#: 按行从上到下、每行从左到右；fill 列供颜色映射。
TILE = {
    "x": [
    0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
    10.5, 11.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5,
    8.5, 9.5, 10.5, 11.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
    6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 0.5, 1.5, 2.5, 3.5,
    4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 0.5, 1.5,
    2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
    0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
    10.5, 11.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5,
    8.5, 9.5, 10.5, 11.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
    6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 0.5, 1.5, 2.5, 3.5,
    4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 0.5, 1.5,
    2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
    0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
    10.5, 11.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5,
    8.5, 9.5, 10.5, 11.5,
    ],
    "y": [
    11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5,
    11.5, 11.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5,
    10.5, 10.5, 10.5, 10.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5,
    9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 8.5, 8.5, 8.5, 8.5,
    8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 7.5, 7.5,
    7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5,
    6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5,
    6.5, 6.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5,
    5.5, 5.5, 5.5, 5.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5,
    4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 3.5, 3.5, 3.5, 3.5,
    3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 2.5, 2.5,
    2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5,
    1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5,
    1.5, 1.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5,
    0.5, 0.5, 0.5, 0.5,
    ],
    "fill": [
    'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One',
    'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One',
    'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One',
    'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One', 'One',
    'One', 'One', 'One', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two',
    'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two',
    'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two', 'Two',
    'Two', 'Two', 'Two', 'Two', 'Two', 'Three', 'Three', 'Three', 'Three', 'Three',
    'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three',
    'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Three', 'Four',
    'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four',
    'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Four', 'Five', 'Five',
    'Five', 'Five', 'Five', 'Five', 'Five', 'Five', 'Five', 'Five', 'Five', 'Five',
    'Five', 'Five', 'Five', 'Six', 'Six', 'Six', 'Six', 'Six', 'Six', 'Six',
    'Six', 'Six', 'Six', 'Six',
    ],
}

#: 轴限 = 网格边界（与内核 scale_*_continuous(limits = …, expand = 0) 同口径）。
XLIMITS = (0.0, 12.0)
YLIMITS = (0.0, 12.0)


def build():
    """华夫图：12×12 网格按计数填色，深灰描边、等比例坐标。"""
    plot = (
        ggplot(to_column_table(TILE), aes(x="x", y="y", fill="fill"))
        + geom_tile(width=1.0, height=1.0, colour="#F2F2F2", linewidth=0.6)
        + scale_fill_manual(values=FILLS)
        + scale_x_continuous(limits=XLIMITS, expand=(0.0, 0.0))
        + scale_y_continuous(limits=YLIMITS, expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}
