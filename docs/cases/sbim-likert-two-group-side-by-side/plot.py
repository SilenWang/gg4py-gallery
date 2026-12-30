"""SBIM Graph Gallery「Likert plot · 两组并排」复刻（sbim-likert-two-group-side-by-side）。

源页面：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/likert_plot/likert_2groupes_v2.html
（页面名 "Likert plot with two groups"，原图 672px 宽。）

原页把 Group 1 / Group 2 两张独立 Likert 图用 ggpubr::ggarrange 并排（内层
widths=c(0.55, 0.45)），再把 Group 1 的图例抽出来放底部一行；两图共享题序
（页面 get_order）。本例用内核 `wrap_plots(..., guides="collect")` 复刻同一
布局：两个面板各自的同构 fill 图例去重成一条共享的底部图例。

复刻示意数据：固定合成计数（每组每题 250 人），非随机采样，保证重跑一致。
降级口径详见 meta.toml notes。
"""

from ggcore.composition import wrap_plots
from ggcore.geom.likert import likert_axis_labels, likert_offsets
from ggcore.plot import (
    aes,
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
from ggcore.theme import element_blank, theme
from ggio.frame import to_column_table

SIZE = [12.0, 5.0]

#: 11 档响应（0 = 非常不同意 … 10 = 非常同意），图例与配色均按此序。
LEVELS = [str(level) for level in range(11)]

#: RdBu 五锚点（与仓库 gallery-likert-barplot 同系），11 档按位置线性插值。
_RDBU_ANCHORS = ("#B2182B", "#EF8A62", "#D9D9D9", "#67A9CF", "#2166AC")

#: 题目标识 → 题干原文（复刻示意），数据侧按 20 字符折行后作 y 轴标签。
QUESTIONS = {
    "Q1": "I am satisfied with my current work-life balance",
    "Q2": "My workload is manageable most of the time",
    "Q3": "It is easy for me to focus during working hours",
}

#: 每组每题 11 档的合成计数（每组每题 250 人）：题目标识 → LEVELS。
GROUP1_COUNTS = {
    "Q1": (55, 45, 38, 30, 23, 17, 15, 10, 7, 5, 5),
    "Q2": (13, 15, 20, 25, 33, 40, 32, 25, 20, 15, 12),
    "Q3": (5, 5, 8, 10, 15, 18, 22, 30, 37, 45, 55),
}
GROUP2_COUNTS = {
    "Q1": (15, 18, 20, 25, 28, 30, 30, 27, 25, 20, 12),
    "Q2": (53, 40, 33, 28, 20, 20, 17, 12, 10, 10, 7),
    "Q3": (13, 15, 18, 20, 23, 25, 27, 30, 30, 27, 22),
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
ITEM_LABELS = {item_id: _str_wrap(text) for item_id, text in QUESTIONS.items()}


def _get_order(counts_by_item: dict[str, tuple[int, ...]]) -> list[str]:
    """移植原页 v2 的 get_order：按 Group 1 正向档（第 6–10 档）占比和升序排题目。

    原页 `likert_obj$results[, c(1, (round(n_rep/2)+2):(n_rep+1))]` 取正向档
    占比，`order(...)` 升序；11 档时正向档即第 6–10 档（索引 6–10，中间档
    索引 5 为 0 点）。两面板共用这一题序，保证并排可比。
    """
    mass = {item_id: float(sum(counts[6:])) for item_id, counts in counts_by_item.items()}
    return sorted(mass, key=mass.get)


#: 共享题序（Group 1 正向档占比和升序 → Q1, Q2, Q3）。
ITEM_ORDER = _get_order(GROUP1_COUNTS)


def _percentages(counts: tuple[int, ...]) -> list[float]:
    total = float(sum(counts))
    return [count / total * 100.0 for count in counts]


def _likert_rows(counts_by_item: dict[str, tuple[int, ...]]) -> dict[str, list]:
    rows: dict[str, list] = {"item": [], "n": [], "level": [], "order": []}
    for item_id in ITEM_ORDER:
        item = ITEM_LABELS[item_id]
        for level, share in zip(LEVELS, _percentages(counts_by_item[item_id]), strict=True):
            rows["item"].append(item)
            rows["n"].append(share)
            rows["level"].append(level)
            rows["order"].append(float(int(level)))
    return rows


def _label_rows(counts_by_item: dict[str, tuple[int, ...]]) -> dict[str, list]:
    """条内百分比文字：位置 = 各段中点（likert_offsets），占比取整、低于阈值不标。"""
    rows: dict[str, list] = {"x": [], "y": [], "label": []}
    for item_id in ITEM_ORDER:
        item = ITEM_LABELS[item_id]
        shares = _percentages(counts_by_item[item_id])
        xmin, xmax = likert_offsets(shares)
        for low, high, share in zip(xmin, xmax, shares, strict=True):
            if share < MIN_LABEL_PCT:
                continue
            rows["x"].append((float(low) + float(high)) / 2.0)
            rows["y"].append(item)
            rows["label"].append(f"{share:.0f}%")
    return rows


def _panel(counts_by_item: dict[str, tuple[int, ...]], *, title: str, show_item_labels: bool):
    # 共享题序：y 轴 limits 首元素在底部 → 反转后 Q1 在顶。
    y_limits = [ITEM_LABELS[item_id] for item_id in reversed(ITEM_ORDER)]
    p = (
        ggplot(to_column_table(_likert_rows(counts_by_item)), aes(x="n", y="item", fill="level", order="order"))
        + geom_likert(width=0.82, colour="white", linewidth=0.3)
        + geom_text(
            data=to_column_table(_label_rows(counts_by_item)),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=TEXT_SIZE,
            colour="black",
        )
        + scale_fill_manual(values=LEVEL_COLOURS, name=None)
        + scale_y_discrete(limits=y_limits)
        + scale_x_continuous(
            limits=(-90, 90),
            breaks=[-80, -40, 0, 40, 80],
            expand=(0, 0),
            labels=likert_axis_labels,
        )
        + labs(title=title, x=None, y=None)
        + theme_minimal()
        + theme(**{"legend.position": "bottom"})
        + guides(fill=guide_legend(ncol=11))
    )
    if not show_item_labels:
        # 原页 v2 的 group2 面板：axis.text.y = element_blank()（题干只标一次）。
        p = p + theme(**{"axis.text.y": element_blank()})
    return p


def build(metrics=None):
    figure = wrap_plots(
        _panel(GROUP1_COUNTS, title="Group 1", show_item_labels=True),
        _panel(GROUP2_COUNTS, title="Group 2", show_item_labels=False),
        widths=(0.55, 0.45),
        guides="collect",
    )
    # 收集上来的共享图例按顶层 legend.position 摆放（默认 right，这里对齐原页底部）。
    figure = figure + theme(**{"legend.position": "bottom"})
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }