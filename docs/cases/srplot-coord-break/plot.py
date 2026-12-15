"""断轴柱状图：单面板纵向断轴（SRplot「bar plot with truncation」复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_group_vertical_barplots_with_truncation_117_en
（SRplot 页面不公开源码；复刻口径以内核官方示例 `examples/sil1209/coord_break.py`
为准——它是 SIL-1248 seq 152 / P0-11 的证据，coord_break.py 实跑 coord-break.svg/png
落盘；能力来自 SIL-1213 的 `coord_break()` 单面板纵向断轴，opt-in）

柱子数值跨两个量级时，把中间一段 y 区间挖掉、压缩成两段，小柱子和大柱子同时
可读：

- 6 个处理组 A–F：低量级 A/B/C = 120/165/240，高量级 D/E/F = 980/1040/1120
  （与内核示例同一份数据，逐值内联）；
- `coord_break(y=[(300, 900)])` 挖掉中间区间：段内线性、断口内不画数据，刻度与
  网格线在断口里自动消失，断口位置画在 y 轴外沿（两条平行斜线）；
- 低/高量级用 `scale_fill_manual` 着色（#4C78A8 / #F58518），`theme_minimal()`；
- 断轴是 opt-in 能力：不写 `coord_break()` 的图完全走原来的 `coord_cartesian()`
  路径。

SRplot 页面自带的 demo 数据（person × 一周日期，截断阈值由页面表单输入）不采用，
数据与断口值以内核已验证示例为准。expected.svg 为站点渲染器自产基线（ci = false）。
"""

from ggcore.plot import (
    aes,
    coord_break,
    geom_col,
    ggplot,
    labs,
    scale_fill_manual,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 6.4 × 4.4 英寸（与内核示例同幅）；IR Scene.size = 460.8 × 316.8 pt。
SIZE = [6.4, 4.4]

#: 6 个处理组的响应值：三组在低量级、三组在高量级；断口 (300, 900) 挖掉中间。
GROUPS = ["A", "B", "C", "D", "E", "F"]
VALUES = [120.0, 165.0, 240.0, 980.0, 1040.0, 1120.0]
BREAK = (300.0, 900.0)
#: 低/高量级各一色（与内核示例同色）。
COLORS = {"low": "#4C78A8", "high": "#F58518"}


def build():
    data = to_column_table(
        {"group": GROUPS, "value": VALUES, "tier": ["low"] * 3 + ["high"] * 3}
    )
    plot = (
        ggplot(data, aes(x="group", y="value", fill="tier"))
        + geom_col(width=0.68)
        + coord_break(y=[BREAK])
        + scale_fill_manual(values=COLORS)
        + theme_minimal()
        + labs(
            title="Bar plot with truncation",
            subtitle="y-axis break (300, 900): linear within segments, nothing drawn across the break",
            x="Treatment",
            y="Response",
            fill=None,
        )
    )
    return {"plot": plot, "size": SIZE}