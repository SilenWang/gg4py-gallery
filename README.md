# gg4py-gallery

gg4py 的展示站：浏览 532 张图，点开任意一张就能改代码、在浏览器里重新出图。

- 图库页是纯静态产物，不加载 Pyodide。
- 详情页的「运行」走 Pyodide worker，调用与桌面端同一个 `ggcore.script.run_script`。
- 渲染链路是 IR → DOM SVG（零 wasm），与 `gg4py/web/viewer` 同源。

技术方案见 [docs/technical-plan.md](docs/technical-plan.md)。
第三方 UI 原型（视觉契约）见 [design/prototype/](design/prototype/)。

## 开发

```bash
pixi run dev        # 本地静态服务
pixi run check      # 全部门禁
```

> 仓库采用 **pixi first**：所有依赖、脚本、构建都在 `pixi.toml` 里声明。
> 不引入第二套包管理入口。
