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
  python scripts/coordination.py check
  python scripts/coordination.py list --region kai-mode-user

退出码：0 正常；2 触碰面与进行中条目重叠（register 默认拒绝，--allow-overlap 放行并留痕）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

SCHEMA = "coordination-ledger/1"
ACTIVE = ("registered", "drafting", "frozen", "claimed", "closing")
# 生成物豁免：构建产物天然多人同改，只在收口时重生成，不参与触碰面拦截。
GENERATED_PREFIXES = ("docs/adr/README.md", "manual/", "boards/", "handoff/60-board/")
EXPIRE_DAYS = 7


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
        if e["status"] in ("claimed", "closing"):
            upd = e.get("updated_at", "")
            try:
                t = time.strptime(upd[:19], "%Y-%m-%dT%H:%M:%S")
                age = (time.time() - time.mktime(t)) / 86400
                if age > EXPIRE_DAYS:
                    print(f"提示：{e['id']} 状态 {e['status']} 已 {age:.0f} 天未更新（只报告，不自动释放）")
            except (ValueError, TypeError):
                pass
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

    p = sub.add_parser("list")
    p.add_argument("--region", default="")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("check")
    p.set_defaults(fn=cmd_check)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
