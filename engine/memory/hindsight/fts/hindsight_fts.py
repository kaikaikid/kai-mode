# -*- coding: utf-8 -*-
"""Hindsight L1 FTS5 index layer — read-only sync + query.

Spec: Shared/kai-team/memory-fts-layer-spec.md
- One FTS5 table per assistant:<role> bank; index text + tags + bank_id.
- Index file: %APPDATA%\\OpenBot\\hindsight-fts\\fts.sqlite3
- Read-only vs Hindsight 8888 (GET banks / memories:list only).
- Query returns [{memory_id, snippet, score}]; bm25-derived, smaller=better hidden.
"""
import json
import os
import re
import sqlite3
import sys
import time
import urllib.request

# 路径统一走 engine/memory/memory.paths（迁移单 §3.4-3）；本文件不再按 %APPDATA% 写死索引位置。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # fts/ 自身：-I 下不进 sys.path
import _bootstrap  # noqa: E402,F401  # 向上找到 engine/memory 并挂进 sys.path
from memory_paths import fts_index as _fts_index  # noqa: E402

API = os.environ.get("HINDSIGHT_API", "http://127.0.0.1:8888")
# spec indexes assistant:* banks; the Guild bank (opening recall #2) is added
# as an extra table so the 开场三查 FTS path covers it too. Override via env.
EXTRA_BANKS = [b for b in os.environ.get(
    "HINDSIGHT_FTS_EXTRA_BANKS", "agent-30bc9422").split(",") if b.strip()]
INDEX_DIR = os.path.dirname(str(_fts_index()))
DB_PATH = str(_fts_index())
PAGE = 200
SNIPPET_LEN = 24  # snippet() tokens around match -> ~160 chars

# R10：读接口的成本契约。limit 越界一律稳定拒绝（ValueError），
# 不再把负数透成"无限制查询"、把超大数透成全表扫描。
LIMIT_MIN, LIMIT_MAX = 1, 50


def _check_limit(limit):
    """收敛 limit 到 [1, 50]；越界/非整数稳定抛 ValueError，不做静默钳制。"""
    if isinstance(limit, (bool, float)):  # bool 是 int 子类、float 会被截断——都不收
        raise ValueError("limit must be an integer 1..50, got %r" % (limit,))
    try:
        n = int(limit)
    except (TypeError, ValueError):
        raise ValueError("limit must be an integer 1..50, got %r" % (limit,))
    if not (LIMIT_MIN <= n <= LIMIT_MAX):
        raise ValueError("limit out of range 1..50, got %r" % (limit,))
    return n


def http_json(path, method="GET", body=None):
    url = API + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def table_name(bank_id):
    return "fts_" + re.sub(r"[^a-z0-9]+", "_", bank_id.lower()).strip("_")


def target_banks():
    """assistant:* banks (spec) plus extra shared banks (Guild) for the opening gate."""
    d = http_json("/v1/default/banks")
    banks = d.get("banks") or d.get("data") or d
    ids = [b["bank_id"] if isinstance(b, dict) else b for b in banks]
    return [b for b in ids if b.startswith("assistant:")] + \
           [b for b in EXTRA_BANKS if b in ids]


def list_memories(bank_id):
    """Yield normalized rows for a bank via paginated memories/list."""
    out, offset, total = [], 0, None
    while True:
        d = http_json("/v1/default/banks/%s/memories/list?limit=%d&offset=%d" % (bank_id, PAGE, offset))
        items = d.get("items") or []
        total = d.get("total", offset + len(items))
        for m in items:
            out.append({
                "memory_id": m["id"],
                "text": m.get("text", "") or "",
                "tags": " ".join(m.get("tags") or []),
                "fact_type": m.get("fact_type") or "",
                "state": m.get("state") or "valid",
                "updated_at": m.get("updated_at") or m.get("date") or "",
            })
        offset += len(items)
        if not items or offset >= total:
            break
    return out


def ensure_schema(con):
    con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")


def drop_all(con):
    names = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'fts_%'")]
    for n in names:
        con.execute("DROP TABLE IF EXISTS %s" % n)


def upsert_bank(con, bank_id, rows):
    t = table_name(bank_id)
    con.execute("DROP TABLE IF EXISTS %s" % t)
    con.execute(
        "CREATE VIRTUAL TABLE %s USING fts5(memory_id UNINDEXED, text, tags, "
        "fact_type UNINDEXED, state UNINDEXED, updated_at UNINDEXED, "
        "bank_id UNINDEXED, tokenize='trigram')" % t)
    con.executemany(
        "INSERT INTO %s (memory_id, text, tags, fact_type, state, updated_at, bank_id) "
        "VALUES (?,?,?,?,?,?,?)" % t,
        [(r["memory_id"], r["text"], r["tags"], r["fact_type"], r["state"],
          r["updated_at"], bank_id) for r in rows])
    return len(rows)


