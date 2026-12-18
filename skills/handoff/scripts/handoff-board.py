#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
handoff 看板（handoff/60-board/）操作脚本 —— 纯结构化、AI 读写、人不读。
=====================================================================
看板件 = 一坨 frontmatter（全部字段）+ 可选三行正文。认领/完成/归档一律靠**移动文件**，
移动是原子动作，天然防两个 agent 抢同一张活。任务**不依赖 GitHub issue**：开票的写
`ticket: "#12"`，没开票的热修/杂活写 `ticket: "-"`，靠 `id` 兜底追踪。

GitHub 同步（2026-12-18 补充规范）：项目配置实例 `issue.platform=github` 且 `issue.repo`
有值（框架仓自身取 `boards/*/board.config.json` 的 `repo`）时，`new` 自动 `gh issue create`
并回写 `ticket: "#N"`，`claim` 同步 `--add-assignee @me`，`close` 同步评论并关 issue；
`issue.platform=none`（或无 GitHub）只用本地看板，不调 gh。远端失败即停，不写单边状态。

用法：
  python <本技能目录>/scripts/handoff-board.py new  --title "一句话" [--ticket "#12"] [--type task]
                                       [--role engineer] [--persona worker]
  python <本技能目录>/scripts/handoff-board.py list [--state open|claimed|done|all]
  python <本技能目录>/scripts/handoff-board.py show <id>
  python <本技能目录>/scripts/handoff-board.py claim <id> [--by engineer]
  python <本技能目录>/scripts/handoff-board.py close <id> --outcome "一句话结果"
  python <本技能目录>/scripts/handoff-board.py reconcile [--limit 20]
  python <本技能目录>/scripts/handoff-board.py archive [--month YYYY-MM]

仓根解析：`KAI_REPO_ROOT` → 当前目录的 git 根；都没有就报缺件（不猜一个目录写卡片）。
看板目录读项目配置实例 `paths.handoff_dir`（缺省 `handoff/`）。框架仓 `scripts/handoff-board.py` 是兼容入口。

约定：
  id    = YYYYMMDD-NN（当日序号，脚本生成，全局唯一）
  文件名 = YYYY-MM-DD-NN-<type>.md
  状态   = open/  claimed/  done/  archive/YYYY-MM/
