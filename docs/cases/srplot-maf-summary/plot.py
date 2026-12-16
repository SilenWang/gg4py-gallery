"""图形示例：MAF 突变汇总堆叠柱状图（SRplot 复刻，maftools plotmafSummary 形态）。

源：https://www.bioinformatics.com.cn/plot_basic_maf_summary_plot_134_en
原页：内置 TCGA 33 癌种的 Masked Somatic Mutation MAF（maftools R 包口径），
选择癌种（可加基因过滤）后输出 MAF 汇总图——按 Variant_Classification
堆叠的突变计数柱状图（plotmafSummary 形态）。

口径（SIL-1248 seq 183，「数据侧预计算即可」，T3 降级）：

- TCGA 内置 MAF 数据不随页面公开（33 个 `TCGA.*.mutect*somatic.maf.gz`），
  无法逐值复刻；本例用确定性合成计数还原 plotmafSummary 的图形态：8 个
  常见癌种 × 9 类 Variant_Classification，计数由固定种子（numpy
  `default_rng(42)`，癌种负担 × 类别份额多项采样）生成后内联，不声称是
  真实统计。
- 绘图只走现有 `geom_bar(stat="identity", position="stack")` +
  `scale_fill_manual()`；配色近似 maftools 堆叠柱常用色板，非逐值复刻。
- 页面基因过滤参数不复刻（汇总到癌种一级）；不与 R / 页面对拍，人工
  视觉签收。
"""

import csv
from io import StringIO

from ggcore.plot import (
    aes,
    geom_bar,
    ggplot,
    labs,
    scale_fill_manual,
    theme_minimal,
)
from ggio.frame import to_column_table

DATA_CSV = """cancer,variant_class,count
LUAD,Missense_Mutation,125
LUAD,Nonsense_Mutation,14
LUAD,Frame_Shift_Del,15
LUAD,Frame_Shift_Ins,17
LUAD,Splice_Site,14
LUAD,Nonstop_Mutation,2
LUAD,In_Frame_Del,10
LUAD,In_Frame_Ins,2
LUAD,Translation_Start_Site,2
LUSC,Missense_Mutation,208
LUSC,Nonsense_Mutation,20
LUSC,Frame_Shift_Del,38
LUSC,Frame_Shift_Ins,12
LUSC,Splice_Site,21
LUSC,Nonstop_Mutation,1
LUSC,In_Frame_Del,13
LUSC,In_Frame_Ins,7
LUSC,Translation_Start_Site,8
BRCA,Missense_Mutation,97
BRCA,Nonsense_Mutation,12
BRCA,Frame_Shift_Del,16
BRCA,Frame_Shift_Ins,4
BRCA,Splice_Site,10
BRCA,Nonstop_Mutation,0
BRCA,In_Frame_Del,10
BRCA,In_Frame_Ins,2
BRCA,Translation_Start_Site,2
COAD,Missense_Mutation,176
COAD,Nonsense_Mutation,17
COAD,Frame_Shift_Del,26
COAD,Frame_Shift_Ins,12
COAD,Splice_Site,23
COAD,Nonstop_Mutation,2
COAD,In_Frame_Del,17
COAD,In_Frame_Ins,8
COAD,Translation_Start_Site,7
KIRC,Missense_Mutation,65
KIRC,Nonsense_Mutation,9
KIRC,Frame_Shift_Del,13
KIRC,Frame_Shift_Ins,4
KIRC,Splice_Site,6
KIRC,Nonstop_Mutation,2
KIRC,In_Frame_Del,7
KIRC,In_Frame_Ins,2
KIRC,Translation_Start_Site,1
HNSC,Missense_Mutation,151
HNSC,Nonsense_Mutation,13
HNSC,Frame_Shift_Del,22
HNSC,Frame_Shift_Ins,11
HNSC,Splice_Site,12
HNSC,Nonstop_Mutation,2
HNSC,In_Frame_Del,11
HNSC,In_Frame_Ins,4
HNSC,Translation_Start_Site,1
BLCA,Missense_Mutation,111
BLCA,Nonsense_Mutation,14
BLCA,Frame_Shift_Del,20
BLCA,Frame_Shift_Ins,9
BLCA,Splice_Site,13
BLCA,Nonstop_Mutation,1
BLCA,In_Frame_Del,13
BLCA,In_Frame_Ins,2
BLCA,Translation_Start_Site,2
THCA,Missense_Mutation,62
THCA,Nonsense_Mutation,9
THCA,Frame_Shift_Del,8
THCA,Frame_Shift_Ins,2
THCA,Splice_Site,7
THCA,Nonstop_Mutation,1
THCA,In_Frame_Del,6
THCA,In_Frame_Ins,3
THCA,Translation_Start_Site,4
"""

FILL_VALUES = {
    "Missense_Mutation": "#4DBBD5",
    "Nonsense_Mutation": "#E64B35",
    "Frame_Shift_Del": "#00A087",
    "Frame_Shift_Ins": "#3C5488",
    "Splice_Site": "#F39B7F",
    "Nonstop_Mutation": "#8491B4",
    "In_Frame_Del": "#91D1C2",
    "In_Frame_Ins": "#DC0000",
    "Translation_Start_Site": "#7E6148",
}

SIZE = [8.0, 5.0]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "cancer": [row["cancer"] for row in rows],
            "variant_class": [row["variant_class"] for row in rows],
            "count": [float(row["count"]) for row in rows],
        }
    )
    plot = (
        ggplot(table, aes(x="cancer", y="count", fill="variant_class"))
        + geom_bar(stat="identity", position="stack", width=0.7)
        + scale_fill_manual(values=FILL_VALUES)
        + labs(x=None, y="Mutation count")
        + theme_minimal()
    )
    return {"plot": plot, "size": SIZE}
