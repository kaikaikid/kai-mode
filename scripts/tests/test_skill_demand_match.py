from __future__ import annotations

import importlib.util
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("skill_demand_match", ROOT / "skill_demand_match.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)


def rule(**overrides):
    value = {
        "capability_key": "chinese_multiformat",
        "capability_name": "中文多媒介设计交付",
        "keywords": ["PPT", "幻灯片", "小程序"],
        "candidate_skill": "huashu-design",
        "source_url": "https://example.invalid/skill",
        "target_role": "artist",
        "threshold_count": 3,
        "window_days": 30,
        "cooldown_days": 30,
        "installed": False,
        "status": "watching",
        "last_recommended_at": None,
        "notes": "",
    }
    value.update(overrides)
    return value


def message(source_id, text, days_ago=0, role="user"):
    return {
        "source_id": source_id,
        "occurred_at": (NOW - timedelta(days=days_ago)).isoformat(),
        "text": text,
        "role": role,
        "source_kind": "test",
    }


class SkillDemandMatchTests(unittest.TestCase):
    def test_same_message_counts_once_even_with_repeated_keyword(self):
        result = MODULE.match([message("m1", "PPT PPT 幻灯片")], [rule(threshold_count=1)], [], NOW)
        self.assertEqual(len(result["events_to_insert"]), 1)
        self.assertEqual(result["rule_updates"][0]["hit_count"], 1)
        self.assertEqual(set(json.loads(result["events_to_insert"][0]["matched_keywords_json"])), {"PPT", "幻灯片"})

    def test_assistant_messages_are_ignored(self):
        result = MODULE.match([message("m1", "PPT", role="assistant")], [rule(threshold_count=1)], [], NOW)
        self.assertEqual(result["events_to_insert"], [])
        self.assertEqual(result["recommendations"], [])

    def test_threshold_recommends_once(self):
        messages = [message("m1", "PPT"), message("m2", "小程序"), message("m3", "幻灯片")]
        result = MODULE.match(messages, [rule()], [], NOW)
        self.assertEqual(len(result["recommendations"]), 1)
        self.assertEqual(result["recommendations"][0]["candidate_skill"], "huashu-design")
        self.assertEqual(result["rule_updates"][0]["status"], "recommended")

    def test_cooldown_suppresses_repeat_recommendation(self):
        messages = [message("m1", "PPT"), message("m2", "小程序"), message("m3", "幻灯片")]
        watched = [rule(status="recommended", last_recommended_at=(NOW - timedelta(days=2)).isoformat())]
        result = MODULE.match(messages, watched, [], NOW)
        self.assertEqual(result["recommendations"], [])
        self.assertEqual(result["rule_updates"][0]["status"], "recommended")

    def test_installed_rule_is_skipped(self):
        result = MODULE.match([message("m1", "PPT")], [rule(installed=True, status="installed")], [], NOW)
        self.assertEqual(result["events_to_insert"], [])
        self.assertEqual(result["rule_updates"], [])

    def test_window_excludes_old_events(self):
        old = [{"capability_key": "chinese_multiformat", "source_id": "old", "occurred_at": (NOW - timedelta(days=31)).isoformat()}]
        result = MODULE.match([message("m1", "PPT")], [rule(threshold_count=2)], old, NOW)
        self.assertEqual(result["rule_updates"][0]["hit_count"], 1)
        self.assertEqual(result["recommendations"], [])

    def test_known_event_is_not_inserted_again(self):
        known = [{"capability_key": "chinese_multiformat", "source_id": "m1", "occurred_at": (NOW - timedelta(days=1)).isoformat()}]
        result = MODULE.match([message("m1", "PPT")], [rule(threshold_count=1)], known, NOW)
        self.assertEqual(result["events_to_insert"], [])
        self.assertEqual(result["rule_updates"][0]["hit_count"], 1)

    def test_english_keyword_uses_word_boundary(self):
        ui_rule = rule(capability_key="ui", keywords=["UI"], threshold_count=1)
        self.assertEqual(MODULE.match([message("m1", "build a page")], [ui_rule], [], NOW)["events_to_insert"], [])
        self.assertEqual(len(MODULE.match([message("m2", "UI audit")], [ui_rule], [], NOW)["events_to_insert"]), 1)


if __name__ == "__main__":
    unittest.main()
