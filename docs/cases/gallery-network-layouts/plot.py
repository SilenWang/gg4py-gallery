"""网络图：同一张网络的四种布局（R Graph Gallery「Network graph layouts with R and igraph」复刻）。

源：https://r-graph-gallery.com/247-network-chart-layouts.html

原页 R（igraph）用一张**无种子**的 20×20 随机邻接矩阵
（`matrix(sample(0:1, 400, replace = TRUE, prob = c(0.8, 0.2)), nrow = 20)`），
`par(mfrow = c(2, 2))` 并排画 sphere / circle / random / fruchterman.reingold
四种布局。gallery 复刻沿用「一张网络、2×2 并排四种布局」的版式，数据与布局
换成内核 `examples/sil1209/layout_network.py` 的 `plot_46` 同一条：

- 网络是确定性的 16 节点人物网络（《悲惨世界》人物，边权是叙事强度），
  分 Seine / ABC 两个社会圈层上色——原页随机矩阵无法复现，也不携带信息；
- 四种布局取内核已实现的 FR（Fruchterman–Reingold）/ KK（Kamada–Kawai）/
  circle / layered（Sugiyama），对应原页「换 layout 参数换布局」的教学点；
- 半径口径与内核复刻一致：`geom_point` 的绘制直径（mm）先换算成布局单位
  半径再传给 `network_layout(node_radius=...)`，「中心距 ≥ 半径和」与
  「画出来两圆不重叠」是同一件事；
- 边走 `geom_segment`（线宽 ∝ 边权，identity 标度）、节点走 `geom_point`
  （shape 21 填充圆 + 白描边）、标签 `geom_text` 白色内嵌；
- 组合走 `{"gtable": …}` 契约：`wrap_plots` 的 `Patchwork` 不是 ggplot 对象，
  没有 layers，出图前折成 gtable（与内核 sil1209 组合 case 同一条路径）；
- T3 降级口径：力导向 / 应力解不唯一，节点位置不与 igraph / R Graph Gallery
  逐点对齐，只做几何不变量断言（不重叠 / 边端点）+ 人工视觉签收
  （SIL-1248 report §4.1）；原页的 random / sphere 布局内核未实现，
  以 layered 顶替第 4 格。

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

GROUP_FILL = {"Seine": "#4C72B0", "ABC": "#DD8452"}
INK = "#222222"
EDGE = "#B9C0C7"

#: 10 × 7.6 英寸两列后的单面板宽（半径换算用，与内核复刻同值）。
PANEL_WIDTH_IN = 4.3
#: 节点绘制直径（mm）。
NODE_SIZE_MM = 3.6
#: 2×2 面板的标签字号（mm）。
LABEL_SIZE = 1.9

#: 四种布局的格子标题（与内核复刻同文案）。
LAYOUT_TITLES = {
    "fr": "Fruchterman–Reingold",
    "kk": "Kamada–Kawai",
    "circle": "Circle",
    "layered": "Layered (Sugiyama)",
}

#: 10.0 × 7.6 英寸，与内核复刻同幅。
SIZE = [10.0, 7.6]


def _panel(result, *, kind: str) -> ggplot:
    """一个布局格子：边 + 节点 + 白色内嵌标签 + 标题。"""
    nodes = result.table
    labels = nodes.column("label").values.tolist()
    node_frame = {
        "x": nodes.column("x").values,
        "y": nodes.column("y").values,
        "label": labels,
        "fill": [GROUP_FILL[GROUPS[label]] for label in labels],
    }
    edges = result.layers["edges"]
    weights = np.asarray(edges.column("weight").values)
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
            mapping=aes(x="x", y="y", fill="fill"),
            inherit_aes=False,
            shape=21,
            size=NODE_SIZE_MM,
            colour="white",
            stroke=0.8,
        )
        + scale_fill_manual(values={colour: colour for colour in GROUP_FILL.values()})
        + scale_linewidth_identity()
        + coord_fixed()
        + theme_void()
        + labs(title=LAYOUT_TITLES[kind])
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
    return plot


def build(metrics=None):
    graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
    )
    # 绘制直径（mm）→ 布局单位半径：面板宽 = 1 个归一化单位。
    panel_pt = PANEL_WIDTH_IN * 72.0
    radii = np.full(len(NAMES), NODE_SIZE_MM / 2.0 * (72.0 / 25.4) / panel_pt)
    panels = []
    for kind in ("fr", "kk", "circle", "layered"):
        result = network_layout(graph, layout=kind, node_radius=radii)
        panels.append(_panel(result, kind=kind))
    figure = wrap_plots(*panels, ncol=2) + plot_layout(guides="collect")
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }