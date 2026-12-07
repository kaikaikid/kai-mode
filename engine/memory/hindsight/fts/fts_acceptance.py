# -*- coding: utf-8 -*-
"""Acceptance test for the FTS layer vs pure Hindsight recall.

Per spec §5, over 20 hot opening-gate-style queries:
- token reduction >= 50%  (estimated; raw chars reported alongside)
- top5 overlap FTS vs recall >= 80%
- rebuild < 120 s (measured separately)
Token estimator: cjk chars ~0.7 tok/char, other ~0.28 tok/char (approximate,
labeled as estimate). Injection basis: recall side = top5 result texts
(what an agent injects after recall); FTS side = top5 snippets.
"""
import json
import os
import sys
import time
import urllib.request

_FTS_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _FTS_DIR)
import _bootstrap  # noqa: E402,F401  # 向上找到 engine/memory 并挂进 sys.path
import hindsight_fts as hf  # noqa: E402

API = hf.API


def recall_full(bank_id, query):
    """Full fused recall result list (limit param unsupported; budget default)."""
    d = hf.http_json("/v1/default/banks/%s/memories/recall" % bank_id,
                     method="POST", body={"query": query})
    return d.get("results") or []


def recall_top5(bank_id, query):
    return [(r["id"], (r.get("text") or "")) for r in recall_full(bank_id, query)[:5]]


def recall_keyword_top5(bank_id, query):
    """Top5 of recall's keyword arm only — the same-mode comparator for FTS."""
    rows = [(r["id"], (r.get("scores") or {}).get("keyword"), (r.get("text") or ""))
            for r in recall_full(bank_id, query)]
    rows = [x for x in rows if x[1] is not None]
    rows.sort(key=lambda x: x[1], reverse=True)
    return [(i, t) for i, _, t in rows[:5]]


def fts_top5(bank_id, query):
    return [(r["memory_id"], r["snippet"]) for r in hf.search(bank_id, query, 5)]


def est_tokens(s):
    cjk = sum(1 for c in s if "\u3400" <= c <= "\u9fff" or "\uf900" <= c <= "\ufaff"
              or "\u3040" <= c <= "\u30ff" or "\uac00" <= c <= "\ud7af")
    other = len(s) - cjk
    return cjk * 0.7 + other * 0.28


QUERIES = [
    ("assistant:nordrassil", "Hindsight 部署拓扑 迁移"),
    ("assistant:nordrassil", "dream 技能 0.3 热 深分离"),
    ("assistant:nordrassil", "kai-mode 内核 verdict dict 修复"),
    ("assistant:nordrassil", "pre-push 假失败 resume blocked"),
    ("assistant:nordrassil", "no_commit 票面 代提交 收口"),
    ("assistant:nordrassil", "记忆架构 V1.1 四道门 硬门"),
    ("assistant:nordrassil", "审查台 8889 只读 UI"),
    ("assistant:nordrassil", "pg0 hindsight-512 真源 目录"),
    ("assistant:nordrassil", "EG2 8890 嵌入 维度"),
    ("assistant:nordrassil", "routine 长任务 唤醒 自动化"),
    ("agent-30bc9422", "MCP 配置 8888 边界"),
    ("agent-30bc9422", "七席 Hindsight 记忆桥 v2"),
    ("agent-30bc9422", "权限矩阵 未列名 默认授权"),
    ("agent-30bc9422", "Tag 规范 status 生命周期"),
    ("agent-30bc9422", "WikiTrace 证据 关联 设计"),
    ("agent-30bc9422", "dreaming 复盘 整合"),
    ("assistant:reinhardt", "Hindsight 迁移 终态 tools"),
    ("assistant:reinhardt", "团长 偏好 图形化 信息"),
    ("assistant:kona", "Kai-vass 速推 工单 run"),
    ("assistant:kona", "BOOK 外发 确认 边界"),
]


def main():
    rows = []
    tot_r = tot_f = 0.0
    tot_rc = tot_fc = 0
    overlaps, armed, kw_overlaps = [], [], []
    for bank, q in QUERIES:
        try:
            r = recall_top5(bank, q)
        except Exception as e:
            rows.append({"bank": bank, "query": q, "recall_error": str(e)[:120]})
            continue
        try:
            f = fts_top5(bank, q)
        except Exception as e:
            rows.append({"bank": bank, "query": q, "fts_error": str(e)[:120]})
            continue
        r_txt = "\n".join(t for _, t in r)
        f_txt = "\n".join(t for _, t in f)
        r_tok, f_tok = est_tokens(r_txt), est_tokens(f_txt)
        r_ids = {i for i, _ in r}
        f_ids = {i for i, _ in f}
        ov = len(r_ids & f_ids) / max(len(r_ids), 1)
        overlaps.append(ov)
        try:
            k = recall_keyword_top5(bank, q)
            k_ids = {i for i, _ in k}
            kw_overlaps.append(len(f_ids & k_ids) / max(len(k_ids), 1))
        except Exception:
            pass
        tot_r += r_tok
        tot_f += f_tok
        tot_rc += len(r_txt)
        tot_fc += len(f_txt)
        rows.append({"bank": bank, "query": q,
                     "recall_tok": round(r_tok, 1), "fts_tok": round(f_tok, 1),
                     "reduction_pct": round(100 * (1 - f_tok / r_tok), 1) if r_tok else 0,
                     "fts_hits": len(f),
                     "overlap_top5": len(r_ids & f_ids),
                     "overlap_pct": round(100 * ov, 0)})
        armed.append((len(f), ov))
    summary = {
        "queries": len(rows),
        "avg_recall_tok": round(tot_r / len(overlaps), 1),
        "avg_fts_tok": round(tot_f / len(overlaps), 1),
        "token_reduction_pct": round(100 * (1 - tot_f / tot_r), 1),
        "recall_chars": tot_rc, "fts_chars": tot_fc,
        "char_reduction_pct": round(100 * (1 - tot_fc / tot_rc), 1),
        "avg_overlap_pct": round(100 * sum(overlaps) / len(overlaps), 1),
        "min_overlap_pct": round(100 * min(overlaps), 0),
        "avg_kwarm_overlap_pct": round(100 * sum(kw_overlaps) / max(1, len(kw_overlaps)), 1),
        "min_kwarm_overlap_pct": round(100 * min(kw_overlaps), 0) if kw_overlaps else None,
        "fts_armed_queries": sum(1 for h, _ in armed if h >= 3),
        "armed_overlap_pct": round(100 * sum(o for h, o in armed if h >= 3)
                                   / max(1, sum(1 for h, _ in armed if h >= 3)), 1),
        "zero_hit_queries": sum(1 for h, _ in armed if h == 0),
        "note": "token numbers are estimates (cjk 0.7 / other 0.28 tok per char); char counts are exact",
    }
    # rebuild timing
    t0 = time.time()
    import subprocess, sys
    subprocess.run([sys.executable, "-I", "hindsight_fts.py", "rebuild"],
                   cwd=_FTS_DIR,
                   capture_output=True, timeout=300)
    summary["rebuild_seconds"] = round(time.time() - t0, 1)
    print(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
