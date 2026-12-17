"""77 个 case family 的中英文标签（登记顺序即 `build_data` 的族展示顺序；
`docs/cases/taxonomy.toml` 不存在，顺序只由本文件的键序决定）。

未登记的族不编造中文：`case_source.family_label()` 会退回 API 名。
"""

from __future__ import annotations

FAMILY_LABELS: dict[str, dict[str, str]] = {
    "geom-point": {"zh": "散点", "en": "Scatter"},
    "geom-line": {"zh": "折线", "en": "Line"},
    "geom-path": {"zh": "路径", "en": "Path"},
    "geom-bar": {"zh": "柱状", "en": "Bar"},
    "geom-col": {"zh": "条形", "en": "Column"},
    "geom-area": {"zh": "面积", "en": "Area"},
    "geom-histogram": {"zh": "直方图", "en": "Histogram"},
    "geom-boxplot": {"zh": "箱线图", "en": "Boxplot"},
    "geom-violin": {"zh": "小提琴", "en": "Violin"},
    "geom-smooth": {"zh": "平滑", "en": "Smooth"},
    "geom-text": {"zh": "文本", "en": "Text"},
    "geom-jitter": {"zh": "抖动点", "en": "Jitter"},
    "geom-count": {"zh": "计数", "en": "Count"},
    "geom-bin2d": {"zh": "二维分箱", "en": "Bin 2D"},
    "geom-hex": {"zh": "六边形", "en": "Hex"},
    "geom-density": {"zh": "密度", "en": "Density"},
    "geom-density2d": {"zh": "二维密度", "en": "Density 2D"},
    "geom-contour": {"zh": "等值线", "en": "Contour"},
    "geom-dotplot": {"zh": "点阵", "en": "Dotplot"},
    "geom-qq": {"zh": "QQ 图", "en": "QQ"},
    "geom-quantile": {"zh": "分位数", "en": "Quantile"},
    "geom-function": {"zh": "函数曲线", "en": "Function"},
    "geom-tile": {"zh": "瓦片", "en": "Tile"},
    "geom-raster": {"zh": "栅格", "en": "Raster"},
    "geom-polygon": {"zh": "多边形", "en": "Polygon"},
    "geom-errorbar": {"zh": "误差棒", "en": "Errorbar"},
    "geom-ribbon": {"zh": "带状", "en": "Ribbon"},
    "geom-step": {"zh": "阶梯", "en": "Step"},
    "geom-hline": {"zh": "参考线", "en": "Reference line"},
    "geom-curve": {"zh": "曲线", "en": "Curve"},
    "scale": {"zh": "标度", "en": "Scales"},
    "coord": {"zh": "坐标系", "en": "Coordinates"},
    "facet": {"zh": "分面", "en": "Facets"},
    "theme": {"zh": "主题", "en": "Themes"},
    "annotation": {"zh": "注释", "en": "Annotations"},
    "guide": {"zh": "图例", "en": "Guides"},
    "extension": {"zh": "扩展", "en": "Extensions"},
    "matrix": {"zh": "组合矩阵", "en": "Matrix"},
    "annotate": {"zh": "标注", "en": "Annotate"},
    "coord-map": {"zh": "地图坐标", "en": "Map coords"},
    "coord_sf": {"zh": "空间坐标", "en": "SF coords"},
    "facet-labels": {"zh": "分面标签", "en": "Facet labels"},
    "geom": {"zh": "几何对象", "en": "Geoms"},
    "geom-blank": {"zh": "空白图层", "en": "Blank"},
    "geom-crossbar": {"zh": "十字线", "en": "Crossbar"},
    "geom-errorbarh": {"zh": "横向误差棒", "en": "Errorbar H"},
    "geom-label": {"zh": "标签", "en": "Label"},
    "geom-linerange": {"zh": "线段范围", "en": "Linerange"},
    "geom-map": {"zh": "地图", "en": "Map"},
    "geom-rect": {"zh": "矩形", "en": "Rect"},
    "geom-reference": {"zh": "参考线集合", "en": "Reference"},
    "geom-segment": {"zh": "线段", "en": "Segment"},
    "geom-sf": {"zh": "空间要素", "en": "SF"},
    "geom-spoke": {"zh": "辐条", "en": "Spoke"},
    "guide-axis": {"zh": "坐标轴", "en": "Axis"},
    "guides": {"zh": "图例集合", "en": "Guides"},
    "labels": {"zh": "标签文本", "en": "Labels"},
    "patterns": {"zh": "图案", "en": "Patterns"},
    # --- SIL-1250 批次新增的 19 族（SIL-1298 收口登记；顺序即展示顺序）---
    "coord-break": {"zh": "断轴坐标", "en": "Broken axis"},
    "geom-bump": {"zh": "凹凸图", "en": "Bump"},
    "geom-circle": {"zh": "圆形", "en": "Circle"},
    "geom-image": {"zh": "图像", "en": "Image"},
    "geom-likert": {"zh": "李克特图", "en": "Likert"},
    "geom-pie": {"zh": "饼图", "en": "Pie"},
    "geom-radar": {"zh": "雷达图", "en": "Radar"},
    "geom-stream": {"zh": "河流图", "en": "Stream"},
    "layout-chord": {"zh": "和弦图", "en": "Chord"},
    "layout-edge": {"zh": "边捆绑", "en": "Edge bundling"},
    "layout-heatmap": {"zh": "热图", "en": "Heatmap"},
    "layout-network": {"zh": "网络图", "en": "Network"},
    "layout-pack": {"zh": "圆形打包", "en": "Circle packing"},
    "layout-pairs": {"zh": "成对图", "en": "Pairs"},
    "layout-sankey": {"zh": "桑基图", "en": "Sankey"},
    "layout-tree": {"zh": "树状图", "en": "Tree"},
    "layout-treemap": {"zh": "矩形树图", "en": "Treemap"},
    "layout-venn": {"zh": "维恩图", "en": "Venn"},
    "layout-voronoi": {"zh": "Voronoi 图", "en": "Voronoi"},
}


