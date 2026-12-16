"""图形示例：聚类树状图 + 叶端簇色条（SRplot dendrogram 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_dendrogram_plot_018_en
原图：SRplot（微生信）的 dendrogram 模块——矩阵数据（行 = 样品、列 = 变量）
做距离矩阵与层次聚类，矩形树状图展示，可按大类数给分支着色（聚类热图的前置
形态：树 + 叶端一列簇色条）。

口径（SIL-1248 seq 121，内核证据 `examples/sil1209/layout_tree.py` 的
`plot_121()`，render+check 通过）：页面不公开源码，按 demo 数据与表单参数复刻。
gallery 用 SIL-1216 核验夹具的固定种子合成数据（4 组 × 6 点、二维，种子
1216），点值内联进本文件（浏览器里不跑 RNG；全文见 data/points.csv）。
average linkage（UPGMA，numpy 实现、无并列）→ 内核 `ggcore.layout.tree` 的
rectangular 投影；分支按 4 个切分簇着色（子树同簇给簇色、跨簇灰色），叶端加
一列簇色条（`geom_rect` + `scale_fill_identity`）——SRplot 风格的聚类热图前置
形态。T3 降级口径（SIL-1248 report §4.1）：不与 SRplot 页面逐值对拍，布局
不变量 + 人工视觉签收。
"""

import numpy as np

from ggcore.layout import column_table
from ggcore.layout.tree import tree_from_linkage, tree_layout, tree_nodes
from ggcore.plot import (
    aes,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    scale_colour_identity,
    scale_fill_identity,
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
    result = tree_layout(tree, projection="rectangular")
    nodes = tree_nodes(tree, projection="rectangular")
    segments = result.table

    # 分支着色：子树同簇给簇色，否则灰色。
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

    # 叶标签：叶端下方 0.06 × 树高处，按簇着色。
    order = tree.leaf_order()
    offset = 0.06 * float(np.max(tree.height))
    leaf_table = column_table(
        {
            "x": nodes.column("x").values[order],
            "y": nodes.column("y").values[order] - offset,
            "label": np.asarray([tree.labels[leaf] for leaf in order], dtype=str),
            "angle": np.zeros(tree.n_leaves),
            "colour": np.asarray(
                [PALETTE[int(groups[leaf]) % len(PALETTE)] for leaf in order], dtype=str
            ),
        }
    )

    # 坐标范围：内核证据 _rect_limits 的口径，bottom=0.32 给叶端色条留位。
    x = nodes.column("x").values
    y = nodes.column("y").values
    xmin, xmax = float(np.min(x)), float(np.max(x))
    ymin, ymax = float(np.min(y)), float(np.max(y))
    pad = 0.045 * (xmax - xmin)
    span = ymax - ymin

    plot = (
        ggplot()
        + geom_segment(
            data=segment_table,
            mapping=aes(x="x", y="y", xend="xend", yend="yend", colour="colour"),
            linewidth=0.45,
            lineend="round",
        )
        + scale_colour_identity()
        + scale_x_continuous(limits=(xmin - pad, xmax + pad), expand=(0.0, 0.0))
        + scale_y_continuous(
            limits=(ymin - 0.32 * span, ymax + 0.04 * span), expand=(0.0, 0.0)
        )
        + theme_void()
        + theme(**{"plot.margin": margin(6, 6, 6, 6)})
        + geom_text(
            data=leaf_table,
            mapping=aes(x="x", y="y", label="label", angle="angle", colour="colour"),
            size=2.0,
            hjust=0.5,
            vjust=0.5,
        )
    )

    # 叶端一列簇色条（SRplot 风格，聚类热图的前置形态）：每叶一格，
    # 高度在树高 0.12–0.22 倍之间，宽度恰占叶距。
    tree_max = float(np.max(tree.height))
    step = 1.0 / tree.n_leaves
    leaf_x = nodes.column("x").values[order]
    strip = column_table(
        {
            "xmin": leaf_x - 0.5 * step,
            "xmax": leaf_x + 0.5 * step,
            "ymin": np.full(tree.n_leaves, -0.22 * tree_max),
            "ymax": np.full(tree.n_leaves, -0.12 * tree_max),
            "fill": np.asarray(
                [PALETTE[int(group) % len(PALETTE)] for group in groups[order]], dtype=str
            ),
        }
    )
    plot = plot + geom_rect(
        data=strip,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
        colour="white",
        linewidth=0.2,
    ) + scale_fill_identity()
    return {"plot": plot, "size": SIZE}
