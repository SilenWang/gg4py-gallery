"""火山图（SRplot 086 三色火山图复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_3_color_volcano_plot_086_en
原图：x = log2 Fold change，y = -log10(Pvalue)；按 |log2FC| 与 P 值阈值把基因分成
上调（红）/ 下调（蓝）/ 不显著（灰）三类着色，并有 ±FC 与 P 阈值的虚线参考线。

口径：页面不公开 R 源码，按三列输入（gene / log2FC / Pvalue）与表单默认参数还原——
阈值 |log2FC| > 1、P < 0.05，三色 #E64B35 / #4DBBD5 / #B0B0B0，圆形点、theme_bw。
页面 demo 数据有 19350 行，太大无法内联进浏览器编辑器，故改用 250 个确定性基因
（固定种子 1248 的伪随机：log2FC 三段正态混合、-log10P 均匀分布），只呈现火山图的
分布形态，不与 SRplot demo 的数值逐点对拍；基因名不参与绘图（默认不标注单个点）。
数据在 build() 里内联，跨 CPython / Pyodide 一致。
"""

from ggcore.plot import (
    aes,
    geom_hline,
    geom_point,
    geom_vline,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [7.0, 5.5]

#: 250 个确定性基因的 log2 Fold change（x 轴）。
LOG2FC = [
    1.866, -0.823, 2.086, -0.554, 1.837, 0.34, 1.14, 0.051,
    2.305, 2.322, 1.821, 0.159, -0.069, -2.161, 0.072, -1.375,
    0.164, -1.957, 0.267, 0.786, -0.354, 0.181, 0.036, 0.453,
    -1.96, 1.398, 0.406, 0.483, 0.323, -1.361, 1.532, -2.223,
    -0.468, 0.086, -0.379, 0.461, 1.937, 0.261, -1.824, 0.17,
    0.58, 0.001, -0.625, -0.765, 0.125, 1.584, 0.163, 0.112,
    -0.657, -0.191, -2.078, -0.283, -0.732, 1.874, 0.968, -0.737,
    0.07, 2.523, 1.824, -0.901, -0.466, 0.364, 0.441, -2.447,
    0.676, -0.298, -0.111, 1.202, 1.241, -0.793, 1.9, 2.064,
    -2.089, -0.525, -0.197, 0.641, 2.302, -0.193, 0.395, 0.183,
    -0.268, -0.115, 1.247, -0.706, -0.343, 0.473, 2.347, -1.117,
    -2.167, -2.409, 2.121, 0.763, 0.301, -1.943, 0.354, -2.421,
    -0.891, 1.745, -0.021, -0.245, 1.243, 0.234, -0.094, 0.126,
    -0.738, -0.502, 0.243, 1.272, -1.527, 0.901, -0.15, -0.112,
    -0.032, -2.221, -0.348, 0.575, -0.968, -2.248, -0.272, 0.364,
    1.527, -2.355, -0.093, -0.81, 2.296, -0.533, 0.856, 0.326,
    -1.938, 0.54, -1.494, 1.821, -0.107, 0.168, -1.32, 1.852,
    -0.028, 0.242, 0.328, -1.372, 1.424, -0.473, -2.093, -1.182,
    -0.064, -0.93, -0.907, 0.618, -0.841, 1.103, 0.363, -0.021,
    -2.37, 0.814, -0.29, 0.558, 1.413, -1.609, 0.697, 1.353,
    0.322, 1.548, 1.24, -0.234, 0.429, -0.434, -0.416, -0.465,
    0.008, 1.959, 1.63, 0.485, -2.349, -1.642, -0.337, -0.748,
    -2.213, 0.277, -1.007, -0.244, -1.043, -1.011, 0.977, 1.182,
    -0.425, 1.928, -3.388, -2.036, 0.162, -0.244, 0.65, 0.445,
    -0.119, -2.425, -0.315, -0.929, 3.042, -0.226, 1.09, -0.933,
    -1.575, -0.416, -0.796, -0.366, -1.85, 1.362, -2.12, 0.077,
    1.07, -0.246, 0.43, -0.269, -1.741, 0.806, -0.418, -0.672,
    1.628, 0.051, 0.041, -1.504, 1.895, -0.767, -1.026, -2.195,
    -0.385, 0.198, 1.908, 0.199, 2.212, -2.307, -0.243, 0.039,
    -1.174, 0.127, 1.73, -0.643, -0.09, 2.265, 0.611, -0.171,
    -0.809, 0.153, 0.455, -0.416, -1.024, 0.622, -0.428, -0.296,
    1.377, 0.431,
]

#: 同一批基因的 -log10(Pvalue)（y 轴）。
NEGLOG10P = [
    0.611, 0.895, 3.769, 1.099, 3.635, 0.577, 2.833, 1.048,
    2.377, 2.795, 2.012, 0.236, 0.589, 1.583, 0.264, 2.144,
    0.347, 2.044, 0.734, 0.414, 1.076, 0.716, 0.693, 0.416,
    3.213, 0.06, 0.794, 0.356, 0.336, 3.58, 0.096, 5.263,
    0.876, 0.063, 0.724, 0.688, 2.004, 1.016, 5.063, 0.919,
    0.119, 1.004, 0.288, 0.634, 0.414, 3.152, 1.058, 0.775,
    0.167, 0.2, 5.068, 0.547, 0.059, 1.849, 0.202, 0.079,
    0.224, 2.615, 4.687, 0.537, 0.664, 0.688, 0.705, 2.692,
    0.398, 0.251, 0.255, 1.94, 4.674, 0.661, 5.112, 3.293,
    1.504, 0.302, 0.471, 0.836, 2.671, 0.293, 0.047, 0.996,
    0.828, 0.073, 0.05, 1.122, 0.896, 1.099, 5.332, 0.444,
    3.408, 4.034, 3.022, 0.564, 0.328, 4.537, 0.969, 3.499,
    0.224, 1.794, 1.144, 0.445, 4.341, 0.57, 0.304, 0.874,
    0.663, 0.335, 0.862, 0.864, 0.105, 0.66, 0.778, 0.678,
    0.984, 4.992, 0.688, 0.364, 0.246, 2.557, 0.616, 0.691,
    5.306, 3.48, 0.889, 0.857, 5.223, 0.034, 0.601, 1.135,
    3.429, 0.392, 2.264, 1.639, 0.805, 0.214, 3.22, 2.452,
    0.555, 1.074, 0.824, 3.683, 1.617, 0.914, 1.864, 0.427,
    0.486, 0.922, 0.094, 0.946, 0.279, 0.606, 0.699, 0.286,
    4.939, 4.21, 0.061, 0.526, 2.471, 1.119, 0.643, 4.377,
    0.905, 2.587, 0.252, 0.604, 0.939, 0.915, 1.125, 0.502,
    1.006, 0.319, 4.002, 1.111, 3.135, 0.508, 0.961, 0.147,
    4.008, 0.387, 0.836, 0.087, 0.099, 0.27, 0.085, 1.419,
    1.066, 3.544, 4.697, 3.174, 0.301, 1.004, 1.001, 1.076,
    0.467, 1.494, 0.646, 0.801, 4.716, 0.478, 5.316, 0.381,
    2.793, 1.064, 0.336, 0.99, 5.223, 0.563, 3.202, 0.555,
    0.635, 0.515, 1.09, 0.187, 2.254, 0.881, 1.024, 0.959,
    1.63, 0.4, 0.809, 2.425, 1.885, 1.103, 1.038, 2.771,
    0.542, 0.184, 2.733, 0.939, 4.534, 5.114, 0.17, 0.07,
    1.931, 0.907, 1.55, 0.714, 0.607, 4.062, 1.021, 0.739,
    0.873, 0.397, 0.105, 1.095, 0.338, 0.778, 0.536, 1.045,
    0.257, 0.63,
]

#: 按 |log2FC| > 1 且 P < 0.05（即 -log10P > 1.301）划分的三类。
CATEGORY = [
    "Not sig", "Not sig", "Up", "Not sig", "Up", "Not sig",
    "Up", "Not sig", "Up", "Up", "Up", "Not sig",
    "Not sig", "Down", "Not sig", "Down", "Not sig", "Down",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Down", "Not sig", "Not sig", "Not sig", "Not sig", "Down",
    "Not sig", "Down", "Not sig", "Not sig", "Not sig", "Not sig",
    "Up", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Not sig", "Up", "Not sig", "Not sig",
    "Not sig", "Not sig", "Down", "Not sig", "Not sig", "Up",
    "Not sig", "Not sig", "Not sig", "Up", "Up", "Not sig",
    "Not sig", "Not sig", "Not sig", "Down", "Not sig", "Not sig",
    "Not sig", "Up", "Up", "Not sig", "Up", "Up",
    "Down", "Not sig", "Not sig", "Not sig", "Up", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Up", "Not sig", "Down", "Down",
    "Up", "Not sig", "Not sig", "Down", "Not sig", "Down",
    "Not sig", "Up", "Not sig", "Not sig", "Up", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Down",
    "Not sig", "Not sig", "Not sig", "Down", "Not sig", "Not sig",
    "Up", "Down", "Not sig", "Not sig", "Up", "Not sig",
    "Not sig", "Not sig", "Down", "Not sig", "Down", "Up",
    "Not sig", "Not sig", "Down", "Up", "Not sig", "Not sig",
    "Not sig", "Down", "Up", "Not sig", "Down", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Up", "Not sig", "Not sig", "Up", "Not sig", "Up",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Up", "Not sig", "Down", "Not sig",
    "Not sig", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Not sig", "Up", "Not sig", "Up",
    "Down", "Down", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Down", "Not sig", "Not sig", "Up", "Not sig",
    "Up", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Down", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Down", "Not sig", "Not sig", "Not sig",
    "Up", "Not sig", "Not sig", "Down", "Up", "Not sig",
    "Not sig", "Down", "Not sig", "Not sig", "Up", "Not sig",
    "Up", "Down", "Not sig", "Not sig", "Down", "Not sig",
    "Up", "Not sig", "Not sig", "Up", "Not sig", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig", "Not sig", "Not sig",
    "Not sig", "Not sig", "Not sig", "Not sig",
]

#: SRplot 三色火山图的默认配色：上调红 / 下调蓝 / 不显著灰。
COLOURS = {"Up": "#E64B35", "Down": "#4DBBD5", "Not sig": "#B0B0B0"}

#: 表单默认阈值：fold change cutoff = 1，P cutoff = 0.05。
FC_CUTOFF = 1.0
P_CUTOFF = 0.05
#: -log10(0.05) ≈ 1.301：水平参考线的位置。
NEGP_CUTOFF = 1.30103


def build():
    table = to_column_table(
        {"log2fc": LOG2FC, "neglog10p": NEGLOG10P, "category": CATEGORY}
    )
    p = (
        ggplot(table, aes(x="log2fc", y="neglog10p", colour="category"))
        # 阈值参考线：±FC 两条竖线 + P 阈值一条横线（虚线）。
        + geom_vline(xintercept=-FC_CUTOFF, linetype="dashed", colour="#555555", linewidth=0.5)
        + geom_vline(xintercept=FC_CUTOFF, linetype="dashed", colour="#555555", linewidth=0.5)
        + geom_hline(yintercept=NEGP_CUTOFF, linetype="dashed", colour="#555555", linewidth=0.5)
        + geom_point(size=1.6, alpha=0.85, shape=19)
        + scale_colour_manual(values=COLOURS)
        + scale_x_continuous(name="log2 Fold change")
        + scale_y_continuous(name="-log10(Pvalue)")
        + labs(colour=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid.minor": element_blank(),
                "legend.position": "right",
            }
        )
    )
    return {"plot": p, "size": SIZE}
