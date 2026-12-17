"""堆叠条形图（含负值）：四名员工月度收支的双向堆叠条形图。

复刻自 R Graph Gallery #341「Stacked barplot with negative values with ggplot2」
（https://r-graph-gallery.com/341-stacked-barplot-with-negative-values.html）。

原页 R（polish 一节）：

    ggplot(data_long, aes(fill = group, y = value, x = x)) +
      geom_bar(position = "stack", stat = "identity") +
      scale_fill_viridis(discrete = TRUE, name = "") +
      theme_ipsum() +
      ylab("Money input") +
      xlab("Month")

复刻口径：

- 数据取自原页 `DATA/stacked_barplot_negative_values.csv`（12 个月 × groupA–D
  四组，groupC 有 7 个月为负值），逐行内联进本文件，浏览器不读磁盘；
- ggplot2 对负值自动落在 0 基线下方（原页所称 diverging 堆叠），内核
  `position = "stack"` 同口径——SIL-1248 spotcheck_29.py 行 186 即按
  `geom_col(position = "stack")` + 负值实跑通过（SVG+PNG 落盘）；
- `scale_fill_viridis(discrete = TRUE)` 用内核等价 API `scale_fill_viridis_d()`；
- `hrbrthemes::theme_ipsum()` 用本体 `theme_minimal()` 近似（批次既定口径，
  同 gallery-grouped-stacked-barplot / gallery-area-chart）；
- 月份顺序按显式 factor 水平固定为 Jan..Dec（原页 gather + arrange 的次序），
  "Sept" 拼写照原 CSV；图幅 6 × 4 in（12 个月份标签需要横向空间）。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_bar,
    ggplot,
    labs,
    scale_fill_viridis_d,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 月份（原 CSV 即 "Sept"，不是 "Sep"）。
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sept", "Oct", "Nov", "Dec"]

#: 四名员工（原 CSV 列名 groupA–groupD）。
GROUPS = ["groupA", "groupB", "groupC", "groupD"]

#: 每月带来/花掉的钱（原页 CSV 读值；groupC 的负值让堆叠跨 0 基线）。
VALUES = {
    "groupA": [12, 16, 23, 38, 42, 34, 2, 21, 18, 12, 12, 2],
    "groupB": [19, 21, 21, 34, 46, 42, 34, 32, 31, 21, 18, 8],
    "groupC": [-9, -13, -24, 25, 34, 32, 21, -16, -18, -14, -14, 4],
    "groupD": [2, 8, 9, 23, 26, 26, 27, 18, 12, 10, 10, 10],
}

#: 图幅 6 × 4 in。
SIZE = [6.0, 4.0]


def table() -> ColumnTable:
    """长表（gather + arrange 次序）：每月 × 每组一行，x / group 用显式 factor 水平。"""
    x_values = [month for month in MONTHS for _ in GROUPS]
    group_values = [group for _ in MONTHS for group in GROUPS]
    value_values = [VALUES[group][index] for index in range(len(MONTHS)) for group in GROUPS]
    base = to_column_table({"x": x_values, "group": group_values, "value": value_values})
    x_order = {name: position for position, name in enumerate(MONTHS)}
    group_order = {name: position for position, name in enumerate(GROUPS)}
    x = Column(
        "categorical",
        np.asarray([x_order[name] for name in x_values], dtype=np.int32),
        levels=tuple(MONTHS),
    )
    group = Column(
        "categorical",
        np.asarray([group_order[name] for name in group_values], dtype=np.int32),
        levels=tuple(GROUPS),
    )
    return ColumnTable([("x", x), ("group", group), ("value", base.column("value"))])


def build():
    p = (
        ggplot(table(), aes(x="x", y="value", fill="group"))
        + geom_bar(position="stack", stat="identity")
        + scale_fill_viridis_d(name="")
        + labs(x="Month", y="Money input")
        + theme_minimal()
    )
    return {"plot": p, "size": SIZE}