"""森林图（SRplot 099 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_forest_plot_099_en
原图：荟萃分析的森林图——每行一个研究/基因，水平线段是风险比（HR）的 95% 置信区间，
区间中间的点是 HR 点估计，HR = 1 处一条竖直参考线（无效应线）；点的颜色按
「p 值显著性 × HR 方向」四档着色。

口径：页面不公开 R 源码，按页面 demo 的五列数据（基因 / HR / 95% CI 下限 / 上限 /
Pvalue）还原。HR 是比值，横轴取 log10 刻度（森林图惯例，使 CI 在对数轴上关于 HR
对称），竖直参考线在 HR = 1。颜色按 SRplot 的四档（p<0.05 且 HR>1 / p<0.05 且 HR<1 /
p>0.05 且 HR>1 / p>0.05 且 HR<1），取 NPG 风格红/蓝/灰绿；demo 的 15 个基因 P 值均
< 0.05，故实际出现「显著且 HR>1」「显著且 HR<1」两档。左侧的 HR/P 值文字表格是页面
的可选排版，这里从简不画（y 轴已是基因名），属 T3 降级口径。
"""

from ggcore.plot import (
    aes,
    geom_errorbarh,
    geom_point,
    geom_vline,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_log10,
    scale_y_discrete,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.0, 6.0]

#: 页面 demo 的 15 行：(基因, HR, 95% CI 下限, 上限, Pvalue)。
ROWS = [
    ("HAPLN2", 1.119, 1.022, 1.226, 1.519e-2),
    ("NES", 1.194, 1.005, 1.292, 3.844e-2),
    ("CRABP2", 1.152, 1.010, 1.313, 3.434e-2),
    ("ISG20L2", 1.567, 1.063, 1.683, 1.140e-3),
    ("MRPL24", 1.095, 1.004, 1.195, 4.014e-2),
    ("IQGAP3", 1.061, 1.004, 1.121, 3.581e-2),
    ("NAXE", 1.064, 1.007, 1.125, 2.684e-2),
    ("GPATCH4", 1.066, 1.003, 1.134, 3.952e-2),
    ("TTC24", 0.625, 0.434, 0.924, 4.541e-2),
    ("BCAN", 1.157, 1.012, 1.323, 3.304e-2),
    ("RRNAD1", 1.196, 1.005, 1.422, 4.381e-2),
    ("MYC", 1.627, 1.031, 1.732, 8.230e-3),
    ("CMPK2", 1.116, 1.021, 1.246, 4.927e-2),
    ("RNF144A", 1.169, 1.051, 1.301, 4.240e-3),
    ("RSAD2", 1.072, 1.012, 1.134, 1.704e-2),
]

#: SRplot 四档配色（NPG 风格近似）：显著红 / 显著蓝 / 不显著灰蓝 / 不显著灰绿。
PALETTE = {
    "sig_up": "#E64B35",
    "sig_down": "#3C5488",
    "ns_up": "#8497B0",
    "ns_down": "#91D1C2",
}
#: 图例顺序固定，便于阅读。
ORDER = ("sig_up", "sig_down", "ns_up", "ns_down")


def _category(hr: float, p: float) -> str:
    significant = p < 0.05
    if significant and hr > 1:
        return "sig_up"
    if significant and hr < 1:
        return "sig_down"
    if hr > 1:
        return "ns_up"
    return "ns_down"


def build():
    genes = [row[0] for row in ROWS]
    categories = [_category(row[1], row[4]) for row in ROWS]
    present = [name for name in ORDER if name in set(categories)]
    table = to_column_table(
        {
            "gene": genes,
            "hr": [row[1] for row in ROWS],
            "lo": [row[2] for row in ROWS],
            "hi": [row[3] for row in ROWS],
            "category": categories,
        }
    )
    p = (
        ggplot(table, aes(y="gene", colour="category"))
        # 95% CI 的水平线段（两端小帽）+ HR 点估计。
        + geom_errorbarh(aes(xmin="lo", xmax="hi"), height=0.25, linewidth=0.8)
        + geom_point(aes(x="hr"), size=3.0)
        # 无效应线：HR = 1（log 轴上 log10(1) = 0）。
        + geom_vline(xintercept=1.0, linetype="dashed", colour="#333333", linewidth=0.6)
        + scale_colour_manual(values={name: PALETTE[name] for name in present})
        # 第一个基因在最上方：离散 y 轴默认自下而上，limits 反过来排。
        + scale_y_discrete(limits=genes[::-1])
        + scale_x_log10(breaks=[0.4, 0.6, 1.0, 1.6], limits=(0.35, 2.2))
        + labs(x="Hazard ratio (95% CI)", y=None, colour=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid.minor": element_blank(),
                "legend.position": "right",
            }
        )
    )
    return {"plot": p, "size": SIZE}