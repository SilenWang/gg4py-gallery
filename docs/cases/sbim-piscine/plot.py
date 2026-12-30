"""图形示例：剂量递增 Piscine plot（SBIM Graph Gallery 复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/4_dose_finding/piscine_plot/piscine_plot.html

原页用 base R（plot/axis/text/abline/mtext/segments/points + lubridate 日期分箱）画
「老式基 R 画布的分池图」：按 Assigned dose level 2–5 分 4 个水平带（带间浅灰虚线），
每带内最多 4 个错开槽位；每名患者一条 入组→末次评估 的水平线（颜色=剂量、线型=可评估），
DLT 处叉号，起点标文字；自定义月份/年份 x 轴（13 个 3 个月 breaks）与带标签 y 轴。

口径（SIL-1443，按 issue 降级口径把 base R 图元改写为 ggplot2 geoms）：

- 数据侧算每患者的剂量带与带内槽位（y 值），不再照搬原 R 的全局时间聚类堆叠——原 R 的
  ``y2`` 槽位循环本身退化（``i=4``/``i=5`` 同偏移、增量分支从不触发），故按 issue 契约的
  「每带最多 4 个错开槽位」布局：带内按入组时间排序，入组间隔 > ``round(全距×0.045)``=49 天
  即重置槽位计数（到第 4 槽回卷到第 1 槽），保证同槽位线段互不重叠。
- ``plot``/``segments``/``points`` 改写为 ``geom_segment``（水平线）+ ``geom_point``（DLT 叉号）
  + ``geom_text``（起点剂量文字）+ ``geom_hline``（带间虚线）；日期用 ``datetime`` 转
  day-offset ordinal 入 x 轴，``scale_x_continuous`` 自定义 13 个月份/年份 breaks/labels。
- 坐标范围用 ``coord_cartesian`` 锁定而非 ``scale_*_continuous(limits=…)``：scale limits 会把
  越界值映射成 NA 而整条丢线（如 23 号患者末次评估 2017-11-07 略过右界 2017-11-01），
  coord_cartesian 只裁剪不丢数据。
- gg4py ``geom_segment`` 每个 segmentsGrob 节点只取首行 ``lty``（内核已知限制，见
  gg4py ``docs/notes/geom.md`` §5「一条线内部变化的 linetype」），单图层内混合线型会
  全部画成首行线型。故按可评估状态拆成 Complete（solid）/ Pending（dotted）两个
  ``geom_segment`` 图层，线型才逐层正确；槽位 ``y`` 仍在全体患者上算好后拆分，布局不变。
- 原图例仅 DLT/Pending/Complete 三项、无剂量色例；本例 ``colour``=剂量 仅作视觉强化
  （剂量已由 y 带标签 + 起点文字明确），故 ``guides(colour="none")`` 隐藏色例，保留
  shape(DLT) 与 linetype(可评估) 图例并用 ``guides(order=…)`` 让 DLT 在前。
- 原图起点标患者编号；按 issue 契约改标剂量文字（2–5）。

数据为复刻示意数据（非原页数据）：按原页 24 名患者的（入组/末次评估日期、剂量、可评估、
DLT）形态合成并内联；未使用内置数据集。
"""

from datetime import date

from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_hline,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_colour_manual,
    scale_linetype_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 复刻示意数据：(患者编号, 入组日期, 末次评估日期, 剂量, 可评估, DLT)。
