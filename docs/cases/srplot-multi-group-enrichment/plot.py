"""多组 GO/通路富集气泡图（SRplot 016 复刻）。

源：https://www.bioinformatics.com.cn/plot_multi_gopathway_enrichment_bubbleplot_016_en
页面不公开 R 源码；按 demo 数据（016_sample_data_en.xlsx，15 行 × 5 列）与表单
默认参数还原。输入 5 列：Class（BP/CC/MF）/ term（Y 轴）/ Enrichment（X 轴）/
pvalue（颜色，表单默认 -log10 变换）/ count（气泡大小）。

与单组版 081（`srplot-go-bubble`）同一套画法：

- Y 轴是 GO / KEGG 通路名，用数值行号钉住数据顺序（离散轴自己按字母序排队会
  整列错位，SIL-1098 的同一条口径）；demo 行序本身按 BP → CC → MF 分块；
- X 轴是富集程度（Enrichment，gene ratio 一类）；
- 气泡大小映射基因数 count（表单范围 2–6）；
- 气泡颜色映射 -log10(pvalue)（表单默认 -log10 变换），低值绿 #00FF00 →
  高值红 #FF0000。

「多组」体现在 Class 列（BP/CC/MF 三类同图）：页面输出图为单面板（对页面输出
图做了像素检查：无按 Class 分面板/分色的痕迹），Class 只随数据行序保留分块，
不另加图例。数据内联：浏览器编辑器没有磁盘，`plot.py` 必须自包含。
"""

import math

from ggcore.plot import (
    aes,
    geom_point,
    ggplot,
    labs,
    scale_colour_gradient,
    scale_size_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 6 × 6 英寸（页面表单 figure width / height 默认 6.0，与 081 同幅）。
SIZE = [6, 6]

#: 页面 demo（016_sample_data_en.xlsx）：Class / Description / Enrichment /
#: pvalue / count，15 行，行序 BP → CC → MF。原始表见 data/enrichment-demo.csv。
CLASS = ["BP"] * 5 + ["CC"] * 5 + ["MF"] * 5
TERMS = [
    "Glutathione metabolism",
    "Drug metabolism - cytochrome P450",
    "Metabolism of xenobiotics by cytochrome P450",
    "Platinum drug resistance",
    "Biosynthesis of amino acids",
    "Chemical carcinogenesis",
    "Detoxification of Reactive Oxygen Species",
    "Glutathione conjugation",
    "Fluid shear stress and atherosclerosis",
    "Phase II - Conjugation of compounds",
    "Metabolism of amino acids and derivatives",
    "Peroxisome",
    "Pancreatic secretion",
    "Carbon metabolism",
    "Biological oxidations",
]
ENRICHMENT = [
    64.56521739,
    44.47826087,
    43.86896962,
    39.53623188,
    37.67570332,
    34.06845513,
    82.82158921,
    77.47826087,
    20.93094629,
    30.02282609,
    14.69006781,
    27.6071964,
    24.50842946,
    19.52704136,
    14.46883185,
]
PVALUE = [
    1.17877e-08,
    1.79835e-06,
    1.90103e-06,
    2.8867e-06,
    3.50154e-06,
    5.23453e-06,
    6.08923e-06,
    7.47853e-06,
    3.58799e-05,
    1.31345e-04,
    1.41807e-04,
    1.68485e-04,
    2.3961e-04,
    4.6714e-04,
    1.115933e-03,
]
COUNT = [10, 6, 7, 3, 4, 8, 5, 7, 9, 3, 7, 6, 4, 9, 3]


def build():
    data = {
        # Y 轴用数值行号钉住顺序（第 1 行 Glutathione metabolism 在最上面）。
        "y": [float(len(TERMS) - 1 - index) for index in range(len(TERMS))],
        "term": TERMS,
        "enrichment": ENRICHMENT,
        # 颜色映射 -log10(pvalue)：值越小越绿、越大越红（表单默认 -log10 变换）。
        "neglog10p": [-math.log10(p) for p in PVALUE],
        "count": COUNT,
    }
    p = (
        ggplot(to_column_table(data), aes(x="enrichment", y="y"))
        + geom_point(mapping=aes(size="count", colour="neglog10p"))
        + scale_y_continuous(
            breaks=[float(index) for index in range(len(TERMS))],
            labels=list(reversed(TERMS)),
        )
        + scale_size_continuous(name="count", range=(2.0, 6.0))
        + scale_colour_gradient(name="-log10(pvalue)", low="#00FF00", high="#FF0000")
        + labs(x="Enrichment", y=None)
        + theme_bw()
        + theme(**{"panel.grid.minor.y": element_blank()})
    )
    return {"plot": p, "size": SIZE}