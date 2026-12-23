"""图形示例：按数值重排离散轴的小提琴图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/267-reorder-a-variable-in-ggplot2.html
原图：`mpg$class = with(mpg, reorder(class, hwy, median))` 后画
`geom_violin()`。

口径：`ggplot2::mpg` 的 `class` / `hwy` 两列由 `ggio.datasets.load_dataset("mpg")`
提供；重排用 categorical 的 levels 表达。
"""

import numpy as np
from gg4py.datasets import load_dataset
from ggcore.data import Column, ColumnTable
from ggcore.plot import aes, geom_violin, ggplot, labs
from ggcore.theme import theme, theme_bw

SIZE = [7.6, 5.0]

#: `reorder(class, hwy, median)` 之后的水平顺序（升序；同中位数保持原水平顺序）。
CLASS_ORDER = ["pickup", "suv", "minivan", "2seater", "subcompact", "compact", "midsize"]


def data():
    """`mpg` 的 234 条 `(class, hwy)` 观测，按 `reorder(class, hwy, median)` 的组序。"""
    table = load_dataset("mpg")
    rows = sorted(
        zip(
            (str(value) for value in table.column("class").values),
            (float(value) for value in table.column("hwy").values),
            strict=True,
        ),
        key=lambda row: CLASS_ORDER.index(row[0]),
    )
    codes = [CLASS_ORDER.index(name) for name, _ in rows]
    hwy = [value for _, value in rows]
    return ColumnTable(
        [
            (
                "class",
                Column("categorical", np.asarray(codes, dtype=np.int32), levels=tuple(CLASS_ORDER)),
            ),
            ("hwy", Column("float", np.asarray(hwy, dtype=np.float64))),
        ]
    )


def plot() -> ggplot:
    return (
        ggplot(data(), aes(x="class", y="hwy", fill="class"))
        + geom_violin()
        + labs(x="class", y="hwy")
        + theme_bw()
        + theme(**{"legend.position": "none"})
    )


def build() -> dict:
    return {"plot": plot(), "size": SIZE}
