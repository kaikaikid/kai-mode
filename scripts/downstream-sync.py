#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Downstream sync for the kai-mode repo. Idempotent; never blocks git.

One script, two triggers, both installed from ``scripts/hooks/``:

* ``post-commit``  — after every commit on this repo (团长指令 2026-12-08: 每次提交都同步全部下游)
* ``post-merge``   — after ``git pull`` / a merge moves HEAD

Downstream list (the only home; README and AGENTS point here):

  1. host manifests      scripts/gen-host-manifests.py --apply
  2. central skill bank  skills/set-kai-mode/scripts/magpie-sync.py apply
                         (Magpie library → each host's skills folder)
  3. zh skill copies     <magpie>/scripts/build-skills-zh.py --apply --no-manual
  4. OpenBot AGENTS      scripts/render-openbot.py --apply
  5. hash alignment      (this script, internal) — recompute one digest over
                         the canonical sources, then verify the downstream
                         receipts against it: magpie source-receipt commit,
                         OpenBot projection fingerprints, workbench
                         generated data (regenerated first if stale), and
                         host landing faces (every installed face must be
                         link/copy-ok; run build-skills-zh.py for drift).
                         Result lands in logs/sync-alignment.json; doctor's
                         ``sync-alignment`` check re-verifies the digest.

Design rules, each pinned by ``scripts/tests/test_downstream_sync.py``:

* Never blocks git: any failure is logged, exit code stays 0.
* No recursion: a commit whose environment carries ``KAI_SYNC_NO_SYNC=1``
  (a commit made by a sync step) triggers no second sync.
* Fires only when tracked files changed; an empty commit is not a reason to sync.
* A step that fails never stops the steps after it.

Release rule (团长 2026-12-08): the central bank is written on every commit,
tagged or not. ``scripts/pre-apply-check.ps1`` keeps guarding
``release.ps1 -Apply`` only; it does not apply to this sync.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "downstream-sync.log")
ALIGN_STATE = os.path.join(ROOT, "logs", "sync-alignment.json")
MAGPIE_ROOT = os.environ.get("KAI_MAGPIE_ROOT") or r"D:\kaikaikid\tools\magpie"

# KAI_SYNC_SKIP: comma-separated step names to leave out (e.g. "magpie-sync").
SKIP_ENV = "KAI_SYNC_SKIP"
# Set in the environment of a commit made *by* a sync step: that commit must not
# trigger another sync (recursion guard).
NO_SYNC_ENV = "KAI_SYNC_NO_SYNC"
TRIGGER_ENV = "KAI_SYNC_TRIGGER"


