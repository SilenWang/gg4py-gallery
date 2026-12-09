"""`pixi run sync:gg4py`：把钉到 GG4PY_REV 的 release tag 检出到 `.cache/gg4py`。

`GG4PY_REV` 只接受 gg4py 的 release tag（形如 `v0.1.1`），不再接受裸 commit：
tag 是人读得懂的发布点，升级时换一个 tag 即可。tag 指向的 commit 每次由 git 解析，
只用于校验检出与溯源（`pixi.toml` 注释里记一份），不作为钉值
（见 `docs/technical-plan.md` §7）。

- 默认从 `GG4PY_REPO` 克隆（浅取），或增量 fetch 该 tag 后 checkout；
- `GG4PY_SRC=../gg4py` 直接使用别人的检出（不复制、不移动）；
- 检出后校验 HEAD：必须等于 tag 指向的 commit。开发中确实要跑别的版本时，
  显式设置 `GG4PY_ALLOW_DRIFT=1`（会打印警告，不影响产物口径）。
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "gg4py"
#: 唯一允许的钉法：gg4py 的 release tag。裸 SHA 在这里直接拒绝（SIL-1174）。
RELEASE_TAG = re.compile(r"^v\d+\.\d+\.\d+$")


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


def ensure_checkout(repo_url: str, tag: str) -> Path:
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        print(f"克隆 {repo_url} → {CACHE.relative_to(ROOT)}")
        run("git", "clone", "--quiet", "--filter=blob:none", repo_url, str(CACHE))

    fetch_tag(CACHE, tag)
    target = tag_commit(CACHE, tag)
    if target is None:
        raise SystemExit(f"{CACHE} 里没有 release tag {tag}（{repo_url}）")
    if rev_of(CACHE) != target:
        print(f"检出 {tag}（{target[:12]}）")
        run("git", "-C", str(CACHE), "checkout", "--quiet", "--detach", target)
    return CACHE


def main() -> int:
    rev = os.environ.get("GG4PY_REV", "").strip()
    if not rev:
        print("GG4PY_REV 未设置（应由 pixi.toml 的 activation.env 提供）", file=sys.stderr)
        return 1
    if not RELEASE_TAG.fullmatch(rev):
        print(
            f"GG4PY_REV={rev!r} 不是 release tag：只接受形如 v0.1.1 的 tag，不再钉 commit（SIL-1174）",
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
    print(
        f"内核 {rev}（{target[:12]}） · "
        f"{repo.relative_to(ROOT) if repo.is_relative_to(ROOT) else repo} · {len(cases)} cases"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
