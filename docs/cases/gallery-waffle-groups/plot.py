"""R Graph Gallery 华夫图（组与子组，Waffle chart with groups and subgroups）：10×10、4 组 × 3 子组。

源：https://r-graph-gallery.com/407-geom-waffle-multiple-groups.html
原页是 waffle 包的 geom_waffle() 分组教学页：3 组 × 子组 A–D 的数据，
`geom_waffle(color = "white", size = 1.125, n_rows = 6)` +
`facet_wrap(~group, ncol = 1)` 分成三块面板，再演示自定义颜色。按
SIL-1248 seq 83 与内核 B1-EQ-GEOM 等价 geom 写法（SIL-1211）复刻：只用
核心 geom_tile + geom_segment，不新增 geom；与内核
docs/cases/sil1209-eq-waffle-groups 同源，tile 与边界线段列逐值内联
（浏览器编辑器不读磁盘，计数全文见 data/counts.csv）。

口径：

- 原页数据（3 组 × A–D，facet 三面板）不在本次复刻范围；沿用原页的输入
  形状（组 × 子组计数 → 网格），数据换成内核证据的确定性计数：4 组
  （G1–G4，组大小 30 / 30 / 20 / 20）× 3 子组（a/b/c），合计 100 格正好
  铺满 10×10；不声称是真实统计；
- 填格顺序照内核 sil1209_waffle：按行从上到下、每行从左到右，tile 中心在
  (column + 0.5, side − row − 0.5)；计数到格数用最大余数法（本例合计恰为
  side²，逐类精确）；组大小都是 10 的倍数，组边界落在整行；
- 上色按子组（12 个 fill 值，颜色取内核证据调色板循环）；组边界不再用
  facet 分面板，改照内核口径在单张 10×10 网格上用 geom_segment 粗线
  （#333333、linewidth 1.2）标出——子组恰为整行时子组之间也有线；
- tile 1 × 1、白描边 0.4；coord_fixed() 保证格子是正方形；图幅 4 × 3 in，
  theme_void() 无图例，轴限 0–10（expand = 0）。

expected.svg 是站点渲染器对同一份 IR 的自产基线（ci = false）。
"""

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_segment,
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

#: 确定性计数：4 组 × 3 子组（合计 100 → 正好铺满 10×10 网格）；tile 列
#: 是它的最大余数展开（全文见 data/counts.csv）。
COUNTS = {'G1-a': 10, 'G1-b': 10, 'G1-c': 10, 'G2-a': 12, 'G2-b': 10, 'G2-c': 8, 'G3-a': 8, 'G3-b': 6, 'G3-c': 6, 'G4-a': 6, 'G4-b': 8, 'G4-c': 6}

#: 子组颜色：内核证据调色板按子组名排序后循环发色（12 个子组）。
FILLS = {
    "G1-a": "#4C78A8",
    "G1-b": "#F58518",
    "G1-c": "#54A24B",
    "G2-a": "#E45756",
    "G2-b": "#72B7B2",
    "G2-c": "#B279A2",
    "G3-a": "#FF9DA6",
    "G3-b": "#4C78A8",
    "G3-c": "#F58518",
    "G4-a": "#54A24B",
    "G4-b": "#E45756",
    "G4-c": "#72B7B2",
}

#: 100 个 tile 中心（COUNTS 的最大余数展开）：
#: 按行从上到下、每行从左到右；fill 列供颜色映射（子组）。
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
        'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a', 'G1-a',
        'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b', 'G1-b',
        'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c', 'G1-c',
        'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a', 'G2-a',
        'G2-a', 'G2-a', 'G2-b', 'G2-b', 'G2-b', 'G2-b', 'G2-b', 'G2-b', 'G2-b', 'G2-b',
        'G2-b', 'G2-b', 'G2-c', 'G2-c', 'G2-c', 'G2-c', 'G2-c', 'G2-c', 'G2-c', 'G2-c',
        'G3-a', 'G3-a', 'G3-a', 'G3-a', 'G3-a', 'G3-a', 'G3-a', 'G3-a', 'G3-b', 'G3-b',
        'G3-b', 'G3-b', 'G3-b', 'G3-b', 'G3-c', 'G3-c', 'G3-c', 'G3-c', 'G3-c', 'G3-c',
        'G4-a', 'G4-a', 'G4-a', 'G4-a', 'G4-a', 'G4-a', 'G4-b', 'G4-b', 'G4-b', 'G4-b',
        'G4-b', 'G4-b', 'G4-b', 'G4-b', 'G4-c', 'G4-c', 'G4-c', 'G4-c', 'G4-c', 'G4-c'
    ],
}

#: 组边界线段：组大小都是 10 的倍数，边界落在整行；geom_segment 粗线
#: 在单张网格上标出分组（替代原页的 facet_wrap 分面板）。
SEGMENTS = {
    "x": [
        0.0, 0.0, 0.0, 0.0, 0.0
    ],
    "y": [
        9, 8, 7, 4, 2
    ],
    "xend": [
        10.0, 10.0, 10.0, 10.0, 10.0
    ],
    "yend": [
        9, 8, 7, 4, 2
    ],
}

#: 轴限 = 网格边界（与内核 scale_*_continuous(limits = …, expand = 0) 同口径）。
XLIMITS = (0.0, 10.0)
YLIMITS = (0.0, 10.0)


def build():
    """华夫图：组与子组，子组上色，行对齐的组边界用粗线段标出。"""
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
    plot = plot + geom_segment(
        data=to_column_table(SEGMENTS),
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        inherit_aes=False,
        colour="#333333",
        linewidth=1.2,
    )
    return {"plot": plot, "size": SIZE}
