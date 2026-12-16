"""网络图：任意输入形态（R Graph Gallery「Network chart with R and igraph from any type of input」复刻）。

源：https://r-graph-gallery.com/257-input-formats-for-network-charts.html

原页教「同一张网络可以从邻接矩阵 / 边表 / literal list 等任意输入建图」，
用 igraph 从不同输入建同一张图。gallery 复刻沿用「两种输入、同一布局、
并排对照」的教学点，数据与布局换成内核 `examples/sil1209/layout_network.py`
的 `plot_51` 同一条：

- 网络是确定性的 16 节点人物网络（《悲惨世界》人物，边权是叙事强度）；
- 左面板输入是边表（source / target / weight 三列），右面板输入是同一张
  图的对称邻接矩阵（同一对节点取最大边权，与无向语义一致）——两边建出的
  图逐边相同，FR 布局也相同，对照的是「输入形态」而不是结果；
- 原页的 literal list / incurrence matrix 等其余输入形态内核布局层
  不需要区分（`network_graph` 只吃边表 + 权重），以两个面板收口教学点；
- 半径口径与内核复刻一致：`geom_point` 的绘制直径（mm）先换算成布局单位
  半径再传给 `network_layout(node_radius=...)`；节点按 Seine / ABC 两个
  社会圈层上色，标签白色内嵌；
- 组合走 `{"gtable": …}` 契约（`wrap_plots` 的 `Patchwork` 没有 layers，
  出图前折成 gtable，与 `gallery-network-layouts` 同一路径）。

T3 降级口径（SIL-1248 report §4.1）：力导向解不唯一，节点位置不与
igraph / R Graph Gallery 逐点对齐，只做几何不变量（不重叠 / 边端点）
断言 + 站点渲染器基线 + 人工视觉签收。

布局在 `ggcore.layout.network`，画图只走现有 geom，不新增 geom、不改 IR / 渲染器。
"""

import numpy as np
from ggcore.composition import plot_layout, wrap_plots
from ggcore.layout.network import network_graph, network_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_linewidth_identity,
    scale_size_identity,
    theme_void,
)
from ggcore.theme import element_text, margin, theme
from ggio.frame import to_column_table

#: 16 个节点（《悲惨世界》人物）。
NAMES = (
    "Valjean",
    "Javert",
    "Fantine",
    "Cosette",
    "Marius",
    "Thenardier",
    "Eponine",
    "Gavroche",
    "Enjolras",
    "Combeferre",
    "Courfeyrac",
    "Feuilly",
    "Bahorel",
    "Bossuet",
    "Joly",
    "Grantaire",
)

#: 两个社会圈层：Seine 一侧与 ABC 朋友会（节点填色按圈层）。
GROUPS = {
    "Valjean": "Seine",
    "Javert": "Seine",
    "Fantine": "Seine",
    "Cosette": "Seine",
    "Marius": "Seine",
    "Thenardier": "Seine",
    "Eponine": "Seine",
    "Gavroche": "Seine",
    "Enjolras": "ABC",
    "Combeferre": "ABC",
    "Courfeyrac": "ABC",
    "Feuilly": "ABC",
    "Bahorel": "ABC",
    "Bossuet": "ABC",
    "Joly": "ABC",
    "Grantaire": "ABC",
}

#: `(source, target, weight)`：带权无向边（权重是叙事强度）——输入形态一。
LINKS = (
    ("Valjean", "Javert", 3.0),
    ("Valjean", "Fantine", 2.0),
    ("Valjean", "Cosette", 4.0),
    ("Valjean", "Marius", 1.5),
    ("Valjean", "Thenardier", 1.0),
    ("Valjean", "Gavroche", 1.0),
    ("Javert", "Thenardier", 1.0),
    ("Javert", "Cosette", 1.0),
    ("Fantine", "Cosette", 3.0),
    ("Fantine", "Thenardier", 2.0),
    ("Cosette", "Marius", 4.0),
    ("Marius", "Eponine", 2.5),
    ("Marius", "Enjolras", 2.0),
    ("Thenardier", "Eponine", 3.0),
    ("Thenardier", "Gavroche", 2.0),
    ("Eponine", "Gavroche", 2.0),
    ("Enjolras", "Combeferre", 3.0),
    ("Enjolras", "Courfeyrac", 2.5),
    ("Enjolras", "Feuilly", 2.0),
    ("Enjolras", "Bahorel", 1.5),
    ("Enjolras", "Bossuet", 1.5),
    ("Enjolras", "Joly", 1.5),
    ("Enjolras", "Grantaire", 1.5),
    ("Combeferre", "Courfeyrac", 2.0),
    ("Combeferre", "Feuilly", 1.5),
    ("Courfeyrac", "Bossuet", 1.5),
    ("Bahorel", "Bossuet", 1.0),
    ("Bossuet", "Joly", 2.5),
    ("Joly", "Grantaire", 1.0),
    ("Feuilly", "Bahorel", 1.0),
    ("Gavroche", "Bahorel", 0.5),
)

