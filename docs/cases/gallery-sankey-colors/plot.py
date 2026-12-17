"""桑基图：自定义节点配色，流量按源节点着色（R Graph Gallery「Customize colors in Sankey Diagram」复刻）。

源：https://r-graph-gallery.com/322-custom-colours-in-sankey-diagram.html

原页是 networkD3 交互桑基图的配色教学：``colourScale`` 传一个
``d3.scaleOrdinal()`` 的 Javascript 对象，按节点名给每个节点一色（另有
``NodeGroup`` / ``LinkGroup`` 按组上色）。gallery 复刻取同一种输入
（source / target / value 三列连接数据框）与同一个教学点「每个节点一色」，
数据与版式沿用行 40 的确定性能源流（内核 `examples/sil1209/sankey.py` 的
`plot_41` 同一条）：煤炭 / 天然气 / 石油 → 电力 / 热力 → 工业 / 家庭 /
交通，三段各 150 单位，入出平衡。

复刻口径：

- 输入就是 12 条 `(source, target, value)` 连接，逐值内联在 `ENERGY`；
  与行 40（`gallery-sankey-basic`）同一份数据、同一套布局参数；
- 布局走 `ggcore.layout.sankey.sankey_layout`（纯 numpy：最长路径分层 +
  重心排序 + 流量带贝塞尔离散）；
- 与行 40 的差别只在配色与透明度：8 个节点各给一色（原页教学点的
  「per-node colour scale」），流量带按源节点着色、`alpha = 0.5`；
- 画法只走现有图元：流量带 `geom_polygon`、节点 `geom_rect`（白边 0.35）、
  标签 `geom_text`；`coord_fixed()` 锁比例；
- 标签排版照内核复刻：前两列节点居中内嵌白色粗体字，末列节点右缘贴着流量场
  右边界，白色内嵌字会越到白页上，所以末列标签放右侧标签槽（深色字、左对齐）；
- x 标度右界 1.07 = 布局右界 0.87 + 标签槽，保证末列标签不裁切；
- 原页的交互式悬停高亮不实现（gallery 是静态站）。

T3 降级口径：networkD3 的 `colourScale` 可按链路给逐链路色板，本例与内核
口径一致不做逐链路色板（流量按源节点着色）；桑基节点 y 坐标与 R /
networkD3 不逐点对齐（分层与排序算法不同），只做几何断言 + 人工视觉签收
（SIL-1248 report §4.1）。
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

#: 12 条连接（source, target, value）：三段各 150 单位，入出平衡。
ENERGY = (
    ("Coal", "Electricity", 40.0),
    ("Coal", "Heat", 20.0),
    ("Gas", "Electricity", 35.0),
    ("Gas", "Heat", 15.0),
    ("Oil", "Electricity", 15.0),
    ("Oil", "Heat", 25.0),
    ("Electricity", "Industry", 40.0),
    ("Electricity", "Homes", 30.0),
    ("Electricity", "Transport", 20.0),
    ("Heat", "Industry", 15.0),
    ("Heat", "Homes", 20.0),
    ("Heat", "Transport", 25.0),
)

#: 自定义节点配色（与内核复刻的「41」色板一致）：每个节点一色，
#: 流量带按源节点着色。
PALETTE = {
    "Coal": "#1B3A4B",
    "Gas": "#2A9D8F",
    "Oil": "#E76F51",
    "Electricity": "#F4A261",
    "Heat": "#8E7DBE",
    "Industry": "#3D5A80",
    "Homes": "#EE6C4D",
    "Transport": "#5B8C5A",
}

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 4.8 × 3.6 英寸，与内核复刻同幅。
SIZE = [4.8, 3.6]


def _column(result, name: str) -> np.ndarray:
    return np.asarray(result.table.column(name).values)


def build():
    # 布局：节点铺在 x ∈ [0, 0.87]（右侧留标签槽），节点宽 0.10、列内缝 0.025。
    result = sankey_layout(
        ENERGY,
        xlim=(0.0, 0.87),
        node_width=0.10,
        node_gap=0.025,
        labels={},
    )
    bands = result.layer("bands")
    nodes = result.table
    # 底图：流量带（fill 按链路两端的节点名之一上色）+ 节点矩形。
    plot = (
        ggplot(bands, aes(x="x", y="y", group="group", fill="key"))
        + geom_polygon(colour=PAPER, linewidth=0.0, alpha=0.5)
        + geom_rect(
            data=nodes,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="name"),
            inherit_aes=False,
            colour=PAPER,
            linewidth=0.35,
        )
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.07), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 内嵌标签：除末列外的节点中心白色粗体字。
    layer_of = _column(result, "layer").astype(int)
    last = int(result.meta["n_layers"]) - 1
    inside = {
        "x": _column(result, "x")[layer_of != last].tolist(),
        "y": _column(result, "y")[layer_of != last].tolist(),
        "label": _column(result, "label")[layer_of != last].tolist(),
    }
    plot = plot + geom_text(
        data=to_column_table(inside),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        size=FONT,
        colour=PAPER,
        fontface="bold",
    )
    # 外置标签：末列节点右缘 + 0.012 的标签槽里，深色字左对齐。
    outside = {
        "x": (_column(result, "xmax")[layer_of == last] + 0.012).tolist(),
        "y": _column(result, "y")[layer_of == last].tolist(),
        "label": _column(result, "label")[layer_of == last].tolist(),
    }
    plot = plot + geom_text(
        data=to_column_table(outside),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        size=FONT - 0.2,
        colour=INK,
        hjust=0.0,
    )
    plot = (
        plot
        + labs(title="Custom colours per node (flows inherit the source)")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}