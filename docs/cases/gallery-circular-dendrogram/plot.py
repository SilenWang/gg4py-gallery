"""图形示例：圆形树状图（R Graph Gallery #339 复刻）。

源：https://r-graph-gallery.com/339-circular-dendrogram-with-ggraph.html
原图：ggraph 的圆形 dendrogram（交互教学页，这里做静态复刻）。

口径：原页数据不公开；用 SIL-1216 核验夹具的固定种子合成数据（4 组 × 6 点、
二维），点值已内联进本文件（浏览器里不跑 RNG；全文见 data/points.csv）。
average linkage（UPGMA，numpy 实现、无并列）→ 内核 `ggcore.layout.tree` 的
circular 投影布局；叶标签沿切线旋转，分支按 4 个切分簇着色（dendextend 风格
的 branch coloring）。
"""

import numpy as np

from ggcore.layout import column_table
from ggcore.layout.tree import tree_from_linkage, tree_layout, tree_nodes
from ggcore.plot import (
    aes,
    coord_equal,
    geom_segment,
    geom_text,
    ggplot,
    scale_colour_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import margin, theme

SIZE = [4, 3]

#: 4 个簇的配色（来源站截图是蓝/橙/绿/紫系；具体色值不参与对拍）。
PALETTE = ("#3B6FB6", "#E08A2E", "#4C9A52", "#8A5AA8")
MIXED = "#333333"

#: 合成数据：4 组 × 6 点的二维坐标（SIL-1216 固定种子 1216 生成后内联）。
POINT_ROWS = [
    (-1.8510235105670325, -1.4678403606001778),  # 1-1
    (-2.519417942830583, -1.1603545617539113),  # 1-2
    (-2.589569073119225, -0.8411752259733681),  # 1-3
    (-2.1581675182818008, -1.5568047553313498),  # 1-4
    (-2.7828167297393587, -0.8321344834095146),  # 1-5
    (-1.269768130305423, -0.8953365044401234),  # 1-6
    (1.818336981827837, -0.6284192604477352),  # 2-1
    (1.2587112138384173, -0.8518930598061671),  # 2-2
    (1.3313112076628757, -2.165257977791563),  # 2-3
    (2.629501213803331, -1.2299332044515487),  # 2-4
    (1.25700867783743, -2.0789105336134255),  # 2-5
    (1.3234221293597468, -1.7481124181798071),  # 2-6
    (-1.5133804881284796, 2.130338611674797),  # 3-1
    (-1.2963342144893808, 2.1981976425244327),  # 3-2
    (-1.478757451814705, 1.6058585928669231),  # 3-3
    (-0.6187063276059304, 0.43859932985536165),  # 3-4
    (0.10087829426494266, 1.802323236658767),  # 3-5
    (-1.3351831029249643, 1.6570639280191715),  # 3-6
    (2.629710909286021, 1.829802580570533),  # 4-1
    (2.114075460061876, 1.5899384581945448),  # 4-2
    (1.6094963295538505, 0.7173240517286716),  # 4-3
    (1.8492659831379397, 1.059921428276962),  # 4-4
    (2.02839728769185, 1.9474353875354709),  # 4-5
    (1.4709352819754895, 1.8961731865940155),  # 4-6
]
LABELS = [f"{group}-{index}" for group in range(1, 5) for index in range(1, 7)]


def _average_linkage(points):
    """average linkage（UPGMA），返回 scipy 风格 `(n−1)×3`；并列按扫描顺序。"""
    n = points.shape[0]
    diff = points[:, None, :] - points[None, :, :]
    distance = np.sqrt(np.sum(diff * diff, axis=2))
    members = {index: [index] for index in range(n)}
    active = list(range(n))
    rows: list[list[float]] = []
    while len(active) > 1:
        best = None
        for first in range(len(active)):
            for second in range(first + 1, len(active)):
                left, right = active[first], active[second]
                value = float(np.mean(distance[np.ix_(members[left], members[right])]))
                if best is None or value < best[0]:
                    best = (value, left, right)
        value, left, right = best
        new_id = n + len(rows)
        rows.append([float(left), float(right), value])
        members[new_id] = members[left] + members[right]
        del members[left], members[right]
        active = [node for node in active if node not in (left, right)]
        active.append(new_id)
    return np.asarray(rows, dtype=np.float64)


def _cut_groups(tree, k):
    """把树齐根切 k 簇，返回每个叶的簇号（按叶序首次出现编号）。"""
    parent = list(range(tree.n_nodes))

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left, right):
        parent[find(right)] = find(left)

    groups = tree.n_leaves
    for node in range(tree.n_leaves, tree.n_nodes):
        if groups <= k:
            break
        union(node, int(tree.children[node, 0]))
        union(node, int(tree.children[node, 1]))
        groups -= 1
    raw = [find(leaf) for leaf in range(tree.n_leaves)]
    mapping = {root: index for index, root in enumerate(dict.fromkeys(raw))}
    return np.asarray([mapping[root] for root in raw], dtype=np.int64)


