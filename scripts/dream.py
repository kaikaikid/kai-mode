#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dream —— 记忆整理后台 job 的执行体（stdlib only）。

定位（2026-12-02 起）：dream 不再是"诺兹多姆这个角色的技能"，而是后台 job
（jobs/dream-nightly.json）驱动的脚本。角色下线后，整理动作照常跑。

职责切分（关键设计）：
- **脚本负责机械纪律**：增量盘点、近重复聚类、冲突并列、证据校验、
  append-only 写入、幂等 operation_id、写入后自检。这些不靠自觉，代码强制。
- **语义判断不归脚本**：哪条值不值得记、两条矛盾该采信哪条，由人或在会话里
  的 LLM 裁定。脚本只把候选摆出来（state/dream/*.json），并把裁定结果落库。
- 因此 `run` 默认**不写库**，只出"待整理清单"；写库走 `write --input`，
  输入必须带证据，缺证据直接拒。

用法：
  python scripts/dream.py check                        # 体检
  python scripts/dream.py delta --window 24h           # 新增未整理条目
  python scripts/dream.py cluster --window 7d          # 近重复簇
  python scripts/dream.py conflicts --window 7d        # 同主题不同结论（取代/对立）
  python scripts/dream.py recall --query "..."
  python scripts/dream.py candidates --window 24h      # delta+cluster 合成候选池
  python scripts/dream.py write --input <x.json> [--dry-run]
  python scripts/dream.py run --window 24h [--json]    # job 主流程（不写库）
  python scripts/dream.py run --window 24h --auto-write --input <x.json>

退出码：0 ok / 1 校验不通过或体检有红 / 2 Hindsight 不可用。

环境变量：
  HINDSIGHT_API   默认 http://127.0.0.1:8888
  DREAM_BANK      默认 agent-30bc9422（冒险公会 Guild bank）。
                  诺兹多姆 bank（assistant:nordrassil）随角色下线，不再作默认写入目标。
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = os.environ.get("HINDSIGHT_API", "http://127.0.0.1:8888").rstrip("/")
DEFAULT_BANK = os.environ.get("DREAM_BANK", "agent-30bc9422")
STATE_DIR = os.path.join(REPO, "state", "dream")

ALLOWED_SCOPES = {"user", "project", "task", "shared"}
READONLY_SCOPES = {"coordinator-private"}
SELF_CLAIM = {"", "我确认过", "已确认", "已核实无误", "无", "n/a", "-"}
MIN_TEXT_LEN = 12
DEFAULT_TYPE_TAG = "type:memory-governance"
SIM_THRESHOLD = 0.82

# ---------------------------------------------------------------- 分层用模型与写入时级
# ADR-0049 D11.4：脚本只标「这条判断该由哪一档模型做」，**不写死模型名**。
# 档位到具体模型的映射由消费方（dispatch preset 的 model_tier）在读取时生效。
MODEL_TIER_LIGHT = "light"    # 机械活：候选生成、近重复撮合、显式 supersedes 的核对
MODEL_TIER_STRONG = "strong"  # 需推理：冲突是非、关系推断、高分歧复核
ESCALATE_SCORE = 0.60         # 冲突分歧分 ≥ 此值 → 升 strong 档，不交 light 自判
# §七 即时写入窄口：只有团长亲口讲的四类能绕过候选（policy §七表前四行）。
# 这几个标签是「人说的」的机器痕迹，系统自己推断的条目拿不到它们。
IMMEDIATE_WRITE_TAGS = (
    "user:correction", "user:preference", "user:commitment", "user:decision",
)

# 常驻预算（policy §九.1）：进系统提示的只放摘要，单库上限 12 条，超出转冷存不删除。
# 脚本侧只负责「这次产出收敛到预算内」，冷存与 superseded_by 由写入方按 §九.3 处理。
RESIDENT_MAX_PER_BANK = 12

# 冲突判据（与近重复判据分开）：近重复量「同」，冲突量「异」。
# 借鉴 anthropics/claude-quickstarts knowledge-wiki 的 CONFLICT 标记：
# 脚本只摆双方原文、日期、来源与共享主题，不猜哪条对；裁定交人或会话里的 LLM。
# 只认「开头的强取代词」：更正/改为/取代… 出现在较新条目的句首，才是改口径；
# 「只读/冻结/唯一」这类状态词不算，否则同一决定换种说法就会互相配对。
SUPERSEDE_CUES = (
    "更正", "改为", "改成", "取代", "替代", "作废", "废弃", "推翻",
    "停用", "下线", "退役", "新口径",
)
_DATE_PREFIX = re.compile(
    r"^\s*(?:\d{4}\s*[-年/.]\s*\d{1,2}\s*[-月/.]\s*\d{1,2}\s*日?\s*[:：,，]?\s*)"
)
OPPOSITION_PAIRS = (
    ("只读", "可写"), ("停用", "启用"), ("禁止", "允许"), ("不允许", "允许"),
    ("删除", "保留"), ("取消", "保留"), ("下线", "上线"), ("冻结", "解冻"),
    ("废弃", "采用"), ("不再", "继续"), ("关闭", "开启"),
)
CJK_RE = re.compile(r"[一-鿿]+")
LATIN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_.:-]{3,}")


# ---------------------------------------------------------------- HTTP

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
        detail = ""
        try:
            detail = exc.read().decode("utf-8", "replace")[:400]
        except Exception:  # noqa: BLE001
            pass
        raise ApiError(f"{method} {path} -> HTTP {exc.code} {detail}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise ApiError(f"{method} {path} -> 连接失败：{exc}") from exc
    return json.loads(raw) if raw else {}


def bank_q(bank: str) -> str:
    return urllib.parse.quote(bank, safe=":")


def health() -> dict:
    return http_json("/health", timeout=10)


def bank_stats(bank: str) -> dict:
    return http_json(f"/v1/default/banks/{bank_q(bank)}/stats", timeout=30)


def list_memories(bank: str, limit: int = 200, offset: int = 0) -> dict:
    return http_json(
        f"/v1/default/banks/{bank_q(bank)}/memories/list?limit={limit}&offset={offset}",
        timeout=60,
    )


def all_memories(bank: str) -> list[dict]:
    rows, offset = [], 0
    while True:
        page = list_memories(bank, limit=200, offset=offset)
        chunk = page.get("items") or []
        rows.extend(chunk)
        offset += len(chunk)
        if not chunk or offset >= int(page.get("total") or 0):
            break
    return rows


def recall(bank: str, query: str, budget: int = 5) -> list[dict]:
    body = {"query": query, "budget": budget,
            "types": ["world", "experience", "observation"]}
    data = http_json(f"/v1/default/banks/{bank_q(bank)}/memories/recall", "POST", body, timeout=90)
    items = data.get("memories") or data.get("items") or data.get("results") or []
    return [m for m in items if isinstance(m, dict)]


def retain(bank: str, items: list[dict], operation_id: str | None = None) -> dict:
    body: dict = {"items": items, "async": False}
    if operation_id:
        body["operation_id"] = operation_id
    return http_json(f"/v1/default/banks/{bank_q(bank)}/memories", "POST", body, timeout=180)


# ---------------------------------------------------------------- 小工具

def norm(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", (text or "")).lower()


def parse_window(window: str) -> float:
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*([hdm])\s*$", window or "", re.I)
    if not m:
        return 24.0
    val, unit = float(m.group(1)), m.group(2).lower()
    return val * {"h": 1, "d": 24, "m": 1 / 60}[unit]


def parse_ts(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def mem_ts(mem: dict) -> dt.datetime | None:
    for key in ("mentioned_at", "occurred_start", "updated_at"):
        t = parse_ts(mem.get(key))
        if t:
            return t
    return None


def is_self_claim(ev: str) -> bool:
    return (ev or "").strip() in SELF_CLAIM


# ---------------------------------------------------------------- 增量与聚类

def delta(bank: str, window_hours: float) -> dict:
    """窗口内新增且 state=valid 的条目；顺带统计从未整理过的存量。"""
    rows = all_memories(bank)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=window_hours)
    fresh, never_consolidated, invalidated = [], 0, 0
    for mem in rows:
        if (mem.get("state") or "valid") == "invalidated":
            invalidated += 1
            continue
        if not mem.get("consolidated_at"):
            never_consolidated += 1
        t = mem_ts(mem)
        if t and t >= cutoff:
            fresh.append({
                "id": mem.get("id"),
                "text": (mem.get("text") or "")[:300],
                "fact_type": mem.get("fact_type"),
                "tags": mem.get("tags") or [],
                "mentioned_at": mem.get("mentioned_at"),
                "proof_count": mem.get("proof_count"),
            })
    return {
        "bank": bank,
        "window": f"{window_hours:g}h",
        "total": len(rows),
        "new_in_window": len(fresh),
        "never_consolidated": never_consolidated,
        "invalidated": invalidated,
        "items": fresh,
    }


def cluster(bank: str, window_hours: float = 168, threshold: float = SIM_THRESHOLD) -> dict:
    """近重复簇：窗口内新增条目互相之间、以及与全量存量之间的高相似度对。

    只摆事实（哪几条像、相似度多少），要不要合、合成什么，人来定。
    """
    rows = all_memories(bank)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=window_hours)
    pool = []
    for mem in rows:
        if (mem.get("state") or "valid") == "invalidated":
            continue
        t = mem_ts(mem)
        pool.append({
            "id": mem.get("id"),
            "text": mem.get("text") or "",
            "recent": bool(t and t >= cutoff),
            "tags": mem.get("tags") or [],
        })
    recent = [p for p in pool if p["recent"]]
    pairs = []
    seen_pairs: set[tuple[str, str]] = set()
    for i, a in enumerate(recent):
        na = norm(a["text"])
        if len(na) < MIN_TEXT_LEN:
            continue
        for b in pool:
            if b["id"] == a["id"]:
                continue
            key = tuple(sorted((str(a["id"]), str(b["id"]))))
            if key in seen_pairs:
                continue
            nb = norm(b["text"])
            if len(nb) < MIN_TEXT_LEN or nb == na:
                continue
            # 先做长度与字符集快速过滤，避免 O(n^2) 全量算相似度
            if min(len(na), len(nb)) / max(len(na), len(nb)) < 0.5:
                continue
            ratio = difflib.SequenceMatcher(None, na, nb).ratio()
            if ratio >= threshold:
                seen_pairs.add(key)
                pairs.append({
                    "a": a["id"], "b": b["id"], "ratio": round(ratio, 3),
                    "a_text": a["text"][:140], "b_text": b["text"][:140],
                    "both_recent": b["recent"],
                })
    pairs.sort(key=lambda p: -p["ratio"])
    return {
        "bank": bank,
        "window": f"{window_hours:g}h",
        "recent": len(recent),
        "pool": len(pool),
        "pairs": pairs[:80],
        "pair_count": len(pairs),
    }


# ---------------------------------------------------------------- 冲突并列

def _cjk_ngrams(text: str, n: int = 4) -> set[str]:
    out: set[str] = set()
    for run in CJK_RE.findall(text or ""):
        for i in range(len(run) - n + 1):
            out.add(run[i:i + n])
    return out


def _latin_terms(text: str) -> set[str]:
    return {t.lower() for t in LATIN_RE.findall(text or "")}


def _clauses(text: str) -> list[str]:
    """按句读切分：取代信号必须和共享主题落在同一分句，才算同一件事的更正。"""
    return [c for c in re.split(r"[。；;!?！？\n|]+", text or "") if c.strip()]


def _leading_clause(text: str) -> str:
    """去掉日期前缀后的第一句：强取代词必须出现在这里。"""
    t = _DATE_PREFIX.sub("", text or "")
    parts = _clauses(t)
    return parts[0] if parts else ""


def _authority(mem: dict) -> str:
    """来源权威：人做的决定 > agent 的观察/推断 > 未知。"""
    tags = [str(t) for t in (mem.get("tags") or [])]
    if any(t.startswith("user:") for t in tags) or "status:confirmed" in tags:
        return "human"
    if any(t.startswith("agent:") for t in tags):
        return "agent"
    return "unknown"


def _supersedes(mem: dict) -> set[str]:
    meta = mem.get("metadata") or {}
    raw = meta.get("supersedes") or meta.get("superseded_by") or ""
    if isinstance(raw, (list, tuple)):
        parts = [str(p) for p in raw]
    else:
        parts = re.split(r"[;,，；\s]+", str(raw))
    return {p.strip() for p in parts if p.strip()}


def _id_matches(short: str, full: str) -> bool:
    """supersedes 里常写 8 位前缀，按前缀对账。"""
    s, f = str(short), str(full)
    if len(s) < 6 or len(f) < 6:
        return False
    return f == s or f.startswith(s) or s.startswith(f)


def _mem_iso(mem: dict) -> str | None:
    t = mem.get("t")
    return t.isoformat(timespec="seconds") if t else None


def tier_for_conflict(score: float, confidence: str) -> str:
    """冲突该交哪一档模型裁定（ADR-0049 D11.4）。

    显式 `metadata.supersedes` 指向、且分歧分不高 → 事实已在数据里，light 核对即可；
    推断出来的取代／对立，或分歧分 ≥ `ESCALATE_SCORE` → strong 判是非。
    """
    if confidence == "explicit" and score < ESCALATE_SCORE:
        return MODEL_TIER_LIGHT
    return MODEL_TIER_STRONG


def write_channel(item: dict) -> str:
    """§七 写入时机分级：命中四类即时写标签才是 immediate，其余一律 candidate。

    判据只有「是不是团长亲口讲的」这一条，看的是条目带的 `kind`／`tags`，
    不看内容像不像——系统推测的条目永远拿不到 `user:*` 标签。
    """
    kind = str(item.get("kind") or "").strip().lower()
    tags = {str(t).strip().lower() for t in (item.get("tags") or [])}
    if kind:
        tags.add(kind)
    return "immediate" if tags & set(IMMEDIATE_WRITE_TAGS) else "candidate"


def apply_resident_budget(items: list[dict], max_per_bank: int = RESIDENT_MAX_PER_BANK) -> tuple[list[dict], int]:
    """常驻预算收敛（policy §九.1）：单库进常驻的只留前 `max_per_bank` 条。

    只做截断、不做删除——超出的条目不是被删掉，是这次不进常驻，转冷存由
    §九.3 的 `superseded_by` 机制接管。返回 (留下, 超出条数)。
    """
    if max_per_bank < 0:
        max_per_bank = 0
    return items[:max_per_bank], max(0, len(items) - max_per_bank)


def detect_conflicts(rows: list[dict], bank: str = "", window_hours: float = 168,
                     threshold: float = SIM_THRESHOLD) -> dict:
    """同主题不同结论的候选对（取代／对立），与近重复簇分开报。

    判据：共享 ≥4 字中文词片或 ≥4 位拉丁词，且该词在池内足够稀有（df ≤
    max(3, 池/10)），再加较新条目的**首句**出现强取代信号（或显式
    metadata.supersedes），才列为冲突候选；相似度 ≥ threshold 的视为近重复，
    交 cluster 处理，不在这里重复报。脚本不判谁对、不自动失效任何条目。
    """
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=window_hours)
    pool = []
    for mem in rows:
        if (mem.get("state") or "valid") == "invalidated":
            continue
        text = mem.get("text") or ""
        t = mem_ts(mem)
        pool.append({
            "id": mem.get("id"),
            "text": text,
            "recent": bool(t and t >= cutoff),
            "t": t,
            "tags": mem.get("tags") or [],
            "authority": _authority(mem),
            "supersedes": _supersedes(mem),
            "cjk": _cjk_ngrams(text),
            "latin": _latin_terms(text),
        })
    recent = [p for p in pool if p["recent"]]
    # 词频：只让「稀有共享词」当主题证据，避免 hindsight／when: 这类泛词把所有条目连成一片
    df: dict[str, int] = {}
    for p in pool:
        for term in p["cjk"] | p["latin"]:
            df[term] = df.get(term, 0) + 1
    df_cut = max(3, len(pool) // 10)
    pairs: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for a in recent:
        na = norm(a["text"])
        if len(na) < MIN_TEXT_LEN:
            continue
        for b in pool:
            if b["id"] == a["id"]:
                continue
            key = tuple(sorted((str(a["id"]), str(b["id"]))))
            if key in seen:
                continue
            nb = norm(b["text"])
            if len(nb) < MIN_TEXT_LEN:
                continue
            shared = (a["cjk"] & b["cjk"]) | (a["latin"] & b["latin"])
            # 日期/地点等共同开头是样板话，不算主题证据
            prefix_terms = (_cjk_ngrams(os.path.commonprefix([na, nb]))
                            | _latin_terms(os.path.commonprefix([na, nb])))
            specific = {t for t in shared
                        if df.get(t, 0) <= df_cut and t not in prefix_terms}
            explicit = (any(_id_matches(s, b["id"]) for s in a["supersedes"])
                        or any(_id_matches(s, a["id"]) for s in b["supersedes"]))
            if not specific and not explicit:
                continue
            # 近重复交给 cluster，不重复报成冲突
            if min(len(na), len(nb)) / max(len(na), len(nb)) >= 0.5:
                if difflib.SequenceMatcher(None, na, nb).ratio() >= threshold:
                    continue
            if a["t"] and b["t"] and a["t"] < b["t"]:
                older, newer = a, b
            elif a["t"] and b["t"] and b["t"] < a["t"]:
                older, newer = b, a
            else:
                older, newer = a, b
            lead_clause = _leading_clause(newer["text"])
            cues = [k for k in SUPERSEDE_CUES if k in lead_clause]
            cue_terms = (specific & (_cjk_ngrams(lead_clause) | _latin_terms(lead_clause))
                         if cues else set())
            opp = [f"{x}↔{y}" for x, y in OPPOSITION_PAIRS
                   if (x in older["text"] and y in newer["text"])
                   or (y in older["text"] and x in newer["text"])]
            if explicit:
                typ, confidence = "supersession", "explicit"
            elif cue_terms:
                typ, confidence = "supersession", "inferred"
            elif opp:
                typ, confidence = "opposition", "inferred"
            else:
                continue
            evidence_terms = cue_terms or specific
            best = (min(evidence_terms, key=lambda s: (df.get(s, 0), -len(s)))
                    if evidence_terms else "")
            score = 0.45 + min(len(evidence_terms), 3) * 0.05 + min(len(cues), 3) * 0.08
            score += 0.20 if explicit else 0.0
            score += 0.05 if opp else 0.0
            score += 0.05 if (older["authority"] == newer["authority"] == "human") else 0.0
            if cues and min(lead_clause.find(c) for c in cues) == 0:
                score += 0.10  # 句首就是「更正/改为」：改口径的信号最强
            if not explicit and any(k in older["text"] for k in SUPERSEDE_CUES):
                score -= 0.12  # 旧条目自己也在说「更正」：多半是同一次改动的两次复述
            reason_bits = []
            if best:
                reason_bits.append(f"共享主题「{best}」")
            if explicit:
                reason_bits.append("metadata.supersedes 显式指向")
            if cues:
                reason_bits.append("较新条目首句含取代信号：" + "、".join(cues[:4]))
            if opp:
                reason_bits.append("对立词：" + "、".join(opp[:3]))
            seen.add(key)
            pairs.append({
                "a": older["id"], "b": newer["id"],
                "type": typ, "confidence": confidence,
                "score": round(min(score, 0.99), 3),
                "model_tier": tier_for_conflict(min(score, 0.99), confidence),
                "shared_term": best,
                "cues": cues[:6],
                "opposition": opp[:4],
                "a_text": older["text"][:160], "b_text": newer["text"][:160],
                "a_mentioned_at": _mem_iso(older), "b_mentioned_at": _mem_iso(newer),
                "authority": {"a": older["authority"], "b": newer["authority"]},
                "conflict_mark": {
                    "type": typ,
                    "against": older["id"],
                    "reason": "；".join(reason_bits),
                    "resolution_suggestion": (
                        "以较新且 status:confirmed 或 user: 来源的一侧为准；"
                        "脚本不自动失效任何条目，交人或会话 LLM 裁定"
                    ),
                    "escalated_to_leader": confidence != "explicit",
                },
                "evidence_refs": [f"hindsight:{bank}#{older['id']}",
                                  f"hindsight:{bank}#{newer['id']}"],
            })
    pairs.sort(key=lambda p: -p["score"])
    return {
        "bank": bank,
        "window": f"{window_hours:g}h",
        "recent": len(recent),
        "pool": len(pool),
        "pairs": pairs[:40],
        "pair_count": len(pairs),
    }


def conflicts(bank: str, window_hours: float = 168,
              threshold: float = SIM_THRESHOLD) -> dict:
    return detect_conflicts(all_memories(bank), bank=bank,
                            window_hours=window_hours, threshold=threshold)


def collect_handoff(window_hours: float) -> list[dict]:
    """handoff/ops 里近期的「结论/裁决/决定」条目，作为候选池补充来源。"""
    cutoff = dt.datetime.now().timestamp() - window_hours * 3600
    roots = [os.path.join(REPO, "handoff"), os.path.join(REPO, "ops")]
    pat = re.compile(r"^\s*(?:[-*]\s*)?(?:结论|裁决|决定|收口|定案)[:：]\s*(.+)$")
    head = re.compile(r"^#{2,4}\s*(结论|裁决|决定|收口|定案)\s*$")
    out: list[dict] = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in {"__pycache__", ".git", ".tmp"}]
            for fn in filenames:
                if not fn.lower().endswith((".md", ".json")):
                    continue
                path = os.path.join(dirpath, fn)
                try:
                    if os.path.getmtime(path) < cutoff:
                        continue
                    with open(path, "r", encoding="utf-8", errors="replace") as f:
                        lines = f.readlines()
                except OSError:
                    continue
                rel = os.path.relpath(path, REPO).replace("\\", "/")
                pending = False
                for idx, line in enumerate(lines, start=1):
                    if head.match(line.strip()):
                        pending = True
                        continue
                    m = pat.match(line)
                    text = m.group(1) if m else (line.strip().lstrip("-* ") if pending else "")
                    if not text:
                        continue
                    pending = False
                    text = text.strip()
                    if len(text) < MIN_TEXT_LEN:
                        continue
                    out.append({
                        "text": text, "scope": "task",
                        "evidence_refs": [f"{rel}:{idx}"], "source": rel,
                        "origin": "handoff-conclusion",
                        # handoff 的「结论/裁决」是人写下的，但它是交接件而非团长当面对话，
                        # 按 §七 仍走候选：红线是 handoff 不进 bank，除团长亲口那四类之外。
                        "model_tier": MODEL_TIER_LIGHT,
                        "write_channel": "candidate",
                    })
    seen, uniq = set(), []
    for c in out:
        key = norm(c["text"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(c)
    return uniq


# ---------------------------------------------------------------- 校验与写入

def validate_item(item: dict, allow_handoff: bool = False) -> list[str]:
    errs: list[str] = []
    text = (item.get("text") or "").strip()
    # 红线（policy §九.2）：handoff 里的结论不进 bank，只作候选待人工确认。
    # allow_handoff 只给「人看过再写」的路径，不给批量 run 开绿灯。
    if item.get("origin") == "handoff-conclusion" and not allow_handoff:
        errs.append("红线：handoff 结论不直写 bank（人工确认后加 --allow-handoff 再写）")
    if len(text) < MIN_TEXT_LEN:
        errs.append("text 过短，疑似无长期价值")
    scope = (item.get("scope") or item.get("domain") or "").strip()
    if scope in READONLY_SCOPES:
        errs.append(f"域 {scope} 只读，不新写")
    elif not scope:
        errs.append("缺少域（scope）")
    elif scope not in ALLOWED_SCOPES:
        errs.append(f"域 {scope} 不在白名单 {sorted(ALLOWED_SCOPES)}")
    evs = [e for e in (item.get("evidence_refs") or []) if not is_self_claim(str(e))]
    if not evs:
        errs.append("无有效 evidence_refs（自述不算证据）")
    return errs


def build_tags(item: dict) -> list[str]:
    scope = (item.get("scope") or item.get("domain") or "task").strip()
    tags = [DEFAULT_TYPE_TAG, f"scope:{scope}", "source:job",
            "status:proposal", "agent:dream-job"]
    for t in item.get("tags") or []:
        t = str(t).strip()
        if t and t not in tags:
            tags.append(t)
    return tags


def to_memory_item(item: dict) -> dict:
    evs = [str(e).strip() for e in (item.get("evidence_refs") or [])
           if not is_self_claim(str(e))]
    payload = {
        "text": item["text"].strip(),
        "context": "证据：" + "；".join(evs[:6]),
        "tags": build_tags(item),
        "metadata": {
            "evidence_refs": evs,
            "job": os.environ.get("KAI_JOB_NAME") or "dream-nightly",
            "writer": "dream-job",
        },
    }
    if item.get("occurred_at"):
        payload["occurred_start"] = item["occurred_at"]
        payload["occurred_end"] = item["occurred_at"]
    return payload


def write_items(bank: str, items: list[dict], dry_run: bool = False,
                allow_handoff: bool = False) -> dict:
    accepted, rejected = [], []
    for item in items:
        errs = validate_item(item, allow_handoff=allow_handoff)
        if errs:
            rejected.append({"text": (item.get("text") or "")[:80], "errors": errs})
            continue
        accepted.append(item)
    channels: dict[str, int] = {"immediate": 0, "candidate": 0}
    for item in accepted:
        channels[write_channel(item)] = channels.get(write_channel(item), 0) + 1
    result = {"accepted": len(accepted), "rejected": rejected,
              "dry_run": dry_run, "written": 0, "channels": channels}
    if dry_run or not accepted:
        result["items"] = [to_memory_item(i) for i in accepted]
        return result
    payload = [to_memory_item(i) for i in accepted]
    op_id = str(uuid.uuid4())
    resp = retain(bank, payload, operation_id=op_id)
    result["written"] = len(payload)
    result["operation_id"] = op_id
    result["response"] = resp if isinstance(resp, (dict, list)) else str(resp)
    return result


def check(bank: str) -> dict:
    stats = bank_stats(bank)
    rows = all_memories(bank)
    bad_scope, no_tags, self_claim, dangling = [], [], [], []
    for mem in rows:
        tags = mem.get("tags") or []
        mid = mem.get("id")
        for t in tags:
            if t.startswith("scope:") and t.split(":", 1)[1] not in ALLOWED_SCOPES | READONLY_SCOPES:
                bad_scope.append({"id": mid, "tag": t})
        if not tags:
            no_tags.append(mid)
        if (mem.get("text") or "").strip() in SELF_CLAIM:
            self_claim.append(mid)
        meta = mem.get("metadata") or {}
        refs = meta.get("evidence_refs") or []
        if isinstance(refs, str):
            refs = [refs]
        if refs and not [r for r in refs if not is_self_claim(str(r))]:
            dangling.append({"id": mid, "refs": refs[:3]})
    ok = not bad_scope and not no_tags and not self_claim and not dangling
    return {
        "bank": bank,
        "ok": ok,
        "total": stats.get("fact_count") or len(rows),
        "scanned": len(rows),
        "out_of_scope": bad_scope[:20],
        "untagged": no_tags[:20],
        "self_claim": self_claim[:20],
        "evidence_placeholder": dangling[:20],
        "stats": stats if isinstance(stats, dict) else {},
    }


# ---------------------------------------------------------------- CLI

def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="dream.py", description="记忆整理后台 job 执行体")
    ap.add_argument("--bank", default=DEFAULT_BANK, help=f"Hindsight bank（默认 {DEFAULT_BANK}）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="体检：越界域/无标签/自述/证据占位")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("recall", help="查重探测")
    p.add_argument("--query", required=True)
    p.add_argument("--budget", type=int, default=5)

    p = sub.add_parser("delta", help="窗口内新增条目")
    p.add_argument("--window", default="24h")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("cluster", help="近重复簇")
    p.add_argument("--window", default="7d")
    p.add_argument("--threshold", type=float, default=SIM_THRESHOLD)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("conflicts", help="同主题不同结论（取代/对立）候选")
    p.add_argument("--window", default="7d")
    p.add_argument("--threshold", type=float, default=SIM_THRESHOLD)
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("candidates", help="生成候选池（增量+近重复+冲突+handoff 结论）")
    p.add_argument("--window", default="24h")
    p.add_argument("--out")

    p = sub.add_parser("write", help="写入候选（append-only，缺证据拒写）")
    p.add_argument("--input", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--allow-handoff", action="store_true",
                   help="放行 origin=handoff-conclusion 的条目（人工确认后单独用，run 不给开）")

    p = sub.add_parser("run", help="job 主流程：体检→增量→聚类→候选池→(可选)写入→再体检")
    p.add_argument("--window", default="24h")
    p.add_argument("--cluster-window", default="7d")
    p.add_argument("--input", help="候选文件；配合 --auto-write 才写库")
    p.add_argument("--auto-write", action="store_true")
    p.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    bank = args.bank
    os.makedirs(STATE_DIR, exist_ok=True)

    try:
        health()
    except ApiError as exc:
        print(f"Hindsight 不可用（{API}）：{exc}", file=sys.stderr)
        return 2

    if args.cmd == "check":
        res = check(bank)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"bank={res['bank']} ok={res['ok']} total={res['total']} scanned={res['scanned']} "
                  f"越界域={len(res['out_of_scope'])} 无标签={len(res['untagged'])} "
                  f"自述={len(res['self_claim'])} 证据占位={len(res['evidence_placeholder'])}")
        return 0 if res["ok"] else 1

    if args.cmd == "recall":
        for h in recall(bank, args.query, budget=args.budget):
            print(f"- {h.get('score')}\t{(h.get('text') or '')[:180]}")
        return 0

    if args.cmd == "delta":
        res = delta(bank, parse_window(args.window))
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"bank={res['bank']} total={res['total']} 窗口内新增={res['new_in_window']} "
                  f"从未整理={res['never_consolidated']} 已失效={res['invalidated']}")
            for it in res["items"][:20]:
                print(f"  + {it['mentioned_at']}  {it['text'][:100]}")
        return 0

    if args.cmd == "cluster":
        res = cluster(bank, parse_window(args.window), args.threshold)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"bank={res['bank']} 近窗={res['recent']} 池={res['pool']} 近重复对={res['pair_count']}")
            for pr in res["pairs"][:10]:
                print(f"  {pr['ratio']}  A:{pr['a_text'][:60]}\n          B:{pr['b_text'][:60]}")
        return 0

    if args.cmd == "conflicts":
        res = conflicts(bank, parse_window(args.window), args.threshold)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"bank={res['bank']} 近窗={res['recent']} 池={res['pool']} 冲突候选={res['pair_count']}")
            for pr in res["pairs"][:10]:
                print(f"  [{pr['type']}/{pr['confidence']}/{pr.get('model_tier')}] "
                      f"{pr['score']}  {pr['conflict_mark']['reason']}")
                print(f"      A:{pr['a_text'][:56]}")
                print(f"      B:{pr['b_text'][:56]}")
        return 0

    if args.cmd == "candidates":
        hours = parse_window(args.window)
        d = delta(bank, hours)
        c = cluster(bank, max(hours, 168))
        cf = conflicts(bank, max(hours, 168))
        h = collect_handoff(hours)
        # 候选生成是轻活（D11.4）：每条都标 light，写不写另看 §七 的通道判定
        all_items = [
            {"text": it["text"], "scope": "task",
             "evidence_refs": [f"hindsight:{bank}#{it['id']}"],
             "origin": "hindsight-delta",
             "model_tier": MODEL_TIER_LIGHT,
             "write_channel": "candidate"}
            for it in d["items"]
        ] + h
        # 常驻预算（§九.1）：这次产出收敛到单库上限，超出只标不进常驻
        kept_items, dropped = apply_resident_budget(all_items)
        payload = {
            "bank": bank, "window": args.window,
            "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "delta": {k: v for k, v in d.items() if k != "items"},
            "cluster": {k: v for k, v in c.items() if k != "pairs"},
            "conflicts": cf["pairs"],
            "items": kept_items,
            "resident_budget": {"max_per_bank": RESIDENT_MAX_PER_BANK,
                                "kept": len(kept_items), "dropped": dropped},
            "near_duplicates": c["pairs"][:40],
        }
        out = args.out or os.path.join(STATE_DIR, f"candidates-{dt.date.today().isoformat()}.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        tiers: dict[str, int] = {}
        for pr in payload["conflicts"]:
            tiers[pr["model_tier"]] = tiers.get(pr["model_tier"], 0) + 1
        tier_txt = " ".join(f"{k}={v}" for k, v in sorted(tiers.items())) or "无冲突"
        print(f"候选 {len(payload['items'])} 条（全 light，预算 {RESIDENT_MAX_PER_BANK}/库，"
              f"超出 {dropped} 条只标不进常驻） / 近重复对 "
              f"{len(payload['near_duplicates'])} / 冲突候选 {len(payload['conflicts'])}"
              f"（{tier_txt}） → {out}")
        return 0

    if args.cmd == "write":
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = data.get("items") if isinstance(data, dict) else data
        try:
            res = write_items(bank, items or [], dry_run=args.dry_run,
                              allow_handoff=args.allow_handoff)
        except ApiError as exc:
            print(f"写入失败：{exc}", file=sys.stderr)
            return 1
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if not res["rejected"] else 1

    if args.cmd == "run":
        hours = parse_window(args.window)
        before = check(bank)
        d = delta(bank, hours)
        c = cluster(bank, parse_window(args.cluster_window))
        cf = conflicts(bank, parse_window(args.cluster_window))
        h = collect_handoff(hours)
        write_res = {"written": 0, "accepted": 0, "rejected": []}
        if args.input and args.auto_write:
            with open(args.input, "r", encoding="utf-8") as f:
                data = json.load(f)
            items = data.get("items") if isinstance(data, dict) else data
            try:
                write_res = write_items(bank, items or [], dry_run=False)
            except ApiError as exc:
                print(f"写入失败：{exc}", file=sys.stderr)
                return 1
        after = check(bank)
        report = {
            "bank": bank,
            "window": args.window,
            "health_before": before["ok"],
            "total": after["total"],
            "new_in_window": d["new_in_window"],
            "never_consolidated": d["never_consolidated"],
            "invalidated": d["invalidated"],
            "near_duplicate_pairs": c["pair_count"],
            "conflict_pairs": cf["pair_count"],
            # 分层用模型（D11.4）：报告里给出「这批冲突有几条要 strong 判」，
            # 消费方据此决定是否值得起强模型，不看脚本自评。
            "conflict_tiers": {
                tier: sum(1 for pr in cf["pairs"] if pr.get("model_tier") == tier)
                for tier in (MODEL_TIER_LIGHT, MODEL_TIER_STRONG)
            },
            "handoff_conclusions": len(h),
            "written": write_res.get("written", 0),
            "rejected": write_res.get("rejected", [])[:10],
            "health_after": after["ok"],
            "checked_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        with open(os.path.join(STATE_DIR, f"run-{dt.date.today().isoformat()}.json"),
                  "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        # 顺带刷新候选池：每日 job 跑 run 时同源产出 candidates-YYYY-MM-DD.json
        try:
            cand_items = []
            for it in (d.get("items") if isinstance(d, dict) else (d or [])):
                cand_items.append({
                    "text": it.get("text", ""),
                    "scope": "task",
                    "evidence_refs": [f"hindsight:{bank}#{it.get('id')}"],
                    "origin": "hindsight-delta",
                })
            cand_payload = {
                "bank": bank,
                "window_hours": hours,
                "generated_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                "delta": d,
                "cluster": c,
                "conflicts": cf,
                "handoff": h,
                "items": cand_items,
            }
            with open(os.path.join(STATE_DIR, f"candidates-{dt.date.today().isoformat()}.json"), "w", encoding="utf-8") as f:
                json.dump(cand_payload, f, ensure_ascii=False, indent=2)
        except Exception as exc:  # 候选池刷新失败不影响 run 结论
            print(f"候选池刷新失败（忽略）：{exc}")
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print(f"dream run bank={bank} 体检={before['ok']} 新增={report['new_in_window']} "
                  f"近重复对={report['near_duplicate_pairs']} 冲突候选={report['conflict_pairs']} "
                  f"已写={report['written']} 收口体检={after['ok']} total={after['total']}")
        return 0 if after["ok"] else 1

    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
