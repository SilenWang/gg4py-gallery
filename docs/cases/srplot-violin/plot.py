"""SRplot 068：小提琴图（A/B 两组 × 3 个重复样本）。

源：https://www.bioinformatics.com.cn/plot_basic_vertical_horizontal_violin_plot_068_en
原图：`geom_violin()` + 内嵌箱线图（页面 Fill 默认 `box`），每个样本列
（A1..B3）的 10 个基因值画一个分布；前 3 个样本 #E64B35、后 3 个 #4DBBD5
（页面 color 1–6 的默认值）。

口径：按页面默认表单参数还原——图幅 8×6 in、纵向、ticks 12、axis label 16、
edge line width 1.0、Arial、无轴标题、x 轴标签旋转 90°。
页面 demo 是 10 基因 × 6 样本矩阵，A1=A2=A3、B1=B2=B3，这里照样保留。

密度延伸用 `trim = False` 近似页面的 cut 2.0：内核固定按 3×bw 延伸到数据范围外，
页面 cut 2.0 是 2×bw，因此本图的上下留白比原图各多约 1 个单位（刻度 8–24 不变）。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    geom_boxplot,
    geom_violin,
    ggplot,
    labs,
    scale_fill_manual,
    scale_y_continuous,
)
from ggcore.theme import element_blank, element_text, theme, theme_test

SAMPLES = ["A1", "A2", "A3", "B1", "B2", "B3"]
#: 页面 demo 的 10 基因 × 6 样本矩阵（A/B 各 3 个重复样本，重复列数值相同）。
MATRIX = {
    "A1": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "A2": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "A3": [11.33, 11.5, 13.14, 13.25, 13.5, 14.0, 15.0, 17.0, 17.61, 18.06],
    "B1": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
    "B2": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
    "B3": [13.25, 13.5, 15.24, 16.2, 17.5, 15.5, 18.24, 19.2, 20.5, 20.64],
}
#: 页面 color 1–6 的默认值：前 3 个样本红、后 3 个青。
COLOURS = {
    "A1": "#E64B35",
    "A2": "#E64B35",
    "A3": "#E64B35",
    "B1": "#4DBBD5",
    "B2": "#4DBBD5",
    "B3": "#4DBBD5",
}
#: 页面 y 轴刻度：8–24 每 2 一档（密度按 cut = 2 延伸到数据范围外）。
BREAKS = tuple(float(value) for value in range(8, 25, 2))

SIZE = [8.0, 6.0]


def _factor(values, levels):
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


_SAMPLE: list[str] = []
_VALUE: list[float] = []
for sample in SAMPLES:
    _SAMPLE.extend([sample] * len(MATRIX[sample]))
    _VALUE.extend(float(value) for value in MATRIX[sample])

DATA = ColumnTable(
    [
        ("sample", _factor(_SAMPLE, SAMPLES)),
        ("value", Column("float", _VALUE)),
    ]
)


def build():
    p = (
        ggplot(DATA, aes(x="sample", y="value", fill="sample"))
        # 页面默认 Fill = box：小提琴内叠一个窄箱线图（灰色描边、不填充）。
        # `trim = False` + 页面 cut 2.0：密度延伸到数据范围外（内核按 3×bw 延伸）。
        # `scale = "width"`：页面 6 条小提琴的最大宽度一致，不按密度峰值缩放。
        + geom_violin(width=0.8, scale="width", trim=False, colour="#686868", linewidth=1.0)
        + geom_boxplot(width=0.08, colour="#686868", fill="transparent", linewidth=0.5)
        + scale_fill_manual(values=COLOURS)
        + scale_y_continuous(breaks=BREAKS)
        + labs(x="", y="")
        + theme_test()
        + theme(
            **{
                # 页面 ticks fontsize = 12、axis label = 16（本图无轴标题）。
                "axis.text": element_text(size=12),
                "axis.text.x": element_text(size=12, angle=90, hjust=1, vjust=0.5),
                # 参考图是白底 + 面板边框，没有网格线。
                "panel.grid": element_blank(),
                "legend.position": "none",
            }
        )
    )
    return {"plot": p, "size": SIZE}
