"""和弦图：8 个扇区圆环 + 三条手动连线（R Graph Gallery「Introduction to chord diagram」复刻）。

源：https://r-graph-gallery.com/228-add-links-between-regions.html

原页 R（circlize）：

    set.seed(123)
    data = data.frame(
        factor = sample(letters[1:8], 1000, replace = TRUE),
        x = rnorm(1000),
        y = runif(1000)
    )
    circos.initialize(factors = data$factor, x = data$x)
    circos.trackPlotRegion(factors = data$factor, y = data$y,
                           bg.col = rgb(0.1, 0.1, seq(0, 1, 0.1), 0.4), bg.border = NA)
    circos.link("a", 0, "b", 0, h = 0.4)
    circos.link("e", 0, "g", c(-1, 1), col = "green", lwd = 2, lty = 2, border = "black")
    circos.link("c", c(-0.5, 0.5), "d", c(-0.5, 0.5), col = "red", border = "blue", h = 0.2)

复刻口径（与内核 `examples/sil1209/layout_chord.py` 的 `plot_33` 同一条）：

- 8 个扇区 a–h，扇区宽度按各自 x 范围（`default_rng(1233)` 的 60 个标准正态值，
  R 原文 `set.seed(123)` 无跨语言等价，内核复刻同样换成固定种子的 numpy 抽样）；
- 外圈半径 0.865（占画布半宽 86.5%，原图实测一致），轨道高为半径的 0.4 倍
  （`tracks=(0.4 * RADIUS,)`，原图外/内半径比 0.6），扇区间 1° 缝，无描边；
- 三条连线对应三次 `circos.link()`：点—点（a→b，黑色细曲线）、点—区间
  （e→g，绿底 `#00FF00` + 黑色 `lty = 2` 虚线边）、区间—区间（c→d，红底
  `#FF0000` + 蓝边 `#0000FF`）；`link_height` 按原图曲率换算为 0.90 / 0.62 / 0.31
  （kernel 的 link_height 越大越贴近圆心，数值越大对应原图越深的弯曲）；
  ribbon 端点半径取环内缘的 0.964（原图连线末端与环内缘之间的留白）；
- 扇区底色对应 `rgb(0.1, 0.1, seq(0, 1, 0.1), 0.4)` 在白底上的混色
  （`_sector_colours()` 逐值算出十六进制）；
- T3 降级口径：连线 ribbon 的贝塞尔形状与 circlize 不逐点数值对拍，
  只做几何断言 + 双渲染器 + 人工视觉签收（SIL-1248 report §4.1）。

布局在 `ggcore.layout.chord`（`circular_layout` + `link_ribbons`），画图只走
现有 `geom_polygon`，不新增 geom、不改 IR / 渲染器。
"""

import dataclasses

import numpy as np
from ggcore.layout import circular_layout, link_ribbons
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 8 个扇区（R 的 `letters[1:8]`）。
SECTORS = tuple("abcdefgh")

#: 4.4 × 4.4 英寸，与内核复刻同幅。
SIZE = [4.4, 4.4]

#: 环的半径（数据坐标，limits ±1）。原图外圈占画布半宽的 86.5%。
RADIUS = 0.865


def _sector_colours() -> dict[str, str]:
    """R 片段 ``rgb(0.1, 0.1, seq(0, 1, 0.1), 0.4)`` 的白底混色（逐扇区一个蓝调）。"""
    colours = {}
    for index, name in enumerate(SECTORS):
        blue = index * 0.1
        channel = 0.6 + 0.4 * blue
        low = 0.6 + 0.4 * 0.1
        colours[name] = f"#{round(low * 255):02X}{round(low * 255):02X}{round(channel * 255):02X}"
    return colours


def build():
    # 扇区内的 x 数据：固定种子的正态抽样（原页 set.seed(123) 的确定性替代）。
    rng = np.random.default_rng(1233)
    sectors = {name: rng.normal(size=60) for name in SECTORS}
    # 环状布局：原页 circos.trackPlotRegion 默认轨道高为半径的 0.4 倍
    # （外半径 0.865 → 轨道高 0.346），扇区间 1° 缝。
    layout = circular_layout(
        sectors,
        tracks=(0.4 * RADIUS,),
        gap_degree=1.0,
        radius=RADIUS,
    )
    # link_ribbons 从 layout.meta 读 inner_radius，circular_layout 不写这个键
    # （默认回退到外半径）；补上轨道内缘略内缩 3.6%（原图 ribbon 端点离环内缘
    # 约 12px / 内半径 347px），连线端点才落在环内缘附近而不是压到环上。
    link_layout = dataclasses.replace(
        layout,
        meta={
            **layout.meta,
            "inner_radius": 0.964 * float(layout.meta["tracks"][0][1]),
        },
    )
    # 三条 circos.link() 的 ribbon：点—点 / 点—区间 / 区间—区间。
    # 原页 h 参数经 circlize 的曲线定义换算成 link_height（越大越贴近圆心）：
    # a-b h=0.4 → 0.90、e-g 默认 h → 0.62、c-d h=0.2 → 0.31，曲率与原图一致。
    # 点—点连接在 circlize 里就是一条零宽黑线，这里用近乎零宽 + 黑描边还原。
    point_to_point = link_ribbons(
        link_layout,
        [("a", 0.0, 0.0, "b", 0.0, 0.0, "a-b")],
        link_height=0.90,
        min_width=0.05,
    )
    point_to_zone = link_ribbons(
        link_layout,
        [("e", 0.0, 0.0, "g", -1.0, 1.0, "e-g")],
        link_height=0.62,
        min_width=0.0,
    )
    zone_to_zone = link_ribbons(
        link_layout,
        [("c", -0.5, 0.5, "d", -0.5, 0.5, "c-d")],
        link_height=0.31,
    )
    # 底图：8 段扇区环（fill 按扇区名取混色；原页 bg.border = NA，无描边）。
    plot = (
        ggplot(layout.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(colour=None)
        + scale_fill_manual(values=_sector_colours())
        + scale_x_continuous(limits=(-1.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(-1.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 三条连线压在扇区环之上：黑线 / 绿底黑虚线边 / 红底蓝边。
    plot = plot + geom_polygon(
        data=point_to_point,
        mapping=aes(x="x", y="y", group="group"),
        fill="#000000",
        colour="#000000",
        linewidth=0.25,
        inherit_aes=False,
    )
    plot = plot + geom_polygon(
        data=point_to_zone,
        mapping=aes(x="x", y="y", group="group"),
        fill="#00FF00",
        colour="#000000",
        linewidth=0.65,
        linetype=2,
        inherit_aes=False,
    )
    plot = plot + geom_polygon(
        data=zone_to_zone,
        mapping=aes(x="x", y="y", group="group"),
        fill="#FF0000",
        colour="#0000FF",
        linewidth=0.40,
        inherit_aes=False,
    )
    return {"plot": plot, "size": SIZE}