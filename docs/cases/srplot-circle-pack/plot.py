"""圆形填充图：SRplot 风格的 20 项单层 circle packing（SRplot「circle packing」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_circle_packing_129_en

原页教学点是「按值画圆：同一层级内圆的面积与值成正比」。复刻沿用内核证据脚本
plot_157() 的同一份确定性数据：20 个命名圆（A–T，值 28.0 → 1.5），单层装箱、
浅色 5 色循环上色、白色根圆兜底。

口径：

- 布局用内核 ``ggcore.layout.pack.pack_circles``（front-chain 初排 + 排斥松弛，
  确定性、无随机数）：叶子半径 ∝ √value；位置是迭代解、不唯一，走 T3 视觉签收
  （内核 examples/sil1209/layout_pack.py 的 ``--check`` 已断言包含 / 不重叠 /
  半径比三条几何约束）；
- 每个圆离散成 72 个顶点的 ``geom_polygon``，父圆先画、子圆盖在上面；
  ``coord_fixed()`` 锁比例，圆不会被拉成椭圆；
- 标签只写半径不小于 0.05 的圆心（与内核证据同口径），图例不画；
- T3 降级口径（SIL-1248 report §4.1）：SRplot 页面无源码、在线工具的圆位置与
  配色不逐点对齐，只做几何断言 + 站点渲染器基线 + 人工视觉签收。

SIL-1248 seq 157，内核证据 examples/sil1209/layout_pack.py 的 plot_157()
（render+check 通过，8 例）。
"""

import numpy as np

from ggcore.layout.pack import pack_circles
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 4 × 3 英寸，与内核证据脚本同幅。
SIZE = [4, 3]
#: 每个圆离散成的顶点数（越大越圆，72 与 gallery-circlepack-hierarchy 一致）。
SEGMENTS = 72
#: 根圆底色（白色兜底）。
ROOT_FILL = "#FFFFFF"
#: SRplot 风格的浅色 5 色循环（与内核 plot_157 的 PALETTE 一致）。
PALETTE = ("#A6CEE3", "#FDBF6F", "#B2DF8A", "#FB9A99", "#CAB2D6")

#: 20 项（名称, 值）；与内核 examples/sil1209/layout_pack.py 的 FLAT_157 逐值一致。
FLAT_157 = [
    ("A", 28.0),
    ("B", 24.0),
    ("C", 21.0),
    ("D", 18.0),
    ("E", 16.0),
    ("F", 14.0),
    ("G", 12.0),
    ("H", 10.0),
    ("I", 9.0),
    ("J", 8.0),
    ("K", 7.0),
    ("L", 6.0),
    ("M", 5.0),
    ("N", 4.5),
    ("O", 4.0),
    ("P", 3.5),
    ("Q", 3.0),
    ("R", 2.5),
    ("S", 2.0),
    ("T", 1.5),
]


def build():
    result = pack_circles([value for _, value in FLAT_157], labels=[name for name, _ in FLAT_157])

    # 浅色 5 色循环上色（按输入顺序取色，与内核 plot_157 一致）。
    fill_of = {index: PALETTE[index % len(PALETTE)] for index in range(result.n)}
    fills = {colour: colour for colour in PALETTE}
    fills[ROOT_FILL] = ROOT_FILL

    # 圆离散成多边形行；白色根圆先画、垫底，再按 depth 顺序画圆（父前子后）。
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    root_radius = float(result.root_radius)
    rows["x"].extend((root_radius * cos).tolist())
    rows["y"].extend((root_radius * sin).tolist())
    rows["group"].extend(["root"] * SEGMENTS)
    rows["fill"].extend([ROOT_FILL] * SEGMENTS)
    order = sorted(range(result.n), key=lambda index: (int(result.depth[index]), index))
    for index in order:
        radius = float(result.r[index])
        rows["x"].extend((float(result.x[index]) + radius * cos).tolist())
        rows["y"].extend((float(result.y[index]) + radius * sin).tolist())
        rows["group"].extend([f"circle-{index}"] * SEGMENTS)
        rows["fill"].extend([fill_of[index]] * SEGMENTS)

    # 标签只写半径不小于 0.05 的圆心（与内核证据同口径，避免小圆糊字）。
    label_rows = {"x": [], "y": [], "label": []}
    for index in range(result.n):
        if float(result.r[index]) < 0.05:
            continue
        label_rows["x"].append(float(result.x[index]))
        label_rows["y"].append(float(result.y[index]))
        label_rows["label"].append(result.label[index])

    plot = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="fill"))
        + geom_polygon(colour="#555555", linewidth=0.25)
        + scale_fill_manual(values=fills)
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
        + geom_text(
            data=to_column_table(label_rows),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=1.6,
            colour="#222222",
            fontface="bold",
        )
    )
    return {"plot": plot, "size": SIZE}