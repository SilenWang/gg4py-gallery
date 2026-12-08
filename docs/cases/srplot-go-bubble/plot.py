"""GO/通路富集气泡图（SRplot 081 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_gopathway_enrichment_bubbleplot_081_en
demo 数据 10 行 × 4 列（term / enrichment / pvalue / count）：

- Y 轴是 GO 或 KEGG 通路名（数值行号钉住数据顺序）；
- X 轴是富集程度（gene ratio 一类）；
- 气泡大小映射基因数（count），表单范围 2–6（`scale_size_continuous(range = c(2, 6))`）；
- 气泡颜色映射 -log10(pvalue)（表单默认 -log10 变换），低值绿 #00FF00 → 高值红 #FF0000。

数据内联：浏览器编辑器没有磁盘，`plot.py` 必须自包含。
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

#: 6 × 6 英寸（页面表单默认 figure width / height = 6.0）。
SIZE = [6, 6]

#: 页面 demo：term / enrichment / pvalue / count（10 行 × 4 列）。
TERMS = [
    "RNA transport",
    "Epstein-Barr virus infection",
    "HTLV-I infection",
    "Tuberculosis",
    "MAPK signaling pathway",
    "Neurotrophin signaling pathway",
    "Long-term potentiation",
    "Dopaminergic synapse",
    "Endocytosis",
    "Herpes simplex infection",
]
ENRICHMENT = [
    4.807258641,
    4.569261748,
    3.814616521,
    3.454180941,
    3.378131581,
    3.212102971,
    3.000035266,
    2.967026455,
    2.841316731,
    2.775219173,
]
PVALUE = [
    1.56e-05,
    2.70e-05,
    0.000153244,
    0.000351414,
    0.000418667,
    0.000613617,
    0.000999919,
    0.001078881,
    0.001441064,
    0.001677957,
]
COUNT = [15, 16, 17, 13, 16, 10, 7, 10, 15, 12]


def build():
    data = {
        # Y 轴用数值行号钉住顺序（第 1 行 RNA transport 在最上面）：离散轴自己按
        # 字母序排队，与数据行序不一致时标签会整列错位（SIL-1098 的同一条口径）。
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
