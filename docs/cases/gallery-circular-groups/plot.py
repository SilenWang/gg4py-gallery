"""Ranking / 环形条形图：按组分色，带组名、分组基线与参考圆。

复刻自 R Graph Gallery「Circular barplot with groups」
（https://r-graph-gallery.com/297-circular-barplot-with-groups.html）：60 个观测
按 A/B/C/D 四组等距排成一圈，每组后面补 3 个空位把组与组隔开；柱色按组映射，
组下方一条基线，圈里另画 20/40/60/80 四条参考圆。

R 侧逻辑：

    data <- data.frame(
      individual = paste("Mister ", seq(1, 60), sep = ""),
      group      = c(rep("A", 10), rep("B", 30), rep("C", 14), rep("D", 6)),
      value      = sample(seq(10, 100), 60, replace = TRUE)
    )

    empty_bar <- 3
    to_add <- data.frame(matrix(NA, empty_bar * nlevels(data$group), ncol(data)))
    colnames(to_add) <- colnames(data)
    to_add$group <- rep(levels(data$group), each = empty_bar)
    data <- rbind(data, to_add) %>% arrange(group)
    data$id <- seq(1, nrow(data))

    base_data <- data %>%
      group_by(group) %>%
      summarize(start = min(id), end = max(id) - empty_bar) %>%
      rowwise() %>%
      mutate(title = mean(c(start, end)))

    ggplot(data, aes(x = as.factor(id), y = value, fill = group)) +
      geom_bar(stat = "identity", alpha = 0.5) +
      # 20/40/60/80 参考圆（逐组画弧）
      geom_segment(data = grid_data, aes(x = end, y = 80, xend = start, yend = 80),
                   colour = "grey", size = 0.3, inherit.aes = FALSE) +
      ... 20/40/60 同形 ...
      annotate("text", x = rep(max(data$id), 4), y = c(20, 40, 60, 80),
               label = c("20", "40", "60", "80"),
               color = "grey", size = 3, fontface = "bold") +
      ylim(-100, 120) +
      theme_minimal() +
      theme(legend.position = "none", axis.text = element_blank(),
            axis.title = element_blank(), panel.grid = element_blank(),
            plot.margin = unit(rep(-1, 4), "cm")) +
      coord_polar() +
      geom_text(data = label_data, aes(x = id, y = value + 10, label = individual,
                                       hjust = hjust),
                color = "black", fontface = "bold", alpha = 0.6, size = 2.5,
                angle = label_data$angle, inherit.aes = FALSE) +
      # 组内基线
      geom_segment(data = base_data, aes(x = start, y = -5, xend = end, yend = -5),
                   colour = "black", alpha = 0.8, size = 0.6, inherit.aes = FALSE) +
      geom_text(data = base_data, aes(x = title, y = -18, label = group),
                hjust = c(1, 1, 0, 0), colour = "black", alpha = 0.8,
                size = 4, fontface = "bold", inherit.aes = FALSE)

两处等价改写（内核不需要为这一例新增能力）：

1. **参考圆**：原文用逐组的 `geom_segment`（`grid_data`，组与组之间断开）在
   20/40/60/80 四个半径上拼出灰弧。这里改成
   `scale_y_continuous(breaks = c(20, 40, 60, 80))` + 极坐标的
   `panel.grid.major.y` 网格：`coord_polar()` 把 y 的每条主刻度画成**整圈**同心圆，
   半径与原文同一组数值。与原文的差别是网格跨组间空隙连续（原文断开），另外
   `coord_polar()` 的 `render_bg()` 会额外画一条 0.45 外圈（内核与上游同口径，
   开 y 主网格就会带上）。参考圆刻度文字仍按原文放 `x = max(id)` 处。
2. **基线**：原文 `geom_segment(x = start, y = -5, xend = end, yend = -5)` 是
   恒定 y、沿 x 走的线段，极坐标下由 `coord_munch()` 弯成弧。这里用
   `geom_path` 喂每组的 `(start, -5) → (end, -5)` 两点——内核的区间族
   `geom_linerange` 在极坐标下走 `segments_grob`、不做 munch，两端会落成一条
   直线弦；`geom_path` 与 `geom_segment` 一样走 `munch_xy()`，几何与原文一致。

原文的 `sample()` 没有种子；这里取种子 20261209 抽出的 60 个整数（与同族的
`gallery-circular-basic` / `gallery-circular-labels` 共用同一份数值）。
"""

