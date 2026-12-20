#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""薄总控账本（ADR-0076）：跨会话意图登记、冻结、认领、收口的唯一脚本入口。

账本是机器可读的 JSON 台账（默认在共享团队目录），只管状态不管票面正文；
票的生命周期以看板卡为准，账本镜像票号。绕过本脚本手改账本会在 check 时
因校验和不符判红。

用法示例：
  python scripts/coordination.py register --title "改 gold 路由" --region kai-mode-user --touchset skills/gold/SKILL.md,docs/adr --owner reinhardt --ticket "#159"
  python scripts/coordination.py freeze CTR-0001 --ac-text "AC 全文或摘要"
  python scripts/coordination.py claim CTR-0001 --by exec-lead
  python scripts/coordination.py close CTR-0001 --reason "已验收合并，票 #159 关闭"
  python scripts/coordination.py expire CTR-0002 --reason "超期未更新，人工确认释放"
  python scripts/coordination.py check
  python scripts/coordination.py list --region kai-mode-user

退出码：0 正常；2 触碰面与进行中条目重叠（register 默认拒绝，--allow-overlap 放行并留痕），
或 close/expire 的状态/时限不满足拒绝条件。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

SCHEMA = "coordination-ledger/1"
ACTIVE = ("registered", "drafting", "frozen", "claimed", "closing")
# 终态：不参与进行中触碰面重叠检查（closed=正常收口，expired=超期人工过期，released=显式释放）。
TERMINAL = ("closed", "released", "expired")
# 生成物豁免：构建产物天然多人同改，只在收口时重生成，不参与触碰面拦截。
GENERATED_PREFIXES = ("docs/adr/README.md", "manual/", "boards/", "handoff/60-board/")
EXPIRE_DAYS = 7
# 可过期状态：registered/drafting 是「只登记未认领」的僵尸高发态（镜像票已关、
# 条目还活着挡触碰面），2026-12-20 起与 claimed/closing 一并可 expire；
# frozen 不在内（已冻验收文本、还没认领，回收走 release 显式释放）。
EXPIRE_STATES = ("registered", "drafting", "claimed", "closing")


def default_ledger() -> Path:
    env = os.environ.get("KAI_COORD_LEDGER")
    if env:
        return Path(env)
    return Path.home() / "OpenBot" / "Shared" / "kai-team" / "coordination-ledger.json"


def checksum(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def ac_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


class LedgerLock:
    def __init__(self, ledger: Path):
        self.lock_path = ledger.with_suffix(".lock")
        self.handle = None

    def __enter__(self):
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.lock_path, "a+b")
        if self.handle.seek(0, os.SEEK_END) == 0:
            self.handle.write(b"\0")
            self.handle.flush()
        try:
            import msvcrt
            self.handle.seek(0)
            msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
        except (ImportError, OSError):
            pass  # 非 Windows 或已锁：尽力而为，靠重试提示
        return self

    def __exit__(self, *exc):
        if self.handle is not None:
            try:
                import msvcrt
                self.handle.seek(0)
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            except (ImportError, OSError):
                pass
            self.handle.close()
        return False


def load(ledger: Path) -> dict:
    if not ledger.exists():
        return {"schema": SCHEMA, "entries": []}
    data = json.loads(ledger.read_text(encoding="utf-8"))
    if data.get("schema") != SCHEMA:
        raise SystemExit(f"账本 schema 不符：{data.get('schema')!r}，期望 {SCHEMA}")
    return data


def save(ledger: Path, data: dict) -> None:
    tmp = ledger.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, ledger)


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def overlaps(a: list[str], b: list[str]) -> list[str]:
    hits = []
    for x in a:
        if x.startswith(GENERATED_PREFIXES):
            continue
        for y in b:
            if y.startswith(GENERATED_PREFIXES):
                continue
            if x == y or x.startswith(y + "/") or y.startswith(x + "/"):
                hits.append(f"{x} × {y}")
    return hits


def find(data: dict, eid: str) -> dict:
    for e in data["entries"]:
        if e["id"] == eid:
            return e
    raise SystemExit(f"找不到条目 {eid}")


