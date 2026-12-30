"""桑基图：四个就诊阶段的患者状态流转（SBIM Graph Gallery「Sankey diagram with ggsankey」复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/sankey_plot/ggsankey_plot.html

原页教学「就诊阶段 × 患者状态 → 桑基图」：ggsankey::make_long 把宽表（每行一个
患者、每列一个阶段的状态）拉成长表，geom_sankey 画节点矩形 + 流量带，
fill 按节点类别上色，流量半透明，theme_sankey 收掉坐标轴与图例。页面共 3 张
图（含不同流量 alpha 的变体）。gallery 复刻主图：Inclusion → M3 → M6 → M12
四个就诊阶段，状态有 Enrolled / Response / Stable / Discontinued 四种，
Discontinued 是终端节点（不再流出）。

复刻口径：

- make_long 的长表输入等价于直接的 (source, target, value) 连接表，15 条连接
  逐值内联在 `FLOWS`；
- 节点名取「阶段#状态」（如 `M3#Response`），同一状态在不同阶段不撞名；
  `labels` 把显示名映射回纯状态名（每列只标状态）；阶段名 Inclusion / M3 /
  M6 / M12 放各列下方 y = 0.033（布局 y 铺 [0.07, 1.0] 留出下沿标签槽）；
- 配色在数据侧给同一状态跨列同色（Response / Stable / Discontinued / Enrolled
  四色），流量带按来源节点（fill="key"）上色，与 geom_sankey 的
  aes(fill = node) 语义一致；
- theme_sankey 无内核实对应物，用 theme_void + 关图例手调；
- 数据是复刻示意数据（非原页数据）：Inclusion 入组 240 人，状态逐级守恒
  流转（M3 共 240 → M6 共 204 → M12 共 170），离线生成后内联，不用内置数据集。

T3 降级口径：节点分层 / 排序与 ggsankey 不逐点一致（内核是重心排序），
流量带是贝塞尔离散而非 ggsankey 的样条带；原页另外两张 alpha 变体图不复刻。
"""

import numpy as np
from ggcore.layout.sankey import sankey_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

#: 15 条连接（source, target, value）：四阶段 1 → 3 → 3 → 3，共 240 人、级级守恒。
FLOWS = (
    # Inclusion → M3：入组 240 人分流。
    ("Inclusion#Enrolled", "M3#Response", 128.0),
    ("Inclusion#Enrolled", "M3#Stable", 76.0),
    ("Inclusion#Enrolled", "M3#Discontinued", 36.0),
    # M3 → M6：Discontinued 是终端节点，不再流出。
    ("M3#Response", "M6#Response", 88.0),
    ("M3#Response", "M6#Stable", 26.0),
    ("M3#Response", "M6#Discontinued", 14.0),
    ("M3#Stable", "M6#Response", 10.0),
    ("M3#Stable", "M6#Stable", 46.0),
    ("M3#Stable", "M6#Discontinued", 20.0),
    # M6 → M12：同上。
    ("M6#Response", "M12#Response", 76.0),
    ("M6#Response", "M12#Stable", 16.0),
    ("M6#Response", "M12#Discontinued", 6.0),
    ("M6#Stable", "M12#Response", 8.0),
    ("M6#Stable", "M12#Stable", 44.0),
    ("M6#Stable", "M12#Discontinued", 20.0),
)

#: 节点显示名：「阶段#状态」→ 纯状态名（同一状态跨列同名）。
LABELS = {
    "Inclusion#Enrolled": "Enrolled",
    "M3#Response": "Response",
    "M3#Stable": "Stable",
    "M3#Discontinued": "Discontinued",
    "M6#Response": "Response",
    "M6#Stable": "Stable",
    "M6#Discontinued": "Discontinued",
    "M12#Response": "Response",
    "M12#Stable": "Stable",
    "M12#Discontinued": "Discontinued",
}

#: 10 个节点的配色：同一状态跨列同色（键是「阶段#状态」节点名）。
PALETTE = {
    "Inclusion#Enrolled": "#8896AB",
    "M3#Response": "#2E8B57",
    "M3#Stable": "#4682B4",
    "M3#Discontinued": "#CD5C5C",
    "M6#Response": "#2E8B57",
    "M6#Stable": "#4682B4",
    "M6#Discontinued": "#CD5C5C",
    "M12#Response": "#2E8B57",
    "M12#Stable": "#4682B4",
    "M12#Discontinued": "#CD5C5C",
}

#: 四列的阶段名（画布下沿的列标签）。
STAGES = ("Inclusion", "M3", "M6", "M12")

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 5.9 × 4.4 英寸，与四级桑基复刻（gallery-sankey-energy）同幅。
SIZE = [5.9, 4.4]


def _column(result, name: str) -> np.ndarray:
    return np.asarray(result.table.column(name).values)


def build():
    # 布局：x 铺 [0, 1]、y 铺 [0.07, 1.0]（下沿留阶段名列的槽），节点宽 0.09、缝 0.02。
    result = sankey_layout(
        FLOWS,
        xlim=(0.0, 1.0),
        ylim=(0.07, 1.0),
        node_width=0.09,
        node_gap=0.02,
        labels=LABELS,
    )
    bands = result.layer("bands")
    nodes = result.table
    # 底图：流量带（fill 按来源节点名上色）+ 节点矩形。
    plot = (
        ggplot(bands, aes(x="x", y="y", group="group", fill="key"))
        + geom_polygon(colour=PAPER, linewidth=0.0, alpha=0.55)
        + geom_rect(
            data=nodes,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="name"),
            inherit_aes=False,
            colour=PAPER,
            linewidth=0.35,
        )
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 节点内嵌白色粗体状态名（最小节点约占 10% 高，字号 2.1 mm 放得下）。
    inside = {
        "x": _column(result, "x").tolist(),
        "y": _column(result, "y").tolist(),
        "label": _column(result, "label").tolist(),
    }
    plot = plot + geom_text(
        data=to_column_table(inside),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        size=FONT - 0.1,
        colour=PAPER,
        fontface="bold",
    )
    # 阶段名：各列节点中心、画布下沿。
    x = _column(result, "x")
    layer_of = _column(result, "layer").astype(int)
    stages = {"x": [], "y": [], "label": []}
    for layer, name in enumerate(STAGES):
        stages["x"].append(float(x[layer_of == layer].mean()))
        stages["y"].append(0.033)
        stages["label"].append(name)
    plot = plot + geom_text(
        data=to_column_table(stages),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        size=FONT - 0.2,
        colour=INK,
        fontface="bold",
        vjust=0.5,
    )
    plot = (
        plot
        + labs(title="Patient status flow across visit stages: inclusion, M3, M6, M12")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}