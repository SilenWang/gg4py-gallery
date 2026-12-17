"""图形示例：Base R 绘图参数速查（pch / col / cex / lty / type / lwd 一张图）。

源：https://r-graph-gallery.com/6-graph-parameters-reminder.html
原页标题「Base R graph parameters: a cheatsheet」——它不是一张单一图型的图，
而是 Base R 绘图参数的速查表：一张 `plot(0, 0, xlim=c(0,21), ylim=c(0.5,6.5))`
画布里用底层 `points()` / `lines()` / `text()` 画了六行参数演示，y 轴刻度标注
参数名（自下而上 pch / col / cex / lty / type / lwd）：

- y=1 `pch`：`points(i, 1, pch=i, cex=3)`，i=1..20，20 种符号；
- y=2 `col`：`points(i, 2, col=i, pch=16, cex=3)`，20 个颜色序号；
- y=3 `cex`：`points(i, 3, col="black", pch=16, cex=i*0.25)`，符号大小线性放大；
- y=4 `lty`：i ∈ {1,4,7,10,13,16} 处 `lines` 画 (i,4)-(i+2,4) 的线段，
  `lty=1..6`（solid / dashed / dotted / dotdash / longdash / twodash），`lwd=2`，
  线段旁标序号；
- y=5 `type`：i ∈ {1,6,11,16} 处 x=i..i+3 四点的 `type="p"/"l"/"b"/"o"` 四种
  点线连接方式，`lwd=2`，旁标类型名；
- y=6 `lwd`：同四个位置 `type="l"` 的线，`lwd=1..4`，旁标线宽序号。

改写口径（SIL-1248 seq 184，「非图型（参数速查）」）：原页是 Base R 参数速查、
不是单一图型，这里改写成一张 ggplot2 风格、浏览器可运行的示例图——六行参数演示
的版式与教学点逐项保留，图层换成 ggplot2 惯用几何：`geom_point`（shape / colour /
size 走 identity 标度）、`geom_segment`（linetype identity）、`geom_line`（group
分组 + linewidth identity）、`geom_text`（行内标签）。

参数折算口径：

- `pch=1..20`：内核 `translate_shape()` 数字原样透传，站点渲染器认 R 的 0..25
  符号表，故 shape 直接取 1..20（R pch 与 ggplot2 shape 的个别编号语义略有出入，
  速查表的教学点是「一个编号一种符号」，编号本身即内容）；
- `col=1..20`：R 默认调色板（R3 口径）只有 8 色——black / red / green3 / blue /
  cyan / magenta / yellow / gray，序号超过 8 从头回收；本图按
  `PALETTE[i % 8]` 折成 hex（green3=#00CD00、gray 取 50% 灰 #808080）；
- `cex`：Base R 的字符放大倍数没有 ggplot2 对应物，按 `size = cex × 1.6 mm`
  线性折算（cex=3 → 4.8 mm，cex 行 0.25..5 → 0.4..8 mm），教学点是「大小线性
  变化」；
- `lwd`：相对线宽单位，按 `lwd=n → linewidth=n mm` 近似（lty / type 行的 lwd=2
  对应 linewidth=2）；
- `type="p"/"l"/"b"/"o"`：折成 `geom_point` / `geom_line` 的有无组合——p 只点、
  l 只线、b / o 点线同画（o 的「重叠」在顶点重合时与 b 视觉一致）。

T3 降级（SIL-1248 report §4.1）：不与 Base R 原图做像素对拍（`ci = false`，
expected.svg 是站点渲染器自产基线）；原页 y 轴由 `axis(2, ...)` 手绘，这里用
`scale_y_continuous(breaks=1..6, labels=...)` 等价表达。
"""

from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_colour_identity,
    scale_linetype_identity,
    scale_linewidth_identity,
    scale_shape_identity,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import theme, theme_classic
from ggio.frame import to_column_table

SIZE = [7.5, 6.2]

#: 20 个演示列（原页 `seq(1,20)`）。
X = list(range(1, 21))

#: R3 默认调色板（`palette()` 的 8 色，hex 化）；`col=1..20` 按序号回收。
PALETTE = (
    "#000000",  # 1 black
    "#FF0000",  # 2 red
    "#00CD00",  # 3 green3
    "#0000FF",  # 4 blue
    "#00FFFF",  # 5 cyan
    "#FF00FF",  # 6 magenta
    "#FFFF00",  # 7 yellow
    "#808080",  # 8 gray（50% 灰）
)

#: cex → size（mm）的折算系数：size = cex × 1.6。
MM_PER_CEX = 1.6

#: `lty=1..6` 的六行线段起点（原页 `i %in% seq(1,18,3)`）。
_LTY_STARTS = (1, 4, 7, 10, 13, 16)

#: `type` / `lwd` 行的四个演示位（原页 `i %in% seq(1,20,5)`）。
_TYPE_STARTS = (1, 6, 11, 16)

#: y 轴自下而上的六行参数名。
_ROW_LABELS = ("pch", "col", "cex", "lty", "type", "lwd")


