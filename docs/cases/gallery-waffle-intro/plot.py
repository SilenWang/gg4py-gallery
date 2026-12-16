"""R Graph Gallery 华夫图入门（Introduction to waffle charts with R）：10×10、3 类。

源：https://r-graph-gallery.com/342-introduction-to-waffle-plot-with-R.html
原页是 waffle 包的教学页：向量输入 `waffle(x, rows = 8)`（c(30, 25, 20, 5)）
与披萨配料 data frame（Cheese / Tomatoes / Mushroom / Pepperoni =
30 / 25 / 20 / 5）两个最小示例。按 SIL-1248 seq 80 与内核 B1-EQ-GEOM 等价
geom 写法（SIL-1211）复刻：只用核心 geom_tile，不新增 geom；与内核
docs/cases/sil1209-eq-waffle-intro 同源，tile 中心列逐值内联（浏览器编辑
器不读磁盘，计数全文见 data/counts.csv）。

口径：

- 原页数据不在本次复刻范围；沿用原页的输入形状（计数 → 网格），数据换成
  内核证据的确定性计数（Alpha 35 / Beta 35 / Gamma 30，合计 100 格正好
  铺满 10×10），不声称是真实统计；
- 填格顺序照内核 sil1209_waffle：按行从上到下、每行从左到右，tile 中心在
  (column + 0.5, side − row − 0.5)；计数到格数用最大余数法（本例合计恰为
  side²，逐类精确）；
- tile 1 × 1、白描边 0.5；颜色取内核证据调色板前三色；
- coord_fixed() 保证格子是正方形；图幅 4 × 3 in，theme_void() 无图例，
  轴限 0–10（expand = 0）。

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

#: 确定性计数（合计 100 → 正好铺满 10×10 网格）；tile 列是它的最大余数
#: 展开（全文见 data/counts.csv）。
COUNTS = {'Alpha': 35, 'Beta': 35, 'Gamma': 30}

#: 类别颜色：内核证据调色板前三色。
FILLS = {
    "Alpha": "#4C78A8", "Beta": "#F58518", "Gamma": "#54A24B",
}

#: 100 个 tile 中心（COUNTS 的最大余数展开）：
#: 按行从上到下、每行从左到右；fill 列供颜色映射。
TILE = {
    "x": [
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5
    ],
    "y": [
        9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5,
        8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5,
        7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5,
        6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 6.5,
        5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5,
        4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5,
        3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5,
        2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5,
        1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5,
        0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5
    ],
    "fill": [
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha',
        'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Alpha', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta', 'Beta',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma',
        'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma', 'Gamma'
    ],
}

#: 轴限 = 网格边界（与内核 scale_*_continuous(limits = …, expand = 0) 同口径）。
XLIMITS = (0.0, 10.0)
YLIMITS = (0.0, 10.0)


def build():
    """华夫图：10×10 网格按计数填色，白描边、等比例坐标。"""
    plot = (
        ggplot(to_column_table(TILE), aes(x="x", y="y", fill="fill"))
        + geom_tile(width=1.0, height=1.0, colour="white", linewidth=0.5)
        + scale_fill_manual(values=FILLS)
        + scale_x_continuous(limits=XLIMITS, expand=(0.0, 0.0))
        + scale_y_continuous(limits=YLIMITS, expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}
