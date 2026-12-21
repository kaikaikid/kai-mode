#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""仓侧守卫：提交面必须有总控账本有效认领覆盖（2026-12-21 越权事故守卫）。

背景：萨尔在 kai-studio-rust-dev 未登记写盘，账本无认领。OpenBot 运行时只有
access 两级 + Computer Use 开关，正本职权基本靠自觉；本脚本把「先认领、后施工」
落到 git 提交面：pre-commit 时用 staged 文件对账本 claimed/closing 条目的
touchset 做覆盖检查。

模式：
- shadow（默认）：只打印不拒绝，exit 0。先影子运行观察误报，再切 enforce。
- enforce：有未覆盖 staged 文件 exit 1，拒绝提交。
- dirty：扫工作树脏文件对账，只告警、恒 exit 0，绝不删改任何文件。

用法：
  python scripts/ledger-guard.py check [--repo ROOT] [--ledger PATH]
      [--mode shadow|enforce] [--region ID] [--paths a/b.py,c/d.py]
  python scripts/ledger-guard.py dirty [--repo ROOT] [--ledger PATH] [--region ID]

region 推断：--region > 环境 KAI_LEDGER_REGION > 仓库根名（含 kai-studio → kai-studio，
否则 kai-mode）。账本默认走 coordination.py 同口径（KAI_COORD_LEDGER 或共享目录）。

生成物豁免与 coordination.py 同口径（GENERATED_PREFIXES）：看板自动收口等天然
多人同改的产物不参与拦截。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ACTIVE_CLAIM_STATES = ("claimed", "closing")
GENERATED_PREFIXES = ("docs/adr/README.md", "manual/", "boards/", "handoff/60-board/")
_ABS_RE = re.compile(r"^[a-zA-Z]:/")


def norm(p: str) -> str:
    """路径归一：反斜杠转正斜杠、去首 ./、小写（Windows 大小写不敏感比对）。"""
    s = str(p).strip().replace("\\", "/")
    while s.startswith("./"):
        s = s[2:]
    return s.rstrip("/").casefold()


def is_generated(rel_norm: str) -> bool:
    return any(rel_norm == g.rstrip("/") or rel_norm.startswith(g) for g in GENERATED_PREFIXES)


def covers(claim_touch: str, cand_rel: str, repo_abs_norm: str) -> bool:
    """一条 touchset 是否覆盖候选文件。绝对 touchset 按绝对路径前缀比；
    相对 touchset 按仓库相对路径前缀比。目录与文件同判（exact 或 prefix+/）。"""
    touch = norm(claim_touch)
    rel = norm(cand_rel)
    if _ABS_RE.match(touch) or touch.startswith("/"):
        cand_abs = f"{repo_abs_norm}/{rel}" if repo_abs_norm else rel
        return cand_abs == touch or cand_abs.startswith(touch + "/")
    return rel == touch or rel.startswith(touch + "/")


def rel_under_repo(abs_path: str, repo_abs_norm: str) -> str:
    p = norm(abs_path)
    prefix = repo_abs_norm + "/"
    return p[len(prefix):] if p.startswith(prefix) else p


def load_entries(ledger: Path) -> list[dict]:
    data = json.loads(ledger.read_text(encoding="utf-8"))
    entries = data.get("entries", []) if isinstance(data, dict) else []
    return [e for e in entries if isinstance(e, dict)]


def effective_claims(entries: list[dict], region: str) -> list[dict]:
    """有效认领 = status in (claimed, closing) 且（若指定 region）region 匹配。
    claimed_by 由 coordination.py claim 必填写入；这里不强卡 claimed_by，
    状态即认领事实，打印时带出 claimed_by 供人核。"""
    out = []
    for e in entries:
        if e.get("status") not in ACTIVE_CLAIM_STATES:
            continue
        if region and e.get("region_id") and norm(e["region_id"]) != norm(region):
            continue
        out.append(e)
    return out


def uncovered(paths: list[str], claims: list[dict], repo_root: Path) -> list[str]:
    repo_abs = norm(str(repo_root))
    miss = []
    for p in paths:
        rel = rel_under_repo(p, repo_abs) if (_ABS_RE.match(norm(p)) or norm(p).startswith("/")) else norm(p)
        if is_generated(rel):
            continue
        hit = next((e for e in claims if any(covers(t, rel, repo_abs) for t in e.get("touchset") or [])), None)
        if hit is None:
            miss.append(p)
    return miss


