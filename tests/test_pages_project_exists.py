"""`src/build/pages_project_exists.py` 的单测：项目存在性探测的三档退出码。

这个脚本是部署流水线的第一道判断，判错会让 CI 去重复创建已存在的 Pages
项目、进而让整条部署失败——所以它的输入结构必须按 wrangler 的**真实输出**
来测，不能按我们以为的 API 结构来测。

wrangler 4.171.0 的 `pages project list --json` 输出的是表格列名
（`"Project Name"`），不是 REST API 的 `name` 字段。这组用例同时覆盖两者，
以免上游改结构时这里静默失效。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "build"))

import pages_project_exists  # noqa: E402

#: wrangler 4.171.0 `pages project list --json` 的真实结构（列名即键）。
WRANGLER_EXISTING = json.dumps(
    [
        {
            "Project Name": "gg4py-gallery",
            "Project Domains": "gg4py-gallery.pages.dev",
            "Git Provider": "No",
            "Last Modified": "2026-12-06T18:00:00.000Z",
        }
    ]
)

#: 别的项目——不能因为「列表非空」就判定目标存在。
WRANGLER_OTHER = json.dumps(
    [
        {
            "Project Name": "webapp-picks",
            "Project Domains": "webapp-picks.pages.dev",
            "Git Provider": "Yes",
            "Last Modified": "2026-12-01T10:00:00.000Z",
        }
    ]
)


def _run(monkeypatch: pytest.MonkeyPatch, stdout: str) -> int:
    """用给定的 wrangler stdout 跑一次 main()，返回退出码。"""

    def fake_run(*_args, **_kwargs) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(pages_project_exists.subprocess, "run", fake_run)
    return pages_project_exists.main()


def test_existing_project_returns_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """真实结构里目标项目存在 → 0（回归：曾因读 `name` 而误判为不存在）。"""
    assert _run(monkeypatch, WRANGLER_EXISTING) == 0


def test_empty_list_returns_1(monkeypatch: pytest.MonkeyPatch) -> None:
    """空列表 → 1，调用方据此创建项目。"""
    assert _run(monkeypatch, "[]") == 1


def test_other_project_returns_1(monkeypatch: pytest.MonkeyPatch) -> None:
    """列表非空但没有目标项目 → 1，不能误判成已存在。"""
    assert _run(monkeypatch, WRANGLER_OTHER) == 1


def test_api_shaped_name_still_works(monkeypatch: pytest.MonkeyPatch) -> None:
    """`name` 兜底：上游若改回 API 结构，仍能判对。"""
    payload = json.dumps([{"name": "gg4py-gallery"}])
    assert _run(monkeypatch, payload) == 0


def test_wrapped_result_object(monkeypatch: pytest.MonkeyPatch) -> None:
    """包一层 `{"result": [...]}` 也能解析。"""
    payload = json.dumps({"result": [{"Project Name": "gg4py-gallery"}]})
    assert _run(monkeypatch, payload) == 0


def test_non_json_returns_2(monkeypatch: pytest.MonkeyPatch) -> None:
    """输出不是 JSON → 2（查询失败），不能当成「项目不存在」去建项目。"""
    assert _run(monkeypatch, "wrangler: something went wrong") == 2


def test_command_failure_returns_2(monkeypatch: pytest.MonkeyPatch) -> None:
    """wrangler 非零退出（缺凭据、网络）→ 2。"""

    def fake_run(*_args, **_kwargs):
        raise subprocess.CalledProcessError(
            returncode=1, cmd="wrangler", output="", stderr="In a non-interactive environment..."
        )

    monkeypatch.setattr(pages_project_exists.subprocess, "run", fake_run)
    assert pages_project_exists.main() == 2
