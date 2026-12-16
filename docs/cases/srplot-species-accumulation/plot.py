"""图形示例：物种累积曲线（SRplot 复刻，数据侧预计算）。

源：https://www.bioinformatics.com.cn/plot_basic_species_accumulation_curves_plot_127_en
原页：输入为 样地 × 物种 的矩阵（每行一个样地、每列一个物种的丰度），
输出 X 轴 = 样地序号、Y 轴 = 累积物种数；曲线末端走平说明采样足够。
页面参数：线宽 / 线色 / CI 颜色 / box 颜色与宽度。

口径（SIL-1248 seq 182，「数据侧预计算即可」，T3 降级）：

- 数据为 SRplot 页面 demo（`127_sample_data_en.xlsx`，50 样地 × 225 物种
  丰度矩阵，存 `data/species-counts.csv`）。累积物种数与 95% CI 都在
  数据侧预计算后内联进 plot.py（50 行）：observed = 按样地顺序累积的
  去重物种数；CI = 999 次随机重排样地顺序（`random.Random(42)` 口径的
  numpy `default_rng(42)`）后累积曲线的 2.5 / 97.5 分位（vegan
  `specaccum` 的随机化口径），重跑逐字节一致。
- 绘图只走现有 geom：`geom_ribbon()`（CI 带）+ `geom_line()`（观测曲线）。
- 页面的 box 颜色 / 宽度参数（每样地丰富度箱线）不复刻，CI 带已覆盖
  「不确定性」语义；线色取 SRplot 常用 `#E64B35`、CI 带同色 15% 透明。
  不与 R / 页面对拍，人工视觉签收。
"""

import csv
from io import StringIO

from ggcore.plot import (
    aes,
    geom_line,
    geom_ribbon,
    ggplot,
    labs,
    theme_minimal,
)
from ggio.frame import to_column_table

DATA_CSV = """site,observed,ci_low,ci_high
1,93,80,105
2,113,108,135
3,130,125,151
4,142,139,162
5,152,148,170
6,159,155,176
7,164,161,181
8,169,166,185
9,169,170,188
10,170,174,191
11,170,177,194
12,173,179,196
13,180,182,199
14,183,184,201
15,184,186,202
16,188,188,204
17,189,190,206
18,194,191,207
19,198,193,208
20,200,195,209
21,203,196,211
22,204,197,212
23,207,199,213
24,209,200,214
25,210,201,214
26,211,202,215
27,211,204,216
28,213,204,217
29,214,205,218
30,215,206,218
31,215,208,219
32,215,208,220
33,215,209,220
34,217,210.95,221
35,217,211,221
36,217,212,222
37,219,213,222
38,219,214,223
39,219,214,223
40,220,215,224
41,222,216,224
42,222,217,224
43,223,218,225
44,223,219,225
45,223,219,225
46,224,220,225
47,225,221,225
48,225,222,225
49,225,223,225
50,225,225,225
"""

LINE_COLOUR = "#E64B35"

SIZE = [7.0, 5.0]


def build():
    rows = list(csv.DictReader(StringIO(DATA_CSV)))
    table = to_column_table(
        {
            "site": [float(row["site"]) for row in rows],
            "observed": [float(row["observed"]) for row in rows],
            "ci_low": [float(row["ci_low"]) for row in rows],
            "ci_high": [float(row["ci_high"]) for row in rows],
        }
    )
    plot = (
        ggplot(table, aes(x="site", y="observed", ymin="ci_low", ymax="ci_high"))
        + geom_ribbon(fill=LINE_COLOUR, alpha=0.15)
        + geom_line(colour=LINE_COLOUR, linewidth=0.8)
        + labs(x="Sample number", y="Species number")
        + theme_minimal()
    )
    return {"plot": plot, "size": SIZE}
