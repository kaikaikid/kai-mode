# -*- coding: utf-8 -*-
"""G1/G5 实物门禁：agent 资产、委派链、例外到期、金样例集。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from doctorlib.checks_governance import chk_governance_assets  # noqa: E402


def _agent(**over):
    rec = {
        "id": "agent-test-001", "kind": "agent", "title": "t", "level": "L3",
        "domain": "common", "class": "decision", "status": "active", "version": "1.0.0",
        "owner": "kai-mode", "scope": "project:test", "verification": "doctor",
        "agent": {"agent_id": "a", "identity_source": "x", "project": "test",
                  "read": ["r"], "write": ["w"], "agent_version": "1", "lifecycle": "active"},
        "delegation_chain": ["human:boss", "agent:lead", "task:t1"],
    }
    rec.update(over)
    return rec


def _gold(n=10):
    cats = ["normal"] * 4 + ["permission-denied"] * 3 + ["tool-failure"] * 3
    return json.dumps([{"id": f"GS-{i:02d}", "category": cats[i - 1], "title": "t",
                        "input": "i", "expect": "e"} for i in range(1, n + 1)],
                      ensure_ascii=False)


def _root(tmp_path, rules=None, gold=None, exception=None):
    root = tmp_path / "repo"
    (root / "docs" / "governance" / "registry").mkdir(parents=True)
    (root / "docs" / "governance" / "gold-samples").mkdir(parents=True)
    (root / "docs" / "governance" / "registry" / "rules.json").write_text(
        json.dumps(rules if rules is not None else [_agent()], ensure_ascii=False), encoding="utf-8")
    (root / "docs" / "governance" / "gold-samples" / "cases.json").write_text(
        gold if gold is not None else _gold(), encoding="utf-8")
    if exception is not None:
        path = root / "exceptions" / "kai-mode" / "ui-tokens-001.md"
        path.parent.mkdir(parents=True)
        path.write_text(exception, encoding="utf-8")
    return root


def test_valid_assets_are_green(tmp_path):
    root = _root(tmp_path, exception=(
        "---\nrule: ui-tokens-001\nproject: kai-mode\napproved_by: human:kaikaikid\n"
        "approved: 2026-12-17\nexpires: 2099-01-01\n---\n\n# 例外\n"))
    status, detail = chk_governance_assets(str(root))
    assert status == "ok", detail
    assert "agent 资产 1 条" in detail and "例外 1 条" in detail and "金样例 10 条" in detail


def test_expired_exception_is_red(tmp_path):
    root = _root(tmp_path, exception=(
        "---\nrule: ui-tokens-001\nproject: kai-mode\napproved_by: human:kaikaikid\n"
        "approved: 2026-12-17\nexpires: 2020-01-01\n---\n"))
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "到期" in detail


def test_exception_missing_approver_is_red(tmp_path):
    root = _root(tmp_path, exception=(
        "---\nrule: ui-tokens-001\nproject: kai-mode\nexpires: 2099-01-01\n---\n"))
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "approved_by" in detail


def test_agent_missing_delegation_chain_is_red(tmp_path):
    rec = _agent()
    rec.pop("delegation_chain")
    root = _root(tmp_path, rules=[rec])
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "delegation_chain" in detail


def test_gold_samples_short_is_red(tmp_path):
    root = _root(tmp_path, gold=_gold(9))
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "10 条起步线" in detail


def test_zero_agent_assets_is_red(tmp_path):
    """已接入 G1/G6 的仓不允许资产整体消失：rules.json 在位即须至少一条 kind=agent。"""
    root = _root(tmp_path, rules=[])
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "kind=agent 资产 0 条" in detail


def test_on_duty_agent_without_asset_is_red(tmp_path):
    """projects.json 里的在岗 agent 必须有对应资产登记。"""
    root = _root(tmp_path)
    (root / "docs" / "governance" / "registry" / "projects.json").write_text(
        json.dumps([{"id": "kai-mode", "agents": [
            {"person_role_id": "kona", "role": "kona", "status": "active"}]}],
            ensure_ascii=False), encoding="utf-8")
    status, detail = chk_governance_assets(str(root))
    assert status == "fail" and "在岗 agent 缺资产登记：kona" in detail
