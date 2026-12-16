"""密度曲线 + 沿曲线标签：三组手写样本的高斯核密度（R Graph Gallery 复刻）。

源：https://r-graph-gallery.com/361-density-plot-with-labels-on-lines.html

原页用 geomtextpath 的 ``geom_textdensity()`` 把组名直接贴在密度线上（iris /
mtcars 示例）。本例复刻「标签骑在密度曲线上」的教学点；密度估计与沿路径排字都
换成内核的确定性实现。

口径（SIL-1248 seq 9，B3-LABEL/TEXTPATH，T3）：

- 沿路径文字走内核 ``ggcore.layout.textpath.textpath_layout()``：数据坐标折线按
  0.25 pt 加密，逐 glyph 按弧长排字，切线角写进 IR 的 ``text.angle``；glyph
  锚点的弧长反演误差 ~1e−14 pt（验收门槛 0.5 pt，内核
  tests/test_layout_textpath.py）；geomtextpath 的观感不逐值对拍；
- 密度用一维高斯核（固定带宽 0.45，无随机数、无统计库，``numpy`` 即可），与内核
  证据 examples/sil1209/layout_label.py 的 ``_gaussian_density()`` 同实现；标签按
  弧长居中落在峰顶平段（``_density_path()`` 取峰两侧 44 个网格点为路径，切线接近
  水平、读起来顺），沿路径垂直偏移 −0.6 × 字高（标签在线下方，让出峰顶）；
- 三组样本为手写常量（月消费额，单位 100 元，与内核证据 DENSITY_GROUPS 逐值一致；
  全文见 data/density-samples.csv）；
- 图例在量面板几何之前关掉：留着图例会占走右侧宽度、面板变窄，布局按那个尺寸算
  出来的坐标会落不到最终图上；
- 面板几何不是估的：先构建不含标签层的基础图，用 ``plot_layout()`` 拿面板的物理
  尺寸与含 expand 的范围，再在真实版面坐标里排字；基础图用 ``coord_cartesian()``
  锁死范围，加标签不会改变面板几何；
- 布局在 ``build()`` 里跑：浏览器与构建期用同一份度量表
  （``ggcore.metrics.fallback.default_metrics()``），同一段文字在两端量出同一
  个数，IR 逐字节一致。
"""

import math

import numpy as np

from ggcore.build import build_plot
from ggcore.geom.scene import plot_layout
from ggcore.layout import textpath_layout
from ggcore.metrics.fallback import default_metrics
from ggcore.plot import (
    aes,
    coord_cartesian,
    geom_line,
    geom_text,
    ggplot,
    labs,
    scale_colour_manual,
    theme_void,
)
from ggcore.theme import margin, theme
from ggio.frame import to_column_table

#: 4.0 × 3.0 英寸，与内核复刻同幅。
SIZE = [4.0, 3.0]

#: 页面四边留 4 pt：标签 bbox 允许贴到面板边，页面本身要留出抗锯齿 / 字形外沿的余量。
PLOT_MARGIN = theme(**{"plot.margin": margin(4, 4, 4, 4)})

#: 标签字号（pt）；``geom_text(size=)`` 的单位是 mm，这里统一换算。
LABEL_SIZE_PT = 8.5
_PT_PER_MM = 72.0 / 25.4

#: 密度曲线取峰两侧多宽（网格点数；281 点覆盖 7 个单位，44 点 ≈ ±1.1）。取宽一点
#: 是有意的：标签按弧长居中落在峰顶的平段上，切线接近水平、读起来顺。
DENSITY_WINDOW = 44

#: 高斯核密度带宽（与内核证据 _gaussian_density() 的默认值一致）。
BANDWIDTH = 0.45

