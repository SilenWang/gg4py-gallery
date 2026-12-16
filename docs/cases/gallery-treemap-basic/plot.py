"""图形示例：最基础的矩形树图（R Graph Gallery #234 复刻）。

源：https://r-graph-gallery.com/234-a-very-basic-treemap.html
原图：`treemap` 包的最基础单层树状图——`index` 给分组、`vSize` 给数值，
每块 tile 的面积与数值成正比。

口径（SIL-1248 seq 101，内核证据 `examples/sil1209/layout_treemap.py` 的
`plot_101()`，render+check 通过）：原页是 3 组演示数据；gallery 用内核证据的
G20 迷你数据集（国家 / 大洲 / GDP，单位：万亿美元）逐值内联（全文见
data/g20.csv）。布局用内核 `ggcore.layout.treemap.treemapify`（squarified，
口径对齐 R treemapify）做单层划分；tile 面积与 gdp 成正比（面积误差 ≤ 0.5%、
无重叠、tile 都在 [0, 1] 内）；白色描边分块，标签只写国家名，图例不画
（`legend.position = "none"`）。T3 降级口径（SIL-1248 report §4.1）：不与 R
的 treemap 逐值对拍，只做布局不变量（面积比 = 数值比、无重叠）+ 人工视觉签收。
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

SIZE = [4, 4]

#: G20 口径的迷你数据集（国家 / 大洲 / GDP，单位：万亿美元）。
COUNTRY = [
    "China",
    "United States",
    "Japan",
    "Germany",
    "India",
    "United Kingdom",
    "France",
    "Brazil",
]
CONTINENT = [
    "Asia",
    "North America",
    "Asia",
    "Europe",
    "Asia",
    "Europe",
    "Europe",
    "South America",
]
GDP = [19.9, 19.4, 5.1, 4.5, 3.5, 3.3, 3.0, 2.1]

#: 大洲配色（与内核证据脚本 PALETTES[101] 同值）。
PALETTE = {
    "Asia": "#4e79a7",
    "North America": "#f28e2b",
    "Europe": "#59a14f",
    "South America": "#e15759",
}


def build():
    table = to_column_table({"country": COUNTRY, "continent": CONTINENT, "gdp": GDP})
    result = treemapify(table, "gdp")

    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    decorated = assemble_table(
        {
            "xmin": xmin,
            "xmax": xmax,
            "ymin": ymin,
            "ymax": ymax,
            "fill_key": result.column("continent"),
            "cx": (xmin + xmax) / 2.0,
            "cy": (ymin + ymax) / 2.0,
            "lab": result.column("country"),
        }
    )

    figure = (
        ggplot(
            decorated,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_key"),
        )
        + geom_rect(colour="white", linewidth=0.8)
        + geom_text(mapping=aes(x="cx", y="cy", label="lab"), size=2.6, colour="white")
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="Most basic treemap with R")
        + theme_void(base_size=10)
        + theme(**{"legend.position": "none"})
    )
    return {"plot": figure, "size": SIZE}