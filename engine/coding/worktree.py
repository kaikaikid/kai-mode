"""git worktree 生命周期：建、删、查。"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .state import coding_dir, repo_root


def _git(*args: str, cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd or repo_root()),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=check,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def worktree_path(run_id: str, root: Path | None = None) -> Path:
    return coding_dir(root) / "worktrees" / run_id


# 分支前缀**正本**：执行内核产出的 run 分支只有这一种形态，别处一律不许再写字面量。
# 看板侧的前缀表（board/skills/board/boarddata/sources/worktrees.py 的
# DEFAULT_BRANCH_PREFIXES）与技能说明里的默认值必须跟着这里走，
# 由 scripts/tests/test_branch_naming.py 守住——改一处漏一处会直接红。
BRANCH_PREFIX = "run-"

# 老仓库残留前缀：只用于读回收口（老 run 还要能 merge 回来），内核不再新建。
LEGACY_BRANCH_PREFIXES = ("travel/",)


def branch_name(run_id: str) -> str:
    return f"{BRANCH_PREFIX}{run_id}"


def merge_subject(run_id: str) -> str:
    """合并提交标题；与分支名同源，不许另抄一份前缀。"""
    return f"merge {branch_name(run_id)}"


def resolve_branch(run_id: str, root: Path | None = None) -> str:
    """现行 run-<run_id>；老仓库残留的 travel/<run_id> 仍可按存在者读。"""
    root = root or repo_root()
    cur = branch_name(run_id)
    if _git("rev-parse", "--verify", "--quiet", cur, cwd=root, check=False).returncode == 0:
        return cur
    for prefix in LEGACY_BRANCH_PREFIXES:
        legacy = f"{prefix}{run_id}"
        if _git("rev-parse", "--verify", "--quiet", legacy, cwd=root, check=False).returncode == 0:
            return legacy
    return cur


def base_branch(root: Path | None = None) -> str:
    r = _git("symbolic-ref", "--short", "HEAD", cwd=root, check=False)
    return r.stdout.strip() or "main"


def create(run_id: str, base: str | None = None, root: Path | None = None) -> Path:
    root = root or repo_root()
    path = worktree_path(run_id, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    base = base or base_branch(root)
    _git("worktree", "add", "-b", branch_name(run_id), str(path), base, cwd=root)
    return path


def remove(run_id: str, root: Path | None = None, force: bool = True) -> None:
    root = root or repo_root()
    path = worktree_path(run_id, root)
    args = ["worktree", "remove", str(path)]
    if force:
        args.append("--force")
    _git(*args, cwd=root, check=False)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    _git("branch", "-D", resolve_branch(run_id, root), cwd=root, check=False)


def exists(run_id: str, root: Path | None = None) -> bool:
    return worktree_path(run_id, root).exists()


def changed_files(run_id: str, base: str, root: Path | None = None) -> list[str]:
    """相对 merge-base 的改动文件。"""
    root = root or repo_root()
    wt = worktree_path(run_id, root)
    if not wt.exists():
        return []
    mb = _git("merge-base", base, resolve_branch(run_id, root), cwd=root, check=False).stdout.strip()
    if not mb:
        return []
    r = _git("diff", "--name-only", mb, "HEAD", cwd=wt, check=False)
    files = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    # 未提交的改动也算
    r2 = _git("status", "--porcelain", cwd=wt, check=False)
    for ln in r2.stdout.splitlines():
        p = ln[3:].strip()
        if p and p not in files:
            files.append(p)
    return files


def merge(run_id: str, base: str, root: Path | None = None) -> tuple[bool, str]:
    """在主干合并 run 分支。返回 (ok, message)。"""
    root = root or repo_root()
    r = _git("merge", "--no-ff", "-m", merge_subject(run_id), branch_name(run_id), cwd=root, check=False)
    if r.returncode != 0:
        _git("merge", "--abort", cwd=root, check=False)
        return False, (r.stderr or r.stdout).strip()[:500]
    return True, "merged"


def remote_head_sha(base: str, root: Path | None = None) -> str:
    """直接问远端 base 分支当前指向，拿不到返回空串。

    走 ls-remote 而不是 fetch + rev-parse origin/base：本地 remote-tracking ref
    在个别临时目录路径下写不落盘（update-ref 静默不生效），会给出假阴性。
    """
    root = root or repo_root()
    r = _git("ls-remote", "--heads", "origin", base, cwd=root, check=False)
    if r.returncode != 0:
        return ""
    want = f"refs/heads/{base}"
    for line in (r.stdout or "").splitlines():
        sha, _, ref = line.partition("\t")
        if ref.strip() == want:
            return sha.strip()
    return ""


def push_matches_remote(base: str, root: Path | None = None) -> bool:
    """push 退出码不可信时的对账：本地 base 与远端 base 指向同一提交才算真推上去了。"""
    root = root or repo_root()
    local = _git("rev-parse", "--verify", base, cwd=root, check=False).stdout.strip()
    return bool(local) and local == remote_head_sha(base, root)


def ship(run_id: str, base: str, root: Path | None = None,
         finish_cmd: str | None = None) -> tuple[bool, str]:
    """发货：切到 base → 合并 run 分支 → 跑收尾门 → push。

    全程脚本化，失败一律返回 (False, 原因)，由调用方转 blocked 叫醒人。
    幂等：run 分支已合入 base 则直接跳过 merge，不重复跑收尾门/push。
    """
    root = root or repo_root()
    br = resolve_branch(run_id, root)
    # 幂等键：run 分支 HEAD 已是 base 祖先 => 上次发货已生效，只补 push
    anc = _git("merge-base", "--is-ancestor", br, base, cwd=root, check=False)
    already_merged = (anc.returncode == 0)
    if _git("rev-parse", "--verify", "--quiet", br, cwd=root, check=False).returncode != 0:
        # 分支引用已不在（并后清理／接力丢分支）：merge/rebase 都无从谈起，
        # 按「已发货」收账——只补收尾外的 push，不再卡 run。
        already_merged = True
    # 只拦「已跟踪文件的改动」；untracked（如 tasks.json / 配置）不阻塞发货。
    porc = _git("status", "--porcelain", cwd=root, check=False).stdout
    tracked_dirty = [ln for ln in porc.splitlines() if ln.strip() and not ln.startswith("??")]
    if tracked_dirty:
        return False, "root has tracked changes; commit or stash first: " + " | ".join(tracked_dirty[:5])
    cur = base_branch(root)
    if cur != base:
        r = _git("checkout", base, cwd=root, check=False)
        if r.returncode != 0:
            return False, f"checkout {base} failed: {(r.stderr or r.stdout).strip()[:300]}"
    if not already_merged:
        r = _git("merge", "--no-ff", "-m", merge_subject(run_id), br, cwd=root, check=False)
        if r.returncode != 0:
            _git("merge", "--abort", cwd=root, check=False)
            # 自动 rebase 一次：把 run 分支 rebase 到 base 上再重试合并
            wt = worktree_path(run_id, root)
            rebased = False
            if wt.exists():
                rb = _git("rebase", base, cwd=wt, check=False)
                if rb.returncode == 0:
                    rebased = True
                    r = _git("merge", "--no-ff", "-m", merge_subject(run_id), br, cwd=root, check=False)
                    if r.returncode != 0:
                        _git("merge", "--abort", cwd=root, check=False)
                        return False, f"merge conflict after rebase: {(r.stderr or r.stdout).strip()[:400]}"
                else:
                    _git("rebase", "--abort", cwd=wt, check=False)
            if not rebased:
                return False, f"merge conflict (rebase failed): {(r.stderr or r.stdout).strip()[:400]}"
    if finish_cmd and not already_merged:
        import subprocess as _sp
        g = _sp.run(finish_cmd, shell=True, cwd=str(root), capture_output=True, text=True,
                    encoding="utf-8", errors="replace")
        if g.returncode != 0:
            return False, f"finish gate failed (rc={g.returncode}): {(g.stdout + g.stderr).strip()[:400]}"
    remotes = _git("remote", cwd=root, check=False).stdout.split()
    push_note = ""
    if "origin" in remotes:
        p = _git("push", "origin", base, cwd=root, check=False)
        if p.returncode != 0:
            # 退出码会假阴性（收尾门／钩子输出大、网络抖动）：fetch 后 rev-parse 对账，
            # refs 实际一致就按推送成功收账，refs 真没到才判失败。
            if not push_matches_remote(base, root):
                return False, f"push origin {base} failed: {(p.stderr or p.stdout).strip()[:400]}"
            push_note = (f"push rc={p.returncode} but origin/{base} matches local "
                         "(verified via rev-parse); ")
    # 尽量把工作区恢复到来之前的分支，减少对用户的干扰
    if cur != base:
        _git("checkout", cur, cwd=root, check=False)
    return True, (push_note + "shipped") if push_note else "shipped"