def stamp(entry: dict) -> None:
    entry["updated_at"] = now()
    entry["checksum"] = checksum(entry)


def cmd_register(args) -> int:
    ledger = Path(args.ledger)
    touch = [t.strip().strip("/") for t in args.touchset.split(",") if t.strip()]
    with LedgerLock(ledger):
        data = load(ledger)
        bad = []
        for e in data["entries"]:
            if e["status"] in ACTIVE and e["region_id"] == args.region:
                hits = overlaps(touch, e.get("touchset") or [])
                if hits:
                    bad.append((e["id"], hits))
        if bad and not args.allow_overlap:
            for eid, hits in bad:
                print(f"拒绝登记：与进行中条目 {eid} 触碰面重叠：{'; '.join(hits)}")
            print("提示：先收口先行条目、合并规划，或确认无碍时加 --allow-overlap 并留痕。")
            return 2
        seq = max([int(e["id"].split("-")[1]) for e in data["entries"]] or [0]) + 1
        entry = {
            "id": f"CTR-{seq:04d}",
            "title": args.title,
            "region_id": args.region,
            "touchset": touch,
            "owner": args.owner,
            "ticket": args.ticket or "",
            "status": "registered",
            "ac_hash": "",
            "created_at": now(),
            "updated_at": now(),
        }
        if bad:
            entry["overlap_note"] = "; ".join(f"{i}: {'; '.join(h)}" for i, h in bad)
        stamp(entry)
        data["entries"].append(entry)
        save(ledger, data)
    print(f"已登记 {entry['id']}（{entry['status']}）touchset={touch}" + ("（overlap 留痕）" if bad else ""))
    return 0


def cmd_freeze(args) -> int:
    ledger = Path(args.ledger)
    with LedgerLock(ledger):
        data = load(ledger)
        e = find(data, args.id)
        e["ac_hash"] = ac_hash(args.ac_text)
        e["status"] = "frozen"
        stamp(e)
        save(ledger, data)
    print(f"{e['id']} 已冻结 ac_hash={e['ac_hash']}")
    return 0


def cmd_claim(args) -> int:
    ledger = Path(args.ledger)
    with LedgerLock(ledger):
        data = load(ledger)
        e = find(data, args.id)
        if e["status"] != "frozen":
            print(f"拒绝认领：{e['id']} 状态是 {e['status']}，须先 freeze")
            return 2
        e["status"] = "claimed"
        e["claimed_by"] = args.by
        stamp(e)
        save(ledger, data)
    print(f"{e['id']} 已认领 by={args.by}")
    return 0


def cmd_release(args) -> int:
    ledger = Path(args.ledger)
    with LedgerLock(ledger):
        data = load(ledger)
        e = find(data, args.id)
        e["status"] = "released"
        e["release_reason"] = args.reason
        stamp(e)
        save(ledger, data)
    print(f"{e['id']} 已释放：{args.reason}")
    return 0


def _age_days(entry: dict):
    """距 updated_at 的天数（与 cmd_check 同口径：取前 19 位 %Y-%m-%dT%H:%M:%S）；解析不了返回 None。"""
    upd = entry.get("updated_at", "")
    try:
        t = time.strptime(upd[:19], "%Y-%m-%dT%H:%M:%S")
    except (ValueError, TypeError):
        return None
    return (time.time() - time.mktime(t)) / 86400


def _ticket_number(ticket: str):
    """从镜像票号（#156 / 156 / xxx#156 等形态）里取纯数字号；取不到返回 None。"""
    ticket = (ticket or "").strip()
    m = re.search(r"#(\d+)", ticket)
    if m:
        return m.group(1)
    if ticket.isdigit():
        return ticket
    return None


