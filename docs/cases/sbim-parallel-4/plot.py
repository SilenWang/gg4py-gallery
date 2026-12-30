"""图形示例：平行坐标图高亮一组（SBIM Graph Gallery「Highlight」页复刻）。

源：https://rshiny2.sbim-stlouis.org/SBIMGallery/graphics/2_visualisation/parallel_plot/4_parallel.html
页面原始代码：
`data %>% arrange(desc(Species)) %>% ggparcoord(columns = 1:4, groupColumn = 5,
order = "anyClass", showPoints = TRUE, title = "Highlight a group", alphaLines = 1) +
scale_color_manual(values = c("#69b3a2", "#E8E8E8", "#E8E8E8")) + theme_ipsum() +
theme(legend.position = "Default", plot.title = element_text(size = 10)) + xlab("")`

复刻口径（对照 ggparcoord 源码语义，全部数据侧预计算）：

- `arrange(desc(Species))`：行序按 Species 降序（virginica → versicolor → setosa），
  ggparcoord 在 arrange 之后的数据上赋 `.ID = 1:150`，故 setosa 的 id 最大；内核
  `geom_line` 按 group 值升序绘制（值越大越后画、越靠上），因此这里把 obs 编成
  「重排后行序中的下标」，让 setosa 拿到最大 obs、最后绘制压在最上层。
- 默认 `scale = "std"`：每变量 z 标准化（减均值除以样本标准差，分母 n-1）。
- `order = "anyClass"`：轴序按「该类 vs 其余」单变量 F 的跨类最大值降序（纯 Python
  复算，不硬编码）。
- `showPoints = TRUE` → 裸 `geom_point()`；`alphaLines = 1` → 线不透明（内核默认）。
- 高亮：`scale_color_manual(values = c("#69b3a2","#E8E8E8","#E8E8E8"))` 按 Species
  水平（setosa/versicolor/virginica）位置取色 → setosa 用青绿 #69b3a2、其余两组用
  浅灰 #E8E8E8；此处用按 Species 名取色的 dict 表达（与位置映射等价）。
- ggparcoord 总追加 `labs(x = "variable", y = "value")` 且从不设 y 轴范围；此处
  `xlab("")` 清空 x 轴标题，y 轴标签保留 "value"。y 轴按 ggplot2 默认对全距两端各留
  5% 边距（数据侧算好后 `scale_y_continuous(limits=…, expand=(0,0))` 固定）。
- 降级口径：`theme_ipsum()` 降级 `theme_minimal()`；源页 `legend.position = "Default"`
  不是合法 ggplot2 取值，按「默认图例位置（右侧）」处理，故不覆盖 legend.position。
- iris 数据由 `ggio.datasets.load_dataset("iris")` 提供（150 行，R 列名）。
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
    scale_colour_manual,
    scale_x_continuous,
    scale_y_continuous,
)
from ggcore.theme import element_text, theme, theme_minimal
from ggio.frame import to_column_table

SIZE = [7.0, 5.0]

VARIABLES = ("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")

# 高亮 setosa：青绿；versicolor / virginica 压成浅灰作背景。
HIGHLIGHT_COLOURS = {"setosa": "#69b3a2", "versicolor": "#E8E8E8", "virginica": "#E8E8E8"}

# arrange(desc(Species)) 的行序：virginica → versicolor → setosa。
SPECIES_RANK = {"setosa": 0, "versicolor": 1, "virginica": 2}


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


def build():
    iris = load_dataset("iris")
    n = iris.nrows
    raw = {name: [float(value) for value in iris.column(name).values] for name in VARIABLES}
    species_values = [str(value) for value in iris.column("Species").values]
    order = _anyclass_order(raw, species_values, n)
    # arrange(desc(Species))：setosa 排到最后，拿到最大 obs，绘制时压在最上层。
    row_order = sorted(range(n), key=lambda i: -SPECIES_RANK[species_values[i]])
    # 数据侧预计算：每变量 z 标准化（ggparcoord 默认 scale = "std"）。
    stats = {}
    for name in VARIABLES:
        column = raw[name]
        mean = sum(column) / n
        sd = (sum((value - mean) ** 2 for value in column) / (n - 1)) ** 0.5
        stats[name] = (mean, sd)
    axis: list[float] = []
    value: list[float] = []
    obs: list[int] = []
    species: list[str] = []
    for obs_id, original in enumerate(row_order):
        for j, name in enumerate(order):
            mean, sd = stats[name]
            axis.append(float(j + 1))
            value.append((raw[name][original] - mean) / sd)
            obs.append(obs_id)
            species.append(species_values[original])
    # ggparcoord 不设 y 轴范围：ggplot2 默认连续轴对全距两端各留 5% 边距。
    low = min(value)
    high = max(value)
    pad = 0.05 * (high - low)
    y_lim = (low - pad, high + pad)
    table = to_column_table({"axis": axis, "value": value, "obs": obs, "Species": species})
    axes = assemble_table(
        {
            "x": [float(j + 1) for j in range(len(order))],
            "y": [y_lim[0]] * len(order),
            "xend": [float(j + 1) for j in range(len(order))],
            "yend": [y_lim[1]] * len(order),
        }
    )
    figure = (
        ggplot(table, aes(x="axis", y="value", group="obs", colour="Species"))
        + geom_segment(
            data=axes,
            mapping=aes(x="x", y="y", xend="xend", yend="yend"),
            colour="#999999",
            linewidth=0.5,
            inherit_aes=False,
        )
        + geom_line(linewidth=0.5)
        + geom_point()
        + scale_colour_manual(values=HIGHLIGHT_COLOURS)
        + scale_x_continuous(
            breaks=(1.0, 2.0, 3.0, 4.0),
            labels=order,
            limits=(0.55, 4.45),
            expand=(0.0, 0.0),
        )
        + scale_y_continuous(limits=y_lim, expand=(0.0, 0.0))
        + labs(title="Highlight a group", x="", y="value")
        + theme_minimal()
        + theme(**{"plot.title": element_text(size=10)})
    )
    return {"plot": figure, "size": SIZE}