"""图形示例：交互矩形树图的静态首帧（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/237-interactive-treemap.html
原页（R Graph Gallery #237「Interactive Treemap in R」）用 treemap + d3treeR 画
可点击缩放的两层矩形树图（group → subgroup）。**交互本身不在本次范围**：这里只取
它的数据、Set2 派生配色与两层嵌套，用同一套 treemapify() 布局画成静态首帧
（SIL-1248 seq 104 / SIL-1227 B3-INTERACTIVE 的静态首帧口径）。

口径（内核证据 `examples/sil1209/layout_treemap.py` 的 `plot_104()`，render+check
通过）：group → subgroup 两层 squarified 嵌套；组色是 Set2 三个基色派生的子树色
（9 个值原样取自 d3tree2 导出的 JSON，与内核证据同值）；源站最小的 subgroup-2
只有 1/97 面积、字放不下，treemap 也省略放不下的标签——这里把短边 < 0.12 npc 的
tile 从**文字层**剔掉（tile 本身照画），免得标签越界。T3 降级口径（SIL-1248
report §4.1）：交互（点击缩放 / unzoom）不复刻，只做静态首帧 + 布局不变量
（面积比 = value 比、无重叠、子 tile 落在父组内）+ 人工视觉签收。数据为确定性
内联值。
"""

import numpy as np

from ggcore.data import Column
from ggcore.layout import assemble_table
from ggcore.layout.treemap import treemapify
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: R Graph Gallery #237 的数据原样搬来（group-1 四个、group-2 两个、group-3 三个
#: subgroup，值 13/5/22/12/11/7/3/1/23）。源站的 subgroup 编号在每组里重新开始，
#: 所以「subgroup-1」会重复出现——分组键是 (group, subgroup)。
DATA = {
    "group": ["group-1"] * 4 + ["group-2"] * 2 + ["group-3"] * 3,
    "subgroup": [f"subgroup-{index}" for index in (1, 2, 3, 4, 1, 2, 1, 2, 3)],
    "value": [13.0, 5.0, 22.0, 12.0, 11.0, 7.0, 3.0, 1.0, 23.0],
}

#: 源站 `palette = "Set2"` + `type = "index"`：组色是 Set2 三个基色派生的子树色；
#: 9 个值原样取自 d3tree2 导出的 JSON（不是重新插值猜的）。键是 `group/subgroup`：
#: subgroup 编号跨组重复，只有拼上组名才能唯一映射。
PALETTE = {
    "group-1/subgroup-1": "#4baf7f",
    "group-1/subgroup-2": "#4baf8a",
    "group-1/subgroup-3": "#4baf95",
    "group-1/subgroup-4": "#4bafa0",
    "group-2/subgroup-1": "#e34f3c",
    "group-2/subgroup-2": "#e3873c",
    "group-3/subgroup-1": "#7493b7",
    "group-3/subgroup-2": "#7488b7",
    "group-3/subgroup-3": "#747db7",
}

SIZE = [4.5, 4.5]
#: 短边小于该值（npc 单位）的 tile 不放标签（源站同样省略放不下的字）。
MIN_SIDE = 0.12


def _decorated(result, min_side: float | None = None):
    """布局表 → 补中心点 / 配色键 / 标签列；min_side 非空时只保留短边够大的行。

    min_side 只作用于**文字层**（tile 本身照画），对应源站「放不下的标签省略」。
    """
    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    columns = {name: result.column(name) for name in result.names}
    columns["cx"] = (xmin + xmax) / 2.0
    columns["cy"] = (ymin + ymax) / 2.0
    # subgroup 编号跨组重复，配色键拼上组名才唯一。
    columns["fill_key"] = [
        f"{group}/{subgroup}"
        for group, subgroup in zip(
            result.column("group").values.tolist(),
            result.column("subgroup").values.tolist(),
            strict=True,
        )
    ]
    columns["lab"] = [
        f"{subgroup}\n{amount:g}"
        for subgroup, amount in zip(
            result.column("subgroup").values.tolist(),
            result.column("value").values.tolist(),
            strict=True,
        )
    ]
    if min_side is not None:
        keep = np.minimum(xmax - xmin, ymax - ymin) >= min_side
        if not keep.all():
            for name, column in columns.items():
                if isinstance(column, Column):
                    columns[name] = Column(
                        column.kind,
                        column.values[keep],
                        levels=column.levels,
                        na_mask=column.na_mask[keep],
                    )
                else:
                    columns[name] = np.asarray(column)[keep]
    return assemble_table(columns)


def _group_rects(result):
    """每个 group 的包围盒：子 tile 完全填满父矩形，所以 bbox 就是父矩形。"""
    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    groups = result.column("group").values
    order = list(dict.fromkeys(groups.tolist()))
    bounds = []
    for group in order:
        mask = groups == group
        bounds.append(
            (
                float(xmin[mask].min()),
                float(ymin[mask].min()),
                float(xmax[mask].max()),
                float(ymax[mask].max()),
            )
        )
    return order, bounds


def build():
    data = DATA
    frame = to_column_table(
        {
            **data,
            "tile": [
                f"{group}/{subgroup}"
                for group, subgroup in zip(data["group"], data["subgroup"], strict=True)
            ],
        }
    )
    result = treemapify(frame, "value", subgroup="group")

    tiles = _decorated(result)
    # 文字层：只保留短边够大的 tile（源站省略放不下的标签）。
    labels = _decorated(result, min_side=MIN_SIDE)
    order, bounds = _group_rects(result)

    figure = (
        ggplot(
            tiles,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_key"),
        )
        + geom_rect(colour="white", linewidth=0.6)
        + geom_text(
            data=labels,
            mapping=aes(x="cx", y="cy", label="lab"),
            size=2.2,
            colour="white",
            inherit_aes=False,
        )
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="Interactive Treemap in R")
        + theme_void(base_size=10)
        + theme(**{"legend.position": "none"})
    )
    for group, (x0, y0, x1, y1) in zip(order, bounds, strict=True):
        border = assemble_table(
            {"xmin": [x0], "ymin": [y0], "xmax": [x1], "ymax": [y1]}
        )
        figure = figure + geom_rect(
            data=border,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill=None,
            colour="white",
            linewidth=1.4,
            inherit_aes=False,
        )
        # 组名标在父矩形左上角内缩位置（嵌套关系的文字标注）。
        corner = assemble_table({"x": [x0 + 0.025], "y": [y1 - 0.015], "lab": [group]})
        figure = figure + geom_text(
            data=corner,
            mapping=aes(x="x", y="y", label="lab"),
            size=1.9,
            colour="white",
            hjust=0.0,
            vjust=1.0,
            inherit_aes=False,
        )
    return {"plot": figure, "size": SIZE}