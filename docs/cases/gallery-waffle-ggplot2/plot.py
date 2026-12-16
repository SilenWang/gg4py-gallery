"""R Graph Gallery 华夫图 ggplot2 版（Waffle chart with waffle and ggplot2）：15×15、6 类。

源：https://r-graph-gallery.com/406-geom-waffle-introduction.html
原页是 waffle 包的 geom_waffle() 教学页：3 组（13 / 5 / 22）起步，再演示
白描边、自定义颜色与图例标签。按 SIL-1248 seq 82 与内核 B1-EQ-GEOM 等价
geom 写法（SIL-1211）复刻：只用核心 geom_tile，不新增 geom；与内核
docs/cases/sil1209-eq-waffle-ggplot2 同源，tile 中心列逐值内联（浏览器编
辑器不读磁盘，计数全文见 data/counts.csv）。

口径：

- 原页数据（13 / 5 / 22）不在本次复刻范围；沿用原页的输入形状
  （计数 → 网格），数据换成内核证据的确定性计数（Alpha 60 / Beta 50 /
  Gamma 40 / Delta 35 / Epsilon 25 / Zeta 15，合计 225 格正好铺满
  15×15），不声称是真实统计；
- 填格顺序照内核 sil1209_waffle：按行从上到下、每行从左到右，tile 中心在
  (column + 0.5, side − row − 0.5)；计数到格数用最大余数法（本例合计恰为
  side²，逐类精确；225 格）；
- tile 1 × 1、白描边 0.4（照内核 ggplot2 版）；颜色取内核证据调色板前
  六色；
- coord_fixed() 保证格子是正方形；图幅 4 × 3 in，theme_void() 无图例，
  轴限 0–15（expand = 0）。

expected.svg 是站点渲染器对同一份 IR 的自产基线（ci = false）。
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

#: 确定性计数（合计 225 → 正好铺满 15×15 网格）；tile 列是它的最大余数
#: 展开（全文见 data/counts.csv）。
COUNTS = {'Alpha': 60, 'Beta': 50, 'Gamma': 40, 'Delta': 35, 'Epsilon': 25, 'Zeta': 15}

#: 类别颜色：内核证据调色板前六色。
FILLS = {
    "Alpha": "#4C78A8", "Beta": "#F58518", "Gamma": "#54A24B", "Delta": "#E45756",
    "Epsilon": "#72B7B2", "Zeta": "#B279A2",
}

#: 225 个 tile 中心（COUNTS 的最大余数展开）：
#: 按行从上到下、每行从左到右；fill 列供颜色映射。
TILE = {
    "x": [
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5,
        9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 0.5, 1.5, 2.5,
        3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
        12.5, 13.5, 14.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
        6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5,
        9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 0.5, 1.5, 2.5,
        3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
        12.5, 13.5, 14.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
        6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5,
        9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 0.5, 1.5, 2.5,
        3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
        12.5, 13.5, 14.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
        6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5,
        9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 0.5, 1.5, 2.5,
        3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
        12.5, 13.5, 14.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
        6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5,
        9.5, 10.5, 11.5, 12.5, 13.5, 14.5, 0.5, 1.5, 2.5,
        3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5,
        12.5, 13.5, 14.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5,
        6.5, 7.5, 8.5, 9.5, 10.5, 11.5, 12.5, 13.5, 14.5
    ],
    "y": [
        14.5, 14.5, 14.5, 14.5, 14.5, 14.5, 14.5, 14.5, 14.5,
        14.5, 14.5, 14.5, 14.5, 14.5, 14.5, 13.5, 13.5, 13.5,
        13.5, 13.5, 13.5, 13.5, 13.5, 13.5, 13.5, 13.5, 13.5,
        13.5, 13.5, 13.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5,
        12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5,
        11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 11.5,
        11.5, 11.5, 11.5, 11.5, 11.5, 11.5, 10.5, 10.5, 10.5,
        10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5,
        10.5, 10.5, 10.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5,
        9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5,
        8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5,
        8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 7.5, 7.5, 7.5,
        7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5,
        7.5, 7.5, 7.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5,
        6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5,
        5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5,
        5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 4.5, 4.5, 4.5,
        4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5,
        4.5, 4.5, 4.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5,
        3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5,
        2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5,
        2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 1.5, 1.5, 1.5,
        1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5,
        1.5, 1.5, 1.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5,
        0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5
    ],
    "fill": [
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Delta', 'Delta', 'Delta',
        'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta',
        'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta',
        'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Delta',
        'Delta', 'Delta', 'Delta', 'Delta', 'Delta', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon',
        'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon',
        'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon', 'Epsilon',
        'Epsilon', 'Epsilon', 'Epsilon', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta',
        'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta', 'Zeta'
    ],
}

#: 轴限 = 网格边界（与内核 scale_*_continuous(limits = …, expand = 0) 同口径）。
XLIMITS = (0.0, 15.0)
YLIMITS = (0.0, 15.0)


def build():
    """华夫图：15×15 网格按计数填色，白描边、等比例坐标。"""
    plot = (
        ggplot(to_column_table(TILE), aes(x="x", y="y", fill="fill"))
        + geom_tile(width=1.0, height=1.0, colour="white", linewidth=0.4)
        + scale_fill_manual(values=FILLS)
        + scale_x_continuous(limits=XLIMITS, expand=(0.0, 0.0))
        + scale_y_continuous(limits=YLIMITS, expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}