def log(line: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def run(name: str, cmd: list[str], cwd: str | None = None) -> tuple[int, str]:
    """Run one step; return (rc, one-line tail). Never raises."""
    try:
        p = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
        tail = (p.stdout or p.stderr or "").strip().replace("\r", "").replace("\n", " ")[-400:]
        return p.returncode, tail
    except Exception as exc:  # never block git
        return -1, f"EXC {exc!r}"


def forked_landed() -> list[str]:
    """ADR-0068 已收编落盘的件名：装机同步不得把它们写进中央库（fork-drift 禁并存）。"""
    path = os.path.join(ROOT, "manifests", "method-upstream.json")
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return []
    return [x["name"] for x in cfg.get("forked") or []
            if isinstance(x, dict) and x.get("landed") and x.get("name")]


def steps() -> list[tuple[str, str]]:
    """The downstream list: (name, script path). Order matters — the zh copies
    read the central bank, and the OpenBot projection reads manifests from step 1."""
    return [
        ("gen-host-manifests", "scripts/gen-host-manifests.py"),
        ("magpie-sync", "skills/set-kai-mode/scripts/magpie-sync.py"),
        ("build-skills-zh", os.path.join(MAGPIE_ROOT, "scripts", "build-skills-zh.py")),
        ("render-openbot", "scripts/render-openbot.py"),
    ]

ARGS = {
    "gen-host-manifests": ["--apply"],
    "magpie-sync": ["apply"],
    # 显式点名消费端，不铺 claude：宿主根（~/.claude/skills）按
    # docs/method-pointers.md 第七节只放指向中央库的软链，铺中文实体件会
    # 立刻让 host-root-links 判据报红（下次 commit 同步即复发）。
    # codex 实体拷贝同样进自动铺面（#101，2026-12-18 团长定）：实测 codex 家
    # 20 份中文拷贝曾落后中央库，靠手动重铺才收敛；align 的 host-faces 已按
    # 拷贝一致性核对 codex，自动铺面让「核出漂移」与「修好漂移」同一步完成。
    "build-skills-zh": ["--apply", "--no-manual",
                        "--target", "workbuddy", "--target", "cursor", "--target", "codex"],
    "render-openbot": ["--apply"],
}


def _git(*args: str) -> tuple[int, str]:
    return run("git", ["git", *args])


def tracked_changed() -> bool:
    """Did this commit (or merge) change any tracked file? Empty commits → False."""
    rc, out = _git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD")
    if rc != 0:
        return True  # cannot tell → err on the side of syncing
    return bool(out.strip())


# ── 5. hash alignment ────────────────────────────────────────────────────────
# One digest over the canonical sources decides whether every downstream face
# still talks about the same project. HEAD is recorded in the state file for
# traceability but is *not* part of the digest: the board hook's own
# autocommit moves HEAD without changing any aligned input.
ALIGN_INPUTS = [
    "registry.json",
    "ui/pages.json",
    "manifests/install-profiles.json",
    "manifests/capability-registry.json",
    "adapters/profiles.json",
    "adapters/role-person-ids.json",
    "skills/cast-route/references/members.json",
    "skills/warrior/SKILL.md",
    "skills/druid/SKILL.md",
    "skills/hunter/SKILL.md",
    "skills/paladin/SKILL.md",
    "skills/priest/SKILL.md",
    "skills/gold/SKILL.md",
    "skills/staff/SKILL.md",
    "scripts/hooks/post-commit",
    "scripts/hooks/post-merge",
    "scripts/hooks/post-checkout",
    "scripts/downstream-sync.py",
]
ALIGN_SKIP = "align-check"
EVIDENCE_SKILLS = ["warrior", "druid", "hunter", "paladin", "priest", "gold", "staff"]
WORKBENCH_REL = os.path.join("src", "workbench-astryx")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def canonical_digest(root: str | None = None) -> str:
    """Digest over ALIGN_INPUTS: ``path + sha256`` lines, LF-stable order."""
    root = root or ROOT
    h = hashlib.sha256()
    for rel in ALIGN_INPUTS:
        path = os.path.join(root, rel)
        fingerprint = _sha256_file(path) if os.path.isfile(path) else "MISSING"
        h.update(f"{rel}\n{fingerprint}\n".encode("utf-8"))
    return h.hexdigest()


def _align_magpie_receipt(head_full: str) -> tuple[str, str]:
    path = os.path.join(MAGPIE_ROOT, "data", "library", ".kai-mode-source.json")
    if not os.path.isfile(path):
        return "skip", f"no receipt at {path}"
    try:
        receipt = json.loads(open(path, encoding="utf-8").read())
    except (OSError, ValueError) as exc:
        return "fail", f"receipt unreadable: {exc!r}"
    recorded = str(receipt.get("source_commit") or "")
    if head_full and recorded != head_full:
        return "fail", f"receipt commit {recorded[:12]} != HEAD {head_full[:12]}"
    root_seen = str(receipt.get("root") or "")
    if root_seen and os.path.normcase(os.path.abspath(root_seen)) != os.path.normcase(os.path.abspath(ROOT)):
        return "fail", f"receipt root {root_seen!r} != {ROOT!r}"
    return "ok", f"commit={recorded[:12]} skills={receipt.get('skills')}"


def _align_openbot_agents() -> tuple[str, str]:
    """投影核对不自己枚举 agent 目录（退役/未配置 agent 不归 render 管）：
    直接跑 render-openbot --check，它按 build_plan 的条目逐个比全文。"""
    path = os.path.join(ROOT, "scripts", "render-openbot.py")
    if not os.path.isfile(path):
        return "skip", "render-openbot.py missing"
    rc, tail = run("align-render-check", [sys.executable, path, "--check"])
    if rc == 0:
        return "ok", "render-openbot --check clean"
    drift = [seg.strip() for seg in tail.replace("\n", " ").split("  ") if "drift" in seg or "missing" in seg]
    detail = "; ".join(drift[:3]) or tail[-300:]
    return "fail", f"render-openbot --check rc={rc}: {detail}"


def _workbench_mismatches() -> list[str]:
    """Compare workbench generated data against the canonical sources."""
    wb = os.path.join(ROOT, WORKBENCH_REL)
    problems = []
    gen_ts = os.path.join(wb, "src", "data", "generated.ts")
    if os.path.isfile(gen_ts):
        text = open(gen_ts, encoding="utf-8", errors="replace").read()
        counts = {}
        for key in ("skills", "plugins", "pages"):
            m = re.search(rf'^  "{key}": (\d+),', text, re.M)
            counts[key] = int(m.group(1)) if m else None
        try:
            registry = json.loads(open(os.path.join(ROOT, "registry.json"), encoding="utf-8").read())
            pages = json.loads(open(os.path.join(ROOT, "ui", "pages.json"), encoding="utf-8").read())
            want = {
                "skills": len(registry.get("skills") or []),
                "plugins": len(registry.get("plugins") or []),
                "pages": sum(len(g.get("items") or []) for g in (pages.get("nav") or [])),
            }
            for key, expected in want.items():
                if counts.get(key) != expected:
                    problems.append(f"generated.ts {key}={counts.get(key)} != registry {expected}")
        except (OSError, ValueError):
            pass  # registry side is guarded by doctor; alignment only tracks the copy
        if any(v is None for v in counts.values()):
            problems.append("generated.ts counts unreadable")
    struct_path = os.path.join(wb, "src", "data", "structure-data.json")
    if os.path.isfile(struct_path):
        try:
            data = json.loads(open(struct_path, encoding="utf-8").read())
        except (OSError, ValueError):
            data = {}
        for name, ev in (data.get("evidence") or {}).items():
            src = os.path.join(ROOT, "skills", name, "SKILL.md")
            if os.path.isfile(src) and ev.get("sha256") != _sha256_file(src):
                problems.append(f"structure-data evidence stale for {name}")
    return problems


def _align_workbench_data() -> tuple[str, str]:
    wb = os.path.join(ROOT, WORKBENCH_REL)
    if not os.path.isdir(os.path.join(wb, "scripts")):
        return "skip", "no workbench in this root"
    problems = _workbench_mismatches()
    if problems:
        node = shutil.which("node")
        if not node:
            return "fail", "; ".join(problems[:3]) + " (node missing, cannot regenerate)"
        for script in ("gen-data.mjs", "gen-structure.mjs"):
            rc, _tail = run(f"align-{script}", [node, f"scripts/{script}"], cwd=wb)
            if rc != 0:
                return "fail", f"regenerate {script} rc={rc}"
        problems = _workbench_mismatches()
        if problems:
            return "fail", "; ".join(problems[:3])
        return "ok", "regenerated gen-data/gen-structure, counts and evidence now match"
    return "ok", "generated data already matches canonical sources"


def _align_host_faces() -> tuple[str, str]:
    """落点面对账：凡被认作 kai-mode 消费端的宿主，每条技能落点必须是
    link（指回库）或 copy-ok（中文铺面与库归一后一致）。

    这是补上 Codex 那类“改了技能但中文副本没重铺”的口子：magpie-sync 的
    check 早就能报它，但同步链以前没把它算进对齐结论。
    """
    script = os.path.join(MAGPIE_ROOT, "scripts", "build-skills-zh.py")
    if not os.path.isfile(script):
        return "skip", f"build-skills-zh.py missing at {script}"
    # run() 只回传 stdout 或 stderr 中较短的一路；--check 的报告走 stdout，
    # 所以直接跑一次并合流，避免为了日志省事而漏掉消费端表。
    try:
        p = subprocess.run([sys.executable, script, "--check"], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=900)
        rc, text = p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")
    except Exception as exc:
        return "fail", f"build-skills-zh --check 执行失败: {exc!r}"
    text = text.replace("\r", "")
    # --check 的 rc=2 常由中文名缺项／手册过期等非漂移事项引起，不能作为漂移判据。
    # 只读「四个消费端」表：副本 N/N + 正文一致 N/N 才算对齐；旧软链是另一种合法形态。
    section = text.split("## 四个消费端", 1)[-1].split("## ", 1)[0]
    rows = re.findall(r"\|\s*(\.\S+)\s*\|\s*(\d+)/(\d+)\s*\|\s*(\d+)\s*\|\s*(\d+)/(\d+)\s*\|", section)
    if not rows:
        return "fail", f"build-skills-zh --check 缺少消费端表 rc={rc}: {text[-300:]}"
    bad = []
    checked = 0
    for face, copies, copies_total, _links, consistent, consistent_total in rows:
        if copies == "0" and _links != "0":
            continue  # 纯软链宿主：库本身即真源，没有副本可漂
        checked += 1
        if copies != copies_total or consistent != consistent_total:
            bad.append(f"{face}: 正文一致 {consistent}/{consistent_total}，副本 {copies}/{copies_total}")
    if bad:
        return "fail", "；".join(bad) + "（跑 build-skills-zh.py --apply --no-manual 重铺）"
    return "ok", f"落点面 {checked} 家中文副本正文一致（{', '.join(r[0] for r in rows if r[2] != '0')}）"


def align_checks(head_full: str) -> tuple[list[dict], int]:
    """Run the alignment verifications; returns (checks, red count).

    A root without registry.json is not a kai-mode checkout (unit tests use
    fake roots) — alignment skips wholesale instead of inventing reds.
    """
    if not os.path.isfile(os.path.join(ROOT, "registry.json")):
        return [{"name": "align-root", "status": "skip", "detail": "not a kai-mode root"}], 0
    checks = []
    for name, fn in (
        ("magpie-receipt", lambda: _align_magpie_receipt(head_full)),
        ("openbot-agents", _align_openbot_agents),
        ("workbench-data", _align_workbench_data),
        ("host-faces", _align_host_faces),
    ):
        try:
            status, detail = fn()
        except Exception as exc:  # alignment must never break the sync chain
            status, detail = "fail", f"EXC {exc!r}"
        checks.append({"name": name, "status": status, "detail": detail})
    red = sum(1 for c in checks if c["status"] == "fail")
    return checks, red


def write_align_state(head: str, head_full: str, trigger: str, checks: list[dict], red: int) -> None:
    if not os.path.isfile(os.path.join(ROOT, "registry.json")):
        return  # fake/test roots never overwrite the real alignment state
    state = {
        "head": head,
        "headFull": head_full,
        "trigger": trigger,
        "at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "digest": canonical_digest(),
        "inputs": ALIGN_INPUTS,
        "checks": checks,
        "red": red,
    }
    os.makedirs(os.path.dirname(ALIGN_STATE), exist_ok=True)
    tmp = ALIGN_STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, ALIGN_STATE)


