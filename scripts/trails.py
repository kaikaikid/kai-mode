"""trails.py —— 五符号时间衰减路由账本（kai-mode 落地原型）

语义复刻自 SOP.md v0.3.9 `sop_md/core/trails.py`，纯 stdlib、零依赖。
相对原项目做三处加固（原项目均缺失）：

1. `x` 写入强制 signoff 校验。原项目只在 MCP 工具描述里承诺"需人工签名确认"，
   `cmd_trail` 代码里并无该校验，等于把安全底线放在一句说明文字上。
2. 提供 `gate()` 布尔接口。原项目只输出人读文本摘要，没有可供程序判定的函数，
   因此无法被门禁调用，只能在上下文里"说服"模型。
3. `req:` 支持多个前置条件。原项目 `TRAIL_REQ_PATTERN` 带 `$` 锚定，只有行尾一个
   能被识别，多条件场景会静默丢失。

保留原项目的全部求值语义，含三处文档未写的隐藏逻辑：
  - 新 `+` 晚于旧 `x` 且分数为负时，分数先归零再加分（residual deadlock 修复）
  - `~` 早于最后一次 `+` 时整条跳过（避免陈旧冷却永久卡住端点）
  - `faded` 判据为 |score| < 0.15 且距最后活动 >= 90 天

行格式：`YYYY-MM-DD | <symbol> | <target> | <note>`
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import logging
import math
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# ---------------------------------------------------------------- 常量

VALID_SYMBOLS = {"+", "-", "x", "~", "!"}

# symbol -> (weight, half_life_days)；`~` 与 `!` 不参与打分
WEIGHTS: dict[str, tuple[float, float]] = {
    "+": (1.0, 30.0),
    "-": (-0.6, 45.0),
    "x": (-2.5, 150.0),
}

INHIBIT_THRESHOLD = -0.15   # score <= 此值判为 inhibited
FADED_SCORE_BAND = 0.15     # |score| < 此值且久未活动 -> faded
FADED_IDLE_DAYS = 90
SOFT_CAP_LINES = 150
OLD_INHIBIT_DAYS = 150      # x 超过此天数仍拦，但提示人工复检

# note 长度上限（字符，含 `until:` / `req:` / `signoff:` 标签）。账本是人写的，
# 理由随手写长就把注入块顶破 ADR-0055 I4 的「单条 <=300 字符」验收线：
# 实测 1 条 note 200 字符的否决单条注入 +429，远超 300。上限取 96 是因为
# 单条注入 = 基准 228 + (note 长度 - 28)，96 字符时约 296，仍在 300 以内。
NOTE_MAX_CHARS = 96
NOTE_ELLIPSIS = "…"
NOTE_TAG_RE = re.compile(r"\b(?:until|req|signoff):[^\s;,|]+")

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:T.*)?$")
UNTIL_RE = re.compile(r"\buntil:(\d{4}-\d{2}-\d{2})\b")
REQ_RE = re.compile(r"\breq:([^\s;,|]+)")   # 有意不带 `$`，支持多前置条件
SIGNOFF_RE = re.compile(r"\bsignoff:([^\s;,|]+)")

TRAILS_HEADER = (
    "# trails.log — append-only routing ledger (5 symbols: + - x ~ !)\n"
    "# format: YYYY-MM-DD | <sym> | <target> | <note>\n"
    "# `x` requires human signoff: note MUST contain signoff:<who>\n"
)


# ---------------------------------------------------------------- 解析

def parse_date(raw: str) -> dt.date | None:
    if not DATE_RE.match(raw):
        return None
    try:
        return dt.date.fromisoformat(raw)
    except ValueError:
        return None


def parse_line(line: str, seq: int = 0) -> dict[str, Any] | None:
    """解析一行 trail。无效行返回 None（与原文一致：静默跳过，由 lint 负责报警）。"""
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    parts = [p.strip() for p in s.split("|", 3)]
    if len(parts) < 4:
        return None
    d_raw, sym, target_raw, note = parts
    if sym not in VALID_SYMBOLS:
        return None
    m = DATE_PREFIX_RE.match(d_raw)
    if not m:
        return None
    ev_date = parse_date(m.group(1))
    if ev_date is None:
        return None
    target = target_raw[7:].strip() if target_raw.startswith("target:") else target_raw
    if not target or any(ch.isspace() for ch in target):
        return None
    return {
        "date": ev_date,
        "seq": seq,
        "sym": sym,
        "target": target,
        "note": note,
        "line": s,
    }


class TrailReadError(RuntimeError):
    """账本存在但读不出来（不是普通文件、权限拒绝、IO 失败、中央库读端不可用）。

    这类情况必须让调用方看见。把「读不到」当成「没有否决」，等于把结构故障洗成放行
    信号：gate 会 rc=0 输出 "no trail"，比直接报错危险得多。
    """


# 去重键：一行账本的语义内容。同一条记录同时落在仓内与中央库时只能算一次。
EVENT_KEY_FIELDS = ("date", "sym", "target", "note")


def _read_one(p: Path) -> str:
    """读一份账本。文件不存在返回空串（未启用）；存在但读不出来抛 TrailReadError。"""
    try:
        st = p.stat()
    except FileNotFoundError:
        return ""
    except OSError as exc:
        raise TrailReadError(f"账本路径不可访问：{p}（{exc}）") from exc
    if stat.S_ISDIR(st.st_mode):
        raise TrailReadError(f"账本路径是目录，不是账本文件：{p}")
    if not stat.S_ISREG(st.st_mode):
        raise TrailReadError(f"账本路径不是普通文件：{p}")
    try:
        return p.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        raise TrailReadError(f"账本不可读：{p}（{exc}）") from exc


def _dedupe(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按内容键幂等去重，保留先出现的一份（仓内账本排在前），丢弃条数走 warning。"""
    kept: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    dropped = 0
    for ev in events:
        key = tuple(ev[f] for f in EVENT_KEY_FIELDS)
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        kept.append(ev)
    if dropped:
        log.warning(
            "trails 合并读去重：丢弃 %d 条重复记录（键 date/sym/target/note，保留先出现的一份）",
            dropped,
        )
    return kept


