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