"""handoff-slots 六字段门禁（票 #35 / T4）的 pytest 覆盖。

覆盖点：
1. 六字段齐全 -> 绿；
2. 缺任一字段 -> 红，且提示里点名缺哪个；
3. 首行 `---` 但块里只有导出工具的 AIGC 元信息（空壳块）-> 红（历史漏洞）；
4. 60-board 卡片另一套 schema -> 不套六字段（豁免）；
5. 90-archive 保留原件 -> 不套六字段（豁免）。
"""

from __future__ import annotations

import importlib
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from doctorlib import checks_handoff  # noqa: E402

SLOTS = ("00-inbox", "10-session", "20-plan", "30-research", "40-review", "50-comms", "60-board", "90-archive")
FULL_FM = """---
slot: {slot}
type: {typ}
ticket: -
date: {date}
owner_role: coordinator
persona: coordinator
target_model_tier: careful
---
"""


def _skeleton(tmp_path):
    """八槽齐全 + README + 60-board 状态子目录，满足命名与槽位前置检查。"""
    root = str(tmp_path)
    hd = os.path.join(root, "handoff")
    for s in SLOTS:
        os.makedirs(os.path.join(hd, s), exist_ok=True)
    for st in ("open", "claimed", "done", "archive"):
        os.makedirs(os.path.join(hd, "60-board", st), exist_ok=True)
    with open(os.path.join(hd, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# handoff/\n")
    return root


def _put(root, rel, text):
    path = os.path.join(root, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


def _doc(slot, typ, date, fm=None):
    head = FULL_FM.format(slot=slot, typ=typ, date=date) if fm is None else fm
    return head + "\n# 正文\n"


def test_all_six_fields_green(tmp_path):
    root = _skeleton(tmp_path)
    _put(root, "handoff/20-plan/2026-12/2026-12-05-demo-plan.md", _doc("20-plan", "plan", "2026-12-05"))
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "ok", msg


@pytest.mark.parametrize("field", ["slot", "type", "date", "owner_role", "persona", "target_model_tier"])
def test_missing_any_field_red(tmp_path, field):
    root = _skeleton(tmp_path)
    fm = FULL_FM.format(slot="20-plan", typ="plan", date="2026-12-05").replace(f"{field}: ", f"{field}_x: ")
    if field == "slot":
        fm = fm.replace("slot_x: 20-plan\n", "")   # slot 整行删掉才算缺
    else:
        fm = fm.replace(f"{field}_x: coordinator\n", "").replace(f"{field}_x: careful\n", "")
        fm = fm.replace(f"{field}_x: 2026-12-05\n", "").replace(f"{field}_x: plan\n", "")
    _put(root, "handoff/20-plan/2026-12/2026-12-05-demo-plan.md", _doc("20-plan", "plan", "2026-12-05", fm))
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "fail"
    assert field in msg


def test_empty_shell_block_red(tmp_path):
    """首行 `---` 但块里只有 AIGC 元信息：旧逻辑放行，现在必须判红。"""
    root = _skeleton(tmp_path)
    shell = '---\nAIGC:\n    Label: "1"\n    ContentProducer: 001\n---\n\n# 正文\n'
    _put(root, "handoff/10-session/2026-12/2026-12-05-x-handoff.md", shell)
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "fail"
    assert "缺字段" in msg


def test_comms_needs_tier_too(tmp_path):
    root = _skeleton(tmp_path)
    fm = FULL_FM.format(slot="50-comms", typ="msg", date="2026-12-05").replace("target_model_tier: careful\n", "")
    _put(root, "handoff/50-comms/2026-12/2026-12-05-a-to-b-msg.md", _doc("50-comms", "msg", "2026-12-05", fm))
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "fail"
    assert "target_model_tier" in msg


def test_board_card_schema_exempt(tmp_path):
    """看板卡片用 id/state/role/created_at，不该被六字段口径判红。"""
    root = _skeleton(tmp_path)
    card = (
        "---\nid: 20261205-01\nslot: 60-board\ntype: task\nticket: -\n"
        "title: 示例\nstate: open\nrole: archivist\npersona: archivist\n"
        "created_at: 2026-12-05 01:00\nclaimed_by: -\n---\n\n# 卡片\n"
    )
    _put(root, "handoff/60-board/open/2026-12-05-01-task.md", card)
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "ok", msg


def test_archive_exempt(tmp_path):
    """90-archive 保留原件，不套六字段。"""
    root = _skeleton(tmp_path)
    _put(root, "handoff/90-archive/2026-11/2026-11-19-old-handoff.md", "---\nslot: 90-archive\ntype: handoff\n---\n\n# 旧件\n")
    state, msg = checks_handoff.chk_handoff(root, {})
    assert state == "ok", msg