def main() -> int:
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    trigger = os.environ.get(TRIGGER_ENV, "manual")
    # ① 递归守卫放在最前：带标记的提交连 git 查询都不做，直接退出。
    if os.environ.get(NO_SYNC_ENV) == "1":
        log(f"{stamp} SKIP trigger={trigger} reason={NO_SYNC_ENV}=1 (sync-generated commit)")
        return 0
    head = _git("rev-parse", "--short", "HEAD")[1].strip() or "no-head"
    # ② 空提交没有改动任何被跟踪文件，没有东西需要同步。
    if not tracked_changed():
        log(f"{stamp} SKIP head={head} trigger={trigger} reason=no tracked files changed (empty commit)")
        return 0
    skipped = {x.strip() for x in os.environ.get(SKIP_ENV, "").split(",") if x.strip()}
    red = 0
    log(f"{stamp} RUN  head={head} trigger={trigger}")
    for name, path in steps():
        if name in skipped:
            log(f"{stamp} {name} SKIP ({SKIP_ENV})")
            continue
        if not os.path.isfile(path):
            log(f"{stamp} {name} SKIP missing {path}")
            red += 1
            continue
        args = list(ARGS[name])
        if name == "magpie-sync":
            landed = forked_landed()
            if landed:
                args += ["--skip", ",".join(landed), "--retire", ",".join(landed)]
        rc, tail = run(name, [sys.executable, path, *args])
        if rc != 0:
            red += 1
        log(f"{stamp} {name} rc={rc} {tail}")
    # ⑤ 哈希对齐：四步跑完后核回执，给出「各下游是否还指向同一份正本」的结论。
    align_red = 0
    if ALIGN_SKIP in skipped:
        log(f"{stamp} align-check SKIP ({SKIP_ENV})")
    else:
        head_full = _git("rev-parse", "HEAD")[1].strip()
        checks, align_red = align_checks(head_full)
        try:
            write_align_state(head, head_full, trigger, checks, align_red)
        except OSError as exc:
            align_red += 1
            log(f"{stamp} align-check state write failed: {exc!r}")
        for check in checks:
            log(f"{stamp} align {check['name']} {check['status']} {check['detail']}")
        log(f"{stamp} ALIGN head={head} digest={canonical_digest()[:12]} red={align_red}")
    log(f"{stamp} END  head={head} red={red + align_red}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
