/** 站点数据结构 —— 由 `pixi run build:data` 写进 dist/data/gallery.json。 */

export interface Localized {
  zh: string;
  en: string;
}

export interface GalleryCase {
  id: string;
  family: string;
  title: Localized;
  desc: Localized;
  insight: Localized;
  geoms: string[];
  needs: string[];
  code: string;
  ir: string;
  thumb: string;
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
