"""图形示例：华夫图（10×10 能源结构）+ 粗体类别 / CO2 下标富文本注解。

源：https://r-graph-gallery.com/web-waffle-for-time-evolution.html
原页是「随时间演进的华夫图」（大西洋飓风计数，waffle 包 + ggtext）；内核证据
用同一类华夫形制画 2024 年能源结构（Coal / Gas / Solar / Wind），类别名加粗、
注解带 CO2 下标与彩色 span。

口径（SIL-1248 seq 87，B3-RICH，T3）：复刻走内核证据
examples/sil1209/rich.py 的 plot_87()（render+check 通过，4 例富文本之一）：
100 格 = 10×10 的 geom_tile（计数按 Coal → Gas → Solar → Wind 顺序铺格），
类别注解走富文本 runs（geom_text/annotate 的 rich=True：粗体类别 + 下标
CO2 + 彩色 span），字号显式 size.unit = pt；数据为确定性内联值
（38 / 27 / 22 / 13，合计 100 格，与内核证据同值）。T3 降级口径
（SIL-1248 report §4.1）：不与 R 的 waffle 包 / ggtext 逐值对拍；原页的
「随时间演进」多联画不在此例，内核证据是单幅 10×10（能源结构，2024）。
"""

from ggcore.plot import (
    aes,
    annotate,
    coord_fixed,
    geom_tile,
    ggplot,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核证据同幅。
SIZE = [4.0, 3.0]

#: 富文本注解的基准字号（pt）；geom_text/annotate 默认单位是 mm，显式写 size.unit。
BASE_PT = 7.0

#: 2024 年能源结构计数（合计 100 格，与内核证据 rich.py 的 COUNTS_87 同值，
#: 全文见 data/counts.csv）。
COUNTS = {"Coal": 38, "Gas": 27, "Solar": 22, "Wind": 13}

#: 类别配色（与内核证据 PALETTE_87 同值）。
PALETTE = {
    "Coal": "#264653",
    "Gas": "#2a9d8f",
    "Solar": "#e9c46a",
    "Wind": "#e76f51",
}

#: 顶部注解（与内核证据 RICH_LABELS[87][-1] 同值）：彩色 span 年份 + CO2 下标。
ENERGY_MIX_LABEL = (
    '**Energy mix** <span style="color:#e76f51">2024</span>: CO<sub>2</sub> −12%'
)


def _waffle_frame() -> dict[str, list]:
    """100 格按计数顺序铺格：行从上到下、每行从左到右（与内核证据同口径）。"""
    frame: dict[str, list] = {"x": [], "y": [], "fill": []}
    order = list(COUNTS)
    remaining = [COUNTS[name] for name in order]
    for index in range(10 * 10):
        row, column = divmod(index, 10)
        frame["x"].append(column + 0.5)
        frame["y"].append(10 - row - 0.5)
        cell = 0
        for position, count in enumerate(remaining):
            if count > 0:
                cell = position
                remaining[position] -= 1
                break
        frame["fill"].append(order[cell])
    return frame


def build():
    figure = (
        ggplot(to_column_table(_waffle_frame()), aes(x="x", y="y", fill="fill"))
        + geom_tile(width=1.0, height=1.0, colour="white", linewidth=0.4)
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 10.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 12.5), expand=(0.0, 0.0))
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
    )
    # 类别注解：粗体类别名、按类别配色，排在网格上方一行。
    for index, name in enumerate(COUNTS):
        figure = figure + annotate(
            "text",
            x=0.3 + index * 2.45,
            y=11.0,
            label=f"**{name}**",
            size=BASE_PT,
            **{"size.unit": "pt"},
            colour=PALETTE[name],
            hjust=0.0,
            rich=True,
        )
    # 能源结构总注解：彩色 span 年份 + CO2 下标（富文本 runs）。
    figure = figure + annotate(
        "text",
        x=0.3,
        y=11.85,
        label=ENERGY_MIX_LABEL,
        size=6.0,
        **{"size.unit": "pt"},
        colour="#222222",
        hjust=0.0,
        rich=True,
    )
    return {"plot": figure, "size": SIZE}