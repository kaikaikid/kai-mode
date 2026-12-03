#!/usr/bin/env python3
"""Memory bindings integrity validator (R7): one home for binding rules.

Keying: ``person_role_id`` × ``openbot_agent_id`` — person identity comes
from ``adapters/role-person-ids.json`` (the only person key), the bank
binding from ``roles/memory-bindings.json``. ``role_id`` inside bindings
is a profession hat (canon role), never a person key: the old
``class_id=engineer`` vs ``role_id=coordinator`` mixup is exactly what
keying by person+agent removes.

Invariants (exporter fails closed on any of these; doctor reuses them):
- file present, JSON, ``schema == memory-bindings/v1`` (missing file ⇒
  fail, not "empty bindings");
- every confirmed binding's agent exists in the person map (unknown
  person/agent ⇒ fail; retired bindings for people no longer on the
  roster are exempt but must be ``status=retired`` + ``bank_id=null`` +
  a reason);
- bank naming: a confirmed person's bank is ``assistant:<person_role_id>``;
- bank layering: every referenced bank lives in ``banks`` and in exactly
  one layer (cross-layer duplicates ⇒ fail);
- retirement: ``retired`` ⇒ ``bank_id is null``; ``confirmed`` ⇒ bank set;
- unique active binding: one confirmed bank per person, one confirmed
  person per agent (dict keys already force the latter; we check the former).

Deletion test: bypass this module (validate → ``[]``) and the exporter
goes back to silently publishing dangling banks — the red gates in
``scripts/tests/test_memory_bindings.py`` prove the validator is the gate.
"""

from __future__ import annotations

import json
from pathlib import Path

MEMORY_BINDINGS_FILE = "roles/memory-bindings.json"
PERSON_ROLE_IDS_FILE = "adapters/role-person-ids.json"
SCHEMA_MEMORY_BINDINGS = "memory-bindings/v1"
SCHEMA_PERSON_ROLE_IDS = "kai-person-role-ids/1"
POLICY_REF = "roles/memory-bank-policy.md"

# Canon profession ids (mirror of rolelib.ROLE_IDS — kept local so this
# module stays importable without rolelib; validated against rolelib by
# test_memory_bindings).
ROLE_IDS = (
    "primary", "coordinator", "researcher", "architect", "engineer",
    "designer", "writer", "reviewer",
)
SKINS = ("generic", "guild")
STATUSES = ("confirmed", "retired", "pending")


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except FileNotFoundError:
        return None, f"缺绑定正本 {path.as_posix()}"
    except (OSError, ValueError) as e:
        return None, f"{path.as_posix()} 读不出来：{e}"


def load_person_map(root: Path) -> tuple[dict, dict, list]:
    """Returns ``(by_person, by_agent, problems)`` from role-person-ids.json."""
    path = Path(root) / PERSON_ROLE_IDS_FILE
    data, err = _load_json(path)
    if err:
        return {}, {}, [err]
    problems: list[str] = []
    if not isinstance(data, dict) or data.get("schema") != SCHEMA_PERSON_ROLE_IDS:
        return {}, {}, [f"{PERSON_ROLE_IDS_FILE}: schema 应为 {SCHEMA_PERSON_ROLE_IDS}"]
    by_person: dict[str, dict] = {}
    by_agent: dict[str, str] = {}
    entries = data.get("entries")
    if not isinstance(entries, list):
        return {}, {}, [f"{PERSON_ROLE_IDS_FILE}: 缺 entries 数组"]
    for i, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            problems.append(f"{PERSON_ROLE_IDS_FILE} 第{i}条不是对象")
            continue
        person = str((e or {}).get("person_role_id") or "").strip()
        agent = str((e or {}).get("openbot_agent_id") or "").strip()
        if not person:
            problems.append(f"{PERSON_ROLE_IDS_FILE} 第{i}条缺 person_role_id")
            continue
        if person in by_person:
            problems.append(f"{PERSON_ROLE_IDS_FILE}: person_role_id 重复 {person!r}")
        by_person[person] = e
        if agent:
            if agent in by_agent:
                problems.append(f"{PERSON_ROLE_IDS_FILE}: openbot_agent_id 重复 {agent!r}")
            by_agent[agent] = person
    return by_person, by_agent, problems


def load_bindings(root: Path) -> tuple[dict | None, list]:
    """Load memory-bindings.json; missing/invalid ⇒ (None, problems). Fail closed."""
    path = Path(root) / MEMORY_BINDINGS_FILE
    data, err = _load_json(path)
    if err:
        return None, [err]
    if not isinstance(data, dict):
        return None, [f"{MEMORY_BINDINGS_FILE}: 顶层不是对象"]
    if data.get("schema") != SCHEMA_MEMORY_BINDINGS:
        return None, [f"{MEMORY_BINDINGS_FILE}: schema 应为 {SCHEMA_MEMORY_BINDINGS}，"
                       f"实为 {data.get('schema')!r}"]
    return data, []


