"""桑基 + 点图组合：DEG 流向通路的富集图（SRplot「sankey + dot plot」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_go_pathway_sankey_dot_plot_121_en

SRplot 页面的图型名就叫「sankey + dot plot」：左侧桑基图展示富集结果的从属
结构，右侧点图（气泡大小 = 基因数、颜色 = p / FDR）。教学点是「一张 5 列富集
结果表 → 桑基 + 点图并排」。页面不公开源码，复刻数据与版式取内核
`examples/sil1209/sankey.py` 的 `plot_154` 同一条（SIL-1224 的证据实跑）：

- 左 panel 是冲积图：DEG 方向（Up / Down）→ 聚类（C1–C3）→ KEGG 通路，
  93 个基因、12 条连接（各列入出平衡）；布局走
  `ggcore.layout.sankey.alluvial_layout`（`order="input"` 锁定输入顺序），
  画法只走现有 `geom_polygon`（流量带）/ `geom_rect`（节点）/ `geom_text`；
- 右 panel 是富集点图：9 条通路，x = GeneRatio、点大小 = 基因数
  （`scale_size_continuous`）、点颜色 = p.adjust（`scale_colour_gradient`），
  `theme_minimal` + 右侧图例；
- 组合走 `wrap_plots(..., nrow=1) + plot_layout(widths=(2.35, 1.0))`，
  `Patchwork` 不是 ggplot 对象、没有 layers，出图前折成 gtable
  （与 `gallery-network-layouts` 同一条 `{"gtable": …}` 契约路径）。

T3 降级口径：SRplot 页面无源码，在线工具的桑基分层 / 排序与本页不逐点对齐；
只做几何断言 + 站点渲染器基线 + 人工视觉签收（SIL-1248 report §4.1）。
"""

import numpy as np
from ggcore.composition import plot_layout, wrap_plots
from ggcore.layout.sankey import alluvial_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_point,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_colour_gradient,
    scale_fill_manual,
    scale_size_continuous,
    scale_x_continuous,
    scale_y_continuous,
    scale_y_discrete,
    theme_minimal,
    theme_void,
)
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

#: 行 154 的冲积输入：DEG 方向 → 聚类 → 通路（93 个基因；12 条连接，
#: 与内核 `examples/sil1209/sankey.py` 的 `DEG_LONG` 同一条）。
DEG_LONG = {
    "group": ["Up"] * 6 + ["Down"] * 6,
    "cluster": ["C1", "C1", "C2", "C2", "C3", "C3"] * 2,
    "pathway": [
        "OxPhos",
        "Ribosome",
        "Cell cycle",
        "DNA repl",
        "p53",
        "Apoptosis",
        "PPAR",
        "Fatty acid",
        "PPAR",
        "Complement",
        "Apoptosis",
        "OxPhos",
    ],
    "n": [12.0, 8.0, 10.0, 6.0, 9.0, 7.0, 11.0, 5.0, 8.0, 7.0, 6.0, 4.0],
}

#: 右 panel 的富集点图数据（9 条通路；与内核 `DOT` 同一条）。
DOT = {
    "pathway": [
        "OxPhos",
        "Ribosome",
        "Cell cycle",
        "DNA repl",
        "p53",
        "Apoptosis",
        "PPAR",
        "Fatty acid",
        "Complement",
    ],
    "ratio": [0.42, 0.31, 0.28, 0.22, 0.35, 0.26, 0.45, 0.18, 0.24],
    "count": [16.0, 8.0, 10.0, 6.0, 9.0, 13.0, 19.0, 5.0, 7.0],
    "padj": [0.001, 0.012, 0.004, 0.031, 0.002, 0.008, 0.0005, 0.045, 0.021],
}

#: 节点配色（与内核 `PALETTE["154"]` 一致）：方向 / 聚类 / 通路各一套。
PALETTE = {
    "group#Up": "#C44E52",
    "group#Down": "#4C72B0",
    "cluster#C1": "#DD8452",
    "cluster#C2": "#55A868",
    "cluster#C3": "#8172B3",
    "pathway#OxPhos": "#3D5A80",
    "pathway#Ribosome": "#5B8C5A",
    "pathway#Cell cycle": "#B4654A",
    "pathway#DNA repl": "#8172B3",
    "pathway#p53": "#937860",
    "pathway#Apoptosis": "#C44E52",
    "pathway#PPAR": "#4C72B0",
    "pathway#Fatty acid": "#DD8452",
    "pathway#Complement": "#55A868",
}

INK = "#2B2B2B"
PAPER = "#FFFFFF"
#: 标签字号（mm，ggplot2 口径）。
FONT = 2.2

