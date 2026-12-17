"""棒棒糖图 + 间隔列：议题支持率的哑铃图（Pew 风格，双面板 patchwork）。

复刻自 R Graph Gallery「Dumbbell Chart with a Gap Column」
（https://r-graph-gallery.com/web-dumbbell-chart-with-a-gap-column.html，
Fred Duong 投稿）。原图分两块：左侧主图（粗灰连线 + 两端按党派着色的点 +
两侧数值标注 + 顶行 Dem/Rep 文字图例），右侧间隔列（theme_void + 米色底 +
「+N 党派字母」的差距文本），patchwork 拼成一张。

原页 R（p_main，数据为 7 个议题 × Dem/Rep 支持率）：

    df <- raw %>% mutate(gap = Rep - Dem) %>%
      group_by(labels) %>% mutate(max = max(Dem, Rep)) %>% ungroup() %>%
      mutate(labels = forcats::fct_reorder(labels, abs(gap)))
    p_main <- df_long %>%
      ggplot(aes(x = value, y = labels)) +
      geom_line(aes(group = labels), color = "#E7E7E7", linewidth = 3.5) +
      geom_point(aes(color = name), size = 3) +
      geom_text(aes(label = value, color = name), size = 3.25,
                nudge_x = if_else(df_long$value == df_long$max, 0.6, -0.6),
                hjust = if_else(df_long$value == df_long$max, 0, 1)) +
      geom_text(aes(label = name, color = name),
                data = . %>% filter(gap == max(gap)),
                nudge_y = 0.5, fontface = "bold", size = 3.25) +
      theme_minimal() +
      theme(legend.position = "none",
            axis.text.y = element_text(color = "black"),
            axis.text.x = element_text(color = "#989898"),
            axis.title = element_blank(), panel.grid = element_blank()) +
      labs(x = "%", y = NULL) +
      scale_color_manual(values = c("#436685", "#BF2F24")) +
      coord_cartesian(ylim = c(1, 7.5)) +
      scale_x_continuous(labels = scales::percent_format(scale = 1))

复刻口径：

- 数据是原页 tibble 的 7 行（labels × Dem × Rep），逐行内联；「COIVD-19」
  拼写照原页（原文即此拼写，不擅自更正）；
- y 轴顺序 = `fct_reorder(labels, abs(gap))`：按 |gap| 升序（底部最小、顶部
  最大），平手按原行序——显式 factor 水平固化，与 R 一致；
- 原页连线用 `geom_line(aes(group = labels), linewidth = 3.5)`，这里用视觉等价的
  `geom_segment`（每议题一条从 Dem 到 Rep 的横段；SIL-1248 spotcheck_29.py 行 187
  即按 geom_segment 实跑通过，族归属 geom-segment）；
- 数值标注的横向位移按「是否本行最大值」逐行预算进 x 坐标（R 的
  nudge_x = if_else(value == max, 0.6, -0.6) 是数据空间位移，直接加到 value 上
  等价；内核 geom_text 的 nudge 不认数据列），hjust 照 R 走 aes 映射列；
  Dem/Rep 图例与 "Diff" 表头的纵向抬升（R 的 nudge_y = 0.5）直接加进 y 列——
  分类轴基础上用数值 y 覆盖时，内核会把 nudge 图层参数叠加两次，预算进坐标
  才是 R 的最终位置（顶行水平 7 + 0.5 = 7.5）；
- Dem/Rep 图例照原页用 geom_text 写在最大差距行（Spirituality）上方（nudge_y = 0.5、
  粗体），不用真图例（legend.position = "none"）；x 轴刻度标签是百分比
  （percent_format(scale = 1)，用 labels 回调等价实现）；axis.title 置 blank，
  labs(x = "%") 照写不显示（与原页代码一致）；
- 间隔列：差距文本「+N + 党派字母」照原页 `paste0("+", abs(gap), gap_party_max)`
  （恒带 "+" 前缀），"Diff" 表头写在 y = 7 + 0.5；面板底色 #EFEFE3、
  plot.margin 归零；
- patchwork 的 `plot_layout(design = area(l = 0, r = 45) / area(l = 46, r = 52))`
  没有内核 design 等价物，用 `plot_layout(widths = [45, 7])` 的 null 权重近似
  （主图 ≈ 86.5%、间隔列 ≈ 13.5%）；
- 图幅 6 × 4 in（与 spotcheck 行 187 的实跑图幅一致）。
"""

