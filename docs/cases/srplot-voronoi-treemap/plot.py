"""Voronoi 树图：两级嵌套的类别 → 条目布局（SRplot 复刻）。

源：SRplot「Voronoi treemaps」
https://www.bioinformatics.com.cn/plot_basic_voronoi_treemaps_plot_079_en
（页面无源码，按 demo 数据与表单参数复刻）。

口径：两级数据（类别 → 条目 → 计数，4 类 × 5 条目），确定性合成值，用来核对
层级与标签，不声称是真实统计；值刻意取在相近量级（无权 Voronoi 的单元面积
近似相等，值差太大时图上会明显不成比例）。无权版本的口径（SIL-1226）：每个
父区域内的单元面积只由种子位置决定；``count`` 只用于标签与「加权版本应占多少
面积」的对照，**不驱动单元大小**——源站用加性加权 Voronoi，加权版不在本次
复刻范围（见内核 docs/notes/layout.md §12.4）。

布局用内核 ``ggcore.layout.voronoi.voronoi_treemap``（纯 numpy：Bowyer–Watson
Delaunay + 半平面裁剪 + 固定轮数 Lloyd），画图只走现有 ``geom_polygon`` /
``geom_path`` / ``geom_text``，不新增 geom、不改 IR / 渲染器；与内核
examples/sil1209/layout_voronoi.py 的 plot_136() 同一条。类别标签放在父区域
左上角的内缩位置，条目名写在单元中心，白色描边是单元边界、深色轮廓是类别
大洲边界。T3 降级口径（SIL-1248 report §4.1）：单元面积不与 count 成比例
（无权口径），几何断言 + 人工视觉签收。
"""

import numpy as np

from ggcore.layout.voronoi import voronoi_treemap
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_path,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.6 × 4.6 英寸，与内核复刻同幅。
SIZE = [4.6, 4.6]

#: SRplot 行 136 的两级数据（类别 → 条目 → 计数），逐值内联（全文见
#: data/treemap.csv）。值刻意取在相近量级：无权 Voronoi 的单元面积近似相等，
#: 值差太大时图上会明显不成比例；加权版才是源站的严格口径。条目名用短名，
#: 避免小单元里标签溢出。
DATA = {
    "class": [
        "Amino acids",
        "Amino acids",
        "Amino acids",
        "Amino acids",
        "Amino acids",
        "Fatty acids",
        "Fatty acids",
        "Fatty acids",
        "Fatty acids",
        "Fatty acids",
        "Carbohydrates",
        "Carbohydrates",
        "Carbohydrates",
        "Carbohydrates",
        "Carbohydrates",
        "Nucleotides",
        "Nucleotides",
        "Nucleotides",
        "Nucleotides",
        "Nucleotides",
    ],
    "compound": [
        "Ala",
        "Gly",
        "Ser",
        "Pro",
        "Leu",
        "C16:0",
        "C18:1",
        "C18:2",
        "C14:0",
        "C20:4",
        "Glc",
        "Fru",
        "Suc",
        "Mal",
        "Lac",
        "ATP",
        "GTP",
        "NAD",
        "FAD",
        "CoA",
    ],
    "count": [
        15.0,
        14.0,
        12.0,
        10.0,
        9.0,
        14.0,
        13.0,
        11.0,
        10.0,
        8.0,
        13.0,
        12.0,
        11.0,
        9.0,
        7.0,
        12.0,
        11.0,
        10.0,
        9.0,
        8.0,
    ],
}

#: 顶层类别的配色（与既有 B2 示例同一套柔和色）。
GROUP_COLOURS = {
    "Amino acids": "#4C72B0",
    "Fatty acids": "#DD8452",
    "Carbohydrates": "#55A868",
    "Nucleotides": "#C44E52",
}


def _group_fill(result):
    """单元主表 + 按父区域类别的填色列。"""
    parents = result.table.column("parent").values.tolist()
    names = list(dict.fromkeys(parents))
    fallback = ("#8172B3", "#937860", "#DA8BC3", "#B07AA1")
    colours = {
        name: GROUP_COLOURS.get(name, fallback[index % len(fallback)])
        for index, name in enumerate(names)
    }
    frame = {
        name: result.table.column(name).values.tolist()
        for name in ("x", "y", "group", "label", "value", "parent", "path")
    }
    frame["fill"] = [colours[parent] for parent in parents]
    return frame


