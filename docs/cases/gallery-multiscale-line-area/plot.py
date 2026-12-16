"""图形示例：双色阶的折线图 + 堆叠面积图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-lineplots-and-area-chart-the-economist.html
原页（The Economist 风格的童工数据图）用 ggnewscale 在一张图上叠两套色阶：
堆叠面积按系列取 `fill`，折线按连续值（平均气温）取 `colour`；另有 shadowtext
的描边文字标注。

口径（SIL-1248 seq 20，内核证据 `examples/sil1209/new_scale.py` 的 `plot_20()`，
render+check 通过）：两套标度用内核的 `new_scale_colour()` 分开——面积层走
「一个美学一个标度」的原路径（`scale_fill_brewer`，Brewer Set2），折线层属于
第 1 代 colour 标度（`scale_colour_gradient`，蓝 → 红）；图例两代各一个
（`guide_legend(order=1)` / `guide_colourbar(order=2)`）。T3 降级口径：
原例的描边文字（shadowtext）按八向 halo 等价，本图不带文字标注，该部分
不在复刻范围；原页的 patchwork 上下拼版也不复刻，只取「双色阶同图」的教学点。
数据为确定性内联值（与内核证据脚本同值：三系列月度堆叠高度 + 月度平均气温）。
"""

from ggcore.plot import (
    aes,
    geom_area,
    geom_line,
    geom_point,
    ggplot,
    guide_colourbar,
    guide_legend,
    labs,
    new_scale_colour,
    scale_colour_gradient,
    scale_fill_brewer,
    scale_x_continuous,
    theme_minimal,
)
from ggio.frame import to_column_table

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

#: 三个系列每月的堆叠高度（确定性数据，与内核证据脚本同值）。
SERIES = {
    "Essential": [2.1, 2.0, 2.3, 2.5, 2.9, 3.3, 3.6, 3.5, 3.1, 2.8, 2.4, 2.2],
    "Home": [1.4, 1.3, 1.5, 1.7, 2.0, 2.4, 2.7, 2.6, 2.2, 1.9, 1.6, 1.5],
    "Leisure": [0.8, 0.7, 0.9, 1.2, 1.6, 2.1, 2.4, 2.2, 1.7, 1.3, 0.9, 0.8],
}
#: 折线的连续值（平均气温）：走第二套 `colour` 标度。
TEMPERATURE = [3.9, 4.4, 6.1, 8.7, 12.3, 15.6, 17.8, 17.2, 14.0, 10.1, 6.4, 4.5]
#: 两套标度的显式配色：面积是 Brewer Set2，折线是蓝 → 红渐变。
FILL_PALETTE = "Set2"
GRADIENT = ("#2C7BB6", "#D7191C")

SIZE = [6, 4]


def build():
    rows: list[tuple[int, str, float, float]] = []
    for index in range(len(MONTHS)):
        for series, values in SERIES.items():
            rows.append((index + 1, series, values[index], TEMPERATURE[index]))
    table = to_column_table(
        {
            "x": [row[0] for row in rows],
            "series": [row[1] for row in rows],
            "value": [row[2] for row in rows],
            "temp": [row[3] for row in rows],
        }
    )
    plot = (
        ggplot(table, aes(x="x"))
        + geom_area(
            aes(y="value", fill="series", group="series"),
            position="stack",
            colour="white",
            linewidth=0.3,
            alpha=0.9,
        )
        + scale_fill_brewer(palette=FILL_PALETTE, guide=guide_legend(order=1))
        + new_scale_colour()
        + geom_line(
            aes(y="temp", colour="temp", group="series"),
            linewidth=1.1,
            position="identity",
        )
        + geom_point(aes(y="temp", colour="temp"), size=1.8)
        + scale_colour_gradient(
            low=GRADIENT[0], high=GRADIENT[1], guide=guide_colourbar(order=2)
        )
        + scale_x_continuous(breaks=list(range(1, 13)), labels=list(MONTHS))
        + labs(
            title="Lineplot and Stacked area chart",
            subtitle="two colour scales: stacked area fill + line colour",
            x=None,
            y="value",
            fill="Series",
            colour="Temperature",
        )
        + theme_minimal()
    )
    return {"plot": plot, "size": SIZE}