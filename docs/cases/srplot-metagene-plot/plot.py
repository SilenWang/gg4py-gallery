"""图形示例：MeRIP-seq peak MetaPlot（SRplot 复刻，元基因图）。

源：https://www.bioinformatics.com.cn/plot_basic_merip_m6a_metaplot_013_en
SRplot（微生信）「MeRIP-seq (m1A, m6A, m5C) MetaPlot」：输入至多 6 个 peak
文件（6 列 chrom / start / end / name / value / strand），把各 peak 的富集信号
按峰顶（summit）对齐聚合成元基因图（metaplot），看 m6A 峰在 summit 附近的
平均轮廓；页面表单默认头尾 1000 bp、区分正负链。

口径（SIL-1248 seq 162，「缺统计节点 / 数据侧可预计算」）：

- 内核没有 peak 聚合 / 元基因统计节点，聚合在数据侧预计算：模拟 900 个
  MACS 风格 peak（固定种子 1288；峰宽 σ 220–620 bp、幅度对数正态、含背景
  噪声），对每个 peak 取 summit 为原点，在 -2000..2000 bp、100 bp 分箱上
  聚合出 treat（IP）与 control（Input）的均值轮廓及 treat 的标准误，内联在
  下面的数组里（与页面示例数据同列序：chrom/start/end/name/value/strand）。
- 复刻 SRplot 元基因图的常规形态：treat 均值实线 + ±SE 浅带、control 均值
  实线、summit 处虚线参考；配色取 SRplot 常用的红 / 深蓝两色。
- T3 降级（SIL-1248 report §4.1）：不与 SRplot 的 R 实现（guitar 包）逐值
  对拍——页面不公开源码、示例输出依赖服务器端 peak 数据；本例按页面表单
  参数与元基因图惯例复刻，确定性内联数据 + 站点渲染器自产基线 + 人工视觉
  签收。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_line,
    geom_ribbon,
    geom_vline,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [6.8, 4.6]

#: 数据侧预计算：900 个模拟 peak（种子 1288）按 summit 对齐、100 bp 分箱的
#: 聚合轮廓（-2000..2000 bp，41 个分箱）。
POSITION = (
    -2000.0, -1900.0, -1800.0, -1700.0, -1600.0, -1500.0, -1400.0, -1300.0,
    -1200.0, -1100.0, -1000.0, -900.0, -800.0, -700.0, -600.0, -500.0,
    -400.0, -300.0, -200.0, -100.0, 0.0, 100.0, 200.0, 300.0, 400.0, 500.0,
    600.0, 700.0, 800.0, 900.0, 1000.0, 1100.0, 1200.0, 1300.0, 1400.0,
    1500.0, 1600.0, 1700.0, 1800.0, 1900.0, 2000.0,
)
TREAT_MEAN = (
    0.0508, 0.0520, 0.0528, 0.0539, 0.0585, 0.0602, 0.0676, 0.0781,
    0.0915, 0.1147, 0.1447, 0.1864, 0.2420, 0.3193, 0.4165, 0.5390,
    0.6835, 0.8401, 0.9854, 1.0925, 1.1323, 1.0930, 0.9861, 0.8386,
    0.6830, 0.5383, 0.4165, 0.3180, 0.2448, 0.1865, 0.1450, 0.1141,
    0.0921, 0.0763, 0.0676, 0.0620, 0.0557, 0.0546, 0.0534, 0.0505,
    0.0508,
)
TREAT_SE = (
    0.0007, 0.0007, 0.0007, 0.0008, 0.0008, 0.0009, 0.0012, 0.0015,
    0.0020, 0.0028, 0.0038, 0.0050, 0.0064, 0.0079, 0.0094, 0.0109,
    0.0121, 0.0133, 0.0147, 0.0160, 0.0166, 0.0160, 0.0147, 0.0133,
    0.0121, 0.0109, 0.0095, 0.0079, 0.0065, 0.0050, 0.0039, 0.0028,
    0.0021, 0.0015, 0.0012, 0.0009, 0.0008, 0.0008, 0.0007, 0.0007,
    0.0007,
)
CONTROL_MEAN = (
    0.0500, 0.0498, 0.0499, 0.0507, 0.0511, 0.0509, 0.0514, 0.0503,
    0.0500, 0.0503, 0.0507, 0.0518, 0.0515, 0.0514, 0.0505, 0.0508,
    0.0506, 0.0513, 0.0503, 0.0505, 0.0499, 0.0500, 0.0500, 0.0507,
    0.0508, 0.0517, 0.0503, 0.0516, 0.0510, 0.0500, 0.0501, 0.0515,
    0.0512, 0.0503, 0.0511, 0.0496, 0.0498, 0.0504, 0.0511, 0.0510,
    0.0501,
)

#: SRplot 风格两色（红 / 深蓝）。
TREAT_COLOUR = "#E64B35"
CONTROL_COLOUR = "#3C5488"


def build():
    positions = list(POSITION)
    treat = list(TREAT_MEAN)
    se = list(TREAT_SE)
    control = list(CONTROL_MEAN)
    long_table = to_column_table(
        {
            "pos": positions + positions,
            "value": treat + control,
            "sample": ["treat"] * len(positions) + ["control"] * len(positions),
            "group": [0] * len(positions) + [1] * len(positions),
        }
    )
    band = to_column_table(
        {
            "pos": positions,
            "lo": [mean - err for mean, err in zip(treat, se, strict=True)],
            "hi": [mean + err for mean, err in zip(treat, se, strict=True)],
        }
    )
    figure = (
        ggplot(long_table, aes(x="pos", y="value", colour="sample", group="group"))
        + geom_ribbon(
            data=band,
            mapping=aes(x="pos", ymin="lo", ymax="hi"),
            fill=TREAT_COLOUR,
            alpha=0.15,
            inherit_aes=False,
        )
        + geom_line(linewidth=0.8)
        + geom_vline(xintercept=0.0, linetype="dashed", colour="#666666", linewidth=0.5)
        + annotate(
            "text",
            x=0.0,
            y=1.29,
            label="peak summit",
            colour="#666666",
            size=3.0,
        )
        + scale_colour_manual(values={"treat": TREAT_COLOUR, "control": CONTROL_COLOUR})
        + scale_x_continuous(limits=(-2200.0, 2200.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.38), expand=(0.0, 0.0))
        + labs(x="Distance to peak summit (bp)", y="Mean m6A enrichment", colour="Sample")
        + theme_minimal(base_size=10)
    )
    return {"plot": figure, "size": SIZE}