import numpy as np

from ggcore.composition import plot_layout, wrap_plots
from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    theme_minimal,
    theme_void,
)
from ggcore.theme import element_blank, element_rect, element_text, margin, theme
from ggio.frame import to_column_table

#: 图幅 6 × 4 in。
SIZE = [6.0, 4.0]

#: 原页配色：Dem 蓝 / Rep 红；连线浅灰；间隔列米色底。
DEM_COLOUR = "#436685"
REP_COLOUR = "#BF2F24"
LINE_COLOUR = "#E7E7E7"
GAP_BG = "#EFEFE3"

#: 原页 tibble 的 7 行（labels × Dem × Rep）；「COIVD-19」拼写照原页。
LABELS = [
    "Spirituality, faith and religion",
    "Freedom and independence",
    "Hobbies and recreation",
    "Physical and mental health",
    "COIVD-19",
    "Pets",
    "Nature and the outdoors",
]
DEM = [8, 6, 13, 13, 8, 5, 5]
REP = [22, 12, 7, 9, 5, 2, 3]

#: 差距（Rep − Dem）与本行较大值（原页 mutate(gap) / mutate(max)）。
GAPS = [rep - dem for dem, rep in zip(DEM, REP)]
MAXES = [max(dem, rep) for dem, rep in zip(DEM, REP)]

#: `fct_reorder(labels, abs(gap))`：|gap| 升序的行序（平手按原行序，Python sorted
#: 稳定）；水平 1 在 y 轴底部，所以列表第 1 行画在最下面。
ORDER = sorted(range(len(LABELS)), key=lambda index: abs(GAPS[index]))
LEVELS = tuple(LABELS[index] for index in ORDER)

#: 图例 / "Diff" 表头所在的行：gap == max(gap)（原页 filter(gap == max(gap))）。
MAX_GAP = max(GAPS)
HEADER_INDEX = next(index for index, gap in enumerate(GAPS) if gap == MAX_GAP)


def _levels_column(values: list[str], levels: tuple[str, ...]) -> Column:
    """字符串列 → 显式水平的 categorical 列（R 的 factor(levels = ...)）。"""
    order = {name: position for position, name in enumerate(levels)}
    codes = np.asarray([order[name] for name in values], dtype=np.int32)
    return Column("categorical", codes, levels=levels)


def _long_table() -> ColumnTable:
    """主图长表：每议题 Dem / Rep 两行；标注位移（R 的 nudge_x）逐行预算进 x。"""
    labels: list[str] = []
    parties: list[str] = []
    values: list[float] = []
    callout_x: list[float] = []
    callouts: list[str] = []
    hjust: list[float] = []
    for index in ORDER:
        for party, value in (("Dem", DEM[index]), ("Rep", REP[index])):
            labels.append(LABELS[index])
            parties.append(party)
            values.append(float(value))
            is_max = value == MAXES[index]
            # R：nudge_x = if_else(value == max, 0.6, -0.6)（数据空间位移）。
            callout_x.append(value + (0.6 if is_max else -0.6))
            callouts.append(str(value))
            hjust.append(0.0 if is_max else 1.0)
    base = to_column_table(
        {
            "label": labels,
            "party": parties,
            "value": values,
            "callout_x": callout_x,
            "callout_label": callouts,
            "hjust": hjust,
        }
    )
    return ColumnTable(
        [
            ("label", _levels_column(labels, LEVELS)),
            ("party", base.column("party")),
            ("value", base.column("value")),
            ("callout_x", base.column("callout_x")),
            ("callout_label", base.column("callout_label")),
            ("hjust", base.column("hjust")),
        ]
    )


def _segments_table() -> ColumnTable:
    """连线数据：每议题一条 Dem → Rep 的横段。"""
    return ColumnTable(
        [
            ("label", _levels_column([LABELS[index] for index in ORDER], LEVELS)),
            ("dem", to_column_table({"dem": [float(DEM[index]) for index in ORDER]}).column("dem")),
            ("rep", to_column_table({"rep": [float(REP[index]) for index in ORDER]}).column("rep")),
        ]
    )


