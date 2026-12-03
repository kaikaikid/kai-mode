"""发货 effects/receipt seam（R3）：状态推进只产出 effect，副作用归 shipping 所有。

之前 `cli.advance()` 与 `cmd_gate(g2)` 在推进状态的同一函数里直接
merge/push/关票/删工作树：push 成功后保存 state 前崩溃，本地仍 pending；
人工 gate 与 autopilot 各有一套发货路径，dirty 策略与代提交行为会漂移。

现在：
- `plan_ship(s)` 纯函数：closing＋g2 pending 才产出 effect，不碰 IO；
- `execute_ship(s, root, deps)` 执行 IO（dirty 检查、代提交、merge、收尾门、
  push 对账、关票、cleanup），返回 receipt（含部分成功），不改状态；
- `apply_receipt(s, receipt)` 纯状态跃迁：写 `s["ship"]`、gates/phase/resume
  与 ship_failed 事件，不碰 git/gh/删树；
- `apply_plan(s, effect, root, deps)`＝execute＋apply，一次收口。

G2 语义不变：成功→done＋g2 approved＋删树；失败→blocked＋ship_failed。
`deps` 可注入，做部分成功/恢复的单测时不碰真 git。
"""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any

from . import release_verification
from . import state as st
from . import worktree

ISSUE_RE = re.compile(r"https?://github\.com/[\w.-]+/[\w.-]+/issues/(\d+)|(?<![\w#])#(\d+)")


def _issue_number(text: str) -> str | None:
    m = ISSUE_RE.search(text or "")
    if not m:
        return None
    return m.group(1) or m.group(2)


# ---------------------------------------------------------------------------
# 默认 deps：真实 IO（行为与旧 cli._ship / worktree.ship 一致）


def _coding_config(root: Path) -> dict[str, Any]:
    """收尾门配置：`.coding/config.json` 的 finish_cmd，缺省看项目实例。"""
    import json as _json

    p = st.coding_dir(root) / "config.json"
    cfg: dict[str, Any] = {}
    if p.exists():
        try:
            cfg = _json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    if not cfg.get("finish_cmd"):
        inst = root / ".ai" / "kai-mode.project.json"
        if inst.exists():
            try:
                gates = (_json.loads(inst.read_text(encoding="utf-8")) or {}).get("gates") or {}
                if gates.get("finish_cmd"):
                    cfg["finish_cmd"] = gates["finish_cmd"]
            except Exception:
                pass
    return cfg


def finish_cmd(root: Path) -> str | None:
    """收尾门命令；无配置返回 None（跳过，不报错）。"""
    return _coding_config(root).get("finish_cmd")


def _tracked_dirty(root: Path) -> list[str]:
    """主树已跟踪改动（untracked 不拦，与旧行为一致）。"""
    porc = worktree._git("status", "--porcelain", cwd=root, check=False).stdout
    return [ln for ln in porc.splitlines() if ln.strip() and not ln.startswith("??")]


def _worktree_status(wt: str) -> list[str]:
    porc = worktree._git("status", "--porcelain", cwd=wt, check=False).stdout
    return [ln for ln in porc.splitlines() if ln.strip()]


def _commit_on_behalf(wt: str, s: dict[str, Any]) -> tuple[bool, str]:
    """no_commit 票面：内核代提交；事件由 execute_ship 只写 receipt。"""
    add = worktree._git("add", "-A", cwd=wt, check=False)
    cmt = worktree._git("commit", "-m",
                        f"chore({worktree.branch_name(s['run_id'])}): kernel commit on behalf "
                        "of no-commit ticket", cwd=wt, check=False)
    if add.returncode != 0 or cmt.returncode != 0:
        return False, ("no-commit ticket: kernel commit on behalf failed: "
                       + ((cmt.stderr or cmt.stdout).strip()[:300] or "unknown git error"))
    return True, "committed on behalf"


def _merge(s: dict[str, Any], root: Path) -> tuple[bool, str]:
    """合并 run 分支到 base：冲突自动 rebase 一次再试（旧 worktree.ship 行为）。"""
    run_id = s["run_id"]
    base = s.get("base_branch") or "main"
    br = worktree.resolve_branch(run_id, root)
    anc = worktree._git("merge-base", "--is-ancestor", br, base, cwd=root, check=False)
    already_merged = (anc.returncode == 0)
    if worktree._git("rev-parse", "--verify", "--quiet", br, cwd=root, check=False).returncode != 0:
        # 分支引用已不在（并后清理／接力丢分支）：按已发货收账，只补 push。
        already_merged = True
    if already_merged:
        return True, "already merged"
    cur = worktree._git("symbolic-ref", "--short", "HEAD", cwd=root, check=False).stdout.strip() or base
    if cur != base:
        r = worktree._git("checkout", base, cwd=root, check=False)
        if r.returncode != 0:
            return False, f"checkout {base} failed: {(r.stderr or r.stdout).strip()[:300]}"
    r = worktree._git("merge", "--no-ff", "-m", worktree.merge_subject(run_id), br,
                      cwd=root, check=False)
    if r.returncode != 0:
        worktree._git("merge", "--abort", cwd=root, check=False)
        wt = worktree.worktree_path(run_id, root)
        rebased = False
        if wt.exists():
            rb = worktree._git("rebase", base, cwd=wt, check=False)
            if rb.returncode == 0:
                rebased = True
                r = worktree._git("merge", "--no-ff", "-m", worktree.merge_subject(run_id),
                                  br, cwd=root, check=False)
                if r.returncode != 0:
                    worktree._git("merge", "--abort", cwd=root, check=False)
                    return False, f"merge conflict after rebase: {(r.stderr or r.stdout).strip()[:400]}"
            else:
                worktree._git("rebase", "--abort", cwd=wt, check=False)
        if not rebased:
            return False, f"merge conflict (rebase failed): {(r.stderr or r.stdout).strip()[:400]}"
    if cur != base:
        worktree._git("checkout", cur, cwd=root, check=False)
    return True, "merged"


