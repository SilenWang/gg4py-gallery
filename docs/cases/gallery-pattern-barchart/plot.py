"""黑白纹理条形图：R Graph Gallery「Black and white barchart with textures」复刻。

源：https://r-graph-gallery.com/368-black-and-white-barchart.html

原页用 ggpattern 给条形图上黑白纹理（stripe / crosshatch / circle 等），在
不便用颜色区分的印刷场景里表达分组。本例按内核已验证示例
`examples/sil1209/geom_1234.py` 的 `plot_111` 复刻（SIL-1234 B3-GEOM；SIL-1248
seq 111 证据：geom_1234.py 实跑 render+check 通过）：`geom_bar_pattern` 画 5
根柱，柱体白底黑边，`pattern` 逐柱映射 stripe / crosshatch / circle 三种纹理，
`pattern_angle` / `pattern_spacing` 逐柱控制纹理角度与疏密；数据逐值内联，
浏览器不跑 RNG、不读磁盘。

T3 降级（SIL-1234 / SIL-1248 report §4.1）：ggpattern 不在 refs-ext 参考清单
里，不与 R 包逐点数值对拍；以内核几何夹具（tile 尺寸 / 原点 / 内容 bbox ≤
0.1 pt）+ 双渲染器门槛 + 人工视觉签收为准。源站 `sample(seq(7, 15), 5)` 无
种子，这里取内核已核验的 5 个值内联。
"""

from ggcore.plot import (
    aes,
    geom_bar_pattern,
    ggplot,
    labs,
    theme_bw,
)
from ggio.frame import to_column_table

#: 4.0 × 4.0 英寸（与内核复刻同幅）；IR Scene.size = 288 × 288 pt。
SIZE = [4.0, 4.0]

#: 5 根柱的名字（源站为方位名）。
BAR_NAMES = ["north", "south", "south-east", "north-west", "south-west"]

#: 源站 `sample(seq(7, 15), 5)` 无种子；取内核 geom_1234.py 已核验的 5 个值。
BAR_VALUES = [9.0, 12.0, 7.0, 15.0, 11.0]

#: 逐柱纹理（stripe / crosshatch / circle）。
BAR_PATTERNS = ["stripe", "crosshatch", "circle", "stripe", "crosshatch"]

#: 逐柱纹理角度（度）。
BAR_ANGLES = [30.0, 30.0, 0.0, 90.0, 0.0]

#: 逐柱纹理疏密（spacing）。
BAR_SPACING = [0.05, 0.05, 0.08, 0.04, 0.06]


def build():
    data = to_column_table(
        {
            "name": BAR_NAMES,
            "val": BAR_VALUES,
            "kind": BAR_PATTERNS,
            "angle": BAR_ANGLES,
            "spacing": BAR_SPACING,
        }
    )
    p = (
        ggplot(
            data,
            aes(
                x="name",
                y="val",
                pattern="kind",
                pattern_angle="angle",
                pattern_spacing="spacing",
            ),
        )
        + geom_bar_pattern(
            stat="identity",
            width=0.45,
            fill="white",
            colour="black",
            pattern_density=0.5,
            pattern_fill="black",
            pattern_fill2="black",
            pattern_colour="darkgrey",
            show_legend=False,
        )
        + labs(title="Black and white barchart with textures", x="", y="")
        + theme_bw()
    )
    return {"plot": p, "size": SIZE}