def load_events(paths: list[Path]) -> list[dict[str, Any]]:
    """合并多个 trails.log，按 (date, seq) 排序重放，再按内容键幂等去重。

    去重不是洁癖：同一行在两处各有一份时会双倍计分——实测一行 `x` 从 score -1.2
    变 -2.4，100 天前的记录从 faded 翻成 inhibited，分类直接错。
    """
    events: list[dict[str, Any]] = []
    seq = 0
    for p in paths:
        text = _read_one(Path(p))
        if not text:
            continue
        for raw in text.splitlines():
            seq += 1
            ev = parse_line(raw, seq)
            if ev:
                events.append(ev)
    events.sort(key=lambda e: (e["date"], e["seq"]))
    return _dedupe(events)


# ---------------------------------------------------------------- 求值

def _new_state() -> dict[str, Any]:
    return {
        "score": 0.0,
        "last_pos": None, "last_pos_key": None,
        "last_neg": None, "last_neg_key": None,
        "hard_inhibit": None, "hard_inhibit_key": None,
        "cooldown_until": None, "cooldown_key": None,
        "cooldown_reqs": [],
        "last_incident": None, "last_incident_key": None,
        "latest_note": "",
        "latest_key": None,
    }


def evaluate(events: list[dict[str, Any]], today: dt.date) -> dict[str, dict[str, Any]]:
    """按时间重放计算每个 target 的衰减后状态。"""
    state: dict[str, dict[str, Any]] = {}

    for ev in events:
        target = ev["target"]
        key = (ev["date"], ev["seq"])
        age = max(0, (today - ev["date"]).days)
        info = state.setdefault(target, _new_state())
        sym = ev["sym"]
        note = ev["note"]

        if info["latest_key"] is None or key > info["latest_key"]:
            info["latest_key"] = key
            info["latest_note"] = f"[{ev['date'].isoformat()} {sym}] {note}"

        if sym == "+":
            # 隐藏逻辑 1：新 `+` 晚于旧 `x` 且分数为负 -> 先归零再计入
            if info["hard_inhibit_key"] is not None and key > info["hard_inhibit_key"]:
                if info["score"] < 0.0:
                    info["score"] = 0.0
            w, h = WEIGHTS["+"]
            info["score"] += w * math.pow(2.0, -age / h)
            if info["last_pos_key"] is None or key > info["last_pos_key"]:
                info["last_pos"] = ev["date"]
                info["last_pos_key"] = key
            # 新的 `+` 清掉更早的冷却
            if info["cooldown_key"] is not None and key > info["cooldown_key"]:
                info["cooldown_until"] = None
                info["cooldown_reqs"] = []

        elif sym == "-":
            w, h = WEIGHTS["-"]
            info["score"] += w * math.pow(2.0, -age / h)
            if info["last_neg_key"] is None or key > info["last_neg_key"]:
                info["last_neg"] = ev["date"]
                info["last_neg_key"] = key

        elif sym == "x":
            w, h = WEIGHTS["x"]
            info["score"] += w * math.pow(2.0, -age / h)
            if info["hard_inhibit_key"] is None or key > info["hard_inhibit_key"]:
                info["hard_inhibit"] = ev["date"]
                info["hard_inhibit_key"] = key

        elif sym == "~":
            if info["cooldown_key"] is None or key > info["cooldown_key"]:
                info["cooldown_key"] = key
            # 隐藏逻辑 2：早于最后一次 `+` 的陈旧冷却整条跳过
            if info["last_pos_key"] is not None and key < info["last_pos_key"]:
                continue
            m = UNTIL_RE.search(note)
            if m:
                cd = parse_date(m.group(1))
                if cd and (info["cooldown_until"] is None or cd > info["cooldown_until"]):
                    info["cooldown_until"] = cd
            for r in REQ_RE.findall(note):
                if r not in info["cooldown_reqs"]:
                    info["cooldown_reqs"].append(r)

        elif sym == "!":
            if info["last_incident_key"] is None or key > info["last_incident_key"]:
                info["last_incident"] = ev["date"]
                info["last_incident_key"] = key

    return state


