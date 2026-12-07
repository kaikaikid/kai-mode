#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory-quality 判据的窄口用例（ADR-0049 W6 / D11.4 / D11.5）。

只测可判定项：§七 枚举在不在、dream.py 的档位与分歧阈值有没有被改写。
每条正反用例都对着「有人悄悄把窄口改宽／把阈值调废」这个具体风险。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "scripts"))

from doctorlib.checks_roles import chk_memory_quality  # noqa: E402

POLICY = """# 记忆库策略

## 一、分层

略。

## 二、常驻预算（摘要优先）

每层给摘要行数预算。

## 三、数据分治

语义记忆进 bank，精确数字进 handoff/60-board，任务恢复进 handoff/10-session，
权威规范进 docs/adr。红线：handoff 不进 bank。

## 四点五、过期不删除

用 superseded_by 标记旧条目。

## 五、分层用模型

候选生成走 light，冲突判断走 strong，不在 canon 里写死模型名。

## 七、写入时机分级与分层写权

| 类别 | 判定 | 写入方式 |
|---|---|---|
| 纠正 | 「以后叫我老板」 | 立即写入 |
| 明确偏好 | 「我不吃香菜」 | 立即写入 |
| 明确约定 | 「周五之前别找我」 | 立即写入 |
| 重要时刻判定 | 系统认为重要 | 先候选 |
| 未完成话题 | 系统认为没完 | 先候选 |
| 重复模式 | 系统统计出来 | 先候选 |

## 九、创作域写入判据

创作域不新增第五层——复用四层。占位期规则：不建替代库、不往公会层凑合。

## 十、写权门禁

只写自己的库。临时工不写库。单一执笔人保留。判不了归属留 null，禁止臆造 bank_id。
"""

BINDINGS = {
    "schema": "kai-memory-bindings/1",
    "banks": {"agent-30bc9422": {"kind": "guild"},
              "assistant:kona": {"kind": "person"}},
    "layers": {"guild": {"bank_ids": ["agent-30bc9422"]},
               "person": {"bank_ids": ["assistant:kona"]}},
    "agents": {"agent-kona": {"bank_id": "assistant:kona"}},
}


def make_repo(tmp_path: Path) -> Path:
    """造一个只有记忆层的最小仓：绑定表 + 策略 + 从真仓复制的 dream.py。"""
    root = tmp_path / "repo"
    (root / "roles" / "canon").mkdir(parents=True)
    (root / "scripts").mkdir()
    (root / "roles" / "memory-bindings.json").write_text(
        json.dumps(BINDINGS, ensure_ascii=False), encoding="utf-8")
    (root / "roles" / "memory-bank-policy.md").write_text(POLICY, encoding="utf-8")
    (root / "scripts" / "dream.py").write_text(
        (REPO / "scripts" / "dream.py").read_text(encoding="utf-8"), encoding="utf-8")
    return root


def run(root: Path):
    return chk_memory_quality(str(root), None)


def test_clean_repo_is_ok(tmp_path):
    """正例：四节齐 + §七 枚举齐 + 档位与阈值未被改写。"""
    status, detail = run(make_repo(tmp_path))
    assert status == "ok", detail


def test_missing_section_seven_category_is_red(tmp_path):
    """反例：§七 少一类「明确偏好」——即时窄口边界漂移，必须人看。"""
    root = make_repo(tmp_path)
    pol = root / "roles" / "memory-bank-policy.md"
    pol.write_text(pol.read_text(encoding="utf-8").replace("| 明确偏好 | 「我不吃香菜」 | 立即写入 |\n", ""),
                   encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "明确偏好" in detail


def test_section_seven_without_candidate_path_is_red(tmp_path):
    """反例：§七 没有「先候选」——推断项会绕过候选直写。"""
    root = make_repo(tmp_path)
    pol = root / "roles" / "memory-bank-policy.md"
    pol.write_text(pol.read_text(encoding="utf-8").replace("先候选", "稍后处理"),
                   encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "先候选" in detail


def test_tier_nailed_to_model_name_is_red(tmp_path):
    """反例：有人把 light 档写成具体模型名——D11.4 明令不在 canon 写死模型。"""
    root = make_repo(tmp_path)
    dr = root / "scripts" / "dream.py"
    dr.write_text(dr.read_text(encoding="utf-8").replace(
        'MODEL_TIER_LIGHT = "light"', 'MODEL_TIER_LIGHT = "gpt-4o-mini"'), encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "MODEL_TIER_LIGHT" in detail


def test_escalate_threshold_out_of_range_is_red(tmp_path):
    """反例：分歧阈值被改成 1.5——「升 strong 档」永远不触发，等于取消分层。"""
    root = make_repo(tmp_path)
    dr = root / "scripts" / "dream.py"
    dr.write_text(dr.read_text(encoding="utf-8").replace(
        "ESCALATE_SCORE = 0.60", "ESCALATE_SCORE = 1.5"), encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "ESCALATE_SCORE" in detail


def test_missing_tier_function_is_red(tmp_path):
    """反例：tier_for_conflict 被删——脚本不再标「该谁判」，分层成空话。"""
    root = make_repo(tmp_path)
    dr = root / "scripts" / "dream.py"
    dr.write_text(dr.read_text(encoding="utf-8").replace(
        "def tier_for_conflict(", "def _tier_gone("), encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "tier_for_conflict" in detail


# ── 写权门禁（ADR-0053 D2 红线）──────────────────────────────────────────
def test_missing_write_gate_section_is_red(tmp_path):
    """反例：§十 整段被删——写权口径没了，跨库写没人拦。"""
    root = make_repo(tmp_path)
    pol = root / "roles" / "memory-bank-policy.md"
    txt = pol.read_text(encoding="utf-8")
    head, _, _ = txt.partition("## 十、写权门禁")
    pol.write_text(head, encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "§十" in detail


def test_write_gate_constraint_removed_is_red(tmp_path):
    """反例：§十 里「只写自己的库」被删——口子被改宽，必须报红。"""
    root = make_repo(tmp_path)
    pol = root / "roles" / "memory-bank-policy.md"
    pol.write_text(pol.read_text(encoding="utf-8").replace("只写自己的库", "XX"),
                   encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "只写自己的库" in detail


def test_creation_domain_fifth_layer_not_denied_is_red(tmp_path):
    """反例：§九 不再说「不新增第五层」——有人加层就没人拦。"""
    root = make_repo(tmp_path)
    pol = root / "roles" / "memory-bank-policy.md"
    pol.write_text(pol.read_text(encoding="utf-8").replace("不新增第五层", "XX"),
                   encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "第五层" in detail


def test_one_person_two_banks_is_red(tmp_path):
    """反例：一个人物库被绑给两个人——一人一库破了，串库从这里开始。"""
    root = make_repo(tmp_path)
    mb = root / "roles" / "memory-bindings.json"
    doc = json.loads(mb.read_text(encoding="utf-8"))
    doc["agents"]["agent-ellen"] = {"bank_id": "assistant:kona"}
    mb.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    status, detail = run(root)
    assert status == "fail"
    assert "一人一库" in detail
