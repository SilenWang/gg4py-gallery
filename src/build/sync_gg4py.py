"""`pixi run sync:gg4py`：把钉到 GG4PY_REV 的内核检出到 `.cache/gg4py`。

`GG4PY_REV` 接受两种钉法：

- release tag（形如 `v0.1.2`）：发布后唯一推荐的钉法，tag 是人读得懂的发布点；
- 40 位 commit SHA：仅用于「发布前要消费已合入的 main」的阶段（SIL-1356 的
  gallery 迁移需要 stage 1/2 的 `load_dataset`，但内核还没有新的 release tag）。
  发布后应换回 tag。

- 默认从 `GG4PY_REPO` 克隆，或增量 fetch 该 tag / commit 后 checkout；
- `GG4PY_SRC=../gg4py` 直接使用别人的检出（不复制、不移动）；
- 检出后校验 HEAD：必须等于 tag 指向的 commit 或 pin 的 commit。开发中确实要跑
  别的版本时，显式设置 `GG4PY_ALLOW_DRIFT=1`（会打印警告，不影响产物口径）。
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "gg4py"
#: 允许的钉法：release tag（首选）或 40 位 commit SHA（发布前临时钉 main）。
RELEASE_TAG = re.compile(r"^v\d+\.\d+\.\d+$")
COMMIT_PIN = re.compile(r"^[0-9a-f]{40}$")


def run(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        args, cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def rev_of(repo: Path) -> str:
    return run("git", "-C", str(repo), "rev-parse", "HEAD")


def tag_commit(repo: Path, tag: str) -> str | None:
    """tag 指向的 commit；本地没有这个 tag 时返回 None。"""
    result = subprocess.run(
        ("git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}"),
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def is_commit_pin(rev: str) -> bool:
    """是否 40 位 commit SHA 钉法（SIL-1356：发布前临时钉已合入的 main）。"""
    return bool(COMMIT_PIN.fullmatch(rev))


def fetch_commit(repo: Path, commit: str) -> None:
    """把远端 commit 取到本地（GitHub 允许按完整 SHA fetch）。"""
    result = subprocess.run(
        ("git", "-C", str(repo), "fetch", "--quiet", "origin", commit),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip()
        raise SystemExit(f"拉取 commit {commit} 失败（{repo}）：{message}")


def fetch_tag(repo: Path, tag: str) -> None:
    """把远端的这个 tag 同步到本地：tag 重打时也要跟上。"""
    ref = f"refs/tags/{tag}"
    result = subprocess.run(
        ("git", "-C", str(repo), "fetch", "--quiet", "--force", "origin", f"+{ref}:{ref}"),
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return
    message = (result.stderr or result.stdout).strip()
    if tag_commit(repo, tag) is None:
        raise SystemExit(f"拉取 {ref} 失败（{repo}）：{message}")
    print(f"警告：拉取 {ref} 失败，继续使用本地已有的 tag：{message}", file=sys.stderr)


def ensure_checkout(repo_url: str, rev: str) -> Path:
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        print(f"克隆 {repo_url} → {CACHE.relative_to(ROOT)}")
        run("git", "clone", "--quiet", "--filter=blob:none", repo_url, str(CACHE))

    if is_commit_pin(rev):
        present = subprocess.run(
            ("git", "-C", str(CACHE), "cat-file", "-e", f"{rev}^{{commit}}"),
            capture_output=True,
        )
        if present.returncode != 0:
            fetch_commit(CACHE, rev)
        target = rev
    else:
        fetch_tag(CACHE, rev)
        target = tag_commit(CACHE, rev)
        if target is None:
            raise SystemExit(f"{CACHE} 里没有 release tag {rev}（{repo_url}）")
    if rev_of(CACHE) != target:
        print(f"检出 {rev}（{target[:12]}）")
        run("git", "-C", str(CACHE), "checkout", "--quiet", "--detach", target)
    return CACHE


def main() -> int:
    rev = os.environ.get("GG4PY_REV", "").strip()
    if not rev:
        print("GG4PY_REV 未设置（应由 pixi.toml 的 activation.env 提供）", file=sys.stderr)
        return 1
    if not (RELEASE_TAG.fullmatch(rev) or is_commit_pin(rev)):
        print(
            f"GG4PY_REV={rev!r} 不是 release tag（v0.1.1）或 40 位 commit SHA；"
            "不接受分支名 / 短 SHA（SIL-1174 / SIL-1356）",
            file=sys.stderr,
        )
        return 1

    override = os.environ.get("GG4PY_SRC", "").strip()
    repo = Path(override).expanduser().resolve() if override else ensure_checkout(
        os.environ.get("GG4PY_REPO", "https://github.com/SilenWang/gg4py"), rev
    )

    if not (repo / "src" / "ggcore").is_dir():
        print(f"{repo} 不是 gg4py 检出（缺 src/ggcore）", file=sys.stderr)
        return 1

    if is_commit_pin(rev):
        target = rev
        if target != rev_of(repo) and subprocess.run(
            ("git", "-C", str(repo), "cat-file", "-e", f"{rev}^{{commit}}"),
            capture_output=True,
        ).returncode != 0:
            print(f"{repo} 里没有 commit {rev}（先 fetch）", file=sys.stderr)
            return 1
    else:
        target = tag_commit(repo, rev)
        if target is None:
            fetch_tag(repo, rev)
            target = tag_commit(repo, rev)
        if target is None:
            print(f"{repo} 里没有 release tag {rev}", file=sys.stderr)
            return 1

    head = rev_of(repo)
    if head != target:
        message = f"内核检出在 {head[:12]}，要求 {rev}（{target[:12]}）（{repo}）"
        if os.environ.get("GG4PY_ALLOW_DRIFT") == "1":
            print(f"警告：{message}；GG4PY_ALLOW_DRIFT=1，继续。")
        else:
            print(message, file=sys.stderr)
            return 1

    docs = repo / "docs" / "cases"
    cases = sorted(p for p in docs.iterdir() if (p / "meta.toml").is_file())
    label = "commit" if is_commit_pin(rev) else "tag"
    print(
        f"内核 {label} {rev}（{target[:12]}） · "
        f"{repo.relative_to(ROOT) if repo.is_relative_to(ROOT) else repo} · {len(cases)} cases"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