def classify(info: dict[str, Any], today: dt.date) -> tuple[str, str]:
    """返回 (category, tag)。优先级：x > ~ > req: > 摩擦 > faded > active。"""
    score = round(info["score"], 3)
    key = info["latest_key"]

    # 1. 硬否决：晚于最后一次 `+`
    if info["hard_inhibit"] is not None and (
        info["last_pos_key"] is None or info["hard_inhibit_key"] > info["last_pos_key"]
    ):
        age = max(0, (today - info["hard_inhibit"]).days)
        if age >= OLD_INHIBIT_DAYS:
            return "inhibited", f"OLD INHIBIT ({age}d ago) — still pruned, ask human if re-check needed"
        return "inhibited", f"HARD INHIBITED ({age}d ago)"

    pos_key = info["last_pos_key"]
    cd_newer_than_pos = (pos_key is None) or (
        info["cooldown_key"] is not None and info["cooldown_key"] > pos_key
    )

    # 2. 冷却期
    cd = info["cooldown_until"]
    if cd is not None and today <= cd and cd_newer_than_pos:
        suffix = f" (req: {', '.join(info['cooldown_reqs'])})" if info["cooldown_reqs"] else ""
        return "cooling", f"cooldown until {cd}{suffix}"

    # 3. 前置条件门（无 until 时仅靠 req 生效）
    if info["cooldown_reqs"] and cd_newer_than_pos:
        return "check_req", f"verify precondition: {', '.join(info['cooldown_reqs'])}"

    # 4. 摩擦累积达阈值
    if score <= INHIBIT_THRESHOLD:
        return "inhibited", "recent negative friction"

    last_activity = max(
        [d for d in (info["last_pos"], info["last_neg"]) if d is not None],
        default=None,
    )

    # 5. 已淡化
    if (
        last_activity is not None
        and abs(score) < FADED_SCORE_BAND
        and (today - last_activity).days >= FADED_IDLE_DAYS
    ):
        return "faded", f"faded trail (inactive {(today - last_activity).days}d)"

    if last_activity is None:
        return "active", "neutral (! incident log — check note)"

    inc = info["last_incident_key"]
    if inc is not None and (pos_key is None or inc > pos_key):
        return "active", "active (latest: ! incident — check note)"

    return "active", "active trail"


