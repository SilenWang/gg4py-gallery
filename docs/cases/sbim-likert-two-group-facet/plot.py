"""SBIM Graph Gallery「Likert plot · 两组分面」复刻（sbim-likert-two-group-facet）。

源页面：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/likert_plot/likert_2groupes_v1.html
（页面名 "Likert plot with two groups"，原图 672px 宽。）

同一 Likert 图按 group（Group 1 / Group 2）`facet_wrap` 分面为两个 strip 面板，
共享题序；条内百分比标注、底部 11 栏图例、strip 无背景。

复刻示意数据：固定合成计数（每组每题 250 人），非随机采样，保证重跑一致。
降级口径详见 meta.toml notes。
"""

from ggcore.geom.likert import likert_axis_labels, likert_offsets
from ggcore.plot import (
    aes,
    facet_wrap,
    geom_likert,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_discrete,
    theme_minimal,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [11.0, 5.0]

#: 11 档响应（0 = 非常不同意 … 10 = 非常同意），图例与配色均按此序。
LEVELS = [str(level) for level in range(11)]

#: RdBu 五锚点（与仓库 gallery-likert-barplot 同系），11 档按位置线性插值。
_RDBU_ANCHORS = ("#B2182B", "#EF8A62", "#D9D9D9", "#67A9CF", "#2166AC")

#: 题干原文（复刻示意），数据侧按 20 字符折行后作 y 轴标签。
QUESTIONS = (
    "I am satisfied with my current work-life balance",
    "My workload is manageable most of the time",
    "It is easy for me to focus during working hours",
)

#: 两组名（strip 标签）。
GROUPS = ("Group 1", "Group 2")

#: 每组每题 11 档的合成计数（每组每题 250 人）：GROUPS → QUESTIONS → LEVELS。
GROUP_COUNTS = {
    "Group 1": (
        (55, 45, 38, 30, 23, 17, 15, 10, 7, 5, 5),
        (13, 15, 20, 25, 33, 40, 32, 25, 20, 15, 12),
        (5, 5, 8, 10, 15, 18, 22, 30, 37, 45, 55),
    ),
    "Group 2": (
        (15, 18, 20, 25, 28, 30, 30, 27, 25, 20, 12),
        (53, 40, 33, 28, 20, 20, 17, 12, 10, 10, 7),
        (13, 15, 18, 20, 23, 25, 27, 30, 30, 27, 22),
    ),
}

#: 条内百分比文字的最小占比阈值（%）：低于它的窄段不标，避免文字重叠。
MIN_LABEL_PCT = 5.0
#: 条内文字大小（mm，geom_text 口径；原图 text.size = 3，此处收窄防重叠）。
TEXT_SIZE = 1.7


def _str_wrap(text: str, width: int = 20) -> str:
    """按空白字符把题干折成至多 width 列的多行文本（数据侧插换行）。"""
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = word if not line else f"{line} {word}"
        if len(candidate) <= width:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return "\n".join(lines)


def _hex_to_rgb(colour: str) -> tuple[int, int, int]:
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _lerp(low: tuple[int, int, int], high: tuple[int, int, int], t: float) -> str:
    rgb = [round(a + (b - a) * t) for a, b in zip(low, high)]
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _build_level_colours() -> dict[str, str]:
    """11 档颜色：RdBu 五锚点（位置 0/2.5/5/7.5/10）间线性插值，中间档 = #D9D9D9。"""
    anchors = [_hex_to_rgb(anchor) for anchor in _RDBU_ANCHORS]
    colours: dict[str, str] = {}
    for level in range(11):
        position = level / 2.5
        index = min(int(position), len(anchors) - 2)
        colours[str(level)] = _lerp(anchors[index], anchors[index + 1], position - index)
    return colours


LEVEL_COLOURS = _build_level_colours()
ITEM_LABELS = [_str_wrap(question) for question in QUESTIONS]


def _percentages(counts: tuple[int, ...]) -> list[float]:
    total = float(sum(counts))
    return [count / total * 100.0 for count in counts]


def _likert_rows() -> dict[str, list]:
    rows: dict[str, list] = {"item": [], "n": [], "level": [], "order": [], "group": []}
    for group, counts_by_item in GROUP_COUNTS.items():
        for item, counts in zip(ITEM_LABELS, counts_by_item, strict=True):
            for level, share in zip(LEVELS, _percentages(counts), strict=True):
                rows["item"].append(item)
                rows["n"].append(share)
                rows["level"].append(level)
                rows["order"].append(float(int(level)))
                rows["group"].append(group)
    return rows


def _label_rows() -> dict[str, list]:
    """条内百分比文字：位置 = 各段中点（likert_offsets），占比取整、低于阈值不标。"""
    rows: dict[str, list] = {"x": [], "y": [], "label": [], "group": []}
    for group, counts_by_item in GROUP_COUNTS.items():
        for item, counts in zip(ITEM_LABELS, counts_by_item, strict=True):
            shares = _percentages(counts)
            xmin, xmax = likert_offsets(shares)
            for low, high, share in zip(xmin, xmax, shares, strict=True):
                if share < MIN_LABEL_PCT:
                    continue
                rows["x"].append((float(low) + float(high)) / 2.0)
                rows["y"].append(item)
                rows["label"].append(f"{share:.0f}%")
                rows["group"].append(group)
    return rows


def build():
    p = (
        ggplot(to_column_table(_likert_rows()), aes(x="n", y="item", fill="level", order="order"))
        + geom_likert(width=0.82, colour="white", linewidth=0.3)
        + geom_text(
            data=to_column_table(_label_rows()),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=TEXT_SIZE,
            colour="black",
        )
        + scale_fill_manual(values=LEVEL_COLOURS, name=None)
        + scale_y_discrete(limits=list(reversed(ITEM_LABELS)))
        + scale_x_continuous(
            limits=(-90, 90),
            breaks=[-80, -40, 0, 40, 80],
            expand=(0, 0),
            labels=likert_axis_labels,
        )
        + facet_wrap("group")
        + labs(title="Percentage of response to questions", x=None, y=None)
        + theme_minimal()
        + theme(**{"legend.position": "bottom"})
        + guides(fill=guide_legend(ncol=11))
    )
    return {"plot": p, "size": SIZE}