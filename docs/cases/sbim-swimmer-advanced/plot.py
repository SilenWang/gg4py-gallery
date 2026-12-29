"""图形示例：进阶 swimmer plot（SBIM Graph Gallery 复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/swimmer_plot/swimmer_advanced.html

原页用 swimplot 包画进阶 swimmer plot：分段治疗条（fill=TYPCURE 七类，Brewer
Set3，black 描边、alpha=0.75），叠三层点——复发/死亡（× 形点，colour 映射
event）、疗效评价（shape 映射 LAMREP）、其他事件（单色点），图例用
``guide_legend(order=)`` 排序，最后补一条红色参考线（``geom_hline(yintercept=2)``，
coord_flip 后即时间轴 2 处的竖线）。

口径（SIL-1433）：

- 内核无 coord_flip；时间取 x、患者编号取 y。分段条用 ``geom_rect`` 按段内
  xmin/xmax 直接画（首段从 0 起、段间连续，与原页 NA 补段后的净渲染一致），
  点层用 ``geom_point``；排序（swimplot 默认 id_order：按各患者最大时间升序，
  配图像素核对最长条在顶部）与条宽（width=0.8 → ymin=y−0.4、ymax=y+0.4）在
  数据侧算好。
- 多套颜色标度走内核 ``new_scale_colour()``：第 1 代 colour（复发/死亡，
  ``scale_colour_manual`` 按名称映射 Death=#4d4d4d、Relapse=#E41A1C）之后开新
  一套，第 2 代 colour（其他事件，单色 #1D4ED8）；两代各一个图例，互不合并。
- 图例排序按原页 ``guides(order=)``：fill「Type of cure」order=1、shape
  「Response」order=2、第 1 代 colour「Event」order=3（``override_aes`` shape=4，
  图例键与点同形），第 2 代「Other」不设 order——内核把未设 order 的图例归到
  最后，与配图「Other 在末位」一致。
- 已按原页配图核对：患者编号轴整体隐藏，时间轴保留刻度与标题；红色参考线在原
  图是 coord_flip 后的竖线，本例直接 ``geom_vline(xintercept=2, colour="red")``
  作为最后一层。
- 原 R 的 ``scale_color_manual(values="#1D4ED8")`` 是单字符串；内核 manual 标度
  按字符串迭代会拆成字符，本例改用等价的单键字典。原 R 的 Response 形状表有 7
  个值（真实数据 7 个 LAMREP 水平），示意数据只有 6 个水平，按名称字典映射，
  避免传多余值。

数据为复刻示意数据（非原页数据）：12 名患者的分段治疗、复发/死亡、疗效评价、
其他事件时间均按原页数据形态合成并内联；其中 ID3 的治疗段、ID3/ID4 的疗效评价
时间、ID6/ID10 的复发/死亡时间取自原页公布数值，其余为合成值。
"""

from ggcore.plot import (
    aes,
    geom_point,
    geom_rect,
    geom_vline,
    ggplot,
    guide_legend,
    labs,
    new_scale_colour,
    scale_colour_manual,
    scale_fill_manual,
    scale_shape_manual,
    theme_bw,
)
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

#: 复刻示意数据：12 名患者的分段治疗 [(TYPCURE, 段结束时间), ...]，首段从 0 起、
#: 段间连续。ID3 取自原页公布数值，其余为合成值。
TREATMENT: dict[int, list[tuple[str, float]]] = {
    1: [("induction", 1.2), ("consolidation", 2.4), ("maintenance", 8.5)],
    2: [("HMA cure", 3.2), ("no treatment", 4.0), ("catch-up", 6.5)],
    3: [
        ("no treatment", 0.0985626),
        ("induction", 1.0184805),
        ("no treatment", 1.8726899),
        ("consolidation", 2.9568789),
    ],
    4: [("induction", 0.9), ("consolidation", 2.1)],
    5: [("allograft", 1.5), ("maintenance", 10.3)],
    6: [("HMA cure", 2.8), ("catch-up", 4.6), ("no treatment", 5.4), ("induction", 6.9)],
    7: [
        ("induction", 1.1),
        ("consolidation", 2.3),
        ("allograft", 3.9),
        ("maintenance", 12.6),
    ],
    8: [("catch-up", 2.2), ("no treatment", 3.0)],
    9: [("HMA cure", 4.1), ("maintenance", 13.8)],
    10: [
        ("induction", 0.8),
        ("consolidation", 1.9),
        ("catch-up", 3.4),
        ("allograft", 5.2),
        ("maintenance", 11.5),
    ],
    11: [("no treatment", 0.5), ("induction", 1.7), ("consolidation", 2.9)],
    12: [("allograft", 1.3), ("maintenance", 9.7), ("catch-up", 12.1)],
}

#: 复发/死亡点：(患者, 事件, 时间)。ID6/ID10 取自原页公布数值，其余为合成值。
EVENTS: tuple[tuple[int, str, float], ...] = (
    (2, "Relapse", 5.8),
    (4, "Death", 14.2),
    (5, "Relapse", 9.1),
    (5, "Death", 11.7),
    (6, "Death", 12.911704),
    (8, "Relapse", 2.9),
    (10, "Relapse", 7.359343),
    (10, "Relapse", 9.889117),
    (10, "Death", 10.809035),
    (12, "Death", 13.5),
)

