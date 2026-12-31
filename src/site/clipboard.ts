/** 剪贴板与全局提示条：图库页与 guide 页共用（SIL-1460）。
 *
 * 单独成模块，guide bundle 不必为了复制/提示条把详情弹窗与渲染器拖进来。
 */

export async function copyText(text: string): Promise<boolean> {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      return legacyCopy(text);
    }
  }
  return legacyCopy(text);
}

function legacyCopy(text: string): boolean {
  try {
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.top = "-1000px";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(area);
    return ok;
  } catch {
    return false;
  }
}

let snackbarTimer: number | null = null;

export function snackbar(message: string): void {
  const node = document.getElementById("snackbar");
  if (!node) return;
  node.textContent = message;
  node.classList.add("is-visible");
  if (snackbarTimer) window.clearTimeout(snackbarTimer);
  snackbarTimer = window.setTimeout(() => node.classList.remove("is-visible"), 2400);
}
