/** guide 页入口（SIL-1460）：i18n、app bar 阴影、安装/MCP 标签页、复制与目录高亮。
 *
 * 这一页只引用 `assets/guide.js`，不请求 `data/gallery.json`，也不加载
 * Pyodide / worker；复制与提示条复用 `clipboard.ts`，不把详情弹窗拖进来。
 */

import { copyText, snackbar } from "./clipboard";
import { GUIDE_EN, GUIDE_ZH } from "./guide-text";
import { extendDictionary, initI18n, t } from "./i18n";

function bindCopy(button: HTMLElement): void {
  button.addEventListener("click", async () => {
    let text = button.getAttribute("data-copy");
    if (text == null) {
      const target = document.getElementById(button.getAttribute("data-copy-target") ?? "");
      text = target?.textContent ?? "";
    }
    const ok = await copyText(text);
    const label = button.querySelector("span") ?? button;
    if (!ok) {
      snackbar(t("copy.failMsg"));
      return;
    }
    button.classList.add("is-done");
    label.textContent = t("install.copied");
    snackbar(t("install.copiedMsg"));
    const timer = Number(button.dataset.timer ?? "0");
    if (timer) window.clearTimeout(timer);
    button.dataset.timer = String(
      window.setTimeout(() => {
        button.classList.remove("is-done");
        label.textContent = t("install.copy");
      }, 1700),
    );
  });
}

function selectTab(button: HTMLButtonElement, focus: boolean): void {
  const group = button.getAttribute("data-tab-group") ?? "";
  const tabs = Array.from(
    document.querySelectorAll<HTMLButtonElement>(`[data-tab-group="${CSS.escape(group)}"]`),
  );
  for (const tab of tabs) {
    const active = tab === button;
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-selected", active ? "true" : "false");
    tab.setAttribute("tabindex", active ? "0" : "-1");
    const panel = document.getElementById(tab.getAttribute("aria-controls") ?? "");
    if (panel) panel.hidden = !active;
  }
  if (focus) button.focus();
}

function bindTabs(): void {
  const tabs = Array.from(document.querySelectorAll<HTMLButtonElement>(".seg-tab"));
  for (const tab of tabs) {
    tab.setAttribute("tabindex", tab.classList.contains("is-active") ? "0" : "-1");
    tab.addEventListener("click", () => selectTab(tab, false));
    tab.addEventListener("keydown", (event) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
      event.preventDefault();
      const group = tab.getAttribute("data-tab-group") ?? "";
      const peers = Array.from(
        document.querySelectorAll<HTMLButtonElement>(`[data-tab-group="${CSS.escape(group)}"]`),
      );
      const index = peers.indexOf(tab);
      let next = index;
      if (event.key === "ArrowRight") next = (index + 1) % peers.length;
      if (event.key === "ArrowLeft") next = (index - 1 + peers.length) % peers.length;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = peers.length - 1;
      const target = peers[next];
      if (target) selectTab(target, true);
    });
  }
}

function bindToc(): void {
  const links = Array.from(document.querySelectorAll<HTMLElement>("[data-section-link]"));
  const sections = links
    .map((link) => document.getElementById(link.getAttribute("data-section-link") ?? ""))
    .filter((section): section is HTMLElement => section !== null);
  if (!("IntersectionObserver" in window) || sections.length === 0) return;

  const setActive = (id: string): void => {
    for (const link of links) {
      const active = link.getAttribute("data-section-link") === id;
      link.classList.toggle("is-active", active);
      if (active) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
  };

  const visible = new Map<string, boolean>();
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) visible.set(entry.target.id, entry.isIntersecting);
      const current = sections.find((section) => visible.get(section.id));
      if (current) setActive(current.id);
    },
    { rootMargin: "-20% 0px -65% 0px", threshold: 0 },
  );
  for (const section of sections) observer.observe(section);
}

function bindAppBar(): void {
  const bar = document.querySelector<HTMLElement>(".app-bar");
  const onScroll = () => bar?.classList.toggle("is-scrolled", window.scrollY > 8);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();
}

function main(): void {
  extendDictionary({ zh: GUIDE_ZH, en: GUIDE_EN });
  initI18n();
  bindAppBar();
  bindTabs();
  for (const button of document.querySelectorAll<HTMLElement>("[data-copy], [data-copy-target]")) {
    bindCopy(button);
  }
  bindToc();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", main);
} else {
  main();
}
