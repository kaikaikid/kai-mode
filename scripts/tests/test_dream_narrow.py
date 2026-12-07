#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dream.py 的窄口与分层行为用例（ADR-0049 W6 / D11.1 / D11.4）。

三条窄口：谁能立即写（§七）、由哪档模型判（D11.4）、常驻收多少（§九.1）。
每条都写正反两向，防止「把口子改宽」这种只改一行、测不出来的退化。
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DREAM = REPO / "scripts" / "dream.py"

_spec = importlib.util.spec_from_file_location("dream_under_test", DREAM)
dream = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("dream_under_test", dream)
_spec.loader.exec_module(dream)


# ---------------------------------------------------------------- §七 写入通道

def test_immediate_channel_for_user_claims():
    """正例：团长亲口讲的四类（纠正/偏好/约定/决定）→ immediate。"""
    for tag in ("user:correction", "user:preference", "user:commitment", "user:decision"):
        assert dream.write_channel({"tags": [tag], "text": "随便什么内容"}) == "immediate", tag


def test_inferred_items_never_get_immediate_channel():
    """反例：系统推断的条目（无 user:* 痕迹）→ 只能走 candidate。"""
    for item in ({"kind": "inferred-mood", "text": "看起来他今天不太高兴"},
                 {"text": "未标来源的推断"},
                 {"tags": ["hindsight-delta"], "text": "整理出来的候选"}):
        assert dream.write_channel(item) == "candidate", item


def test_channel_reads_kind_as_well_as_tags():
    """边界：`kind` 单字段也要认，否则别处只写 kind 的入口会漏判成 candidate。"""
    assert dream.write_channel({"kind": "user:preference"}) == "immediate"


# ---------------------------------------------------------------- D11.4 分层

def test_explicit_low_score_stays_light():
    """正例：显式 supersedes 且分歧不高 → 事实在数据里，light 核对即可。"""
    assert dream.tier_for_conflict(0.40, "explicit") == dream.MODEL_TIER_LIGHT


def test_high_score_escalates_to_strong():
    """反例：分歧分越线 → 必须升 strong，不许 light 自判。"""
    assert dream.tier_for_conflict(dream.ESCALATE_SCORE, "explicit") == dream.MODEL_TIER_STRONG
    assert dream.tier_for_conflict(0.95, "explicit") == dream.MODEL_TIER_STRONG


def test_inferred_conflict_always_strong():
    """反例：推断出来的取代/对立，分再低也交 strong——弱模型判是非必错。"""
    assert dream.tier_for_conflict(0.01, "inferred") == dream.MODEL_TIER_STRONG


def test_tier_names_are_abstract():
    """档位只许抽象名，写死模型名即违反 D11.4。"""
    assert (dream.MODEL_TIER_LIGHT, dream.MODEL_TIER_STRONG) == ("light", "strong")


# ---------------------------------------------------------------- §九.2 红线：handoff 不进 bank

GOOD_ITEM = {"text": "这条候选的正文足够长，能过最短长度门槛", "scope": "task",
             "evidence_refs": ["handoff/60-board/x.md:12"]}


def test_handoff_conclusion_blocked_by_default():
    """反例：handoff 结论直接进 write → 必拒（红线：handoff 不进 bank）。"""
    errs = dream.validate_item(dict(GOOD_ITEM, origin="handoff-conclusion"))
    assert any("handoff" in e for e in errs), errs


def test_handoff_conclusion_allowed_when_explicitly_flagged():
    """正例：人工确认后加 --allow-handoff → 放行，红线不是死墙而是闸门。"""
    errs = dream.validate_item(dict(GOOD_ITEM, origin="handoff-conclusion"), allow_handoff=True)
    assert errs == [], errs


def test_hindsight_item_not_affected_by_handoff_rule():
    """边界：hindsight 候选不受这条红线牵连。"""
    errs = dream.validate_item(dict(GOOD_ITEM, origin="hindsight-delta"))
    assert errs == [], errs


# ---------------------------------------------------------------- §九.1 常驻预算

def test_budget_keeps_everything_under_limit():
    """正例：不超预算就一条不丢。"""
    items = [{"text": f"第{i}条"} for i in range(dream.RESIDENT_MAX_PER_BANK)]
    kept, dropped = dream.apply_resident_budget(items)
    assert len(kept) == len(items) and dropped == 0


def test_budget_truncates_and_counts_overflow():
    """反例：超预算只截断、不抛错，且必须报出超出几条（不是静默丢弃）。"""
    n = dream.RESIDENT_MAX_PER_BANK + 5
    kept, dropped = dream.apply_resident_budget([{"text": f"第{i}条"} for i in range(n)])
    assert len(kept) == dream.RESIDENT_MAX_PER_BANK
    assert dropped == 5
    assert kept[-1]["text"] == f"第{dream.RESIDENT_MAX_PER_BANK - 1}条"


def test_budget_negative_limit_means_zero():
    """边界：负数上限按 0 处理，不返回负的 dropped。"""
    kept, dropped = dream.apply_resident_budget([{"text": "x"}], max_per_bank=-3)
    assert kept == [] and dropped == 1
