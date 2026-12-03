"""图形示例：按数值重排离散轴的小提琴图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/267-reorder-a-variable-in-ggplot2.html
原图：`mpg$class = with(mpg, reorder(class, hwy, median))` 后画
`geom_violin()`。

口径：`ggplot2::mpg` 的 `class` / `hwy` 两列逐值内联（234 行），完整数据见
`data/mpg.csv`；重排用 categorical 的 levels 表达。
"""

import numpy as np
from ggcore.data import Column, ColumnTable
from ggcore.plot import aes, geom_violin, ggplot, labs
from ggcore.theme import theme, theme_bw

SIZE = [7.6, 5.0]

#: `reorder(class, hwy, median)` 之后的水平顺序（升序；同中位数保持原水平顺序）。
CLASS_ORDER = ["pickup", "suv", "minivan", "2seater", "subcompact", "compact", "midsize"]

#: `ggplot2::mpg` 的 `class` → `hwy` 全部观测（234 行，数值原样）。
HWY_BY_CLASS = {
    "pickup": [
        19,
        18,
        17,
        17,
        19,
        19,
        12,
        17,
        15,
        16,
        12,
        17,
        17,
        16,
        12,
        15,
        16,
        17,
        15,
        17,
        17,
        16,
        16,
        17,
        15,
        17,
        20,
        20,
        22,
        17,
        19,
        18,
        20,
    ],
    "suv": [
        20,
        15,
        20,
        17,
        17,
        19,
        14,
        15,
        17,
        17,
        17,
        12,
        17,
        16,
        18,
        15,
        17,
        17,
        18,
        17,
        19,
        17,
        19,
        19,
        17,
        22,
        19,
        20,
        17,
        12,
        19,
        18,
        14,
        15,
        18,
        18,
        15,
        17,
        16,
        18,
        17,
        19,
        19,
        17,
        17,
        17,
        20,
        18,
        25,
        24,
        27,
        25,
        26,
        23,
        20,
        20,
        19,
        17,
        20,
        17,
        15,
        18,
    ],
    "minivan": [24, 24, 22, 22, 24, 24, 17, 22, 21, 23, 23],
    "2seater": [26, 23, 26, 25, 24],
    "subcompact": [
        26,
        25,
        26,
        24,
        21,
        22,
        23,
        22,
        20,
        33,
        32,
        32,
        29,
        32,
        34,
        36,
        36,
        29,
        26,
        29,
        28,
        27,
        24,
        24,
        24,
        26,
        26,
        26,
        26,
        44,
        41,
        29,
        26,
        28,
        29,
    ],
    "compact": [
        29,
        29,
        31,
        30,
        26,
        26,
        27,
        26,
        25,
        28,
        27,
        25,
        25,
        25,
        25,
        29,
        27,
        25,
        27,
        25,
        27,
        27,
        29,
        31,
        31,
        26,
        26,
        27,
        30,
        33,
        35,
        37,
        35,
        29,
        26,
        29,
        29,
        24,
        44,
        29,
        26,
        29,
        29,
        29,
        29,
        23,
        24,
    ],
    "midsize": [
        24,
        25,
        23,
        27,
        30,
        26,
        29,
        26,
        26,
        27,
        30,
        31,
        26,
        26,
        28,
        31,
        32,
        27,
        26,
        26,
        25,
        25,
        26,
        26,
        27,
        28,
        25,
        29,
        27,
        31,
        31,
        26,
        26,
        28,
        29,
        29,
        28,
        29,
        26,
        26,
        26,
    ],
}


def data():
    """`mpg` 的 234 条 `(class, hwy)` 观测。"""
    codes: list[int] = []
    hwy: list[float] = []
    for code, name in enumerate(CLASS_ORDER):
        for value in HWY_BY_CLASS[name]:
            codes.append(code)
            hwy.append(float(value))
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
