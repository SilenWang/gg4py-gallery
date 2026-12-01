"""`meta.toml` 里含中文的标题前缀（head）→ 英文。

`_titles()` 把「head：tail」拆成中英两组标题；`tail` 含中文时用 case 语义兜底，
`head` 是 API 名或中文短语。这里是那 54 个中文 head 的**人工术语表**：
不做机器翻译，只登记已经约定好的说法。

新增 case 引入未登记的中文 head 时，`build_data` 会退回家族的英文标签（见
`case_source.family_label`），并且 `tests/test_case_source.py` 的全量断言仍然保证
`title.en` 不含 CJK —— 不会再悄悄漏出中文。

有一对 case（`matrix-facet-polar-legend-right` 与 `matrix-facet-wrap-coord-polar`）
中英文标题完全相同，来源是内核 `meta.toml` 里两条 `title` 本身就一样，不是本表
的映射遗漏；本表 54 条已覆盖全部「横排」变体。查同名标题时先看上游，再动这里。
"""

from __future__ import annotations

TITLE_HEADS: dict[str, str] = {
    '上游快照': 'Upstream snapshot',
    '横向 histogram': 'Horizontal histogram',
    'Date 列不写 scale_x_date()': 'Date column without scale_x_date()',
    '扩展 API': 'Extension API',
    'coord_flip × 右侧竖排双图例': 'coord_flip × two legends stacked on the right',
    'coord_flip × 上侧单图例': 'coord_flip × single legend on the top',
    'coord_polar × 下侧横排单图例': 'coord_polar × single legend on the bottom',
    'coord_polar × 左侧单图例': 'coord_polar × single legend on the left',
    'coord_radial × 下侧单图例': 'coord_radial × single legend on the bottom',
    'coord_radial × 右侧双图例': 'coord_radial × two legends on the right',
    'coord_trans(sqrt) × 下侧单图例': 'coord_trans(sqrt) × single legend on the bottom',
    'coord_trans(sqrt) × 左侧横排单图例': 'coord_trans(sqrt) × single legend on the left',
    '2×2 facet_grid × coord_cartesian × 右侧单图例': '2×2 facet_grid × coord_cartesian × single legend on the right',
    '2×2 facet_grid × coord_flip × 右侧单图例': '2×2 facet_grid × coord_flip × single legend on the right',
    '2×2 facet_grid × coord_polar × 右侧单图例': '2×2 facet_grid × coord_polar × single legend on the right',
    '2×2 facet_grid × coord_radial × 右侧单图例': '2×2 facet_grid × coord_radial × single legend on the right',
    '2×2 facet_grid × coord_trans(sqrt) × 右侧单图例': '2×2 facet_grid × coord_trans(sqrt) × single legend on the right',
    '2×2 facet_grid × coord_flip × 左侧横排单图例': '2×2 facet_grid × coord_flip × single legend on the left',
    'facet_grid(margins) × coord_cartesian × 下侧单图例': 'facet_grid(margins) × coord_cartesian × single legend on the bottom',
    'facet_grid(rows) × coord_polar × 右侧单图例': 'facet_grid(rows) × coord_polar × single legend on the right',
    'facet_grid(space=free) × coord_flip × 右侧单图例': 'facet_grid(space=free) × coord_flip × single legend on the right',
    '2×2 facet_wrap × coord_polar × 下侧单图例': '2×2 facet_wrap × coord_polar × single legend on the bottom',
    '2×2 facet_grid × coord_polar × 左侧单图例': '2×2 facet_grid × coord_polar × single legend on the left',
    '2×2 facet_wrap × coord_polar × 右侧单图例': '2×2 facet_wrap × coord_polar × single legend on the right',
    '2×2 facet_wrap × coord_polar × 上侧横排双图例': '2×2 facet_wrap × coord_polar × two legends side by side on the top',
    '2×2 facet_wrap × coord_cartesian × 右侧单图例': '2×2 facet_wrap × coord_cartesian × single legend on the right',
    '2×2 facet_wrap × coord_flip × 右侧单图例': '2×2 facet_wrap × coord_flip × single legend on the right',
    '2×2 facet_wrap × coord_radial × 右侧单图例': '2×2 facet_wrap × coord_radial × single legend on the right',
    '2×2 facet_wrap × coord_trans(sqrt) × 右侧单图例': '2×2 facet_wrap × coord_trans(sqrt) × single legend on the right',
    'facet_wrap(free_x) × coord_flip × 右侧单图例': 'facet_wrap(free_x) × coord_flip × single legend on the right',
    'facet_wrap(free_y) × coord_polar × 下侧单图例': 'facet_wrap(free_y) × coord_polar × single legend on the bottom',
    'facet_wrap(free_y) × coord_trans(sqrt) × 下侧单图例': 'facet_wrap(free_y) × coord_trans(sqrt) × single legend on the bottom',
    '2×2 facet_wrap × coord_radial × 下侧单图例': '2×2 facet_wrap × coord_radial × single legend on the bottom',
    '2×2 facet_wrap × coord_trans(sqrt) × 上侧横排双图例': '2×2 facet_wrap × coord_trans(sqrt) × two legends side by side on the top',
    'coord_cartesian × 下侧横排双图例': 'coord_cartesian × two legends side by side on the bottom',
    'coord_cartesian × 下侧横排单图例': 'coord_cartesian × single legend on the bottom (horizontal)',
    'coord_cartesian × 下侧竖排双图例': 'coord_cartesian × two legends stacked on the bottom',
    'coord_cartesian × 下侧竖排单图例': 'coord_cartesian × single legend on the bottom (vertical)',
    'coord_cartesian × 左侧横排双图例': 'coord_cartesian × two legends side by side on the left',
    'coord_cartesian × 左侧横排单图例': 'coord_cartesian × single legend on the left (horizontal)',
    'coord_cartesian × 左侧竖排双图例': 'coord_cartesian × two legends stacked on the left',
    'coord_cartesian × 左侧竖排单图例': 'coord_cartesian × single legend on the left (vertical)',
    'coord_cartesian × 右侧横排双图例': 'coord_cartesian × two legends side by side on the right',
    'coord_cartesian × 右侧横排单图例': 'coord_cartesian × single legend on the right (horizontal)',
    'coord_cartesian × 右侧竖排双图例': 'coord_cartesian × two legends stacked on the right',
    'coord_cartesian × 右侧竖排单图例': 'coord_cartesian × single legend on the right (vertical)',
    'coord_cartesian × 上侧横排双图例': 'coord_cartesian × two legends side by side on the top',
    'coord_cartesian × 上侧横排单图例': 'coord_cartesian × single legend on the top (horizontal)',
    'coord_cartesian × 上侧竖排双图例': 'coord_cartesian × two legends stacked on the top',
    'coord_cartesian × 上侧竖排单图例': 'coord_cartesian × single legend on the top (vertical)',
    'coord_cartesian × 右侧单图例': 'coord_cartesian × single legend on the right',
    '2×2 facet_grid × 右侧单图例 × report 档': '2×2 facet_grid × single legend on the right × report tier',
    '2×2 facet_wrap × coord_polar × 右侧单图例 × report 档': '2×2 facet_wrap × coord_polar × single legend on the right × report tier',
    '2×2 facet_wrap × 右侧单图例 × report 档': '2×2 facet_wrap × single legend on the right × report tier',
}
