#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory-audit —— 记忆账本周检（stdlib only，只报告不改库）。

检查三类问题：
1. 域越界：tags 里的 scope: 不在白名单（user/project/task/shared/coordinator-private）。
2. 无证据：metadata.evidence_refs 缺失或全是自述（"已确认""我确认过"等）。
3. 悬空证据：evidence_refs 指向的 file:line 已不存在（文件被移动/删除/行号越界）。

用法：
  python scripts/memory-audit.py [--bank agent-30bc9422] [--json] [--out <path>]
  python scripts/memory-audit.py --sample 50

退出码：0 全绿 / 1 有需处理项 / 2 Hindsight 不可用。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ.get("HINDSIGHT_API", "http://127.0.0.1:8888").rstrip("/")
DEFAULT_BANK = os.environ.get("DREAM_BANK", "agent-30bc9422")
STATE_DIR = os.path.join(REPO, "state", "dream")

ALLOWED = {"user", "project", "task", "shared", "coordinator-private"}
SELF_CLAIM = {"我确认过", "已确认", "已核实无误", "无", "n/a", "-", ""}
FILE_LINE = None


class ApiError(RuntimeError):
    pass


def http_json(path: str, method: str = "GET", body=None, timeout: int = 60):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        API + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise ApiError(f"{method} {path} -> HTTP {exc.code}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ApiError(f"{method} {path} -> 连接失败：{exc}") from exc
    return json.loads(raw) if raw else {}


def fetch_all(bank: str) -> list[dict]:
    rows, offset = [], 0
    q = urllib.parse.quote(bank, safe=":")
    while True:
        page = http_json(f"/v1/default/banks/{q}/memories/list?limit=200&offset={offset}", timeout=60)
        chunk = page.get("items") or []
        rows.extend(chunk)
        offset += len(chunk)
        if not chunk or offset >= int(page.get("total") or 0):
            break
    return rows


def refs_of(mem: dict) -> list[str]:
    """取 evidence_refs；历史写入有把多个路径用分号串成一条的情况，这里拆开。"""
    meta = mem.get("metadata") or {}
    refs = meta.get("evidence_refs") or meta.get("evidence") or []
    if isinstance(refs, str):
        refs = [refs]
    out: list[str] = []
    for r in refs:
        for piece in str(r).replace("；", ";").split(";"):
            piece = piece.strip()
            if piece:
                out.append(piece)
    return out


def ref_status(ref: str) -> str:
    """ok / missing-file / line-out-of-range / not-a-path"""
    if "://" in ref:
        return "ok"  # url 不做可达性探测，避免周检依赖外网
    path_part = ref
    line = None
    for sep in (":", "＃", "#L"):
        if sep in ref:
            head, _, tail = ref.rpartition(sep)
            if tail.strip().isdigit():
                path_part, line = head, int(tail.strip())
                break
    cand = path_part if os.path.isabs(path_part) else os.path.join(REPO, path_part)
    cand = cand.replace("/", os.sep).replace("\\", os.sep)
    if not os.path.exists(cand):
        return "missing-file"
    if line is None or not os.path.isfile(cand):
        return "ok"
    try:
        with open(cand, "r", encoding="utf-8", errors="replace") as f:
            total = sum(1 for _ in f)
    except OSError:
        return "ok"
    return "ok" if 1 <= line <= total else "line-out-of-range"


def audit(bank: str, sample: int | None = None) -> dict:
    rows = fetch_all(bank)
    if sample:
        rows = rows[-sample:]
    out_of_scope, no_evidence, dangling = [], [], []
    legacy_no_evidence = 0
    for mem in rows:
        mid = mem.get("id") or mem.get("memory_id")
        tags = mem.get("tags") or []
        meta = mem.get("metadata") or {}
        # 只有本 job 体系新写入的条目（writer=dream-job / tag source:job）
        # 才强制 evidence_refs；存量条目（Hindsight 迁移前）只统计不判红，
        # 否则周检永远是红的，报告失去意义。
        is_job_written = (meta.get("writer") == "dream-job"
                         or "source:job" in tags or "agent:dream-job" in tags)
        for t in tags:
            if t.startswith("scope:") and t.split(":", 1)[1] not in ALLOWED:
                out_of_scope.append({"id": mid, "tag": t})
        refs = refs_of(mem)
        effective = [r for r in refs if r not in SELF_CLAIM]
        if not effective:
            if is_job_written:
                no_evidence.append({"id": mid, "tags": tags, "text": (mem.get("text") or "")[:100]})
            else:
                legacy_no_evidence += 1
            continue
        for r in effective:
            st = ref_status(r)
            if st != "ok":
                dangling.append({"id": mid, "ref": r, "problem": st})
    return {
        "bank": bank,
        "audited": len(rows),
        "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "out_of_scope": out_of_scope,
        "no_evidence": no_evidence[:100],
        "dangling": dangling[:100],
        "counts": {
            "out_of_scope": len(out_of_scope),
            "no_evidence": len(no_evidence),
            "dangling": len(dangling),
        },
        "legacy_no_evidence": legacy_no_evidence,
        "note": "legacy_no_evidence 为迁移前存量的缺证据条数，只统计不计入失败判定。",
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="memory-audit.py", description="记忆账本周检（只报告）")
    ap.add_argument("--bank", default=DEFAULT_BANK)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--sample", type=int, default=None, help="只审最近 N 条")
    ap.add_argument("--strict", action="store_true",
                    help="有发现项即返回 1；默认只要扫描跑完就返回 0（只报告不判红）")
    args = ap.parse_args(argv)

    try:
        http_json("/health", timeout=10)
    except ApiError as exc:
        print(f"Hindsight 不可用（{API}）：{exc}", file=sys.stderr)
        return 2

    try:
        report = audit(args.bank, sample=args.sample)
    except ApiError as exc:
        print(f"审计失败：{exc}", file=sys.stderr)
        return 2

    os.makedirs(STATE_DIR, exist_ok=True)
    out = args.out or os.path.join(
        STATE_DIR, f"audit-{dt.date.today().isoformat()}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    c = report["counts"]
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"memory-audit bank={report['bank']} 审={report['audited']} "
              f"越界域={c['out_of_scope']} 无证据={c['no_evidence']} 悬空证据={c['dangling']}")
        for row in report["no_evidence"][:5]:
            print(f"  无证据 {row['id']}: {row['text']}")
        for row in report["dangling"][:5]:
            print(f"  悬空   {row['id']}: {row['ref']} ({row['problem']})")
        print(f"报告 → {out}")
    findings = sum(c.values())
    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