def _homogeneous(tree, groups):
    """每个节点是否整棵子树同簇；同簇给簇号，否则 -1。"""
    value = np.full(tree.n_nodes, -1, dtype=np.int64)
    value[: tree.n_leaves] = groups
    for node in range(tree.n_leaves, tree.n_nodes):
        left, right = int(tree.children[node, 0]), int(tree.children[node, 1])
        if value[left] >= 0 and value[left] == value[right]:
            value[node] = value[left]
    return value


def build():
    points = np.asarray(POINT_ROWS, dtype=np.float64)
    tree = tree_from_linkage(_average_linkage(points), labels=LABELS)
    groups = _cut_groups(tree, 4)
    result = tree_layout(tree, projection="circular")
    nodes = tree_nodes(tree, projection="circular")
    segments = result.table

    # 分支着色：子树同簇给簇色，否则灰色（dendextend 风格）。
    homogeneous = _homogeneous(tree, groups)
    colours = []
    for row in range(segments.nrows):
        child = int(segments.column("child").values[row])
        node = int(segments.column("node").values[row])
        group = int(homogeneous[child if child >= 0 else node])
        colours.append(MIXED if group < 0 else PALETTE[group % len(PALETTE)])
    segment_table = column_table(
        {
            "x": segments.column("x").values,
            "y": segments.column("y").values,
            "xend": segments.column("xend").values,
            "yend": segments.column("yend").values,
            "colour": np.asarray(colours, dtype=str),
        }
    )

    # 叶标签：放在外圈（半径 + 0.10），沿切线旋转（右半侧 angle-90、左半侧 angle+90）。
    order = tree.leaf_order()
    angle = nodes.column("angle").values[order]
    radius = float(np.max(nodes.column("radius").values)) + 0.10
    radians = np.deg2rad(angle)
    rotation = np.where(np.cos(radians) >= 0.0, angle - 90.0, angle + 90.0)
    leaf_table = column_table(
        {
            "x": radius * np.cos(radians),
            "y": radius * np.sin(radians),
            "label": np.asarray([tree.labels[leaf] for leaf in order], dtype=str),
            "angle": rotation,
            "colour": np.asarray(
                [PALETTE[int(groups[leaf]) % len(PALETTE)] for leaf in order], dtype=str
            ),
        }
    )

    plot = (
        ggplot()
        + geom_segment(
            data=segment_table,
            mapping=aes(x="x", y="y", xend="xend", yend="yend", colour="colour"),
            linewidth=0.45,
            lineend="round",
        )
        + scale_colour_identity()
        + geom_text(
            data=leaf_table,
            mapping=aes(x="x", y="y", label="label", angle="angle", colour="colour"),
            size=2.2,
            hjust=0.5,
            vjust=0.5,
        )
        + scale_x_continuous(limits=(-1.28, 1.28), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(-1.28, 1.28), expand=(0.0, 0.0))
        + coord_equal()
        + theme_void()
        + theme(**{"plot.margin": margin(6, 6, 6, 6)})
    )
    return {"plot": plot, "size": SIZE}
