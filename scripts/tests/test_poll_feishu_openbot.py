import importlib.util
import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "poll_feishu_openbot.py"
spec = importlib.util.spec_from_file_location("poll_feishu_openbot", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _msg(mid, when, text="hi", sender_id=None, sender_type="user", msg_type="text", deleted=False):
    return {
        "message_id": mid,
        "create_time": when.strftime("%Y-%m-%d %H:%M"),
        "content": text,
        "msg_type": msg_type,
        "deleted": deleted,
        "sender": {"id": sender_id or mod.OWNER, "sender_type": sender_type},
    }


def test_pick_messages_filters_and_dedupes():
    now = datetime(2026, 12, 17, 12, 0)
    start = now - timedelta(minutes=10)
    data = {"data": {"messages": [
        _msg("m3", now - timedelta(minutes=3)),
        _msg("m1", now - timedelta(minutes=9)),
        _msg("m2_seen", now - timedelta(minutes=5)),
        _msg("m_other", now - timedelta(minutes=4), sender_id="ou_someone_else"),
        _msg("m_bot", now - timedelta(minutes=4), sender_type="app"),
        _msg("m_img", now - timedelta(minutes=4), msg_type="image"),
        _msg("m_old", now - timedelta(hours=2)),
        _msg("m_del", now - timedelta(minutes=2), deleted=True),
    ]}}
    picked = mod.pick_messages(data, start, now, {"m2_seen"})
    assert [mid for _, mid, _ in picked] == ["m1", "m3"]


def test_state_roundtrip_and_routine_target_unchanged(tmp_path, monkeypatch):
    state = tmp_path / "sub" / "state-openbot.json"
    monkeypatch.setattr(mod, "STATE", state)
    assert mod.load_state() == {}
    mod.save_state({"last_time": "2026-12-17 12:00", "seen_ids": ["m1"]})
    assert json.loads(state.read_text(encoding="utf-8"))["seen_ids"] == ["m1"]
    # 收件 routine 原样保留（迁移验收：不静默改收件人）
    assert mod.AGENT_ID == "agent-8eb5fdea-bd45-4ffe-bde1-ac369733b6a7"
    assert mod.ROUTINE_ID == "e87d63d8-5831-472c-9c27-f2e452b87bef"
    assert mod.CHAT_ID == "oc_95b707f4dcda05b38aa060dcfac29dfc"
    assert mod.OWNER == "ou_5b3078632a9bf8ec09847003aa30a07b"
    assert mod.routine_url("http://127.0.0.1:60733").endswith(
        "/v1/agents/agent-8eb5fdea-bd45-4ffe-bde1-ac369733b6a7/routines/e87d63d8-5831-472c-9c27-f2e452b87bef/run")
    assert mod.STATE.name == "state-openbot.json"


def test_chat_id_env_override(monkeypatch):
    import importlib.util as iu
    monkeypatch.setenv("KAI_FEISHU_CHAT_ID", "oc_private_test")
    spec2 = iu.spec_from_file_location("poll_feishu_openbot_env", SCRIPT)
    mod2 = iu.module_from_spec(spec2)
    spec2.loader.exec_module(mod2)
    assert mod2.CHAT_ID == "oc_private_test"
    monkeypatch.delenv("KAI_FEISHU_CHAT_ID")
    spec3 = iu.spec_from_file_location("poll_feishu_openbot_default", SCRIPT)
    mod3 = iu.module_from_spec(spec3)
    spec3.loader.exec_module(mod3)
    assert mod3.CHAT_ID == "oc_95b707f4dcda05b38aa060dcfac29dfc"