def summarize(state: dict[str, dict[str, Any]], today: dt.date,
              active_limit: int = 10) -> dict[str, list[dict[str, Any]]]:
    """按类别归集，active 类截断到 active_limit（对应原项目 payload 预算）。"""
    bucket: dict[str, list[dict[str, Any]]] = {
        "inhibited": [], "cooling": [], "check_req": [], "active": [], "faded": [],
    }
    for target, info in state.items():
        cat, tag = classify(info, today)
        bucket[cat].append({
            "target": target,
            "score": round(info["score"], 3),
            "status": tag,
            "latest": info["latest_note"],
        })
    bucket["active"].sort(
        key=lambda x: (1 if "! incident" in x["status"] else 0, x["score"]),
        reverse=True,
    )
    bucket["active"] = bucket["active"][:active_limit]
    return bucket


# ---------------------------------------------------------------- 判定接口

def gate(state: dict[str, dict[str, Any]], target: str,
         today: dt.date) -> tuple[bool, str]:
    """供门禁调用的布尔判定。

    这是原项目缺失的最关键一环：把"读到的提示"变成"调用前必须通过的函数"。
    """
    info = state.get(target)
    if info is None:
        return True, "no trail"
    cat, tag = classify(info, today)
    if cat == "inhibited":
        return False, f"[INHIBITED — DO NOT ROUTE] {tag}"
    if cat == "cooling":
        return False, f"[COOLDOWN] {tag}"
    if cat == "check_req":
        return False, f"[PRECONDITION GATE — VERIFY BEFORE ROUTING] {tag}"
    return True, f"[OK] {tag}"


# ---------------------------------------------------------------- 写入

def validate_write(sym: str, target: str, note: str) -> str | None:
    """返回错误信息，None 表示通过。"""
    if sym not in VALID_SYMBOLS:
        return f"invalid symbol `{sym}`; use one of {sorted(VALID_SYMBOLS)}"
    t = target.strip()
    if t.startswith("target:"):
        t = t[7:].strip()
    if not t or "|" in t or any(ch.isspace() for ch in t):
        return f"invalid target `{target}`; must be a slug without spaces or `|`"
    # 加固 1：x 必须带人工签核，堵死外部内容伪造否决的路径
    if sym == "x" and not SIGNOFF_RE.search(note):
        return ("`x` (permanent veto) requires human signoff in note: "
                "e.g. `... signoff:kaige 2026-12-09`")
    return None


def cap_note(note: str, *, max_chars: int = NOTE_MAX_CHARS,
             target: str = "", day: str = "") -> str:
    """把 note 截到 max_chars 以内，保留尾部标签，超限时告警。

    尾部 `until:` / `req:` / `signoff:` 是被程序读取的语义标签（`x` 的签核、
    gate 的到期日、前置条件），截断必须先保标签再砍自由文本，否则会砍出
    「形式合规、语义残缺」的账本行。
    """
    if len(note) <= max_chars:
        return note
    tags = NOTE_TAG_RE.findall(note)
    tag_str = " ".join(tags)
    budget = max_chars - len(tag_str) - len(NOTE_ELLIPSIS) - (1 if tag_str else 0)
    head = note
    for tok in tags:  # 自由文本里不重复计标签字符
        head = head.replace(tok, " ")
    head = " ".join(head.split())
    kept = head[:max(0, budget)].strip() if budget > 0 else ""
    out = f"{kept}{NOTE_ELLIPSIS}{' ' + tag_str if tag_str else ''}".strip() if kept else tag_str
    log.warning(
        "trail note 超长已截断：target=%s date=%s 原 %d 字符 -> %d 字符（上限 %d）",
        target or "-", day or "-", len(note), len(out), max_chars,
    )
    return out


