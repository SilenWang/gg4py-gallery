"""SRplot 复刻：相关性点线图（correlation dot line plot，054）。

源：https://www.bioinformatics.com.cn/plot_basic_corrlation_dot_line_054_en
页面不公开源码，按页面内嵌 demo 数据（21 行 × 3 列）与表单默认值还原。
demo 数据：细胞名 / 相关系数 r / p 值（054_corrlation_dot_line_en.xlsx）。

口径（照页面表单默认值 + 示例图实测）：

- 图幅 8 × 6 in；标题取 demo 表头第一列 `GRB11`（表单 `title fontsize = 20`），
  居中于面板上方。
- 点线图：每条记录一根从 0 拉到 r 的黑线（示例 PNG 实测线宽 2 px：
  x=330 处只有 y=51–52 两行暗像素），末端一个点；r > 0 向右、r < 0 向左
  （「left is for negative, right is for positive」）。
- 点大小映射 |r|（「the larger, the bigger absolute value」），`scale_size_area`
  面积映射，最大 4.6 mm（示例图实测最大点直径约 13 px），图例 4 档
  0.2 / 0.4 / 0.6 / 0.8（示例图尺寸图例 4 个点）。
- 点颜色映射 p 值：表单三色 lower #00FF00 / middle #000000 / higher #FF0000，
  midpoint 0.5 —— p 越小越绿、p 越大越红（示例图 p=0.002 纯绿、p=0.826 偏红）；
  色条 8 档 0.1…0.8、8 × 88 px（示例 PNG 的色条 y 77–165）。
- p 值文本与 x 轴刻度同字号（12 pt；示例图 `0.002` 与 `0.2` 的字形带同为
  14 px 高），在面板右侧一列逐行标出、左对齐，起点 x = 1.105（面板右界
  464 pt 外 20 pt，对齐示例 PNG 的 484 − 464）；用 `coord_cartesian(clip = "off")`
  画到面板外（R 的同一做法）。
- x 轴范围按示例 PNG 的刻度反推（不是表单默认的 −1…1）：
  8 个刻度 −0.4 / −0.2 / 0 / 0.2 / … / 1.0 的中心落在 x = 197 / 235.5 / 273.5 /
  311.5 / 349.5 / 387.5 / 425.5 / 464（间距 38.14 px），
  即 190.7 px/单位、0 在 x = 273.3；面板左界 164 px → (164 − 273.3) / 190.7
  = −0.573，右界 464 px → 1.0。若按表单默认 −1…1 铺满 300 px 面板，
  0.2 的间距会是 30 px（与实测 38.14 px 不符），r = −0.5 的点也会落在
  x = 189 而非实测 178。故取 xlim = (−0.575, 1.0)。
- 连线用 `geom_linerange(xmin = 0, xmax = r)`：内核 53fe6b85 的 `geom_segment`
  在多行时会把端点二次变换（见 srplot-horizontal-lollipop-066 的实测），
  linerange 是横向区间的正确入口。

数据全部内联，浏览器编辑器不读磁盘。
"""