#: 本仓库示例沿用了 R 函数名（批次 2 的 `geom-violin` / `varwidth` /
#: `outlier-style` …），内核 taxonomy 用的是能力词（`stat-ydensity` /
#: `stat-boxplot` …）。展示前统一成能力词，卡片说明里就不会出现两套词汇。
#:
#: 纯 `geom-*` 特征不在这里登记：几何对象已经由 `gallery.json` 的 `geoms`
#: 字段单独展示，重复列出的 geom 名只会和内核的「能力」词混在一起。
FEATURE_ALIASES: dict[str, str] = {
    "geom-violin": "stat-ydensity",
    "geom-boxplot": "stat-boxplot",
    "geom-density": "stat-density",
    "geom-smooth": "stat-smooth",
    "geom-histogram": "stat-bin",
    "varwidth": "stat-boxplot",
    "outlier-style": "stat-boxplot",
    "binwidth": "stat-bin",
    "cut-width": "stat-bin",
    "sec-axis": "coord-sec-axis",
    "scale-fill-viridis": "scale-viridis",
    "scale-color-viridis": "scale-viridis",
    "scale-colour-viridis": "scale-viridis",
    "scale-fill-brewer": "scale-brewer",
    "scale-y-log10": "scale-log10",
    "scale-x-log10": "scale-log10",
    "scale-fill-identity": "scale-identity",
    "scale-colour-identity": "scale-identity",
    "scale-fill-gradientn": "scale-gradient",
    "gradient-fill": "scale-gradient",
    "scale-x-discrete": "scale-discrete",
    "scale-x-date": "scale-date",
    "fill-colour": "fill-aes",
    "discrete-axis": "scale-discrete",
    "ordered-discrete-axis": "scale-discrete",
}


# 2D 统计词（`stat-bin-2d` / `stat-density-2d`）**明确不登记**（SIL-1175），原因三条：
#
# 1. 它们已经是能力词，不是这里要折的 R 函数 / 参数名（R 侧叫 `geom_bin2d`）；
# 2. 钉住的内核 taxonomy（`GG4PY_REV` v0.1.2）没有 2D stat 词，登记就得自造一套
#    词汇；折成 1D 的 `stat-bin` / `stat-density` 又会把二维分箱误标成「直方图 /
#    密度」，让 `tags_for` 挂上错的能力标签；
# 3. 族标签 `geom-bin2d`（二维分箱）已经说明这张图画的是什么，卡片 pill 有中文。
#
# 所以中文「解读」不罗列特性词（完整词表只留在英文 `Features:` 行，见
# `build_data._insight`），`tags_for` 也不追加标签；决定由
# `tests/test_case_source.py` 的 `test_2d_stat_features_are_not_folded` 与
# `test_chinese_insight_has_no_raw_feature_tokens` 锁住，下一次审计不会再把
# 「未登记」当成遗漏。


