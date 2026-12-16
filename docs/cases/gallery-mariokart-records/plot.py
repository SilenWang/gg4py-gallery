"""图形示例：Mario Kart 64 世界纪录 —— 横向棒棒糖图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-lollipop-plot-with-r-mario-kart-64-world-records.html
原页（Cedric Scherper 作品）用棒棒糖图的「双哑铃」变体展示 Mario Kart 64
16 条赛道的世界纪录（ shortcut / 非 shortcut 两组时间），标题与说明走富文本
标注（ggtext），并自定义 guide 布局。

口径（SIL-1248 seq 116，内核证据 `examples/sil1209/eq_anno.py` 的 `plot_116()`，
B1-EQ-ANNO 等价标注（SIL-1212），T3 档）：不引入 ggtext / ragg / patchwork；
图形取最经典的横向棒棒糖形态——`geom_segment()` 画杆（基线 0 到纪录时间）、
`geom_point()` 画纪录点、`geom_text()` 在点右侧放时间标签。数据沿用内核证据
脚本的合成口径（`plot_116()` 的 `_records_data()` 同为合成、固定、无外部下载）：
8 条真实赛道名 + 手写的确定性纪录时间，每赛道一条最佳纪录。T3 降级口径
（SIL-1248 report §4.1，行 85/112/114-117 一致）：原页富文本标注
（粗体 + 彩色 span 混排）不解析，压平为单一字重 / 单一颜色的 `geom_text`
（"course records, Mario Kart 64"）；原页的双哑铃（shortcut 对比）与自定义
guide 布局不复刻，不与 R 原页截图逐像素对拍，只做人工视觉签收。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    theme_minimal,
)
from ggio.frame import to_column_table

#: 8 条 Mario Kart 64 赛道与合成「course record」（单圈时间，秒）。
#: 时间是手写的确定性值（与内核证据 `examples/sil1209/eq_anno.py` 的
#: `_records_data()` 同一合成数据口径：不下载外部数据，重跑逐字节一致）。
TRACKS = [
    ("Luigi Raceway", 54.21),
    ("Moo Moo Farm", 57.86),
    ("Koopa Troopa Beach", 61.43),
    ("Choco Mountain", 65.02),
    ("Frappe Snowland", 68.77),
    ("Kalimari Desert", 72.35),
    ("Royal Raceway", 78.94),
    ("Bowser's Castle", 84.60),
]
TRACKS.sort(key=lambda item: item[1])

DATA = {
    "track": [name for name, _ in TRACKS],
    "seconds": [seconds for _, seconds in TRACKS],
    # 杆的起点：基线 0（R 原页的 x 轴也从 0 附近起）。
    "zero": [0.0] * len(TRACKS),
    # 点右侧的时间标签（预格式化，避免浮点尾数）。
    "label": [f"{seconds:.2f}" for _, seconds in TRACKS],
}

#: 杆 / 点 / 文字配色：杆用浅灰蓝退后，点用内核证据同款红，文字近黑。
STEM = "#C9D4E3"
POINT = "#C44E52"
INK = "#222222"

SIZE = [7, 4.8]


def build():
    p = (
        ggplot(to_column_table(DATA), aes(x="seconds", y="track"))
        # 杆：基线 0 → 纪录时间（横向棒棒糖的 stem）。
        + geom_segment(
            aes(x="zero", xend="seconds", y="track", yend="track"),
            colour=STEM,
            linewidth=1.0,
        )
        # 纪录点。
        + geom_point(aes(x="seconds", y="track"), colour=POINT, size=3.0)
        # 时间标签：hjust 为负把文字整体推到点右侧。
        + geom_text(
            aes(x="seconds", y="track", label="label"),
            colour=INK,
            size=3.0,
            hjust=-0.25,
        )
        # 富文本标注压平后的等价说明（T3：单一字重 / 单一颜色）。
        + annotate(
            "text",
            x=1.2,
            y=float(len(TRACKS)) + 0.9,
            label="course records, Mario Kart 64",
            colour=INK,
            size=3.2,
            fontface="bold",
            hjust=0.0,
        )
        + labs(title="Mario Kart 64 world records", x="lap time (s)", y=None)
        + scale_x_continuous(limits=(0.0, 92.0), expand=(0.0, 0.0))
        + theme_minimal(base_size=10)
    )
    return {"plot": p, "size": SIZE}