from ggcore.plot import (
    aes,
    annotate,
    coord_cartesian,
    geom_linerange,
    geom_point,
    geom_text,
    ggplot,
    guide_colourbar,
    labs,
    scale_colour_gradient2,
    scale_size_area,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_text, margin, theme
from ggcore.units import unit
from ggio.frame import to_column_table

SIZE = [8.0, 6.0]

#: 页面 demo 数据（054_corrlation_dot_line_en.xlsx）：21 行 × 3 列。
#: 字段顺序：细胞名 / Correlation coefficient (r) / pvalue。行序即页面表格顺序，
#: 第一行 NK cells resting 在图的最上面。
ROWS = [
    ("NK cells resting", 0.70, 0.002),
    ("T cells naive", 0.65, 0.018),
    ("Macrophages M0", 0.60, 0.052),
    ("T cells memory activated", 0.55, 0.084),
    ("B cells naive", 0.50, 0.240),
    ("Mast cells resting", 0.40, 0.296),
    ("Neutrophils", 0.30, 0.489),
    ("T cells gamma delta", 0.20, 0.709),
    ("T cells CD4 memory resting", 0.10, 0.783),
    ("T cells regulatory Tregs", -0.10, 0.826),
    ("Dendritic cells resting", -0.20, 0.485),
    ("Plasma cells", -0.22, 0.267),
    ("Macrophages M2", -0.24, 0.246),
    ("B cells memory", -0.25, 0.244),
    ("Monocytes", -0.30, 0.191),
    ("T cells CD8", -0.35, 0.160),
    ("Mast cells activated", -0.37, 0.150),
    ("T cells follicular helper", -0.40, 0.148),
    ("Eosinophis", -0.45, 0.135),
    ("NK cells activated", -0.48, 0.088),
    ("Macrophages M1", -0.50, 0.031),
]

TYPES = [row[0] for row in ROWS]
COUNT = len(ROWS)

#: 数值 y：第一条在最上面（离散轴字母序与行序不一致，钉数值位置）。
POSITIONS = [float(COUNT - index) for index in range(COUNT)]

#: p 值文本列（面板右侧、x 轴上限之外），`clip = "off"` 画到面板外。
LABEL_X = 1.105


def data():
    return to_column_table(
        {
            "pos": POSITIONS,
            "zero": [0.0] * COUNT,
            "r": [row[1] for row in ROWS],
            "abs_r": [abs(row[1]) for row in ROWS],
            "pvalue": [row[2] for row in ROWS],
        }
    )


def labels():
    return to_column_table(
        {
            "pos": POSITIONS,
            "x_text": [LABEL_X] * COUNT,
            "label": [f"{row[2]:.3f}" for row in ROWS],
        }
    )


def build():
    p = (
        ggplot(data(), aes(x="r", y="pos"))
        + geom_linerange(
            mapping=aes(xmin="zero", xmax="r"),
            colour="black",
            linewidth=0.94,
        )
        + geom_point(aes(size="abs_r", colour="pvalue"))
        + geom_text(
            data=labels(),
            mapping=aes(x="x_text", y="pos", label="label"),
            hjust=0.0,
            size=4.22,
            colour="black",
        )
        + scale_size_area(
            max_size=4.92,
            limits=(0.0, 0.8),
            breaks=[0.2, 0.4, 0.6, 0.8],
            name="Correlation",
        )
        + scale_colour_gradient2(
            low="#00FF00",
            mid="#000000",
            high="#FF0000",
            midpoint=0.5,
            breaks=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
            name="pvalue",
            guide=guide_colourbar(
                nbin=8,
                barwidth=unit(8, "pt"),
                barheight=unit(88, "pt"),
                frame_colour=None,
            ),
        )
        + scale_x_continuous(
            breaks=[-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            expand=(0, 0),
        )
        + scale_y_continuous(
            breaks=POSITIONS,
            labels=TYPES,
            limits=(0.4, 22.8),
            expand=(0, 0),
        )
        + coord_cartesian(xlim=(-0.575, 1.0), ylim=(0.4, COUNT + 0.6), expand=False, clip="off")
        # 标题：内核的 plot.title 把锚点钉在 box 左边界（hjust=0.5 只偏移
        # 半个文本宽），无法居中于面板；改用 annotate 放在面板上方，
        # x 取面板中心（xlim 中点 0.2125）、y 在数据上限之上。
        + annotate(
            "text",
            x=0.2125,
            y=22.4,
            label="GRB11",
            size=7.03,
            colour="black",
        )
        + labs(x="Correlation coefficient (r)", y=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid.major.y": element_blank(),
                # 示例图只有 0.2 的主网格（7 条竖线），没有 0.1 次网格。
                "panel.grid.minor.x": element_blank(),
                "axis.text": element_text(size=12),
                "axis.title.x": element_text(size=20),
                "legend.position": "right",
                # 两个图例的标题 11 pt 会把 legend 列撑宽，白色底板（画在
                # p 值文本之后）压住 p 列末位数字；示例 PNG 的图例标题实测
                # 约 9 pt（"Correlation" 宽 50 px），降到 9 pt 后底板左缘回到
                # 525.5 pt，p 列右缘 513.5 之外留出空白。
                "legend.title": element_text(size=9),
                # p 值列占的是面板右侧那条缝，图例要再往右让开（R 的
                # legend.box.spacing 同一入口）。
                "legend.box.spacing": unit(2.13, "cm"),
                # 图例盒左内边距归零（其余保留默认 5.5pt）：列左缘再右移
                # 5.5pt，把 p 值列（右缘 513.5）与底板之间的空白拉到约 12pt。
                "legend.margin": margin(5.5, 5.5, 5.5, 0),
                # 示例 PNG 里 pvalue 色条在 y 74–166、Correlation 尺寸图例的
                # 键在 y 255–311：两块之间隔约 74 px。legend.spacing.y 拉开
                # 两块的距离，legend.justification 的 y 把整组定位到参考位置
                # （实测色条 74–162、尺寸图例键 252–313）。
                "legend.spacing.y": unit(59, "pt"),
                "legend.justification": (0.5, 0.74),
                # 面板位置对齐示例 PNG：左界 164 px、右界 464 px（宽 300 px）、
                # 顶边 30 px（上方留出 20 pt 标题行）。
                "plot.margin": margin(t=30, r=1, b=5.5, l=11.5),
            }
        )
    )
    return {"plot": p, "size": SIZE}
