"""图形示例：corrgram 风格相关矩阵图（R Graph Gallery #115 复刻）。

源：https://r-graph-gallery.com/115-study-correlations-with-a-correlogram.html
（R Graph Gallery #115「Correlogram with the corrgram library」，第一个示例）

原页 R（corrgram 包，mtcars + PCA 排序）：

    library(corrgram)
    corrgram(mtcars, order = TRUE, lower.panel = panel.shade,
             upper.panel = panel.pie, text.panel = panel.txt,
             main = "Car Milage Data in PC2/PC1 Order")

复刻口径（数据侧预计算，SIL-1196 判定「缺统计节点但数据侧可预计算」：内核不需
新能力；SIL-1248 证据 spotcheck_29.py 代表行 159 实跑通过、0.1.2 注册表对 0.1.1
无删除）：

- 相关矩阵与 PCA 排序全部 numpy 预算：`order = TRUE` 的角序按 corrgram 源码
  （Friendly 2002 eqn 1）——相关矩阵特征分解取前两个主成分向量，
  `alpha = atan(e2/e1)`（e1 ≤ 0 时加 π），按 alpha 升序排变量；
- 下三角 `panel.shade`：`geom_rect` 实心上色，色板是 corrgram 默认的
  `colorRampPalette(c("red","salmon","white","royalblue","navy"))` 折成 14 档
  （Python 按 RGB 线性插值复算），分箱按 `cut(-1..1)` 的 14 箱口径，
  `scale_fill_identity()` 直通颜色；格子描边 lightgray（corrgram 的
  `box(col='lightgray')`）；
- 对角 `panel.txt`：`geom_text` 变量名居中；
- 上三角 `panel.pie`：60 段圆 outline（`geom_polygon(fill=None)`，gray40）+
  扇形 polygon——起始角 π/2、张角 2π·r（带符号；corrgram 源码
  `seq(pi/2, pi/2 - 2π·corr, length.out = round(60|r|))`），|r| < 1/120 时
  不画扇形（与 corrgram 的 `numseg > 0` 判断一致），扇形填色同 14 档色板；
- 数据是 6 个变量的合成 mtcars 式数据（固定种子 1219，与姊妹 case
  `gallery-correlogram-pairs` 同一生成器），不读外部文件。

T3 口径：`panel.shade` 的白色斜纹填充（`density = 5`、`angle = 45/135`）不绘制，
保留实心色区分（红负蓝正的色相已承载符号信息）；原页 mtcars 的 11 个变量与
PCA 角序的像素级结果无跨语言等价，用 6 个合成变量与数据侧排序；圆/扇形按
corrgram 源码的 60 段折线离散。
"""

import math

import numpy as np

from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_rect,
    geom_text,
    ggplot,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [6.4, 6.4]

#: 6 个变量（与姊妹 case gallery-correlogram-pairs 同一组，顺序是排好的列序）。
FEATURES = ("mpg", "disp", "hp", "drat", "wt", "qsec")

#: corrgram 默认色板锚点：red > salmon > white > royalblue > navy。
PALETTE_ANCHORS = ("#FF0000", "#FA8072", "#FFFFFF", "#4169E1", "#000080")
#: corrgram 的 panel.shade / panel.pie 都按 14 档分箱取色。
N_BINS = 14
#: panel.pie 的圆与扇形离散段数（corrgram 源码 numseg = 60）。
PIE_SEGMENTS = 60
#: 扇形/圆的半径：格子边长的一半 × 0.96（corrgram 的 rx/ry 口径）。
PIE_RADIUS = 0.48
GRID_INK = "#D3D3D3"
CIRCLE_INK = "#666666"
TEXT_INK = "#333333"
#: 对角变量名的字号（geom_text 的 size 单位是 mm，ggplot2 同义）。
DIAGONAL_SIZE_MM = 3.2

_NO_LEGEND = theme(**{"legend.position": "none"})


def _pairs_data(n: int = 72) -> dict[str, np.ndarray]:
    """合成数据：weight 为主导变量，其余量按 mtcars 的直觉相关（种子同姊妹 case）。"""
    rng = np.random.default_rng(1219)
    weight = rng.normal(3.2, 0.62, n)
    return {
        "mpg": 36.5 - 5.1 * weight + rng.normal(0.0, 1.7, n),
        "disp": 38.0 + 92.0 * weight + rng.normal(0.0, 15.0, n),
        "hp": 38.0 + 31.0 * weight + rng.normal(0.0, 12.0, n),
        "drat": 4.22 - 0.27 * weight + rng.normal(0.0, 0.24, n),
        "wt": weight,
        "qsec": 22.3 - 1.02 * weight + rng.normal(0.0, 0.55, n),
    }


def _ramp_colors(n: int) -> list[str]:
    """R `colorRampPalette(anchors)(n)` 的等价物：RGB 空间分段线性插值。"""
    anchors = [tuple(int(hex_color[i : i + 2], 16) for i in (1, 3, 5)) for hex_color in PALETTE_ANCHORS]
    positions = np.linspace(0.0, 1.0, n)
    anchor_positions = np.linspace(0.0, 1.0, len(anchors))
    colors: list[str] = []
    for position in positions:
        segment = min(int(np.searchsorted(anchor_positions, position, side="right")) - 1, len(anchors) - 2)
        span = anchor_positions[segment + 1] - anchor_positions[segment]
        t = 0.0 if span == 0.0 else (position - anchor_positions[segment]) / span
        rgb = [
            round(anchors[segment][channel] + t * (anchors[segment + 1][channel] - anchors[segment][channel]))
            for channel in range(3)
        ]
        colors.append("#" + "".join(f"{channel:02X}" for channel in rgb))
    return colors


