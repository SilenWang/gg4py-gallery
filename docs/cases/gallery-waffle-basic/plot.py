"""R Graph Gallery 华夫图（Basic waffle chart in R）：10×10、5 类。

源：https://r-graph-gallery.com/405-very-basic-waffle.html
原页是 `waffle` 包 `waffle()` 的最小示例（3 组 13 / 5 / 22，默认 10 行网格）。
按 SIL-1248 seq 81 与内核 B1-EQ-GEOM 等价 geom 写法（SIL-1211）复刻：只用
ggplot2 已有的核心 `geom_tile`，不新增 geom；tile 中心列在内核
`examples/sil1209/eq_geoms.py` 里由计数显式展开（最大余数法取整，
`_largest_remainder`：先 floor，余数降序补齐到 side²），本文件把同一批列
逐值内联，浏览器编辑器不读磁盘。

口径：

- 数据换成内核证据的确定性计数（5 类 Alpha 30 / Beta 25 / Gamma 20 /
  Delta 15 / Epsilon 10，合计 100 格，正好铺满 10×10 网格）；不声称是
  真实统计，原页的 3 组示例数据不在本次复刻范围；
- 填格顺序照内核 `_waffle_cells`：按行从上到下、每行从左到右，tile 中心
  在 (column + 0.5, side − row − 0.5)；
- tile 1 × 1、白描边 0.5；颜色是内核证据调色板前五色；
- `coord_fixed()` 保证格子是正方形；图幅 4 × 3 in，`theme_void()` 无图例，
  轴限 0–10（expand = 0）。

与内核 `docs/cases/sil1209-eq-waffle-basic` 同源（那边 plot.py 运行时靠共享
夹具模块的纯函数计算，这边逐值内联同一份几何列）。expected.svg 是站点渲染器对
同一份 IR 的自产基线（`ci = false`）。SIL-1248 seq 81。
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
COUNTS = {
    "Alpha": 30, "Beta": 25, "Gamma": 20, "Delta": 15, "Epsilon": 10,
}

#: 类别颜色：内核证据调色板前五色。
FILLS = {
    "Alpha": "#4C78A8", "Beta": "#F58518", "Gamma": "#54A24B", "Delta": "#E45756",
    "Epsilon": "#72B7B2",
}

#: 100 个 tile 中心（COUNTS 的最大余数展开）：
#: 按行从上到下、每行从左到右；fill 列供颜色映射。
TILE = {
    "x": [
        0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5,
        7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5,
        4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5,
        1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5,
        8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5,
        5.5, 6.5, 7.5, 8.5, 9.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5,
    ],
    "y": [
        9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 9.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5,
        8.5, 8.5, 8.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 6.5, 6.5, 6.5, 6.5,
        6.5, 6.5, 6.5, 6.5, 6.5, 6.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 5.5, 4.5,
        4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 4.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5, 3.5,
        3.5, 3.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 1.5, 1.5, 1.5, 1.5, 1.5,
        1.5, 1.5, 1.5, 1.5, 1.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5,
    ],
    "fill": [
        "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha",
        "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha",
        "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha", "Alpha",
        "Alpha", "Alpha", "Alpha", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta",
        "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta",
        "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Beta", "Gamma", "Gamma", "Gamma",
        "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma",
        "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Gamma", "Delta",
        "Delta", "Delta", "Delta", "Delta", "Delta", "Delta", "Delta", "Delta", "Delta",
        "Delta", "Delta", "Delta", "Delta", "Delta", "Epsilon", "Epsilon", "Epsilon", "Epsilon",
        "Epsilon", "Epsilon", "Epsilon", "Epsilon", "Epsilon", "Epsilon",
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