#: 按入组时间升序排列（原 R 以 Therapy_Start_Date 排序后重编号 1..24）。
PATIENTS: tuple[tuple[int, str, str, int, int, int], ...] = (
    (1, "2014-11-05", "2014-12-29", 2, 1, 0),
    (2, "2014-11-24", "2015-01-19", 2, 1, 0),
    (3, "2014-12-17", "2015-02-10", 3, 1, 0),
    (4, "2015-01-21", "2015-03-10", 4, 1, 0),
    (5, "2015-03-08", "2015-04-19", 4, 1, 0),
    (6, "2015-04-12", "2015-06-10", 4, 1, 0),
    (7, "2015-05-03", "2015-05-24", 5, 1, 1),
    (8, "2015-08-08", "2015-10-03", 4, 1, 0),
    (9, "2015-08-24", "2015-09-14", 4, 1, 0),
    (10, "2016-01-12", "2016-03-08", 4, 1, 0),
    (11, "2016-02-02", "2016-02-21", 4, 1, 1),
    (12, "2016-02-22", "2016-04-12", 3, 1, 1),
    (13, "2016-03-09", "2016-03-23", 4, 1, 0),
    (14, "2016-03-28", "2016-05-23", 4, 1, 0),
    (15, "2016-06-06", "2016-07-21", 3, 1, 0),
    (16, "2016-07-10", "2016-07-25", 3, 1, 1),
    (17, "2016-10-10", "2016-10-24", 3, 1, 0),
    (18, "2017-03-27", "2017-05-24", 3, 1, 0),
    (19, "2017-04-26", "2017-06-07", 3, 1, 1),
    (20, "2017-07-11", "2017-07-25", 3, 1, 1),
    (21, "2017-07-27", "2017-07-27", 3, 1, 0),
    (22, "2017-08-15", "2017-09-25", 3, 1, 1),
    (23, "2017-09-10", "2017-11-07", 3, 0, 0),
    (24, "2017-09-27", "2017-10-24", 3, 1, 1),
)

#: 剂量 → 线色（仅视觉强化；色例隐藏，剂量由 y 带标签 + 起点文字明确）。
DOSE_COLOURS = {
    "2": "#4daf4a",
    "3": "#377eb8",
    "4": "#984ea3",
    "5": "#e41a1c",
}

#: 可评估 → 线型（原图例 Pending=dotted / Complete=solid）。
EVAL_LTY = {"Complete": "solid", "Pending": "dotted"}

#: 原 R ``coord=seq(0.5, 5.2, 1.175)``：4 个剂量带的上下界。
BAND_EDGES = (0.5, 1.675, 2.85, 4.025, 5.2)

#: 带内 4 个错开槽位的留白：槽位 = seq(lo+pad, hi-pad, length.out=4)。
SLOT_PAD = 0.15

#: 起点剂量文字相对线位的上移量（原 R ``ygap/12`` ≈ 0.098）。
TEXT_LIFT = 0.10

#: x 轴 13 个 3 个月 breaks（2014-11 … 2017-11）与对应月份/年份标签。
X_BREAK_DATES = (
    date(2014, 11, 1),
    date(2015, 2, 1),
    date(2015, 5, 1),
    date(2015, 8, 1),
    date(2015, 11, 1),
    date(2016, 2, 1),
    date(2016, 5, 1),
    date(2016, 8, 1),
    date(2016, 11, 1),
    date(2017, 2, 1),
    date(2017, 5, 1),
    date(2017, 8, 1),
    date(2017, 11, 1),
)
X_BREAK_LABELS = (
    "Nov\n2014",
    "Feb\n2015",
    "May\n2015",
    "Aug\n2015",
    "Nov\n2015",
    "Feb\n2016",
    "May\n2016",
    "Aug\n2016",
    "Nov\n2016",
    "Feb\n2017",
    "May\n2017",
    "Aug\n2017",
    "Nov\n2017",
)

SIZE = [9, 6]


def _band_slots(dose: int) -> list[float]:
    """一个剂量带内 4 个错开槽位的 y 值：``seq(lo+pad, hi-pad, length.out=4)``。"""
    lo = BAND_EDGES[dose - 2]
    hi = BAND_EDGES[dose - 1]
    first = lo + SLOT_PAD
    step = (hi - SLOT_PAD - first) / 3
    return [first + index * step for index in range(4)]