def _bin_index(value: float) -> int:
    """R `cut(value, breaks = seq(-1, 1, length.out = 15), include.lowest = TRUE)`。"""
    return min(max(math.floor((value + 1.0) * N_BINS / 2.0), 0), N_BINS - 1)


def _pca_order(corr: np.ndarray) -> np.ndarray:
    """corrgram `order = TRUE`：前两主成分向量的角序（Friendly 2002 eqn 1）。"""
    eigenvectors = np.linalg.eigh(corr)[1]
    e1 = eigenvectors[:, -1]
    e2 = eigenvectors[:, -2]
    with np.errstate(divide="ignore", invalid="ignore"):
        alpha = np.arctan(e2 / e1)
    alpha = np.where(e1 > 0, alpha, alpha + math.pi)
    return np.argsort(alpha, kind="stable")


def _circle_points(cx: float, cy: float) -> list[tuple[float, float]]:
    """panel.pie 的圆 outline：60 段折线（corrgram 源码 numseg = 60）。"""
    angles = np.linspace(0.0, 2.0 * math.pi, PIE_SEGMENTS)
    return [(cx + math.cos(angle) * PIE_RADIUS, cy + math.sin(angle) * PIE_RADIUS) for angle in angles]


def _wedge_points(cx: float, cy: float, value: float) -> list[tuple[float, float]] | None:
    """panel.pie 的扇形：起始角 π/2、张角 -2π·r；|r| 太小时 corrgram 不画。"""
    numseg = int(round(PIE_SEGMENTS * abs(value)))
    if numseg <= 0:
        return None
    angles = np.linspace(math.pi / 2.0, math.pi / 2.0 - 2.0 * math.pi * value, numseg)
    arc = [(cx + math.cos(angle) * PIE_RADIUS, cy + math.sin(angle) * PIE_RADIUS) for angle in angles]
    return [*arc, (cx, cy), arc[0]]


def build(metrics=None):
    data = _pairs_data()
    columns = np.stack([data[name] for name in FEATURES])
    corr = np.corrcoef(columns)
    order = _pca_order(corr)
    colors = _ramp_colors(N_BINS)

    n = len(FEATURES)
    ordered = [FEATURES[index] for index in order]

    # 行 i 在上、列 j 在左；格子 (i, j) 中心 (j + 0.5, n - i - 0.5)，边长 1。
    rects: dict[str, list] = {"xmin": [], "xmax": [], "ymin": [], "ymax": [], "fill": []}
    circles: dict[str, list] = {"x": [], "y": [], "group": []}
    wedges: dict[str, list] = {"x": [], "y": [], "group": [], "fill": []}
    texts: dict[str, list] = {"x": [], "y": [], "label": []}

    for row in range(n):
        for col in range(n):
            value = float(corr[order[row], order[col]])
            cx = col + 0.5
            cy = n - row - 0.5
            color = colors[_bin_index(value)]
            if row == col:
                texts["x"].append(cx)
                texts["y"].append(cy)
                texts["label"].append(ordered[col])
            elif row > col:
                # panel.shade：实心上色 + lightgray 描边。
                rects["xmin"].append(col)
                rects["xmax"].append(col + 1.0)
                rects["ymin"].append(n - row - 1.0)
                rects["ymax"].append(n - row)
                rects["fill"].append(color)
            else:
                # panel.pie：圆 outline + 扇形（同一 group 编号区分格子）。
                group = row * n + col
                for px, py in _circle_points(cx, cy):
                    circles["x"].append(px)
                    circles["y"].append(py)
                    circles["group"].append(group)
                wedge = _wedge_points(cx, cy, value)
                if wedge is not None:
                    for px, py in wedge:
                        wedges["x"].append(px)
                        wedges["y"].append(py)
                        wedges["group"].append(group)
                        wedges["fill"].append(color)

    layers = (
        ggplot()
        + geom_rect(
            data=to_column_table(rects),
            mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
            colour=GRID_INK,
            linewidth=0.3,
        )
        + geom_text(
            data=to_column_table(texts),
            mapping=aes(x="x", y="y", label="label"),
            colour=TEXT_INK,
            size=DIAGONAL_SIZE_MM,
        )
        + geom_polygon(
            data=to_column_table(circles),
            mapping=aes(x="x", y="y", group="group"),
            fill=None,
            colour=CIRCLE_INK,
            linewidth=0.4,
        )
        + geom_polygon(
            data=to_column_table(wedges),
            mapping=aes(x="x", y="y", group="group", fill="fill"),
            colour=CIRCLE_INK,
            linewidth=0.3,
        )
        + scale_x_continuous(limits=(0.0, n), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, n), expand=(0.0, 0.0))
        + scale_fill_identity()
        + coord_fixed()
        + theme_void()
        + _NO_LEGEND
    )
    return {"plot": layers, "size": list(SIZE)}