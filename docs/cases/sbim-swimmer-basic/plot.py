"""图形示例：基础 swimmer plot（SBIM Graph Gallery 复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/swimmer_plot/swimmer_followup.html

原页用 swimplot 包的 ``swimmer_plot()`` 画基础 swimmer plot：50 名患者每人一条
水平随访条（x=Time、y=ID，coord_flip），填充按 Status（Alive / Lost to follow up /
Dead），``id_order='Time'`` 按随访时间排序，``identifiers=FALSE`` 隐藏患者编号轴，
``alpha=0.75``、``width=0.8``，另加 ``scale_fill_manual`` 三色与
``ylab('Time (Months)')`` 轴标题。

口径（SIL-1433）：

- 内核无 coord_flip；改为时间取 x、患者编号取 y，``geom_rect`` 按段内
  xmin/xmax/ymin/ymax 直接画水平条（coord_flip 只换轴向，不换图元语义）。
- ``id_order='Time'``（increasing=TRUE）即按时间降序排 y 轴：配图像素核对最长条
  在底部。排序与条宽（width=0.8 → ymin=y−0.4、ymax=y+0.4）都在数据侧算好。
- 已按原页配图核对：患者编号轴整体隐藏（无刻度/文字/标题），时间轴保留刻度与
  标题；swimplot 源码 ``identifiers=FALSE`` 即 blank 掉 axis.title.y / axis.text.y /
  axis.ticks.y，本例用 theme 同样 blank 这三项，并照原页清掉面板主/次网格线。
- 原 R 代码 ``values=c("#4daf4a","#e41a1c","#377eb8")`` 是未命名映射，按因子字母序
  水平（Alive / Dead / Lost to follow up）对位；本例改为等价的按名称字典映射
  （配图像素核对：alpha=0.75 叠白底后 Alive=#4daf4a、Dead=#e41a1c、
  Lost to follow up=#377eb8 一一对应）。
- 原页 ``ylab('Time (Months)')`` 标的是 coord_flip 后的时间轴；本例时间轴即 x 轴，
  故用 ``labs(x=...)``。

数据为复刻示意数据（非原页数据）：按原页算法离线生成后内联——set.seed(1931)、
``rexp(n=50, rate=0.5)`` 生成随访时间、按 0.7/0.25/0.05 概率抽 Status，时间四舍五入
到 4 位小数；未使用内置数据集。
"""

from ggcore.plot import (
    aes,
    geom_rect,
    ggplot,
    labs,
    scale_fill_manual,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 复刻示意数据：(随访时间（月）, 状态)，按患者编号 1..50 排列。
PATIENTS: tuple[tuple[float, str], ...] = (
    (3.166, "Alive"),
    (0.0262, "Dead"),
    (0.3818, "Alive"),
    (0.2012, "Lost to follow up"),
    (2.6771, "Lost to follow up"),
    (2.5651, "Alive"),
    (0.1414, "Alive"),
    (1.5693, "Alive"),
    (1.0614, "Alive"),
    (0.4157, "Alive"),
    (3.1341, "Dead"),
    (1.397, "Alive"),
    (1.4603, "Alive"),
    (0.6163, "Lost to follow up"),
    (1.1124, "Lost to follow up"),
    (4.0483, "Alive"),
    (1.7524, "Alive"),
    (1.3803, "Alive"),
    (6.9148, "Alive"),
    (2.2797, "Alive"),
    (2.4113, "Alive"),
    (0.9513, "Dead"),
    (0.2739, "Alive"),
    (0.9666, "Alive"),
    (4.9089, "Alive"),
    (0.2853, "Alive"),
    (2.341, "Alive"),
    (1.497, "Alive"),
    (2.0315, "Alive"),
    (0.9411, "Alive"),
    (1.2664, "Lost to follow up"),
    (0.9834, "Lost to follow up"),
    (0.0248, "Lost to follow up"),
    (0.3289, "Lost to follow up"),
    (1.1226, "Alive"),
    (2.3785, "Alive"),
    (1.569, "Lost to follow up"),
    (0.147, "Alive"),
    (0.2712, "Lost to follow up"),
    (1.1346, "Alive"),
    (2.5399, "Alive"),
    (2.9947, "Lost to follow up"),
    (4.3006, "Alive"),
    (0.9237, "Alive"),
    (0.2821, "Alive"),
    (0.9059, "Lost to follow up"),
    (4.4583, "Lost to follow up"),
    (2.4512, "Lost to follow up"),
    (2.0438, "Alive"),
    (1.6066, "Alive"),
)

#: 原 R 代码 values=c("#4daf4a","#e41a1c","#377eb8") 未命名、按因子字母序水平
#: （Alive / Dead / Lost to follow up）对位；此处改为按名称显式映射，结果相同。
STATUS_COLOURS = {
    "Alive": "#4daf4a",
    "Dead": "#e41a1c",
    "Lost to follow up": "#377eb8",
}

#: 条宽 0.8（原 R width=0.8）：ymin = y - 0.4，ymax = y + 0.4。
BAR_HALF_WIDTH = 0.4

SIZE = [7, 8]


def build():
    # id_order='Time'：按时间降序排 y 轴（y=1 在底部），最长条在底部。
    ordered = sorted(PATIENTS, key=lambda row: row[0], reverse=True)
    y_values = [index + 1 for index in range(len(ordered))]
    table = to_column_table(
        {
            "start": [0.0] * len(ordered),
            "end": [row[0] for row in ordered],
            "status": [row[1] for row in ordered],
            "ymin": [y - BAR_HALF_WIDTH for y in y_values],
            "ymax": [y + BAR_HALF_WIDTH for y in y_values],
        }
    )
    plot = (
        ggplot(table)
        + geom_rect(
            aes(xmin="start", xmax="end", ymin="ymin", ymax="ymax", fill="status"),
            alpha=0.75,
        )
        + scale_fill_manual(values=STATUS_COLOURS, name="Status")
        + labs(x="Time (Months)")
        + theme_bw()
        + theme(
            **{
                "panel.grid.major": element_blank(),
                "panel.grid.minor": element_blank(),
                "axis.title.y": element_blank(),
                "axis.text.y": element_blank(),
                "axis.ticks.y": element_blank(),
            }
        )
    )
    return {"plot": plot, "size": SIZE}