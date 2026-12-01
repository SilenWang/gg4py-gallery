"""对拍前的 SVG 归一化：把 `image-rendering="pixelated"` 的位图按设备像素铺好。

来源：内核 `ggdiff/svgimage.py`（同一份口径，移植到本仓库只留对拍要用的部分）。

为什么需要：参考图（R svglite）对 `interpolate = FALSE` 的 raster 先把位图**最近
邻放大到设备像素**再嵌进 SVG，所以 `<image>` 基本是 1:1；站点渲染器按 SVG 语义写
原图 + `image-rendering="pixelated"`，Chromium 会做最近邻，图画得对。但 resvg 0.50
仍不认这个属性（实测：加不加它像素结果相同），2×2 的棋盘格会被平滑插值成一团灰，
`geom-raster` 族的图差 90%。这是光栅器的表达能力缺口，不是渲染器画错，所以补在
对拍这一层。

格点口径与 svglite 一致：`ceil(ceil(target_pt) / cells) * cells`，幂等——已经是
格点对齐尺寸的位图原样返回、不重编码。
"""

from __future__ import annotations

import base64
import functools
import io
import math
import re
from pathlib import Path

IMAGE = re.compile(r"<(?:[\w.-]+:)?image\b[^>]*>", re.S)
DATA_URL = re.compile(r"(data:image/(?P<mime>[A-Za-z0-9.+-]+);base64,)(?P<data>[A-Za-z0-9+/=\s]+)")
ATTR = re.compile(r"\b(?P<name>[\w:-]+)\s*=\s*(?P<quote>['\"])(?P<value>.*?)(?P=quote)", re.S)
PIXELATED = re.compile(r"image-rendering\s*[:=]\s*['\"]?\s*pixelated", re.I)
MATRIX = re.compile(r"matrix\(\s*([-+0-9.eE\s,]+)\)")
SCALE = re.compile(r"scale\(\s*([-+0-9.eE]+)(?:[\s,]+([-+0-9.eE]+))?\s*\)")
TEXT = re.compile(r"<text\b[^>]*>", re.S)
FAMILY = re.compile(r"font-family\s*=\s*\"([^\"]*)\"")


def cell_aligned_pixels(cells: int, target_pt: float) -> int:
    cells = max(1, int(cells))
    target = max(1, math.ceil(float(target_pt)))
    return -(-target // cells) * cells


def _attributes(tag: str) -> dict[str, str]:
    return {match.group("name"): match.group("value") for match in ATTR.finditer(tag)}


def _scale_of(transform: str | None) -> float:
    if not transform:
        return 1.0
    match = MATRIX.search(transform)
    if match is not None:
        values = [float(item) for item in re.split(r"[\s,]+", match.group(1).strip()) if item]
        if len(values) == 6:
            a, b, c, d = values[:4]
            return math.sqrt(abs(a * d - b * c)) or 1.0
    match = SCALE.search(transform)
    if match is not None:
        sx = float(match.group(1))
        sy = float(match.group(2)) if match.group(2) else sx
        return math.sqrt(abs(sx * sy)) or 1.0
    return 1.0


def normalize_reference_fonts(source: Path, target: Path) -> int:
    """把 svglite 写的族名换成本机受管字体的族名（只改参考图，不改站点 SVG）。

    R 端的 `sans` / `Arial` 都是 fontconfig 解析出来的第一个匹配族，在这套受管
    环境里就是 `Arimo`（内核 `ggcore.metrics.faces` 同一个口径）；resvg 0.50 却
    不认识 `sans` 这个族名，会把参考图的文字整段丢掉——那种「参考图没字」的
    对拍是假绿。`textLength` 仍然是 R 写下的值，所以换族名不改变文字占位。
    """
    payload = source.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"font-family:\s*(?:sans|\"Arial\"|'Arial'|Arial)\s*;",
        'font-family: "Arimo";',
        payload,
    )
    target.write_text(updated, encoding="utf-8")
    return count


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    match = re.match(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)", value)
    return float(match.group(1)) if match else None


# ---------------------------------------------------------------------------
# 文本基线：把 `dominant-baseline` 折成显式 alphabetic 基线
# ---------------------------------------------------------------------------

_BASELINE = re.compile(r"\sdominant-baseline\s*=\s*\"[^\"]*\"")
_ATTR_VALUE = re.compile(r"\b(?P<name>[\w:-]+)\s*=\s*(?P<quote>['\"])(?P<value>.*?)(?P=quote)", re.S)
TRANSFORM_ATTR = re.compile(r"\btransform\s*=\s*\"(?P<value>[^\"]*)\"")


def _font_files(fonts: str) -> dict[str, list[Path]]:
    """字族名 → 字体文件（按「非斜体优先」排序）。"""
    mapping: dict[str, list[Path]] = {}
    for path in sorted(Path(fonts).glob("*.ttf")):
        stem = path.stem.lower()
        family = (
            "Arimo"
            if stem.startswith("arimo")
            else "Noto Sans CJK SC"
            if "notosanscjk" in stem
            else "Noto Sans"
            if stem.startswith("notosans-") or stem.startswith("notosans.")
            else "DejaVu Sans"
            if stem.startswith("dejavusans.") or stem.startswith("dejavusans-")
            else path.stem
        )
        mapping.setdefault(family, []).append(path)
    for files in mapping.values():
        files.sort(key=lambda item: ("italic" in item.stem.lower() or "oblique" in item.stem.lower(), len(item.stem)))
    return mapping


