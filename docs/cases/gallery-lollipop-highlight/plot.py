"""Ranking / 高亮棒棒糖图：突出 A、D 两组的横向棒棒糖图。

复刻自 R Graph Gallery「Highlight a group in a lollipop chart」
（https://r-graph-gallery.com/304-highlight-a-group-in-lollipop.html）。R 侧先按
`y` 升序重排、把 `x` 变成按出现顺序的 factor，再用 `ifelse()` 给 A/D 两组换色、
加粗，并在柱端加文字注释，最后 `coord_flip()` 转横版：

    data <- data.frame(x = LETTERS[1:26], y = abs(rnorm(26)))
    data <- data %>% arrange(y) %>% mutate(x = factor(x, x))

    ggplot(data, aes(x = x, y = y)) +
      geom_segment(aes(x = x, xend = x, y = 0, yend = y),
                   color = ifelse(data$x %in% c("A", "D"), "orange", "grey"),
                   size = ifelse(data$x %in% c("A", "D"), 1.3, 0.7)) +
      geom_point(color = ifelse(data$x %in% c("A", "D"), "orange", "grey"),
                 size = ifelse(data$x %in% c("A", "D"), 5, 2)) +
      theme_ipsum() + coord_flip() +
      theme(legend.position = "none") +
      xlab("") + ylab("Value of Y") +
      ggtitle("How did groups A and D perform?")

口径说明：

- 杆用等价的 `geom_linerange()` 绘制——内核 53fe6b8 的 `geom_segment()` 会在
  线性坐标下对端点做两次标度变换（杆被压到面板一侧），见 PR #11 说明。
- 原图用 `coord_flip()`；这里直接按横版映射（类别在 y、值在 x），出图一致。
- `theme_ipsum()` 用本体 `theme_minimal()` 近似；数据固定为种子 20261124 抽出
  的 26 个绝对值并升序重排。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    annotate,
    geom_linerange,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    theme_minimal,
)
from ggcore.theme import element_text, margin, theme
from ggio.frame import to_column_table

#: 升序重排后的字母与对应值（abs(rnorm(26))，种子 20261124）。
SORTED = [
    ("C", 0.017), ("J", 0.176), ("Y", 0.206), ("M", 0.215), ("V", 0.311),
    ("X", 0.404), ("H", 0.411), ("K", 0.550), ("P", 0.642), ("S", 0.653),
    ("T", 0.746), ("Z", 0.801), ("D", 0.869), ("R", 0.900), ("F", 0.958),
    ("G", 1.005), ("L", 1.030), ("W", 1.042), ("U", 1.057), ("Q", 1.218),
    ("O", 1.251), ("N", 1.388), ("B", 1.440), ("A", 1.449), ("E", 1.504),
    ("I", 1.716),
]

DATA = {
    "x": [letter for letter, _ in SORTED],
    "y": [value for _, value in SORTED],
    "zero": [0.0] * len(SORTED),
}

#: 高亮组的颜色（R 原文 orange / grey）。
HIGHLIGHT = {"A", "D"}
COLOURS = ["orange" if letter in HIGHLIGHT else "grey" for letter, _ in SORTED]
SIZES = [5.0 if letter in HIGHLIGHT else 2.0 for letter, _ in SORTED]
WIDTHS = [1.3 if letter in HIGHLIGHT else 0.7 for letter, _ in SORTED]

A_VALUE = dict(SORTED)["A"]
D_VALUE = dict(SORTED)["D"]

SIZE = [8, 6]


def table() -> ColumnTable:
    """x 按升序 y 排成 factor 水平（R 的 arrange(y) + factor(x, x)）。"""
    base = to_column_table(DATA)
    levels = tuple(letter for letter, _ in SORTED)
    order = {name: index for index, name in enumerate(levels)}
    codes = np.asarray([order[name] for name in DATA["x"]], dtype=np.int32)
    x = Column("categorical", codes, levels=levels)
    return ColumnTable(
        [(name, x if name == "x" else base.column(name)) for name in base.names]
    )


def build():
    p = (
        ggplot(table())
        # 横版：类别在 y，值在 x；杆从 0 拉到 y。
        + geom_linerange(
            mapping=aes(y="x", xmin="zero", xmax="y"),
            colour=COLOURS,
            linewidth=WIDTHS,
        )
        + geom_point(
            mapping=aes(x="y", y="x"),
            colour=COLOURS,
            size=SIZES,
        )
        # 两组文字注释（R 的 annotate("text", ...)），hjust = 0 贴柱端右侧。
        + annotate(
            "text",
            x=D_VALUE * 1.03,
            y="D",
            label="Group D is very impressive",
            colour="orange",
            size=4,
            hjust=0,
            fontface="bold",
        )
        + annotate(
            "text",
            x=A_VALUE * 1.03,
            y="A",
            label=f"Group A is not too bad\n(val={A_VALUE:.2f})",
            colour="orange",
            size=4,
            hjust=0,
            fontface="bold",
        )
        + scale_x_continuous(limits=(0, 2.35), expand=(0, 0))
        + labs(title="How did groups A and D perform?", x="", y="", caption="Value of Y")
        + theme_minimal()
        + theme(
            **{
                "legend.position": "none",
                "plot.margin": margin(10, 10, 30, 50),
                # 原图 coord_flip 后 ylab 落在横向轴下方；直接横版映射时改挂到 x 轴标题，
                # 右对齐并加底部边距，避免压住刻度文字。
                "plot.caption": element_text(size=10, colour="#333333", hjust=1),
            }
        )
    )
    return {"plot": p, "size": SIZE}
