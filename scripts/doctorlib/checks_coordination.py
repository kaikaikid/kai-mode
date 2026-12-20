"""协调账本结构门（coordination-ledger，ADR-0076 D4 / #169）。

判据口径复刻 scripts/coordination.py（#164 正本）的 checksum / overlaps /
cmd_check：schema、逐条校验和、frozen 必有 ac_hash、进行中条目（ACTIVE 五态，
与 cmd_check 的 seen_active 口径一致）同 region 触碰面重叠须有 overlap_note 留痕；
终态 closed/released/expired 只验校验和与状态枚举，不进 ACTIVE、不参与重叠检查。
本文件不 import coordination.py——它不在本分支基线里（主仓未提交件），
复刻时在下注释注明出处，改口径要两边同改。

验两个落点：
- 真实账本：env KAI_COORD_LEDGER 优先，否则 ~/OpenBot/Shared/kai-team/
  coordination-ledger.json（路径口径同 coordination.py default_ledger）；
  缺失则该落点 skip 并写明原因（CI 检不出仓外账本时不假红，V2）。
- 仓内 fixture：scripts/tests/fixtures/coordination-ledger.json，常态参与
  结构验证（CI 里只有它在场，脚本逻辑靠它续命）。
任一在场落点判红 → 本项红；都在场且合规 → 绿；都不在场 → skip。
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from .common import *  # noqa: F401,F403  (KEEP: root/ms conventions)

# 以下常量与算法逐项复刻 scripts/coordination.py（改口径先改那边，这里同步）。
SCHEMA = "coordination-ledger/1"
ACTIVE = ("registered", "drafting", "frozen", "claimed", "closing")
TERMINAL = ("closed", "released", "expired")
GENERATED_PREFIXES = ("docs/adr/README.md", "manual/", "boards/", "handoff/60-board/")
KNOWN_STATUSES = ACTIVE + TERMINAL
EXPIRE_DAYS = 7  # 同 coordination.py：ACTIVE 条目超此天数未更新只提示、不判红（离线口径）
FIXTURE_REL = os.path.join("scripts", "tests", "fixtures", "coordination-ledger.json")


def _checksum(entry: dict) -> str:
    """复刻 coordination.py checksum：去 checksum 键、sort_keys、sha256[:16]。"""
    body = {k: v for k, v in entry.items() if k != "checksum"}
    raw = json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _overlaps(a, b):
    """复刻 coordination.py overlaps：生成物豁免 + 等值/互为目录前缀。"""
    hits = []
    for x in a or []:
        if str(x).startswith(GENERATED_PREFIXES):
            continue
        for y in b or []:
            if str(y).startswith(GENERATED_PREFIXES):
                continue
            if x == y or str(x).startswith(str(y) + "/") or str(y).startswith(str(x) + "/"):
                hits.append(f"{x} × {y}")
    return hits


def _age_days(entry):
    """复刻 coordination.py _age_days：距 updated_at 的天数，解析不了返回 None。"""
    try:
        t = time.strptime((entry.get("updated_at") or "")[:19], "%Y-%m-%dT%H:%M:%S")
    except (ValueError, TypeError):
        return None
    return (time.time() - time.mktime(t)) / 86400


def stale_hints(data, label: str) -> list[str]:
    """离线僵尸提示（与 coordination.py cmd_check 同口径）：ACTIVE 超期未更新的条目
    列成提示串进 ok 详情，不判红；镜像票是否已关离线判不了，要对账走
    coordination.py check --reconcile（显式开关、走 gh），doctor 默认不碰网络。"""
    hints: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        return hints
    for e in data["entries"]:
        if not isinstance(e, dict) or e.get("status") not in ACTIVE:
            continue
        age = _age_days(e)
        if age is not None and age > EXPIRE_DAYS:
            ticket_part = f" ticket={e['ticket']}" if e.get("ticket") else ""
            hints.append(f"{label} {e.get('id')} 状态 {e.get('status')} 已 {age:.0f} 天未更新{ticket_part}")
    return hints


def validate_ledger_data(data, label: str) -> list[str]:
    """对已解析的账本 dict 跑 cmd_check 同口径四查，返回问题串列表（带 label 前缀）。"""
    problems: list[str] = []
    if not isinstance(data, dict):
        return [f"{label}：账本顶层不是 JSON 对象（schema 不符）"]
    if data.get("schema") != SCHEMA:
        problems.append(f"{label}：schema 不符（got {data.get('schema')!r}，期望 {SCHEMA!r}）")
    entries = data.get("entries")
    if not isinstance(entries, list):
        problems.append(f"{label}：entries 不是列表")
        return problems
    seen_active: list[dict] = []
    for e in entries:
        if not isinstance(e, dict):
            problems.append(f"{label}：条目不是对象：{e!r}")
            continue
        eid = e.get("id") or "<无id>"
        if e.get("checksum") != _checksum(e):
            problems.append(f"{label}：{eid} 校验和不符（疑似手改账本）")
        if e.get("status") not in KNOWN_STATUSES:
            problems.append(f"{label}：{eid} 状态未知 {e.get('status')!r}")
        if e.get("status") == "frozen" and not e.get("ac_hash"):
            problems.append(f"{label}：{eid} frozen 但无 ac_hash")
        if e.get("status") in ACTIVE:
            for o in seen_active:
                if o.get("region_id") == e.get("region_id"):
                    hits = _overlaps(e.get("touchset") or [], o.get("touchset") or [])
                    if hits and not e.get("overlap_note"):
                        problems.append(f"{label}：{eid} 与 {o.get('id')} 触碰面重叠未留痕：{'; '.join(hits)}")
            seen_active.append(e)
    return problems


def _validate_file(path: Path, label: str) -> tuple[list[str], int, list[str]]:
    """验一个账本文件，返回 (问题列表, 条目数, 离线提示列表)。读不出/解析不了也算问题（在场就得合规）。"""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{label}：账本读不出/解析失败（{exc!r}）"], 0, []
    problems = validate_ledger_data(data, label)
    n = len(data.get("entries") or []) if isinstance(data, dict) else 0
    return problems, n, stale_hints(data, label)


def _real_ledger_path() -> Path:
    """真实账本路径口径同 coordination.py default_ledger。"""
    env = os.environ.get("KAI_COORD_LEDGER")
    if env:
        return Path(env)
    return Path.home() / "OpenBot" / "Shared" / "kai-team" / "coordination-ledger.json"


def chk_coordination_ledger(root, ms):
    """协调账本结构：schema/逐条校验和/frozen ac_hash/进行中重叠留痕（真实账本＋仓内 fixture）。"""
    targets: list[tuple[str, Path]] = [("真实账本", _real_ledger_path())]
    targets.append(("fixture", Path(root) / FIXTURE_REL))

    problems: list[str] = []
    checked: list[str] = []
    hints: list[str] = []
    missing_reasons: list[str] = []
    for label, path in targets:
        if not path.exists():
            missing_reasons.append(f"{label} 缺失（{path}）")
            continue
        probs, n, file_hints = _validate_file(path, label)
        problems.extend(probs)
        hints.extend(file_hints)
        checked.append(f"{label} {path}：{n} 条")
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    if not checked:
        return "skip", "协调账本未在场：" + "；".join(missing_reasons) + "（真实账本缺失跳过本机面，仓内 fixture 缺失跳过 CI 面）"
    tail = ("；未在场：" + "；".join(missing_reasons)) if missing_reasons else ""
    hint_tail = ("；对账提示（离线：" + "；".join(hints) + "）") if hints else ""
    return "ok", "协调账本结构合规（" + "；".join(checked) + "；schema/校验和/ac_hash/重叠留痕全过）" + hint_tail + tail
