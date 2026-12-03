#!/usr/bin/env python3
"""OpenBot projection plan (R6): one shared plan for CLI and doctor.

Deep module: ``scripts/render-openbot.py`` (projector) and
``scripts/doctorlib/checks_roles.py`` (``openbot-projection`` gate) both
consume ``build_plan`` — neither re-derives the mapping. The plan tells
two states apart that used to be one silent filter:

- ``not-configured``: no mapping file / no projectable entries at all →
  CLI exits 2 with a pointer, doctor skips. There is nothing to verify,
  so green-by-absence is honest here.
- ``configured-but-missing-source``: an entry names a person/agent whose
  source file is absent (or the entry itself lacks person/agent ids) →
  a ``problems`` item. CLI exits nonzero, doctor fails. Deleting one
  source file must turn the gate red, never shrink the verified set.

Keying: ``person_role_id`` (repo source file
``adapters/openbot/agents/<person>.md``) × ``openbot_agent_id``
(destination ``<agents-root>/<agent>/AGENTS.md``).

Deletion test: remove this module and both callers must fail loudly
(``ImportError``). If either keeps "working" by re-implementing the
filter, the two interpretations will drift again — that is the bug.
"""

from __future__ import annotations

import hashlib
import json
import os

PERSON_IDS_REL = os.path.join("adapters", "role-person-ids.json")
SOURCE_DIR_REL = os.path.join("adapters", "openbot", "agents")
FP_PREFIX = "<!-- kai-openbot"


def build_plan(root: str, agents_root: str | None = None) -> dict:
    """Build the projection plan for a repo root.

    Returns ``{"configured": bool, "reason": str|None,
    "entries": [...], "problems": [...]}`` where each entry is
    ``{"person", "agent", "source", "source_rel", "target}`` and each
    problem is a human-readable string that already names the missing
    piece (CLI and doctor print it verbatim so both gates say the same).
    ``agents_root`` is accepted for forward compatibility and recorded
    on each entry's ``target``; destination existence is the callers'
    business, not the plan's.
    """
    root = os.path.abspath(root)
    ids_file = os.path.join(root, *PERSON_IDS_REL.split("/"))
    src_dir = os.path.join(root, *SOURCE_DIR_REL.split("/"))
    if not os.path.isfile(ids_file):
        return {"configured": False,
                "reason": f"没有 {PERSON_IDS_REL}（OpenBot 投影未接入）",
                "entries": [], "problems": []}
    try:
        with open(ids_file, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 读不出来：{e}"]}
    if not isinstance(data, dict):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 顶层不是对象"]}
    if not os.path.isdir(src_dir):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"没有 {SOURCE_DIR_REL}/（映射已配置，源目录丢了）"]}
    raw = data.get("entries")
    if not isinstance(raw, list):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 缺 entries 数组"]}
    entries, problems = [], []
    for i, e in enumerate(raw, 1):
        where = f"第{i}条"
        if not isinstance(e, dict):
            problems.append(f"{PERSON_IDS_REL} {where}不是对象：{e!r}")
            continue
        person = (e.get("person_role_id") or "").strip()
        agent = (e.get("openbot_agent_id") or "").strip()
        if not person:
            problems.append(f"{PERSON_IDS_REL} {where}缺 person_role_id")
            continue
        if not agent:
            problems.append(f"{person}：缺 openbot_agent_id（映射登了人，落点不知道写哪）")
            continue
        src = os.path.join(src_dir, f"{person}.md")
        if not os.path.isfile(src):
            rel = os.path.relpath(src, root).replace("\\", "/")
            problems.append(f"{person}：缺正本源文件 {rel}（映射已配置，源丢了）")
            continue
        target = (os.path.join(agents_root, agent, "AGENTS.md")
                  if agents_root else os.path.join("<agents-root>", agent, "AGENTS.md"))
        entries.append({"person": person, "agent": agent,
                        "source": src,
                        "source_rel": os.path.relpath(src, root).replace("\\", "/"),
                        "target": target})
    if not entries and not problems:
        return {"configured": False, "reason": "没有可投影的 agent（entries 为空）",
                "entries": [], "problems": []}
    return {"configured": True, "reason": None,
            "entries": entries, "problems": problems}


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(person: str, source: str, root: str) -> str:
    rel = os.path.relpath(source, os.path.abspath(root)).replace("\\", "/")
    return f"{FP_PREFIX} person={person} source={rel} sha256={sha256_file(source)} -->"


def expected_copy(person: str, source: str, root: str) -> str:
    with open(source, encoding="utf-8") as f:
        body = f.read()
    return fingerprint(person, source, root) + "\n\n" + body
