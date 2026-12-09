"""SRplot 复刻：相关性点线图（correlation dot line plot，054）。

源：https://www.bioinformatics.com.cn/plot_basic_corrlation_dot_line_054_en
页面不公开源码，按页面内嵌 demo 数据（21 行 × 3 列）与表单默认值还原。
demo 数据：细胞名 / 相关系数 r / p 值（054_corrlation_dot_line_en.xlsx）。

口径（照页面表单默认值 + 示例图实测）：

- 图幅 8 × 6 in；点线图：每条记录一根从 0 拉到 r 的黑线（实测线宽约 2 px），
  末端一个点；
  r > 0 向右、r < 0 向左（「left is for negative, right is for positive」）。
- 点大小映射 |r|（「the larger, the bigger absolute value」），`scale_size_area`
  面积映射，最大 4.6 mm（示例图实测最大点直径约 13 px）。
- 点颜色映射 p 值：表单三色 lower #00FF00 / middle #000000 / higher #FF0000，
  midpoint 0.5 —— p 越小越绿、p 越大越红（示例图 p=0.002 纯绿、p=0.826 偏红）。
- p 值文本（`p text fontsize = 8`）在面板右侧一列，逐行标出，左对齐；x 轴
  上限之外，用 `coord_cartesian(clip = "off")` 画到面板外（R 的同一做法）。
- x 轴范围照示例图实测：min(r) 外扩 15%（−0.5 → −0.575）、上限 1.0（给 p 值
  文本留位置），刻度 0.2 一格；x 轴标题 "Correlation coefficient (r)"。
- 连线用 `geom_linerange(xmin = 0, xmax = r)`：内核 53fe6b85 的 `geom_segment`
  在多行时会把端点二次变换（见 srplot-horizontal-lollipop-066 的实测），
  linerange 是横向区间的正确入口。

数据全部内联，浏览器编辑器不读磁盘。
"""

from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_linerange,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_colour_gradient2,
    scale_size_area,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_text, theme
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
LABEL_X = 1.03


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
            linewidth=1.5,
        )
        + geom_point(aes(size="abs_r", colour="pvalue"))
        + geom_text(
            data=labels(),
            mapping=aes(x="x_text", y="pos", label="label"),
            hjust=0.0,
            size=2.8,
            colour="black",
        )
        + scale_size_area(max_size=4.6, breaks=[0.2, 0.4, 0.6], name="Correlation")
        + scale_colour_gradient2(
            low="#00FF00",
            mid="#000000",
            high="#FF0000",
            midpoint=0.5,
            name="pvalue",
        )
        + scale_x_continuous(
            breaks=[-0.4, -0.2, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            expand=(0, 0),
        )
        + scale_y_continuous(
            breaks=POSITIONS,
            labels=TYPES,
            expand=(0, 0),
        )
        + coord_cartesian(xlim=(-0.575, 1.0), ylim=(0.4, COUNT + 0.6), clip="off")
        + labs(x="Correlation coefficient (r)", y=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid.major.y": element_blank(),
                "axis.text": element_text(size=12),
                "axis.title.x": element_text(size=20),
                "legend.position": "right",
                # p 值列占的是面板右侧那条缝，图例要再往右让开（R 的
                # legend.box.spacing 同一入口）。
                "legend.box.spacing": unit(1.2, "cm"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