def _gh_ticket_state(ticket: str):
    """--reconcile 时用 gh 查镜像票状态。返回 (state 或 None, 说明)。

    gh 不在场、无网络或查询失败一律返回 (None, 原因)，由调用方打印 skip 不判红；
    命令可被 env KAI_COORD_GH 覆盖（测试注入假 gh 用），值可用引号带参数。
    """
    num = _ticket_number(ticket)
    if num is None:
        return None, f"票号 {ticket!r} 里没有数字号，无法对账"
    cmd = shlex.split(os.environ.get("KAI_COORD_GH", "gh"))
    if not cmd:
        return None, "gh 命令为空"
    try:
        r = subprocess.run([*cmd, "issue", "view", num, "--json", "state"],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"gh 不可用/无网络（{exc}）"
    if r.returncode != 0:
        err = (r.stderr or r.stdout or "").strip().splitlines()
        return None, f"gh 查询失败 rc={r.returncode}：{err[0] if err else '无输出'}"
    try:
        state = json.loads(r.stdout).get("state", "")
    except (ValueError, AttributeError):
        return None, f"gh 输出解析不了：{r.stdout.strip()[:80]!r}"
    return state, ""


def _reason_or_reject(args, action: str):
    """留痕必填：--reason 空串/纯空白一律拒绝（rc=2），不留空痕。返回 None 表示可继续。"""
    reason = (getattr(args, "reason", "") or "")
    if not reason.strip():
        print(f"拒绝{'收口' if action == 'close' else '过期'}：--reason 必填留痕，不能为空或纯空白")
        return 2
    return None


def cmd_close(args) -> int:
    """正常收口：claimed/closing → 终态 closed，必填 --reason 留痕（空/纯空白拒）；终态条目拒绝重复 close。"""
    rejected = _reason_or_reject(args, "close")
    if rejected is not None:
        return rejected
    ledger = Path(args.ledger)
    with LedgerLock(ledger):
        data = load(ledger)
        e = find(data, args.id)
        if e["status"] in TERMINAL:
            print(f"拒绝收口：{e['id']} 已是终态 {e['status']}，不可重复 close")
            return 2
        if e["status"] not in ("claimed", "closing"):
            print(f"拒绝收口：{e['id']} 状态是 {e['status']}，仅 claimed/closing 可 close（先 claim）")
            return 2
        e["status"] = "closed"
        e["close_reason"] = args.reason
        stamp(e)
        save(ledger, data)
    print(f"{e['id']} 已收口 closed：{args.reason}")
    return 0


def cmd_expire(args) -> int:
    """显式过期：超过 EXPIRE_DAYS 未更新的 EXPIRE_STATES → 终态 expired，必填 --reason 留痕（空/纯空白拒）。

    不自动释放（check 里只报告提示）；给 id 时只处理该条，未超期或非可过期状态拒绝；
    不给 id 时扫描全部可过期状态，把已超期的逐条转 expired，无一条超期则拒绝。"""
    rejected = _reason_or_reject(args, "expire")
    if rejected is not None:
        return rejected
    ledger = Path(args.ledger)
    with LedgerLock(ledger):
        data = load(ledger)
        if args.id:
            e = find(data, args.id)
            if e["status"] not in EXPIRE_STATES:
                print(f"拒绝过期：{e['id']} 状态是 {e['status']}，仅 {'/'.join(EXPIRE_STATES)} 可 expire")
                return 2
            age = _age_days(e)
            if age is None or age <= EXPIRE_DAYS:
                shown = f"{age:.1f}" if age is not None else "未知"
                print(f"拒绝过期：{e['id']} 未超期（{shown} 天 ≤ {EXPIRE_DAYS} 天）")
                return 2
            e["status"] = "expired"
            e["expire_reason"] = args.reason
            stamp(e)
            save(ledger, data)
            print(f"{e['id']} 已过期 expired（{age:.1f} 天未更新）：{args.reason}")
            return 0
        done = []
        for e in data["entries"]:
            if e.get("status") not in EXPIRE_STATES:
                continue
            age = _age_days(e)
            if age is not None and age > EXPIRE_DAYS:
                e["status"] = "expired"
                e["expire_reason"] = args.reason
                stamp(e)
                done.append(e["id"])
        if not done:
            print(f"拒绝过期：没有超过 {EXPIRE_DAYS} 天未更新的 {'/'.join(EXPIRE_STATES)} 条目")
            return 2
        save(ledger, data)
    print(f"已过期 expired：{', '.join(done)}：{args.reason}")
    return 0


def cmd_list(args) -> int:
    data = load(Path(args.ledger))
    for e in data["entries"]:
        if args.region and e["region_id"] != args.region:
            continue
        print(f"{e['id']} [{e['status']}] {e['region_id']} owner={e['owner']} ticket={e['ticket'] or '-'} touch={','.join(e.get('touchset') or [])} {e['title']}")
    return 0


def cmd_check(args) -> int:
    data = load(Path(args.ledger))
    problems = []
    seen_active: list[dict] = []
    for e in data["entries"]:
        if e.get("checksum") != checksum(e):
            problems.append(f"{e['id']}：校验和不符（疑似手改账本）")
        if e["status"] == "frozen" and not e.get("ac_hash"):
            problems.append(f"{e['id']}：frozen 但无 ac_hash")
        if e["status"] in ACTIVE:
            for o in seen_active:
                if o["region_id"] == e["region_id"]:
                    hits = overlaps(e.get("touchset") or [], o.get("touchset") or [])
                    if hits and not e.get("overlap_note"):
                        problems.append(f"{e['id']} 与 {o['id']} 触碰面重叠未留痕：{'; '.join(hits)}")
            seen_active.append(e)
        # 离线僵尸提示：ACTIVE 条目超期未更新就报（镜像票是否已关离线判不了，
        # 只报天数和状态；要对票状态须显式 --reconcile 走 gh，默认 check 不碰网络）。
        if e["status"] in ACTIVE:
            age = _age_days(e)
            if age is not None and age > EXPIRE_DAYS:
                ticket_part = f" ticket={e['ticket']}" if e.get("ticket") else ""
                print(f"提示：{e['id']} 状态 {e['status']} 已 {age:.0f} 天未更新{ticket_part}（只报告，不自动释放；可用 expire 回收，或 check --reconcile 对账镜像票）")
        if getattr(args, "reconcile", False) and e["status"] in ACTIVE and e.get("ticket"):
            state, note = _gh_ticket_state(e["ticket"])
            if state is None:
                print(f"对账 skip：{e['id']} ticket={e['ticket']} {note}（无网络/gh 时不判红）")
            elif state.upper() == "CLOSED":
                problems.append(f"{e['id']}：镜像票 {e['ticket']} 已关闭但条目仍为 {e['status']}（僵尸条目，建议 expire/release 回收）")
            else:
                print(f"对账通过：{e['id']} ticket={e['ticket']} 状态 {state.upper()}")
    if problems:
        for p in problems:
            print(f"FAIL {p}")
        return 1
    print(f"账本 OK：{len(data['entries'])} 条，校验和与重叠检查通过")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="薄总控账本（ADR-0076）")
    ap.add_argument("--ledger", default=str(default_ledger()), help="账本路径（默认 Shared/kai-team/coordination-ledger.json）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("register")
    p.add_argument("--title", required=True)
    p.add_argument("--region", required=True, help="项目地图 region-id")
    p.add_argument("--touchset", required=True, help="逗号分隔的相对路径")
    p.add_argument("--owner", required=True)
    p.add_argument("--ticket", default="")
    p.add_argument("--allow-overlap", action="store_true")
    p.set_defaults(fn=cmd_register)

    p = sub.add_parser("freeze")
    p.add_argument("id")
    p.add_argument("--ac-text", required=True)
    p.set_defaults(fn=cmd_freeze)

    p = sub.add_parser("claim")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.set_defaults(fn=cmd_claim)

    p = sub.add_parser("release")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=cmd_release)

    p = sub.add_parser("close")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=cmd_close)

    p = sub.add_parser("expire")
    p.add_argument("id", nargs="?", default="")
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=cmd_expire)

    p = sub.add_parser("list")
    p.add_argument("--region", default="")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("check")
    p.add_argument("--reconcile", action="store_true",
                   help="显式对账：用 gh 查 ACTIVE 条目的镜像票状态，票已关条目还活着判红；无 gh/无网 skip 不红（默认不开启，不依赖网络）")
    p.set_defaults(fn=cmd_check)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
