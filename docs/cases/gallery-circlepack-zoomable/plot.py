"""图形示例：可缩放圆形打包图的静态首帧——只画最外两层（R Graph Gallery #338 复刻）。

源：https://r-graph-gallery.com/338-interactive-circle-packing-with-circlepacker.html
原图：circlepackeR 包的交互式 zoomable circle packing——点击一个组，平滑缩放
展开它背后的子组；页面分别演示嵌套数据框与 edge list 两种输入。

降级口径（交互例 → 静态首帧）：gallery 是纯静态站、编辑器也不跑交互组件，
因此不复刻缩放交互，取交互的**初始帧**——整棵树未缩放到任何子组时的状态：
只画最外两层（组圆 depth 0 + 子组圆 depth 1，叶子 depth ≥ 2 隐藏），
白色根圆兜底，两层圆上标名字（半径 ≥ 0.03，#333333 粗体）。
数据与 gallery-circlepack-hierarchy 同一份三层小数据（3 组 / 7 子组 / 16 叶，
见 data/tree.csv；原页 flare 层级不内联）。布局用内核
`ggcore.layout.pack.pack_hierarchy`（front-chain 初排 + 排斥松弛，确定性）：
叶子半径 ∝ √value，内部节点圆半径 = 子圆包围半径 × (1 + padding)；
每个圆离散成 72 个顶点的 `geom_polygon`，父圆先画、子圆盖在上面；
组 / 子组按层着色（组浅灰、子组灰）；`coord_fixed()` 锁比例；图例不画。
SIL-1248 seq 94，内核证据 examples/sil1209/layout_pack.py 的 plot_94()。
"""

import numpy as np

from ggcore.layout.pack import PackNode, pack_hierarchy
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

SIZE = [4, 3]
#: 每个圆离散成的顶点数（越大越圆，72 与内核证据一致）。
SEGMENTS = 72
#: 层级示例的叶子配色（按一级组取色）与组 / 子组 / 根圆底色。
LEAF_COLOURS = ("#4C72B0", "#DD8452", "#55A868", "#C44E52")
SUB_FILL = "#D9D9D9"
GROUP_FILL = "#F0F0F0"
ROOT_FILL = "#FFFFFF"
#: 首帧两层圆标签的最小半径：比它小的圆不标名字，避免文字溢出圆外。
MIN_LABEL_RADIUS = 0.03

#: 三层数据：组 → 子组 → 叶子（叶子是 (名称, 值)）；与 data/tree.csv 同一份。
TREE_SPEC = [
    (
        "group A",
        [
            ("sub A1", [("A1a", 9.0), ("A1b", 6.0), ("A1c", 4.0)]),
            ("sub A2", [("A2a", 7.0), ("A2b", 3.0)]),
            ("sub A3", [("A3a", 2.0)]),
        ],
    ),
    (
        "group B",
        [
            ("sub B1", [("B1a", 8.0), ("B1b", 5.0)]),
            ("sub B2", [("B2a", 6.0), ("B2b", 4.0), ("B2c", 2.5)]),
        ],
    ),
    (
        "group C",
        [
            ("sub C1", [("C1a", 10.0), ("C1b", 6.5)]),
            ("sub C2", [("C2a", 5.0), ("C2b", 3.5), ("C2c", 2.0)]),
        ],
    ),
]


def _tree(spec):
    """`(label, value)` → 叶子，`(label, [children])` → 内部节点。"""
    nodes = []
    for label, payload in spec:
        if isinstance(payload, (int, float)):
            nodes.append(PackNode(float(payload), label))
        else:
            nodes.append(PackNode(label=label, children=tuple(_tree(payload))))
    return nodes


def build():
    result = pack_hierarchy(_tree(TREE_SPEC), padding=0.03)

    # 静态首帧只画最外两层：组圆（depth 0）与子组圆（depth 1）。
    shown = {index for index in range(result.n) if int(result.depth[index]) <= 1}
    fill_of = {}
    for index in shown:
        fill_of[index] = GROUP_FILL if int(result.depth[index]) == 0 else SUB_FILL

    # 圆离散成多边形行；白色根圆兜底先画，再按 (depth, index) 画节点圆（父圆在前）。
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    root_radius = float(result.root_radius)
    rows["x"].extend((root_radius * cos).tolist())
    rows["y"].extend((root_radius * sin).tolist())
    rows["group"].extend(["root"] * SEGMENTS)
    rows["fill"].extend([ROOT_FILL] * SEGMENTS)
    for index in sorted(shown):
        radius = float(result.r[index])
        rows["x"].extend((float(result.x[index]) + radius * cos).tolist())
        rows["y"].extend((float(result.y[index]) + radius * sin).tolist())
        rows["group"].extend([f"circle-{index}"] * SEGMENTS)
        rows["fill"].extend([fill_of[index]] * SEGMENTS)

    # 标签：首帧两层圆，半径 ≥ 0.03 才标；深色粗体（原页交互首帧的口径）。
    label_rows = {"x": [], "y": [], "label": []}
    for index in sorted(shown):
        if float(result.r[index]) >= MIN_LABEL_RADIUS:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])

    # scale_fill_manual 只收真正用到的填充值：两层底色 + 根圆白。
    fills = {GROUP_FILL: GROUP_FILL, SUB_FILL: SUB_FILL, ROOT_FILL: ROOT_FILL}

    p = (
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
            size=1.9,
            colour="#333333",
            fontface="bold",
        )
    )
    return {"plot": p, "size": SIZE}
