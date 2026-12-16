"""树状图入门：聚类树的矩形投影 + 叶端散点 + 4 个切分簇着色。

源：https://r-graph-gallery.com/334-basic-dendrogram-with-ggraph.html
（R Graph Gallery「Introduction to tree diagram with R and ggraph」）

原页 R（ggraph）：

    library(ggraph)
    library(igraph)
    # 边表 / 嵌套数据帧 → graph_from_data_frame()
    ggraph(mygraph, layout = "dendrogram") + geom_edge_link() + ...

复刻口径（与内核 `examples/sil1209/layout_tree.py` 的 `plot_96` 同一条，
SIL-1248 行 96 的证据即该脚本实跑 render+check 通过）：

- 原页教的是「从边表 / 嵌套列表建 ggraph 树」；gallery 侧用合成数据走聚类树
  这条等价入口：4 个组各 6 个二维点（`default_rng(1216)`，确定性），numpy 现算
  average linkage（UPGMA，无并列），再由 `ggcore.layout.tree` 出矩形投影坐标表；
  叶序与 R `hclust$order` 逐位一致（内核 `tests/test_layout_tree.py` 断言）；
- 齐根切 4 簇给每个叶上色，整棵子树同簇的分支继承簇色，混簇分支用深灰；
- 叶端散点按簇色画在 y=0 基线上，叶标签（`1-1` … `4-6`）放在基线下方；
- 布局只走现有 `geom_segment` / `geom_point` / `geom_text`，不新增 geom、
  不改 IR / 渲染器。

T3 降级口径：原页的 ggraph 主题 / 节点形状装饰不复刻（`theme_void` 白底）；
合成数据与原页示例数据不同，树形只保证「同一聚类结构」，不与 R 逐点对拍。
"""

import numpy as np
from ggcore.layout.tree import (
    Tree,
    tree_from_linkage,
    tree_layout,
    tree_nodes,
)
from ggcore.plot import (
    aes,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    scale_colour_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核复刻同幅。
SIZE = [4.0, 3.0]

#: 4 个簇的配色（来源站截图是蓝/橙/绿/紫系；具体色值不参与对拍）。
PALETTE = ("#3B6FB6", "#E08A2E", "#4C9A52", "#8A5AA8")
MIXED = "#333333"

#: 合成数据：4 个组各 6 个点，二维。
_GROUPS = 4
_PER_GROUP = 6


def _points() -> tuple[np.ndarray, list[str]]:
    rng = np.random.default_rng(1216)
    centres = np.asarray([[-2.2, -0.6], [1.8, -1.2], [-1.2, 1.9], [2.0, 1.6]])
    points = []
    labels = []
    for group in range(_GROUPS):
        jitter = rng.normal(scale=0.55, size=(_PER_GROUP, 2))
        for index in range(_PER_GROUP):
            points.append(centres[group] + jitter[index])
            labels.append(f"{group + 1}-{index + 1}")
    return np.asarray(points, dtype=np.float64), labels


def _average_linkage(points: np.ndarray) -> np.ndarray:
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
        assert best is not None
        value, left, right = best
        new_id = n + len(rows)
        rows.append([float(left), float(right), value])
        members[new_id] = members[left] + members[right]
        del members[left], members[right]
        active = [node for node in active if node not in (left, right)]
        active.append(new_id)
    return np.asarray(rows, dtype=np.float64)


def _tree() -> Tree:
    points, labels = _points()
    return tree_from_linkage(_average_linkage(points), labels=labels)


def _cut_groups(tree: Tree, k: int) -> np.ndarray:
    """把树齐根切 k 簇，返回每个叶的簇号（按叶序首次出现编号）。"""
    parent = list(range(tree.n_nodes))

    def find(node: int) -> int:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: int, right: int) -> None:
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


