"""SRplot 复刻：GO 三分类（BP/CC/MF）条形图（046）。

源：https://www.bioinformatics.com.cn/plot_basic_GO_term_bp_cc_mf_bar_plot_046_en
页面不公开源码，按页面内嵌 demo 数据与表单默认值还原。

数据是页面「demo」按钮内嵌的 30 行 × 3 列（GOterm / subgroup / Enrichment score），
浏览器编辑器不读磁盘，数值直接内联在下面。

口径（照页面表单默认值 + 示例图实测）：

- 图幅 8 × 6 in；Arial；三组按 BP → CC → MF 从顶到底（实为从左到右）排列；
- 颜色是 RColorBrewer Dark2 前三色（BP #1B9E77 / CC #D95F02 / MF #7570B3）；
- 三组之间各留一个空槽（2 个位置单位），条形宽度 0.82；
- GO term 旋转 74°、按组着色，分组框是同样 74° 的平行四边形（上沿贴 x 轴、
  下沿水平、左右两边沿 74° 斜下），框底下方是组名；
- y 轴 0–6.6、主刻度 1；图例在面板内右上角，三行方块 + 文本。

参考图是站点渲染器对同一份 IR 出的自产基线（`ci = false`）：页面只给 PNG，
没有 R/svglite 原件。示例 PNG（2400 × 1800 @300 dpi）的实测口径写进
`meta.toml` 的 notes。
"""

import math

from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_col,
    geom_path,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

SIZE = [8.0, 6.0]

#: 页面 demo 数据：30 行 × 3 列，行序即页面表格顺序（BP 10 → CC 10 → MF 10）。
ROWS = [
    ("single-organism metabolic process", "BP", 6.01),
    ("cellular response to stress", "BP", 5.24),
    ("phosphate-containing compound metabolic process", "BP", 5.00),
    ("cellular metabolic process", "BP", 4.96),
    ("phosphorus metabolic process", "BP", 4.93),
    ("nucleobase-containing compound catabolic process", "BP", 4.68),
    ("cellular response to stimulus", "BP", 4.59),
    ("positive regulation of protein metabolic process", "BP", 4.59),
    ("regulation of protein metabolic process", "BP", 4.58),
    ("aromatic compound catabolic process", "BP", 4.52),
    ("cytosol", "CC", 6.52),
    ("intracellular organelle lumen", "CC", 4.98),
    ("membrane-enclosed lumen", "CC", 4.85),
    ("organelle lumen", "CC", 4.81),
    ("vesicle", "CC", 4.61),
    ("membrane-bounded vesicle", "CC", 4.32),
    ("anchoring junction", "CC", 4.30),
    ("adherens junction", "CC", 4.18),
    ("extracellular organelle", "CC", 4.10),
    ("extracellular membrane-bounded organelle", "CC", 4.10),
    ("poly(A) RNA binding", "MF", 5.31),
    ("RNA binding", "MF", 3.77),
    ("protein phosphatase binding", "MF", 3.05),
    ("protein binding", "MF", 2.55),
    ("S100 protein binding", "MF", 2.55),
    ("phosphatase binding", "MF", 2.43),
    ("ubiquitin protein ligase binding", "MF", 2.41),
    ("small conjugating protein ligase binding", "MF", 2.41),
    ("enzyme binding", "MF", 2.34),
    ("structural constituent of muscle", "MF", 2.31),
]

#: 三组顺序与着色（页面表单默认 npg/Dark2 前三色）。
GROUPS = ["BP", "CC", "MF"]
COLOURS = {"BP": "#1B9E77", "CC": "#D95F02", "MF": "#7570B3"}
#: 框底的组名（页面示例图用全称）。
CATEGORY_NAMES = {
    "BP": "Biological process",
    "CC": "Cellular component",
    "MF": "Molecular function",
}

#: 位置：三组各 10 条、组间空一个槽（2 个位置单位）。
_POSITIONS = [float(index) for index in range(1, 11)]
_POSITIONS += [float(index) for index in range(12, 22)]
_POSITIONS += [float(index) for index in range(23, 33)]

BAR_WIDTH = 0.82
#: 图幅里面板占 468 × 411 pt（左右留白 86/22、上下 19/2），x 范围 33.5、
#: y 范围 14.3：一个 y 单位 = 28.74 pt、一个 x 单位 = 13.97 pt。示例图实测
#: 分组框斜边与水平线成 74°，折算成数据坐标每下探 1 个 y 单位左移 0.611 个
#: x 单位。框深取 7.0（比上游实测的 6.5 略深）：缩略图 `<img>` 走系统 sans，
#: DejaVu 下最长标签比 Roboto 宽约 15%，留出这点余量后不会压到组名。
X_SPAN = 33.5
FRAME_DEPTH = 7.0
FRAME_SKEW = FRAME_DEPTH * (411.0 / 14.3) / (468.0 / X_SPAN) / math.tan(
    math.radians(74.0)
)
X_LIMITS = (0.0, 33.5)
Y_LIMITS = (-7.7, 6.6)

