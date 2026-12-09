"""带 p 值渐变的横向富集条（SRplot 105 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_hbar_with_pvalue_color_plot_105_en
页面不公开源码，按页面内嵌 demo 数据（12 行 × 4 列：term / count / pvalue /
group）与页面输出图（`105_sample_data_en.xlsx` 内嵌输出图）还原：

- 条长 = count，横向；x 轴 `Count` 固定 0–80，刻度 0/20/40/60/80、次刻度每 10 一条，
  两端不留白；条长按 面板宽 / 80 线性映射；
- 颜色 = `-log10(pvalue)` 的连续色阶，Lab 插值 #0000FF（p 大）→ #FF0000（p 小）；
  右侧竖直色条，标题 `- log10(Pvalue)`，三档刻度 2.6 / 2.8 / 3.0
  （即数据范围 2.5848–3.1985 的默认 breaks）；
- `group` 分三块（BP→CC→MF），strip 在面板右侧、竖排文字、1 pt 边框、与面板框共边，
  宽 = 面板宽的 10.4%；
- y 轴条目按 P/FDR 小→大从上往下排。上游把排好序的因子水平整体反转后作 y 轴，
  同值的并列项因此也跟着反转：`taxis` 在 `chemotaxis` 之上、
  `embryonic viscerocranium morphogenesis` 在
  `regulation of blood volume by renin-angiotensin` 之上（逐行对照输出图确认）；
- 图内无标题（上游输出图顶部是空白），所以这里也不加。

版式按上游输出图的比例重排（上游右图 164×359 px）：

- 面板高 / 宽 = 2.19（y 范围 12.2 个行距单位 × 行距 / 面板宽 0.18）；
- 块高 = 4.0 个行距、块间 0.10 个行距（上游折算 3.97 与 0.205，间隙取小值以把
  面板纵横比压在 2.2 以内）；
- 条高 0.92 个行距（上游 27/29.2）；
- strip 宽 8.32 个 x 单位 = 面板宽的 10.4%，从面板右缘（x = 80）起、1 pt 黑框。

布局说明：内核的分面 `free_y` 在离散 y 上不裁剪水平、在连续 y 上不裁剪 breaks，
块内条会被压到面板一隅；这里改用**单面板 + 数值位置手工分块**——三块各自
一圈 1 pt 黑框、strip 用矩形 + 竖排文字画在 x = 80 之外，靠
`coord_cartesian(clip = "off")` 让它落在面板裁剪框外（scale 仍是 0–80，
面板视口因此也是纯绘图区，面板宽高比与 strip 占比按同一基准量）。
y 轴标签由 `scale_y_continuous(breaks, labels)` 钉住，不依赖字母序。

12 行数据全部内联：浏览器编辑器没有磁盘，数据只能写在源码里。
"""

import math

