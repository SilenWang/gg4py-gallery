"""图形示例：火柴杆图（SRplot 071 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_stem_plot_071_en
原图：每个基因一条从基线 0 拉到数值的线段，末端一个点。

口径：8 个基因的突变负荷按页面 demo 量级内联，`geom_linerange` 画 0 → 数值，
`geom_point` 画末端点，默认 `theme_bw()`。
"""

from ggcore.plot import aes, geom_linerange, geom_point, ggplot, labs, theme_bw
from ggio.frame import to_column_table

SIZE = [7.2, 4.6]

GENES = ["TP53", "EGFR", "MYC", "KRAS", "BRCA1", "PTEN", "RB1", "CDKN2A"]
#: 每个基因的突变负荷（每 Mb）。
VALUES = [42.5, 38.1, 33.7, 29.4, 25.8, 21.2, 16.6, 11.3]


def build():
    table = to_column_table(
        {"gene": GENES, "value": VALUES, "zero": [0.0] * len(GENES)}
    )
    p = (
        ggplot(table, aes(x="gene", y="value"))
        # 杆用 `geom_linerange`：ymin / ymax 两端都走美学映射，0 → 数值。
        + geom_linerange(aes(ymin="zero", ymax="value"), linewidth=0.9, colour="#4A6FA5")
        + geom_point(size=3.0, colour="#1F3B57")
        + labs(title="Mutation burden by gene", x=None, y="Mutations per Mb")
        + theme_bw()
    )
    return {"plot": p, "size": SIZE}
