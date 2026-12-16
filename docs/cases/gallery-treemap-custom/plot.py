"""图形示例：自定义配色 / 起始角 / 数值标签的矩形树图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/236-custom-your-treemap.html
原页（R Graph Gallery #236「Customize your R treemap」）用 treemap 包画矩形树图，
演示自定义配色、起始角、边框与标签外观（fontsize / fontcolor / align 按层级给）。

口径（SIL-1248 seq 103，内核证据 `examples/sil1209/layout_treemap.py` 的
`plot_103()`，render+check 通过）：树图划分走内核 `ggcore.layout.treemap.treemapify()`
（squarified 家族，SIL-1217 B2-TREEMAP 收口模块），自定义起始角 `start="topright"`、
切片布局 `layout="scol"`；6 个 sector 的 share 值驱动面积，每块标「sector 名 + 数值」。
T3 降级口径（SIL-1248 report §4.1）：不与 R 的 treemap 包逐值对拍，只做布局不变量
（面积比 = share 比、无重叠、不越界）+ 人工视觉签收。数据为确定性内联值。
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

#: 6 个部门的占比（%，确定性内联值，与内核证据脚本 DATA[103] 同值）。
DATA = {
    "sector": ["Energy", "Industry", "Transport", "Buildings", "Agriculture", "Other"],
    "share": [31.0, 24.0, 18.0, 12.0, 9.0, 6.0],
}

#: 自定义配色（与内核证据脚本 PALETTES[103] 同值）。
PALETTE = {
    "Energy": "#264653",
    "Industry": "#2a9d8f",
    "Transport": "#e9c46a",
    "Buildings": "#f4a261",
    "Agriculture": "#e76f51",
    "Other": "#8d99ae",
}

SIZE = [4.5, 4.5]


def build():
    # 自定义起始角（topright）+ 切片布局（scol）：原页「customize」的两个主抓手。
    result = treemapify(to_column_table(DATA), "share", start="topright", layout="scol")
    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    columns = {name: result.column(name) for name in result.names}
    columns["cx"] = (xmin + xmax) / 2.0
    columns["cy"] = (ymin + ymax) / 2.0
    columns["fill_key"] = result.column("sector")
    # 标签：sector 名 + 数值（换行两行，与内核证据同口径）。
    columns["lab"] = [
        f"{name}\n{amount:g}"
        for name, amount in zip(
            result.column("sector").values.tolist(),
            result.column("share").values.tolist(),
            strict=True,
        )
    ]
    decorated = assemble_table(columns)

    figure = (
        ggplot(
            decorated,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_key"),
        )
        + geom_rect(colour="white", linewidth=1.0)
        + geom_text(mapping=aes(x="cx", y="cy", label="lab"), size=2.5, colour="white")
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="Customize your R treemap")
        + theme_void(base_size=10)
        + theme(**{"legend.position": "none"})
    )
    return {"plot": figure, "size": SIZE}