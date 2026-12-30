/** 站点入口：数据加载、搜索/筛选、详情深链、复制与滚动状态。
 *
 * 图库页不 import 任何 Pyodide / worker 模块（技术方案 §5 边界规则 3）——
 * stage 3 才在 `src/site/editor/` 里单独打一个 bundle。
 */

import { Detail, copyText, snackbar } from "./detail";
import { installWasmBridge } from "./editor/bridge";
import { Gallery, type GalleryElements } from "./gallery";
import { initI18n, onLocaleChange, t } from "./i18n";
import { decodeNos } from "./nos";
import { renderToMarkup } from "./render";
import type { GalleryData } from "./types";

const DATA_URL = "data/gallery.json";

function required<T extends Element>(id: string): T {
  const node = document.getElementById(id);
  if (!node) throw new Error(`缺少 #${id}`);
  return node as unknown as T;
}

function elements(): GalleryElements {
  return {
    grid: required<HTMLElement>("grid"),
    chips: required<HTMLElement>("chips"),
    count: required<HTMLElement>("count"),
    empty: required<HTMLElement>("empty"),
    state: required<HTMLElement>("gallery-state"),
  };
}

function deepLinkCase(): string | null {
  return new URLSearchParams(window.location.search).get("case");
}

/** SIL-1452：`?case=` 纯数字按稳定编号解析（如 `?case=42`），否则按 case id。 */
function openLinkedCase(gallery: Gallery, detail: Detail): boolean {
  const value = deepLinkCase();
  if (!value) return false;
  if (/^\d+$/.test(value)) {
    const item = gallery.caseByNumber(Number(value));
    if (!item) return false;
    detail.open(item.id, null);
    return true;
  }
  if (!gallery.get(value)) return false;
  detail.open(value, null);
  return true;
}

function writeDeepLink(id: string | null): void {
  const url = new URL(window.location.href);
  if (id) url.searchParams.set("case", id);
  else url.searchParams.delete("case");
  const next = `${url.pathname}${url.search}${url.hash}`;
  if (next === `${window.location.pathname}${window.location.search}${window.location.hash}`) {
    return;
  }
  window.history.replaceState({ case: id }, "", next);
}

async function loadData(): Promise<GalleryData> {
  const response = await fetch(DATA_URL, { credentials: "same-origin" });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  const data = (await response.json()) as GalleryData;
  // SIL-1452：编号线上以顶层 `nos`（zigzag 差值）打包，这里解回并回填到各案例，
  // 下游（卡片 / 详情 / 深链 / 搜索）继续读 `case.no`，行为不变。
  const nos = decodeNos(data.nos);
  if (nos.length !== data.cases.length) {
    throw new Error(`nos 长度 ${nos.length} 与 cases 长度 ${data.cases.length} 不一致`);
  }
  data.cases.forEach((item, index) => {
    item.no = nos[index];
  });
  return data;
}

function bindAppBar(): void {
  const bar = document.querySelector<HTMLElement>(".app-bar");
  const onScroll = () => bar?.classList.toggle("is-scrolled", window.scrollY > 4);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

function bindSearch(gallery: Gallery): void {
  const input = required<HTMLInputElement>("q");
  const field = input.closest<HTMLElement>(".search-field");
  const sync = () => field?.classList.toggle("has-value", input.value.length > 0);
  let timer: number | null = null;
  input.addEventListener("input", () => {
    sync();
    if (timer) window.clearTimeout(timer);
    timer = window.setTimeout(() => gallery.setQuery(input.value), 120);
  });
  input.addEventListener("search", () => {
    sync();
    gallery.setQuery(input.value);
  });
  required<HTMLButtonElement>("clear-filters").addEventListener("click", () => {
    gallery.clearFilters();
    sync();
    input.focus();
  });
  sync();
}

function bindInstallCopy(): void {
  const button = required<HTMLButtonElement>("copy-install");
  const code = required<HTMLElement>("install-code");
  button.addEventListener("click", async () => {
    const ok = await copyText(code.textContent?.trim() ?? "");
    if (ok) {
      button.textContent = t("copy.done");
      button.classList.add("is-done");
      window.setTimeout(() => {
        button.textContent = t("copy.install");
        button.classList.remove("is-done");
      }, 1700);
      snackbar(t("copy.installDone"));
    } else {
      snackbar(t("copy.failMsg"));
    }
  });
}

function bindShortcutFocus(): void {
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
    const dialog = document.getElementById("detail") as HTMLDialogElement | null;
    if (dialog?.open) return;
    const target = event.target as HTMLElement | null;
    const tag = (target?.tagName ?? "").toLowerCase();
    if (tag === "input" || tag === "textarea" || target?.isContentEditable) return;
    event.preventDefault();
    required<HTMLInputElement>("q").focus();
  });
}

async function main(): Promise<void> {
  initI18n();
  installWasmBridge();
  bindAppBar();
  bindShortcutFocus();
  bindInstallCopy();

  // 只读调试入口（与内核查看器的 `window.ggViewer` 同一用途）：对拍脚本
  // （`tests/parity.py`）通过它把同一份 IR 渲染成独立 SVG，测的就是页面上
  // 真正跑的渲染器；stage 3 的编辑器也会走 `src/site/render` 的同一入口。
  window.gg4py = {
    renderMarkup: (bytes: Uint8Array) => renderToMarkup(bytes),
    plotScale: () =>
      Number.parseFloat(
        getComputedStyle(document.documentElement).getPropertyValue("--plot-scale"),
      ) || 1,
  };

  let detail: Detail;
  const gallery = new Gallery(elements());

  detail = new Detail({
    visible: () => gallery.visible(),
    get: (id) => gallery.get(id),
    tagLabel: (tag) => gallery.tagLabelFor(tag),
    onNavigate: (id) => writeDeepLink(id),
  });

  document.addEventListener("click", (event) => {
    const opener = (event.target as HTMLElement | null)?.closest<HTMLElement>(
      "[data-open]",
    );
    if (!opener) return;
    const id = opener.dataset.open;
    if (id) detail.open(id, opener);
  });

  bindSearch(gallery);
  onLocaleChange(() => {
    gallery.relocalize();
    detail.relocalize();
  });

  try {
    gallery.setData(await loadData());
  } catch (error) {
    console.error("gallery data", error);
    gallery.showError();
    return;
  }

  openLinkedCase(gallery, detail);

  window.addEventListener("popstate", () => {
    if (!openLinkedCase(gallery, detail)) detail.close();
  });
}

void main();

declare global {
  interface Window {
    /** 对拍 / 调试用的只读渲染入口（技术方案 §9）。 */
    gg4py?: {
      renderMarkup(bytes: Uint8Array): { markup: string; width: number; height: number };
      plotScale(): number;
    };
    /** 原型兼容的运行时扩展点（技术方案 §10.4）。 */
    GG4PY_WASM?: {
      render(options: {
        code: string;
        exampleId?: string;
        target?: HTMLElement | string | null;
      }): Promise<{
        ir: Uint8Array;
        digest: string;
        bytes: number;
        nodes: number;
        ms: number;
        width: number | null;
        height: number | null;
        state: string;
      }>;
      stats(): { state: string; isolated: boolean; metrics: unknown };
      reset(): void;
    };
  }
}
