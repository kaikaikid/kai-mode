#!/usr/bin/env python3
"""Match recent user messages against on-demand skill rules.

The script is deliberately storage-free: OpenBot's shared tables remain the
source of truth. A routine exports rules, known events and recent user messages
to temporary JSON files, runs this matcher, then writes the returned events and
rule updates through OpenBot's data tools.

It never installs skills, changes configuration, reads secrets, or calls the
network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def parse_timestamp(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def keyword_pattern(keyword: str) -> re.Pattern[str]:
    escaped = re.escape(keyword.strip())
    if re.search(r"[A-Za-z0-9]", keyword):
        return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)
    return re.compile(re.escape(keyword.strip()), re.IGNORECASE)


def rule_keywords(rule: dict[str, Any]) -> list[str]:
    raw = rule.get("keywords")
    if raw is None:
        raw = rule.get("keywords_json", "[]")
    if isinstance(raw, str):
        raw = json.loads(raw)
    return [str(item).strip() for item in raw if str(item).strip()]


def event_key(capability_key: str, source_id: str) -> str:
    digest = hashlib.sha256(f"{capability_key}\0{source_id}".encode("utf-8")).hexdigest()
    return digest[:24]


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value).strip().casefold() in {"1", "true", "yes", "installed"}


def match(messages: list[dict[str, Any]], rules: list[dict[str, Any]], known_events: list[dict[str, Any]], now: datetime) -> dict[str, Any]:
    compiled_rules: list[tuple[dict[str, Any], list[tuple[str, re.Pattern[str]]]]] = []
    for rule in rules:
        keywords = rule_keywords(rule)
        compiled_rules.append((rule, [(word, keyword_pattern(word)) for word in keywords]))

    known: dict[tuple[str, str], datetime] = {}
    for event in known_events:
        capability = str(event.get("capability_key", "")).strip()
        source_id = str(event.get("source_id", "")).strip()
        occurred = event.get("occurred_at")
        if not capability or not source_id or not occurred:
            continue
        try:
            known[(capability, source_id)] = parse_timestamp(str(occurred))
        except ValueError:
            continue

    new_events: list[dict[str, Any]] = []
    seen_new: set[tuple[str, str]] = set()
    for message in messages:
        if str(message.get("role", "user")).strip().casefold() != "user":
            continue
        source_id = str(message.get("source_id", "")).strip()
        occurred_raw = message.get("occurred_at")
        text = str(message.get("text", ""))
        if not source_id or not occurred_raw or not text.strip():
            continue
        try:
            occurred = parse_timestamp(str(occurred_raw))
        except ValueError:
            continue
        folded = text.casefold()
        for rule, patterns in compiled_rules:
            capability = str(rule["capability_key"])
            if as_bool(rule.get("installed", False)):
                continue
            if str(rule.get("status", "watching")).strip().casefold() in {"dismissed", "blocked"}:
                continue
            matched = [word for word, pattern in patterns if pattern.search(folded)]
            if not matched:
                continue
            key = (capability, source_id)
            if key in known or key in seen_new:
                continue
            seen_new.add(key)
            new_events.append(
                {
                    "event_key": event_key(capability, source_id),
                    "capability_key": capability,
                    "source_id": source_id,
                    "source_kind": str(message.get("source_kind", "openbot-history")),
                    "matched_keywords_json": json.dumps(sorted(set(matched), key=str.casefold), ensure_ascii=False),
                    "occurred_at": iso_utc(occurred),
                }
            )

    all_events = dict(known)
    for event in new_events:
        all_events[(event["capability_key"], event["source_id"])] = parse_timestamp(event["occurred_at"])

    rule_updates: list[dict[str, Any]] = []
    recommendations: list[dict[str, Any]] = []
    for rule, _patterns in compiled_rules:
        capability = str(rule["capability_key"])
        if as_bool(rule.get("installed", False)):
            continue
        status = str(rule.get("status", "watching")).strip().casefold()
        if status in {"dismissed", "blocked"}:
            continue
        window_days = max(1, int(rule.get("window_days", 30)))
        cutoff = now - timedelta(days=window_days)
        hits = [
            occurred
            for (event_capability, _source_id), occurred in all_events.items()
            if event_capability == capability and cutoff <= occurred <= now
        ]
        hit_count = len(hits)
        last_hit_at = iso_utc(max(hits)) if hits else None
        threshold = max(1, int(rule.get("threshold_count", 3)))
        last_recommended_raw = rule.get("last_recommended_at")
        last_recommended = None
        if last_recommended_raw:
            try:
                last_recommended = parse_timestamp(str(last_recommended_raw))
            except ValueError:
                last_recommended = None
        cooldown_days = max(0, int(rule.get("cooldown_days", 30)))
        cooldown_elapsed = last_recommended is None or now - last_recommended >= timedelta(days=cooldown_days)
        should_recommend = hit_count >= threshold and cooldown_elapsed
        next_status = "recommended" if should_recommend else status
        next_recommended = iso_utc(now) if should_recommend else (str(last_recommended_raw) if last_recommended_raw else None)
        rule_updates.append(
            {
                "capability_key": capability,
                "hit_count": hit_count,
                "last_hit_at": last_hit_at,
                "status": next_status,
                "last_recommended_at": next_recommended,
                "updated_at": iso_utc(now),
            }
        )
        if should_recommend:
            recommendations.append(
                {
                    "capability_key": capability,
                    "capability_name": rule.get("capability_name", capability),
                    "candidate_skill": rule.get("candidate_skill", ""),
                    "source_url": rule.get("source_url", ""),
                    "target_role": rule.get("target_role", ""),
                    "hit_count": hit_count,
                    "threshold_count": threshold,
                    "window_days": window_days,
                    "notes": rule.get("notes", ""),
                }
            )

    return {
        "generated_at": iso_utc(now),
        "events_to_insert": new_events,
        "rule_updates": rule_updates,
        "recommendations": recommendations,
        "summary": {
            "messages_scanned": sum(1 for item in messages if str(item.get("role", "user")).strip().casefold() == "user"),
            "new_events": len(new_events),
            "rules_updated": len(rule_updates),
            "recommendations": len(recommendations),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--messages", required=True, type=Path)
    parser.add_argument("--rules", required=True, type=Path)
    parser.add_argument("--known-events", required=True, type=Path)
    parser.add_argument("--now", help="Optional ISO timestamp for deterministic tests")
    parser.add_argument("--output", type=Path, help="Write JSON here instead of stdout")
    args = parser.parse_args()

    try:
        now = parse_timestamp(args.now) if args.now else datetime.now(timezone.utc)
        result = match(load_json(args.messages), load_json(args.rules), load_json(args.known_events), now)
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            args.output.write_text(payload, encoding="utf-8")
        else:
            sys.stdout.write(payload)
        return 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"skill-demand-match: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