def validate(root) -> list[str]:
    """Full binding integrity; empty list = pass. Never raises on bad data."""
    root = Path(root)
    problems: list[str] = []
    by_person, by_agent, map_problems = load_person_map(root)
    problems.extend(map_problems)
    doc, doc_problems = load_bindings(root)
    problems.extend(doc_problems)
    if doc is None:
        return problems

    banks = doc.get("banks")
    if not isinstance(banks, dict):
        problems.append(f"{MEMORY_BINDINGS_FILE}: 缺 banks 对象")
        banks = {}
    layers = doc.get("layers")
    if not isinstance(layers, dict):
        problems.append(f"{MEMORY_BINDINGS_FILE}: 缺 layers 对象")
        layers = {}

    # Bank ↔ layer membership: every bank in exactly one layer.
    bank_layer: dict[str, str] = {}
    for layer_name, layer in layers.items():
        ids = (layer or {}).get("bank_ids") if isinstance(layer, dict) else None
        if not isinstance(ids, list):
            problems.append(f"{MEMORY_BINDINGS_FILE}: layers.{layer_name} 缺 bank_ids 数组")
            continue
        for b in ids:
            if not isinstance(b, str):
                problems.append(f"{MEMORY_BINDINGS_FILE}: layers.{layer_name}.bank_ids 含非字符串 {b!r}")
                continue
            if b in bank_layer:
                problems.append(f"{MEMORY_BINDINGS_FILE}: bank {b!r} 跨层重复 "
                                f"（{bank_layer[b]} 与 {layer_name}）")
            else:
                bank_layer[b] = layer_name
    for b in banks:
        if b not in bank_layer:
            problems.append(f"{MEMORY_BINDINGS_FILE}: bank {b!r} 不在任何 layer 里")
    for b in bank_layer:
        if b not in banks:
            problems.append(f"{MEMORY_BINDINGS_FILE}: layers 引用了 banks 里没有的库 {b!r}")

    shared = doc.get("shared_read")
    if not isinstance(shared, list):
        problems.append(f"{MEMORY_BINDINGS_FILE}: 缺 shared_read 数组")
    else:
        for b in shared:
            if not isinstance(b, str):
                problems.append(f"{MEMORY_BINDINGS_FILE}: shared_read 含非字符串 {b!r}")
                continue
            if b not in banks:
                problems.append(f"{MEMORY_BINDINGS_FILE}: shared_read 引用了未知库 {b!r}")

    agents = doc.get("agents")
    if not isinstance(agents, dict):
        return problems + [f"{MEMORY_BINDINGS_FILE}: 缺 agents 对象"]

    active_by_person: dict[str, str] = {}
    for agent_id, b in sorted(agents.items()):
        where = f"{MEMORY_BINDINGS_FILE}.agents[{agent_id}]"
        if not isinstance(b, dict):
            problems.append(f"{where}: 不是对象")
            continue
        status = b.get("status")
        if status not in STATUSES:
            problems.append(f"{where}: status 非法 {status!r}（应为 {STATUSES}）")
            continue
        bank_id = b.get("bank_id")
        role_id = b.get("role_id")
        if role_id is not None and role_id not in ROLE_IDS:
            problems.append(f"{where}: role_id {role_id!r} 不是 canon 职业（人物身份以 person_role_id 为键）")
        skin = b.get("role_skin")
        if skin is not None and skin not in SKINS:
            problems.append(f"{where}: role_skin 非法 {skin!r}")
        person = by_agent.get(agent_id)
        if status == "retired":
            if bank_id is not None:
                problems.append(f"{where}: 已退役 bank_id 应为 null，实为 {bank_id!r}")
            if not str(b.get("reason") or "").strip():
                problems.append(f"{where}: 已退役缺 reason（冻结保留原因须登记）")
            continue
        # confirmed / pending below: person must exist on the roster.
        if person is None:
            problems.append(f"{where}: 未知人物（openbot_agent_id 不在 {PERSON_ROLE_IDS_FILE} 里）")
            continue
        if status == "pending":
            if bank_id is not None:
                problems.append(f"{where}: 待确认 bank_id 应为 null，实为 {bank_id!r}")
            continue
        # confirmed: bank set, correctly named, person-layered, unique.
        if not isinstance(bank_id, str) or not bank_id:
            problems.append(f"{where}: 已确认缺 bank_id")
            continue
        want = f"assistant:{person}"
        if bank_id != want:
            problems.append(f"{where}: bank_id 应为 {want!r}（assistant:<person_role_id>），实为 {bank_id!r}")
        if bank_id not in banks:
            problems.append(f"{where}: bank {bank_id!r} 不在 banks 里")
        elif bank_layer.get(bank_id, "person") != "person":
            problems.append(f"{where}: bank {bank_id!r} 不在 person 层（在 {bank_layer.get(bank_id)!r} 层）")
        if person in active_by_person:
            problems.append(f"{where}: 人物 {person!r} 已有活跃绑定 {active_by_person[person]!r}（一人一库）")
        else:
            active_by_person[person] = agent_id
    return problems


def validated_bindings(root) -> dict:
    """Load + validate; raises SystemExit naming the first problems. Fail closed."""
    doc, _ = load_bindings(Path(root))
    problems = validate(root)
    if problems:
        tail = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        raise SystemExit(f"{MEMORY_BINDINGS_FILE} 绑定校验失败："
                         + "；".join(problems[:6]) + tail)
    assert doc is not None
    return doc
