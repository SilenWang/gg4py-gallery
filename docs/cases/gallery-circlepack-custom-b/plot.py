"""图形示例：按值分箱上色与粗描边的单层圆形打包图（R Graph Gallery #307 复刻）。

源：https://r-graph-gallery.com/307-add-space-in-circle-packing.html

原页 R（packcircles + ggplot2，单层定制）：

    data <- data.frame(group = paste("Group", letters[1:20]),
                       value = sample(seq(1, 100), 20))
    packing <- circleProgressiveLayout(data$value, sizetype = "area")
    packing$radius <- 0.95 * packing$radius
    data <- cbind(data, packing)
    dat.gg <- circleLayoutVertices(packing, npoints = 50)
    ggplot() +
      geom_polygon(data = dat.gg, aes(x, y, group = id, fill = id),
                   colour = "black", alpha = 0.6) +
      scale_fill_viridis() +
      geom_text(data = data, aes(x, y, size = value, label = group), color = "black") +
      theme_void() + theme(legend.position = "none") + coord_equal()

复刻口径（改编内核 `examples/sil1209/layout_pack.py::plot_90`，B2-PACK 圆装箱
SIL-1218；SIL-1248 判定 render+check 通过）：

- 原页 #307 的口径是 radius × 0.95 留气泡间距 + viridis 连续色带；行 89/90 两例
  同名（SIL-1196 表里重名），内核证据按「按类别上色」口径做行 89（见
  gallery-circlepack-custom-a）、按「按值分箱上色 + 粗描边」口径做行 90，本例
  取后者；
- 原页 `sample(seq(1, 100), 20)` 无跨语言等价，改用内核证据脚本的固定 18 项 /
  4 类数据（A1..D7，值 30.0..1.2，见 data/values.csv）；
- 布局用内核 `ggcore.layout.pack.pack_circles`（front-chain 初排 + 排斥松弛，
  确定性）：半径 ∝ √value，全部圆包含于半径 1 的根圆内；
- 每圆离散成 72 个顶点的 `geom_polygon`（内核证据口径；原页 npoints=50）；按
  value 的 25% / 50% / 75% 分位切 4 档上色（#4C72B0 / #DD8452 / #55A868 /
  #C44E52，小值→大值），`#555555` 粗描边（linewidth 0.6），不画根圆；
- 标签是项名，只画半径 ≥ 0.05 的圆（与内核证据同门槛），白色粗体；
- `coord_fixed()` 锁比例；`theme_void()` 无图例（原页口径）。

T3 口径：圆装箱位置是迭代解、不唯一，与 R 的 packcircles 无共同像素基准；内核
`examples:sil1209:pack:check` 的包含于根圆 / 不重叠 / 半径比 ∝ √value 三条几何
断言全过（SIL-1248 report §4.1，人工视觉签收）。
"""

import numpy as np

from ggcore.layout.pack import pack_circles
from ggcore.plot import (
    aes,
    coord_fixed,
    geom_polygon,
    geom_text,
    ggplot,
    scale_fill_manual,
    theme_void,
)
from ggcore.theme import theme
from ggio.frame import to_column_table

SIZE = [4, 3]
#: 每个圆离散成的顶点数（与内核证据脚本一致）。
SEGMENTS = 72
#: 分箱色板：小值 → 大值依次取 4 色（内核证据 PALETTE 的前 4 色）。
PALETTE = ("#4C72B0", "#DD8452", "#55A868", "#C44E52")
#: 标签出现的最小半径（内核证据 plot_90 同门槛）。
LABEL_MIN_RADIUS = 0.05

#: 18 项 / 4 类（名称, 值, 类别）：与 gallery-circlepack-custom-a 同一份固定数据
#: （原页 sample(seq(1,100),20) 无跨语言等价）；与 data/values.csv 一致。
ITEMS = [
    ("A1", 30.0, "A"),
    ("A2", 18.0, "A"),
    ("A3", 11.0, "A"),
    ("A4", 6.0, "A"),
    ("B1", 26.0, "B"),
    ("B2", 16.0, "B"),
    ("B3", 9.0, "B"),
    ("C1", 22.0, "C"),
    ("C2", 14.0, "C"),
    ("C3", 10.0, "C"),
    ("C4", 5.0, "C"),
    ("D1", 20.0, "D"),
    ("D2", 13.0, "D"),
    ("D3", 8.0, "D"),
    ("D4", 4.0, "D"),
    ("D5", 2.5, "D"),
    ("D6", 1.8, "D"),
    ("D7", 1.2, "D"),
]


def _value_bins(values):
    """按 25% / 50% / 75% 分位把值切 4 档（与内核证据 _value_bin 同口径）。"""
    cuts = np.quantile(values, [0.25, 0.5, 0.75])
    return [int(np.searchsorted(cuts, float(value), side="right")) for value in values]


def build():
    result = pack_circles([value for _, value, _ in ITEMS], labels=[name for name, _, _ in ITEMS])

    bins = _value_bins(result.value)
    fill_of = {index: PALETTE[bins[index]] for index in range(result.n)}
    fills = {colour: colour for colour in PALETTE}

    # 圆离散成多边形行（本例不画根圆，粗描边直接画气泡）。
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    for index in range(result.n):
        radius = float(result.r[index])
        rows["x"].extend((float(result.x[index]) + radius * cos).tolist())
        rows["y"].extend((float(result.y[index]) + radius * sin).tolist())
        rows["group"].extend([f"circle-{index}"] * SEGMENTS)
        rows["fill"].extend([fill_of[index]] * SEGMENTS)

    # 标签是项名（只画半径达标的圆，与内核证据同口径）。
    label_rows = {"x": [], "y": [], "label": []}
    for index in range(result.n):
        if float(result.r[index]) >= LABEL_MIN_RADIUS:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])

    plot = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="fill"))
        + geom_polygon(colour="#555555", linewidth=0.6)
        + scale_fill_manual(values=fills)
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
        + geom_text(
            data=to_column_table(label_rows),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=1.6,
            colour="white",
            fontface="bold",
        )
    )
    return {"plot": plot, "size": SIZE}