def _homogeneous(tree: Tree, groups: np.ndarray) -> np.ndarray:
    """每个节点是否整棵子树同簇；同簇给簇号，否则 -1。"""
    value = np.full(tree.n_nodes, -1, dtype=np.int64)
    value[: tree.n_leaves] = groups
    for node in range(tree.n_leaves, tree.n_nodes):
        left, right = int(tree.children[node, 0]), int(tree.children[node, 1])
        if value[left] >= 0 and value[left] == value[right]:
            value[node] = value[left]
    return value


def _colour_of(node: int, homogeneous: np.ndarray) -> str:
    group = int(homogeneous[node])
    return MIXED if group < 0 else PALETTE[group % len(PALETTE)]


def _segment_frame(segments, tree: Tree, homogeneous: np.ndarray) -> dict:
    colours = []
    for row in range(segments.nrows):
        child = int(segments.column("child").values[row])
        node = int(segments.column("node").values[row])
        colours.append(_colour_of(child if child >= 0 else node, homogeneous))
    return {
        "x": segments.column("x").values,
        "y": segments.column("y").values,
        "xend": segments.column("xend").values,
        "yend": segments.column("yend").values,
        "colour": np.asarray(colours, dtype=str),
    }


def _leaf_frame(nodes, tree: Tree, groups: np.ndarray, *, offset: float) -> dict:
    order = tree.leaf_order()
    leaf_colour = [PALETTE[int(groups[leaf]) % len(PALETTE)] for leaf in order]
    x = nodes.column("x").values[order]
    y = nodes.column("y").values[order] - offset
    return {
        "x": x,
        "y": y,
        "label": np.asarray([tree.labels[leaf] for leaf in order], dtype=str),
        "angle": np.zeros(tree.n_leaves),
        "colour": np.asarray(leaf_colour, dtype=str),
    }


def _rect_limits(nodes, *, bottom: float = 0.18) -> tuple[tuple[float, float], tuple[float, float]]:
    x = nodes.column("x").values
    y = nodes.column("y").values
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    pad = 0.045 * (xmax - xmin)
    span = ymax - ymin
    return (xmin - pad, xmax + pad), (ymin - bottom * span, ymax + 0.04 * span)


def _leaf_positions(nodes, tree: Tree, groups: np.ndarray) -> dict:
    """叶端坐标（矩形投影是 y=0），供散点使用。"""
    order = tree.leaf_order()
    return {
        "x": nodes.column("x").values[order],
        "y": nodes.column("y").values[order],
        "colour": np.asarray(
            [PALETTE[int(group) % len(PALETTE)] for group in groups[order]], dtype=str
        ),
    }


def build():
    tree = _tree()
    groups = _cut_groups(tree, 4)
    result = tree_layout(tree, projection="rectangular")
    segments, nodes = result.table, tree_nodes(tree, projection="rectangular")
    homogeneous = _homogeneous(tree, groups)
    frame = _segment_frame(segments, tree, homogeneous)
    labels = _leaf_frame(nodes, tree, groups, offset=0.06 * float(np.max(tree.height)))
    plot = (
        ggplot()
        + geom_segment(
            data=to_column_table(frame),
            mapping=aes(x="x", y="y", xend="xend", yend="yend", colour="colour"),
            linewidth=0.45,
            lineend="round",
        )
        + scale_colour_identity()
        + scale_x_continuous(limits=_rect_limits(nodes)[0], expand=(0.0, 0.0))
        + scale_y_continuous(limits=_rect_limits(nodes)[1], expand=(0.0, 0.0))
        + theme_void()
        + theme(**{"plot.margin": margin(6, 6, 6, 6)})
    )
    plot = plot + geom_text(
        data=to_column_table(labels),
        mapping=aes(x="x", y="y", label="label", angle="angle", colour="colour"),
        size=2.0,
        hjust=0.5,
        vjust=0.5,
    )
    points = _leaf_positions(nodes, tree, groups)
    return {
        "plot": plot + geom_point(
            data=to_column_table(points),
            mapping=aes(x="x", y="y", colour="colour"),
            size=1.1,
        ),
        "size": SIZE,
    }