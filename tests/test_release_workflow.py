"""发布链路的配置契约测试。

守的是「合入不上线，生产只由人触发」这条边界：任何一次改动不小心把
`push main` 重新接回生产，这组用例就会红。

（SIL-1477 移除了 staging 预览部署：preview.yml 与 pixi 的 deploy:preview
任务都已删除，这里只保留生产发布 deploy.yml 的契约。）

不解析完整 YAML（不引入 PyYAML 依赖），只按工作流实际用到的结构与键做
文本断言；改工作流结构时同步改这里。
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
DEPLOY = (WORKFLOWS / "deploy.yml").read_text(encoding="utf-8")
PIXI = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
DEPLOYMENT_DOC = (ROOT / "docs" / "deployment.md").read_text(encoding="utf-8")

PRODUCTION_URL = "https://gg4py.link"


def _on_block(workflow: str) -> str:
    """取顶层 `on:` 到下一个顶层键（顶格、非空行）之间的块。"""
    match = re.search(r"^on:\n(.*?)(?=^[a-zA-Z_][a-zA-Z0-9_-]*:)", workflow, re.S | re.M)
    assert match, "工作流缺少顶层 on: 块"
    return match.group(1)


def _paths(block: str) -> list[str]:
    return re.findall(r"^\s+- '([^']+)'", block, re.M)


def test_deploy_has_no_push_to_main() -> None:
    """生产工作流不能有 push 到 main 的触发（含 paths 白名单）。"""
    on_block = _on_block(DEPLOY)
    assert "workflow_dispatch:" in on_block
    assert "branches:" not in on_block
    assert "paths:" not in on_block
    push = re.search(r"^  push:\n(.*?)(?=^  \S)", on_block, re.S | re.M)
    if push is not None:
        # 允许的 push 只有 release-* tag，不允许分支触发。
        assert "tags:" in push.group(1)
        assert "release-*" in push.group(1)
        assert _paths(push.group(1)) == ["release-*"]


def test_deploy_is_manual_one_operation_and_audited() -> None:
    """生产发布有两个一次操作入口：workflow_dispatch 的 ref 输入 + release-* tag。"""
    on_block = _on_block(DEPLOY)
    assert "ref:" in on_block
    assert "default: 'main'" in on_block
    assert "note:" in on_block
    # 触发方式决定 checkout 的 ref：按钮用 inputs.ref，tag 用触发 tag。
    assert "inputs.ref || github.ref" in DEPLOY
    # 发布目标必须在 main 历史里（防误发分支 / 支持回滚到旧 tag）。
    assert "merge-base --is-ancestor HEAD origin/main" in DEPLOY
    # 生产部署记录到 production environment，URL 可直接点开线上。
    assert "name: production" in DEPLOY
    assert f"url: {PRODUCTION_URL}" in DEPLOY
    # 生产发布串行化且不互相取消。
    assert "group: deploy-production" in DEPLOY
    assert "cancel-in-progress: false" in DEPLOY


def test_deploy_only_uploads_production() -> None:
    """生产工作流只调用生产部署任务（pixi run deploy）。"""
    assert re.search(r"pixi run deploy(?![:\w])", DEPLOY)


def test_pixi_deploy_task_targets_main_branch() -> None:
    """部署任务走 pixi，分支固定为 main（生产）。"""
    tasks = PIXI["tasks"]
    assert "--branch=main" in tasks["deploy"]["cmd"]
    assert "--project-name=gg4py-gallery" in tasks["deploy"]["cmd"]


def test_deployment_doc_covers_release_and_rollback() -> None:
    """文档写清一次上线操作与两种回滚方式，且不会误导成 push 即上线。"""
    assert "自动部署（push main 且命中白名单即上线）" not in DEPLOYMENT_DOC
    assert "release-*" in DEPLOYMENT_DOC
    assert "Rollback to this deployment" in DEPLOYMENT_DOC
    assert "只由人触发" in DEPLOYMENT_DOC