def append_line(path: Path, sym: str, target: str, note: str,
                *, date_str: str | None = None,
                until: str | None = None,
                reqs: list[str] | None = None) -> None:
    err = validate_write(sym, target, note)
    if err:
        raise ValueError(err)

    day = date_str or dt.date.today().isoformat()
    if parse_date(day) is None:
        raise ValueError(f"invalid date `{day}`")

    clean_target = target.strip()
    if clean_target.startswith("target:"):
        clean_target = clean_target[7:].strip()

    clean_note = " ".join(note.splitlines()).replace("|", "/").strip()
    tags: list[str] = []
    if until:
        if parse_date(until) is None:
            raise ValueError(f"invalid until `{until}`")
        if f"until:{until}" not in clean_note:
            tags.append(f"until:{until}")
    for r in reqs or []:
        rc = r.strip()
        if not rc or any(ch.isspace() for ch in rc) or "|" in rc:
            raise ValueError(f"invalid req `{r}`")
        tok = rc if rc.startswith("req:") else f"req:{rc}"
        if tok not in clean_note:
            tags.append(tok)
    if tags:
        clean_note = f"{clean_note} {' '.join(tags)}".strip()

    clean_note = cap_note(clean_note, target=clean_target, day=day)

    line = f"{day} | {sym} | {clean_target} | {clean_note}\n"

    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(TRAILS_HEADER, encoding="utf-8")
    with open(path, "a", encoding="utf-8", newline="") as fh:
        fh.write(line)


# ---------------------------------------------------------------- lint

def lint(path: Path) -> list[str]:
    """结构校验，供 doctor 检查项调用。只报错不改文件。"""
    issues: list[str] = []
    if not path.is_file():
        return issues
    entries = 0
    for idx, raw in enumerate(
        path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), start=1
    ):
        line = raw.strip()
        if not line:
            issues.append(f"{path.name}:{idx}: blank line detected")
            continue
        if line.startswith("#"):
            continue
        entries += 1
        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 4:
            issues.append(f"{path.name}:{idx}: fewer than 4 pipe-separated columns")
            continue
        if len(parts) > 4:
            issues.append(f"{path.name}:{idx}: extra `|` in note column ({len(parts)} cols; expected 4)")
        d_raw, sym, target, note = parts[0], parts[1], parts[2], "|".join(parts[3:])
        if parse_date(d_raw) is None:
            issues.append(f"{path.name}:{idx}: invalid calendar date `{d_raw}`")
        if sym not in VALID_SYMBOLS:
            issues.append(f"{path.name}:{idx}: invalid symbol `{sym}`")
        if not target or target.startswith("target:") or any(ch.isspace() for ch in target):
            issues.append(f"{path.name}:{idx}: non-canonical target `{target}`")
        if sym == "x" and not SIGNOFF_RE.search(note):
            issues.append(f"{path.name}:{idx}: `x` without signoff — unsigned veto rejected")
        for um in UNTIL_RE.finditer(note):
            if parse_date(um.group(1)) is None:
                issues.append(f"{path.name}:{idx}: invalid until:{um.group(1)}")
    if entries > SOFT_CAP_LINES:
        issues.append(f"{path.name}: {entries} entries exceed soft cap {SOFT_CAP_LINES}; "
                      "fold stale lines into archive/ (preserve active `x` vetoes)")
    return issues


# ---------------------------------------------------------------- 自测