def infer_region(repo: Path, explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("KAI_LEDGER_REGION", "").strip()
    if env:
        return env
    name = norm(repo.name)
    return "kai-studio" if "kai-studio" in name else "kai-mode"


def default_ledger() -> Path:
    env = os.environ.get("KAI_COORD_LEDGER")
    if env:
        return Path(env)
    return Path.home() / "OpenBot" / "Shared" / "kai-team" / "coordination-ledger.json"


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.stdout or ""


def staged_paths(repo: Path) -> list[str]:
    out = _git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMRTUXB")
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def dirty_paths(repo: Path) -> list[str]:
    out = _git(repo, "status", "--porcelain=v1")
    paths = []
    for ln in out.splitlines():
        if len(ln) < 4:
            continue
        p = ln[3:].strip()
        if " -> " in p:  # rename：取新路径
            p = p.split(" -> ")[-1].strip().strip('"')
        if p:
            paths.append(p)
    return paths


def _load_or_explain(ledger: Path, mode: str) -> list[dict] | None:
    try:
        return load_entries(ledger)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ledger-guard] 账本读不到（{ledger}：{exc}）")
        if mode == "enforce":
            print("[ledger-guard] mode=enforce：账本不可达，按 fail-closed 拒绝")
            return None
        print("[ledger-guard] mode=shadow：账本不可达，只告警不拒绝")
        return []


def cmd_check(args) -> int:
    repo = Path(args.repo).resolve() if args.repo else Path.cwd()
    ledger = Path(args.ledger) if args.ledger else default_ledger()
    region = infer_region(repo, args.region)
    mode = args.mode or os.environ.get("KAI_LEDGER_GUARD_MODE", "shadow")
    mode = "enforce" if str(mode).casefold() == "enforce" else "shadow"
    paths = [p.strip() for p in (args.paths or "").split(",") if p.strip()]
    if not paths:
        paths = staged_paths(repo)
    entries = _load_or_explain(ledger, mode)
    if entries is None:
        return 1
    claims = effective_claims(entries, region)
    miss = uncovered(paths, claims, repo)
    covered = len(paths) - len(miss)
    print(f"[ledger-guard] mode={mode} region={region} ledger={ledger} "
          f"staged={len(paths)} covered={covered} uncovered={len(miss)} claims={len(claims)}")
    for m in miss:
        owners = ",".join(e.get("id", "?") for e in claims) or "无"
        print(f"[ledger-guard] 无有效认领覆盖：{m}（现有认领：{owners}）")
    if miss and mode == "enforce":
        print("[ledger-guard] enforce：拒绝提交。先在总控账本登记并 claim（scripts/coordination.py），或用相应认领的 touchset 覆盖上述路径。")
        return 1
    if miss:
        print("[ledger-guard] shadow：只告警不拒绝（KAI_LEDGER_GUARD_MODE=enforce 可启用拒绝）。")
    else:
        print("[ledger-guard] 全部 staged 文件均有有效认领覆盖。")
    return 0


def cmd_dirty(args) -> int:
    repo = Path(args.repo).resolve() if args.repo else Path.cwd()
    ledger = Path(args.ledger) if args.ledger else default_ledger()
    region = infer_region(repo, args.region)
    entries = _load_or_explain(ledger, "shadow")
    claims = effective_claims(entries or [], region)
    paths = dirty_paths(repo)
    miss = uncovered(paths, claims, repo)
    print(f"[ledger-guard] dirty region={region} dirty={len(paths)} uncovered={len(miss)} claims={len(claims)}")
    for m in miss:
        print(f"[ledger-guard][warn] 脏文件无认领覆盖（只告警，不删改）：{m}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="仓侧守卫：账本认领 vs 提交面/脏树对账")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("check", help="对 staged 提交面对账（默认模式读 KAI_LEDGER_GUARD_MODE，缺省 shadow）")
    pc.add_argument("--repo", default="", help="仓库根（缺省当前目录）")
    pc.add_argument("--ledger", default="", help="账本路径（缺省 KAI_COORD_LEDGER 或共享目录）")
    pc.add_argument("--mode", choices=["shadow", "enforce"], default="", help="shadow 只告警 / enforce 拒绝")
    pc.add_argument("--region", default="", help="region 过滤（缺省由仓库名推断）")
    pc.add_argument("--paths", default="", help="覆盖 staged 列表（逗号分隔，测试用）")
    pc.set_defaults(fn=cmd_check)
    pd = sub.add_parser("dirty", help="扫工作树脏文件，只告警不删改")
    pd.add_argument("--repo", default="")
    pd.add_argument("--ledger", default="")
    pd.add_argument("--region", default="")
    pd.set_defaults(fn=cmd_dirty)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
