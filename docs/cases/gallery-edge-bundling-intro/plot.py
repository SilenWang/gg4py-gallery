"""层次边捆绑图：圆形树 + 单色半透明捆绑边（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/309-intro-to-hierarchical-edge-bundling.html
（页面标题「Introduction to Hierarchical Edge Bundling with R」）。

原页是 ggraph / igraph 教学页：层次网络（树）+ 叶间连接邻接，用捆绑曲线检查
树叶子之间的连接。复刻沿用同一种输入（树 + 叶间关系），数据是确定性合成：
24 个叶分 4 簇（A1–A6 … D1–D6，手工 balanced linkage，固定高度），簇内全
连接（权重 1..4 轮转）、簇间每个首叶两两相连；与内核
examples/sil1209/layout_edge.py 的 plot_37() 同一条（边表见 data/edges.csv，
树结构见 data/tree_linkage.csv）。

口径：

- 布局全部走内核 ``ggcore.layout.edge.edge_bundle_layout``（纯 numpy，输出 pt
  坐标的长表折线；捆绑强度用默认 0.85 = D3 ``curveBundle`` 的 ``beta`` 默认）
  与 ``ggcore.layout.tree`` 的 circular 投影；
- 画图只走现有 ``geom_segment``（树枝）/ ``geom_point``（叶节点）/
  ``geom_text``（叶标签）/ ``geom_path``（捆绑边），没有新增 IR 图元，也没有
  改任何渲染器；
- 叶标签放在圆周外 6 pt，按切线方向旋转（右半 angle−90°、左半 angle+90°）；
- T3 降级口径（SIL-1248 report §4.1）：捆绑曲线形状与 ggraph / igraph 不逐
  像素对拍，端点 / 控制点 / 弦高几何断言 + 人工视觉签收。
"""

import numpy as np

from ggcore.layout import assemble_table
from ggcore.layout.edge import (
    DEFAULT_ANGLE_SMOOTHING,
    DEFAULT_NODE_RADIUS_PT,
    DEFAULT_RADIUS_PT,
    DEFAULT_STRENGTH,
    BundleEdge,
    edge_bundle_layout,
)
from ggcore.layout.tree import tree_from_linkage, tree_layout, tree_nodes
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme

#: 4.6 × 4.2 英寸，与内核复刻同幅。
SIZE = [4.6, 4.2]

RADIUS = DEFAULT_RADIUS_PT
NODE_RADIUS = DEFAULT_NODE_RADIUS_PT
#: 外圈叶标签再往外放 6 pt；坐标轴范围也按这个留边。
LABEL_OFFSET = 6.0
LIMIT = RADIUS + 34.0
EDGE_INK = "#4C78A8"
TREE_INK = "#555555"
INK = "#222222"

#: 每簇叶数；4 簇 × 6 = 24 个叶。
PER_GROUP = 6
GROUPS = 4
NAMES = tuple(
    f"{chr(ord('A') + group)}{index + 1}" for group in range(GROUPS) for index in range(PER_GROUP)
)


def _linkage():
    """手工 balanced linkage：pair 1、pair 合并 2、簇根 3、簇间 4/5/6。"""
    rows = []
    next_id = len(NAMES)
    group_roots = []
    for group in range(GROUPS):
        base = group * PER_GROUP
        pairs = []
        for pair in range(PER_GROUP // 2):
            rows.append([base + 2 * pair, base + 2 * pair + 1, 1.0])
            pairs.append(next_id)
            next_id += 1
        rows.append([pairs[0], pairs[1], 2.0])
        merged = next_id
        next_id += 1
        rows.append([merged, pairs[2], 3.0])
        group_roots.append(next_id)
        next_id += 1
    rows.append([group_roots[0], group_roots[1], 4.0])
    left = next_id
    next_id += 1
    rows.append([left, group_roots[2], 5.0])
    right = next_id
    next_id += 1
    rows.append([right, group_roots[3], 6.0])
    return np.asarray(rows, dtype=np.float64)


TREE = tree_from_linkage(_linkage(), labels=NAMES)


def _edges():
    """簇内全连接（权重 1..4 轮转）+ 簇间每个首叶两两相连。"""
    rows = []
    for first in range(len(NAMES)):
        for second in range(first + 1, len(NAMES)):
            group_first = first // PER_GROUP
            group_second = second // PER_GROUP
            if group_first == group_second:
                weight = 1 + ((first * 5 + second * 3) % 4)
                rows.append(BundleEdge(first, second, float(weight)))
            elif first % PER_GROUP == 0 and second % PER_GROUP == 0:
                rows.append(
                    BundleEdge(
                        first,
                        second,
                        2.0,
                        f"{NAMES[first]}–{NAMES[second]}",
                    )
                )
    return rows


EDGES = _edges()


def _result():
    return edge_bundle_layout(
        TREE,
        EDGES,
        strength=DEFAULT_STRENGTH,
        angle_smoothing=DEFAULT_ANGLE_SMOOTHING,
        radius_pt=RADIUS,
        node_radius_pt=NODE_RADIUS,
    )


def _tree_segments():
    segments = tree_layout(TREE, projection="circular", radius_pt=RADIUS)
    table = segments.table
    return assemble_table(
        {
            name: np.asarray(table.column(name).values, dtype=np.float64) * RADIUS
            if name in ("x", "y", "xend", "yend")
            else table.column(name).values
            for name in ("x", "y", "xend", "yend")
        }
    )


def _leaf_table(result):
    nodes = result.layer("nodes")
    leaf = np.asarray(nodes.column("leaf").values, dtype=np.int64) >= 0
    return assemble_table(
        {name: np.asarray(nodes.column(name).values)[leaf] for name in ("node", "x", "y", "angle")}
    )


def _leaf_labels():
    nodes = tree_nodes(TREE, projection="circular", radius_pt=RADIUS)
    angle = np.asarray(nodes.column("angle").values, dtype=np.float64)[: TREE.n_leaves]
    radians = np.deg2rad(angle)
    return assemble_table(
        {
            "x": (RADIUS + LABEL_OFFSET) * np.cos(radians),
            "y": (RADIUS + LABEL_OFFSET) * np.sin(radians),
            "label": np.asarray(NAMES, dtype=str),
            "angle": np.where(np.cos(radians) >= 0.0, angle - 90.0, angle + 90.0),
        }
    )


def _edge_table(result):
    """把布局长表复制一份（单色边不需要额外的颜色 / 线宽列）。"""
    table = result.table
    return assemble_table({name: table.column(name).values for name in table.names})


def build():
    result = _result()
    plot = (
        ggplot()
        + geom_segment(
            data=_tree_segments(),
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour=TREE_INK,
            linewidth=0.35,
            inherit_aes=False,
        )
        + geom_point(
            data=_leaf_table(result),
            mapping=aes(x="x", y="y"),
            size=0.9,
            colour=INK,
            inherit_aes=False,
        )
        + geom_text(
            data=_leaf_labels(),
            mapping=aes(x="x", y="y", label="label", angle="angle"),
            size=2.0,
            colour=INK,
            inherit_aes=False,
        )
        + geom_path(
            data=_edge_table(result),
            mapping=aes(x="x", y="y", group="group"),
            colour=EDGE_INK,
            linewidth=0.45,
            alpha=0.30,
            lineend="round",
            inherit_aes=False,
        )
        + scale_x_continuous(limits=(-LIMIT, LIMIT), expand=(0, 0))
        + scale_y_continuous(limits=(-LIMIT, LIMIT), expand=(0, 0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
        + labs(title="Hierarchical edge bundling")
    )
    return {"plot": plot, "size": SIZE}