#: 其他事件点：(患者, 时间)；事件名固定 "Other event to represent"。
#: ID6/ID10 取自原页公布数值，其余为合成值。
OTHER_EVENTS: tuple[tuple[int, float], ...] = (
    (2, 5.3),
    (4, 13.7),
    (5, 8.6),
    (5, 11.2),
    (6, 12.411704),
    (8, 2.4),
    (10, 6.859343),
    (10, 9.389117),
    (10, 10.309035),
    (12, 13.0),
)

#: 疗效评价点：(患者, LAMREP, 时间)。ID3/ID4 取自原页公布数值，其余为合成值。
EVALUATION: tuple[tuple[int, str, float], ...] = (
    (1, "CR", 2.5),
    (1, "CR", 6.0),
    (2, "SD", 3.5),
    (3, "CR", 1.839836),
    (3, "CR", 3.154004),
    (4, "CR", 0.788501),
    (4, "CR", 1.412731),
    (5, "PR", 5.6),
    (7, "MLFS", 4.2),
    (8, "PD", 2.6),
    (9, "CRi", 4.5),
    (9, "CR", 11.2),
    (11, "PR", 3.2),
)

#: Brewer Set3 七类（原页 brewer.pal(12,'Set3') 的命名映射；"no treatment" 用白色。
#: 原页数据另有 NA 灰段，示意数据无 NA，不画）。
TREATMENT_COLOURS = {
    "HMA cure": "#ffffb3",
    "allograft": "#b3de69",
    "catch-up": "#80b1d3",
    "consolidation": "#bebada",
    "induction": "#8dd3c7",
    "maintenance": "#fccde5",
    "no treatment": "white",
}

#: 疗效评价形状：原 R values=c(16,17,15,3,7,8,1) 按字母序对 7 个水平；示意数据
#: 6 个水平按名称映射（同前缀对应），避免传多余值。
RESPONSE_SHAPES = {"CR": 16, "CRi": 17, "MLFS": 15, "PD": 3, "PR": 7, "SD": 8}

#: 第 1 代 colour（复发/死亡）与第 2 代 colour（其他事件，单色）的按名称映射。
EVENT_COLOURS = {"Death": "#4d4d4d", "Relapse": "#E41A1C"}
OTHER_COLOURS = {"Other event to represent": "#1D4ED8"}

#: 条宽 0.8（原 R width=0.8）：ymin = y - 0.4，ymax = y + 0.4。
BAR_HALF_WIDTH = 0.4

SIZE = [9, 6]


def build():
    # swimplot 默认 id_order：按各患者最大治疗时间升序排 y 轴（最长条在顶部）。
    # 排序只看治疗段，事件点（可超出条尾）不参与。
    rank = {
        patient: index + 1
        for index, patient in enumerate(
            sorted(TREATMENT, key=lambda p: max(end for _, end in TREATMENT[p]))
        )
    }
    rows = []
    for patient in sorted(TREATMENT):
        start = 0.0
        for cure, end in TREATMENT[patient]:
            rows.append((rank[patient], start, end, cure))
            start = end
    bars = to_column_table(
        {
            "y": [r[0] for r in rows],
            "xmin": [r[1] for r in rows],
            "xmax": [r[2] for r in rows],
            "ymin": [r[0] - BAR_HALF_WIDTH for r in rows],
            "ymax": [r[0] + BAR_HALF_WIDTH for r in rows],
            "cure": [r[3] for r in rows],
        }
    )
    events = to_column_table(
        {
            "y": [rank[p] for p, _, _ in EVENTS],
            "time": [t for _, _, t in EVENTS],
            "event": [e for _, e, _ in EVENTS],
        }
    )
    others = to_column_table(
        {
            "y": [rank[p] for p, _ in OTHER_EVENTS],
            "time": [t for _, t in OTHER_EVENTS],
            "event": ["Other event to represent"] * len(OTHER_EVENTS),
        }
    )
    responses = to_column_table(
        {
            "y": [rank[p] for p, _, _ in EVALUATION],
            "time": [t for _, _, t in EVALUATION],
            "response": [r for _, r, _ in EVALUATION],
        }
    )
    plot = (
        ggplot(bars)
        + geom_rect(
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="cure"),
            colour="black",
            linewidth=0.5,
            alpha=0.75,
        )
        + geom_point(
            aes(x="time", y="y", colour="event"),
            data=events,
            shape=4,
            size=2,
            stroke=1.1,
            fill="white",
        )
        + geom_point(
            aes(x="time", y="y", shape="response"),
            data=responses,
            size=1.5,
            fill="white",
        )
        + scale_fill_manual(
            values=TREATMENT_COLOURS,
            guide=guide_legend(title="Type of cure", order=1),
        )
        + scale_colour_manual(
            values=EVENT_COLOURS,
            guide=guide_legend(title="Event", order=3, override_aes={"shape": 4}),
        )
        + scale_shape_manual(
            values=RESPONSE_SHAPES,
            guide=guide_legend(title="Response", order=2),
        )
        + new_scale_colour()
        + geom_point(
            aes(x="time", y="y", colour="event"),
            data=others,
            size=1.5,
            fill="white",
        )
        + scale_colour_manual(
            values=OTHER_COLOURS,
            guide=guide_legend(title="Other"),
        )
        + geom_vline(xintercept=2, colour="red")
        + labs(x="Time from diagnosis (months)")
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