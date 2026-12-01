"""`pixi run sync:gg4py`：把内核钉到 GG4PY_REV 的检出放到 `.cache/gg4py`。

- 默认从 `GG4PY_REPO` 克隆（浅取该 commit），或在已有检出上 fetch + checkout；
- `GG4PY_SRC=../gg4py` 直接使用别人的检出（不复制、不移动）；
- 检出后校验 HEAD：构建只接受 `GG4PY_REV`。开发中确实要跑别的版本时，
  显式设置 `GG4PY_ALLOW_DRIFT=1`（会打印警告，不影响产物口径）。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache" / "gg4py"


def run(*args: str, cwd: Path | None = None) -> str:
    result = subprocess.run(
        args, cwd=cwd, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def rev_of(repo: Path) -> str:
    return run("git", "-C", str(repo), "rev-parse", "HEAD")


def ensure_checkout(repo_url: str, rev: str) -> Path:
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        print(f"克隆 {repo_url} → {CACHE.relative_to(ROOT)}")
        run("git", "clone", "--quiet", "--filter=blob:none", repo_url, str(CACHE))

    try:
        run("git", "-C", str(CACHE), "cat-file", "-e", f"{rev}^{{commit}}")
    except subprocess.CalledProcessError:
        print(f"拉取 {rev}")
        run("git", "-C", str(CACHE), "fetch", "--quiet", "origin", rev)

    if rev_of(CACHE) != rev:
        run("git", "-C", str(CACHE), "checkout", "--quiet", "--detach", rev)
    return CACHE


def main() -> int:
    rev = os.environ.get("GG4PY_REV", "").strip()
    if not rev:
        print("GG4PY_REV 未设置（应由 pixi.toml 的 activation.env 提供）", file=sys.stderr)
        return 1

    override = os.environ.get("GG4PY_SRC", "").strip()
    repo = Path(override).expanduser().resolve() if override else ensure_checkout(
        os.environ.get("GG4PY_REPO", "https://github.com/SilenWang/gg4py"), rev
    )

    if not (repo / "src" / "ggcore").is_dir():
        print(f"{repo} 不是 gg4py 检出（缺 src/ggcore）", file=sys.stderr)
        return 1

    head = rev_of(repo)
    if head != rev:
        message = f"内核检出在 {head[:12]}，要求 {rev[:12]}（{repo}）"
        if os.environ.get("GG4PY_ALLOW_DRIFT") == "1":
            print(f"警告：{message}；GG4PY_ALLOW_DRIFT=1，继续。")
        else:
            print(message, file=sys.stderr)
            return 1

    docs = repo / "docs" / "cases"
    cases = sorted(p for p in docs.iterdir() if (p / "meta.toml").is_file())
    print(f"内核 {rev[:12]} · {repo.relative_to(ROOT) if repo.is_relative_to(ROOT) else repo} · {len(cases)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