def _selftest() -> None:
    D = dt.date
    today = D(2026, 12, 9)
    ok = 0
    fail: list[str] = []

    def chk(name: str, cond: bool) -> None:
        nonlocal ok
        if cond:
            ok += 1
        else:
            fail.append(name)

    # 1. 符号权重与半衰期
    st = evaluate([
        parse_line("2026-12-09 | + | a | ok", 1),
        parse_line("2026-12-09 | - | b | friction", 2),
        parse_line("2026-12-09 | x | c | dead end signoff:kaige", 3),
    ], today)
    chk("+ 当天 = 1.0", abs(st["a"]["score"] - 1.0) < 1e-9)
    chk("- 当天 = -0.6", abs(st["b"]["score"] + 0.6) < 1e-9)
    chk("x 当天 = -2.5", abs(st["c"]["score"] + 2.5) < 1e-9)

    # 2. 半衰期：30 天后 + 恰好 0.5
    st = evaluate([parse_line("2026-11-09 | + | a | ok", 1)], today)
    chk("+ 30d 半衰 = 0.5", abs(st["a"]["score"] - 0.5) < 1e-9)

    # 3. 边界：单条 - 在 90 天后恰为 -0.15（仍拦）
    st = evaluate([parse_line("2026-09-10 | - | b | f", 1)], today)
    sc = st["b"]["score"]
    chk("- 90d = -0.15", abs(sc + 0.15) < 1e-3)
    chk("- 90d 仍 inhibited", classify(st["b"], today)[0] == "inhibited")

    # 4. 约 136 天后不再 inhibitory
    st = evaluate([parse_line("2026-07-26 | - | b | f", 1)], today)
    chk("- 136d 放行", classify(st["b"], today)[0] != "inhibited")

    # 5. 隐藏逻辑 1：x 后的 + 归零再加（+1.0 而非 +0.375）
    st = evaluate([
        parse_line("2026-12-01 | x | c | dead signoff:kaige", 1),
        parse_line("2026-12-09 | + | c | recovered", 2),
    ], today)
    chk("x->+ 得 +1.0", abs(st["c"]["score"] - 1.0) < 1e-9)
    chk("x->+ 解除抑制", classify(st["c"], today)[0] == "active")

    # 6. 隐藏逻辑 2：早于最后一次 + 的 ~ 被跳过
    st = evaluate([
        parse_line("2026-11-01 | ~ | d | cooldown until:2027-01-01", 1),
        parse_line("2026-12-05 | + | d | works fine", 2),
    ], today)
    chk("陈旧 ~ 被跳过", classify(st["d"], today)[0] == "active")

    # 7. 有效冷却
    st = evaluate([parse_line("2026-12-05 | ~ | e | quota until:2026-12-20 req:quota_reset", 1)], today)
    cat, tag = classify(st["e"], today)
    chk("有效 ~ 判 cooling", cat == "cooling")
    chk("req 被解析", st["e"]["cooldown_reqs"] == ["quota_reset"])

    # 8. gate 布尔接口
    st = evaluate([parse_line("2026-12-09 | x | dead-svc | signoff:kaige", 1)], today)
    allowed, reason = gate(st, "dead-svc", today)
    chk("gate 拦 x", allowed is False and "INHIBITED" in reason)
    chk("gate 放未知端点", gate(st, "never-seen", today)[0] is True)

    # 9. signoff 强制
    chk("x 无 signoff 被拒", validate_write("x", "t", "no signature") is not None)
    chk("x 带 signoff 通过", validate_write("x", "t", "ok signoff:kaige 2026-12-09") is None)
    chk("+ 无需 signoff", validate_write("+", "t", "fine") is None)

    # 10. faded 判据
    st = evaluate([parse_line("2026-06-01 | + | g | old", 1)], today)
    chk("久远小分判 faded", classify(st["g"], today)[0] == "faded")

    # 11. lint
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "trails.log"
        p.write_text(
            "2026-12-09 | + | good | ok\n"
            "2026-13-45 | + | bad-date | x\n"
            "2026-12-09 | ? | bad-sym | x\n"
            "2026-12-09 | x | no-signoff | x\n"
            "\n"
            "short | line\n",
            encoding="utf-8",
        )
        issues = lint(p)
        chk("lint 抓到坏日期", any("invalid calendar date" in i for i in issues))
        chk("lint 抓到坏符号", any("invalid symbol" in i for i in issues))
        chk("lint 抓到未签核 x", any("without signoff" in i for i in issues))
        chk("lint 抓到空行", any("blank line" in i for i in issues))
        chk("lint 抓到列数不足", any("fewer than 4" in i for i in issues))

        # 12. 写入 -> 读回闭环
        p2 = Path(td) / "w.log"
        append_line(p2, "~", "svc-x", "rate limited", until="2026-12-20", reqs=["quota_reset"])
        back = load_events([p2])
        chk("写入可读回", len(back) == 1 and back[0]["target"] == "svc-x")
        chk("until 已落盘", "until:2026-12-20" in back[0]["note"])
        chk("req 已落盘", "req:quota_reset" in back[0]["note"])
        chk("写回的 x 被拒", _raises(lambda: append_line(p2, "x", "svc-y", "no sign")))

    total = ok + len(fail)
    print(f"selftest: {ok}/{total} passed")
    if fail:
        for f in fail:
            print(f"  FAIL: {f}")
        raise SystemExit(1)
    print("all semantics verified")