def _header_table() -> ColumnTable:
    """Dem / Rep 文字图例：最大差距行（Spirituality）上方 0.5（R 的 nudge_y = 0.5）。"""
    y = float(LEVELS.index(LABELS[HEADER_INDEX]) + 1) + 0.5
    return to_column_table(
        {
            "party": ["Dem", "Rep"],
            "value": [float(DEM[HEADER_INDEX]), float(REP[HEADER_INDEX])],
            "y": [y, y],
        }
    )


def _gap_table() -> ColumnTable:
    """间隔列数据：每议题一行；差距文本恒带 "+" 前缀（原页 paste0 口径）。"""
    labels = [LABELS[index] for index in ORDER]
    gap_labels = [
        f"+{abs(GAPS[index])}{'R' if REP[index] == MAXES[index] else 'D'}" for index in ORDER
    ]
    parties = ["R" if REP[index] == MAXES[index] else "D" for index in ORDER]
    base = to_column_table(
        {
            "label": labels,
            "gap_label": gap_labels,
            "party": parties,
            "zero": [0.0] * len(labels),
        }
    )
    return ColumnTable(
        [
            ("label", _levels_column(labels, LEVELS)),
            ("gap_label", base.column("gap_label")),
            ("party", base.column("party")),
            ("zero", base.column("zero")),
        ]
    )


def _gap_header_table() -> ColumnTable:
    """间隔列表头 "Diff"：x = 0 常量列，y = 顶行水平 + 0.5（R 的 nudge_y = 0.5）。"""
    y = float(LEVELS.index(LABELS[HEADER_INDEX]) + 1) + 0.5
    return to_column_table({"zero": [0.0], "y": [y]})


def build(metrics=None):
    """哑铃主图 + 间隔列，patchwork 并排（widths 45 : 7 近似原页 design area）。"""
    main = (
        ggplot(_long_table(), aes(x="value", y="label"))
        + geom_segment(
            data=_segments_table(),
            mapping=aes(x="dem", xend="rep", y="label", yend="label"),
            colour=LINE_COLOUR,
            linewidth=3.5,
        )
        + geom_point(aes(colour="party"), size=3)
        + geom_text(
            aes(x="callout_x", label="callout_label", colour="party", hjust="hjust"),
            size=3.25,
        )
        + geom_text(
            data=_header_table(),
            mapping=aes(x="value", y="y", label="party", colour="party"),
            fontface="bold",
            size=3.25,
        )
        + scale_colour_manual(values={"Dem": DEM_COLOUR, "Rep": REP_COLOUR}, name=None)
        + labs(x="%", y=None)
        + coord_cartesian(ylim=(1.0, 7.5))
        + scale_x_continuous(
            labels=lambda values: [f"{float(value):.0f}%" for value in values]
        )
        + theme_minimal()
        + theme(
            **{
                "legend.position": "none",
                "axis.text.y": element_text(colour="black"),
                "axis.text.x": element_text(colour="#989898"),
                "axis.title": element_blank(),
                "panel.grid": element_blank(),
            }
        )
    )
    gap = (
        ggplot(_gap_table(), aes(x="zero", y="label"))
        + geom_text(aes(label="gap_label", colour="party"), fontface="bold", size=3.25)
        + geom_text(
            data=_gap_header_table(),
            mapping=aes(x="zero", y="y"),
            label="Diff",
            fontface="bold",
            size=3.25,
        )
        + scale_colour_manual(values={"D": DEM_COLOUR, "R": REP_COLOUR}, name=None)
        + theme_void()
        + coord_cartesian(xlim=(-0.05, 0.05), ylim=(1.0, 7.5))
        + theme(
            **{
                "plot.margin": margin(0, 0, 0, 0),
                "panel.background": element_rect(fill=GAP_BG, colour=GAP_BG),
                "legend.position": "none",
            }
        )
    )
    figure = wrap_plots(main, gap, ncol=2) + plot_layout(widths=[45.0, 7.0])
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }