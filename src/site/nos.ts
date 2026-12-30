/** SIL-1452：案例编号线上编码的解码端（与 `src/build/build_data.py` 的打包端配对）。
 *
 * gallery.json 不再逐案例存 `"no"`（269 个字段的 brotli 后开销压不进 500 KB 首屏
 * 预算），改存顶层 `nos`：与 `cases` 同序的 zigzag 差值，首值以 0 为基线。
 * 解码 = 逐值反 zigzag 后前缀和。纯函数，Node / 浏览器通用，测试可直接 import，
 * 与站点走同一份实现。
 *
 * zigzag：n ≥ 0 → 2n；n < 0 → −2n−1（绝对值越小码值越小，差值序列友好）。
 */
export function decodeNos(packed: readonly number[]): number[] {
  const nos: number[] = [];
  let previous = 0;
  for (const delta of packed) {
    previous += (delta >> 1) ^ -(delta & 1);
    nos.push(previous);
  }
  return nos;
}