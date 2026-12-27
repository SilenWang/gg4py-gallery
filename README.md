# gg4py-gallery

[English](README.md) | [简体中文](README.zh-CN.md)

A static gallery for gg4py: browse 248 finished plots, open any one of them, edit its code, and re-render it in the browser.

## What this site is

### 1. A gallery of gg4py plots

The gallery holds 248 finished plots written with gg4py, organized into 52 plot families: scatter, line, bar/column, box, violin, density, histogram, area, smooth, chord, sankey, network, treemap, venn, and more. Every card carries an English and Chinese title, a description, its geometric objects and labels; the gallery supports label filtering, English/Chinese search, and `?case=<id>` deep links, while the detail page steps to the previous/next plot and exports the current one as SVG or PNG.

The gallery only contains the 248 plots under this repository's `docs/cases/`. The gg4py kernel's own 532-plot regression corpus stays in the kernel repository for pixel checks; it never enters this site's build output, `gallery.json`, or the landing page.

### 2. A graphics grammar rebuilt from public teaching code and example sites

Every one of the 248 examples has a traceable source: 149 follow public teaching pages from the R Graph Gallery, and 99 follow SRplot (微生信) example pages and parameter forms, each rewritten with gg4py's ggplot2-compatible syntax. Each example records its source (`source` in `meta.toml`), a reproduction note, and fixed data; the detail page shows a "Reference source" section. Entries whose upstream source code is not public are reproduced from the example data and form parameters, with the differences documented in `notes`. The gallery is therefore both a collection of finished plots and a set of graphics-grammar samples you can study against the upstream originals.

### 3. An embedded gg4py web rendering engine: edit code, re-render instantly

The site embeds gg4py's browser runtime (Pyodide + `ggcore.script.run_script`) in the detail page: Pyodide is loaded on demand only after you press "Run", the code executes in a worker, and the IR it produces is drawn by the site's own IR → DOM SVG renderer (zero wasm). Gallery thumbnails, the live detail-page render, and editor run results all share the same geometry, at 1 pt = 1 px sitewide. The gallery's first screen is a purely static build and does not load Pyodide; the editor is CodeMirror 6, with `Mod-Enter` to run, timeout interruption, error locations, local save, and restore-to-default.

## Local preview

```bash
pixi install   # set up the pixi environment (python / node / esbuild / font tools)
pixi run dev   # sync the kernel → build → precompress → start the local static server
```

The port is the first free one starting from 8000; check the startup log. Full steps and the task list are in
[docs/getting-started.md](docs/getting-started.md) (the docs are currently written in Chinese).

## Documentation index

| Doc | What you get |
| --- | --- |
| [Getting started](docs/getting-started.md) | Environment, commands, task list, and FAQ for running the site on a clean machine |
| [Gallery content](docs/gallery-content.md) | Source policy and directory layout for the 248 examples, and which files to touch when adding one |
| [Architecture](docs/architecture.md) | The build-time/runtime split, module boundaries, and the repository layout |
| [Renderer](docs/rendering.md) | The IR → DOM SVG contract, 1 pt = 1 px, fonts, interaction, and pixel parity |
| [Editor & runtime](docs/editor-runtime.md) | The whole path after pressing "Run": worker protocol, timeout interruption, error surfaces, save, and export |
| [Build pipeline](docs/build-pipeline.md) | Inputs, outputs, and artifact shapes for every step of `pixi run build` |
| [Testing & gates](docs/testing.md) | What the test tasks cover, and what CI runs on PRs vs. main |
| [Transfer budget](docs/performance.md) | The two budgets (first screen and editor boot), `.br` precompression, and measured numbers |
| [Deployment](docs/deployment.md) | Publishing `dist/` to static hosting, required response headers, and smoke checks |
| [MCP service](docs/mcp.md) | The read-only `/mcp` endpoint: protocol, six tools, data sources, versioning, and rollback |
| [Technical plan (v1, final)](docs/technical-plan.md) | The design decisions behind the site's shape, architecture boundaries, and acceptance gates |

The visual contract is a third-party UI prototype, kept as-is under [design/prototype/](design/prototype/)
(source and purpose in that directory's `PROVENANCE.md`).

> This repository is **pixi first**: every dependency, script, build step, and docs check is declared in
> `pixi.toml`; there is no second package-management entry point.
