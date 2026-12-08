"""日历热图（SRplot 098 复刻）。

源：https://www.bioinformatics.com.cn/plot_basic_calendar_heatmap_plot_098_en
页面不公开源码，输入两列（`date` + 值列），按页面 demo 数据与内嵌输出图
（098_basic_calendar_heatmap_plot.png）还原：

- 每一年一块，上下排列；块内 7 行 × 53 列（星期几 × 周），周日在最上、
  周六在最下，列从「包含 1 月 1 日的那一周的周日」开始（数据缺的日留白）；
- 值域 0–113.568，连续色阶 red → white → blue（高值红、低值蓝），右侧竖直
  连续色条，范围按 ggplot 默认在数据两侧各扩 5%；
- 格子之间留灰色缝（#BEBEBE）；每个月之间一条黑色分隔线，线在两块内部各画
  一段、块间空隙断开；月份缩写居中在该月的列块下方；
- 两年共 730 天（2020 是闰年），全部内联（浏览器编辑器不读磁盘）。

配色 / 间距按输出图逐项目视对齐：色条两端取输出图采样值（#CB0920 /
#1A76B3），中间纯白；格子缝 1.4 pt、月份线 1.8 pt、面板黑边框 1.2 pt。
"""

import datetime as dt

from ggcore.plot import (
    aes,
    annotate,
    geom_rect,
    geom_segment,
    geom_tile,
    ggplot,
    guide_colourbar,
    labs,
    scale_fill_gradientn,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, element_rect, element_text, margin, theme
from ggcore.units import unit
from ggio.frame import to_column_table

#: 输出图 2395 × 1015 px（300 dpi）等比折算，约 12 × 5.09 in。
SIZE = [12.0, 5.085]

#: 数据从 2019-1-1 起连续 730 天。
START = dt.date(2019, 1, 1)

#: 页面 demo 的 `pm25` 列（730 个日值，与 START 逐日对齐）。
VALUES = (
    5.2, 10.4, 10.4, 10.4, 10.4, 113.568, 113.568, 113.568,
    113.568, 113.568, 113.568, 113.568, 113.568, 113.568, 10.4, 15.6,
    10.4, 10.4, 20.8, 10.4, 10.4, 10.4, 10.4, 26.0,
    10.4, 10.4, 10.4, 31.2, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 36.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 36.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 36.4, 10.4, 10.4, 10.4, 41.6, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    41.6, 10.4, 10.4, 10.4, 10.4, 20.8, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 15.6, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 15.6, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 5.2, 10.4, 10.4,
    10.4, 10.4, 113.568, 113.568, 113.568, 113.568, 113.568, 113.568,
    113.568, 113.568, 113.568, 10.4, 15.6, 10.4, 10.4, 20.8,
    10.4, 10.4, 10.4, 10.4, 26.0, 10.4, 10.4, 10.4,
    31.2, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 36.4, 10.4, 10.4, 10.4, 10.4, 10.4, 36.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 36.4, 10.4,
    10.4, 10.4, 41.6, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 41.6, 10.4, 10.4,
    10.4, 10.4, 20.8, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 15.6, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 15.6, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4, 10.4,
    10.4, 10.4, 10.4, 10.4, 10.4, 0.0, 0.0, 0.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    0.0, 0.0,
)

#: 页面用英文缩写标月份 / 星期。
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
#: 自下而上的 7 行（离散轴第一水平在底部）。
WEEKDAYS = ("Saturday", "Friday", "Thursday", "Wednesday", "Tuesday", "Monday", "Sunday")

#: 输出图采样到的连续色阶两端（高值红 → 低值蓝），中间纯白。
COLOURS = ("#1A76B3", "#FFFFFF", "#CB0920")
#: 格子缝颜色（输出图里 #BEBEBE 的灰线）与宽度。
GAP_COLOUR = "#BEBEBE"
GAP_WIDTH = 1.4
#: 月份分隔线（输出图约 5 px 黑线）。
MONTH_LINE_COLOUR = "#000000"
MONTH_LINE_WIDTH = 1.8
#: 色阶范围：按上游输出图色条两端采样（0 在 y≈725、120 在 y≈375 / 384 px），
#: 即数据 0–113.568 两侧各留约 6 个单位，色条七档刻度正好落在 0…120。
VALUE_LIMITS = (-6.0, 122.0)
#: 色条刻度（上游输出图七档）。
VALUE_BREAKS = (0, 20, 40, 60, 80, 100, 120)

#: 两块之间的空隙（单位：格子行高）。输出图里约 120 px ≈ 3.7 行。
BLOCK_GAP = 3.7
#: 2020 块占据 y = 1..7；2019 块在它上面，中间隔 BLOCK_GAP 行。
TOP_BASE = 7 + BLOCK_GAP + 1
#: 年份标签中心距块框顶（单位：行；输出图约 11.4 pt ≈ 0.95 行）。
YEAR_OFFSET = 0.95
#: 图标题中心距 2019 标签中心（单位：行；输出图约 51 pt ≈ 4.35 行）。
TITLE_OFFSET = 4.35
#: y 轴上下的留白：上方容标题，下方贴 2020 块框。
Y_LIMITS = (0.2, 24.7)


def _week_origin(year):
    """包含该年 1 月 1 日的那一周的周日（该年第一列的起点）。"""
    jan1 = dt.date(year, 1, 1)
    return jan1 - dt.timedelta(days=(jan1.weekday() + 1) % 7)


def _day_at(offset):
    """第 offset 个 demo 值对应的日期。

    页面 demo 的 730 行覆盖 2019-01-01 … 2020-12-31，但**没有 2020-02-29**
    （闰年缺测日）：从 2020-03-01 起每条值顺延一天，2/29 在图上留白。
    """
    day = START + dt.timedelta(days=offset)
    if day >= dt.date(2020, 2, 29):
        day += dt.timedelta(days=1)
    return day


def _block(year, base):
    """把该年的每一天折成 (列, 行, 值)：列 0–52，行 base..base+6（周日在顶）。"""
    origin = _week_origin(year)
    xs, ys, values = [], [], []
    for offset, value in enumerate(VALUES):
        day = _day_at(offset)
        if day.year != year:
            continue
        xs.append(float((day - origin).days // 7))
        # 周日 = 0 → 块顶行（base + 6）；周六 = 6 → 块底行 base。
        ys.append(float(base + 6 - (day.weekday() + 1) % 7))
        values.append(value)
    return xs, ys, values


def _month_marks(year):
    """该年每个月的 (列块中心, 起始列)；起始列用于月份分隔线。"""
    origin = _week_origin(year)
    starts = [((dt.date(year, month, 1) - origin).days // 7) for month in range(1, 13)]
    centers = []
    for index, start in enumerate(starts):
        end = starts[index + 1] - 1 if index + 1 < len(starts) else 52
        centers.append((start + end) / 2.0)
    return centers, starts[1:]


def build():
    # 底部是 2020（x 轴标签在它下方），顶部是 2019。
    x20, y20, v20 = _block(2020, 1.0)
    x19, y19, v19 = _block(2019, TOP_BASE)
    table = to_column_table(
        {
            "week": x19 + x20,
            "weekday": y19 + y20,
            "value": v19 + v20,
        }
    )
    centers, boundaries = _month_marks(2020)
    # 月份分隔线：两块内部各一段，块与块之间断开（输出图里空隙是白的）。
    xs_line = [float(value) - 0.5 for value in boundaries]
    segments = to_column_table(
        {
            "x": xs_line + xs_line,
            "xend": xs_line + xs_line,
            "y": [0.5] * len(xs_line) + [TOP_BASE - 0.5] * len(xs_line),
            "yend": [7.5] * len(xs_line) + [TOP_BASE + 6.5] * len(xs_line),
        }
    )
    # 两个块的外框（geom_rect 的描边画在框线上，块间不连通）。
    frames = to_column_table(
        {
            "xmin": [-0.5, -0.5],
            "xmax": [52.5, 52.5],
            "ymin": [0.5, TOP_BASE - 0.5],
            "ymax": [7.5, TOP_BASE + 6.5],
        }
    )
    breaks = [float(base + row) for base in (1.0, TOP_BASE) for row in range(7)]
    labels = list(WEEKDAYS) * 2
    p = (
        ggplot(table, aes(x="week", y="weekday", fill="value"))
        # 缝隙用 tile 描边画：相邻两格的描边各出一半，合起来正好一条灰缝。
        + geom_tile(colour=GAP_COLOUR, linewidth=GAP_WIDTH)
        + geom_segment(
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            data=segments,
            colour=MONTH_LINE_COLOUR,
            linewidth=MONTH_LINE_WIDTH,
            inherit_aes=False,
        )
        # 两块各自一圈 1.2 pt 黑框（上游外框不连通，块间空隙是白的）。
        + geom_rect(
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
            data=frames,
            fill=None,
            colour="#000000",
            linewidth=1.2,
            inherit_aes=False,
        )
        # 每块框外上方居中的年份（上游输出图两块各一个，18 pt ≈ 6.3 mm）。
        + annotate(
            "text", x=26.0, y=TOP_BASE + 6.5 + YEAR_OFFSET, label="2019", size=6.3
        )
        + annotate("text", x=26.0, y=7.5 + YEAR_OFFSET, label="2020", size=6.3)
        # 图标题（上游没有 plot.title 布局，直接用文本放在两块上方居中；20 pt ≈ 7.0 mm）。
        + annotate(
            "text",
            x=26.0,
            y=TOP_BASE + 6.5 + YEAR_OFFSET + TITLE_OFFSET,
            label="Calendar Heat Map of pm25",
            size=7.0,
        )
        + scale_fill_gradientn(
            colours=COLOURS,
            limits=VALUE_LIMITS,
            breaks=VALUE_BREAKS,
            name=None,
            guide=guide_colourbar(
                barwidth=unit(10.4, "pt"),
                barheight=unit(137, "pt"),
                frame_colour=None,
            ),
        )
        + scale_x_continuous(
            breaks=centers,
            labels=MONTHS,
            limits=(-0.5, 52.5),
            expand=(0, 0),
        )
        + scale_y_continuous(
            breaks=breaks,
            labels=labels,
            limits=Y_LIMITS,
            expand=(0, 0),
        )
        + labs(x=None, y=None, fill=None)
        + theme_bw(base_size=11)
        + theme(
            **{
                "panel.grid": element_blank(),
                "panel.border": element_blank(),
                "axis.ticks": element_blank(),
                "axis.text": element_text(size=13.5, colour="#000000"),
                "axis.title": element_blank(),
                "legend.title": element_blank(),
                "legend.text": element_text(size=10),
                "legend.margin": margin(0, 0, 0, 29),
                "plot.margin": margin(27, 6, 38, 2),
            }
        )
    )
    return {"plot": p, "size": SIZE}
