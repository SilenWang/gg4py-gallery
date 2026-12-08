"""Ranking / 环形条形图：给每根柱加一个沿径向排布的名字标签。

复刻自 R Graph Gallery「Add labels to circular barplot」
（https://r-graph-gallery.com/296-add-labels-to-circular-barplot.html）：在
「Most basic circular barplot」的基础上，为 60 根柱各加一个 `Mister N` 标签。
标签绕圆心排一圈，左半圈的标签翻 180° 并改右对齐，保证每个名字都是正着读的。

R 侧逻辑（标签几何由原代码手工算出，再作为数据列交给 `geom_text()`）：

    data <- data.frame(
      id         = seq(1, 60),
      individual = paste("Mister ", seq(1, 60), sep = ""),
      value      = sample(seq(10, 100), 60, replace = TRUE)
    )

    label_data <- data
    number_of_bar <- nrow(label_data)
    angle <- 90 - 360 * (label_data$id - 0.5) / number_of_bar
    label_data$hjust <- ifelse(angle < -90, 1, 0)
    label_data$angle <- ifelse(angle < -90, angle + 180, angle)

    ggplot(data, aes(x = as.factor(id), y = value)) +
      geom_bar(stat = "identity", fill = alpha("skyblue", 0.7)) +
      ylim(-100, 120) +
      theme_minimal() +
      theme(
        axis.text  = element_blank(),
        axis.title = element_blank(),
        panel.grid = element_blank(),
        plot.margin = unit(rep(-1, 4), "cm")
      ) +
      coord_polar(start = 0) +
      geom_text(
        data = label_data,
        aes(x = id, y = value + 10, label = individual, hjust = hjust),
        color = "black", fontface = "bold", alpha = 0.6, size = 2.5,
        angle = label_data$angle, inherit.aes = FALSE
      )

与 `gallery-circular-basic`（SIL-1151）同源：数据和柱子完全一致（原文两页
共用同一段 `sample()` 代码，这里同样取种子 20261209 抽出的 60 个整数），
差别只有柱色（skyblue / 0.7）、负边距收成 0，以及这一圈标签。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_text,
    ggplot,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, margin, theme
from ggio.frame import to_column_table

#: `sample(seq(10, 100), 60, replace = TRUE)` 的等价抽样；与 circular-basic
#: 同一颗种子、同一份数值（原文两页共用这段抽样代码）。
VALUES = np.random.default_rng(20261209).integers(10, 101, 60).tolist()

#: `id = seq(1, 60)`；`as.factor(id)` 后是离散轴，柱与柱之间才等距。
LEVELS = tuple(str(index) for index in range(1, 61))
LABELS = [f"Mister {index}" for index in range(1, 61)]

#: R 原文的标签角度：`90 - 360 * (id - 0.5) / n`；落在左半圈（< -90°）的
#: 翻 180° 并改成右对齐（hjust = 1），否则 hjust = 0。
N_BARS = len(LEVELS)
RAW_ANGLES = [90.0 - 360.0 * (index - 0.5) / N_BARS for index in range(1, N_BARS + 1)]
HJUSTS = [1 if angle < -90 else 0 for angle in RAW_ANGLES]
ANGLES = [angle + 180 if angle < -90 else angle for angle in RAW_ANGLES]

SIZE = [7, 7]


def table() -> ColumnTable:
    """id 固定成 1..60 的 factor 水平（R 的 `as.factor(id)`）。"""
    base = to_column_table({"id": LEVELS, "value": VALUES})
    codes = np.arange(len(LEVELS), dtype=np.int32)
    id_column = Column("categorical", codes, levels=LEVELS)
    return ColumnTable(
        [(name, id_column if name == "id" else base.column(name)) for name in base.names]
    )


def label_table() -> ColumnTable:
    """`label_data`：与柱同序的 id / 标签文字 / y / hjust / angle。"""
    base = to_column_table(
        {
            "id": LEVELS,
            "individual": LABELS,
            "value": VALUES,
            "hjust": HJUSTS,
            "angle": ANGLES,
        }
    )
    codes = np.arange(len(LEVELS), dtype=np.int32)
    id_column = Column("categorical", codes, levels=LEVELS)
    return ColumnTable(
        [(name, id_column if name == "id" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(table(), aes(x="id", y="value"))
        # `fill = alpha("skyblue", 0.7)`：半透明天蓝柱。
        + geom_col(fill="#87CEEB", alpha=0.7)
        # `ylim(-100, 120)`：负下界决定中心孔洞，上界 120 给柱顶标签留位置。
        + scale_y_continuous(limits=(-100, 120), expand=(0, 0))
        + coord_polar(start=0)
        # 标签数据自带 hjust / angle 两列（原 R 代码在 `geom_text()` 外算好），
        # `y = value + 10` 落在柱顶外侧 10 个单位。
        + geom_text(
            mapping=aes(x="id", y="value + 10", label="individual", hjust="hjust", angle="angle"),
            data=label_table(),
            colour="black",
            fontface="bold",
            alpha=0.6,
            size=2.5,
        )
        + theme_minimal()
        + theme(
            **{
                "axis.text": element_blank(),
                "axis.title": element_blank(),
                "panel.grid": element_blank(),
                # 原文 `plot.margin = unit(rep(-1, 4), "cm")` 用负边距把四周留白
                # 压掉、给标签腾地方；负值在版面里不参与裁剪，这里收成 0。
                "plot.margin": margin(0, 0, 0, 0),
            }
        )
    )
    return {"plot": p, "size": SIZE}
