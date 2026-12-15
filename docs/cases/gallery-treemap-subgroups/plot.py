"""图形示例：带分组的矩形树图（R Graph Gallery #235 复刻）。

源：https://r-graph-gallery.com/235-treemap-with-subgroups.html
原图：`treemap(g20, index = c("continent", "country"), area = "gdp", ...)`。

口径：G20 迷你数据集（国家 / 大洲 / GDP，单位：万亿美元）逐值内联
（全文见 data/g20.csv）；布局用内核 `ggcore.layout.treemap.treemapify`
（squarified，口径对齐 R treemapify）——原页 `treemap` 包的
`index = c("continent", "country")` 两级嵌套以 `subgroup="continent"`
等价表达；tile 面积与 gdp 成正比（面积误差 ≤ 0.5%），白色描边是大洲
分组的包围盒；标签只写国家名，图例不画（`legend.position = "none"`）。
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

PALETTE = {
    "Asia": "#4e79a7",
    "North America": "#f28e2b",
    "Europe": "#59a14f",
    "South America": "#e15759",
}


def build():
    table = to_column_table({"country": COUNTRY, "continent": CONTINENT, "gdp": GDP})
    result = treemapify(table, "gdp", subgroup="continent")

    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    continent = result.column("continent").values
    country = result.column("country").values
    decorated = assemble_table(
        {
            "xmin": xmin,
            "xmax": xmax,
            "ymin": ymin,
            "ymax": ymax,
            "fill_key": continent,
            "cx": (xmin + xmax) / 2.0,
            "cy": (ymin + ymax) / 2.0,
            "lab": country,
        }
    )

    # 大洲分组的包围盒：子 tile 完全填满父矩形，所以 bbox 就是分组矩形。
    order: dict[str, None] = {}
    for name in continent.tolist():
        order.setdefault(name, None)
    bounds = []
    for name in order:
        mask = continent == name
        bounds.append(
            {
                "xmin": float(xmin[mask].min()),
                "xmax": float(xmax[mask].max()),
                "ymin": float(ymin[mask].min()),
                "ymax": float(ymax[mask].max()),
            }
        )
    borders = assemble_table(
        {key: [row[key] for row in bounds] for key in ("xmin", "xmax", "ymin", "ymax")}
    )

    figure = (
        ggplot(
            decorated,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill_key"),
        )
        + geom_rect(colour="grey35", linewidth=0.3)
        + geom_text(mapping=aes(x="cx", y="cy", label="lab"), size=2.4, colour="white")
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="Treemap with subgroups")
        + theme_void(base_size=10)
        + theme(**{"legend.position": "none"})
    )
    figure = figure + geom_rect(
        data=borders,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=None,
        colour="white",
        linewidth=1.4,
        inherit_aes=False,
    )
    return {"plot": figure, "size": SIZE}