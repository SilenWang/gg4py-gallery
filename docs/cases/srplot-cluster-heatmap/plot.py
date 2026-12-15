"""聚类热图（SRplot 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_cluster_heatmap_063_en
原图：pheatmap 风格的聚类热图——行/列各一棵树 + 切分留白 + 注释轨道 +
热图本体 + 色阶图例。

口径（T3 降级）：
- 行/列顺序来自 complete linkage 聚类（pheatmap 默认），布局层不做距离计算；
- 注释轨道（离散 Gene class / 连续 Mean 与列向 Group）边界与 tile 严格对齐；
- 配色照 pheatmap 默认（`rev(brewer.pal(7, "RdYlBu"))` 的线性插值）。
"""

import numpy as np

from ggcore.layout.heatmap import heatmap_layout
from ggcore.layout.tree import tree_from_linkage
from ggcore.plot import (
    aes,
    coord_equal,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    scale_fill_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

SIZE = [7.0, 7.0]

#: 热图本体（pt）。36 行 × 10 列。
BODY_WIDTH = 300.0
BODY_HEIGHT = 300.0
N_GENES = 36
N_SAMPLES = 10

#: 行注释的四个基因类别（每类 9 个基因）。
GENE_CLASSES = ("Kinase", "TF", "Receptor", "Other")
#: 列注释的两个样本组（每组 5 个）。
SAMPLE_GROUPS = ("Control", "Treated")

#: pheatmap 默认色板 `rev(brewer.pal(7, "RdYlBu"))` 的 7 个锚点（低 → 高）。
_HEAT_ANCHORS = (
    "#313695",
    "#4575B4",
    "#ABD9E9",
    "#FFFFBF",
    "#FEE090",
    "#F46D43",
    "#A50026",
)
#: 注释轨道配色（离散）：每类一个固定色。
_TRACK_COLORS = ("#1B9E77", "#D95F02", "#7570B3", "#E7298A", "#66A61E", "#E6AB02")
NA_COLOR = "#DDDDDD"
BORDER = "#9E9E9E"
INK = "#333333"


def _matrix():
    """合成数据：4 个基因块 × 2 个样本组。"""
    rng = np.random.default_rng(1220)
    gene_class = np.repeat(np.arange(len(GENE_CLASSES)), N_GENES // len(GENE_CLASSES))
    sample_group = np.repeat(np.arange(len(SAMPLE_GROUPS)), N_SAMPLES // len(SAMPLE_GROUPS))
    block = np.zeros((N_GENES, N_SAMPLES))
    for gene in range(N_GENES):
        for sample in range(N_SAMPLES):
            same = 1.0 if int(gene_class[gene]) == int(sample_group[sample]) else -1.0
            block[gene, sample] = 2.2 * same + 0.5 * int(gene_class[gene])
    noise = rng.normal(scale=0.55, size=(N_GENES, N_SAMPLES))
    return block + noise, gene_class, sample_group


def _complete_linkage(points: np.ndarray) -> np.ndarray:
    """complete linkage，返回 scipy 风格 `(n−1)×3`。"""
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
                value = float(np.max(distance[np.ix_(members[left], members[right])]))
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


def _tree(points: np.ndarray, labels: list[str]):
    return tree_from_linkage(_complete_linkage(points), labels=labels)


def _ramp(steps: int = 100) -> np.ndarray:
    """7 个锚点线性插值成 `steps` 档。"""
    anchors = np.asarray(
        [[int(color[index : index + 2], 16) for index in (1, 3, 5)] for color in _HEAT_ANCHORS],
        dtype=np.float64,
    )
    positions = np.linspace(0.0, 1.0, anchors.shape[0])
    targets = np.linspace(0.0, 1.0, steps)
    rgb = np.stack([np.interp(targets, positions, anchors[:, channel]) for channel in range(3)])
    return np.asarray(
        [
            f"#{int(rgb[0, index]):02X}{int(rgb[1, index]):02X}{int(rgb[2, index]):02X}"
            for index in range(steps)
        ],
        dtype=object,
    )


def _colourise(values: np.ndarray, steps: int = 100) -> np.ndarray:
    ramp = _ramp(steps)
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        return np.asarray([NA_COLOR] * values.size, dtype=object)
    breaks = np.linspace(float(np.min(finite)), float(np.max(finite)), steps + 1)
    index = np.clip(np.searchsorted(breaks, values, side="right") - 1, 0, steps - 1)
    colours = ramp[index]
    colours[~np.isfinite(values)] = NA_COLOR
    return colours


def _heatmap():
    matrix, gene_class, sample_group = _matrix()
    row_labels = [f"G{index + 1:02d}" for index in range(N_GENES)]
    col_labels = [f"S{index + 1:02d}" for index in range(N_SAMPLES)]
    row_tree = _tree(matrix, row_labels)
    col_tree = _tree(matrix.T, col_labels)
    layout = heatmap_layout(
        matrix,
        row_tree=row_tree,
        col_tree=col_tree,
        cutree_rows=len(GENE_CLASSES),
        cutree_cols=len(SAMPLE_GROUPS),
        row_annotation={
            "Gene class": [GENE_CLASSES[int(value)] for value in gene_class],
            "Mean": np.mean(matrix, axis=1),
        },
        col_annotation={"Group": [SAMPLE_GROUPS[int(value)] for value in sample_group]},
        body_width=BODY_WIDTH,
        body_height=BODY_HEIGHT,
    )
    return matrix, layout


def _tiles_frame(matrix: np.ndarray, layout) -> dict:
    table = layout.tiles.table
    values = table.column("value").values
    return {
        "xmin": table.column("xmin").values,
        "xmax": table.column("xmax").values,
        "ymin": table.column("ymin").values,
        "ymax": table.column("ymax").values,
        "fill": _colourise(values),
    }


def _tree_frame(layout) -> dict:
    frames = [result.table for result in (layout.row_tree, layout.col_tree) if result is not None]
    x, y, xend, yend = [], [], [], []
    for table in frames:
        x.append(table.column("x").values)
        y.append(table.column("y").values)
        xend.append(table.column("xend").values)
        yend.append(table.column("yend").values)
    return {
        "x": np.concatenate(x),
        "y": np.concatenate(y),
        "xend": np.concatenate(xend),
        "yend": np.concatenate(yend),
    }


def _track_frames(layout) -> tuple[dict, dict]:
    boxes: list[dict] = []
    fills: list[np.ndarray] = []
    for tracks in (layout.row_tracks, layout.col_tracks):
        for name in tracks:
            table = tracks[name].table
            kind = str(table.column("kind").values[0])
            values = table.column("value").values
            if kind == "continuous":
                colours = _colourise(values, steps=32)
            else:
                codes = np.nan_to_num(values, nan=-1.0).astype(np.int64)
                colours = np.asarray(
                    [
                        NA_COLOR if code < 0 else _TRACK_COLORS[code % len(_TRACK_COLORS)]
                        for code in codes
                    ],
                    dtype=object,
                )
            boxes.append(
                {
                    "xmin": table.column("xmin").values,
                    "xmax": table.column("xmax").values,
                    "ymin": table.column("ymin").values,
                    "ymax": table.column("ymax").values,
                }
            )
            fills.append(colours)
    return (
        {
            name: np.concatenate([box[name] for box in boxes])
            for name in ("xmin", "xmax", "ymin", "ymax")
        },
        {"fill": np.concatenate(fills)},
    )


def _label_frames(layout) -> tuple[dict, dict]:
    row_table = layout.row_labels.table
    col_table = layout.col_labels.table
    rows = {
        "x": row_table.column("x").values,
        "y": row_table.column("y").values,
        "label": row_table.column("label").values,
        "angle": row_table.column("angle").values,
        "size": np.full(row_table.nrows, 1.3),
    }
    cols = {
        "x": col_table.column("x").values,
        "y": col_table.column("y").values,
        "label": col_table.column("label").values,
        "angle": col_table.column("angle").values,
        "size": np.full(col_table.nrows, 1.6),
    }
    return rows, cols


def _legend_frame(layout, matrix: np.ndarray) -> tuple[dict, dict]:
    """右侧色阶条 + 刻度 + 注释轨道图例。"""
    body = layout.body
    width = 9.0
    height = min(150.0, body[3] - body[1])
    left = body[2] + 45.0
    top = body[1] + 0.5 * (body[3] - body[1]) + 0.5 * height
    bottom = top - height
    steps = 64
    ramp = _ramp(steps)
    colours = ramp[::-1]
    ys = np.linspace(bottom, top, steps + 1)
    boxes = {
        "xmin": np.full(steps, left),
        "xmax": np.full(steps, left + width),
        "ymin": ys[:-1],
        "ymax": ys[1:],
        "fill": colours,
    }
    finite = matrix[np.isfinite(matrix)]
    ticks = np.linspace(float(np.min(finite)), float(np.max(finite)), 5)
    tick_y = bottom + (ticks - ticks[0]) / (ticks[-1] - ticks[0]) * height
    scale_labels = {
        "x": np.full(5, left + width + 4.0),
        "y": tick_y,
        "label": np.asarray([f"{value:.1f}" for value in ticks], dtype=object),
        "size": np.full(5, 1.8),
    }
    legend_boxes = {name: boxes[name].tolist() for name in boxes}
    legend_labels = {name: scale_labels[name].tolist() for name in scale_labels}
    y = bottom - 16.0
    for name in list(layout.row_tracks) + list(layout.col_tracks):
        table = (layout.row_tracks.get(name) or layout.col_tracks.get(name)).table
        if str(table.column("kind").values[0]) != "discrete":
            continue
        pairs = sorted(
            {
                (int(code), str(level))
                for code, level in zip(
                    table.column("value").values,
                    table.column("level").values,
                    strict=False,
                )
                if np.isfinite(code)
            }
        )
        for code, level in pairs:
            legend_boxes["xmin"].append(left)
            legend_boxes["xmax"].append(left + 9.0)
            legend_boxes["ymin"].append(y - 6.0)
            legend_boxes["ymax"].append(y)
            legend_boxes["fill"].append(_TRACK_COLORS[code % len(_TRACK_COLORS)])
            legend_labels["x"].append(left + 12.0)
            legend_labels["y"].append(y - 3.0)
            legend_labels["label"].append(level)
            legend_labels["size"].append(1.7)
            y -= 9.0
        y -= 3.0
    return (
        {
            name: np.asarray(values, dtype=object if name == "fill" else np.float64)
            for name, values in legend_boxes.items()
        },
        {
            "x": np.asarray(legend_labels["x"], dtype=np.float64),
            "y": np.asarray(legend_labels["y"], dtype=np.float64),
            "label": np.asarray(legend_labels["label"], dtype=object),
            "size": np.asarray(legend_labels["size"], dtype=np.float64),
        },
    )


def build():
    matrix, layout = _heatmap()
    tiles = _tiles_frame(matrix, layout)
    segment = _tree_frame(layout)
    track_boxes, track_fills = _track_frames(layout)
    row_labels, col_labels = _label_frames(layout)
    legend_boxes, legend_labels = _legend_frame(layout, matrix)

    xmin, ymin, xmax, ymax = layout.bounds
    p = (
        ggplot()
        + geom_rect(
            data=to_column_table(tiles),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
            colour=BORDER,
            linewidth=0.08,
        )
        + geom_rect(
            data=to_column_table({**track_boxes, **track_fills}),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
            colour=BORDER,
            linewidth=0.08,
        )
        + geom_segment(
            data=to_column_table(segment),
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            linewidth=0.4,
            colour=INK,
            lineend="round",
        )
        + geom_text(
            data=to_column_table(row_labels),
            mapping=aes(x="x", y="y", label="label", angle="angle", size="size"),
            hjust=0.0,
            vjust=0.5,
            colour=INK,
        )
        + geom_text(
            data=to_column_table(col_labels),
            mapping=aes(x="x", y="y", label="label", angle="angle", size="size"),
            hjust=0.0,
            vjust=0.5,
            colour=INK,
        )
        + geom_rect(
            data=to_column_table(legend_boxes),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
            colour=NA_COLOR,
            linewidth=0.05,
        )
        + geom_text(
            data=to_column_table(legend_labels),
            mapping=aes(x="x", y="y", label="label", size="size"),
            hjust=0.0,
            vjust=0.5,
            colour=INK,
        )
        + scale_fill_identity()
        + scale_size_identity()
        + scale_x_continuous(
            limits=(xmin - 4.0, max(xmax + 10.0, layout.body[2] + 45.0 + 9.0 + 46.0)),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=(ymin - 42.0, ymax + 6.0), expand=(0.0, 0.0))
        + coord_equal()
        + theme_void()
        + theme(**{"plot.margin": margin(4, 4, 4, 4)})
    )
    return {"plot": p, "size": SIZE}