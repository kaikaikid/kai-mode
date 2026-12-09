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


def test_corrupt_ledger_degrades_to_empty(ledger, monkeypatch):
    ledger.write_text("这不是一行合法 trail\n", encoding="utf-8")
    assert rolelib.render_trails_block(TODAY) == ""

    def boom(*_a, **_k):
        raise RuntimeError("账本解析炸了")

    monkeypatch.setattr(trails, "load_events", boom)
    assert rolelib.render_trails_block(TODAY) == ""


def test_prompt_still_renders_with_trails(ledger):
    """注入块不许把渲染拼坏：指纹行仍在首行，L1 角色指令仍在。"""
    ledger.write_text("2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09\n",
                      encoding="utf-8")
    out = rolelib.render_v8_prompt(REPO, "kona", with_trails=True)
    assert out.splitlines()[0].startswith("<!-- kai-v8 profile=kona")
    assert "## 本 Profile 的授权面" in out
