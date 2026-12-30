"""发布链路改造（SIL-1448）的配置契约测试。

守的是「合入只更新预发，生产只由人触发」这条边界：任何一次改动不小心把
`push main` 重新接回生产、或者把预发改成写生产分支，这组用例就会红。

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
PREVIEW = (WORKFLOWS / "preview.yml").read_text(encoding="utf-8")
PIXI = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
DEPLOYMENT_DOC = (ROOT / "docs" / "deployment.md").read_text(encoding="utf-8")

STAGING_URL = "https://staging.gg4py-gallery.pages.dev"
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
    """生产工作流只调用生产任务，不能误用预发任务。"""
    assert re.search(r"pixi run deploy(?![:\w])", DEPLOY)
    assert "pixi run deploy:preview" not in DEPLOY


def test_preview_triggers_on_main_build_inputs() -> None:
    """预发由 push main 的构建输入白名单触发，是合入后的统一审核入口。"""
    on_block = _on_block(PREVIEW)
    push = re.search(r"^  push:\n(.*?)(?=^  \S)", on_block, re.S | re.M)
    assert push, "preview.yml 缺少 push 触发"
    block = push.group(1)
    assert "branches: [main]" in block
    paths = _paths(block)
    for required in (
        "src/**",
        "web/**",
        "functions/**",
        "docs/cases/**",
        "docs/guides/**",
        "pixi.toml",
        "pixi.lock",
        "package.json",
        "tsconfig.json",
        ".github/workflows/preview.yml",
    ):
        assert required in paths, f"preview.yml 白名单漏了构建输入：{required}"
    assert "workflow_dispatch:" in on_block
    assert "release-*" not in on_block


def test_preview_never_touches_production() -> None:
    """预发只发 staging 分支，不能出现 --branch=main 或生产 deploy 任务。"""
    assert re.search(r"pixi run deploy:preview(?![:\w])", PREVIEW)
    assert not re.search(r"pixi run deploy(?![:\w])", PREVIEW)
    assert "--branch=main" not in PREVIEW
    assert f"url: {STAGING_URL}" in PREVIEW
    assert "name: staging" in PREVIEW
    # 预发也过预算闸门与冒烟，别把坏产物留到生产才暴露。
    assert "pixi run bytes:check" in PREVIEW
    assert "staging.gg4py-gallery.pages.dev" in PREVIEW
    assert '"protocolVersion"' in PREVIEW


def test_pixi_tasks_target_right_branch() -> None:
    """两个部署任务都走 pixi，分支固定：deploy=main，deploy:preview=staging。"""
    tasks = PIXI["tasks"]
    assert "--branch=main" in tasks["deploy"]["cmd"]
    assert "--branch=staging" in tasks["deploy:preview"]["cmd"]
    for task in ("deploy", "deploy:preview"):
        assert "--project-name=gg4py-gallery" in tasks[task]["cmd"]


def test_deployment_doc_covers_review_and_rollback() -> None:
    """文档写清审核入口（staging）、一次上线操作与两种回滚方式。"""
    assert "自动部署（push main 且命中白名单即上线）" not in DEPLOYMENT_DOC
    assert STAGING_URL in DEPLOYMENT_DOC
    assert "release-*" in DEPLOYMENT_DOC
    assert "Rollback to this deployment" in DEPLOYMENT_DOC
    assert "只由人触发" in DEPLOYMENT_DOC
