"""图形示例：平行坐标图的四种缩放（SBIM Graph Gallery「Scaling」页复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/parallel_plot/3_parallel.html
页面把四个 ggparcoord 调用纵向堆叠（无布局代码）；本例按 issue 约定改用内核
`wrap_plots(..., ncol = 2)` 组合成 2×2（偏差见 notes）。四个面板分别演示
globalminmax / uniminmax / std / center 四种 scale，均为
`order = "anyClass", showPoints = TRUE, alphaLines = 0.3` + viridis 离散色板 +
`theme_ipsum()`（降级 `theme_minimal()`）+ `theme(legend.position = "none",
plot.title = element_text(size = 13))` + `xlab("")`，y 轴标签保留 "value"。

复刻口径（对照 ggparcoord 源码语义，全部数据侧预计算）：

- `order = "anyClass"`：轴序按「该类 vs 其余」单变量 F 的跨类最大值降序（与 scale
  无关，F 对线性缩放不变，故四面板共用同一轴序；纯 Python 复算，不硬编码）。
- scale 语义（ggparcoord 的 rescalerType 映射）：
  - globalminmax：不在缩放列表内 → 原值不缩放；
  - uniminmax：`(x - min) / (max - min)`（range）；
  - std：`(x - mean) / sd`（样本标准差，分母 n-1）；
  - center：先 range 缩放到 [0,1]，再减去该变量缩放后的均值。
- `showPoints = TRUE` → 裸 `geom_point()`；`alphaLines = 0.3` → `geom_line(alpha = 0.3)`，
  线宽用 ggplot2 默认 0.5。
- ggparcoord 从不设 y 轴范围：每面板各算全距两端各留 5% 边距（数据侧），以
  `scale_y_continuous(limits=…, expand=(0,0))` 固定；四面板各自独立 y 轴（与 R 的
  四个独立 ggplot 一致）。
- 组合层走内核 `wrap_plots`，返回 `{"gtable": …}` 契约（与 gallery-circlize-chart-types
  同一路径）；iris 由 `ggio.datasets.load_dataset("iris")` 提供（R 列名）。
"""

from gg4py.datasets import load_dataset
from ggcore.layout import assemble_table
from ggcore.plot import (
    aes,
    geom_line,
    geom_point,
    geom_segment,
    ggplot,
    labs,
    scale_colour_viridis_d,
    scale_x_continuous,
    scale_y_continuous,
    wrap_plots,
)
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [9.8, 7.0]

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")

# 面板顺序与 R 页面一致：globalminmax / uniminmax / std / center。
PANELS = (
    ("globalminmax", "No scaling"),
    ("uniminmax", "Standardize to Min = 0 and Max = 1"),
    ("std", "Normalize univariately (substract mean & divide by sd)"),
    ("center", "Standardize and center variables"),
)


def _anyclass_order(raw: dict[str, list[float]], species: list[str], n: int) -> tuple[str, ...]:
    """ggparcoord `order = "anyClass"` 的轴序：每变量取「该类 vs 其余」单变量 F 的
    跨类最大值，按最大 F 降序。F = SSB / (SSW / (n - 2))。"""
    classes = sorted(set(species))
    max_f: dict[str, float] = {}
    for name in VARIABLES:
        column = raw[name]
        overall_mean = sum(column) / n
        best = 0.0
        for cls in classes:
            inside = [value for value, label in zip(column, species) if label == cls]
            outside = [value for value, label in zip(column, species) if label != cls]
            count_in = len(inside)
            count_out = len(outside)
            mean_in = sum(inside) / count_in
            mean_out = sum(outside) / count_out
            ssb = count_in * (mean_in - overall_mean) ** 2 + count_out * (
                mean_out - overall_mean
            ) ** 2
            ssw = sum((value - mean_in) ** 2 for value in inside) + sum(
                (value - mean_out) ** 2 for value in outside
            )
            best = max(best, ssb / (ssw / (n - 2)))
        max_f[name] = best
    return tuple(sorted(VARIABLES, key=lambda name: -max_f[name]))


def _rescale(column: list[float], scale: str) -> list[float]:
    """ggparcoord 的 scale 语义（见模块 docstring）。"""
    low = min(column)
    high = max(column)
    if scale == "globalminmax":
        return list(column)
    if scale == "uniminmax":
        return [(value - low) / (high - low) for value in column]
    if scale == "std":
        n = len(column)
        mean = sum(column) / n
        sd = (sum((value - mean) ** 2 for value in column) / (n - 1)) ** 0.5
        return [(value - mean) / sd for value in column]
    # center：先 range 缩放到 [0,1]，再减去该变量缩放后的均值。
    scaled = [(value - low) / (high - low) for value in column]
    mean = sum(scaled) / len(scaled)
    return [value - mean for value in scaled]


def _panel(
    raw: dict[str, list[float]],
    species: list[str],
    n: int,
    order: tuple[str, ...],
    scale: str,
    title: str,
):
    scaled = {name: _rescale(raw[name], scale) for name in VARIABLES}
    axis: list[float] = []
    value: list[float] = []
    obs: list[int] = []
    group: list[str] = []
    for i in range(n):
        for j, name in enumerate(order):
            axis.append(float(j + 1))
            value.append(scaled[name][i])
            obs.append(i)
            group.append(species[i])
    # ggparcoord 不设 y 轴范围：ggplot2 默认连续轴对全距两端各留 5% 边距。
    low = min(value)
    high = max(value)
    pad = 0.05 * (high - low)
    y_lim = (low - pad, high + pad)
    table = to_column_table({"axis": axis, "value": value, "obs": obs, "Species": group})
    axes = assemble_table(
        {
            "x": [float(j + 1) for j in range(len(order))],
            "y": [y_lim[0]] * len(order),
            "xend": [float(j + 1) for j in range(len(order))],
            "yend": [y_lim[1]] * len(order),
        }
    )
    return (
        ggplot(table, aes(x="axis", y="value", group="obs", colour="Species"))
        + geom_segment(
            data=axes,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#999999",
            linewidth=0.5,
            inherit_aes=False,
        )
        + geom_line(linewidth=0.5, alpha=0.3)
        + geom_point()
        + scale_colour_viridis_d()
        + scale_x_continuous(
            breaks=(1.0, 2.0, 3.0, 4.0),
            labels=order,
            limits=(0.55, 4.45),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=y_lim, expand=(0.0, 0.0))
        + labs(title=title, x="", y="value")
        + theme_minimal()
        + theme(**{"legend.position": "none", "plot.title": element_text(size=13)})
    )


def build(metrics=None):
    iris = load_dataset("iris")
    n = iris.nrows
    raw = {name: [float(value) for value in iris.column(name).values] for name in VARIABLES}
    species_values = [str(value) for value in iris.column("Species").values]
    order = _anyclass_order(raw, species_values, n)
    panels = [_panel(raw, species_values, n, order, scale, title) for scale, title in PANELS]
    figure = wrap_plots(*panels, ncol=2)
    return {
        "gtable": figure.gtable(metrics=metrics, width_in=SIZE[0], height_in=SIZE[1]),
        "size": list(SIZE),
    }