/** Python 源码高亮 —— 原型 `assets/app.js` 的 `highlight()` 原样移植为 TS。
 *
 * 只做只读代码视图的着色；编辑框本身仍是 textarea + 高亮 overlay（stage 1），
 * stage 3 换成 CodeMirror 后这个函数只服务详情页的只读视图。
 */

const KEYWORDS =
  /^(import|from|as|def|return|for|in|if|elif|else|while|with|lambda|class|True|False|None|and|or|not|is|pass|raise|try|except|global|yield)$/;

export function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function highlight(src: string): string {
  const re =
    /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]\w*)|([^\sA-Za-z0-9_]+)/g;
  let out = "";
  let last = 0;
  let match: RegExpExecArray | null;
  while ((match = re.exec(src)) !== null) {
    if (match.index > last) out += escapeHtml(src.slice(last, match.index));
    const token = match[0];
    if (match[1]) {
      out += `<span class="tok-com">${escapeHtml(token)}</span>`;
    } else if (match[2]) {
      out += `<span class="tok-str">${escapeHtml(token)}</span>`;
    } else if (match[3]) {
      out += `<span class="tok-num">${escapeHtml(token)}</span>`;
    } else if (match[4]) {
      if (KEYWORDS.test(token)) {
        out += `<span class="tok-kw">${escapeHtml(token)}</span>`;
      } else if (src[re.lastIndex] === "(") {
        out += `<span class="tok-fn">${escapeHtml(token)}</span>`;
      } else {
        out += escapeHtml(token);
      }
    } else {
      out += `<span class="tok-pun">${escapeHtml(token)}</span>`;
    }
    last = re.lastIndex;
  }
  out += escapeHtml(src.slice(last));
  return out;
}
