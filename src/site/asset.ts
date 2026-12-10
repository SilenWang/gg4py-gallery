/** 站点资产的 URL 口径：沿用入口 bundle 自己的 `?v=`。
 *
 * `build:site` 会给 `index.html` 里的每个 `assets/*` 引用加上 `?v=<内容哈希>`，
 * 浏览器因此不会复用上一次部署的旧 bundle（`/assets/*` 是 7 天强缓存）。
 * 这里把同一个 `?v=` 传给按需加载的 `editor.js` / `worker.js`，让它们跟着
 * 页面入口一起换版，而不是各自被旧缓存钉住（SIL-1188）。
 *
 * 没有 `?v=`（本地直接打开 dist 之外的页面、单测里的裸模块）时退化为原 URL。
 */
const VERSION = new URL(import.meta.url).search;

export function assetUrl(name: string): string {
  const url = new URL(name, import.meta.url);
  url.search = VERSION;
  return url.href;
}
