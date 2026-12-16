"""河流图：Chris Claremont 的 X-Men 漫画出场探索（R Graph Gallery「streamchart
with ggstream」复刻）。

源：https://r-graph-gallery.com/web-streamchart-with-ggstream.html

原页是 Cédric Scherer 用 ggstream 做的 X-Men 出场次数河流图（TidyTuesday 的
character_visualization 数据，教学页逐行讲解如何高度定制 streamchart）。本例
按内核已验证示例 `examples/sil1209/geom_stream.py` 的 `plot_22` 复刻
（SIL-1231 B3-STREAM；SIL-1248 seq 22 证据：geom_stream.py 实跑 render+check
通过）：8 个 X-Men 角色 1975–2019 每年的出场次数，`geom_stream` 居中堆叠 +
核平滑基线（镜像堆叠关于 0 对称）。每个角色的出场曲线用一组高斯参数
（峰值年 / 峰值次数 / 宽度）内联，build() 里用确定性公式算出逐年次数
（`round(peak·exp(…) − 0.6)` 再截到 ≥ 0，无 RNG、无磁盘），计算结果见
data/stream-xmen.csv。y 轴范围由 `stream_bands` 的带子包络对称展开（留 6%
余量，保证不裁带子）；图例不画。

T3 降级（SIL-1231 / SIL-1248 report §4.1）：ggstream 不在 refs-ext 参考清单，
不与 R 包逐点数值对拍；以内核几何夹具（8 条河、居中堆叠、基线采样偏差
≤ 0.15 pt）+ 双渲染器门槛 + 人工视觉签收为准。
"""

import math

import numpy as np

from ggcore.geom.stream import stream_bands
from ggcore.plot import (
    aes,
    geom_stream,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [6.0, 4.0]
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6", "#8C6D31"]
XMEN_YEARS = list(range(1975, 2020))

#: 8 个 X-Men 角色的出场曲线高斯参数：角色 → (峰值年, 峰值次数, 宽度)。
#: 逐值内联；出场次数由 build() 用确定性公式算出（见 data/stream-xmen.csv）。
XMEN = {
    "Wolverine": (1988, 9.0, 9.0),
    "Storm": (1984, 7.0, 7.0),
    "Cyclops": (1980, 6.0, 8.0),
    "Colossus": (1982, 4.5, 6.5),
    "Nightcrawler": (1981, 4.0, 5.5),
    "Kitty Pryde": (1985, 5.0, 7.5),
    "Rogue": (1990, 6.0, 8.5),
    "Professor X": (1978, 4.0, 10.0),
}


def _xmen_rows() -> dict[str, list]:
    rows: dict[str, list] = {"year": [], "character": [], "appearances": []}
    for name, (peak_year, peak, width) in XMEN.items():
        for year in XMEN_YEARS:
            value = peak * math.exp(-0.5 * ((year - peak_year) / width) ** 2)
            # 出场次数取整，并且「不存在」的年份真的为 0（河流从 0 长出来）。
            count = float(round(value - 0.6))
            rows["year"].append(float(year))
            rows["character"].append(name)
            rows["appearances"].append(max(0.0, count))
    return rows


def build():
    rows = _xmen_rows()
    bands = stream_bands(rows["year"], rows["appearances"], rows["character"])
    # mirror 堆叠关于 0 对称：上下界取同一绝对值，再留 6% 余量，保证不裁带子。
    span = float(np.max(np.abs(np.concatenate((bands.ymin.ravel(), bands.ymax.ravel())))))
    edge = span * 1.06

    p = (
        ggplot(to_column_table(rows), aes(x="year", y="appearances", fill="character"))
        + geom_stream(linewidth=0.3, colour="white")
        + scale_fill_manual(values=dict(zip(XMEN, PALETTE[: len(XMEN)])), name=None)
        + scale_x_continuous(limits=(1974.5, 2019.5), expand=(0, 0))
        + scale_y_continuous(limits=(-edge, edge), expand=(0, 0))
        + labs(
            title="Chris Claremont's X-Men comics exploration",
            subtitle="appearances per year, centred streamgraph (geom_stream)",
            x=None,
            y="appearances",
        )
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}