#: 示例图实测：条形 48 px @300 dpi = 11.5 pt = 0.82 个位置单位；GO term 约
#: 8.4 pt（"cytosol" 长 101 px、"single-organism metabolic process" 长 545 px，
#: 站点侧由 Roboto 呈现；最长一条刚好落在框底上方）、刻度 10.5 pt、
#: y 轴标题 15.5 pt、组名 9.7 pt；图例文本约 10.2 pt，
#: 色块 85 × 30 px = 20.4 × 7.2 pt。
LABEL_SIZE_PT = 7.7
TICK_SIZE_PT = 10.5
TITLE_SIZE_PT = 15.5
CATEGORY_SIZE_PT = 9.7
LEGEND_SIZE_PT = 10.2
ROTATION = 74.0
#: 轴线 / 刻度 4 px @300 dpi = 0.96 pt；`geom_*` 的 linewidth 以 mm 计且内核
#: 落 SVG 时 ×2.1339 pt/mm，故 0.45 → 0.96 pt。分组框参考 2 px = 0.48 pt。
AXIS_WIDTH = 0.45
FRAME_WIDTH = 0.23

#: 参考图实测（576 × 432 pt 坐标系）：图例键 20.4 × 7.2 pt，行距 14.2 pt；
#: 三行键的左上角依次在 (495.6, 30.7)、(495.6, 44.9)、(495.6, 59.1)。
#: 面板原点 (86, 19)、x 单位 13.97 pt、y 单位 28.74 pt，折算成数据坐标。
LEGEND_X = (495.6 - 86.0) / 13.97
LEGEND_KEY_W = 20.4 / 13.97
LEGEND_KEY_H = 7.2 / 28.74
LEGEND_PITCH = 14.2 / 28.74
LEGEND_TOP = 6.6 - (30.7 - 19.0) / 28.74


def _group_rows(group):
    return [row for row in ROWS if row[1] == group]


def _frame(group):
    """一组的平行四边形：上沿贴 x 轴，左右边 74° 斜下，下沿水平。"""
    rows = _group_rows(group)
    start = _POSITIONS[ROWS.index(rows[0])] - BAR_WIDTH / 2
    end = _POSITIONS[ROWS.index(rows[-1])] + BAR_WIDTH / 2
    return to_column_table(
        {
            "x": [start, start - FRAME_SKEW, end - FRAME_SKEW, end],
            "y": [0.0, -FRAME_DEPTH, -FRAME_DEPTH, 0.0],
            "group": [group] * 4,
        }
    )


def _labels(group):
    rows = _group_rows(group)
    return to_column_table(
        {
            "x": [_POSITIONS[ROWS.index(row)] for row in rows],
            "y": [-0.05] * len(rows),
            "label": [row[0] for row in rows],
        }
    )


