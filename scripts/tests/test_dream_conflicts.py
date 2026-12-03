"""dream 冲突判据的回归测例（2026-12-03）。

背景：近重复用 difflib 相似度（量「同」），抓不到矛盾（量「异」）。
已知矛盾对 a6c37ee7（11-26「内置记忆加 bridge」）vs dc80166f（11-30「内置记忆
只读冻结」）的 ratio 只有 0.152，永远进不了 0.82 的近重复簇。本测例钉住：
1. 这类「同主题、较新一侧带更正/取代信号」的对必须被列为冲突候选；
2. 近重复（ratio ≥ threshold）不重复报成冲突；
3. metadata.supersedes 显式指向必须被抓到；
4. 无共享主题、无取代信号的对不误报。
"""

from __future__ import annotations

import datetime as dt
import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DREAM = REPO / "scripts" / "dream.py"

_spec = importlib.util.spec_from_file_location("dream_under_test", DREAM)
dream = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dream)


def _iso(days_ago: float) -> str:
    t = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_ago)
    return t.isoformat(timespec="seconds")


def mem(mid: str, text: str, days_ago: float, tags=None, meta=None) -> dict:
    return {
        "id": mid,
        "text": text,
        "tags": tags or [],
        "metadata": meta or {},
        "state": "valid",
        "mentioned_at": _iso(days_ago),
    }


def run(rows, window=168.0):
    """window 单位是小时；168 = 7 天。"""
    return dream.detect_conflicts(rows, bank="test-bank", window_hours=window)


def pair_between(res, a_id, b_id):
    for pr in res["pairs"]:
        if {pr["a"], pr["b"]} == {a_id, b_id}:
            return pr
    return None


def test_known_contradiction_is_caught():
    """11-26 的 bridge 约定 vs 11-30 的只读冻结：相似度极低，但必须被标出。"""
    rows = [
        mem("a6c37ee7-2880-497a-a934-67877a73b39f",
            "2026-11-26 新增 Hindsight taxonomy 标签约定：与内置记忆对应加 bridge。",
            4, tags=["type:decision", "topic:memory", "user:团长"]),
        mem("dc80166f-cdc7-4d9e-8eb1-6d656c270d5f",
            "2026-11-30 更正：内置记忆只读冻结，Hindsight 为唯一总账。",
            1, tags=["type:decision", "status:confirmed"]),
    ]
    res = run(rows)
    pr = pair_between(res, rows[0]["id"], rows[1]["id"])
    assert pr is not None, "已知矛盾对未被标出"
    assert pr["a"] == rows[0]["id"] and pr["b"] == rows[1]["id"], "应按时间排成旧→新"
    assert pr["type"] == "supersession"
    assert "更正" in pr["cues"]
    assert pr["conflict_mark"]["against"] == rows[0]["id"]
    assert pr["conflict_mark"]["escalated_to_leader"] is True
    assert len(pr["evidence_refs"]) == 2


def test_near_duplicate_not_reported_as_conflict():
    """近重复交给 cluster；即使带了「更正」字样，也不在冲突里重复报。"""
    rows = [
        mem("dup-old", "记忆整理只在后台跑，不写热路径，缺证据不写。", 4),
        mem("dup-new", "记忆整理只在后台跑，不写热路径，缺证据不写，已更正。", 1),
    ]
    res = run(rows)
    assert pair_between(res, "dup-old", "dup-new") is None


def test_explicit_supersedes_is_caught_without_shared_text():
    rows = [
        mem("old-rule-1", "看板刷新由 git 钩子打脏标记。", 4),
        mem("new-rule-1", "完全无关的另一句内容，讲部署门禁。", 1,
            meta={"supersedes": "old-rule-1"}),
    ]
    res = run(rows)
    pr = pair_between(res, "old-rule-1", "new-rule-1")
    assert pr is not None
    assert pr["type"] == "supersession"
    assert pr["confidence"] == "explicit"
    assert pr["conflict_mark"]["escalated_to_leader"] is False


def test_opposition_without_supersede_cue():
    rows = [
        mem("opp-old", "该功能默认开启，允许内置记忆写入。", 4),
        mem("opp-new", "该功能默认关闭，内置记忆写入受限。", 1),
    ]
    res = run(rows)
    pr = pair_between(res, "opp-old", "opp-new")
    assert pr is not None
    assert pr["type"] == "opposition"
    assert pr["opposition"]


def test_unrelated_pair_is_not_reported():
    rows = [
        mem("u-old", "看板刷新由钩子触发。", 4),
        mem("u-new", "部署脚本走发布门禁。", 1),
    ]
    assert run(rows)["pair_count"] == 0


def test_authority_split():
    rows = [
        mem("h-old", "旧口径：内置记忆可以两边都写，桥接照旧。", 4, tags=["user:团长"]),
        mem("h-new", "更正：内置记忆只读冻结，不再两边都写。", 1, tags=["status:confirmed"]),
        mem("a-new", "更正：内置记忆只读冻结，不再两边都写。", 1, tags=["agent:someone"]),
    ]
    res = run(rows)
    pr = pair_between(res, "h-old", "h-new")
    assert pr is not None
    assert pr["authority"] == {"a": "human", "b": "human"}
    pr2 = pair_between(res, "h-old", "a-new")
    assert pr2 is not None
    assert pr2["authority"] == {"a": "human", "b": "agent"}
