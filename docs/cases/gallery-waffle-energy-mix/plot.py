"""R Graph Gallery 华夫图：能源结构演变（Waffle chart for evolution of energy mix）。

源：https://r-graph-gallery.com/web-waffle-chart-for-evolution-of-energy-mix.html
原页用 `waffle` 包画法国一次能源结构（ Coal / Gas / Nuclear / Hydro / Wind /
Solar）随年份的占比变化，标签是彩色富文本。按 SIL-1248 seq 85 与内核
B1-EQ-ANNO 等价标注写法（SIL-1212，`examples/sil1209/eq_anno.py` 的 `plot_85`）
复刻：只用核心 `geom_tile` + `geom_text` + `facet_wrap`，不新增 geom。

降级口径（T3，已人工签收，report §4.1）：上游的彩色富文本标签压平为同色粗体
单字——每格写能源类首字母（C / G / N / H / W / S），白色粗体 `geom_text`；
markdown 的 `**bold**` / `<span style="color:…">` 不解析。原页是 1960–2020 多
年演变；本复刻沿用内核证据的两年并排口径（2005 vs 2025，`facet_wrap("year",
ncol = 2)` + `coord_flip`），份额是合成数据（2005：Coal 40 / Gas 24 / Nuclear
11 / Hydro 9 / Wind 11 / Solar 5；2025：Coal 18 / Gas 22 / Nuclear 9 / Hydro 8 /
Wind 27 / Solar 16，各年合计 100），不声称是真实统计。

格子列（row / col / source / initial）是内核 `plot_85` 的最大余数展开
（`_largest_remainder` + `_waffle_cells`：份额 × 100 先 floor、余数降序补齐；
按行从上到下、每行从左到右）逐值内联，浏览器编辑器不读磁盘。tile 白描边 0.5；
`theme_minimal(base_size = 9)` + 去网格/轴文字/刻度，strip 加粗无底色。
expected.svg 是站点渲染器对同一份 IR 的自产基线（ci = false）。
"""

from ggcore.plot import (
    aes,
    coord_flip,
    facet_wrap,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_manual,
    theme_minimal,
)
from ggcore.theme import element_blank, element_text, margin, theme
from ggio.frame import to_column_table

#: 图幅 7.6 × 4.6 in（与内核 plot_85 同幅）。
SIZE = [7.6, 4.6]

#: 类别颜色（与内核 plot_85 的 palette 同值）。
PALETTE = {
    "Coal": "#4D4D4D", "Gas": "#8C6D46", "Nuclear": "#7B6FC4",
    "Hydro": "#4C9BD6", "Wind": "#55A868", "Solar": "#E69F00",
}

#: 200 个格子（两年 × 100 格）：row / col 是格中心（row 从上到下 0–9），
#: source 供颜色映射，initial 是压平后的首字母标签（T3 富文本降级）。
CELLS = {
    "year": [
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005', '2005',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025', '2025',
    ],
    "row": [
    9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0,
    8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0,
    7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0,
    6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0,
    5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0,
    4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0,
    3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0,
    2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0,
    1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0, 9.0,
    8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0, 8.0,
    7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0, 7.0,
    6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0,
    5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0, 5.0,
    4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0, 4.0,
    3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0,
    2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0,
    1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ],
    "col": [
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0,
    ],
    "source": [
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal',
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal',
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal',
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal',
    'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas',
    'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas',
    'Gas', 'Gas', 'Gas', 'Gas', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear',
    'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Hydro',
    'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind',
    'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar',
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal',
    'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Coal', 'Gas', 'Gas',
    'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas',
    'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas', 'Gas',
    'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Nuclear', 'Hydro',
    'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Hydro', 'Wind', 'Wind', 'Wind',
    'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind',
    'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind', 'Wind',
    'Wind', 'Wind', 'Wind', 'Wind', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar',
    'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar', 'Solar',
    ],
    "initial": [
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C',
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C',
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C',
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C',
    'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G',
    'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G',
    'G', 'G', 'G', 'G', 'N', 'N', 'N', 'N', 'N', 'N',
    'N', 'N', 'N', 'N', 'N', 'H', 'H', 'H', 'H', 'H',
    'H', 'H', 'H', 'H', 'W', 'W', 'W', 'W', 'W', 'W',
    'W', 'W', 'W', 'W', 'W', 'S', 'S', 'S', 'S', 'S',
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C',
    'C', 'C', 'C', 'C', 'C', 'C', 'C', 'C', 'G', 'G',
    'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G',
    'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G', 'G',
    'N', 'N', 'N', 'N', 'N', 'N', 'N', 'N', 'N', 'H',
    'H', 'H', 'H', 'H', 'H', 'H', 'H', 'W', 'W', 'W',
    'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W',
    'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W', 'W',
    'W', 'W', 'W', 'W', 'S', 'S', 'S', 'S', 'S', 'S',
    'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S', 'S',
    ],
}


def build():
    """能源结构华夫图：两年并排、每格首字母标注、等比例坐标翻转。"""
    strip = theme(
        **{
            "plot.margin": margin(3, 3, 3, 3),
            "strip.background": element_blank(),
            "strip.text": element_text(face="bold", size=9, colour="#222222"),
        }
    )
    plot = (
        ggplot(to_column_table(CELLS), aes(x="col", y="row", fill="source"))
        + geom_tile(colour="white", linewidth=0.5)
        + geom_text(
            mapping=aes(x="col", y="row", label="initial"),
            colour="white",
            size=2.2,
            fontface="bold",
        )
        + scale_fill_manual(values=PALETTE, name=None)
        + facet_wrap("year", ncol=2)
        + coord_flip()
        + labs(title="Energy mix, 2005 vs 2025", x=None, y=None)
        + theme_minimal(base_size=9)
        + strip
        + theme(
            **{
                "panel.grid": element_blank(),
                "axis.text": element_blank(),
                "axis.ticks": element_blank(),
            }
        )
    )
    return {"plot": plot, "size": SIZE}
