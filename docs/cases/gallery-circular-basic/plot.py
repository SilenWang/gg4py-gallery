"""Ranking / 环形条形图：最基础的「60 根柱绕成一圈」。

复刻自 R Graph Gallery「Most basic circular barplot」
（https://r-graph-gallery.com/295-basic-circular-barplot.html）：60 个观测按
序号等距排在一圈上，柱高是 10–100 的随机值；`ylim(-100, 120)` 的负下界让
柱子从半径 100 处起画，中间留出一个空白圆。

R 侧逻辑：

    data <- data.frame(
      id         = seq(1, 60),
      individual = paste("Mister ", seq(1, 60), sep = ""),
      value      = sample(seq(10, 100), 60, replace = TRUE)
    )
    ggplot(data, aes(x = as.factor(id), y = value)) +
      geom_bar(stat = "identity", fill = alpha("blue", 0.3)) +
      ylim(-100, 120) +
      theme_minimal() +
      theme(
        axis.text  = element_blank(),
        axis.title = element_blank(),
        panel.grid = element_blank(),
        plot.margin = unit(rep(-2, 4), "cm")
      ) +
      coord_polar(start = 0)

原文的 `sample()` 没有种子；这里取种子 20261209 抽出的 60 个整数并内联，
保证任何一次重跑都是同一张图。
"""

import numpy as np
from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    ggplot,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, margin, theme
from ggio.frame import to_column_table

#: `sample(seq(10, 100), 60, replace = TRUE)` 的等价抽样，固定种子复现。
VALUES = np.random.default_rng(20261209).integers(10, 101, 60).tolist()

#: `id = seq(1, 60)`；`as.factor(id)` 后是离散轴，柱与柱之间才等距
#: （数值轴会被当成连续标度，柱宽随数据间隔变化）。
LEVELS = tuple(str(index) for index in range(1, 61))

SIZE = [7, 7]


def table() -> ColumnTable:
    """id 固定成 1..60 的 factor 水平（R 的 `as.factor(id)`）。"""
    base = to_column_table({"id": LEVELS, "value": VALUES})
    codes = np.arange(len(LEVELS), dtype=np.int32)
    id_column = Column("categorical", codes, levels=LEVELS)
    return ColumnTable(
        [(name, id_column if name == "id" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(table(), aes(x="id", y="value"))
        # `alpha("blue", 0.3)`：半透明蓝柱（fill 吃 alpha，见内核 GeomBar）。
        + geom_col(width=0.9, fill="#0000FF", alpha=0.3)
        # `ylim(-100, 120)`：负下界决定中心孔洞的大小，上界给柱顶留白。
        + scale_y_continuous(limits=(-100, 120), expand=(0, 0))
        + coord_polar(start=0)
        + theme_minimal()
        + theme(
            **{
                "axis.text": element_blank(),
                "axis.title": element_blank(),
                "panel.grid": element_blank(),
                # 原文 `plot.margin = unit(rep(-2, 4), "cm")` 用负边距把四周留白
                # 压掉；负值在版面里不参与裁剪，这里收成 0 得到同样效果。
                "plot.margin": margin(0, 0, 0, 0),
            }
        )
    )
    return {"plot": p, "size": SIZE}