@functools.cache
def _cap_ratio(path: str) -> float:
    """cap height / em；与内核 `ggskia` 的 `fCapHeight` 同口径。"""
    from fontTools.ttLib import TTFont

    with TTFont(path, lazy=True) as font:
        upem = font["head"].unitsPerEm or 1000
        cap = getattr(font["OS/2"], "sCapHeight", None)
        if not cap:
            cap = font["hhea"].ascent
        return float(cap) / float(upem)


def _cap_height(text_tag: str, fonts: str) -> float:
    match = FAMILY.search(text_tag)
    raw = match.group(1) if match else "sans"
    family = raw.split(",")[0].strip().strip("'\"") or "sans"
    # `sans` 是 svglite 写的通用族名；受管环境里它落到默认字族（内核
    # `rules.DEFAULT_FAMILY` = Arimo），resvg 的通用族解析也是同一档。
    if family in ("sans", "sans-serif", "system-ui"):
        family = "Arimo"
    files = _font_files(fonts).get(family) or _font_files(fonts)["Arimo"]
    size = _number(_attributes(text_tag).get("font-size")) or 12.0
    return _cap_ratio(str(files[0])) * size


def normalize_text_baselines(source: Path, target: Path, fonts: str) -> int:
    """把查看器 SVG 的 `dominant-baseline` 折成显式 alphabetic 基线。

    为什么不改渲染器：浏览器只认 CSS 的近似基线，查看器（以及本站详情页）
    写 `dominant-baseline` 是对的；参考图（svglite）写的是 alphabetic 基线。
    内核对拍在同一处做同样的事（`ggdiff/svgtext.py` 的 `_baseline_shift`：按
    cap height 把 middle 下移 cap/2、top 下移 cap），否则文字整体偏半个字高，
    图差全是基线漂移而不是内容差异。

    这里只动**我们自己**这一侧：参考图不改，位置仍以 R 写下的 `y` 为准。
    """

    def shift(text_tag: str) -> float:
        baseline = (_attributes(text_tag).get("data-baseline") or "").strip().lower()
        cap = _cap_height(text_tag, fonts)
        if baseline == "top":
            return cap
        if baseline == "middle":
            return cap / 2.0
        return 0.0

    payload = source.read_text(encoding="utf-8")
    count = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal count
        tag = match.group(0)
        if "data-baseline" not in tag:
            return tag
        count += 1
        offset = shift(tag)
        # 基线用显式 alphabetic，额外位移接在现有 transform 后面（旋转之后再平移
        # 会让 `rotate` 的轴心跑掉，所以必须是「先旋转到文字局部坐标」的顺序）。
        cleaned = _BASELINE.sub("", tag)
        if offset:
            transform = TRANSFORM_ATTR.search(cleaned)
            if transform is None:
                return cleaned
            value = f"{transform.group('value')} translate(0 {offset:.4f})"
            cleaned = cleaned[: transform.start()] + f'transform="{value}"' + cleaned[transform.end() :]
        return cleaned

    updated = TEXT.sub(replace, payload)
    target.write_text(updated, encoding="utf-8")
    return count


def _snap_tag(tag: str) -> tuple[str, bool]:
    attributes = _attributes(tag)
    if not PIXELATED.search(tag):
        return tag, False
    width = _number(attributes.get("width"))
    height = _number(attributes.get("height"))
    if width is None or height is None or width <= 0 or height <= 0:
        return tag, False
    scale = _scale_of(attributes.get("transform"))
    matches = list(DATA_URL.finditer(tag))
    if not matches:
        return tag, False
    payload = matches[0].group("data")
    try:
        raw = base64.b64decode(re.sub(r"\s+", "", payload), validate=True)
        from PIL import Image

        with Image.open(io.BytesIO(raw)) as image:
            cells_x, cells_y = image.size
            target_x = cell_aligned_pixels(cells_x, width * scale)
            target_y = cell_aligned_pixels(cells_y, height * scale)
            if (target_x, target_y) == (cells_x, cells_y):
                return tag, False
            scaled = image.convert("RGBA").resize((target_x, target_y), Image.NEAREST)
    except Exception as error:  # PIL 的异常类型随格式而变，统一折成一种
        raise RuntimeError(f"位图解码失败：{error}") from error

    buffer = io.BytesIO()
    scaled.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return DATA_URL.sub(lambda match: f"data:image/png;base64,{encoded}", tag), True


def snap_pixelated_images(source: Path, target: Path) -> int:
    """把 `source` 里 pixelated 的位图按格点放大后写到 `target`；返回改写数。"""
    payload = source.read_text(encoding="utf-8")
    count = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal count
        tag, changed = _snap_tag(match.group(0))
        count += int(changed)
        return tag

    updated = IMAGE.sub(replace, payload)
    target.write_text(updated, encoding="utf-8")
    return count
