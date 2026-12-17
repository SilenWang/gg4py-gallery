"""弦图：chorddiag 4×4 发色矩阵的静态首帧（R Graph Gallery「Interactive chord diagram with R」复刻）。

源：https://r-graph-gallery.com/chord-diagram-interactive.html

原页 R（chorddiag htmlwidget）：

    m <- matrix(
        c(11975, 5871, 8916, 2868,
          1951, 10048, 2060, 6171,
          8010, 16145, 8090, 8045,
          1013, 990, 940, 6907),
        byrow = TRUE, nrow = 4, ncol = 4)
    haircolors <- c("black", "blonde", "brown", "red")
    dimnames(m) <- list(have = haircolors, prefer = haircolors)
    groupColors <- c("#000000", "#FFDD89", "#957244", "#F26223")
    chorddiag(m, groupColors = groupColors, groupnamePadding = 20)

教学点是「方阵输入 → 弦图」：四组发色（有 / 偏好）之间的流量围成一圈，
悬停时高亮某一组的连线。gallery 是静态站，按 T3 口径只画**静态首帧**，
复刻与内核 ``examples/sil1209/layout_chord.py`` 的 ``plot_36()`` 同一条：

- 输入是 chorddiag 文档里的 4×4 发色矩阵，逐值与原页 R 源码一致（内联）；
  方阵行列共用 black / blonde / brown / red 四个扇区；
- 布局走 ``ggcore.layout.chord_layout``：``start_degree = 90``、
  ``gap_degree = 2``、``track_height = 0.08``、``label_pad = 0.07``
  （对应原页 ``groupnamePadding`` 的标签外推）；
- ribbon 与扇区环只走现有 ``geom_polygon``：ribbon ``alpha = 0.55``，
  扇区底色用原页 ``groupColors`` 四色（#000000 / #FFDD89 / #957244 / #F26223），
  扇区描边 #333333；
- 扇区标签是环外的 ``geom_text``（沿标签锚点的切向角，左右两半各一组
  ``hjust``）。

T3 降级口径：原页的悬停高亮交互不实现（静态首帧即全部）；ribbon 的贝塞尔
形状与 chorddiag / D3 不逐点数值对拍，只做几何断言 + 人工视觉签收
（SIL-1248 report §4.1）。布局在 ``ggcore.layout.chord``，不新增 geom、
不改 IR / 渲染器。
"""

import numpy as np
from ggcore.layout import assemble_table, chord_layout
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: chorddiag 文档的 4×4 发色矩阵（行 = have，列 = prefer），逐值与原页一致。
HAIR_MATRIX = np.array(
    [
        [11975, 5871, 8916, 2868],
        [1951, 10048, 2060, 6171],
        [8010, 16145, 8090, 8045],
        [1013, 990, 940, 6907],
    ],
    dtype=np.float64,
)

#: 四个扇区名（原页的 haircolors）。
HAIR_NAMES = ("black", "blonde", "brown", "red")

#: 原页的 groupColors 四色。
HAIR_COLOURS = {
    "black": "#000000",
    "blonde": "#FFDD89",
    "brown": "#957244",
    "red": "#F26223",
}

#: 4.8 × 4.8 英寸，与内核复刻同幅。
SIZE = [4.8, 4.8]


def _values(table, name: str) -> np.ndarray:
    return np.asarray(table.column(name).values)


def _text_layers(table, *, size: float, colour: str = "#222222") -> list:
    """扇区标签按 ``hjust`` 拆成两组 ``geom_text``（角度走 ``aes(angle=...)``）。"""
    hjust = _values(table, "hjust")
    layers = []
    for value in (0.0, 1.0):
        mask = hjust == value
        if not np.any(mask):
            continue
        subset = assemble_table({name: _values(table, name)[mask] for name in table.names})
        layers.append(
            geom_text(
                data=subset,
                mapping=aes(x="x", y="y", label="label", angle="angle"),
                size=size,
                colour=colour,
                hjust=value,
                inherit_aes=False,
            )
        )
    return layers


def build():
    # 弦图布局：90° 起始、2° 缝、0.08 npc 轨道、标签外推 0.07。
    layout = chord_layout(
        HAIR_MATRIX,
        names=HAIR_NAMES,
        start_degree=90.0,
        gap_degree=2.0,
        track_height=0.08,
        label_pad=0.07,
    )
    # ribbon 层：layout.table 是全部流量带（fill 按扇区名上色）。
    plot = (
        ggplot(layout.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(alpha=0.55)
    )
    # 扇区环压在 ribbon 之上：原页 groupColors 四色 + #333333 描边。
    plot = plot + geom_polygon(
        data=layout.layer("sectors"),
        mapping=aes(x="x", y="y", group="group", fill="label"),
        colour="#333333",
        linewidth=0.35,
        inherit_aes=False,
    )
    # 扇区标签：环外锚点，沿切向角。
    for layer in _text_layers(layout.layer("labels"), size=3.2):
        plot = plot + layer
    plot = (
        plot
        + scale_fill_manual(values=HAIR_COLOURS)
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}