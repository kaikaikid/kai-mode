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
- every binding's agent exists in the person map (unknown person/agent ⇒
  fail; retired bindings for people no longer on the roster are exempt but must
  have ``bank_id=null`` + a reason);
- bank naming: an active person's bank is ``assistant:<person_role_id>``;
- bank layering: every referenced bank lives in ``banks`` and in exactly
  one layer (cross-layer duplicates ⇒ fail);
- retirement: retired people (per ``role-person-ids.json``) ⇒ ``bank_id is
  null``; active people ⇒ bank set;
- unique active binding: one bank per active person, one person per agent
  (dict keys already force the latter; we check the former).

Status lives in exactly one place: ``adapters/role-person-ids.json``
(ADR-0053 D3).  This module reads it and never asks the binding table
whether somebody is active — two copies of status is how the two tables
started disagreeing in the first place.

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

# 旧记忆层键只读兼容一版（ADR-0054 D2）：v1 绑定表曾用 "guild"，新正本用
# "team"。读取时把旧键折算成新键；写入方只写 team，下一版删除别名。
LAYER_ALIASES = {"guild": "team"}

# 状态五态（唯一家在 adapters/role-person-ids.json，ADR-0053 D3）。
# active=在岗有库；placeholder=有卡有 agent 无库；pending=有卡无 agent；
# draft=候选席位；retired=退役待岗，库冻结保留不删。
PERSON_STATUSES = ("active", "placeholder", "pending", "draft", "retired")

# Canon profession ids (mirror of rolelib.ROLE_IDS — kept local so this
# module stays importable without rolelib; validated against rolelib by
# test_memory_bindings).
ROLE_IDS = (
    "primary", "coordinator", "researcher", "architect", "engineer",
    "designer", "writer", "reviewer",
)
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
        status = str((e or {}).get("status") or "").strip()
        if not person:
            problems.append(f"{PERSON_ROLE_IDS_FILE} 第{i}条缺 person_role_id")
            continue
        if status not in PERSON_STATUSES:
            problems.append(f"{PERSON_ROLE_IDS_FILE} 第{i}条（{person}）status 非法 "
                            f"{status!r}（应为 {PERSON_STATUSES}）")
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
        canonical = LAYER_ALIASES.get(layer_name, layer_name)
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
                                f"（{bank_layer[b]} 与 {canonical}）")
            else:
                bank_layer[b] = canonical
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
        # 状态只有一份，在正本（ADR-0053 D3）。绑定表若还自带 status，
        # 就是第二个可写家——两表各说各话的老毛病就是这么来的。
        if "status" in b:
            problems.append(f"{where}: 不该有 status 字段（状态唯一家在 "
                            f"{PERSON_ROLE_IDS_FILE}）")
        bank_id = b.get("bank_id")
        role_id = b.get("role_id")
        if role_id is not None and role_id not in ROLE_IDS:
            problems.append(f"{where}: role_id {role_id!r} 不是 canon 职业（人物身份以 person_role_id 为键）")
        person = by_agent.get(agent_id)
        if person is None:
            problems.append(f"{where}: 未知人物（openbot_agent_id 不在 {PERSON_ROLE_IDS_FILE} 里）")
            continue
        status = str((by_person.get(person) or {}).get("status") or "")
        if status == "retired":
            if bank_id is not None:
                problems.append(f"{where}: 已退役 bank_id 应为 null，实为 {bank_id!r}")
            if not str(b.get("reason") or "").strip():
                problems.append(f"{where}: 已退役缺 reason（冻结保留原因须登记）")
            continue
        if status in ("pending", "draft", "placeholder"):
            # 未到「在岗有库」这一步：库不绑，绑了就是臆造。
            if bank_id is not None:
                problems.append(f"{where}: 状态 {status!r} 下 bank_id 应为 null，实为 {bank_id!r}")
            continue
        # active: bank set, correctly named, person-layered, unique.
        if not isinstance(bank_id, str) or not bank_id:
            problems.append(f"{where}: 在岗（active）缺 bank_id")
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

    # 反向对账：正本说「在岗」的人，绑定表必须真有库；正本说「无库/退役」
    # 的人，绑定表不许留着库。只查一个方向会漏掉「人退了但库还挂着」。
    for person, entry in sorted(by_person.items()):
        status = str((entry or {}).get("status") or "")
        agent = str((entry or {}).get("openbot_agent_id") or "").strip()
        has_binding = agent and agent in agents
        bound_bank = (agents.get(agent) or {}).get("bank_id") if has_binding else None
        if status == "active":
            if not agent:
                problems.append(f"{PERSON_ROLE_IDS_FILE}（{person}）：在岗却没有 openbot_agent_id")
            elif not has_binding:
                problems.append(f"{MEMORY_BINDINGS_FILE}: 在岗人物 {person!r} 没有绑定条目"
                                f"（agent {agent}）")
            elif not bound_bank:
                problems.append(f"{MEMORY_BINDINGS_FILE}.agents[{agent}]：在岗人物 {person!r} "
                                f"没有 bank_id")
        else:
            if has_binding and bound_bank:
                problems.append(f"{MEMORY_BINDINGS_FILE}.agents[{agent}]：人物 {person!r} "
                                f"状态为 {status!r}，不该绑库 {bound_bank!r}")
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
