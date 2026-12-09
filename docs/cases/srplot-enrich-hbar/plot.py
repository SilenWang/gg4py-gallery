"""带 p 值渐变的横向富集条（SRplot 105 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_hbar_with_pvalue_color_plot_105_en
页面不公开源码，按页面内嵌 demo 数据（12 行 × 4 列：term / count / pvalue /
group）与页面输出图（`105_sample_data_en.xlsx` 内嵌输出图）还原：

- 条长 = count，横向；x 轴 `Counts` 固定 0–80，刻度 0/20/40/60/80，无两端留白；
- 颜色 = `-log10(pvalue)` 的连续色阶，Lab 插值 #0000FF（p 大）→ #FF0000（p 小）；
  右侧竖直色条，标题 `-log10(pvalue)`，三档刻度 2.6 / 2.8 / 3.0
  （即数据范围 2.5848–3.1985 的默认 breaks）；
- `group` 分三块（BP→CC→MF），strip 在右侧、竖排文字，各块等高；
- y 轴条目按 P/FDR 小→大从上往下排。上游把排好序的因子水平整体反转后作 y 轴，
  同值的并列项因此也跟着反转：`taxis` 在 `chemotaxis` 之上、
  `embryonic viscerocranium morphogenesis` 在
  `regulation of blood volume by renin-angiotensin` 之上（逐行对照输出图确认）；
- 图内无标题（上游输出图顶部是空白），所以这里也不加。

布局说明：内核的分面 `free_y` 在离散 y 上不裁剪水平、在连续 y 上不裁剪 breaks，
块内条会被压到面板一隅；这里改用**单面板 + 数值位置手工分块**——三块各自
一圈 1.2 pt 黑框、块间留 0.6 个条距，strip 用矩形 + 竖排文字画在面板右侧。
y 轴标签由 `scale_y_continuous(breaks, labels)` 钉住，不依赖字母序。

12 行数据全部内联：浏览器编辑器没有磁盘，数据只能写在源码里。
"""

import math

