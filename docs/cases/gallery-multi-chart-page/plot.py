"""图形示例：同一页排多张 ggplot2 图（gridExtra 教学页第一例的 patchwork 复刻）。

源：https://r-graph-gallery.com/261-multiple-graphs-on-same-page.html
原页标题「Multiple ggplot2 charts on a single page」：教的是 gridExtra 包的
`grid.arrange()` / `arrangeGrob()` 怎么把多张 ggplot2 图拼进同一页，页面给了
4 个版式示例，数据都是 mtcars 上的四张小图：

    g1 <- ggplot(mtcars, aes(x=qsec)) + geom_density(fill="slateblue")
    g2 <- ggplot(mtcars, aes(x=drat, y=qsec, color=cyl)) +
        geom_point(size=5) + theme(legend.position="none")
    g3 <- ggplot(mtcars, aes(x=factor(cyl), y=qsec, fill=cyl)) +
        geom_boxplot() + theme(legend.position="none")
    g4 <- ggplot(mtcars, aes(x=factor(cyl), fill=factor(cyl))) + geom_bar()

    # 第一例（本图复刻的版式）：
    grid.arrange(g2, arrangeGrob(g3, g4, ncol=2), nrow=2)

复刻口径（SIL-1248 seq 185）：只复刻页面第一个示例的嵌套版式——g2 占满上一行、
g3 与 g4 并排占下一行；组合能力用内核的 patchwork 式组合层（`/` 上下、`|` 并排，
经 `{"gtable": …}` 契约出图，与 gallery-network-any-input / gallery-ggthemes-showcase
同一路径），不引入 gridExtra。`data/mtcars.csv` 不参与浏览器运行，`plot.py` 把
qsec / drat / cyl 三列逐值内联（32 行，与内核 fixtures 的 mtcars 同值）。

降级与折算口径：

- 页面其余 3 个版式示例（g1/g2/g3 三行、g2 + (g3,g4) 两列、g2 + (g3,g4) 两列纵排）
  与 g1（密度图，属第二例）不在本图范围；
- `color=cyl` 的 cyl 是数值列，按原文走连续标度（图例已按原文隐藏）；
  `factor(cyl)` 折成字符串列 "4" / "6" / "8"（R 因子水平按数值升序，与字符串
  升序一致），离散标度默认色板；内部列名 `cyl_f` 的轴标题 / 图例标题用
  `labs()` 写回原文的 `cyl`；
- g2 / g3 的 `theme(legend.position="none")` 照原文保留，g4 的图例保留；
- T3 降级（SIL-1248 report §4.1）：不与 gridExtra 的 R 输出做像素对拍
  （`ci = false`，expected.svg 是站点渲染器自产基线）；组合层的子图槽位
  对齐口径见内核 `docs/notes/composition.md`（panel 几何统一，固定槽位贴子图）。
"""

import csv
from io import StringIO

from ggcore.composition import Patchwork
from ggcore.plot import aes, geom_bar, geom_boxplot, geom_point, ggplot, labs
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [7.2, 6.4]

#: `datasets::mtcars` 的 qsec / drat / cyl（32 行，按 R 的行序；与内核
#: fixtures 的 mtcars 同值）。
DATA = """\
qsec,drat,cyl
16.46,3.9,6
17.02,3.9,6
18.61,3.85,4
19.44,3.08,6
17.02,3.15,8
20.22,2.76,6
15.84,3.21,8
20,3.69,4
22.9,3.92,4
18.3,3.92,6
18.9,3.92,6
17.4,3.07,8
17.6,3.07,8
18,3.07,8
17.98,2.93,8
17.82,3,8
17.42,3.23,8
19.47,4.08,4
18.52,4.93,4
19.9,4.22,4
20.01,3.7,4
16.87,2.76,8
17.3,3.15,8
15.41,3.73,8
17.05,3.08,8
18.9,4.08,4
16.7,4.43,4
16.9,3.77,4
14.5,4.22,8
15.5,3.62,6
14.6,3.54,8
18.6,4.11,4
"""


def build(metrics=None):
    rows = list(csv.DictReader(StringIO(DATA)))
    table = to_column_table(
        {
            "qsec": [float(row["qsec"]) for row in rows],
            "drat": [float(row["drat"]) for row in rows],
            # 原文 color=cyl 用数值列（连续标度）；factor(cyl) 用字符串列。
            "cyl": [float(row["cyl"]) for row in rows],
            "cyl_f": [str(int(float(row["cyl"]))) for row in rows],
        }
    )
    # g2：drat × qsec 散点，colour=cyl 连续标度，原文隐藏图例。
    g2 = (
        ggplot(table, aes(x="drat", y="qsec", colour="cyl"))
        + geom_point(size=5)
        + theme(**{"legend.position": "none"})
    )
    # g3：qsec ~ factor(cyl) 箱线图，fill=cyl，原文隐藏图例；
    # 轴标题写回原文的列名 cyl（内部列叫 cyl_f）。
    g3 = (
        ggplot(table, aes(x="cyl_f", y="qsec", fill="cyl_f"))
        + geom_boxplot()
        + labs(x="cyl")
        + theme(**{"legend.position": "none"})
    )
    # g4：factor(cyl) 计数条形图，fill=factor(cyl)，图例保留（标题同样写回 cyl）。
    g4 = (
        ggplot(table, aes(x="cyl_f", fill="cyl_f"))
        + geom_bar()
        + labs(x="cyl", fill="cyl")
    )
    # 第一例版式：grid.arrange(g2, arrangeGrob(g3, g4, ncol=2), nrow=2)
    # → g2 满宽上一行，g3 | g4 并排下一行。
    figure: Patchwork = g2 / (g3 | g4)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }