"""PCR vs RNA-seq 双 Y 轴图（SRplot 084 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_PCR_RNAseq_dual_y_axis_plot_084_en
页面 demo 数据 4 行 × 1 列（0h / 4h / 12h / 24h）：

- PCR expression：柱状图（表单默认 bar color #8E8E8E），误差棒是第二个输入
  列 stdev（0.08 / 0.12 / 0.09 / 0.15）；
- RNA-seq expression：黑色折线 + 实心点（表单默认 line color #000000）；
- 左轴 PCR Relative Expression（0–4），右轴 RNA-seq Expression（1–6），两条轴
  各自独立量纲；轴标题按上游输出图的可见文字（不是页面表单默认值）；
- 图例两项（灰条 = PCR、黑线 + 方块点 = RNA-seq），位于面板左上角。

双轴口径：柱子走主轴（0–4.35 含误差棒，上侧 5% expansion，下侧钉 0）；
折线先按「右轴数据范围 + 两侧 5% expansion」线性换到主轴坐标，再用
`sec_axis()` 反变换回 RNA-seq 值。这样右轴就是自己的量纲，不会把两条
序列混进一个轴里。

页面表单默认：figure 8×6 英寸、ticks 16、axis label 20、legend 14；
数据全部内联，浏览器编辑器不读磁盘。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_col,
    geom_errorbar,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    sec_axis,
    theme_bw,
    guide_legend,
    guides,
)
from ggcore.theme import element_blank, element_text, theme
from ggcore.units import unit
from ggio.frame import to_column_table

#: 页面表单默认 figure width / height = 8.0 / 6.0。
SIZE = [8, 6]

#: 页面 demo：name / PCR expression / stdev / RNA-seq expression（4 行）。
XS = ["0h", "4h", "12h", "24h"]
PCR = [2.0, 2.5, 3.8, 4.2]
STDEV = [0.08, 0.12, 0.09, 0.15]
RNA = [1.2, 3.5, 5.2, 6.1]

BAR_COLOUR = "#8E8E8E"
LINE_COLOUR = "#000000"
BAR_LEGEND = "PCR"
LINE_LEGEND = "RNA-seq"

#: 左轴：误差棒上限 4.2 + 0.15，上侧 5% expansion，下侧钉 0。
LEFT_TOP = max(p + s for p, s in zip(PCR, STDEV)) * 1.05

#: 右轴：RNA-seq 数据范围 1.2–6.1 两侧各 5% expansion（ggplot 默认）。
_RNA_SPAN = max(RNA) - min(RNA)
RIGHT_LOW = min(RNA) - 0.05 * _RNA_SPAN
RIGHT_HIGH = max(RNA) + 0.05 * _RNA_SPAN
#: 主轴值 → 次轴值：把左轴 [0, LEFT_TOP] 线性铺到右轴 [RIGHT_LOW, RIGHT_HIGH]。
RIGHT_SLOPE = (RIGHT_HIGH - RIGHT_LOW) / LEFT_TOP


#: 两张 inside 图例的锚点：第一张贴面板左上角，第二张挪到它下面一行。
LEGEND_POS_TOP = {
    "legend.position.inside": (0.015, 0.985),
    "legend.justification.inside": (0.0, 1.0),
}
LEGEND_POS_BELOW = {
    "legend.position.inside": (0.015, 0.921),
    "legend.justification.inside": (0.0, 1.0),
}


def _to_primary(value):
    """RNA-seq 值按右轴量纲换到主轴坐标（柱子与折线共用同一块画布）。"""
    return (value - RIGHT_LOW) / RIGHT_SLOPE


def _category(values, levels):
    """离散轴用 categorical 水平声明顺序，0h/4h/12h/24h 不按字母序重排。"""
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


def build():
    base = to_column_table(
        {
            "x": XS,
            "pcr": PCR,
            "lower": [p - s for p, s in zip(PCR, STDEV)],
            "upper": [p + s for p, s in zip(PCR, STDEV)],
            "rna": [_to_primary(value) for value in RNA],
            # 图例两项：柱子的 fill 与折线的 colour 各用一个常量列，key 文字
            # 就是 PCR / RNA-seq；两张图例各自定位（见 LEGEND_POS_*）。
            "pcr_label": [BAR_LEGEND] * len(XS),
            "rna_label": [LINE_LEGEND] * len(XS),
        }
    )
    x = _category(XS, XS)
    data = ColumnTable(
        [(name, x if name == "x" else base.column(name)) for name in base.names]
    )
    p = (
        ggplot(data, aes(x="x"))
        # 误差棒先画：柱子会把下半段盖住，上游图里只露出柱顶以上那截。
        + geom_errorbar(
            mapping=aes(ymin="lower", ymax="upper"),
            width=0.1,
            linewidth=0.9,
            colour=LINE_COLOUR,
        )
        + geom_col(mapping=aes(y="pcr", fill="pcr_label"), width=0.6)
        # 离散 x 上必须显式给 group：否则 line 层不推组，静默输出空几何。
        + geom_line(
            mapping=aes(y="rna", colour="rna_label", group="rna_label"), linewidth=0.9
        )
        # 上游是实心方块（pch 15），不是默认的实心圆；边长按上游目视对齐。
        + geom_point(mapping=aes(y="rna", colour="rna_label"), shape=15, size=4.3)
        + scale_fill_manual(values={BAR_LEGEND: BAR_COLOUR})
        + scale_colour_manual(values={LINE_LEGEND: LINE_COLOUR})
        # 上游图例是两行、都在面板左上角：PCR 的灰方块在上，RNA-seq 的线点在下。
        # inside 的每张图例各自定位（SIL-788），所以分别给位置，不叠在一起。
        + guides(
            fill=guide_legend(theme=theme(**LEGEND_POS_TOP)),
            # 图例 key 也画成方块（数据点的 shape/size 是图层常量，不会自动进 key）。
            colour=guide_legend(
                theme=theme(**LEGEND_POS_BELOW),
                override_aes={"shape": 15, "size": 4.3},
            ),
        )
        + scale_x_discrete(limits=tuple(XS))
        + scale_y_continuous(
            limits=(0, LEFT_TOP),
            breaks=[0, 1, 2, 3, 4],
            expand=(0, 0),
            **{
                "sec.axis": sec_axis(
                    lambda value: RIGHT_LOW + RIGHT_SLOPE * value,
                    name="RNA-seq Expression",
                    breaks=[1, 2, 3, 4, 5, 6],
                )
            },
        )
        + labs(x=None, y="PCR Relative Expression", fill=None, colour=None)
        + theme_bw(base_size=16)
        + theme(
            **{
                # 上游输出图面板里没有网格线，只有四周的灰色边框。
                "panel.grid": element_blank(),
                "axis.title": element_text(size=20),
                "axis.text": element_text(size=16),
                "legend.position": "inside",
                "legend.text": element_text(size=14),
                # 上游图例 key 是扁条（宽约 2.6 行、高约 0.9 行），不是默认方块。
                "legend.key.width": unit(2.6, "lines"),
                "legend.key.height": unit(0.9, "lines"),
            }
        )
    )
    return {"plot": p, "size": SIZE}