def build():
    rows = []
    for _pid, start, end, dose, evaluable, dlt in PATIENTS:
        rows.append(
            {
                "start": date.fromisoformat(start).toordinal(),
                "end": date.fromisoformat(end).toordinal(),
                "dose": str(dose),
                "eval_label": "Complete" if evaluable else "Pending",
                "dlt": dlt,
            }
        )
    rows.sort(key=lambda row: row["start"])

    # 槽位重置阈值：round(全距 × 0.045)，与原 R 时间聚类口径一致。
    span = max(row["end"] for row in rows) - min(row["start"] for row in rows)
    gap_threshold = round(span * 0.045)

    # 每带内按入组时间排序，入组间隔 > 阈值即重置槽位计数（到第 4 槽回卷到第 1 槽）。
    for dose in (2, 3, 4, 5):
        band = [row for row in rows if row["dose"] == str(dose)]
        slots = _band_slots(dose)
        count = 1
        for index, row in enumerate(band):
            if index > 0 and row["start"] - band[index - 1]["start"] > gap_threshold:
                count = 1
            row["y"] = slots[count - 1]
            count = 1 if count >= 4 else count + 1

    table = to_column_table(
        {
            "start": [row["start"] for row in rows],
            "end": [row["end"] for row in rows],
            "y": [row["y"] for row in rows],
            "dose": [row["dose"] for row in rows],
            "eval_label": [row["eval_label"] for row in rows],
            "text_y": [row["y"] + TEXT_LIFT for row in rows],
        }
    )

    # gg4py 的 geom_segment 每个 segmentsGrob 节点只取首行的 lty（内核已知限制，单图层
    # 内混合线型会全部画成首行线型），故按可评估状态拆成两个 geom_segment 图层：
    # Complete（solid）与 Pending（dotted）各成一节点，线型才能逐层正确。槽位 y 已在
    # 全体患者上算好，这里只按 eval_label 过滤、不改布局。
    def _segment_table(segment_rows):
        return to_column_table(
            {
                "start": [row["start"] for row in segment_rows],
                "end": [row["end"] for row in segment_rows],
                "y": [row["y"] for row in segment_rows],
                "dose": [row["dose"] for row in segment_rows],
                "eval_label": [row["eval_label"] for row in segment_rows],
            }
        )

    complete_table = _segment_table(
        [row for row in rows if row["eval_label"] == "Complete"]
    )
    pending_table = _segment_table(
        [row for row in rows if row["eval_label"] == "Pending"]
    )
    dlt_rows = [row for row in rows if row["dlt"]]
    dlt_table = to_column_table(
        {
            "end": [row["end"] for row in dlt_rows],
            "y": [row["y"] for row in dlt_rows],
            "dlt_label": ["DLT"] * len(dlt_rows),
        }
    )

    plot = (
        ggplot(table)
        + geom_hline(
            yintercept=BAND_EDGES[1],
            linetype="dashed",
            linewidth=0.8,
            colour="#bdbdbd",
            show_legend=False,
        )
        + geom_hline(
            yintercept=BAND_EDGES[2],
            linetype="dashed",
            linewidth=0.8,
            colour="#bdbdbd",
            show_legend=False,
        )
        + geom_hline(
            yintercept=BAND_EDGES[3],
            linetype="dashed",
            linewidth=0.8,
            colour="#bdbdbd",
            show_legend=False,
        )
        + geom_segment(
            aes(
                x="start",
                y="y",
                xend="end",
                yend="y",
                colour="dose",
                linetype="eval_label",
            ),
            data=complete_table,
            linewidth=1.4,
        )
        + geom_segment(
            aes(
                x="start",
                y="y",
                xend="end",
                yend="y",
                colour="dose",
                linetype="eval_label",
            ),
            data=pending_table,
            linewidth=1.4,
        )
        + geom_point(
            aes(x="end", y="y", shape="dlt_label"),
            data=dlt_table,
            size=3.5,
            colour="black",
        )
        + geom_text(
            aes(x="start", y="text_y", label="dose"),
            size=3.4,
            colour="black",
        )
        + scale_colour_manual(values=DOSE_COLOURS)
        + scale_linetype_manual(values=EVAL_LTY, name="Evaluable")
        + scale_shape_manual(values={"DLT": 4}, name="")
        + scale_x_continuous(
            breaks=[day.toordinal() for day in X_BREAK_DATES],
            labels=X_BREAK_LABELS,
        )
        + scale_y_continuous(
            breaks=[
                (BAND_EDGES[index] + BAND_EDGES[index + 1]) / 2 for index in range(4)
            ],
            labels=[f"Dose Level\n{dose}" for dose in (2, 3, 4, 5)],
        )
        + coord_cartesian(
            xlim=(X_BREAK_DATES[0].toordinal(), X_BREAK_DATES[-1].toordinal()),
            ylim=(BAND_EDGES[0], BAND_EDGES[-1]),
        )
        + labs(x="Treatment initiation to DLT evaluation", y="Assigned dose level")
        + guides(
            colour="none",
            shape=guide_legend(order=1),
            linetype=guide_legend(order=2),
        )
        + theme_bw()
        + theme(
            **{
                "panel.grid.major": element_blank(),
                "panel.grid.minor": element_blank(),
            }
        )
    )
    return {"plot": plot, "size": SIZE}