def _raises(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False



# ---------------------------------------------------------------- CLI（薄壳）

# CLI 只做参数解析与落点选择，判定与写入全部复用上面的纯函数，规则不复制第二份。
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_REL = Path("state") / "trails" / "trails.log"
GATE_EXIT_OK = 0
GATE_EXIT_ERROR = 1   # 账本读不出来：无法判定，按失败处理，绝不退化成放行
GATE_EXIT_BLOCKED = 3


def _load_memory_paths():
    """按文件路径加载 `engine/memory/memory_paths.py`，不往 `sys.path` 里塞目录。

    仓内既有约定（`scripts/doctorlib/checks_trails.py`）是用 importlib 按路径加载
    脚本、不依赖 `sys.path` 的当前状态；`sys.path.insert` 是存量残留，工程规范
    禁止新增同类注入，这里一并改掉。`memory_paths.py` 自身有 `import memory_paths`
    的自引用（第 11 行），所以必须先占住 `sys.modules` 同名槽位再 exec。
    """
    cached = sys.modules.get("memory_paths")
    if cached is not None:
        return cached
    mp_file = REPO_ROOT / "engine" / "memory" / "memory_paths.py"
    if not mp_file.is_file():
        raise TrailReadError(f"中央库读端不存在：{mp_file}")
    spec = importlib.util.spec_from_file_location("memory_paths", mp_file)
    if spec is None or spec.loader is None:
        raise TrailReadError(f"中央库读端无法加载（无 loader）：{mp_file}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["memory_paths"] = mod
    try:
        spec.loader.exec_module(mod)
    except Exception:  # 加载失败必须清掉占位，否则下次会拿到半个模块
        sys.modules.pop("memory_paths", None)
        raise
    return mod


def _central_logs() -> list[Path]:
    """中央库账本（跨项目）。两个来源：测试用的 KAI_AGENT_DATA_ROOT、正本 memory.paths 的 trails_log。

    memory.paths 是路径正本（`engine/memory/memory_paths.py` 的读端口径），这里只管调，
    不自己拼盘符。读端拿不到就抛 TrailReadError 上抛、由 CLI 转成 rc=1：
    「中央库读端坏了」和「没有中央库账本」是两件事，前者静默降级成只读仓内，
    会让 gate 以 rc=0 说 "no trail"，把结构故障当成安全放行。
    """
    out: list[Path] = []
    data_root = os.environ.get("KAI_AGENT_DATA_ROOT", "").strip()
    if data_root:
        out.append(Path(data_root) / "memory" / "trails.log")
    try:
        memory_paths = _load_memory_paths()
    except TrailReadError:
        raise
    except (ImportError, OSError, SyntaxError, AttributeError, TypeError) as exc:
        raise TrailReadError(f"中央库读端 memory_paths 导入失败：{exc}") from exc
    try:
        central = Path(memory_paths.trails_log())
    except (AttributeError, OSError, RuntimeError, TypeError, ValueError) as exc:
        raise TrailReadError(f"中央库读端 memory_paths.trails_log() 调用失败：{exc}") from exc
    if central not in out:
        out.append(central)
    return out


def _default_paths() -> list[Path]:
    """仓内账本在前，中央库在后。合并读：按 (date, seq) 重放，再按内容键去重。"""
    return [REPO_ROOT / DEFAULT_LOG_REL, *_central_logs()]


def _pick_paths(explicit: str | None) -> list[Path]:
    return [Path(explicit)] if explicit else _default_paths()


def _today_arg(raw: str | None) -> dt.date:
    if not raw:
        return dt.date.today()
    parsed = parse_date(raw)
    if parsed is None:
        raise SystemExit(f"invalid --today `{raw}`; want YYYY-MM-DD")
    return parsed


def _state_of(paths: list[Path], today: dt.date) -> dict[str, dict[str, Any]]:
    return evaluate(load_events(paths), today)


def cmd_gate(args) -> int:
    today = _today_arg(args.today)
    ok, msg = gate(_state_of(_pick_paths(args.path), today), args.target, today)
    print(msg)
    return GATE_EXIT_OK if ok else GATE_EXIT_BLOCKED


CATEGORY_LABEL = {
    "inhibited": "INHIBITED — DO NOT ROUTE",
    "cooling": "COOLDOWN",
    "check_req": "PRECONDITION GATE — VERIFY BEFORE ROUTING",
    "active": "ACTIVE",
}


def cmd_smell(args) -> int:
    today = _today_arg(args.today)
    bucket = summarize(_state_of(_pick_paths(args.path), today), today, active_limit=args.limit)
    shown = 0
    for cat in ("inhibited", "cooling", "check_req", "active"):
        rows = bucket[cat]
        if not rows:
            continue
        print(f"[{CATEGORY_LABEL[cat]}] {len(rows)}")
        for row in rows:
            print(f"  {row['target']}  strength={row['score']:+.3f}  {row['status']}")
            if row["latest"]:
                print(f"    {row['latest']}")
            shown += 1
    print(f"-- 有效信号 {shown} 条；已消退 {len(bucket['faded'])} 条（|score|<0.15 且 >= 90 天）")
    return 0


def cmd_trail(args) -> int:
    target_path = Path(args.path) if args.path else (REPO_ROOT / DEFAULT_LOG_REL)
    try:
        append_line(target_path, args.sym, args.target, " ".join(args.note),
                    date_str=args.date, until=args.until, reqs=args.req)
    except ValueError as exc:
        print(f"rejected: {exc}")
        return 1
    print(f"appended: {target_path}")
    return 0


def cmd_lint(args) -> int:
    paths = _pick_paths(args.path)
    for p in paths:
        if p.exists() and not p.is_file():
            raise TrailReadError(f"账本路径存在但不是普通文件：{p}")
    present = [p for p in paths if p.is_file()]
    if not present:
        print("no trails.log yet")
        return 0
    issues: list[str] = []
    for one in present:
        issues.extend(lint(one))
    for line in issues:
        print(line)
    print(f"lint: {len(present)} file(s), {len(issues)} issue(s)")
    return 0 if not issues else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="trails.py",
        description="append-only 路由账本：写一条 / 调用前判定 / 结构体检",
    )
    sub = ap.add_subparsers(dest="cmd")

    g = sub.add_parser("gate", help="调用前判定：放行 rc=0，拒绝 rc=3，账本不可读 rc=1")
    g.add_argument("--target", required=True, help="端点 slug，如 svc-quota")
    g.add_argument("--today", help="按指定日期复算（YYYY-MM-DD），默认今天")
    g.add_argument("--path", help="只读这一份账本，默认仓内 + 中央库")
    g.set_defaults(func=cmd_gate)

    s = sub.add_parser("smell", help="人读摘要（给上下文注入与人工巡检用）")
    s.add_argument("--limit", type=int, default=10, help="ACTIVE 段截断条数，默认 10")
    s.add_argument("--today")
    s.add_argument("--path")
    s.set_defaults(func=cmd_smell)

    t = sub.add_parser("trail", help="追加一行；`x` 必须带 signoff:<who>")
    t.add_argument("sym", choices=sorted(VALID_SYMBOLS))
    t.add_argument("target")
    t.add_argument("note", nargs="+")
    t.add_argument("--date", help="账本日期，默认今天")
    t.add_argument("--until")
    t.add_argument("--req", action="append", help="可多次给，落成 req:<name>")
    t.add_argument("--path", help="写到这一份账本，默认仓内 state/trails/trails.log")
    t.set_defaults(func=cmd_trail)

    l = sub.add_parser("lint", help="结构校验：有 issue 则 rc=1")
    l.add_argument("--path")
    l.set_defaults(func=cmd_lint)

    sub.add_parser("selftest", help="跑内置自测")

    args = ap.parse_args(argv)
    if args.cmd == "selftest":
        _selftest()
        return 0
    if not hasattr(args, "func"):
        ap.print_help()
        return 2
    try:
        return args.func(args)
    except TrailReadError as exc:
        # 判定不出来就报错退出，不拿 rc=0 冒充「没有否决」
        print(f"trails: {exc}", file=sys.stderr)
        print("trails: 账本读不出来，无法判定，按失败处理（rc=1）；先修账本再 gate",
              file=sys.stderr)
        return GATE_EXIT_ERROR


if __name__ == "__main__":
    # 兼容：不带参数仍跑自测（仓内多处按这个口径调用）
    if not sys.argv[1:]:
        _selftest()
        raise SystemExit(0)
    raise SystemExit(main(sys.argv[1:]))
