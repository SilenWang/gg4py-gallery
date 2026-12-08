"""图形示例：通路富集分类柱状图（SRplot 124 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_pathway_enrichment_categorical_bar_plot_124_en
demo 数据 21 行 × 2 列（Description / Gene Count），取自页面内嵌数据
（124_pathway_category_example_en.xlsx 同一份）。

原图口径：横向条形，条长是基因数，按 KEGG Pathway 的六大类着色，类别之间
连续排布；条端右侧标数值，x 轴 0–18 每 2 一格。

与上游 demo 图的对齐情况（上游不公开源码，按页面内嵌 demo 数据与出图结果还原）：

1. 分组与行序一致。上游从顶到底的条长依次是 5 / 10 / 9 / 16,16 / 12,12,12,12 /
   12 条类目，正好是 KEGG 六大类（Metabolism → Genetic Information Processing →
   Environmental Information Processing → Cellular Processes → Organismal
   Systems → Human Diseases）的行数 1/1/1/2/4/12，组内保持 demo 行序。这里同序。
   归类依据 https://www.kegg.jp/kegg/pathway.html：Neurotrophin signaling pathway
   属 Organismal Systems，ErbB signaling pathway 属 Environmental Information
   Processing。
2. 唯一的形态差异：上游的类别标识是右侧一条按组行数拉伸、不带文字的色带；这里
   用 gg4py 的常规图例，六项等距并带类别名。颜色与类别顺序不变（页面表单默认的
   npg 前六色）。数值标签两图都在条外右端、黑字。

数据全部内联：浏览器编辑器不读磁盘，也没有 `data/` 目录。
"""

from ggcore.data import Column, ColumnTable
from ggcore.plot import (
    aes,
    coord_flip,
    geom_col,
    geom_text,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_line, element_text, margin, theme

SIZE = [8.4, 6.2]

#: KEGG Pathway 六大类（顺序同 upstream 表单：代谢 → 遗传 → 环境 → 细胞 → 生物体 → 疾病）。
CATEGORIES = [
    "Metabolism",
    "Genetic Information Processing",
    "Environmental Information Processing",
    "Cellular Processes",
    "Organismal Systems",
    "Human Diseases",
]

#: 页面表单的默认配色（npg 前六色），按 `CATEGORIES` 同序。
COLOURS = {
    "Metabolism": "#E64B35",
    "Genetic Information Processing": "#4DBBD5",
    "Environmental Information Processing": "#00A087",
    "Cellular Processes": "#3C5488",
    "Organismal Systems": "#F39B7F",
    "Human Diseases": "#8491B4",
}

#: 页面 demo 数据 21 行 × 2 列，按 demo 原顺序；第三列是 KEGG 归类。
ROWS = [
    ("Glioma", 10, "Human Diseases"),
    ("Acute myeloid leukemia", 9, "Human Diseases"),
    ("Thyroid cancer", 6, "Human Diseases"),
    ("Chronic myeloid leukemia", 10, "Human Diseases"),
    ("Melanogenesis", 12, "Organismal Systems"),
    ("Bladder cancer", 7, "Human Diseases"),
    ("Melanoma", 9, "Human Diseases"),
    ("Prostate cancer", 10, "Human Diseases"),
    ("Ribosome", 10, "Genetic Information Processing"),
    ("Non-small cell lung cancer", 7, "Human Diseases"),
    ("Basal cell carcinoma", 7, "Human Diseases"),
    ("Glycine, serine and threonine metabolism", 5, "Metabolism"),
    ("Neurotrophin signaling pathway", 12, "Organismal Systems"),
    ("Small cell lung cancer", 9, "Human Diseases"),
    ("Osteoclast differentiation", 12, "Organismal Systems"),
    ("ErbB signaling pathway", 9, "Environmental Information Processing"),
    ("Colorectal cancer", 7, "Human Diseases"),
    ("Natural killer cell mediated cytotoxicity", 12, "Organismal Systems"),
    ("Regulation of actin cytoskeleton", 16, "Cellular Processes"),
    ("Endometrial cancer", 6, "Human Diseases"),
    ("Endocytosis", 16, "Cellular Processes"),
]

#: 类别按 `CATEGORIES` 顺序分段，组内保持 demo 行序。`pathway` 做成 categorical、
#: levels 用 `_LEVELS`：离散轴自下而上摆放，`_LEVELS[0]`（即 `_ORDER` 末条）在最
#: 下面，于是 `_ORDER` 第一条落在最上面（与上游一致）。轴标签顺序由 levels 决定，
#: 不再靠 limits 参数指定 —— 那条路径下内核会按字母序取 breaks，与数据行序
#: 脱节（SIL-1170 审计打回的那次错位）。
_ORDER = [
    row[0]
    for category in CATEGORIES
    for row in ROWS
    if row[2] == category
]
_LEVELS = list(reversed(_ORDER))

_BY_PATHWAY = {row[0]: row for row in ROWS}

def _category_column(values, levels):
    """categorical：levels 就是标度顺序，图例按 KEGG 六大类排，不按字母序。"""
    index = {level: number for number, level in enumerate(levels)}
    return Column("categorical", [index[value] for value in values], levels=tuple(levels))


DATA = ColumnTable(
    [
        # categorical + levels：轴标签与柱位序同源，避免 labels 按字母序排列。
        ("pathway", _category_column(_ORDER, _LEVELS)),
        ("count", Column("float", [float(_BY_PATHWAY[name][1]) for name in _ORDER])),
        # 数值标签列：关键字形式声明 kind，语义等价于普通字符串列。
        ("label", Column(kind="str", values=[str(_BY_PATHWAY[name][1]) for name in _ORDER])),
        (
            "category",
            _category_column([_BY_PATHWAY[name][2] for name in _ORDER], CATEGORIES),
        ),
    ]
)


def build():
    p = (
        ggplot(DATA, aes(x="pathway", y="count", fill="category"))
        + geom_col(width=0.82)
        + coord_flip()
        # 上游把数值写在条外右端（黑字）；轴端留到 18，最长条 16 的标签不会被裁。
        + geom_text(aes(label="label"), hjust=-0.35, size=2.6)
        + scale_fill_manual(values=COLOURS, breaks=CATEGORIES)
        # 离散类目轴：顺序由 `pathway` 列的 levels 决定（见 DATA），这里只管留白：
        # 两端各 1.2 个类别位（≥0.6 的口径）。条宽 0.82 吃掉半条（0.41 位）后，
        # 首末条与面板上下沿仍有 ≈0.79 位（≈14pt），不贴边、不削平。
        + scale_x_discrete(expand=(0, 1.2))
        # 计数轴：上限 18 是 max(count)=16 的 1.125 倍（≥1.08 的余量口径），
        # 最长条顶到面板右沿还有 2 格（≈30pt）。expand=(0,0) 只锁轴范围，
        # 柱顶不会被贴死，因为上限本身已留出 8% 以上的余量。
        + scale_y_continuous(limits=(0, 18), breaks=list(range(0, 19, 2)), expand=(0, 0))
        # coord_flip 后数值轴翻到底部：轴标题跟 `srplot-horizontal-bar-062`
        # 一样写在 x 上（写 y 会留在左侧竖排，压到画布缘）。
        + labs(x="Gene Count", y=None, fill=None)
        + theme_bw()
        + theme(
            **{
                "panel.grid.major": element_blank(),
                "panel.grid.minor": element_blank(),
                "panel.border": element_blank(),
                "axis.line": element_line(colour="black"),
                "axis.text.y": element_text(size=7.8),
                # 最长的通路名在 6.6pt 下约 132pt；左留白补到 20pt 避免压到画布缘。
                "plot.margin": margin(6, 12, 12, 20),
                "legend.position": "right",
                "legend.title": element_blank(),
                # 图例六项里最长的一行是 "Environmental Information Processing"，
                # 8.8pt 时右缘只离画布 3.3pt；缩到 7.2pt 留出余量。
                "legend.text": element_text(size=7.2),
            }
        )
    )
    return {"plot": p, "size": SIZE}
