"""桑基图：能源消费的四级流向（R Graph Gallery「Sankey Diagram for energy consumption」复刻）。

源：https://r-graph-gallery.com/323-sankey-diagram-with-the-networkd3-library.html

原页是 networkD3 的交互式能源桑基图（可拖动节点、悬停看流量）。gallery 复刻
取同一种「source / target / value 连接数据框 → 桑基图」的输入与四级流向版式，
数据用确定性的能源流（内核 `examples/sil1209/sankey.py` 的 `plot_42` 同一条）：
煤 / 油 / 气 / 核 / 水 5 种来源 → 电力 / 炼化 / 直烧 3 种载体 → 工业 / 交通 /
住宅 / 商用 4 个部门 → 过程 / 出行 / 建筑 3 种终端，24 条连接共 320 单位，
级级平衡。

复刻口径：

- 输入就是 24 条 `(source, target, value)` 连接，逐值内联在 `ENERGY`；
- 布局走 `ggcore.layout.sankey.sankey_layout`（纯 numpy：最长路径分层 + 重心
  排序 + 流量带贝塞尔离散），节点宽 0.09、列内缝 0.02，x 铺满 [0, 1]；
- 画法只走现有图元：流量带 `geom_polygon`（alpha 0.5）、节点 `geom_rect`
  （白边 0.35）、标签 `geom_text`；`coord_fixed()` 锁比例；
- 四级共 15 个节点全部内嵌白色粗体标签（字号 2.1 mm）——四级版式每列节点
  都离开画布边缘，不存在行 40 三段版式「末列白字越界到白页」的问题，所以
  不需要外置标签槽；
- 原页的交互式拖动 / 悬停高亮不实现（gallery 是静态站）。

T3 降级口径：桑基节点 y 坐标与 R / networkD3 不逐点对齐（分层与排序算法不同），
只做几何断言 + 人工视觉签收（SIL-1248 report §4.1）。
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

#: 24 条连接（source, target, value）：四级 5 → 3 → 4 → 3，共 320 单位，级级平衡。
ENERGY = (
    ("Coal", "Electricity", 45.0),
    ("Coal", "Refined", 15.0),
    ("Coal", "Direct", 20.0),
    ("Oil", "Electricity", 10.0),
    ("Oil", "Refined", 75.0),
    ("Oil", "Direct", 15.0),
    ("Gas", "Electricity", 30.0),
    ("Gas", "Refined", 25.0),
    ("Gas", "Direct", 15.0),
    ("Nuclear", "Electricity", 40.0),
    ("Nuclear", "Direct", 10.0),
    ("Hydro", "Electricity", 20.0),
    ("Electricity", "Industry", 60.0),
    ("Electricity", "Residential", 50.0),
    ("Electricity", "Commercial", 35.0),
    ("Refined", "Transport", 80.0),
    ("Refined", "Industry", 35.0),
    ("Direct", "Industry", 15.0),
    ("Direct", "Residential", 20.0),
    ("Direct", "Commercial", 25.0),
    ("Industry", "Process", 110.0),
    ("Residential", "Buildings", 70.0),
    ("Commercial", "Buildings", 60.0),
    ("Transport", "Mobility", 80.0),
)

#: 15 个节点的配色（与内核复刻的「42」色板一致）。
PALETTE = {
    "Coal": "#264653",
    "Oil": "#C7522A",
    "Gas": "#66A182",
    "Nuclear": "#7B6D8D",
    "Hydro": "#3A86A8",
    "Electricity": "#E0A33B",
    "Refined": "#B07AA1",
    "Direct": "#937860",
    "Industry": "#4C72B0",
    "Transport": "#55A868",
    "Residential": "#DD8452",
    "Commercial": "#8172B3",
    "Process": "#3D5A80",
    "Buildings": "#B4654A",
    "Mobility": "#6A994E",
}

PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）；四级节点更密，比行 40 的 2.2 小一号。
FONT = 2.2

#: 5.9 × 4.4 英寸，与内核复刻同幅。
SIZE = [5.9, 4.4]


def _column(result, name: str) -> np.ndarray:
    return np.asarray(result.table.column(name).values)


def build():
    # 布局：节点铺满 x ∈ [0, 1]（四级版式无外置标签槽），节点宽 0.09、列内缝 0.02。
    result = sankey_layout(
        ENERGY,
        xlim=(0.0, 1.0),
        node_width=0.09,
        node_gap=0.02,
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
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 全部节点的中心内嵌白色粗体标签。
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
    plot = (
        plot
        + labs(title="Energy consumption by source, carrier, sector and end use")
        + theme(**{"plot.title": element_text(size=9.2, face="bold", hjust=0.0)})
    )
    return {"plot": plot, "size": SIZE}