def _polygon_map(table, key="group"):
    """分组多边形表 → ``{组名: (n, 2) 顶点数组}``。"""
    keys = table.column(key).values.tolist()
    xs = table.column("x").values
    ys = table.column("y").values
    polygons = {}
    for name, x, y in zip(keys, xs, ys, strict=True):
        polygons.setdefault(name, []).append([float(x), float(y)])
    return {name: np.asarray(points) for name, points in polygons.items()}


def _outline_frame(result):
    """父区域轮廓（每个父多边形闭合），用于画大洲边界。"""
    table = result.layer("parents")
    xs = table.column("x").values
    ys = table.column("y").values
    groups = table.column("group").values.tolist()
    frame = {"x": [], "y": [], "group": []}
    for group in dict.fromkeys(groups):
        indices = [index for index, name in enumerate(groups) if name == group]
        ring_x = [float(xs[index]) for index in indices]
        ring_y = [float(ys[index]) for index in indices]
        frame["x"].extend(ring_x + ring_x[:1])
        frame["y"].extend(ring_y + ring_y[:1])
        frame["group"].extend([group] * (len(ring_x) + 1))
    return frame


def _text_frame(result, layer):
    table = result.layer(layer)
    return {
        "x": table.column("x").values.tolist(),
        "y": table.column("y").values.tolist(),
        "label": table.column("label").values.tolist(),
    }


def _group_text_frame(result):
    """类别标签放在父区域左上角的内缩位置，避开内部单元边界。"""
    parents = _polygon_map(result.layer("parents"), key="path")
    table = result.layer("groups")
    paths = table.column("path").values.tolist()
    labels = table.column("label").values.tolist()
    values = table.column("value").values
    seen = {}
    for index, path in enumerate(paths):
        seen.setdefault(path, index)
    frame = {"x": [], "y": [], "label": []}
    for path, index in seen.items():
        polygon = parents[path]
        xmin, ymin = polygon.min(axis=0)
        xmax, ymax = polygon.max(axis=0)
        frame["x"].append(float(xmin + 0.03 * (xmax - xmin)))
        frame["y"].append(float(ymax - 0.03 * (ymax - ymin)))
        frame["label"].append(f"{labels[index]}\n{values[index]:.1f}")
    return frame


def build():
    # 行 136 的布局（每次 build 都重新算，纯 numpy、无随机，跨进程一致）。
    result = voronoi_treemap(
        to_column_table(DATA),
        "count",
        levels=("class", "compound"),
        xlim=(0.0, 1.0),
        ylim=(0.0, 1.0),
    )
    frame = _group_fill(result)
    fills = {colour: colour for colour in dict.fromkeys(frame["fill"])}
    groups = _group_text_frame(result)
    compounds = _text_frame(result, "labels")
    outline = _outline_frame(result)
    plot = (
        ggplot(
            to_column_table(frame),
            aes(x="x", y="y", group="group", fill="fill"),
        )
        + geom_polygon(colour="#FFFFFF", linewidth=0.35)
        + geom_path(
            data=to_column_table(outline),
            mapping=aes(x="x", y="y", group="group"),
            inherit_aes=False,
            colour="#2F2F2F",
            linewidth=0.55,
        )
        + scale_fill_manual(values=fills)
        + geom_text(
            data=to_column_table(groups),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=2.2,
            colour="#FFFFFF",
            fontface="bold",
            hjust=0.0,
            vjust=1.0,
        )
        + geom_text(
            data=to_column_table(compounds),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=1.35,
            colour="#FFFFFF",
        )
        + coord_fixed()
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + theme_void()
        + theme(
            **{
                "legend.position": "none",
                "plot.margin": margin(4, 4, 4, 4),
            }
        )
    )
    return {"plot": plot, "size": SIZE}