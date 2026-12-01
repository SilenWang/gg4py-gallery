/** 站点入口：数据加载、搜索/筛选、详情深链、复制与滚动状态。
 *
 * 图库页不 import 任何 Pyodide / worker 模块（技术方案 §5 边界规则 3）——
 * stage 3 才在 `src/site/editor/` 里单独打一个 bundle。
 */

import { Detail, copyText, snackbar } from "./detail";
import { Gallery, type GalleryElements } from "./gallery";
import { initI18n, onLocaleChange, t } from "./i18n";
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
  return (await response.json()) as GalleryData;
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
  bindAppBar();
  bindShortcutFocus();
  bindInstallCopy();

  let detail: Detail;
  const gallery = new Gallery(elements());

  detail = new Detail({
    visible: () => gallery.visible(),
    get: (id) => gallery.get(id),
    familyLabel: (family) => gallery.familyLabelFor(family),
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

  const initial = deepLinkCase();
  if (initial && gallery.get(initial)) {
    detail.open(initial, null);
  }

  window.addEventListener("popstate", () => {
    const id = deepLinkCase();
    if (id && gallery.get(id)) detail.open(id, null);
    else detail.close();
  });
}

void main();