def cmd_rebuild():
    t0 = time.time()
    banks = target_banks()
    # 索引目录由 engine/memory/memory.paths 的 fts_index 指定（D 盘数据根，不进仓）。
    # 父目录必须已存在——避免路径写错时在别处静默造出一个空索引（旧版 makedirs 的行为）。
    parent = os.path.dirname(DB_PATH)
    if parent and not os.path.isdir(parent):
        raise SystemExit(
            "FTS 索引目录不存在：%s\n请按 engine/memory/memory.paths 的 fts_index 建好目录后再重建索引。"
            % parent)
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=20000")
    ensure_schema(con)
    counts = {}
    for b in banks:
        try:
            rows = list_memories(b)
            counts[b] = upsert_bank(con, b, rows)
        except Exception as e:
            counts[b] = "ERROR: %s" % e
    con.execute("INSERT OR REPLACE INTO meta VALUES ('last_full_rebuild', ?)",
                (time.strftime("%Y-%m-%dT%H:%M:%S"),))
    con.execute("INSERT OR REPLACE INTO meta VALUES ('bank_count', ?)", (str(len(banks)),))
    con.commit()
    con.close()
    secs = round(time.time() - t0, 1)
    print(json.dumps({"mode": "rebuild", "banks": counts, "seconds": secs}, ensure_ascii=False))


def cmd_sync():
    """Incremental: diff id/updated_at per bank, upsert changed, delete missing."""
    t0 = time.time()
    if not os.path.exists(DB_PATH):
        return cmd_rebuild()
    banks = target_banks()
    con = sqlite3.connect(DB_PATH, timeout=20)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=20000")
    ensure_schema(con)
    changed, errors = 0, []
    try:
        for b in banks:
            t = table_name(b)
            try:
                rows = list_memories(b)
                have = {r[0]: r[1] for r in con.execute(
                    "SELECT memory_id, updated_at FROM %s" % t)} if _table_exists(con, t) else {}
                want = {r["memory_id"]: r for r in rows}
                if not _table_exists(con, t):
                    upsert_bank(con, b, rows)
                    changed += len(rows)
                    continue
                new_ids = set(want) - set(have)
                del_ids = set(have) - set(want)
                dirty = [r for r in rows if r["memory_id"] in want
                         and r["memory_id"] in have
                         and (have[r["memory_id"]] or "") != (r["updated_at"] or "")]
                if new_ids or del_ids or dirty:
                    # small banks: cheapest correct path is re-upsert the bank table
                    upsert_bank(con, b, rows)
                    changed += len(new_ids) + len(del_ids) + len(dirty)
            except Exception as e:
                errors.append("%s: %s" % (b, e))
        con.execute("INSERT OR REPLACE INTO meta VALUES ('last_sync', ?)",
                    (time.strftime("%Y-%m-%dT%H:%M:%S"),))
        con.commit()
    finally:
        con.close()
    print(json.dumps({"mode": "sync", "changed": changed, "errors": errors,
                      "seconds": round(time.time() - t0, 2)}, ensure_ascii=False))


def _table_exists(con, t):
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                       (t,)).fetchone() is not None


def _terms(query):
    terms = [t for t in re.split(r"[\s,.;:!?。，；：！？()（）]+", query)
             if len(t) >= 3]
    if not terms and len(query.strip()) >= 3:
        terms = [query.strip()]
    return terms


def _quote(t):
    return '"%s"' % t.replace('"', '""')


def _like_escape(s):
    return s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _like_snippet(text, tags, q):
    """Windowed snippet around first occurrence; match wrapped in []."""
    flat = re.sub(r"\s+", " ", text).strip()
    idx = flat.find(q)
    if idx < 0:
        base = re.sub(r"\s+", " ", (tags + " … " + flat)[:170]).strip()
        return "[%s] %s" % (q, base)
    start = max(0, idx - 70)
    end = min(len(flat), idx + len(q) + 90)
    win = flat[start:end]
    rel = idx - start
    win = win[:rel] + "[" + win[rel:rel + len(q)] + "]" + win[rel + len(q):]
    return ("…" if start > 0 else "") + win + ("…" if end < len(flat) else "")


def _like_search(con, t, q, limit):
    """Substring fallback for short (compact len < 3) queries.

    Scans text OR tags (trigram FTS has a 3-char floor, so 2-char Chinese
    core words would otherwise be unretrievable). Small tables (<1k rows),
    full scan is sub-millisecond. Ranked by occurrence count, then recency;
    score occ/(occ+1) keeps 1 hit at the historic 0.5 and grows monotonically.
    """
    pat = "%" + _like_escape(q) + "%"
    sql = ("SELECT memory_id, text, tags, updated_at FROM %s "
           "WHERE state='valid' AND (text LIKE ? ESCAPE '\\' OR tags LIKE ? ESCAPE '\\')" % t)
    cands = []
    for mid, text, tags, updated in con.execute(sql, (pat, pat)):
        occ = (text or "").count(q) + (tags or "").count(q)
        if occ > 0:
            cands.append((occ, updated or "", mid, text or "", tags or ""))
    # sort by occ desc, then updated_at desc
    cands.sort(key=lambda r: (r[0], r[1]), reverse=True)
    out = []
    for occ, _, mid, text, tags in cands[:limit]:
        out.append({"memory_id": mid,
                    "snippet": _like_snippet(text, tags, q),
                    "score": round(occ / (occ + 1.0), 4)})
    return out


def search(bank_id, query, limit=5):
    """Return [{memory_id, snippet, score}] or raise RuntimeError with fallback hint.

    Ranking: docs matching ALL terms first (AND), then best OR matches to fill
    the limit — multi-keyword queries should not be crowded out by single-term
    hits. Queries with <3 non-blank chars (e.g. 2-char Chinese words, which the
    trigram tokenizer cannot index) go through the LIKE substring fallback.
    Only state='valid' memories are returned.

    limit 必须在 1..50 内，越界抛 ValueError（稳定拒绝，不静默钳制）。
    """
    limit = _check_limit(limit)
    if not os.path.exists(DB_PATH):
        raise RuntimeError("fts index missing (%s) — fallback to Hindsight recall" % DB_PATH)
    con = sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True, timeout=5)
    con.execute("PRAGMA busy_timeout=5000")
    try:
        t = table_name(bank_id)
        if not _table_exists(con, t):
            raise RuntimeError("no fts table for %s — fallback to Hindsight recall" % bank_id)
        compact = re.sub(r"\s+", "", query or "")
        if 1 <= len(compact) < 3:
            return _like_search(con, t, compact, limit)
        terms = _terms(query)
        out, seen = [], set()
        base = "SELECT memory_id, snippet(%s, 1, '[', ']', '…', %d), bm25(%s) FROM %s" % (
            t, SNIPPET_LEN, t, t)
        if terms:
            passes = []
            if len(terms) > 1:
                passes.append(" ".join(_quote(x) for x in terms))  # implicit AND
            passes.append(" OR ".join(_quote(x) for x in terms))
            for expr in passes:
                need = limit - len(out)
                if need <= 0:
                    break
                sql = base + " WHERE %s MATCH ? AND state='valid' ORDER BY bm25(%s) LIMIT ?" % (t, t)
                for mid, snip, bm in con.execute(sql, (expr, need + len(terms))):
                    if mid not in seen:
                        seen.add(mid)
                        out.append(_row(mid, snip, bm))
                        if len(out) >= limit:
                            break
        else:
            # blank / punctuation-only query: nothing to match; never full-scan
            return []
        return out
    finally:
        con.close()


def _row(mid, snip, bm):
    snip = re.sub(r"\s+", " ", snip).strip()
    score = round(1.0 / (1.0 + max(float(bm), 0.0)), 4) if bm is not None else 0.5
    return {"memory_id": mid, "snippet": snip, "score": score}


def cmd_query(bank_id, query, limit=5):
    try:
        n = _check_limit(limit)
    except ValueError as e:
        print("error: %s" % e)
        raise SystemExit(2)
    print(json.dumps(search(bank_id, query, n), ensure_ascii=False, indent=1))


def main(argv):
    if len(argv) >= 1 and argv[0] == "rebuild":
        cmd_rebuild()
    elif len(argv) >= 1 and argv[0] == "sync":
        cmd_sync()
    elif len(argv) >= 3 and argv[0] == "query":
        try:
            lim = int(argv[3]) if len(argv) > 3 else 5
        except ValueError:
            print("error: limit must be an integer 1..50, got %r" % (argv[3],))
            sys.exit(2)
        cmd_query(argv[1], argv[2], lim)
    else:
        print("usage: hindsight_fts.py sync | rebuild | query <bank_id> <query> [limit]")
        print("       limit 1..%d (default 5); sync/rebuild 是显式维护入口，供 job/人工调用" % LIMIT_MAX)
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
