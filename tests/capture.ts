/** 对拍取样器：在 Chromium 里用站点自己的渲染器把一批 IR 渲染成独立 SVG。
 *
 * 由 `tests/parity.py` 调用（`pixi run parity` / `parity:ci`），不单独使用：
 *
 *     node .cache/parity-capture.mjs --base-url http://127.0.0.1:PORT \
 *         --cases .cache/parity-cases.json --out .cache/parity/svg
 *
 * --cases 是 `{"ids": ["geom-point-basic", …]}`；输出 `<out>/<id>.svg`。
 * 度量口径：每张图都走 `window.gg4py.renderMarkup`（页面 bundle 里的同一份
 * `src/site/render`），所以这里测的是站点真正跑的渲染器，而不是另一套实现。
 */

import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import { chromium } from "@playwright/test";

interface Job {
  ids: string[];
}

interface Markup {
  markup: string;
  width: number;
  height: number;
}

function arg(name: string): string {
  const index = process.argv.indexOf(name);
  const value = index === -1 ? undefined : process.argv[index + 1];
  if (!value) throw new Error(`缺少参数 ${name}`);
  return value;
}

async function main(): Promise<void> {
  const baseUrl = arg("--base-url");
  const casesPath = arg("--cases");
  const outDir = arg("--out");
  const job = JSON.parse(await readFile(casesPath, "utf-8")) as Job;
  await mkdir(outDir, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage();
  // 首屏数据要加载完（bundle 才会挂上 window.gg4py）；等图库的第一张卡即可。
  await page.goto(`${baseUrl}/`, { waitUntil: "load" });
  await page.waitForFunction(() => typeof window.gg4py?.renderMarkup === "function", null, {
    timeout: 30_000,
  });

  const failures: { id: string; error: string }[] = [];
  for (const id of job.ids) {
    try {
      const result = await page.evaluate(async (caseId): Promise<Markup> => {
        const response = await fetch(`data/ir/${caseId}.cbor`, { credentials: "same-origin" });
        if (!response.ok) throw new Error(`${caseId}: HTTP ${response.status}`);
        const bytes = new Uint8Array(await response.arrayBuffer());
        if (!window.gg4py) throw new Error("window.gg4py 未挂载");
        return window.gg4py.renderMarkup(bytes);
      }, id);
      await writeFile(join(outDir, `${id}.svg`), result.markup, "utf-8");
    } catch (error) {
      failures.push({ id, error: error instanceof Error ? error.message : String(error) });
    }
  }

  await browser.close();
  if (failures.length > 0) {
    process.stderr.write(`${JSON.stringify(failures)}\n`);
    process.exitCode = 1;
  } else {
    process.stdout.write(`captured ${job.ids.length}\n`);
  }
}

void main();
