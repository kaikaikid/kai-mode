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
# 角色输出覆盖层（S1 回滚档）。开关＝ENABLED 文件存在；关掉不删覆盖层正文，
# 投影立刻退回原样——「关开关即回滚」就落在这两个常量的判断上。
OVERRIDE_DIR_REL = os.path.join("roles", "output-override")
OVERRIDE_ENABLE_REL = os.path.join("roles", "output-override", "ENABLED")
OVERRIDE_MARK = "<!-- kai-output-override"
OVERRIDE_KIND_PREFIX = "<!-- kai-output-override kind="


def build_plan(root: str, agents_root: str | None = None) -> dict:
    """Build the projection plan for a repo root.

    Returns ``{"configured": bool, "reason": str|None,
    "entries": [...], "problems": [...]}`` where each entry is
    ``{"person", "agent", "source", "source_rel", "target}``, ``pending``
    lists draft seats that have a person card but no agent yet, and each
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
                "entries": [], "problems": [], "pending": [], "retired": []}
    try:
        with open(ids_file, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 读不出来：{e}"], "pending": [], "retired": []}
    if not isinstance(data, dict):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 顶层不是对象"], "pending": [], "retired": []}
    if not os.path.isdir(src_dir):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"没有 {SOURCE_DIR_REL}/（映射已配置，源目录丢了）"],
                "pending": [], "retired": []}
    raw = data.get("entries")
    if not isinstance(raw, list):
        return {"configured": True, "reason": None, "entries": [],
                "problems": [f"{PERSON_IDS_REL} 缺 entries 数组"], "pending": [], "retired": []}
    entries, problems, pending, retired = [], [], [], []
    for i, e in enumerate(raw, 1):
        where = f"第{i}条"
        if not isinstance(e, dict):
            problems.append(f"{PERSON_IDS_REL} {where}不是对象：{e!r}")
            continue
        person = (e.get("person_role_id") or "").strip()
        agent = (e.get("openbot_agent_id") or "").strip()
        status = (e.get("status") or "").strip().lower()
        if not person:
            problems.append(f"{PERSON_IDS_REL} {where}缺 person_role_id")
            continue
        if status == "retired":
            # 退役待岗：人已下线，不进投影、不建落点、不判红。
            # 席位空置标 vacant（正本里记着），人回来了再转 active 重新投影。
            retired.append(person)
            continue
        if not agent:
            # status=draft「候选席位」与 status=pending「有卡无 agent（或本机无
            # agent 目录）」都是本来就还没有 OpenBot agent 的人，无落点可写：
            # 不建投影、不判红，但必须进 pending 报数——静默少一个人和漏登一样糟。
            if status in ("draft", "pending"):
                pending.append(person)
                continue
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
    if not entries and not problems and not pending:
        return {"configured": False, "reason": "没有可投影的 agent（entries 为空）",
                "entries": [], "problems": [], "pending": [], "retired": retired}
    return {"configured": True, "reason": None,
            "entries": entries, "problems": problems, "pending": pending,
            "retired": retired}


def sha256_file(path: str) -> str:
    """LF 归一后的 sha256（投影指纹口径，与 rolelib.sha256_normalized 同源）。

    `.gitattributes` 钉 `*.md text eol=lf`，但工作树可能被 Windows 文本工具
    落成 CRLF；对原始字节哈希会让同一 git blob 在 LF/CRLF 两种 checkout 上
    算出两个指纹，干净树上永远 drift、`--apply` 后来回震荡。先把 CRLF/CR
    归一成 LF 再哈希，与仓内 blob 同口径。本函数在仓内仅供 fingerprint
    使用；要原始字节哈希请另走 install_equivalence.sha256_file_raw。
    """
    with open(path, "rb") as f:
        data = f.read()
    normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def fingerprint(person: str, source: str, root: str) -> str:
    rel = os.path.relpath(source, os.path.abspath(root)).replace("\\", "/")
    return f"{FP_PREFIX} person={person} source={rel} sha256={sha256_file(source)} -->"


def read_override(person: str, root: str) -> str:
    """该人物的输出覆盖层正文；没有开关或没有文件就返回空串。

    开关关闭是**默认状态**：覆盖层文件可以一直在仓里躺着，不打开就等于不存在。
    """
    root = os.path.abspath(root)
    if not os.path.isfile(os.path.join(root, OVERRIDE_ENABLE_REL)):
        return ""
    p = os.path.join(root, OVERRIDE_DIR_REL, f"{person}.output.md")
    if not os.path.isfile(p):
        return ""
    try:
        with open(p, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _override_block(person: str, override: str) -> str:
    """把覆盖层正文拼成投影里的一段，标题降一级，并留可追溯标记。

    文件头可声明 ``kind=voice``：只补语气的轻覆盖层，结构仍按全局人读轨，
    注入标题改为「输出口味」且不声明优先于全局；缺省 kind=structure 保持原行为。
    """
    kind = "structure"
    lines = []
    for ln in override.splitlines():
        s = ln.strip()
        if s.startswith(OVERRIDE_KIND_PREFIX) and s.endswith("-->"):
            kind = s[len(OVERRIDE_KIND_PREFIX):-3].strip() or "structure"
            continue
        if ln.startswith("# "):
            continue                      # 覆盖层的一级标题不进投影，用下面这行代替
        lines.append("#" + ln if ln.startswith("## ") else ln)
    if kind == "voice":
        title = "输出口味（角色覆盖层）"
        lead = "> 本节只补语气；结构与体例按全局人读轨，冲突时以全局为准。"
        kind_attr = f" kind={kind}"
    else:
        title = "输出结构（角色覆盖层）"
        lead = "> 本节优先于末尾的全员统一口径；与那行全局指引冲突时按本节执行。"
        kind_attr = ""
    return (f"## {title}\n\n"
            f"{OVERRIDE_MARK} person={person}{kind_attr} source="
            f"{os.path.join(OVERRIDE_DIR_REL, person + '.output.md').replace(os.sep, '/')} -->\n\n"
            f"{lead}\n\n"
            + "\n".join(lines).strip() + "\n\n")


def with_override(person: str, root: str, body: str) -> str:
    """在正文第一个二级标题之前插入覆盖层段；没有覆盖层原样返回。

    插在标题之后、正文之前，是因为原有的「全员统一口径」引语留在文件首部不动：
    覆盖层只加一节、不删一行，正本源与投影的差异一眼可查。
    """
    override = read_override(person, root)
    if not override:
        return body
    block = _override_block(person, override)
    idx = body.find("\n## ")
    if idx < 0:
        return body.rstrip("\n") + "\n\n" + block
    return body[:idx + 1] + block + body[idx + 1:]


def expected_copy(person: str, source: str, root: str) -> str:
    with open(source, encoding="utf-8") as f:
        body = f.read()
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = with_override(person, root, body)
    return fingerprint(person, source, root) + "\n\n" + body
