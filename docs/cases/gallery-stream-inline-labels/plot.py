"""图形示例：带内标签的河流图（R Graph Gallery「Stacked line chart with
inline labels」复刻）。

源：https://r-graph-gallery.com/web-stacked-area-chart-inline-labels.html
原图：ggstream 平滑的堆叠面积图 + 带内标签（发行渠道营收）。

口径：geom 用内核 v0.1.2 新增的 `geom_stream`（SIL-1231，居中堆叠 + 核平滑
基线，离散成 polygon）；原页数据是发行渠道营收（Excel 读取），这里用内核
证据脚本的固定表做等价复刻：5 个渠道 2012–2022 的年度营收（亿美元），
逐值内联（见 data/revenue.csv）。y 轴范围由 `stream_bands` 的带子包络
对称展开（镜像堆叠关于 0 对称，留 6% 余量）；带内标签放在每个渠道最厚的
一点、夹在版心之内（x 夹到 [10%, 82%] 跨度，y 取该处带中心的线性插值），
对应 report §4.1 的「沿曲线标签 → 文字锚点」降级口径。图例不画。
SIL-1248 seq 25，内核证据 examples/sil1209/geom_stream.py 的 plot_25()。
"""

import numpy as np

from ggcore.geom.stream import stream_bands
from ggcore.plot import (
    aes,
    geom_stream,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_minimal,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [6, 4]
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#B279A2", "#FF9DA6", "#8C6D31"]
YEARS = list(range(2012, 2023))
#: 5 个发行渠道的年度营收（亿美元）；与 data/revenue.csv 同一份。
INLINE = {
    "Streaming": [6.0, 8.0, 11.0, 15.0, 20.0, 26.0, 32.0, 37.0, 42.0, 46.0, 50.0],
    "Cable": [34.0, 34.5, 35.0, 35.5, 35.0, 34.0, 33.0, 31.0, 29.0, 27.0, 25.0],
    "Broadcast": [22.0, 21.5, 21.0, 20.5, 20.0, 19.0, 18.0, 17.0, 16.0, 15.0, 14.0],
    "Physical": [14.0, 12.0, 10.0, 8.5, 7.0, 6.0, 5.0, 4.2, 3.6, 3.0, 2.6],
    "Other": [4.0, 4.2, 4.4, 4.6, 4.8, 5.0, 5.2, 5.4, 5.6, 5.8, 6.0],
}


def _rows():
    rows = {"year": [], "channel": [], "revenue": []}
    for channel, values in INLINE.items():
        for year, value in zip(YEARS, values):
            rows["year"].append(float(year))
            rows["channel"].append(channel)
            rows["revenue"].append(float(value))
    return rows


def _label_rows(bands):
    """带内标签：每个渠道放在它最厚的那一点，但夹在版心之内。

    最厚点若落在最右端，文字会有一半跑到面板外；所以把 x 夹到
    `[lo + 10% 跨度, hi - 18% 跨度]`，y 取该 x 上带中心（线性插值）。
    """
    span = float(bands.x[-1] - bands.x[0])
    low_limit = float(bands.x[0]) + 0.10 * span
    high_limit = float(bands.x[-1]) - 0.18 * span
    labels = {"year": [], "revenue": [], "channel": []}
    for position, channel in enumerate(bands.groups):
        thickness = bands.ymax[position] - bands.ymin[position]
        index = int(np.argmax(thickness))
        where = float(np.clip(bands.x[index], low_limit, high_limit))
        centre = (
            float(np.interp(where, bands.x, bands.ymin[position]))
            + float(np.interp(where, bands.x, bands.ymax[position]))
        ) / 2.0
        labels["year"].append(where)
        labels["revenue"].append(centre)
        labels["channel"].append(str(channel))
    return labels


def build():
    rows = _rows()
    bands = stream_bands(rows["year"], rows["revenue"], rows["channel"])
    # mirror 堆叠关于 0 对称：上下界取同一绝对值，再留 6% 余量，保证不裁带子。
    span = float(np.max(np.abs(np.concatenate((bands.ymin.ravel(), bands.ymax.ravel())))))
    edge = span * 1.06

    p = (
        ggplot(to_column_table(rows), aes(x="year", y="revenue", fill="channel"))
        + geom_stream(linewidth=0.3, colour="white")
        + geom_text(
            data=to_column_table(_label_rows(bands)),
            mapping=aes(x="year", y="revenue", label="channel"),
            size=2.9,
        )
        + scale_fill_manual(values=dict(zip(INLINE, PALETTE[: len(INLINE)])), name=None)
        + scale_x_continuous(limits=(2011.5, 2022.5), expand=(0, 0))
        + scale_y_continuous(limits=(-edge, edge), expand=(0, 0))
        + labs(
            title="Stacked line chart with inline labels",
            subtitle="band-centre labels on a centred streamgraph",
            x=None,
            y="revenue (100M USD)",
        )
        + theme_minimal()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": p, "size": SIZE}