def build():
    table = to_column_table(
        {
            "x": _POSITIONS,
            "y": [row[2] for row in ROWS],
            "group": [row[1] for row in ROWS],
        }
    )
    ticks = to_column_table(
        {
            "x": [0.0, 0.21] * 7,
            "y": [float(value) for value in range(7) for _ in range(2)],
            "group": [str(value) for value in range(7) for _ in range(2)],
        }
    )
    #: 每根条中心下方一根 2.4 pt 的 x 轴刻度（参考图约 10 px @300 dpi）。
    x_ticks = to_column_table(
        {
            "x": [position for position in _POSITIONS for _ in range(2)],
            "y": [
                value
                for _ in _POSITIONS
                for value in (0.0, -2.4 / (411.0 / 14.3))
            ],
            "group": [str(index) for index in range(len(_POSITIONS)) for _ in range(2)],
        }
    )
    tick_labels = to_column_table(
        {
            "x": [-0.24] * 7,
            "y": [float(value) for value in range(7)],
            "label": [str(value) for value in range(7)],
        }
    )

    # 图层各自声明 mapping：文字层的 data 没有 `group` 列，避免继承全局 aes。
    p = ggplot(table)
    for group in GROUPS:
        p = p + geom_path(
            data=_frame(group),
            mapping=aes(x="x", y="y", group="group"),
            colour=COLOURS[group],
            linewidth=FRAME_WIDTH,
        )
    p = p + geom_col(
        mapping=aes(x="x", y="y", fill="group"), width=BAR_WIDTH, colour=None
    )
    p = p + scale_fill_manual(values=COLOURS, breaks=GROUPS)
    for group in GROUPS:
        p = p + geom_text(
            data=_labels(group),
            mapping=aes(x="x", y="y", label="label"),
            angle=ROTATION,
            hjust=1,
            vjust=1,
            colour=COLOURS[group],
            size=LABEL_SIZE_PT / 2.845276,
        )
    for group in GROUPS:
        rows = _group_rows(group)
        center = (
            _POSITIONS[ROWS.index(rows[0])] + _POSITIONS[ROWS.index(rows[-1])]
        ) / 2 - FRAME_SKEW
        p = p + geom_text(
            data=to_column_table(
                {"x": [center], "y": [-7.42], "label": [CATEGORY_NAMES[group]]}
            ),
            mapping=aes(x="x", y="y", label="label"),
            colour=COLOURS[group],
            size=CATEGORY_SIZE_PT / 2.845276,
        )
    p = p + theme_void(base_size=11)
    p = p + theme(
        **{
            "plot.margin": margin(19, 22, 2, 86),
            # 图例手工落位：内核的离散图例行高取 max(key, 文本行高) 且竖排
            # key.spacing 不生效（SIL-1159 审计），无法复刻 7.2 pt 键 + 7 pt 间隙。
            "legend.position": "none",
        }
    )
    # 面板范围交给 coord_cartesian：轴外文字（刻度、y 标题）需要留在数据里，
    # 由 clip="off" 画到面板外；用 scale_* 的 limits 会把这些行直接删掉。
    p = p + scale_x_continuous(expand=(0, 0))
    p = p + scale_y_continuous(expand=(0, 0), breaks=[])
    p = p + coord_cartesian(xlim=X_LIMITS, ylim=Y_LIMITS, clip="off")
    # 收掉 ggplot 的默认坐标轴，按示例图手动画左侧轴、刻度和标题。
    # y 轴用 geom_path 画两点：内核的 geom_segment 在 coord_cartesian 下会把
    # 端点再折一次 npc（SIL-1159 审计），只剩 0.52–1.0 一小段。
    p = p + geom_path(
        data=to_column_table({"x": [0.0, 0.0], "y": [0.0, 6.6], "group": ["y", "y"]}),
        mapping=aes(x="x", y="y", group="group"),
        colour="black",
        linewidth=AXIS_WIDTH,
    )
    p = p + geom_path(
        data=ticks,
        mapping=aes(x="x", y="y", group="group"),
        colour="black",
        linewidth=AXIS_WIDTH,
    )
    p = p + geom_path(
        data=x_ticks,
        mapping=aes(x="x", y="y", group="group"),
        colour="black",
        linewidth=AXIS_WIDTH,
    )
    # 横贯面板的黑 x 轴线最后画，盖住三条分组框的彩色上沿（与参考图一致）。
    p = p + geom_path(
        data=to_column_table(
            {"x": [0.0, X_SPAN], "y": [0.0, 0.0], "group": ["x", "x"]}
        ),
        mapping=aes(x="x", y="y", group="group"),
        colour="black",
        linewidth=AXIS_WIDTH,
    )
    for index, group in enumerate(GROUPS):
        top = LEGEND_TOP - LEGEND_PITCH * index
        p = p + geom_rect(
            data=to_column_table(
                {
                    "xmin": [LEGEND_X],
                    "xmax": [LEGEND_X + LEGEND_KEY_W],
                    "ymin": [top - LEGEND_KEY_H],
                    "ymax": [top],
                }
            ),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill=COLOURS[group],
            colour=None,
        )
        p = p + geom_text(
            data=to_column_table(
                {
                    "x": [LEGEND_X + LEGEND_KEY_W + 0.60],
                    "y": [top - LEGEND_KEY_H / 2],
                    "label": [group],
                }
            ),
            mapping=aes(x="x", y="y", label="label"),
            hjust=0,
            vjust=0.5,
            colour="black",
            size=LEGEND_SIZE_PT / 2.845276,
        )
    p = p + geom_text(
        data=tick_labels,
        mapping=aes(x="x", y="y", label="label"),
        hjust=1,
        vjust=0.5,
        colour="black",
        size=TICK_SIZE_PT / 2.845276,
    )
    p = p + geom_text(
        data=to_column_table({"x": [-1.7], "y": [3.3], "label": ["Enrichment score"]}),
        mapping=aes(x="x", y="y", label="label"),
        angle=90,
        hjust=0.5,
        vjust=0.5,
        colour="black",
        size=TITLE_SIZE_PT / 2.845276,
    )
    p = p + labs(x=None, y=None, fill=None)
    return {"plot": p, "size": SIZE}