def _finish(cmd: str, root: Path) -> tuple[bool, str]:
    import subprocess as _sp

    g = _sp.run(cmd, shell=True, cwd=str(root), capture_output=True, text=True,
                encoding="utf-8", errors="replace")
    if g.returncode != 0:
        return False, f"finish gate failed (rc={g.returncode}): {(g.stdout + g.stderr).strip()[:400]}"
    return True, "finish ok"


def _push(base: str, root: Path) -> tuple[bool, str]:
    """push＋对账：退出码假阴性时 fetch 后 rev-parse 对账（旧行为）。"""
    remotes = worktree._git("remote", cwd=root, check=False).stdout.split()
    if "origin" not in remotes:
        return True, "shipped (no origin)"
    p = worktree._git("push", "origin", base, cwd=root, check=False)
    if p.returncode != 0:
        if not worktree.push_matches_remote(base, root):
            return False, f"push origin {base} failed: {(p.stderr or p.stdout).strip()[:400]}"
        note = (f"push rc={p.returncode} but origin/{base} matches local "
                "(verified via rev-parse); ")
        return True, note + "shipped"
    return True, "shipped"


def _close_issue(s: dict[str, Any], root: Path) -> tuple[bool, str]:
    """从 issue 文本自动识别票号并关票；识别不到就跳过，不阻塞发货。"""
    num = _issue_number(s.get("issue", ""))
    if not num:
        return False, "no issue reference"
    try:
        import subprocess as _sp
        r = _sp.run(["gh", "issue", "close", num, "--comment",
                     f"Shipped by fleet run {s.get('run_id')} (autopilot)."],
                    cwd=str(root), capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=30, creationflags=getattr(_sp, "CREATE_NO_WINDOW", 0))
        if r.returncode != 0:
            return False, (r.stderr or r.stdout).strip()[:300]
        return True, f"closed #{num}"
    except Exception as e:
        return False, str(e)


def _cleanup(s: dict[str, Any], root: Path) -> bool:
    """发货成功后删工作树＋run 分支（旧 advance/cmd_gate 行为）。"""
    worktree.remove(s["run_id"], root)
    return True


def _default_deps() -> dict[str, Any]:
    return {
        "tracked_dirty": _tracked_dirty,
        "worktree_status": _worktree_status,
        "commit_on_behalf": _commit_on_behalf,
        "merge": _merge,
        "finish": _finish,
        "push": _push,
        "close_issue": _close_issue,
        "cleanup": _cleanup,
        "release_verify": release_verification.verify,
    }


# ---------------------------------------------------------------------------
# seam：plan → execute → apply


def plan_ship(s: dict[str, Any]) -> dict[str, Any] | None:
    """纯状态判断：在发货点（closing＋g2 未被拒绝）才产出发货 effect；不碰 IO。

    g2 pending（autopilot 自批前）与 approved（人工 gate 已批，cmd_gate 先批
    后发）都算在点上；授权（autopilot/can_ship 或人工 approve）由调用方判定，
    effect 只携带事实：op/run_id/base。调用方（advance 走 autopilot＋can_ship，
    cmd_gate 走人工 approve）各按自己的门决定执不执行。
    """
    if s.get("phase") == "closing" and s.get("gates", {}).get("g2") in ("pending", "approved"):
        return {"op": "ship", "run_id": s.get("run_id"),
                "base": s.get("base_branch") or "main"}
    return None


def _receipt(ok: bool, message: str, steps: dict[str, Any]) -> dict[str, Any]:
    return {"ok": ok, "message": message, "steps": steps, "at": time.time()}