from ggcore.plot import (
    aes,
    annotate,
    geom_col,
    geom_rect,
    ggplot,
    guide_colourbar,
    labs,
    scale_fill_gradient,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_text, margin, theme
from ggcore.units import unit
from ggio.frame import to_column_table

#: 输出图 7.0 × 5.0 in（页面表单默认），相对尺寸与内嵌输出图一致。
SIZE = [7.0, 5.0]

#: 显示顺序即输出图从上到下的顺序：第一项在最上。
#: 上游按 P/FDR 升序排序后把因子水平整体反转，ties 因此成对反转。
ROWS = (
    ("defense response to virus", 14, 0.000633109, "BP"),
    ("taxis", 30, 0.000709891, "BP"),
    ("chemotaxis", 30, 0.000709891, "BP"),
    ("Vitamin digestion and absorption", 7, 0.001055697, "BP"),
    ("DNA dealkylation", 4, 0.001107496, "CC"),
    ("response to virus", 17, 0.00156416, "CC"),
    ("embryonic viscerocranium morphogenesis", 3, 0.001633093, "CC"),
    ("regulation of blood volume by renin-angiotensin", 3, 0.001633093, "CC"),
    ("immune system process", 77, 0.002190928, "MF"),
    ("positive regulation of macrophage differentiation", 3, 0.002204063, "MF"),
    ("response to external stimulus", 68, 0.002432746, "MF"),
    ("positive regulation of epithelial cell proliferation", 10, 0.002601625, "MF"),
)

#: 每块 4 条的 y 位置与块的上下框（块间留 0.6 个条距，块高 3.9）。
GROUPS = ("BP", "CC", "MF")
GROUP_BASE = {"MF": 0.0, "CC": 4.1, "BP": 8.2}
GROUP_FRAMES = {"MF": (-0.45, 3.45), "CC": (3.65, 7.55), "BP": (7.75, 11.65)}
#: 每块内自上而下的 4 个位置（相对块底）。
SLOTS = (3.0, 2.0, 1.0, 0.0)

#: 每行（从上到下）的 y 位置：块内序号 × 1 + 块基址。
Y_POSITIONS = tuple(
    GROUP_BASE[row[3]] + SLOTS[index % 4] for index, row in enumerate(ROWS)
)
#: 标签按 y 值升序（最低一行在前）。
LABEL_ORDER = tuple(
    sorted(zip(Y_POSITIONS, (row[0] for row in ROWS), strict=True))
)
TERM_BREAKS = tuple(position for position, _ in LABEL_ORDER)
TERM_LABELS = tuple(term for _, term in LABEL_ORDER)

#: x 轴范围按输出图：条 0–80，右侧多留 4 格放 strip。
COUNTS_LIMITS = (0.0, 84.0)
COUNTS_BREAKS = (0, 20, 40, 60, 80)
STRIP_XMIN = 81.0
STRIP_XMAX = 84.0

#: 颜色映射 -log10(pvalue)：色条两端取自页面表单的默认色（#0000FF / #FF0000），
#: 小 p（更显著）偏红、大 p 偏蓝。
COLOURS = ("#0000FF", "#FF0000")


def _frames():
    return to_column_table(
        {
            "xmin": [0.0 for _ in GROUPS],
            "xmax": [80.0 for _ in GROUPS],
            "ymin": [GROUP_FRAMES[name][0] for name in GROUPS],
            "ymax": [GROUP_FRAMES[name][1] for name in GROUPS],
        }
    )


def build():
    table = to_column_table(
        {
            "xmin": [0.0 for _ in ROWS],
            "xmax": [float(row[1]) for row in ROWS],
            "ymin": [position - 0.45 for position in Y_POSITIONS],
            "ymax": [position + 0.45 for position in Y_POSITIONS],
            "neglog10p": [-math.log10(row[2]) for row in ROWS],
        }
    )
    strip_centres = [
        (GROUP_FRAMES[name][0] + GROUP_FRAMES[name][1]) / 2 for name in GROUPS
    ]
    p = (
        ggplot(
            table,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="neglog10p"),
        )
        # 条高 0.9：上游条高 / 类别间距 ≈ 0.91；geom_rect 按数值 y 位置画横条。
        + geom_rect()
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            data=_frames(),
            fill=None,
            colour="#000000",
            linewidth=1.2,
            inherit_aes=False,
        )
        # strip：灰色底 + 竖排 group 名（面板右侧，annotate 不参与标度训练，
        # 不会被 0–80 的 x 范围裁掉）。
        + annotate(
            "rect",
            xmin=[STRIP_XMIN] * len(GROUPS),
            xmax=[STRIP_XMAX] * len(GROUPS),
            ymin=[GROUP_FRAMES[name][0] for name in GROUPS],
            ymax=[GROUP_FRAMES[name][1] for name in GROUPS],
            fill="#D9D9D9",
            colour=None,
        )
        + annotate(
            "text",
            x=[STRIP_XMIN + (STRIP_XMAX - STRIP_XMIN) / 2] * len(GROUPS),
            y=strip_centres,
            label=list(GROUPS),
            angle=90,
            size=8.0 / 2.845,
            colour="#1A1A1A",
        )
        + scale_x_continuous(
            limits=COUNTS_LIMITS, breaks=COUNTS_BREAKS, expand=(0, 0)
        )
        + scale_y_continuous(
            breaks=TERM_BREAKS,
            labels=TERM_LABELS,
            limits=(-0.45, 11.65),
            expand=(0, 0),
        )
        + scale_fill_gradient(
            low=COLOURS[0],
            high=COLOURS[1],
            name="-log10(pvalue)",
            guide=guide_colourbar(
                barwidth=unit(14, "pt"),
                barheight=unit(78, "pt"),
                frame_colour=None,
            ),
        )
        + labs(x="Counts", y=None)
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                "panel.grid.minor": element_blank(),
                "axis.text": element_text(size=8.0, colour="#4D4D4D"),
                "axis.title": element_text(size=10.2),
                "plot.margin": margin(t=2, r=2, b=9, l=16),
            }
        )
    )
    return {"plot": p, "size": SIZE}