import numpy as np

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_polar,
    geom_col,
    geom_path,
    geom_text,
    ggplot,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, element_line, margin, theme
from ggio.frame import to_column_table

#: `sample(seq(10, 100), 60, replace = TRUE)` 的等价抽样；与 circular-basic /
#: circular-labels 同一颗种子、同一份数值。
VALUES = np.random.default_rng(20261209).integers(10, 101, 60).tolist()

#: 原文 `group = c(rep("A", 10), rep("B", 30), rep("C", 14), rep("D", 6))`。
GROUP_SIZES = (("A", 10), ("B", 30), ("C", 14), ("D", 6))
#: 每组尾部补的空位数：`empty_bar <- 3`。
EMPTY_BAR = 3
#: 组名对齐：原文 `hjust = c(1, 1, 0, 0)`（前两组右对齐，后两组左对齐）。
GROUP_HJUSTS = (1.0, 1.0, 0.0, 0.0)
#: 参考圆刻度：原文 `y = c(20, 40, 60, 80)`、标签同值。
GRID_TICKS = (20.0, 40.0, 60.0, 80.0)

#: 补齐空位并按 group 排序后的 1..72：R 的 `id = seq(1, nrow(data))`。
_IDS: list[str] = []
_GROUPS: list[str] = []
_VALUES: list[float | None] = []
_LABELS: list[str] = []
_value_index = 0
_label_no = 0
for _group, _size in GROUP_SIZES:
    for _ in range(_size):
        _label_no += 1
        _IDS.append(str(len(_IDS) + 1))
        _GROUPS.append(_group)
        _VALUES.append(float(VALUES[_value_index]))
        _LABELS.append(f"Mister {_label_no}")
        _value_index += 1
    for _ in range(EMPTY_BAR):
        # 空位：value 是 NA（极坐标里不出柱），也没有人名标签。
        _IDS.append(str(len(_IDS) + 1))
        _GROUPS.append(_group)
        _VALUES.append(None)
        _LABELS.append("")

LEVELS = tuple(_IDS)
N_BARS = len(LEVELS)

#: 标签角度沿用 R 原文手算的 label_data（按补齐后的 72 个槽位算）。
RAW_ANGLES = [90.0 - 360.0 * (index - 0.5) / N_BARS for index in range(1, N_BARS + 1)]
HJUSTS = [1 if angle < -90 else 0 for angle in RAW_ANGLES]
ANGLES = [angle + 180 if angle < -90 else angle for angle in RAW_ANGLES]

#: `base_data`：每组从第一个柱到最后一个实心柱（尾部空位之前），title 取中点。
BASE = []
for (_group, _size), _hjust in zip(GROUP_SIZES, GROUP_HJUSTS):
    _start = _GROUPS.index(_group) + 1
    _end = _start + _size - 1
    BASE.append((_group, _start, _end, (_start + _end) / 2.0, _hjust))

SIZE = [7, 7]


def _id_table(columns: dict[str, list], ids: list[str]) -> ColumnTable:
    """把 `id` 落成 1..72 的 factor 水平（R 的 `as.factor(id)`）。"""
    base = to_column_table(columns)
    codes = np.array([LEVELS.index(value) for value in ids], dtype=np.int32)
    id_column = Column("categorical", codes, levels=LEVELS)
    return ColumnTable(
        [(name, id_column if name == "id" else base.column(name)) for name in base.names]
    )


def table() -> ColumnTable:
    """主数据：id / group / value（空位的 value 是 NA）。"""
    return _id_table({"id": LEVELS, "group": _GROUPS, "value": _VALUES}, LEVELS)


def label_table() -> ColumnTable:
    """`label_data`：与柱同序的 id / 人名 / y / hjust / angle。"""
    return _id_table(
        {
            "id": LEVELS,
            "individual": _LABELS,
            "value": _VALUES,
            "hjust": HJUSTS,
            "angle": ANGLES,
        },
        LEVELS,
    )


def base_table() -> ColumnTable:
    """`base_data`：每组的 start / end / title，基线恒在 y = -5。"""
    return to_column_table(
        {
            "group": [item[0] for item in BASE],
            "start": [float(item[1]) for item in BASE],
            "end": [float(item[2]) for item in BASE],
            "x": [item[3] for item in BASE],
            "title": [item[3] for item in BASE],
            "hjust": [item[4] for item in BASE],
            "y": [-5.0] * len(BASE),
        }
    )


def baseline_table() -> ColumnTable:
    """基线折线：每组 (start, -5) → (end, -5)，极坐标下按 coord_munch 弯成弧。"""
    rows = []
    for group, start, end, _title, _hjust in BASE:
        rows.append((group, float(start), -5.0))
        rows.append((group, float(end), -5.0))
    return to_column_table(
        {
            "group": [row[0] for row in rows],
            "x": [row[1] for row in rows],
            "y": [row[2] for row in rows],
        }
    )


def grid_table() -> ColumnTable:
    """参考圆刻度文字：原文 `x = max(data$id)`、`y = 20/40/60/80`。"""
    ids = [LEVELS[-1]] * len(GRID_TICKS)
    return _id_table(
        {
            "id": ids,
            "y": list(GRID_TICKS),
            "label": [f"{tick:g}" for tick in GRID_TICKS],
        },
        ids,
    )


def build():
    p = (
        ggplot(table(), aes(x="id", y="value", fill="group"))
        # `geom_bar(stat = "identity", alpha = 0.5)`：组间空位（NA）不出柱。
        + geom_col(alpha=0.5)
        # `ylim(-100, 120)`：负下界决定中心孔洞；breaks 就是那四条参考圆。
        + scale_y_continuous(limits=(-100, 120), expand=(0, 0), breaks=GRID_TICKS)
        + coord_polar(start=0)
        # 组内基线：原文恒定 y = -5、沿 x 的 segment，极坐标下 munch 成弧。
        + geom_path(
            mapping=aes(x="x", y="y", group="group"),
            data=baseline_table(),
            inherit_aes=False,
            colour="black",
            alpha=0.8,
            linewidth=0.6,
        )
        # 组名：`x = title`、`y = -18`，前两组右对齐、后两组左对齐。
        + geom_text(
            mapping=aes(x="title", y="-18", label="group", hjust="hjust"),
            data=base_table(),
            inherit_aes=False,
            colour="black",
            alpha=0.8,
            size=4,
            fontface="bold",
        )
        # 参考圆刻度文字：原文 annotate 在 x = max(id) 处写 20/40/60/80。
        + geom_text(
            mapping=aes(x="id", y="y", label="label"),
            data=grid_table(),
            inherit_aes=False,
            colour="grey",
            size=3,
            fontface="bold",
        )
        # 柱顶人名：`y = value + 10`，angle / hjust 沿用 label_data。
        + geom_text(
            mapping=aes(x="id", y="value + 10", label="individual", hjust="hjust", angle="angle"),
            data=label_table(),
            inherit_aes=False,
            colour="black",
            fontface="bold",
            alpha=0.6,
            size=2.5,
        )
        + theme_minimal()
        + theme(
            **{
                "legend.position": "none",
                "axis.text": element_blank(),
                "axis.title": element_blank(),
                # 参考圆只留 y 主网格（极坐标下是同心圆）；theta 网格与次网格关掉。
                "panel.grid.major.x": element_blank(),
                "panel.grid.minor": element_blank(),
                "panel.grid.major.y": element_line(colour="grey", linewidth=0.3),
                # 原文 `plot.margin = unit(rep(-1, 4), "cm")` 压掉四周留白。
                "plot.margin": margin(0, 0, 0, 0),
            }
        )
    )
    return {"plot": p, "size": SIZE}