from ggcore.plot import (
    aes,
    annotate,
    coord_cartesian,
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

#: 输出尺寸按上游单图口径（上游整图 725×441 是左右两图并排，单图约 362×441 px）；
#: 本图留出更宽的 y 轴标签区，取 6.0 × 5.0 in。
SIZE = [6.371, 5.0]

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

#: 每块 4 条。块高 4.0 个行距、块间 0.10 个行距（上游 3.97 / 0.205 行距）。
GROUPS = ("BP", "CC", "MF")
BLOCK_HEIGHT = 4.0
BLOCK_GAP = 0.10
GROUP_BASE = {"MF": 0.0, "CC": 4.10, "BP": 8.20}
GROUP_FRAMES = {
    name: (GROUP_BASE[name] - 0.5, GROUP_BASE[name] - 0.5 + BLOCK_HEIGHT)
    for name in GROUPS
}
#: 每块内自上而下的 4 个位置（相对块底），间距 = 1 个行距。
SLOTS = (3.0, 2.0, 1.0, 0.0)
#: 条半高：条高 0.92 个行距（上游 27 / 29.2）。
BAR_HALF = 0.46
#: y 总范围 = 三块 + 两个间隙 = 12.2 个行距；面板高 / 宽 = 12.2 × 0.18 = 2.196。
Y_LIMITS = (-0.5, 11.705)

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

#: x 轴范围按输出图：条 0–80，刻度 0/20/40/60/80（次刻度每 10 一条）。
COUNTS_LIMITS = (0.0, 80.0)
COUNTS_BREAKS = (0, 20, 40, 60, 80)
#: strip 宽 = 面板宽的 10.4%（上游 17 / 163），从面板右缘 x = 80 起。
STRIP_WIDTH = COUNTS_LIMITS[1] * 0.104
STRIP_XMIN = COUNTS_LIMITS[1]
STRIP_XMAX = COUNTS_LIMITS[1] + STRIP_WIDTH

#: 颜色映射 -log10(pvalue)：色条两端取自页面表单的默认色（#0000FF / #FF0000），
#: 小 p（更显著）偏红、大 p 偏蓝。
COLOURS = ("#0000FF", "#FF0000")


def _frames():
    return to_column_table(
        {
            "xmin": [COUNTS_LIMITS[0] for _ in GROUPS],
            "xmax": [COUNTS_LIMITS[1] for _ in GROUPS],
            "ymin": [GROUP_FRAMES[name][0] for name in GROUPS],
            "ymax": [GROUP_FRAMES[name][1] for name in GROUPS],
        }
    )


def build():
    table = to_column_table(
        {
            "xmin": [COUNTS_LIMITS[0] for _ in ROWS],
            "xmax": [float(row[1]) for row in ROWS],
            "ymin": [position - BAR_HALF for position in Y_POSITIONS],
            "ymax": [position + BAR_HALF for position in Y_POSITIONS],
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
        + geom_rect()
        # 三块各一圈 1 pt 黑框（上游块框 1 px）。
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            data=_frames(),
            fill=None,
            colour="#000000",
            linewidth=0.47,
            inherit_aes=False,
        )
        # strip：灰底 + 1 pt 黑框 + 竖排 group 名，画在面板右缘之外，
        # coord_cartesian(clip = "off") 让它不被面板裁剪框切掉。
        + annotate(
            "rect",
            xmin=[STRIP_XMIN] * len(GROUPS),
            xmax=[STRIP_XMAX] * len(GROUPS),
            ymin=[GROUP_FRAMES[name][0] for name in GROUPS],
            ymax=[GROUP_FRAMES[name][1] for name in GROUPS],
            fill="#DADADA",
            colour="#000000",
            linewidth=0.47,
        )
        + annotate(
            "text",
            x=[STRIP_XMIN + STRIP_WIDTH / 2] * len(GROUPS),
            y=strip_centres,
            label=list(GROUPS),
            angle=90,
            size=8.0 / 2.845,
            colour="#1A1A1A",
        )
        + scale_x_continuous(breaks=COUNTS_BREAKS, expand=(0, 0))
        + scale_y_continuous(
            breaks=TERM_BREAKS,
            labels=TERM_LABELS,
            limits=Y_LIMITS,
            expand=(0, 0),
        )
        + scale_fill_gradient(
            low=COLOURS[0],
            high=COLOURS[1],
            name="- log10(Pvalue)",
            guide=guide_colourbar(
                barwidth=unit(14, "pt"),
                barheight=unit(78, "pt"),
                frame_colour=None,
            ),
        )
        + labs(x="Count", y=None)
        + coord_cartesian(xlim=COUNTS_LIMITS, clip="off")
        + theme_bw()
        + theme(
            **{
                "panel.border": element_blank(),
                # 上游是离散 y，没有水平网格线；竖直方向主网格 20、次网格每 10。
                "panel.grid.major.y": element_blank(),
                "panel.grid.minor.y": element_blank(),
                # 次网格保留（theme_bw 默认 = 主网格半线宽），主网格仍是 20。
                # 图例白底会压住 CC 块 strip 的右 4.5 pt，去掉它（图例内容本身在界内）。
                "legend.background": element_blank(),
                "axis.text": element_text(size=8.0, colour="#4D4D4D"),
                "axis.title": element_text(size=10.2),
                "plot.margin": margin(t=2, r=22, b=9, l=16),
            }
        )
    )
    return {"plot": p, "size": SIZE}
