/** 站点数据结构 —— 由 `pixi run build:data` 写进 dist/data/gallery.json。 */

export interface Localized {
  zh: string;
  en: string;
}

export interface GalleryCase {
  id: string;
  /** 内核回归语料（独立 svglite 参考图）或本仓库站点示例（参考图由站点渲染）。 */
  origin?: "kernel" | "local";
  family: string;
  title: Localized;
  desc: Localized;
  insight: Localized;
  geoms: string[];
  needs: string[];
  code: string;
  ir: string;
  thumb: string;
  /** 内在尺寸（px）= IR 的 pt 尺寸（1 pt = 1 px），卡片/精选/详情占位与现场 SVG 共用。 */
  size: [number, number];
  ci: boolean;
}

export interface Family {
  key: string;
  zh: string;
  en: string;
  count: number;
}

export interface GalleryData {
  source: { repository: string; rev: string; cases: number };
  families: Family[];
  featured: string[];
  cases: GalleryCase[];
}

export type Locale = "zh" | "en";