#: 三组手写样本（月消费额，单位 100 元；与内核证据 DENSITY_GROUPS 逐值一致，
#: 全文见 data/density-samples.csv）。
DENSITY_GROUPS = {
    "Group A": [1.2, 1.6, 1.8, 2.0, 2.1, 2.2, 2.4, 2.5, 2.7, 2.9, 3.1, 3.4],
    "Group B": [2.0, 2.3, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.3, 4.7],
    "Group C": [3.2, 3.6, 3.9, 4.2, 4.4, 4.6, 4.9, 5.2, 5.5, 5.9, 6.4, 7.0],
}
DENSITY_COLOURS = {"Group A": "#4C78A8", "Group B": "#F58518", "Group C": "#54A24B"}


def _gaussian_density(samples, grid, bandwidth=BANDWIDTH):
    """一维高斯核密度（固定带宽，无随机数、无统计库）。"""
    values = np.asarray(samples, dtype=np.float64)[:, None]
    z = (grid[None, :] - values) / bandwidth
    kernels = np.exp(-0.5 * z * z) / (bandwidth * math.sqrt(2.0 * math.pi))
    return kernels.mean(axis=0)


def _density_path(samples, grid):
    """峰两侧 DENSITY_WINDOW 个网格点为路径（数据坐标折线）。"""
    density = _gaussian_density(samples, grid)
    peak = int(np.argmax(density))
    low = max(peak - DENSITY_WINDOW, 0)
    high = min(peak + DENSITY_WINDOW, grid.size - 1)
    return np.column_stack([grid[low : high + 1], density[low : high + 1]])


def build():
    metrics = default_metrics()
    grid = np.linspace(0.6, 7.6, 281)
    curves = {name: _gaussian_density(values, grid) for name, values in DENSITY_GROUPS.items()}
    rows = {"x": [], "y": [], "group": []}
    for name, density in curves.items():
        rows["x"].extend(grid.tolist())
        rows["y"].extend(density.tolist())
        rows["group"].extend([name] * grid.size)
    table = to_column_table(rows)
    base = (
        ggplot(table, aes(x="x", y="y", group="group", colour="group"))
        + geom_line(linewidth=1.0)
        + scale_colour_manual(values=DENSITY_COLOURS, name="group")
        + coord_cartesian(xlim=(0.5, 7.7), ylim=(0.0, 0.62))
        + theme_void()
        # 图例必须在量面板几何之前关掉：留着图例会占走右侧宽度，面板变窄，
        # 布局按那个尺寸算出来的坐标落不到最终图上（文字会整体偏出曲线）。
        + theme(**{"legend.position": "none"})
        + PLOT_MARGIN
        + labs(title="Density plot with labels on lines")
    )
    # 真实面板几何：不含标签层的基础图决定面板的物理尺寸与含 expand 的范围；
    # 标签层只画在面板内部，加标签不会改变它。
    built = build_plot(base)
    layout = plot_layout(built, width_in=SIZE[0], height_in=SIZE[1], metrics=metrics)
    first = built.panels[0]
    box = layout.panel_boxes[first.panel]
    panel = (
        float(first.panel_params.x_range[0]),
        float(first.panel_params.x_range[1]),
        float(first.panel_params.y_range[0]),
        float(first.panel_params.y_range[1]),
    )
    panel_size_pt = (box.width_cm / 2.54 * 72.0, box.height_cm / 2.54 * 72.0)
    plot = base
    for name, values in DENSITY_GROUPS.items():
        path = _density_path(values, grid)
        # 负偏移 = 屏幕下方：标签在线下方，让出峰顶的平段。
        result = textpath_layout(
            path,
            f"{name}, n={len(values)}",
            panel=panel,
            panel_size_pt=panel_size_pt,
            size_pt=LABEL_SIZE_PT,
            offset_pt=-LABEL_SIZE_PT * 0.6,
            just="centre",
        )
        # 逐 glyph text 节点：一列一个标签，angle 走美学。
        plot = plot + geom_text(
            data=result.table,
            mapping=aes(x="x", y="y", label="label", angle="angle"),
            size=LABEL_SIZE_PT / _PT_PER_MM,
            colour=DENSITY_COLOURS[name],
            fontface="bold",
            inherit_aes=False,
        )
    return {"plot": plot, "size": SIZE}