"""图形示例：相关矩阵图（GGally `ggcorr()` 风格，R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/199-correlation-matrix-with-ggally.html
「Visualize correlation with `ggcorr()`」一节：把变量两两 Pearson 相关铺成
n×n 瓦片矩阵、格内标注相关系数；配色与取值范围按 `ggcorr()` 默认（low
`#3B9AB2` / mid `#EEEEEE` / high `#F21A00`、midpoint 0、limits -1..1）。

口径（SIL-1248 seq 160，「缺统计节点 / 数据侧可预计算」）：

- 内核没有相关统计节点，相关矩阵在数据侧预计算后内联在本文件
  （`CORR`，96 个合成观测、固定种子 1288，模拟 mtcars 的直觉相关结构；
  变量名沿用 mtcars 直觉，便于对照页面语境）。
- T3 降级（SIL-1248 report §4.1）：只复刻 `ggcorr()` 相关矩阵一节；页面其余
  的 `ggpairs()` 散点矩阵 / 分组着色 / `upper`/`lower` 换图型不复刻（散点矩阵
  见 gallery-correlogram-pairs）。
- 对角线恒为 1；行序自上而下、列序自左而右都与变量表一致。
"""

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_text,
    geom_tile,
    ggplot,
    scale_fill_gradient2,
    scale_x_discrete,
    scale_y_discrete,
)
from ggcore.theme import theme_minimal
from ggio.frame import to_column_table

SIZE = [6.4, 5.9]

#: 变量表：行/列顺序（矩阵行列都按它排）。
VARIABLES = ("mpg", "disp", "hp", "drat", "wt", "qsec", "vs", "am")

#: 数据侧预计算的 Pearson 相关矩阵（96 个合成观测、种子 1288，3 位小数）。
CORR = (
    (1.000, -0.738, -0.818, 0.502, -0.906, 0.442, -0.202, 0.210),
    (-0.738, 1.000, 0.748, -0.494, 0.865, -0.496, 0.238, -0.172),
    (-0.818, 0.748, 1.000, -0.554, 0.875, -0.463, 0.278, -0.132),
    (0.502, -0.494, -0.554, 1.000, -0.565, 0.270, -0.146, 0.145),
    (-0.906, 0.865, 0.875, -0.565, 1.000, -0.537, 0.284, -0.231),
    (0.442, -0.496, -0.463, 0.270, -0.537, 1.000, -0.286, 0.132),
    (-0.202, 0.238, 0.278, -0.146, 0.284, -0.286, 1.000, -0.206),
    (0.210, -0.172, -0.132, 0.145, -0.231, 0.132, -0.206, 1.000),
)

#: `ggcorr()` 默认配色（low / mid / high）。
GGCORR_LOW = "#3B9AB2"
GGCORR_MID = "#EEEEEE"
GGCORR_HIGH = "#F21A00"


def build():
    n = len(VARIABLES)
    rows_x: list[str] = []
    rows_y: list[str] = []
    labels: list[str] = []
    values: list[float] = []
    # 离散轴按 limits 的顺序自下而上排：y 轴给倒表序，第一个变量才在顶部；
    # x 轴给正表序，第一个变量在左边。
    for i in range(n):
        for j in range(n):
            rows_y.append(VARIABLES[i])
            rows_x.append(VARIABLES[j])
            values.append(CORR[i][j])
            labels.append(f"{CORR[i][j]:.2f}")
    table = to_column_table(
        {"var1": rows_y, "var2": rows_x, "r": values, "label": labels}
    )
    figure = (
        ggplot(table, aes(x="var2", y="var1", fill="r"))
        + geom_tile(colour="white", linewidth=0.6)
        + geom_text(aes(label="label"), size=2.6, colour="#1A1A1A")
        + scale_fill_gradient2(
            low=GGCORR_LOW,
            mid=GGCORR_MID,
            high=GGCORR_HIGH,
            midpoint=0.0,
            limits=(-1.0, 1.0),
            oob="squish",
            name="r",
        )
        + scale_x_discrete(limits=list(VARIABLES))
        + scale_y_discrete(limits=list(reversed(VARIABLES)))
        + coord_fixed()
        + theme_minimal(base_size=10)
    )
    return {"plot": figure, "size": SIZE}