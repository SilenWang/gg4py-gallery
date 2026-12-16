"""图形示例：隐去第一层级的圆形打包图——只画叶子 + 组标签（R Graph Gallery #315 复刻）。

源：https://r-graph-gallery.com/315-hide-first-level-in-circle-packing.html
原图：ggraph + flare 数据集的 circular packing，隐藏第一层（把打包所有子节点的
主气泡去掉），只留叶子圆与标签，观感更轻。

口径：布局用内核 `ggcore.layout.pack.pack_hierarchy`（front-chain 初排 + 排斥松弛，
确定性、无随机数）：叶子半径 ∝ √value，内部节点圆半径 = 子圆包围半径 × (1 + padding)。
原页数据是 flare 层级（不内联），这里用内核证据脚本的固定三层小数据
（3 组 / 7 子组 / 16 叶，见 data/tree.csv 的扁平视图，与 gallery-circlepack-hierarchy
同一份）做等价复刻：隐藏层级圆——组圆（depth 0）与子组圆（depth 1）都不画，
只画叶子圆（depth ≥ 2）+ 白色根圆兜底；标签 = 叶子名（白色，半径 ≥ 0.02 才标）
+ 一级组名（原页口径，组的位置仍写名字）。每个圆离散成 72 个顶点的 `geom_polygon`；
组 / 叶子按层着色（叶子按一级组取色）；`coord_fixed()` 锁比例；图例不画。
SIL-1248 seq 93，内核证据 examples/sil1209/layout_pack.py 的 plot_93()。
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
#: 叶子标签的最小半径：比它小的圆不标名字，避免文字溢出圆外。
MIN_LABEL_RADIUS = 0.02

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

    # 按层着色：叶子圆按一级组取色（组 / 子组圆本例不画，底色只作配色来源）。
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

    # 隐去第一层级：只画叶子（depth >= 2）；白色根圆兜底先画。
    keep = {index for index in range(result.n) if int(result.depth[index]) >= 2}
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    root_radius = float(result.root_radius)
    rows["x"].extend((root_radius * cos).tolist())
    rows["y"].extend((root_radius * sin).tolist())
    rows["group"].extend(["root"] * SEGMENTS)
    rows["fill"].extend([ROOT_FILL] * SEGMENTS)
    for index in sorted(keep):
        radius = float(result.r[index])
        rows["x"].extend((float(result.x[index]) + radius * cos).tolist())
        rows["y"].extend((float(result.y[index]) + radius * sin).tolist())
        rows["group"].extend([f"circle-{index}"] * SEGMENTS)
        rows["fill"].extend([fill_of[index]] * SEGMENTS)

    # 标签：叶子名（半径 ≥ 0.02）+ 一级组名；合并成一份，白色粗体。
    label_rows = {"x": [], "y": [], "label": []}
    for index in sorted(keep):
        if float(result.r[index]) >= MIN_LABEL_RADIUS:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])
    for index in range(result.n):
        if int(result.depth[index]) == 0:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])

    # scale_fill_manual 只收真正用到的填充值：叶子取色 + 根圆白。
    fills = {ROOT_FILL: ROOT_FILL}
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
            size=1.3,
            colour="white",
            fontface="bold",
        )
    )
    return {"plot": p, "size": SIZE}
