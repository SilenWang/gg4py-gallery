"""图形示例：单层基础圆形打包图（R Graph Gallery #305 复刻）。

源：https://r-graph-gallery.com/305-basic-circle-packing-with-one-level.html

原页 R（packcircles + ggplot2，单层）：

    data <- data.frame(group = paste("Group", letters[1:20]),
                       value = sample(seq(1, 100), 20))
    packing <- circleProgressiveLayout(data$value, sizetype = "area")
    data <- cbind(data, packing)
    dat.gg <- circleLayoutVertices(packing, npoints = 50)
    ggplot() +
      geom_polygon(data = dat.gg, aes(x, y, group = id, fill = as.factor(id)),
                   colour = "black", alpha = 0.6) +
      geom_text(data = data, aes(x, y, size = value, label = group)) +
      scale_size_continuous(range = c(1, 4)) +
      theme_void() + theme(legend.position = "none") + coord_equal()

复刻口径（改编内核 `examples/sil1209/layout_pack.py::plot_88`，B2-PACK 圆装箱
SIL-1218；SIL-1248 判定 render+check 通过）：

- 原页 `sample(seq(1, 100), 20)` 无跨语言等价，改用内核证据脚本的固定 15 个
  命名圆（Alpha..Omicron，值 42.0..1.5，见 data/values.csv）；
- 布局用内核 `ggcore.layout.pack.pack_circles`（front-chain 初排 + 排斥松弛，
  确定性）：半径 ∝ √value，全部圆包含于半径 1 的根圆内；
- 每圆离散成 72 个顶点的 `geom_polygon`（内核证据口径；原页 packcircles 用
  npoints=50）；单色 `#4C72B0`，白色根圆兜底，`#555555` 细描边；
- 标签是圆名，只画半径 ≥ 0.075 的圆（与内核证据同门槛），白色粗体；
- `coord_fixed()` 锁比例，圆不会被拉成椭圆；`theme_void()` 无图例（原页口径）。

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
#: 气泡单色与根圆底色（与内核证据脚本一致）。
FILL = "#4C72B0"
ROOT_FILL = "#FFFFFF"
#: 标签出现的最小半径（内核证据 plot_88 同门槛）。
LABEL_MIN_RADIUS = 0.075

#: 15 个命名圆（名称, 值）：原页 sample(seq(1,100),20) 无跨语言等价，改用内核
#: 证据脚本的固定数据；与 data/values.csv 同一份。
CIRCLES = [
    ("Alpha", 42.0),
    ("Beta", 30.0),
    ("Gamma", 24.0),
    ("Delta", 18.0),
    ("Epsilon", 15.0),
    ("Zeta", 12.0),
    ("Eta", 10.0),
    ("Theta", 8.0),
    ("Iota", 7.0),
    ("Kappa", 6.0),
    ("Lambda", 5.0),
    ("Mu", 4.0),
    ("Nu", 3.0),
    ("Xi", 2.2),
    ("Omicron", 1.5),
]


def build():
    result = pack_circles([value for _, value in CIRCLES], labels=[name for name, _ in CIRCLES])

    # 圆离散成多边形行：白色根圆先画垫底，气泡画在上面。
    theta = np.linspace(0.0, 2.0 * np.pi, SEGMENTS, endpoint=False)
    cos, sin = np.cos(theta), np.sin(theta)
    rows = {"x": [], "y": [], "group": [], "fill": []}
    root_radius = float(result.root_radius)
    rows["x"].extend((root_radius * cos).tolist())
    rows["y"].extend((root_radius * sin).tolist())
    rows["group"].extend(["root"] * SEGMENTS)
    rows["fill"].extend([ROOT_FILL] * SEGMENTS)
    for index in range(result.n):
        radius = float(result.r[index])
        rows["x"].extend((float(result.x[index]) + radius * cos).tolist())
        rows["y"].extend((float(result.y[index]) + radius * sin).tolist())
        rows["group"].extend([f"circle-{index}"] * SEGMENTS)
        rows["fill"].extend([FILL] * SEGMENTS)

    # 标签是圆名（只画半径达标的圆，与内核证据同口径）。
    label_rows = {"x": [], "y": [], "label": []}
    for index in range(result.n):
        if float(result.r[index]) >= LABEL_MIN_RADIUS:
            label_rows["x"].append(float(result.x[index]))
            label_rows["y"].append(float(result.y[index]))
            label_rows["label"].append(result.label[index])

    plot = (
        ggplot(to_column_table(rows), aes(x="x", y="y", group="group", fill="fill"))
        + geom_polygon(colour="#555555", linewidth=0.25)
        + scale_fill_manual(values={FILL: FILL, ROOT_FILL: ROOT_FILL})
        + coord_fixed()
        + theme_void()
        + theme(**{"legend.position": "none"})
        + geom_text(
            data=to_column_table(label_rows),
            mapping=aes(x="x", y="y", label="label"),
            inherit_aes=False,
            size=1.7,
            colour="white",
            fontface="bold",
        )
    )
    return {"plot": plot, "size": SIZE}