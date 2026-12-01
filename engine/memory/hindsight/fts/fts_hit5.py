# -*- coding: utf-8 -*-
"""hit@5 labeled acceptance for the FTS layer (spec §5, 2026-11-30 ruling).

20 labeled queries: 10 literal (id/port/version/proper-noun/path) + 10
terminology (concept). Ground truth is INDEPENDENT of FTS ranking: target =
row containing all must-tokens (SQL LIKE containment) with max occurrences.
Test = search() top5 contains target. Misses print target text for judging
mislabel vs true retrieval miss.
"""
import os
import sys

_FTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _FTS_DIR)
import _bootstrap  # noqa: E402,F401  # 向上找到 engine/memory 并挂进 sys.path
import sqlite3
from hindsight_fts import DB_PATH, table_name, search

# (bank, query, must_tokens_all_contained, class)
LABELS = [
    # --- literal: id / port / version / proper noun / path ---
    ("agent-30bc9422", "8888", ["8888"], "literal"),
    ("assistant:nordrassil", "8890", ["8890"], "literal"),
    ("assistant:nordrassil", "0.3.0", ["0.3.0"], "literal"),
    ("assistant:nordrassil", "hindsight-512", ["hindsight-512"], "literal"),
    ("assistant:reinhardt", "fts.sqlite3", ["fts", "sqlite3"], "literal"),
    ("assistant:reinhardt", "memory_fts_search", ["memory_fts_search"], "literal"),
    ("assistant:nordrassil", "8788", ["8788"], "literal"),
    ("assistant:nordrassil", "role-person-ids", ["role-person-ids"], "literal"),
    ("assistant:reinhardt", "start-hindsight", ["start-hindsight"], "literal"),
    ("assistant:reinhardt", "03:00", ["03:00"], "literal"),
    # --- terminology: concept queries ---
    ("assistant:nordrassil", "dream 热深分离", ["dream", "深分离"], "term"),
    ("assistant:nordrassil", "verdict dict 归一", ["verdict", "dict"], "term"),
    ("assistant:nordrassil", "ship 票面 代提交", ["ship", "票面"], "term"),
    ("assistant:nordrassil", "开场三查", ["开场三查"], "term"),
    ("assistant:nordrassil", "evidence_ref 收口", ["evidence_ref"], "term"),
    ("assistant:nordrassil", "Dreaming 周期复盘", ["Dreaming", "复盘"], "term"),
    ("agent-30bc9422", "记忆桥 v2", ["记忆桥"], "term"),
    ("agent-30bc9422", "权限矩阵", ["权限矩阵"], "term"),
    ("assistant:nordrassil", "私人 bank 迁移", ["私人 bank 迁移"], "term"),
    ("assistant:kona", "速推 run", ["速推"], "term"),
]


def ground_truth(con, bank, tokens):
    t = table_name(bank)
    cols = con.execute("SELECT memory_id, text, tags, updated_at FROM %s WHERE state='valid'" % t).fetchall()
    cands = []
    for mid, text, tags, updated in cols:
        blob = (text or "") + "\n" + (tags or "")
        if all(tok in blob for tok in tokens):
            occ = sum(blob.count(tok) for tok in tokens)
            cands.append((occ, updated or "", mid, text or ""))
    if not cands:
        return None
    cands.sort(key=lambda r: (r[0], r[1]), reverse=True)
    return cands[0][2], cands[0][3]


def main():
    con = sqlite3.connect("file:%s?mode=ro" % DB_PATH.replace("\\", "/"), uri=True, timeout=10)
    rows, hits = [], {"literal": [0, 0], "term": [0, 0]}
    for bank, q, toks, cls in LABELS:
        gt = ground_truth(con, bank, toks)
        if gt is None:
            rows.append({"bank": bank, "query": q, "class": cls,
                         "verdict": "MISLABEL-no-ground-truth", "tokens": toks})
            continue
        target, target_text = gt
        try:
            got = [r["memory_id"] for r in search(bank, q, 5)]
        except Exception as e:
            rows.append({"bank": bank, "query": q, "class": cls, "target": target,
                         "verdict": "ERROR %s" % e})
            continue
        ok = target in got
        hits[cls][0] += ok
        hits[cls][1] += 1
        r = {"bank": bank, "query": q, "class": cls, "target": target[:8],
             "hit": ok, "rank": got.index(target) + 1 if ok else None}
        if not ok:
            r["target_text"] = target_text[:300]
            r["got_top5"] = [g[:8] for g in got]
        rows.append(r)
    total_ok = hits["literal"][0] + hits["term"][0]
    total_n = hits["literal"][1] + hits["term"][1]
    print("hit@5 overall: %d/%d = %.1f%%" % (total_ok, total_n, 100.0 * total_ok / total_n))
    for cls in ("literal", "term"):
        ok, n = hits[cls]
        print("hit@5 %-7s: %d/%d = %.1f%%" % (cls, ok, n, 100.0 * ok / max(n, 1)))
    print("--- misses / problems:")
    for r in rows:
        if not r.get("hit", True) or r.get("verdict", "").startswith("MISLABEL") \
                or r.get("verdict", "").startswith("ERROR"):
            print(r)


if __name__ == "__main__":
    main()
