"""网络图：节点大小按连接数缩放（R Graph Gallery「Network with node size based on edge number」复刻）。

源：https://r-graph-gallery.com/251-network-with-node-size-based-on-edges-number.html

原页用 igraph 的 `degree()` 传给 `vertex.size`，让连接多的节点更大。
gallery 复刻沿用「节点大小 ∝ 度数」的教学点，数据与布局换成内核
`examples/sil1209/layout_network.py` 的 `plot_50` 同一条：

- 网络是确定性的 16 节点人物网络（《悲惨世界》人物，边权是叙事强度），
  原页的无种子随机图无法复现，也不携带信息；
- 节点绘制直径（mm）= 2.4 + 5.2 × √(度数 / 最大度数)：开方压住最大节点的
  体量，小度数节点仍可见（与内核复刻同式）；
- 布局同样是 FR（Fruchterman–Reingold），但图的顶点权重（`sizes = 度数 + 1`）
  参与布局斥力——大节点占据更多空间，半径口径因此按各自的绘制直径逐个
  换算后传给 `network_layout(node_radius=...)`，「中心距 ≥ 半径和」与
  「画出来两圆不重叠」是同一件事；
- 节点统一主色 #4C72B0（本例的信息层是大小，不是颜色），白描边，
  标签白色内嵌；边走 `geom_segment`（identity 标度线宽）。

T3 降级口径（SIL-1248 report §4.1）：力导向解不唯一，节点位置不与
igraph / R Graph Gallery 逐点对齐，只做几何不变量（不重叠 / 边端点）
断言 + 站点渲染器基线 + 人工视觉签收。

布局在 `ggcore.layout.network`，画图只走现有 geom，不新增 geom、不改 IR / 渲染器。
"""

import numpy as np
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

#: `(source, target, weight)`：带权无向边（权重是叙事强度）。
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

#: 本例的信息层是大小不是颜色：节点统一主色。
NODE_FILL = "#4C72B0"
INK = "#222222"
EDGE = "#B9C0C7"

#: 单面板宽（英寸，半径换算用，与内核复刻同值）。
PANEL_WIDTH_IN = 5.4
#: 标签字号（mm）。
LABEL_SIZE = 2.1

#: 画布尺寸（英寸，与内核复刻同幅）。
SIZE = [6.4, 5.2]


def build():
    graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
    )
    degrees = graph.degrees()
    # 绘制直径（mm）：2.4 + 5.2 × √(度数 / 最大度数)，与内核复刻同式。
    scaled = degrees / max(float(degrees.max()), 1.0)
    size_mm = 2.4 + 5.2 * np.sqrt(scaled)
    # 布局斥力按顶点权重（度数 + 1）加权：大节点占据更多空间。
    layout_graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
        sizes=degrees + 1.0,
    )
    # 绘制直径（mm）→ 布局单位半径：面板宽 = 1 个归一化单位。
    panel_pt = PANEL_WIDTH_IN * 72.0
    radii = size_mm / 2.0 * (72.0 / 25.4) / panel_pt
    result = network_layout(layout_graph, layout="fr", node_radius=radii)

    nodes = result.table
    labels = nodes.column("label").values.tolist()
    node_frame = {
        "x": nodes.column("x").values,
        "y": nodes.column("y").values,
        "label": labels,
        "fill": [NODE_FILL for _ in NAMES],
        "size_mm": size_mm,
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
    plot = (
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
        + scale_fill_manual(values={NODE_FILL: NODE_FILL})
        + scale_size_identity()
        + scale_linewidth_identity()
        + coord_fixed()
        + theme_void()
        + labs(title="Node size by degree")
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
    return {"plot": plot, "size": list(SIZE)}