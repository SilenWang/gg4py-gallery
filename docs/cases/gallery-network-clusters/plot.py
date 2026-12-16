"""网络图：聚类结果可视化（R Graph Gallery「Clustering result visualization with network diagram」复刻）。

源：https://r-graph-gallery.com/250-correlation-network-with-igraph.html

原页用 igraph 把 mtcars 的相关矩阵（阈值 0.995）画成网络并按 cyl 着色。
gallery 复刻沿用「网络图看聚类结构」的教学点，数据与布局换成内核
`examples/sil1209/layout_network.py` 的 `plot_49` 同一条：

- 网络是确定性的 16 节点人物网络（《悲惨世界》人物，边权是叙事强度），
  原页的相关矩阵 + 阈值抽样无跨语言等价，也不携带社团信息；
- 「聚类结果」用固定的 4 社团划分（A–D）着色，不在示例里做社区发现；
  社团内边加宽（0.35 + 0.35 × 边权），跨社团边收成细线（0.25），
  边色统一浅灰 #C9CDD3，让色块成为第一视觉层；
- 只给度数最高的 6 个节点贴名字（社团图的重点在色块而不是文字），
  其余节点不标注——与内核复刻一致；
- 布局是 FR（Fruchterman–Reingold），半径口径与内核复刻一致：
  `geom_point` 的绘制直径（mm）先换算成布局单位半径再传给
  `network_layout(node_radius=...)`，「中心距 ≥ 半径和」与「画出来两圆
  不重叠」是同一件事；
- 边走 `geom_segment`（identity 标度线宽），节点走 `geom_point`
  （shape 21 填充圆 + 白描边），标签 `geom_text`。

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

#: 「聚类结果」：固定的 4 社团划分（不在示例里做社区发现）。
CLUSTERS = {
    "Valjean": "A",
    "Javert": "A",
    "Fantine": "B",
    "Cosette": "B",
    "Marius": "B",
    "Thenardier": "C",
    "Eponine": "C",
    "Gavroche": "C",
    "Enjolras": "D",
    "Combeferre": "D",
    "Courfeyrac": "D",
    "Feuilly": "D",
    "Bahorel": "D",
    "Bossuet": "D",
    "Joly": "D",
    "Grantaire": "D",
}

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

CLUSTER_FILL = {
    "A": "#4C72B0",
    "B": "#DD8452",
    "C": "#55A868",
    "D": "#C44E52",
}
INK = "#222222"
#: 社团图的边统一浅灰，粗细区分社团内 / 跨社团。
EDGE = "#C9CDD3"

#: 单面板宽（英寸，半径换算用，与内核复刻同值）。
PANEL_WIDTH_IN = 5.4
#: 节点绘制直径（mm）。
NODE_SIZE_MM = 4.6
#: 度数前 6 节点的标签字号（mm）。
LABEL_SIZE = 2.1
#: 只标注度数最高的这几个节点。
LABELLED = 6

#: 画布尺寸（英寸，与内核复刻同幅）。
SIZE = [6.4, 5.2]


def build():
    graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
    )
    degrees = graph.degrees()
    # 绘制直径（mm）→ 布局单位半径：面板宽 = 1 个归一化单位。
    panel_pt = PANEL_WIDTH_IN * 72.0
    radii = np.full(len(NAMES), NODE_SIZE_MM / 2.0 * (72.0 / 25.4) / panel_pt)
    result = network_layout(graph, layout="fr", node_radius=radii)

    nodes = result.table
    labels = nodes.column("label").values.tolist()
    node_frame = {
        "x": nodes.column("x").values,
        "y": nodes.column("y").values,
        "fill": [CLUSTER_FILL[CLUSTERS[label]] for label in labels],
        "size_mm": np.full(len(NAMES), NODE_SIZE_MM, dtype=np.float64),
    }
    edges = result.layers["edges"]
    pairs = np.column_stack(
        [
            edges.column("from").values.astype(np.int64),
            edges.column("to").values.astype(np.int64),
        ]
    )
    # 社团内边加宽（随边权），跨社团边收成细线。
    edge_weights = edges.column("weight").values
    width_list = []
    for index in range(len(pairs)):
        left = labels[int(pairs[index][0])]
        right = labels[int(pairs[index][1])]
        same = CLUSTERS[left] == CLUSTERS[right]
        width_list.append((0.35 + 0.35 * float(edge_weights[index])) if same else 0.25)
    widths = np.asarray(width_list, dtype=np.float64)
    edge_frame = {
        "x": edges.column("x").values,
        "y": edges.column("y").values,
        "xend": edges.column("xend").values,
        "yend": edges.column("yend").values,
        "width": widths,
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
        + scale_fill_manual(values={colour: colour for colour in CLUSTER_FILL.values()})
        + scale_size_identity()
        + scale_linewidth_identity()
        + coord_fixed()
        + theme_void()
        + labs(title="Clustering result on the network")
        + theme(
            **{
                "plot.title": element_text(size=9.5, face="bold", colour=INK, hjust=0.0),
                "plot.margin": margin(3.0, 3.0, 3.0, 3.0),
                "legend.position": "none",
            }
        )
    )
    # 只给度数最高的 6 个节点贴名字，社团图的重点在色块而不是文字。
    top = set(np.argsort(-degrees, kind="stable")[:LABELLED].tolist())
    label_frame = {
        "x": [float(nodes.column("x").values[index]) for index in sorted(top)],
        "y": [float(nodes.column("y").values[index]) for index in sorted(top)],
        "label": [labels[index] for index in sorted(top)],
    }
    return {
        "plot": plot
        + geom_text(
            data=to_column_table(label_frame),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=LABEL_SIZE,
            colour=INK,
        ),
        "size": list(SIZE),
    }