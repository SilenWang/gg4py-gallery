"""折线图条件高亮：灰底线 + 一条高亮线 + 直接标注（R Graph Gallery「Highlight specific elements in a line chart」复刻）。

源：https://r-graph-gallery.com/354-highlight-specific-elements-in-line-chart.html

原页 R 用 `gghighlight` 包高亮「有趣」的分组（其余线压灰）。gghighlight 不在
内核，gallery 复刻按内核 `examples/sil1209/eq_anno.py::plot_18`（SIL-1212 行 18，
T1 档）的等价写法（B1-EQ-ANNO，SIL-1212）：

- 12 条灰色基线：固定种子合成数据（`default_rng(18)`，水平 + 趋势 + 噪声，
  与内核证据脚本同式同种子），`geom_line(colour = 灰, linewidth = 0.45, alpha = 0.7)`；
- 1 条高亮线：单调上升且明显高于其余（`24 + 1.35 × t`），独立 data +
  `aes(x, y)`、`inherit_aes = FALSE`（与内核 sil1209 高亮 case 同一写法）；
- `annotate("text")` 写 “campaign launched” 标注 + `annotate("segment")` 画指向线，
  对应原页「highlight + 直接标注」的教学点；
- `theme_minimal(base_size = 10)` + 去掉次网格线。

数据全部内联（浏览器编辑器没有磁盘），重跑逐字节一致。
"""

import numpy as np
from ggcore.plot import (
    aes,
    annotate,
    geom_line,
    ggplot,
    labs,
    theme_minimal,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 背景线灰 / 高亮线红（与内核证据脚本同色）。
MUTED = "#9AA0A6"
RED = "#C44E52"

#: 7.0 × 4.6 英寸，与内核证据脚本同幅。
SIZE = [7.0, 4.6]


def _highlight_data() -> tuple[list[str], list[float], list[float]]:
    """12 条背景线 + 1 条高亮线（同内核 eq_anno.py 的式子与种子）。"""
    rng = np.random.default_rng(18)
    series: list[str] = []
    t: list[float] = []
    v: list[float] = []
    for i in range(12):
        level = 20.0 + 3.0 * rng.normal()
        trend = 0.25 * rng.normal()
        for step in range(24):
            series.append(f"s{i:02d}")
            t.append(float(step))
            v.append(round(float(level + trend * step + rng.normal(0, 1.2)), 2))
    # 被高亮的那条：单调上升且明显高于其余
    for step in range(24):
        series.append("highlight")
        t.append(float(step))
        v.append(round(float(24.0 + 1.35 * step), 2))
    return series, t, v


def build():
    series, t, v = _highlight_data()
    data = to_column_table({"series": series, "t": t, "v": v})
    plot = (
        ggplot(data, aes(x="t", y="v", group="series"))
        + geom_line(colour=MUTED, linewidth=0.45, alpha=0.7)
        + labs(x="month", y="value", title="Conditional highlight")
        + theme_minimal(base_size=10)
        + theme(**{"panel.grid.minor": element_blank()})
    )
    # 高亮线：独立数据 + 独立映射（不继承分组的 aes）。
    hi_t = [float(step) for step in range(24)]
    hi_v = [round(float(24.0 + 1.35 * step), 2) for step in range(24)]
    highlighted = to_column_table({"t": hi_t, "v": hi_v})
    plot = (
        plot
        + geom_line(
            data=highlighted,
            mapping=aes(x="t", y="v"),
            inherit_aes=False,
            colour=RED,
            linewidth=1.1,
        )
        + annotate(
            "text",
            x=20.5,
            y=51.0,
            label="campaign launched",
            colour=RED,
            size=3.2,
            fontface="bold",
            hjust=1.0,
        )
        + annotate("segment", x=21.0, xend=19.0, y=50.0, yend=44.0, colour=RED, linewidth=0.5)
    )
    return {"plot": plot, "size": list(SIZE)}