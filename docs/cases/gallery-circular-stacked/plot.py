"""Ranking / 环形条形图：分组堆叠，带组名、分层基线与参考圆。

复刻自 R Graph Gallery「Circular stacked barplot」
（https://r-graph-gallery.com/299-circular-stacked-barplot.html）：60 个观测
按 A/B/C/D 四组（10/30/14/6）排成一圈，每个人三根观测值堆叠成一柱；
每组尾部补 2 个空位隔开组与组，组下方一条基线，圈里另画
0/50/100/150/200 五条参考圆。

R 侧逻辑：

    data <- data.frame(
      individual = paste("Mister ", seq(1, 60), sep = ""),
      group      = factor(c(rep("A", 10), rep("B", 30), rep("C", 14), rep("D", 6))),
      value1     = sample(seq(10, 100), 60, replace = TRUE),
      value2     = sample(seq(10, 100), 60, replace = TRUE),
      value3     = sample(seq(10, 100), 60, replace = TRUE)
    ) %>% gather(key = "observation", value = "value", -c(1, 2))

    empty_bar <- 2; nObsType <- 3
    # 每组尾部补 2 个整柱（2 * 3 行 NA），arrange(group, individual) 后
    # id = rep(seq(1, nrow / nObsType), each = nObsType)，共 68 个槽位。

    ggplot(data) +
      geom_bar(aes(x = as.factor(id), y = value, fill = observation),
               stat = "identity", alpha = 0.5) +
      scale_fill_viridis(discrete = TRUE) +
      # 0/50/100/150/200 参考线：原文逐组 geom_segment 只画组间空隙
      geom_segment(data = grid_data, aes(x = end, y = 80, ...)) + ... +
      annotate("text", x = rep(max(data$id), 5), y = c(0, 50, 100, 150, 200), ...) +
      ylim(-150, max(label_data$tot, na.rm = TRUE)) +
      theme_minimal() +
      theme(legend.position = "none", axis.text = element_blank(),
            axis.title = element_blank(), panel.grid = element_blank(),
            plot.margin = unit(rep(-1, 4), "cm")) +
      coord_polar() +
      geom_text(data = label_data, aes(x = id, y = tot + 10, label = individual,
                                       hjust = hjust),
                alpha = 0.6, size = 5, angle = label_data$angle, ...) +
      geom_segment(data = base_data, aes(x = start, y = -5, xend = end, yend = -5), ...) +
      geom_text(data = base_data, aes(x = title, y = -18, label = group),
                hjust = c(1, 1, 0, 0), size = 4, fontface = "bold", ...)

两处等价改写（与同族 `gallery-circular-groups` 同一套改法，内核不需要为这一例
新增能力）：

1. **参考圆**：原文用逐组的 `geom_segment`（`grid_data`）只画组与组之间的空隙，
   0/50/100/150/200 五个半径。这里改成
   `scale_y_continuous(breaks = c(0, 50, 100, 150, 200))` + 极坐标的
   `panel.grid.major.y` 网格：`coord_polar()` 把 y 的每条主刻度画成**整圈**同心圆。
   与原文的差别是网格跨组间空隙连续（原文断开），另外 `coord_polar()`
   的 `render_bg()` 会额外画一条 0.45 外圈（内核与上游同口径）。
   刻度文字仍按原文放 `x = max(id)`、`hjust = 1`。
2. **组内基线**：原文 `geom_segment(x = start, y = -5, xend = end, yend = -5)` 是
   恒定 y、沿 x 走的线段，极坐标下由 `coord_munch()` 弯成弧。这里用 `geom_path`
   喂每组的 `(start, -5) → (end, -5)` 两点——内核的区间族 `geom_linerange`
   在极坐标下走 `segments_grob`、不做 munch，两端会落成一条直线弦；`geom_path`
   与 `geom_segment` 一样走 `munch_xy()`，几何与原文一致。

原文三列 `sample()` 都没有种子；这里用种子 20261209 依次抽 3 × 60 个整数
（与同族 `gallery-circular-basic` / `gallery-circular-labels` 同一种子口径）。
`arrange(group, individual)` 的 individual 是字符串，组内按字典序排
（"Mister 1"、"Mister 10"、"Mister 2"……），与原文逐字一致。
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
    scale_fill_viridis_d,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import element_blank, element_line, margin, theme
from ggio.frame import to_column_table

#: 原文 `sample(seq(10, 100), 60, replace = TRUE)` 各抽一列（value1/2/3）。
_RNG = np.random.default_rng(20261209)
VALUES = [
    _RNG.integers(10, 101, 60).tolist(),
    _RNG.integers(10, 101, 60).tolist(),
    _RNG.integers(10, 101, 60).tolist(),
]

#: 原文 `group = factor(c(rep("A", 10), rep("B", 30), rep("C", 14), rep("D", 6)))`。
GROUP_SIZES = (("A", 10), ("B", 30), ("C", 14), ("D", 6))
#: `empty_bar <- 2`：每组尾部补 2 个空槽位。
EMPTY_BAR = 2
#: `nObsType <- nlevels(as.factor(data$observation))`。
N_OBS = 3
#: 三根堆叠段的列名（原文 gather 后的 observation 水平）。
OBSERVATIONS = ("value1", "value2", "value3")
#: 组名对齐：原文 `hjust = c(1, 1, 0, 0)`（前两组右对齐，后两组左对齐）。
GROUP_HJUSTS = (1.0, 1.0, 0.0, 0.0)
#: 参考圆刻度：原文 `y = c(0, 50, 100, 150, 200)`、标签同值。
GRID_TICKS = (0.0, 50.0, 100.0, 150.0, 200.0)

#: 字典序排列的人名，逐组取：R 的 `arrange(group, individual)`。
_NAMES = [f"Mister {index}" for index in range(1, 61)]

#: 补齐空位并按 (group, individual) 排序后的槽位：每槽 3 行（id / 人名 / 三列）。
_SLOTS: list[tuple[str, str, tuple[float | None, float | None, float | None]]] = []
_cursor = 0
for _group, _size in GROUP_SIZES:
    _members = sorted(_NAMES[_cursor : _cursor + _size])
    _cursor += _size
    for _individual in _members:
        _index = int(_individual.split(" ")[-1]) - 1
        _SLOTS.append((_group, _individual, tuple(VALUES[column][_index] for column in range(N_OBS))))
    for _ in range(EMPTY_BAR):
        # 空位：三行 value 都是 NA（极坐标里不出柱），也没有人名标签。
        _SLOTS.append((_group, "", (None, None, None)))

N_BARS = len(_SLOTS)
LEVELS = tuple(str(index) for index in range(1, N_BARS + 1))

#: 标签角度沿用原文手算的 label_data（按 68 个槽位算）。
RAW_ANGLES = [90.0 - 360.0 * (index - 0.5) / N_BARS for index in range(1, N_BARS + 1)]
HJUSTS = [1 if angle < -90 else 0 for angle in RAW_ANGLES]
ANGLES = [angle + 180 if angle < -90 else angle for angle in RAW_ANGLES]

#: `base_data`：每组从第一个柱到最后一个实心柱（尾部空位之前），title 取中点。
BASE = []
_slot_cursor = 0
for (_group, _size), _hjust in zip(GROUP_SIZES, GROUP_HJUSTS):
    _start = _slot_cursor + 1
    _end = _slot_cursor + _size
    BASE.append((_group, _start, _end, (_start + _end) / 2.0, _hjust))
    _slot_cursor += _size + EMPTY_BAR

#: `ylim(-150, max(label_data$tot, na.rm = TRUE))`：上界是最高一柱的总高。
TOTALS = [sum(value for value in slot[2] if value is not None) for slot in _SLOTS]
Y_MAX = float(max(TOTALS))

SIZE = [7, 7]


def _id_table(columns: dict[str, list], ids: list[str]) -> ColumnTable:
    """把 `id` 落成 1..68 的 factor 水平（R 的 `as.factor(id)`）。"""
    base = to_column_table(columns)
    codes = np.array([LEVELS.index(value) for value in ids], dtype=np.int32)
    id_column = Column("categorical", codes, levels=LEVELS)
    return ColumnTable(
        [(name, id_column if name == "id" else base.column(name)) for name in base.names]
    )


def table() -> ColumnTable:
    """主数据（gather 后的长表）：每个槽位 3 行，空位 value 为 NA。"""
    ids: list[str] = []
    observations: list[str] = []
    values: list[float | None] = []
    for slot_index, (_group, _individual, _values) in enumerate(_SLOTS):
        for observation, value in zip(OBSERVATIONS, _values):
            ids.append(LEVELS[slot_index])
            observations.append(observation)
            values.append(value)
    codes = np.array([OBSERVATIONS.index(name) for name in observations], dtype=np.int32)
    base = to_column_table({"id": ids, "observation": observations, "value": values})
    fill_column = Column("categorical", codes, levels=OBSERVATIONS)
    return ColumnTable(
        [(name, fill_column if name == "observation" else base.column(name)) for name in base.names]
    )


def label_table() -> ColumnTable:
    """`label_data`：每个槽位一行（id / 人名 / tot / hjust / angle）。"""
    ids = [LEVELS[index] for index in range(N_BARS)]
    return _id_table(
        {
            "id": ids,
            "individual": [slot[1] for slot in _SLOTS],
            "tot": TOTALS,
            "hjust": HJUSTS,
            "angle": ANGLES,
        },
        ids,
    )


def base_table() -> ColumnTable:
    """`base_data`：每组的 start / end / title，基线恒在 y = -5。"""
    return to_column_table(
        {
            "group": [item[0] for item in BASE],
            "start": [float(item[1]) for item in BASE],
            "end": [float(item[2]) for item in BASE],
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
    """参考圆刻度文字：原文 `x = max(data$id)`、`y = 0/50/100/150/200`。"""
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
        ggplot(table(), aes(x="id", y="value", fill="observation"))
        # `geom_bar(stat = "identity", alpha = 0.5)`：同一 id 的 3 段堆叠。
        + geom_col(alpha=0.5)
        # `scale_fill_viridis(discrete = TRUE)`：等价离散 viridis（option D）。
        + scale_fill_viridis_d()
        # `ylim(-150, max(tot))`：负下界决定中心孔洞；breaks 就是那五条参考圆。
        + scale_y_continuous(limits=(-150.0, Y_MAX), expand=(0, 0), breaks=GRID_TICKS)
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
        # 参考圆刻度文字：原文 annotate 在 x = max(id) 处写 0/50/100/150/200。
        + geom_text(
            mapping=aes(x="id", y="y", label="label"),
            data=grid_table(),
            inherit_aes=False,
            colour="grey",
            size=6,
            hjust=1,
        )
        # 柱顶人名：`y = tot + 10`，angle / hjust 沿用 label_data。
        + geom_text(
            mapping=aes(x="id", y="tot + 10", label="individual", hjust="hjust", angle="angle"),
            data=label_table(),
            inherit_aes=False,
            colour="black",
            fontface="bold",
            alpha=0.6,
            size=5,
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
