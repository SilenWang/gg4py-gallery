"""图形示例：带标注、标签与配色的矩形树图（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/web-treemap-with-annotations-labels-and-colors.html
原页用 treemapify 画 10 国 GDP 的矩形树图（按大洲配色），并给每块自适应字号的
「国名 GDP 值」标注（r-ggrepel / ggtext 一类的富文本与字号适配扩展）。

口径（SIL-1248 seq 105，内核证据 `examples/sil1209/rich.py` 的 `plot_105()`，
render+check 通过）：树图划分走内核 `ggcore.layout.treemap.treemapify()`
（squarified，SIL-1229 收口模块），tile 内标签用 `fit_labels()` 做自适应字号
+ 省略号截断（4–10 pt、步长 0.25、内缩 0.05），标注文字走富文本 runs
（`geom_text`/`annotate` 的 `rich=True`：未截断的标签把国名加粗，截断的保持
纯文本——省略号不能被标记切断）。T3 降级口径（SIL-1248 report §4.1）：不与
R 的 treemapify / r-ggrepel 逐值对拍，只做布局不变量（矩形不重叠、面积比 =
GDP 比）+ 人工视觉签收。数据为确定性内联值（与内核证据脚本同值）。
"""

import numpy as np
from ggcore.build import build_plot
from ggcore.geom.scene import plot_layout
from ggcore.layout import assemble_table
from ggcore.layout.treemap import fit_labels, treemapify
from ggcore.metrics.fallback import default_metrics
from ggcore.plot import (
    aes,
    annotate,
    coord_fixed,
    geom_rect,
    ggplot,
    labs,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

#: 10 个国家的 GDP（万亿 USD 量级的确定性示例值）与大洲归属。
TREEMAP_DATA = {
    "name": [
        "China",
        "United States",
        "Japan",
        "Germany",
        "India",
        "United Kingdom",
        "France",
        "Brazil",
        "Italy",
        "Canada",
    ],
    "continent": [
        "Asia",
        "North America",
        "Asia",
        "Europe",
        "Asia",
        "Europe",
        "Europe",
        "South America",
        "Europe",
        "North America",
    ],
    "gdp": [19.9, 19.4, 5.1, 4.5, 3.5, 3.3, 3.0, 2.1, 2.0, 1.9],
}

#: 大洲配色（与内核证据脚本 PALETTE_105 同值；Africa 备用）。
PALETTE = {
    "Asia": "#4e79a7",
    "Europe": "#59a14f",
    "North America": "#f28e2b",
    "South America": "#e15759",
    "Africa": "#9c755f",
}

SIZE = [4.5, 4.5]
#: 标签字号区间（pt）：最大 10、最小 4（再小就读不清了），步长 0.25。
FIT_MAX = 10.0
FIT_MIN = 4.0
FIT_STEP = 0.25
FIT_INSET = 0.05


def _measure_factory(x_span: float, y_span: float, panel_w: float, panel_h: float):
    """数据单位里的 `(宽, 高)` 度量：英寸 → 数据单位按真实面板尺寸换算。"""
    metrics = default_metrics()

    def measure(text: str, size: float) -> tuple[float, float]:
        width = float(metrics.strwidth(text, fontsize=size, cex=1.0, font=""))
        height = float(metrics.strheight(text, fontsize=size, cex=1.0, font=""))
        return width / panel_w * x_span, height / panel_h * y_span

    return measure


def build():
    result = treemapify(to_column_table(TREEMAP_DATA), "gdp")
    xmin = result.column("xmin").values
    xmax = result.column("xmax").values
    ymin = result.column("ymin").values
    ymax = result.column("ymax").values
    columns = {name: result.column(name) for name in result.names}
    columns["cx"] = (xmin + xmax) / 2.0
    columns["cy"] = (ymin + ymax) / 2.0
    decorated = assemble_table(columns)

    base = (
        ggplot(
            decorated,
            aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="continent"),
        )
        + geom_rect(colour="white", linewidth=0.8)
        + scale_fill_manual(values=PALETTE)
        + scale_x_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + scale_y_continuous(limits=(0.0, 1.0), expand=(0.0, 0.0))
        + coord_fixed()
        + labs(title="Treemap with annotations")
        + theme_void()
        + theme(**{"legend.position": "none"})
    )

    # 真实版面的面板尺寸（不是估的）：标题等固定槽位按 base 图自身的版面算。
    built = build_plot(base)
    layout = plot_layout(built, width_in=SIZE[0], height_in=SIZE[1], metrics=default_metrics())
    panel = built.panels[0]
    box = layout.panel_boxes[panel.panel]
    params = panel.panel_params
    x_span = float(params.x_range[1] - params.x_range[0])
    y_span = float(params.y_range[1] - params.y_range[0])
    measure = _measure_factory(
        x_span, y_span, box.width_cm / 2.54, box.height_cm / 2.54
    )

    names = result.column("name").values.tolist()
    gdp_values = result.column("gdp").values.tolist()
    full_labels = [f"{name} GDP {value:g}" for name, value in zip(names, gdp_values)]
    rects = np.column_stack([xmin, ymin, xmax, ymax])
    fitted = fit_labels(
        rects,
        full_labels,
        measure=measure,
        max_size=FIT_MAX,
        min_size=FIT_MIN,
        step=FIT_STEP,
        inset=FIT_INSET,
    )

    figure = base
    for index, item in enumerate(fitted):
        if not item.visible:
            continue
        full = full_labels[index]
        # 未截断的标签把国名加粗；截断的保持纯文本（省略号不能被标记切断）。
        if item.truncated or not item.text or item.text != full:
            label = item.text
        else:
            name, _, rest = full.partition(" GDP ")
            label = f"**{name}** GDP {rest}" if rest else item.text
        figure = figure + annotate(
            "text",
            x=float((rects[index, 0] + rects[index, 2]) / 2.0),
            y=float((rects[index, 1] + rects[index, 3]) / 2.0),
            label=label,
            size=item.size,
            **{"size.unit": "pt"},
            colour="white",
            hjust=0.5,
            rich=True,
        )
    return {"plot": figure, "size": SIZE}