只读标准库、不装依赖；除本脚本写的卡件与索引外不碰别的盘上内容。
"""

from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def _repo_root():
    env = os.environ.get("KAI_REPO_ROOT")
    if env:
        return os.path.abspath(env)
    try:
        p = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=10)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout.strip()
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return None


def _handoff_dir(root) -> str:
    if not root:
        return ""
    cfg = os.path.join(root, ".ai", "kai-mode.project.json")
    try:
        with open(cfg, encoding="utf-8") as f:
            data = json.load(f)
        rel = ((data.get("paths") or {}).get("handoff_dir") or "handoff")
    except (OSError, ValueError):
        rel = "handoff"
    return os.path.join(root, rel)


ROOT = _repo_root()
BOARD = os.path.join(_handoff_dir(ROOT), "60-board") if ROOT else ""

STATES = ("open", "claimed", "done")
TYPES = ("task", "hotfix", "dispatch", "claim", "blocked")
# frontmatter 字段固定顺序（机器读，别乱序）
FIELDS = ("id", "slot", "type", "ticket", "title", "state", "role", "persona",
          "created_at", "claimed_by", "claimed_at", "closed_at", "outcome")


class SyncError(Exception):
    """GitHub 同步失败：远端不成功就不改本地状态，避免单边假同步。"""


def _project_instance(root) -> dict:
    cfg = os.path.join(root, ".ai", "kai-mode.project.json")
    try:
        with open(cfg, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _sync_repo(root) -> str:
    """返回 GitHub 仓 slug；空串＝本地看板管理（未挂 GitHub 或显式 none）。"""
    if not root:
        return ""
    mode = (os.environ.get("KAI_BOARD_SYNC") or "").strip().lower()
    if mode in ("0", "off", "false", "no", "none", "local"):
        return ""
    cfg = _project_instance(root)
    issue = cfg.get("issue") if isinstance(cfg.get("issue"), dict) else {}
    platform = str(issue.get("platform") or "").strip().lower()
    if platform == "none":
        return ""
    if platform and platform != "github":
        # 规则只覆盖 GitHub；其它票源不猜，按本地看板管理
        return ""
    if platform == "github" and str(issue.get("repo") or "").strip():
        return str(issue["repo"]).strip()
    # 框架仓自身没有 .ai 实例：取板配置 repo（boards/*/board.config.json）
    for p in sorted(glob.glob(os.path.join(root, "boards", "*", "board.config.json"))):
        try:
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            repo = str(data.get("repo") or "").strip()
            if repo:
                return repo
        except (OSError, ValueError):
            continue
    # 最后兜底：origin 是 github 才启用
    try:
        p = subprocess.run(["git", "-C", root, "remote", "get-url", "origin"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=10)
        if p.returncode == 0:
            m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?\s*$",
                          p.stdout.strip())
            if m:
                return m.group(1)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return ""


def _ticket_number(ticket):
    """'#12' / '12' / 'issue:12' → '12'；'-' 或空 → None。"""
    m = re.search(r"(\d+)", str(ticket or ""))
    return m.group(1) if m else None


def _gh(args, cwd, timeout: int = 60):
    exe = os.environ.get("KAI_GH_BIN") or "gh"
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    try:
        r = subprocess.run([exe] + list(args), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout,
                           cwd=cwd, check=False, creationflags=flags)
        return r.returncode, r.stdout or "", r.stderr or ""
    except FileNotFoundError:
        return 127, "", "gh 不在 PATH"
    except subprocess.TimeoutExpired:
        return 124, "", f"gh 超时（{timeout}s）"
    except OSError as e:
        return 1, "", f"gh 起不来：{e}"


def _gh_or_raise(args, cwd, what: str) -> str:
    rc, out, err = _gh(args, cwd)
    if rc != 0:
        detail = " ".join(((err or out) or "").split())[:300]
        raise SyncError(f"GitHub {what}失败（rc={rc}）：{detail}")
    return out


def _create_issue(repo, title, card_id, typ, role, persona, cwd) -> str:
    body = ("由 kai-mode 看板同步开票。\n\n"
            f"- 卡片：{card_id}\n- 类型：{typ}\n- 角色：{role}\n- 人格：{persona}\n")
    out = _gh_or_raise(["issue", "create", "--repo", repo, "--title", title,
                        "--body", body], cwd, "开票")
    m = re.search(r"/issues/(\d+)", out) or re.search(r"#?(\d+)\s*$", out.strip())
    if not m:
        raise SyncError("GitHub 开票成功但解析不到 issue 号：" + out.strip()[:200])
    return m.group(1)


# ── frontmatter 读写 ────────────────────────────────────────────────────────
def _yaml_scalar(value) -> str:
    """值里有 YAML 敏感形状就加双引号：`#1` 不加引号会被当成注释吞掉。"""
    s = str(value)
    if not s or s == "-":
        return "-"
    if (s[0] in "#&*!|>@`[]{},?:" or ": " in s or s.endswith(":")
            or " #" in s or s != s.strip()):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return s


def _yaml_unscalar(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return value


def fm_read(path):
    """读 frontmatter → dict（无 frontmatter 返回 {}）。"""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = _yaml_unscalar(m.group(2).strip())
    return out


def fm_write(fields: dict, body: str | None = None) -> str:
    """按 FIELDS 固定顺序渲染 frontmatter。body 给定时原样保留正文（移动卡片不丢正文）。"""
    head = "\n".join(f"{k}: {_yaml_scalar(fields.get(k, '-'))}" for k in FIELDS)
    if body is None:
        body = (f"\n# {fields.get('title', '')}\n\n"
                f"<!-- 正文可选：卡点 / 结论 / 指针，控制在三行内 -->\n")
    return f"---\n{head}\n---\n{body}"


# ── 卡片定位 ────────────────────────────────────────────────────────────────
def cards(state=None):
    """返回 [(state, path, fields)]，state=None 表示扫 open/claimed/done（不含 archive）。"""
    out = []
    for st in (STATES if state in (None, "all") else (state,)):
        d = os.path.join(BOARD, st)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                p = os.path.join(d, fn)
                out.append((st, p, fm_read(p)))
    return out


def find(card_id):
    for st, p, fm in cards():
        if fm.get("id") == card_id or os.path.basename(p).startswith(card_id.replace("-", "-")):
            return st, p, fm
    return None, None, {}


def next_id(today: dt.date) -> str:
    """当日序号：扫 open/claimed/done/archive 找出当天最大 NN，+1。"""
    stem = today.strftime("%Y%m%d")
    maxn = 0
    for base, _d, files in os.walk(BOARD):
        for fn in files:
            m = re.match(rf"^{today.strftime('%Y-%m-%d')}-(\d{{2}})-", fn)
            if m and os.path.basename(base) != "templates":
                maxn = max(maxn, int(m.group(1)))
    return f"{stem}-{maxn + 1:02d}"


def now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def _file_body(path) -> str | None:
    """读卡片正文（frontmatter 之后）；读不到返回 None，move 时用骨架。"""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError):
        return None
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        # 带 BOM / 首行空白时回退到原始切分，保证正文不因格式细节丢失
        parts = text.lstrip("﻿").splitlines()
        if not parts or parts[0].strip() != "---":
            return None
        lines = parts
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return "\n".join(lines[i + 1:])
    return None


def move(path, dest_dir, **updates):
    """移动卡片并回写 frontmatter 字段（移动＝原子认领）。正文原样保留，不重写。"""
    os.makedirs(dest_dir, exist_ok=True)
    fm = fm_read(path)
    fm.update(updates)
    dst = os.path.join(dest_dir, os.path.basename(path))
    body = _file_body(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(fm_write(fm, body))
    shutil.move(path, dst)
    return dst


# ── 子命令 ──────────────────────────────────────────────────────────────────
def cmd_new(a):
    if not os.path.isdir(BOARD):
        return f"没有看板目录：{os.path.relpath(BOARD, ROOT)}"
    today, cid = dt.date.today(), None
    cid = next_id(today)
    ticket = a.ticket
    synced = ""
    repo = _sync_repo(ROOT)
    if repo and not _ticket_number(ticket):
        no = _create_issue(repo, a.title, cid, a.type, a.role, a.persona, ROOT)
        ticket = f"#{no}"
        synced = f"（GitHub #{no} 已同步开票）"
    fields = {
        "id": cid, "slot": "60-board", "type": a.type, "ticket": ticket,
        "title": a.title, "state": "open", "role": a.role, "persona": a.persona,
        "created_at": now(), "claimed_by": "-", "claimed_at": "-",
        "closed_at": "-", "outcome": "-",
    }
    fn = f"{today.strftime('%Y-%m-%d')}-{cid.split('-')[1]}-{a.type}.md"
    p = os.path.join(BOARD, "open", fn)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(fm_write(fields))
    return f"新建卡片 {cid} → {os.path.relpath(p, ROOT)}{synced}"


def cmd_list(a):
    rows = cards(None if a.state in (None, "all") else a.state)
    if not rows:
        return "看板为空"
    lines = [f"{len(rows)} 张卡片："]
    for st, p, fm in rows:
        lines.append(f"  [{st}] {fm.get('id','?'):<12} {fm.get('type','?'):<8} "
                     f"票={fm.get('ticket','-')} 领={fm.get('claimed_by','-')} "
                     f"｜ {fm.get('title','')}")
    return "\n".join(lines)


def cmd_show(a):
    st, p, fm = find(a.id)
    if not p:
        return f"找不到卡片 {a.id}"
    return "\n".join(f"{k}: {fm.get(k, '-')}" for k in FIELDS)


def cmd_claim(a):
    st, p, fm = find(a.id)
    if not p:
        return f"找不到卡片 {a.id}"
    if st != "open":
        return f"卡片 {a.id} 当前在 {st}/，只有 open/ 的能认领"
    updates = {"state": "claimed", "claimed_by": a.by, "claimed_at": now()}
    synced = ""
    repo = _sync_repo(ROOT)
    if repo:
        no = _ticket_number(fm.get("ticket"))
        if not no:
            no = _create_issue(repo, fm.get("title") or a.id, fm.get("id") or a.id,
                               fm.get("type") or "task", fm.get("role") or "-",
                               fm.get("persona") or "-", ROOT)
            updates["ticket"] = f"#{no}"
            synced += f"；GitHub #{no} 已补开票"
        _gh_or_raise(["issue", "edit", no, "--repo", repo,
                      "--add-assignee", "@me"], ROOT, "认领同步")
        synced += f"；GitHub #{no} 已同步认领"
    dst = move(p, os.path.join(BOARD, "claimed"), **updates)
    return f"已认领 {a.id}（认领人 {a.by}）→ {os.path.relpath(dst, ROOT)}{synced}"


def cmd_close(a):
    st, p, fm = find(a.id)
    if not p:
        return f"找不到卡片 {a.id}"
    if st == "open" and not getattr(a, "allow_open", False):
        return f"卡片 {a.id} 当前在 open/，只有 claimed/ 的能完成"
    if st not in ("claimed", "open"):
        return f"卡片 {a.id} 当前在 {st}/，只有 claimed/ 的能完成"
    synced = ""
    repo = _sync_repo(ROOT)
    if repo:
        no = _ticket_number(fm.get("ticket"))
        if not no:
            raise SyncError(f"卡片 {a.id} 没有 GitHub 票号，无法同步关票；请先补票号")
        if st == "open" and not getattr(a, "allow_open", False):
            raise SyncError(f"卡片 {a.id} 当前在 open/，只有 claimed/ 的能完成")
        if st == "open":
            # 历史对齐：GitHub 已关才放行，认领时间缺省不伪造（claimed_* 保持 -）
            view = _gh_or_raise(["issue", "view", no, "--repo", repo,
                                 "--json", "number,state,title"], ROOT, "核对已关票")
            try:
                it = json.loads(view or "{}")
            except ValueError as e:
                raise SyncError(f"gh 输出不是 JSON：{e}")
            if str(it.get("state") or "").upper() != "CLOSED":
                raise SyncError(f"GitHub #{no} 尚未关闭（state={it.get('state')}），"
                                "历史对齐拒绝：先认领或先正常关票")
            synced = f"；GitHub #{no} 已核对为 CLOSED（历史对齐，未再写远端）"
        else:
            body = f"{a.outcome}\n\n看板卡：{fm.get('id', a.id)}"
            _gh_or_raise(["issue", "comment", no, "--repo", repo, "--body", body],
                         ROOT, "关票评论")
            _gh_or_raise(["issue", "close", no, "--repo", repo], ROOT, "关票")
            synced = f"；GitHub #{no} 已同步关票"
    elif st == "open":
        return f"卡片 {a.id} 当前在 open/，只有 claimed/ 的能完成"
    updates = {"state": "done", "closed_at": now(), "outcome": a.outcome}
    if st == "open":
        updates["claimed_by"] = fm.get("claimed_by") or "-"
        updates["claimed_at"] = fm.get("claimed_at") or "-"
    dst = move(p, os.path.join(BOARD, "done"), **updates)
    return f"已完成 {a.id} → {os.path.relpath(dst, ROOT)}{synced}"


def _all_cards():
    """open/claimed/done ＋ archive 下全部卡片（对账用，不含 templates）。"""
    out = list(cards("all"))
    arch = os.path.join(BOARD, "archive")
    if os.path.isdir(arch):
        for base, _dirs, files in os.walk(arch):
            for fn in sorted(files):
                if fn.endswith(".md"):
                    p = os.path.join(base, fn)
                    fm = fm_read(p)
                    if fm.get("id"):
                        out.append(("archive", p, fm))
    return out


def cmd_reconcile(a):
    """只读对账：issue 有卡无 / 卡有 issue 无 / 状态不一致。不改任何文件。"""
    repo = _sync_repo(ROOT)
    if not repo:
        return "未挂 GitHub（issue.platform=none 或无 GitHub 仓）：只用本地看板，无需远端票对账"
    out = _gh_or_raise(["issue", "list", "--repo", repo, "--state", "all",
                        "--limit", "1000", "--json", "number,title,state"],
                       ROOT, "读票对账")
    try:
        issues = json.loads(out or "[]")
    except ValueError as e:
        raise SyncError(f"gh 输出不是 JSON：{e}")
    issue_by_no = {str(it.get("number")): it for it in issues if it.get("number") is not None}
    rows = _all_cards()
    by_ticket = {}
    for st, p, fm in rows:
        no = _ticket_number(fm.get("ticket"))
        if no:
            by_ticket.setdefault(no, []).append((st, p, fm))

    missing_cards, mismatches = [], []
    for no in sorted(issue_by_no, key=lambda x: int(x)):
        it = issue_by_no[no]
        got = by_ticket.get(no, [])
        if not got:
            missing_cards.append((no, it))
            continue
        issue_open = str(it.get("state") or "").upper() == "OPEN"
        for st, p, fm in got:
            if (st in ("open", "claimed")) != issue_open:
                mismatches.append((no, st, it.get("state"), fm.get("id")))
    card_no_issue = []
    for no in sorted(by_ticket, key=lambda x: int(x)):
        if no not in issue_by_no:
            for st, p, fm in by_ticket[no]:
                card_no_issue.append((fm.get("id"), fm.get("ticket"), st))
    unticketed = [(fm.get("id"), st, fm.get("title", ""))
                  for st, p, fm in rows
                  if not _ticket_number(fm.get("ticket")) and st in ("open", "claimed")]

    open_missing = sum(1 for _no, it in missing_cards
                       if str(it.get("state") or "").upper() == "OPEN")
    closed_missing = len(missing_cards) - open_missing
    lim = max(0, int(a.limit))
    lines = [f"对账 repo={repo}：本地卡片 {len(rows)} 张（含归档），GitHub issue {len(issue_by_no)} 张",
             f"issue 有卡无：{len(missing_cards)} 张（open {open_missing} / closed {closed_missing}）"]
    for no, it in missing_cards[:lim]:
        lines.append(f"  - #{no} [{it.get('state','?')}] {(it.get('title') or '')[:70]}")
    if len(missing_cards) > lim:
        lines.append(f"  … 其余 {len(missing_cards) - lim} 张省略（--limit 调大）")
    lines.append(f"卡有 issue 无：{len(card_no_issue)} 张")
    for cid, ticket, st in card_no_issue[:lim]:
        lines.append(f"  - 卡片 {cid} ticket={ticket} state={st}")
    if len(card_no_issue) > lim:
        lines.append(f"  … 其余 {len(card_no_issue) - lim} 张省略（--limit 调大）")
    lines.append(f"状态不一致：{len(mismatches)} 张")
    for no, st, ist, cid in mismatches[:lim]:
        lines.append(f"  - #{no} 卡片 {cid} 在 {st}/，issue 是 {ist}")
    if len(mismatches) > lim:
        lines.append(f"  … 其余 {len(mismatches) - lim} 张省略（--limit 调大）")
    lines.append(f"未开票的本地卡（ticket=-，open/claimed）：{len(unticketed)} 张")
    for cid, st, title in unticketed[:lim]:
        lines.append(f"  - 卡片 {cid} [{st}] {title[:60]}")
    if len(unticketed) > lim:
        lines.append(f"  … 其余 {len(unticketed) - lim} 张省略（--limit 调大）")
    return "\n".join(lines)


def cmd_archive(a):
    """done/ → archive/YYYY-MM/，并生成该月生命周期索引（结构化表格，脚本产出人不写）。"""
    month = a.month or dt.date.today().strftime("%Y-%m")
    rows = [r for r in cards("done")]
    if not rows:
        return f"done/ 为空，无可归档（月={month}）"
    dest = os.path.join(BOARD, "archive", month)
    os.makedirs(dest, exist_ok=True)
    moved, recs = [], []
    for st, p, fm in rows:
        m = (fm.get("closed_at", "-") or "-")[:7] or month
        if a.month and m != month:
            continue
        d = os.path.join(BOARD, "archive", m)
        os.makedirs(d, exist_ok=True)
        shutil.move(p, os.path.join(d, os.path.basename(p)))
        moved.append(fm.get("id", "?"))
        recs.append((m, fm))
    if not moved:
        return f"done/ 里没有属于 {month} 的卡片"
    # 月度生命周期索引
    for m in sorted({r[0] for r in recs}):
        idx = os.path.join(BOARD, "archive", f"{m}.md")
        lines = [f"# 看板生命周期索引 {m}", "",
                 "| id | type | ticket | title | role | 创建 | 认领 | 完成 | 结果 |",
                 "|---|---|---|---|---|---|---|---|---|"]
        for mm, fm in sorted([r for r in recs if r[0] == m], key=lambda x: x[1].get("id", "")):
            lines.append(f"| {fm.get('id','-')} | {fm.get('type','-')} | {fm.get('ticket','-')} | "
                         f"{fm.get('title','-')} | {fm.get('role','-')} | {fm.get('created_at','-')} | "
                         f"{fm.get('claimed_at','-')} | {fm.get('closed_at','-')} | {fm.get('outcome','-')} |")
        with open(idx, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return f"已归档 {len(moved)} 张（{', '.join(moved)}）→ handoff/60-board/archive/{month}/，索引已生成"


def main() -> int:
    ap = argparse.ArgumentParser(description="handoff 看板（60-board）结构化操作")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="新建卡片")
    p.add_argument("--title", required=True)
    p.add_argument("--ticket", default="-", help='票号，如 "#12"；没开票就留 -')
    p.add_argument("--type", default="task", choices=TYPES)
    p.add_argument("--role", default="-",
                   help="角色（岗位）：coordinator/researcher/architect/engineer/designer/writer/reviewer")
    p.add_argument("--persona", default="-", help="人格（委派能力）：worker 等")
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("list", help="列卡片（结构化）")
    p.add_argument("--state", default="all", choices=("all",) + STATES)
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("show", help="看单张全部字段")
    p.add_argument("id")
    p.set_defaults(fn=cmd_show)

    p = sub.add_parser("claim", help="认领（open→claimed）")
    p.add_argument("id")
    p.add_argument("--by", default="agent", help="认领者标识")
    p.set_defaults(fn=cmd_claim)

    p = sub.add_parser("close", help="完成（claimed→done）")
    p.add_argument("id")
    p.add_argument("--outcome", required=True)
    p.add_argument("--allow-open", action="store_true",
                   help="历史对齐：仅当 GitHub 已关且无认领记录时，允许 open/ 直接关卡")
    p.set_defaults(fn=cmd_close)

    p = sub.add_parser("reconcile", help="只读对账 GitHub issue 与本地卡片（不改文件）")
    p.add_argument("--limit", type=int, default=20, help="每类最多列多少条明细（默认 20）")
    p.set_defaults(fn=cmd_reconcile)

    p = sub.add_parser("archive", help="归档 done→archive/YYYY-MM 并生成月度索引")
    p.add_argument("--month", default=None, help="YYYY-MM，默认全部按 closed_at 归月")
    p.set_defaults(fn=cmd_archive)

    a = ap.parse_args()
    if not ROOT or not BOARD:
        print("找不到项目仓：请在 git 仓内运行，或设 KAI_REPO_ROOT 指向仓根", file=sys.stderr)
        return 2
    try:
        print(a.fn(a))
    except SyncError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