#: 布局 / 画布的 x 跨度：节点铺在 LAYOUT_X，SCALE_X 再往外扩出左右标签槽
#: （外侧标签因此仍在画布内、不会被 scale 的 limits 裁掉）。
LAYOUT_X = (-0.35, 1.40)
LAYOUT_Y = (0.07, 1.0)
SCALE_X = (-0.55, 1.55)

#: 9.4 × 4.3 英寸，与内核复刻同幅。
SIZE = [9.4, 4.3]


def _column(result, name: str) -> np.ndarray:
    return np.asarray(result.table.column(name).values)


def _left_panel() -> "ggplot":
    """左 panel：DEG 方向 → 聚类 → 通路的冲积图（内核 `plot_154_left` 同口径）。"""
    result = alluvial_layout(
        DEG_LONG,
        ["group", "cluster", "pathway"],
        weight="n",
        xlim=LAYOUT_X,
        ylim=LAYOUT_Y,
        node_width=0.05,
        node_gap=0.0,
        order="input",
    )
    bands = result.layer("bands")
    nodes = result.table
    plot = (
        ggplot(bands, aes(x="x", y="y", group="group", fill="key"))
        + geom_polygon(colour=PAPER, linewidth=0.0, alpha=0.6)
        + geom_rect(
            data=nodes,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="name"),
            inherit_aes=False,
            colour=PAPER,
            linewidth=0.35,
        )
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=SCALE_X, expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )

    xmin = _column(result, "xmin")
    xmax = _column(result, "xmax")
    x = _column(result, "x")
    y = _column(result, "y")
    layer_of = _column(result, "layer").astype(int)
    labels = _column(result, "label").tolist()

    def text_layer(frame_x, rows, *, size, colour, fontface="plain", vjust=None):
        frame = {
            "x": [float(frame_x[r]) for r in rows],
            "y": [float(y[r]) for r in rows],
            "label": [str(labels[r]) for r in rows],
        }
        kwargs = {}
        if vjust is not None:
            kwargs["vjust"] = vjust
        return plot + geom_text(
            data=to_column_table(frame),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=size,
            colour=colour,
            fontface=fontface,
            **kwargs,
        )

    # 两端列的标签放到画布外侧（那里没有流量带）；中间列的类别名内嵌进节点。
    plot = text_layer(
        xmin - 0.025,
        [r for r in range(result.table.nrows) if layer_of[r] == 0],
        size=FONT - 0.2,
        colour=INK,
    )
    plot = text_layer(
        xmax + 0.03,
        [r for r in range(result.table.nrows) if layer_of[r] == 2],
        size=FONT - 0.2,
        colour=INK,
    )
    plot = text_layer(
        x,
        [r for r in range(result.table.nrows) if layer_of[r] == 1],
        size=FONT - 0.6,
        colour=PAPER,
        fontface="bold",
    )
    # 列名放在列中心、画布下沿（布局 y 下界 0.07 留出的标签槽）。
    axis = {"x": [], "y": [], "label": []}
    for layer, name in enumerate(("DEG direction", "Cluster", "KEGG pathway")):
        rows = np.flatnonzero(layer_of == layer)
        axis["x"].append(float((xmin[rows].min() + xmax[rows].max()) / 2.0))
        axis["y"].append(0.033)
        axis["label"].append(name)
    plot = plot + geom_text(
        data=to_column_table(axis),
        mapping=aes(x="x", y="y", label="label"),
        inherit_aes=False,
        size=FONT - 0.2,
        colour=INK,
        fontface="bold",
        vjust=0.5,
    )
    plot = (
        plot
        + labs(title="DEGs flow into pathways")
        + theme(**{"plot.title": element_text(size=8.8, face="bold", hjust=0.0)})
    )
    return plot


def _right_panel() -> "ggplot":
    """右 panel：通路富集点图（内核 `plot_154_right` 同口径）。"""
    return (
        ggplot(to_column_table(DOT), aes(x="ratio", y="pathway"))
        + geom_point(aes(size="count", colour="padj"))
        + scale_size_continuous(range=(1.0, 5.0), name="Count")
        + scale_colour_gradient(low="#B2182B", high="#2166AC", name="p.adjust")
        + scale_y_discrete(limits=tuple(reversed(DOT["pathway"])))
        + labs(x="Gene ratio", y=None, title="Pathway enrichment")
        + theme_minimal(base_size=9)
        + theme(**{"legend.position": "right"})
    )


def build(metrics=None):
    figure = wrap_plots(_left_panel(), _right_panel(), nrow=1) + plot_layout(
        widths=(2.35, 1.0)
    )
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }