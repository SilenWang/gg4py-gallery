"""SRplot 复刻：Pearson 相关系数散点图（PCC scatter，页面 049）。

源：https://www.bioinformatics.com.cn/plot_basic_pcc_scatter_plot_049_en
页面不公开源码；按页面内嵌 demo 数据（049_pcc_scatter_plot_en.xlsx：
29 个 miRNA × normal/cancer 两列）与表单默认值还原。页面简介：Pearson
相关系数反映两变量的线性相关程度（-1…1）。输入说明：矩阵输入，第一列
名字、其余列数值；恰两组 → 散点图（本例 x = normal、y = cancer）。

口径（表单默认值）：

- 图幅 6 × 6 in（figure width / height 默认 6.0）。
- 单组散点：点色 #E64B35（color1 默认，npg 色板第一色；「line color
  same」——拟合线同色），点大小 2.0（表单 scatter_size = 40，单位换算
  页面未公开，取 2.0 mm，T3 口径见 meta.notes），透明度 1（默认）。
- 拟合线：method = pearson 默认统计方法下的 lm 直线（「Statistical
  Method」pearson 选中、「Fit type」By group 选中；单组即一条线），
  linewidth = 2（fit line width 默认），并带 95% CI 带（表单
  「fit line (95% CI)」：se = TRUE，ribbon 与线同色）。
- Pearson r 数据侧预计算（内核无统计节点，SIL-1196 判定「数据侧可预
  计算」）：r = 0.979445（n = 29，t = 25.23，df = 27，双侧 p ≈ 2.6e-20），
  以 annotate 文本标注在面板左上空白区。
- 轴标题取列名 normal / cancer（axis label font size 16 默认）；刻度
  文字 14（ticks font size 默认）。theme_classic（SRplot 散点族既有
  case 的同一house口径）。
- 图例：表单 legend 默认「group name」，单组无组名可标（页面说明
  「no group name for only one group」），故不出图例。

数据内联（demo 原值，repr 全精度），浏览器编辑器不读磁盘。
"""

from ggcore.plot import (
    aes,
    annotate,
    geom_point,
    geom_smooth,
    ggplot,
    labs,
    theme_classic,
)
from ggcore.theme import element_text, theme
from ggio.frame import to_column_table

#: 6 × 6 in（页面表单默认 figure width / height）。
SIZE = [6.0, 6.0]

#: demo 行名（miRNA，29 行；仅作数据溯源，散点不标名字）。
NAMES = [
    "hsa-let-7a-5p", "hsa-let-7b-5p", "hsa-let-7c-5p", "hsa-let-7d-3p",
    "hsa-let-7d-5p", "hsa-let-7e-5p", "hsa-let-7f-5p", "hsa-let-7g-5p",
    "hsa-let-7i-5p", "hsa-miR-1-3p", "hsa-miR-100-5p", "hsa-miR-101-3p",
    "hsa-miR-103a-3p", "hsa-miR-106a-5p", "hsa-miR-106b-3p", "hsa-miR-106b-5p",
    "hsa-miR-107", "hsa-miR-10a-5p", "hsa-miR-126-3p", "hsa-miR-126-5p",
    "hsa-miR-1268a", "hsa-miR-127-3p", "hsa-miR-1271-5p", "hsa-miR-1273h-3p",
    "hsa-miR-1278", "hsa-miR-128-3p", "hsa-miR-1288-3p", "hsa-miR-1301-3p",
    "hsa-miR-1307-3p",
]

#: demo normal 列（29 值，原精度）。
NORMAL = [
    9.714245518, 8.447083226, 3.169925001, 6.044394119, 7.77478706,
    6.209453366, 12.88798213, 12.8008999, 14.48545199, 7.707359132,
    4.087462841, 8.768184325, 11.18487534, 2.321928095, 7.707359132,
    2.0, 2.584962501, 5.554588852, 12.53357308, 6.539158811,
    1.584962501, 7.321928095, 1.584962501, 4.95419631, 2.807354922,
    8.194756854, 2.584962501, 3.169925001, 3.321928095,
]

#: demo cancer 列（29 值，原精度）。
CANCER = [
    9.909893084, 8.54303182, 4.321928095, 6.321928095, 8.375039431,
    6.459431619, 12.5557874, 12.73237945, 14.45987983, 6.64385619,
    3.584962501, 8.317412614, 11.93847694, 2.0, 7.876516947,
    4.0, 4.807354922, 5.129283017, 13.03583007, 7.098032083,
    1.0, 7.942514505, 1.0, 4.857980995, 3.584962501,
    8.700439718, 1.584962501, 4.0, 3.906890596,
]

#: npg 色板 color1 默认（点色 = 线色，「line color same」）。
POINT_COLOUR = "#E64B35"

#: 数据侧预计算的 Pearson r（normal vs cancer，n = 29）。
R_LABEL = "Pearson's r = 0.98"

#: r 标注位置：面板左上空白区（低 x 高 y 无数据点），hjust/vjust 左上对齐。
R_X = 1.2
R_Y = 14.2


def build():
    data = {"normal": NORMAL, "cancer": CANCER}
    figure = (
        ggplot(to_column_table(data), aes(x="normal", y="cancer"))
        + geom_point(size=2.0, colour=POINT_COLOUR, alpha=1.0)
        + geom_smooth(
            method="lm",
            formula="y ~ x",
            se=True,
            colour=POINT_COLOUR,
            fill=POINT_COLOUR,
            linewidth=2.0,
        )
        + annotate(
            geom="text",
            x=R_X,
            y=R_Y,
            label=R_LABEL,
            hjust=0.0,
            vjust=1.0,
            size=4.0,
            colour="#333333",
        )
        + labs(x="normal", y="cancer")
        + theme_classic()
        + theme(
            **{
                "axis.title": element_text(size=16),
                "axis.text": element_text(size=14),
            }
        )
    )
    return {"plot": figure, "size": SIZE}