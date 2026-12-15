"""图形示例：三层层级的圆形打包图（R Graph Gallery #313 复刻）。

源：https://r-graph-gallery.com/313-basic-circle-packing-with-several-levels.html
原图：ggraph + flare 数据集的 edge list，画「根圆 → 一级大圆 → 二级小圆 → 叶子」
的多层 circle packing。

口径：布局用内核 `ggcore.layout.pack.pack_hierarchy`（front-chain 初排 + 排斥松弛，
确定性、无随机数）：叶子半径 ∝ √value，内部节点圆半径 = 子圆包围半径 × (1 + padding)。
原页数据是 flare 层级（不内联），这里用内核证据脚本的固定三层小数据
（3 组 / 7 子组 / 16 叶，见 data/tree.csv 的扁平视图）：组 → 子组 → 叶子。
每个圆离散成 72 个顶点的 `geom_polygon`，父圆先画、子圆盖在上面；
组 / 子组 / 叶子按层着色（由内到外逐层变浅），白色根圆兜底；
`coord_fixed()` 锁比例，圆不会被拉成椭圆；标签只写一级组名（原页口径），
图例不画。SIL-1248 seq 91，内核证据 examples/sil1209/layout_pack.py 的 plot_91()。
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
#: 每个圆离散成的顶点数（越大越圆，72 与原例一致）。
SEGMENTS = 72
#: 层级示例的叶子配色（按一级组取色）与组 / 子组 / 根圆底色。
LEAF_COLOURS = ("#4C72B0", "#DD8452", "#55A868", "#C44E52")
SUB_FILL = "#D9D9D9"
GROUP_FILL = "#F0F0F0"
ROOT_FILL = "#FFFFFF"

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


def _top_label(result, index):
    """下标 → 所属一级组的名称（沿 parent 链走到根）。"""
    node = index
    while int(result.parent[node]) >= 0:
        node = int(result.parent[node])
    return result.label[node]


def build():
    result = pack_hierarchy(_tree(TREE_SPEC), padding=0.03)

    # 按层着色：组圆 / 子组圆用底色，叶子圆按一级组取色。
    groups = sorted({_top_label(result, index) for index in range(result.n)})
    colours = {group: LEAF_COLOURS[index % len(LEAF_COLOURS)] for index, group in enumerate(groups)}
    fill_of = {}
    for index in range(result.n):
        depth = int(result.depth[index])
        if depth == 0:
            fill_of[index] = GROUP_FILL
        elif depth == 1:
            fill_of[index] = SUB_FILL
        else:
            fill_of[index] = colours[_top_label(result, index)]

    # 圆离散成多边形行；父圆（depth 小）在前，保证子圆画在上面。
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    # 白色根圆兜底（原例的最外圈），先画、垫在所有圆下面。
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

    # 标签只写一级组名（depth == 0 的圆心）。
    label_rows = {"x": [], "y": [], "label": []}
    for index in range(result.n):
        if int(result.depth[index]) == 0:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])

    fills = {GROUP_FILL: GROUP_FILL, SUB_FILL: SUB_FILL, ROOT_FILL: ROOT_FILL}
    fills.update({colour: colour for colour in colours.values()})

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