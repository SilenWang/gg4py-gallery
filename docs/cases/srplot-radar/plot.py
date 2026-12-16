"""雷达图：SRplot「radar chart」复刻（多组填充雷达）。

源：https://www.bioinformatics.com.cn/plot_basic_radar_chart_plot_052_en

原页是 SRplot 的雷达图教学页：多组数据在同一个多轴网格上画填充雷达。本例按
内核已验证示例 `examples/sil1209/geom_1234.py` 的 `plot_133` 复刻
（SIL-1234 B3-GEOM；SIL-1248 seq 133 证据：geom_1234.py 实跑 render+check
通过）：6 个轴（A–F）× 3 组（control / treated / recovery），读数是 0..1
归一化后的值（逐值内联）；`geom_radar(point_size = 2.2, grid_levels =
(0.25, 0.5, 0.75, 1.0))` 画顶点 + 4 圈网格，`background = "#FFFFFF"`、
`background_alpha = 0.0` 让雷达底不额外铺色；`scale_x_discrete(limits = …)`
固定轴序，`scale_fill_manual` 给三组上色并共享图例；`theme_void()` 关掉轴
文字与边框，图例放右侧。浏览器不跑 RNG、不读磁盘。

T3 降级（SIL-1234 / SIL-1248 report §4.1）：与 SRplot 页面不逐点数值对拍；
内核几何断言保证雷达角度 ≤ 0.05°、顶点 ≤ 0.1 pt，另加双渲染器门槛与人工
视觉签收。
"""

from ggcore.plot import (
    aes,
    geom_radar,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 4.0 × 4.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 288 pt。
SIZE = [4.0, 4.0]

#: 6 个雷达轴（固定轴序）。
SR_AXES = ["A", "B", "C", "D", "E", "F"]

#: 3 组（图例键序）。
SR_GROUPS = ["control", "treated", "recovery"]

#: 各组在 6 个轴上的读数（0..1 归一化后）；逐值内联。
SR_VALUES = {
    "control": [0.82, 0.64, 0.71, 0.55, 0.90, 0.60],
    "treated": [0.45, 0.88, 0.38, 0.92, 0.35, 0.72],
    "recovery": [0.68, 0.72, 0.60, 0.70, 0.66, 0.80],
}

#: 三组配色（内核 geom_1234.py SR_COLOURS，同源）。
SR_COLOURS = {"control": "#4C78A8", "treated": "#E45756", "recovery": "#54A24B"}


def _sr_rows() -> dict[str, list]:
    rows: dict[str, list] = {"axis": [], "value": [], "group": []}
    for group in SR_GROUPS:
        for axis, value in zip(SR_AXES, SR_VALUES[group], strict=True):
            rows["axis"].append(axis)
            rows["value"].append(value)
            rows["group"].append(group)
    return rows


def build():
    data = to_column_table(_sr_rows())
    p = (
        ggplot(
            data,
            aes(x="axis", y="value", group="group", fill="group", colour="group"),
        )
        + geom_radar(
            point_size=2.2,
            grid_levels=(0.25, 0.5, 0.75, 1.0),
            background="#FFFFFF",
            background_alpha=0.0,
        )
        + scale_x_discrete(limits=SR_AXES)
        + scale_fill_manual(values=SR_COLOURS)
        + labs(title="Radar chart", x="", y="")
        + theme_void()
        + theme(**{"legend.position": "right"})
    )
    return {"plot": p, "size": SIZE}