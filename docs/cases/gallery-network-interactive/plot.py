"""交互网络图的静态首帧：FR 布局的 16 节点网络（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/network-interactive.html
（页面标题「Interactive network chart with R」，networkD3 htmlwidgets）。

原页教的是 `networkD3::simpleNetwork()` 的**交互**网络图（悬停 / 拖动节点、
滚轮缩放）。gallery 是纯静态 IR 站点，没有 D3 / htmlwidgets 运行时，交互不在
可交付范围——按 SIL-1248 report §4.1 的 T3 降级口径（交互例 → 静态首帧），
这里画的是同一主题的第一帧：一张力导向（Fruchterman–Reingold）布局的网络图，
交互能力（拖动 / 悬停 / 缩放）在 `meta.notes` 里说明为降级项。

数据与内核 `examples/sil1209/layout_network.py` 的 `plot_52()` 同一条
（该脚本在 gg4py v0.1.2 上 render+check 通过）：

- 网络是确定性的 16 节点人物网络（《悲惨世界》人物，边权是叙事强度），
  分 Seine / ABC 两个社会圈层上色；
- 布局走内核 `ggcore.layout.network.network_layout`（FR），力导向 / 应力解
  不唯一，节点位置不与 networkD3 / igraph 逐点对齐，只做几何不变量断言
  （不重叠 / 边端点）+ 人工视觉签收；
- 半径口径与内核复刻一致：`geom_point` 的绘制直径（mm）先换算成布局单位
  半径再传给 `network_layout(node_radius=...)`，「中心距 ≥ 半径和」与
  「画出来两圆不重叠」是同一件事；
- 边走 `geom_segment`（线宽 ∝ 边权，identity 标度）、节点走 `geom_point`
  （shape 21 填充圆 + 白描边）、标签 `geom_text` 白色内嵌。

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

#: 单面板宽（10 in 画幅的单图默认面板宽，半径换算用，与内核复刻同值）。
PANEL_WIDTH_IN = 5.4
#: 节点绘制直径（mm），与内核 `plot_52` 的 `FIXED_SIZE_MM[52]` 同值。
NODE_SIZE_MM = 4.8
#: 节点标签字号（mm）。
LABEL_SIZE = 2.4

#: 6.4 × 5.2 英寸，与内核复刻同幅。
SIZE = [6.4, 5.2]


def build():
    graph = network_graph(
        NAMES,
        [(source, target) for source, target, _ in LINKS],
        weights=[weight for _, _, weight in LINKS],
    )
    # 绘制直径（mm）→ 布局单位半径：面板宽 = 1 个归一化单位。
    panel_pt = PANEL_WIDTH_IN * 72.0
    radii = np.full(len(NAMES), NODE_SIZE_MM / 2.0 * (72.0 / 25.4) / panel_pt)
    result = network_layout(graph, layout="fr", node_radius=radii)

    nodes = result.table
    labels = nodes.column("label").values.tolist()
    node_frame = {
        "x": nodes.column("x").values,
        "y": nodes.column("y").values,
        "label": labels,
        "fill": [GROUP_FILL[GROUPS[label]] for label in labels],
        "size_mm": np.full(len(NAMES), NODE_SIZE_MM),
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
        + labs(title="Interactive network (static first frame)")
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