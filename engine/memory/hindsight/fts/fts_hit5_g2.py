# -*- coding: utf-8 -*-
"""G2 hit@5: independent-label acceptance with self-reference gate (spec §5).

- Labels come from the EXTERNAL file g2_labels.json (black-dragon blind labels),
  never derived from index text/word-frequency.
- Known acceptance/self-referential docs (g2_exclusions.json) are removed from
  candidacy: fetch top10, drop excluded, take first 5 as effective top5.
- Pollution gate: count excluded docs inside the RAW top5; must be 0 per spec.
  A non-zero count is reported, never silently dropped.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hindsight_fts as hf  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    labels = load("g2_labels.json")["labels"]
    excluded = load("g2_exclusions.json")["excluded"]
    rows = []
    hits = {"literal": [0, 0], "term": [0, 0]}
    not_indexed = []
    for item in labels:
        bank, q, cls, want = item["bank"], item["query"], item["class"], set(item["ids"])
        # sanity: every label id should exist in the bank table
        try:
            got = [r["memory_id"] for r in hf.search(bank, q, 10)]
        except Exception as e:
            rows.append({"bank": bank, "query": q, "class": cls, "error": str(e)[:120]})
            continue
        raw_top5 = got[:5]
        self_ref = [m for m in raw_top5 if m in excluded]
        effective = [m for m in got if m not in excluded][:5]
        ok = bool(set(effective) & want)
        hits[cls][0] += ok
        hits[cls][1] += 1
        r = {"bank": bank, "query": q, "class": cls, "hit": ok,
             "effective_top5": [m[:8] for m in effective],
             "self_ref_in_raw_top5": [m[:8] for m in self_ref]}
        if not ok:
            r["want"] = sorted(m[:8] for m in want)
        rows.append(r)
    total_ok = hits["literal"][0] + hits["term"][0]
    total_n = hits["literal"][1] + hits["term"][1]
    polluted = [r for r in rows if r.get("self_ref_in_raw_top5")]
    print("hit@5 overall: %d/%d = %.1f%%" % (total_ok, total_n, 100.0 * total_ok / max(total_n, 1)))
    for cls in ("literal", "term"):
        ok, n = hits[cls]
        print("hit@5 %-7s: %d/%d = %.1f%%" % (cls, ok, n, 100.0 * ok / max(n, 1)))
    print("pollution: %d/%d queries with self-ref docs in raw top5 (gate requires 0)" %
          (len(polluted), total_n))
    for r in polluted:
        print("  polluted:", r["bank"], repr(r["query"]), r["self_ref_in_raw_top5"])
    print("--- misses:")
    any_miss = False
    for r in rows:
        if r.get("error") or not r.get("hit", True):
            any_miss = True
            print(r)
    if not any_miss:
        print("(none)")
    if not_indexed:
        print("label-not-indexed:", not_indexed)


if __name__ == "__main__":
    main()
