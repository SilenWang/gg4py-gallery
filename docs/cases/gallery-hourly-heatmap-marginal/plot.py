"""热图 + 边际：小时温度热图与顶部/右侧边际柱（R Graph Gallery「The hourly heatmap」复刻）。

源：https://r-graph-gallery.com/283-the-hourly-heatmap.html

原页 R（John MacKintosh 的 gist，ggplot2 + ggExtra）：一整年逐小时温度
`geom_tile` 热图，`ggMarginal()` 在上 / 右两侧补边际直方图。gallery 复刻沿用
内核 `examples/sil1209/eq_anno.py::plot_4`（SIL-1212 行 4，T1 档）的同款版式：

- 数据是 7 天 × 24 小时的合成温度（日周期 + 日间偏移 + 固定种子噪声，
  `default_rng(1212)`，与内核证据脚本同式同种子，逐值一致）；
- 主图 `geom_tile(colour = "white")` + viridis 连续填色
  （`scale_fill_viridis_c(name = "°C")`）；
- 上 / 右边际用 `geom_col` 的每小时 / 每天合计柱近似 ggExtra 的边际直方图
  （与内核复刻同一口径）；
- 主图与上边际用 `align_scales()` 对齐 x 轴；右侧边际的数据轴是它自己的 x
  （`coord_flip()` 之后变成纵向），跨轴不能走 `align_scales()`，直接把主图的
  水平序列写回右图（`scale_x_discrete(limits = DAYS)`，与内核复刻一致）；
- 组合走 `{"gtable": …}` 契约：`wrap_plots` 的 `Patchwork` 不是 ggplot 对象，
  没有 layers，出图前折成 gtable（与内核 sil1209 组合 case 同一条路径）。

T3 降级口径：ggExtra 的边际直方图（`type = "histogram"`）以合计柱顶替；
原页的整年数据以一周的合成数据顶替（版式与教学点不变）。
"""

import numpy as np
from ggcore.plot import (
    aes,
    align_scales,
    coord_flip,
    geom_col,
    geom_tile,
    ggplot,
    labs,
    plot_layout,
    plot_spacer,
    scale_fill_viridis_c,
    scale_x_discrete,
    theme_minimal,
    theme_void,
    wrap_plots,
)
from ggio.frame import to_column_table

#: 与原页一致的星期序列（主图 y 轴 / 右边际的水平序列）。
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

#: 边际柱颜色（与内核复刻同款蓝）。
BLUE = "#3B6FB6"

#: 7.0 × 4.6 英寸，与内核证据脚本同幅。
SIZE = [7.0, 4.6]


def _hourly_heatmap_data() -> tuple[list[float], list[str], list[float]]:
    """7 天 × 24 小时的合成温度：日周期 + 天气系统 + 固定种子噪声（同内核 eq_anno.py）。"""
    rng = np.random.default_rng(1212)
    hour: list[float] = []
    day: list[str] = []
    value: list[float] = []
    for di, name in enumerate(DAYS):
        for h in range(24):
            cycle = 8.0 + 5.5 * np.sin((h - 8.0) / 24.0 * 2.0 * np.pi)
            hour.append(float(h))
            day.append(name)
            value.append(round(float(cycle + 1.4 * (di - 3) / 3 + rng.normal(0, 0.55)), 2))
    return hour, day, value


def build(metrics=None):
    hour, day, value = _hourly_heatmap_data()
    data = to_column_table({"hour": hour, "day": day, "value": value})
    main = (
        ggplot(data, aes(x="hour", y="day", fill="value"))
        + geom_tile(colour="white", linewidth=0.4)
        + scale_fill_viridis_c(name="°C")
        + labs(x="hour of day", y=None)
        + theme_minimal()
    )
    top = ggplot(data, aes(x="hour", y="value")) + geom_col(fill=BLUE, width=0.9) + theme_void()
    right = (
        ggplot(data, aes(x="day", y="value"))
        + geom_col(fill=BLUE, width=0.9)
        + coord_flip()
        + theme_void()
        + scale_x_discrete(limits=DAYS)
    )
    aligned = align_scales([main, top], axis="x", limits="first")
    figure = (
        wrap_plots(aligned[1], plot_spacer(), aligned[0], right, ncol=2)
        + plot_layout(widths=[5.0, 1.2], heights=[1.0, 4.0])
    )
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }