/** CodeMirror 6 编辑器：Python 高亮、4 空格缩进、`Mod-Enter` 运行。
 *
 * 这个文件是**独立的 esbuild 入口**（`dist/assets/editor.js`）：图库页只在用户点
 * 「编辑」时才 `import()` 它，CodeMirror 的下载不挡首屏（技术方案 §5 边界规则 3）。
 *
 * 与内核 `web/editor/src/editor.ts` 同一套扩展：`basicSetup` + `@codemirror/lang-python`
 * + `indentUnit("    ")` + 深浅色都只有一套的 theme；换示例时 `setValue` 复用同一个
 * `EditorView`，不重建 DOM。
 */

import { basicSetup } from "codemirror";
import { EditorState } from "@codemirror/state";
import { EditorView, keymap } from "@codemirror/view";
import { indentUnit } from "@codemirror/language";
import { python } from "@codemirror/lang-python";

export interface EditorOptions {
  doc: string;
  onChange: (text: string) => void;
  onRun: () => void;
}

export interface EditorHandle {
  getValue: () => string;
  setValue: (text: string) => void;
  focus: () => void;
  destroy: () => void;
}

let view: EditorView | null = null;
let handle: EditorHandle | null = null;

/** 页面里只有一个编辑器：创建一次，换示例时 `setValue`。 */
export function mount(parent: HTMLElement, options: EditorOptions): EditorHandle {
  if (handle !== null && view !== null) {
    view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: options.doc } });
    view.focus();
    return handle;
  }

  const runKey = keymap.of([
    {
      key: "Mod-Enter",
      run: () => {
        options.onRun();
        return true;
      },
    },
    // Shift-Mod-Enter 也跑：Mac 上的 ⌘↩ 与 Linux/Windows 的 Ctrl+Enter 都顺手。
    {
      key: "Shift-Mod-Enter",
      run: () => {
        options.onRun();
        return true;
      },
    },
  ]);

  const state = EditorState.create({
    doc: options.doc,
    extensions: [
      runKey,
      basicSetup,
      python(),
      // 四个空格：Python 的 PEP 8 口径，也是 gg4py 仓库自己的缩进。
      indentUnit.of("    "),
      EditorView.updateListener.of((update) => {
        if (update.docChanged) options.onChange(update.state.doc.toString());
      }),
      EditorView.theme({
        "&": {
          height: "100%",
          fontFamily: "var(--font-mono)",
          fontSize: "12.5px",
          background: "transparent",
          color: "var(--fg-2)",
        },
        ".cm-scroller": { overflow: "auto", lineHeight: "1.8" },
        ".cm-content": { caretColor: "var(--fg)", padding: "var(--space-5) 0" },
        "&.cm-focused": { outline: "none" },
        ".cm-gutters": {
          background: "var(--surface)",
          color: "var(--muted)",
          border: "none",
          borderRight: "1px solid var(--border-soft)",
          paddingLeft: "var(--space-2)",
        },
        ".cm-activeLineGutter": { background: "var(--surface-warm)" },
        ".cm-activeLine": { background: "var(--surface-warm)" },
        ".cm-selectionBackground, ::selection": {
          background: "color-mix(in oklab, var(--accent), transparent 72%)",
        },
        "&.cm-focused .cm-selectionBackground": {
          background: "color-mix(in oklab, var(--accent), transparent 64%)",
        },
      }),
    ],
  });

  view = new EditorView({ state, parent });
  handle = {
    getValue: () => view?.state.doc.toString() ?? "",
    setValue: (text: string) => {
      if (!view) return;
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: text } });
      view.scrollDOM.scrollTop = 0;
    },
    focus: () => view?.focus(),
    destroy: () => {
      view?.destroy();
      view = null;
      handle = null;
    },
  };
  view.focus();
  return handle;
}
