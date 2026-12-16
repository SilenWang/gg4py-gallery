"""图形示例：SRplot 风格的两级矩形树图（区域 → 条目 + 数值）。

源：https://www.bioinformatics.com.cn/plot_basic_treemap_063_en
SRplot（微生信）「树图（treemap）」：用不同大小的矩形展示不同数值，大的数值占
的空间大，小的占空间小，并可按层级关系着色（页面无源码，按 demo 数据与表单参数
复刻）。

口径（SIL-1248 seq 134，内核证据 `examples/sil1209/layout_treemap.py` 的
`plot_134()`，render+check 通过）：区域 → 条目两级 squarified 嵌套
（`treemapify(..., subgroup="region")`，SIL-1217 B2-TREEMAP 收口模块），value
驱动面积，区域配色（与内核证据 PALETTES[134] 同值），每块标「条目名 + 数值」，
区域父矩形加白色粗边框。T3 降级口径（SIL-1248 report §4.1）：不与 SRplot 的 R
实现逐值对拍，只做布局不变量（面积比 = value 比、无重叠、子 tile 落在区域内）
+ 人工视觉签收。数据为确定性内联值（与内核证据脚本 DATA[134] 同值）。
"""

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

#: 区域 → 条目两级数据（确定性内联值，与内核证据脚本 DATA[134] 同值）。
DATA = {
    "region": ["North", "North", "North", "South", "South", "East", "East", "West"],
    "item": ["N-1", "N-2", "N-3", "S-1", "S-2", "E-1", "E-2", "W-1"],
    "value": [18.0, 11.0, 7.0, 14.0, 6.0, 12.0, 8.0, 5.0],
}

#: 区域配色（与内核证据脚本 PALETTES[134] 同值）。
PALETTE = {
    "North": "#5b8ff9",
    "South": "#5ad8a6",
    "East": "#f6bd16",
    "West": "#e8684a",
}

SIZE = [4.5, 4.5]


def build():
    result = treemapify(to_column_table(DATA), "value", subgroup="region")
    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    columns = {name: result.column(name) for name in result.names}
    columns["cx"] = (xmin + xmax) / 2.0
    columns["cy"] = (ymin + ymax) / 2.0
    columns["fill_key"] = result.column("region")
    columns["lab"] = [
        f"{name}\n{amount:g}"
        for name, amount in zip(
            result.column("item").values.tolist(),
            result.column("value").values.tolist(),
            strict=True,
        )
    ]
    decorated = assemble_table(columns)

    figure = (
        ggplot(
            decorated,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_key"),
        )
        + geom_rect(colour="white", linewidth=0.8)
        + geom_text(mapping=aes(x="cx", y="cy", label="lab"), size=2.3, colour="white")
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="treemap")
        + theme_void(base_size=10)
        + theme(**{"legend.position": "none"})
    )

    # 区域父矩形：子 tile 完全填满父矩形，包围盒就是父矩形；白色粗边框标嵌套。
    regions = result.column("region").values
    for region in dict.fromkeys(regions.tolist()):
        mask = regions == region
        border = assemble_table(
            {
                "xmin": [float(xmin[mask].min())],
                "ymin": [float(ymin[mask].min())],
                "xmax": [float(xmax[mask].max())],
                "ymax": [float(ymax[mask].max())],
            }
        )
        figure = figure + geom_rect(
            data=border,
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            fill=None,
            colour="white",
            linewidth=1.4,
            inherit_aes=False,
        )
    return {"plot": figure, "size": SIZE}