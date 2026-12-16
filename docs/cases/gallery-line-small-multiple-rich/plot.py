"""图形示例：折线小多图 + 每面板一条富文本注解（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-line-chart-small-multiple-all-group-greyed-out.html
原页用 patchwork + gghighlight + ggtext 做「每个面板高亮一组、其余灰化」的
小多图，面板注解走富文本（上标 / 彩色 span / 粗体）。

口径（SIL-1248 seq 19，B3-RICH，T3）：复刻走内核证据
examples/sil1209/rich.py 的 plot_19()（render+check 通过，4 例富文本之一）：
三面板 facet_wrap("region", ncol=3)，每面板一条富文本注解——geom_text 的
rich=True（粗体 / 上标 R² / 彩色 span），字号显式 size.unit = pt；数据为
确定性内联值（2015–2024 三区域序列，与内核证据同值）。T3 降级口径
（SIL-1248 report §4.1）：原页的 gghighlight「高亮一组、其余灰化」对比与
patchwork 拼版不逐值对拍；内核版用 facet 分面板，每面板只画本区域的折线
与该面板的注解。富文本落字是一个 run 一个 text 节点，不扩 IR。
"""

from ggcore.layout import assemble_table
from ggcore.plot import (
    aes,
    facet_wrap,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核证据同幅。
SIZE = [4.0, 3.0]

#: 富文本注解的基准字号（pt）；geom_text 默认单位是 mm，显式写 size.unit。
BASE_PT = 7.0

#: 2015–2024 三区域序列（与内核证据 rich.py 的 YEARS_19 / SERIES_19 同值）。
YEARS = list(range(2015, 2025))
SERIES = {
    "North": [12.0, 13.4, 13.1, 15.2, 16.8, 17.1, 18.9, 20.2, 21.6, 23.4],
    "South": [8.0, 8.6, 9.9, 9.7, 10.8, 12.1, 11.9, 13.4, 14.9, 15.6],
    "West": [6.2, 6.9, 7.4, 8.8, 9.1, 10.4, 11.9, 12.2, 13.9, 15.1],
}

#: 每面板一条富文本注解（与内核证据 RICH_LABELS[19] 同值）：北 / 南是上标
#: R²，西是粗体区域名 + 彩色 span 增幅。
ANNOTATIONS = (
    "**R<sup>2</sup>** = 0.98",
    "**R<sup>2</sup>** = 0.97",
    '**West** <span style="color:#5b8ff9">+143%</span>',
)


def build():
    frame: dict[str, list] = {"year": [], "value": [], "region": []}
    for region, values in SERIES.items():
        for year, value in zip(YEARS, values, strict=True):
            frame["year"].append(year)
            frame["value"].append(value)
            frame["region"].append(region)
    # 注解锚在每面板首年右侧、序列最大值上方（与内核证据同口径）。
    anno: dict[str, list] = {"year": [], "value": [], "region": [], "lab": []}
    for index, (region, values) in enumerate(SERIES.items()):
        anno["year"].append(YEARS[0] + 0.2)
        anno["value"].append(max(values) * 1.01)
        anno["region"].append(region)
        anno["lab"].append(ANNOTATIONS[index])
    plot = (
        ggplot(to_column_table(frame), aes(x="year", y="value", colour="region"))
        + geom_line(linewidth=0.8)
        + geom_point(size=1.2)
        + geom_text(
            data=assemble_table(anno),
            mapping=aes(x="year", y="value", label="lab"),
            inherit_aes=False,
            size=BASE_PT,
            **{"size.unit": "pt"},
            colour="#222222",
            hjust=0.0,
            rich=True,
        )
        + facet_wrap("region", ncol=3)
        + scale_x_continuous(expand=(0.02, 0.02))
        + scale_y_continuous(expand=(0.05, 0.05))
        + labs(title="Line chart with small multiple")
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": plot, "size": SIZE}