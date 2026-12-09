# -*- coding: utf-8 -*-
"""第 5 层：账本注入渲染层。

守三件事：
1. 默认不注入（渲染产物与注入无关时逐字不变，不白付 token）；
2. 有否决/前置条件时才出块，且只出这两块（COOLDOWN / ACTIVE 不进上下文）；
3. 账本缺失或损坏时注入退化成空串，不许把渲染搞崩。
"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
REPO_ENGINE_MEM = SCRIPTS.parent / "engine" / "memory"

for _p in (SCRIPTS, REPO_ENGINE_MEM):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import memory_paths  # noqa: E402
import rolelib  # noqa: E402
import trails  # noqa: E402

REPO = SCRIPTS.parent
TODAY = datetime.date(2026, 12, 9)


@pytest.fixture()
def ledger(tmp_path, monkeypatch):
    """把默认落点钉到 tmp：仓内账本空目录 + 指定的中央库。"""
    repo = tmp_path / "repo"
    central = tmp_path / "data" / "memory" / "trails.log"
    central.parent.mkdir(parents=True)
    monkeypatch.delenv("KAI_AGENT_DATA_ROOT", raising=False)
    monkeypatch.setattr(trails, "REPO_ROOT", repo)
    monkeypatch.setattr(memory_paths, "trails_log", lambda: central)
    return central


def test_no_ledger_injects_nothing(ledger):
    assert rolelib.render_trails_block(TODAY) == ""


@pytest.fixture()
def repo_ledger(ledger, tmp_path):
    """仓内账本真身（第 4 层的仓内读端）。以前 fixture 只建了空目录，这一层等于零覆盖。"""
    p = tmp_path / "repo" / "state" / "trails" / "trails.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def test_repo_side_ledger_is_read(repo_ledger):
    """只写仓内账本、中央库为空时，注入层也必须看得到否决。"""
    repo_ledger.write_text("2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n",
                           encoding="utf-8")
    block = rolelib.render_trails_block(TODAY)
    assert "[INHIBITED — DO NOT ROUTE]" in block and "svc-z" in block


def test_agent_data_root_branch_is_read(repo_ledger, tmp_path, monkeypatch):
    """KAI_AGENT_DATA_ROOT 分支（测试与多项目口径）必须真的被读到。"""
    root = tmp_path / "agentdata"
    (root / "memory").mkdir(parents=True)
    (root / "memory" / "trails.log").write_text(
        "2026-12-09 | x | svc-r | dead signoff:kaige 2026-12-09\n", encoding="utf-8")
    monkeypatch.setenv("KAI_AGENT_DATA_ROOT", str(root))
    block = rolelib.render_trails_block(TODAY)
    assert "[INHIBITED — DO NOT ROUTE]" in block and "svc-r" in block


def test_same_row_in_repo_and_central_injected_once(repo_ledger, ledger):
    """同一行仓内与中央库各一份：faded 不许因双倍计分被翻成 inhibited 注入。

    实测未去重时 100 天前的一条 `-`（score -0.129, faded）会变 -0.257 并被判 inhibited，
    于是凭空多出一条「不许路由」——这条测试守的就是这个翻转。
    """
    row = "2026-09-01 | - | svc-o | quota burned\n"
    repo_ledger.write_text(row, encoding="utf-8")
    assert rolelib.render_trails_block(TODAY) == ""      # 单份：faded，不注入
    ledger.write_text(row, encoding="utf-8")
    assert rolelib.render_trails_block(TODAY) == ""      # 两处各一份：仍是 faded


def test_veto_and_precondition_only(ledger):
    ledger.write_text(
        "2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n"
        "2026-12-09 | ~ | svc-q | until 2026-12-20 req:config-ready\n",
        encoding="utf-8")
    block = rolelib.render_trails_block(TODAY)
    assert "[INHIBITED — DO NOT ROUTE]" in block
    assert "svc-z" in block
    assert "[PRECONDITION GATE — VERIFY BEFORE ROUTING]" in block
    assert "config-ready" in block


def test_active_and_cooldown_not_injected(ledger):
    """能做的和该歇的都不进上下文：一个白付 token，一个已被硬门覆盖。"""
    ledger.write_text(
        "2026-12-09 | + | svc-ok | works\n"
        "2026-12-09 | ~ | svc-cd | until 2026-12-30\n",
        encoding="utf-8")
    assert rolelib.render_trails_block(TODAY) == ""


def test_switch_off_by_default(ledger):
    ledger.write_text("2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n",
                      encoding="utf-8")
    off = rolelib.render_v8_prompt(REPO, "kona")
    on = rolelib.render_v8_prompt(REPO, "kona", with_trails=True)
    assert "INHIBITED" not in off
    assert "INHIBITED" in on
    assert len(on) > len(off)


def test_corrupt_ledger_degrades_to_empty(ledger, monkeypatch, caplog):
    """坏账本降级为「不注入」，但必须留告警；编程错误不许被吞。

    2026-12-09 P1-1：原来三处 `except Exception:` 连 NameError / TypeError 一起吃掉，
    注入块看起来只是「没有否决」，实际是代码炸了。现在只接业务故障，并且落一条
    warning；RuntimeError 这类非预期异常必须冒到调用方。
    """
    ledger.write_text("这不是一行合法 trail\n", encoding="utf-8")
    assert rolelib.render_trails_block(TODAY) == ""

    def unreadable(*_a, **_k):
        raise trails.TrailReadError("账本读不出来")

    monkeypatch.setattr(trails, "load_events", unreadable)
    with caplog.at_level("WARNING"):
        assert rolelib.render_trails_block(TODAY) == ""
    assert any("账本读取/求值失败" in r.getMessage() for r in caplog.records), caplog.text

    def boom(*_a, **_k):
        raise RuntimeError("账本解析炸了")

    monkeypatch.setattr(trails, "load_events", boom)
    with pytest.raises(RuntimeError):
        rolelib.render_trails_block(TODAY)


def test_long_note_is_capped_inside_block(ledger, caplog):
    """存量长 note 不许原样搬进上下文：注入侧截到 80 并告警，单条不进 300。"""
    ledger.write_text(
        "2026-12-09 | x | svc-zz | " + "很长的理由" * 40 + " signoff:kaige\n",
        encoding="utf-8")
    with caplog.at_level("WARNING"):
        on = rolelib.render_v8_prompt(REPO, "kona", with_trails=True)
    assert "INHIBITED" in on
    note_line = [ln for ln in on.splitlines() if "｜最近：" in ln][0]
    shown = note_line.split("｜最近：", 1)[1]
    assert len(shown) <= rolelib.TRAILS_NOTE_INJECT_MAX + 1
    assert any("注入截断 note" in r.getMessage() for r in caplog.records), caplog.text


def test_prompt_still_renders_with_trails(ledger):
    """注入块不许把渲染拼坏：指纹行仍在首行，L1 角色指令仍在。"""
    ledger.write_text("2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n",
                      encoding="utf-8")
    out = rolelib.render_v8_prompt(REPO, "kona", with_trails=True)
    assert out.splitlines()[0].startswith("<!-- kai-v8 profile=kona")
    assert "## 本 Profile 的授权面" in out