def execute_ship(s: dict[str, Any], root: Path | str, *,
                 deps: dict[str, Any] | None = None) -> dict[str, Any]:
    """执行发货 IO，返回 receipt；不改 state（状态跃迁归 apply_receipt）。

    部分成功如实记录：merge 成功但 push 失败 → ok False，steps 保留
    merged True／pushed False；cleanup 只在全成功后做，不删树。
    重试幂等：上次 receipt 已 merged，本次跳过 merge（merge_skipped）。
    """
    d = _default_deps()
    if deps:
        d.update(deps)
    root = Path(root)
    steps: dict[str, Any] = {}

    # 0. 人工与 autopilot 共用的唯一 preflight：在任何 git/gh/删树副作用之前。
    release = d["release_verify"](root)
    steps["release_verification"] = release
    if release.get("decision") == "block":
        return _receipt(False, "local release gate blocked shipping: "
                        + (release.get("stderr") or "verification failed"), steps)

    # 1. 主树已跟踪改动不可丢：merge 会动主树，先拦。
    dirty = d["tracked_dirty"](root)
    steps["checked_root"] = True
    if dirty:
        return _receipt(False, "root has tracked changes; commit or stash first: "
                        + " | ".join(dirty[:5]), steps)

    # 2. worktree 未提交改动：no_commit 票面代提交收口，否则拦下（删树会销毁成果）。
    wt = s.get("worktree") or ""
    no_commit = any((t.get("commit_policy") or "").strip() == "no_commit"
                    for t in s.get("tasks", []))
    if wt and Path(wt) != root and Path(wt).exists():
        wdirty = [ln for ln in d["worktree_status"](wt) if ln.strip()]
        if wdirty:
            if not no_commit:
                return _receipt(False, "worktree has uncommitted changes (shipping would destroy them); "
                                "commit first: " + " | ".join(wdirty[:5]), steps)
            ok, msg = d["commit_on_behalf"](wt, s)
            steps["committed_on_behalf"] = bool(ok)
            if ok:
                steps["commit_on_behalf_event"] = {
                    "kind": "commit_on_behalf", "at": time.time(), "worktree": wt,
                }
            if not ok:
                return _receipt(False, msg, steps)
    else:
        steps["committed_on_behalf"] = False

    # 3. merge（seam 级幂等：上次部分成功已合入就不再重跑）。
    prev_steps = ((s.get("ship") or {}).get("receipt") or {}).get("steps", {})
    if prev_steps.get("merged") is True:
        steps["merged"] = True
        steps["merge_skipped"] = True
    else:
        ok, msg = d["merge"](s, root)
        steps["merged"] = bool(ok)
        steps["merge_skipped"] = False
        if not ok:
            return _receipt(False, msg, steps)

    # 4. 收尾门（有配置才跑）。
    cmd = finish_cmd(root)
    if cmd:
        ok, msg = d["finish"](cmd, root)
        steps["finished"] = bool(ok)
        if not ok:
            return _receipt(False, msg, steps)
    else:
        steps["finished"] = False

    # 5. push＋对账。
    ok, msg = d["push"](s.get("base_branch") or "main", root)
    steps["pushed"] = bool(ok)
    if not ok:
        return _receipt(False, msg, steps)

    # 6. 关票（识别不到就跳过，不阻塞发货；旧行为）。
    closed, cm = d["close_issue"](s, root)
    steps["issue_closed"] = bool(closed)

    # 7. 全成功才删树。
    d["cleanup"](s, root)
    steps["cleaned"] = True
    return _receipt(True, msg, steps)


def apply_receipt(s: dict[str, Any], receipt: dict[str, Any]) -> None:
    """纯状态跃迁：receipt 落账。不碰 git/gh/删树。

    成功→g2 approved＋done；失败→blocked＋ship_failed（含事件），
    恢复靠重试 execute（merge 幂等跳过）。
    """
    steps = receipt.get("steps", {})
    s["ship"] = {"ok": receipt["ok"], "message": receipt["message"],
                 "issue_closed": steps.get("issue_closed", False),
                 "issue_message": "",
                 "receipt": receipt}
    if "release_verification" in steps:
        s["ship"]["release_verification"] = steps["release_verification"]
    if receipt["ok"]:
        s["gates"]["g2"] = "approved"
        s["phase"] = "done"
        s["resume"]["next_action"] = "done"
    else:
        s["phase"] = "blocked"
        s["resume"]["next_action"] = f"ship failed: {receipt['message']}"
        st.set_blocked_reason(s, "ship_failed")
        st.record_event(s, "ship_failed", message=str(receipt["message"])[:200])


def apply_plan(s: dict[str, Any], effect: dict[str, Any], root: Path | str, *,
               deps: dict[str, Any] | None = None) -> dict[str, Any]:
    """execute＋apply 一次收口：effect 必须是 plan_ship 产出的 ship effect。"""
    if not isinstance(effect, dict) or effect.get("op") != "ship":
        raise ValueError(f"unknown shipping effect: {effect!r}")
    if effect.get("run_id") not in (None, s.get("run_id")):
        raise ValueError(f"effect run mismatch: {effect.get('run_id')!r} vs {s.get('run_id')!r}")
    receipt = execute_ship(s, root, deps=deps)
    apply_receipt(s, receipt)
    return receipt