GROUP_FILL = {"Seine": "#4C72B0", "ABC": "#DD8452"}
INK = "#222222"
EDGE = "#B9C0C7"

#: 10 × 4.6 英寸两列后的单面板宽（半径换算用，与内核复刻同值）。
PANEL_WIDTH_IN = 4.2
#: 节点绘制直径（mm）。
NODE_SIZE_MM = 3.4
#: 面板内的标签字号（mm）。
LABEL_SIZE = 1.8

#: 两个面板的标题（输入形态）。
INPUT_TITLES = {
    "edge-list": "Input: edge list",
    "matrix": "Input: adjacency matrix",
}

#: 画布尺寸（英寸，与内核复刻同幅）。
SIZE = [9.6, 4.6]


def _adjacency():
    """对称权重矩阵：同一对节点取最大边权（与无向语义一致）——输入形态二。"""
    index = {name: position for position, name in enumerate(NAMES)}
    matrix = np.zeros((len(NAMES), len(NAMES)), dtype=np.float64)
    for source, target, weight in LINKS:
        left = index[source]
        right = index[target]
        matrix[left, right] = max(matrix[left, right], weight)
        matrix[right, left] = max(matrix[right, left], weight)
    return matrix


def _edges_from_matrix(matrix):
    """对称权重矩阵 → 上三角边表 + 权重。"""
    rows, cols = np.nonzero(np.triu(matrix, k=1))
    edges = [(int(row), int(col)) for row, col in zip(rows, cols, strict=True)]
    weights = [float(matrix[row, col]) for row, col in edges]
    return edges, weights


def _panel(result, *, kind: str) -> ggplot:
    """一个输入形态的面板：边 + 节点 + 白色内嵌标签 + 标题。"""
    nodes = result.table
    labels = nodes.column("label").values.tolist()
    node_frame = {
        "x": nodes.column("x").values,
        "y": nodes.column("y").values,
        "label": labels,
        "fill": [GROUP_FILL[GROUPS[label]] for label in labels],
        "size_mm": np.full(len(NAMES), NODE_SIZE_MM, dtype=np.float64),
    }
    edges = result.layers["edges"]
    weights = edges.column("weight").values
    edge_frame = {
        "x": edges.column("x").values,
        "y": edges.column("y").values,
        "xend": edges.column("xend").values,
        "yend": edges.column("yend").values,
        # 线宽 ∝ 边权（identity 标度，不再二次变换）。
        "width": 0.45 + 0.35 * (weights / float(weights.max())),
    }
    return (
        ggplot(
            to_column_table(edge_frame),
            aes(x="x", y="y", xend="xend", yend="yend", linewidth="width"),
        )
        + geom_segment(colour=EDGE, lineend="round")
        + geom_point(
            data=to_column_table(node_frame),
            mapping=aes(x="x", y="y", fill="fill", size="size_mm"),
            inherit_aes=False,
            shape=21,
            colour="white",
            stroke=0.8,
        )
        + scale_fill_manual(values={colour: colour for colour in GROUP_FILL.values()})
        + scale_size_identity()
        + scale_linewidth_identity()
        + coord_fixed()
        + theme_void()
        + labs(title=INPUT_TITLES[kind])
        + theme(
            **{
                "plot.title": element_text(size=9.5, face="bold", colour=INK, hjust=0.0),
                "plot.margin": margin(3.0, 3.0, 3.0, 3.0),
                "legend.position": "none",
            }
        )
        + geom_text(
            data=to_column_table(node_frame),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=LABEL_SIZE,
            colour="white",
        )
    )


def build(metrics=None):
    # 绘制直径（mm）→ 布局单位半径：面板宽 = 1 个归一化单位。
    panel_pt = PANEL_WIDTH_IN * 72.0
    radii = np.full(len(NAMES), NODE_SIZE_MM / 2.0 * (72.0 / 25.4) / panel_pt)
    panels = []
    # 输入形态一：边表。
    edge_graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
    )
    result = network_layout(edge_graph, layout="fr", node_radius=radii)
    panels.append(_panel(result, kind="edge-list"))
    # 输入形态二：同一张图的对称邻接矩阵（上三角取回边表，逐边相同）。
    edges, edge_weights = _edges_from_matrix(_adjacency())
    matrix_graph = network_graph(NAMES, edges, weights=edge_weights)
    result = network_layout(matrix_graph, layout="fr", node_radius=radii)
    panels.append(_panel(result, kind="matrix"))
    figure = wrap_plots(*panels, ncol=2) + plot_layout(guides="collect")
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }