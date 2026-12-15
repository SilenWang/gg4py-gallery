"""连线散点图 + 图片背景（R Graph Gallery「Plot with an image as background」复刻）。

源：https://r-graph-gallery.com/120-plot-with-an-image-as-background.html

原页是 base R 演示：`png::readPNG()` 读图、`rasterImage()` 把图铺在背景、
`lines(type = "b")` 叠连线。内核等价写法（SIL-1214，SIL-1248 seq 6 / P0-12 的
证据：image_bg.py 实跑 + docs/cases/sil1209-image-bg 渲染通过，IR 含 raster+blob，
gallery viewer 已支持）是 ggplot2 语法：`ggio.image.read_image()` 读图（只认容器
头拿尺寸，像素解码交给设备），`annotation_raster()` 把它铺到数据坐标的矩形上，
再叠趋势线与散点。图片范围参与标度训练，所以它自己就把坐标轴撑到 0..4 × 0..3。

**PNG 以 base64 内联**：浏览器编辑器没有磁盘，`build()` 完全不碰文件系统；
`base64.b64decode` 的结果与 `data/bg.png`（16×12、137 B）逐字节相同，同一条 case
在 CPython 与 Pyodide 上才会给出同一份 IR。

数据点沿用内核已验证复刻 `docs/cases/sil1209-image-bg`（6 点，与图片的
0..4 × 0..3 同一套坐标）；原页 `lines()` 的 base R 坐标（空画布 1..2）不采用。
expected.svg 为站点渲染器自产基线（ci = false）。
"""

import base64

from ggcore.plot import (
    aes,
    annotation_raster,
    geom_line,
    geom_point,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme_void,
)
from ggio.frame import to_column_table
from ggio.image import read_image

#: `data/bg.png`（16×12、137 B）的逐字节副本：`base64.b64decode` 后与文件同字节。
BG_PNG_BASE64 = (
    "iVBORw0KGgoAAAANSUhEUgAAABAAAAAMCAYAAABr5z2BAAAAUElEQVR42mPY//jTf2S87MY7FNx/"
    "+gUKrtx3HwUzDAMD5pzp/4+M67fXoeCMxdkoOGhqDAoeDgY82NDwHxnfXJCGgo+1OaHglYXWKHgYGAA"
    "AN3coPxmXbnwAAAAASUVORK5CYII="
)

#: 叠在背景图上的点：数据坐标与图片的 0..4 × 0..3 同一套。
DATA = {
    "x": [0.4, 1.1, 1.8, 2.4, 3.1, 3.7],
    "y": [0.55, 0.95, 0.8, 1.6, 2.05, 2.5],
}

#: 4 × 3 英寸（与内核复刻同幅）；IR Scene.size = 288 × 216 pt。
SIZE = [4, 3]


def build():
    image = read_image(base64.b64decode(BG_PNG_BASE64))
    plot = (
        ggplot(to_column_table(DATA), aes(x="x", y="y"))
        + annotation_raster(image, xmin=0, xmax=4, ymin=0, ymax=3)
        + geom_line(colour="#203040", linewidth=1.2)
        + geom_point(colour="#FFFFFF", fill="#203040", shape=21, size=3.2, stroke=0.8)
        + scale_x_continuous(limits=(0, 4), expand=(0, 0))
        + scale_y_continuous(limits=(0, 3), expand=(0, 0))
        + theme_void()
        + labs(title="Plot with an image as background")
    )
    return {"plot": plot, "size": SIZE}