def normalize_features(features: list[object]) -> list[str]:
    """把示例的 R 函数 / 参数词折成内核 taxonomy 词，保序去重。"""
    normalized: list[str] = []
    for item in features:
        token = str(item).strip()
        if not token:
            continue
        if token.startswith("geom-"):
            token = FEATURE_ALIASES.get(token, "")
        else:
            token = FEATURE_ALIASES.get(token, token)
        if token and token not in normalized:
            normalized.append(token)
    return normalized


#: 跨族的能力标签。族标签（`FAMILY_LABELS`）只说明「这张图画的是什么」，
#: 能力标签补上「它还用了什么」：同一张散点可以同时是 映射 / 分组 / 平滑。
#: 只登记真正会在多张图里复用的能力词，避免把 83 个参数全变成筛选标签。
TAG_LABELS: dict[str, dict[str, str]] = {
    **FAMILY_LABELS,
    "mapping": {"zh": "映射", "en": "Mapping"},
    "grouped": {"zh": "分组", "en": "Grouped"},
    "color-mapping": {"zh": "颜色映射", "en": "Color mapping"},
    "time-series": {"zh": "时间序列", "en": "Time series"},
    "distribution": {"zh": "分布", "en": "Distribution"},
    "comparison": {"zh": "比较", "en": "Comparison"},
}

#: 统计变换 → 族标签：`geom-point + stat-smooth` 也应该出现在「平滑」标签下。
_STAT_TAGS: dict[str, str] = {
    "stat-smooth": "geom-smooth",
    "stat-density": "geom-density",
    "stat-bin": "geom-histogram",
    "stat-boxplot": "geom-boxplot",
    "stat-ydensity": "geom-violin",
}

#: 族 → 语义标签：分布类 / 比较类是读者最常按「想找什么图」搜索的两个维度。
_FAMILY_TAGS: dict[str, tuple[str, ...]] = {
    "geom-histogram": ("distribution",),
    "geom-density": ("distribution",),
    "geom-boxplot": ("distribution", "comparison"),
    "geom-violin": ("distribution", "comparison"),
    "geom-bar": ("comparison",),
    "geom-col": ("comparison",),
}

_COLOR_SCALE_WORDS = ("viridis", "brewer", "manual", "gradient", "identity", "fill", "colour", "color")
_GROUP_WORDS = ("aes-grouping", "position-stack", "position-dodge", "grouped-position", "cumulative-stack")


def tags_for(family: str, features: list[object]) -> list[str]:
    """一个示例的标签：族标签在前，能力标签按首次出现顺序追加。

    返回值保证非空（至少含族标签）、无重复；`build_data` 会用它写
    `gallery.json` 的 `tags` 字段，站点据此做多标签筛选与卡片 pill。
    """
    tags: list[str] = [family] if family else []

    def add(tag: str) -> None:
        if tag and tag not in tags:
            tags.append(tag)

    for key in _FAMILY_TAGS.get(family, ()):
        add(key)

    for token in normalize_features(features):
        if token in _STAT_TAGS:
            add(_STAT_TAGS[token])
        elif token.startswith("scale-"):
            if "date" in token:
                add("time-series")
            if any(word in token for word in _COLOR_SCALE_WORDS):
                add("color-mapping")
            else:
                add("scale")
        elif token.startswith("coord"):
            add("coord")
        elif token.startswith("facet"):
            add("facet")
        elif token.startswith("theme"):
            add("theme")
        elif token.startswith("guide") or token.startswith("legend"):
            add("guide")
        elif token.startswith("annotation") or token == "label-background":
            add("annotation")
        elif token in {"aes-mapping"}:
            add("mapping")
        elif token in {"fill-aes", "colour-aes", "fill-colour"}:
            add("color-mapping")
        elif token in _GROUP_WORDS:
            add("grouped")

    return tags


#: hero 主卡 + 图库首屏的 10 条精选（原型 data.js 的 10 条同构：每族一张）。
#: **只从本仓库的成品图里选**；`build_data` 会硬校验这 10 条都存在。
FEATURED: tuple[str, ...] = (
    "gallery-scatterplot-basic",  # 散点
    "gallery-line-multi-groups",  # 折线
    "gallery-grouped-stacked-barplot",  # 分组条形（小多图）
    "gallery-histogram-basic",  # 直方图
    "gallery-boxplot-basic",  # 箱线图
    "gallery-violin-grouped",  # 小提琴
    "gallery-density-basic",  # 密度
    "gallery-scatterplot-smooth",  # 平滑
    "gallery-area-chart",  # 面积
    "srplot-donut-chart",  # 极坐标圆环
)
