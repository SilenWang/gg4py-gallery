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

- 8 个扇区 a–h 等宽（`sample(letters[1:8], 1000)` 的扇区计数近似均分），
  扇区内 x 用 `default_rng(1233)` 的 60 个标准正态值（R 原文 `set.seed(123)`
  无跨语言等价，内核复刻同样换成固定种子的 numpy 抽样，确定性可复现）；
- 三条连线对应三次 `circos.link()`：点—点（a→b，深灰半透明）、点—区间
  （e→g，绿底黑边）、区间—区间（c→d，红底蓝边）；`h` 参数取内核复刻值
  （0.7 / 0.6 / 0.4），原点的 `lty = 2` 虚线边渲染器暂不支持，收成实线；
- 扇区底色对应 `rgb(0.1, 0.1, seq(0, 1, 0.1), 0.4)` 在白底上的混色
  （`_sector_colours()` 逐值算出十六进制）；
- T3 降级口径：连线 ribbon 的贝塞尔形状与 circlize 不逐点数值对拍，
  只做几何断言 + 双渲染器 + 人工视觉签收（SIL-1248 report §4.1）。

布局在 `ggcore.layout.chord`（`circular_layout` + `link_ribbons`），画图只走
现有 `geom_polygon`，不新增 geom、不改 IR / 渲染器。
"""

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
    # 环状布局：单条 0.2 npc 高的轨道，扇区间 1° 缝。
    layout = circular_layout(sectors, tracks=(0.2,), gap_degree=1.0)
    # 三条 circos.link() 的 ribbon：点—点 / 点—区间 / 区间—区间。
    point_to_point = link_ribbons(layout, [("a", 0.0, 0.0, "b", 0.0, 0.0, "a-b")], link_height=0.7)
    point_to_zone = link_ribbons(
        layout, [("e", 0.0, 0.0, "g", -1.0, 1.0, "e-g")], link_height=0.6
    )
    zone_to_zone = link_ribbons(
        layout, [("c", -0.5, 0.5, "d", -0.5, 0.5, "c-d")], link_height=0.4
    )
    # 底图：8 段扇区环（fill 按扇区名取混色）。
    plot = (
        ggplot(layout.table, aes(x="x", y="y", group="group", fill="label"))
        + geom_polygon(colour="#999999", linewidth=0.3)
        + scale_fill_manual(values=_sector_colours())
        + scale_x_continuous(limits=(-1.0, 1.0))
        + scale_y_continuous(limits=(-1.0, 1.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 三条连线压在扇区环之上：深灰半透明 / 绿底黑边 / 红底蓝边。
    plot = plot + geom_polygon(
        data=point_to_point,
        mapping=aes(x="x", y="y", group="group"),
        fill="#333333",
        alpha=0.85,
        inherit_aes=False,
    )
    plot = plot + geom_polygon(
        data=point_to_zone,
        mapping=aes(x="x", y="y", group="group"),
        fill="#00B050",
        colour="#000000",
        linewidth=0.5,
        inherit_aes=False,
    )
    plot = plot + geom_polygon(
        data=zone_to_zone,
        mapping=aes(x="x", y="y", group="group"),
        fill="#E45756",
        colour="#1F4E9C",
        linewidth=0.6,
        inherit_aes=False,
    )
    return {"plot": plot, "size": SIZE}