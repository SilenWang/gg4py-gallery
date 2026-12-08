"""图形示例：误差线图（SRplot 025 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_errorbar_plot_025_en
原图：三个条件（Control / Treatment1 / Treatment2）× 三条线（Line1 / Line2 /
Line3），每组 3 个重复；每个点画均值与样本标准差（n − 1）的误差线，同一 Line
的三个条件用折线连接。

口径：页面不公开 R 源码，按 demo 数据与表单默认参数还原——NPG 前三色
（#E64B35 / #4DBBD5 / #00A087）、圆形标记、`with lines`、图例在面板左上角。
demo 的 27 行原始值（Line / Condition / Value）按组聚合成 mean ± sd 后内联在
`ROWS` 里：编辑器在浏览器里运行，没有磁盘可读。
"""

from ggcore.plot import (
    aes,
    geom_errorbar,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_colour_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_rect, theme
from ggio.frame import to_column_table

SIZE = [8, 6]

#: demo 原始值按 (Line, Condition) 聚合后的均值与 mean ± sd 上下界。
#: 原始表（每条 3 个重复）见 data/errorbar-demo.csv；sd 取样本标准差（n − 1）。
ROWS = [
    ("Line1", "Control", 2.5333, 2.3252, 2.7415),
    ("Line1", "Treatment1", 3.1667, 2.9585, 3.3748),
    ("Line1", "Treatment2", 4.1333, 3.9806, 4.2861),
    ("Line2", "Control", 2.8000, 2.7000, 2.9000),
    ("Line2", "Treatment1", 2.5000, 2.4000, 2.6000),
    ("Line2", "Treatment2", 2.3000, 2.2000, 2.4000),
    ("Line3", "Control", 3.3000, 3.2000, 3.4000),
    ("Line3", "Treatment1", 4.0000, 3.9000, 4.1000),
    ("Line3", "Treatment2", 4.4667, 4.2150, 4.7183),
]

#: 页面表单的默认取值：x 轴类别顺序即数据里首次出现的顺序。
CONDITIONS = ["Control", "Treatment1", "Treatment2"]
COLOURS = {"Line1": "#E64B35", "Line2": "#4DBBD5", "Line3": "#00A087"}


def build():
    table = to_column_table(
        {
            "line": [row[0] for row in ROWS],
            "condition": [row[1] for row in ROWS],
            "mean": [row[2] for row in ROWS],
            "lower": [row[3] for row in ROWS],
            "upper": [row[4] for row in ROWS],
        }
    )
    p = (
        ggplot(
            table,
            aes(
                x="condition",
                y="mean",
                ymin="lower",
                ymax="upper",
                colour="line",
                group="line",
            ),
        )
        + geom_errorbar(width=0.03, linewidth=0.9)
        + geom_line(linewidth=1.0)
        + geom_point(size=6.5)
        + scale_colour_manual(values=COLOURS)
        + scale_x_discrete(limits=CONDITIONS)
        # 原图 y 轴刻度间隔 0.5（2.5–4.5），上下界交给默认的 5% expansion。
        + scale_y_continuous(breaks=[2.5, 3.0, 3.5, 4.0, 4.5])
        + labs(x=None, y="Expression", colour=None)
        + theme_bw(base_size=20)
        + theme(
            **{
                # 原图只有横向网格线；图例放在面板内左上角（页面默认布局）。
                "panel.border": element_rect(fill=None, colour="#ACACAC", linewidth=0.9),
                "panel.grid.major.x": element_blank(),
                "panel.grid.minor": element_blank(),
                "legend.position": "inside",
                "legend.position.inside": (0.02, 0.98),
                "legend.justification.inside": (0.0, 1.0),
            }
        )
    )
    return {"plot": p, "size": SIZE}