def build():
    # y=1 pch：20 种符号（shape 走 identity 标度，数字原样透传）。
    pch_rows = to_column_table({"x": X, "y": [1] * 20, "shape": list(range(1, 21))})
    # y=2 col：20 个颜色（R3 调色板回收成 hex，colour 走 identity 标度）。
    col_rows = to_column_table(
        {"x": X, "y": [2] * 20, "colour": [PALETTE[i % 8] for i in range(20)]}
    )
    # y=3 cex：符号大小线性放大（size = cex × 1.6 mm，size 走 identity 标度）。
    cex_rows = to_column_table(
        {
            "x": X,
            "y": [3] * 20,
            "size": [round(i * 0.25 * MM_PER_CEX, 2) for i in range(1, 21)],
        }
    )
    # y=4 lty：6 种线型（linetype 走 identity 标度，数字即 R 的 lty 编号）。
    lty_rows = to_column_table(
        {
            "x": list(_LTY_STARTS),
            "xend": [start + 2 for start in _LTY_STARTS],
            "y": [4] * 6,
            "yend": [4] * 6,
            "lty": [1, 2, 3, 4, 5, 6],
        }
    )
    # y=5 type：p / l / b / o 四种点线连接（p 只点、l 只线、b / o 点线同画）。
    type_points: list[dict[str, object]] = []
    type_lines: list[dict[str, object]] = []
    for start, kind in zip(_TYPE_STARTS, ("p", "l", "b", "o"), strict=True):
        xs = list(range(start, start + 4))
        if kind in ("p", "b", "o"):
            type_points += [{"x": x, "y": 5} for x in xs]
        if kind in ("l", "b", "o"):
            type_lines += [{"x": x, "y": 5, "group": kind} for x in xs]
    # y=6 lwd：4 档线宽（linewidth 走 identity 标度，lwd=n → n mm）。
    lwd_lines: list[dict[str, object]] = []
    for num, start in enumerate(_TYPE_STARTS, start=1):
        lwd_lines += [{"x": x, "y": 6, "group": num, "lwd": num} for x in range(start, start + 4)]
    # 行内标签：lty 序号（原页 `text(i+1.1, 4.15, num)`）、type 类型名、lwd 序号。
    labels: list[dict[str, object]] = [
        {"x": start + 1.1, "y": 4.3, "label": str(num)}
        for num, start in enumerate(_LTY_STARTS, start=1)
    ]
    labels += [
        {"x": start + 1.1, "y": 5.3, "label": kind}
        for start, kind in zip(_TYPE_STARTS, ("p", "l", "b", "o"), strict=True)
    ]
    labels += [
        {"x": start + 1.1, "y": 6.3, "label": str(num)}
        for num, start in enumerate(_TYPE_STARTS, start=1)
    ]
    label_rows = to_column_table(
        {"x": [row["x"] for row in labels], "y": [row["y"] for row in labels], "label": [row["label"] for row in labels]}
    )

    figure = (
        ggplot()
        + geom_point(aes(x="x", y="y", shape="shape"), data=pch_rows, colour="black", size=4.8)
        + geom_point(aes(x="x", y="y", colour="colour"), data=col_rows, shape=16, size=4.8)
        + geom_point(aes(x="x", y="y", size="size"), data=cex_rows, shape=16, colour="black")
        + geom_segment(
            aes(x="x", y="y", xend="xend", yend="yend", linetype="lty"),
            data=lty_rows,
            colour="black",
            linewidth=2,
        )
        + geom_point(
            aes(x="x", y="y"),
            data=to_column_table(
                {"x": [row["x"] for row in type_points], "y": [row["y"] for row in type_points]}
            ),
            colour="black",
            size=2.5,
        )
        + geom_line(
            aes(x="x", y="y", group="group"),
            data=to_column_table(
                {"x": [row["x"] for row in type_lines], "y": [row["y"] for row in type_lines], "group": [row["group"] for row in type_lines]}
            ),
            colour="black",
            linewidth=2,
        )
        + geom_line(
            aes(x="x", y="y", group="group", linewidth="lwd"),
            data=to_column_table(
                {
                    "x": [row["x"] for row in lwd_lines],
                    "y": [row["y"] for row in lwd_lines],
                    "group": [row["group"] for row in lwd_lines],
                    "lwd": [row["lwd"] for row in lwd_lines],
                }
            ),
            colour="black",
        )
        + geom_text(aes(x="x", y="y", label="label"), data=label_rows, size=4, colour="black")
        + scale_shape_identity()
        + scale_colour_identity()
        + scale_size_identity()
        + scale_linetype_identity()
        + scale_linewidth_identity()
        + scale_x_continuous(limits=(0, 21))
        + scale_y_continuous(
            limits=(0.5, 6.5),
            breaks=[1, 2, 3, 4, 5, 6],
            labels=list(_ROW_LABELS),
        )
        + labs(x=None, y=None)
        + theme_classic()
        + theme(**{"legend.position": "none"})
    )
    return {"plot": figure, "size": list(SIZE)}