"""角色正本与皮肤的读取、渲染、指纹与校验。

裁决：docs/adr/0033-guild-role-layer.md D1/D4/D6/D8。
目录契约：roles/README.md。宿主字段投影：adapters/role-hosts.json（唯一家 adapters/）。

被 scripts/render-roles.py（CLI）与 scripts/doctor.py（role-canon 门）共同消费，
避免同一套判据写两份。不依赖 PyYAML：正本 frontmatter 只有标量键值。
"""

from __future__ import annotations

import datetime
import hashlib
import json
import re
from pathlib import Path

ROLE_IDS = (
    "primary", "coordinator", "researcher", "architect", "engineer",
    "designer", "writer", "reviewer",
)
CANON_BLOCKS = ("mission", "boundaries", "workflow", "output_contract")
META_KEYS = ("role_id", "canon_version", "kind", "access_need", "model_tier", "effort")
SKIN_KEYS = ("name", "identity", "personality")
SKINS = ("generic", "guild")
INPUT_CONTRACT_REL = "roles/input-contract.md"
OUTPUT_CONTRACT_REL = "roles/output-contract.md"
ENVELOPE_HEADER_REL = "roles/envelope-header.md"
SUMMARY_CONVENTION_REL = "roles/summary-convention.md"
SUMMARY_SLOTS_REL = "roles/summary-slots.json"
# 角色级覆盖层：正本一字不改，渲染时叠加。目录或开关不在＝未启用，行为与改造前逐字相同。
OUTPUT_OVERRIDE_DIR_REL = "roles/output-override"
OVERRIDE_ENABLE_REL = "roles/output-override/ENABLED"
OVERRIDE_KINDS = ("input", "envelope", "output", "summary")
# 覆盖层只许裁结构条文（首行结论、四段段名、三槽总结），这几条安全与红线句子必须逐字保留。
OVERRIDE_MUST_KEEP = (
    "证据槽必填",
    "不因≤5 截断",
    "不带敏感数据",
    "机读回执不写人读总结",
)
PERSON_ROLE_IDS_REL = "adapters/role-person-ids.json"
PERSON_ROLE_ID_SCHEMA = "kai-person-role-ids/1"
SUMMARY_SLOT_KEYS = ("title", "done", "open", "ask", "none", "tone_cap")
SUMMARY_SLOT_SOURCE_KEYS = ("done", "open", "ask")
ACCESS = ("read_only", "writable")
KINDS = ("primary", "core", "specialist")
# 角色 → kind 的固定映射（ADR-0036 D1）：kind 只扩枚举，不新增 frontmatter 键。
# 主 AI 人格有且只有 primary 一份——人格不再借用任何职能 id；
# 七个职能一律 specialist，走按需 profile／无人格契约投影，可按产品形态增减。
KIND_BY_ROLE = {
    "primary": "primary",
    "coordinator": "specialist",
    "engineer": "specialist",
    "reviewer": "specialist",
    "researcher": "specialist",
    "architect": "specialist",
    "designer": "specialist",
    "writer": "specialist",
}
# 主 AI 人格：默认对话激活的就是它，不渲染成可派发的子代理定义。
# 人格与职能解耦——主对话人格是谁由皮肤层（skins 的 primary 段）决定，正本不带人物名。
PRIMARY_ID = "primary"
CORE_IDS = tuple(r for r in ROLE_IDS if KIND_BY_ROLE[r] == "core")
SPECIALIST_IDS = tuple(r for r in ROLE_IDS if KIND_BY_ROLE[r] == "specialist")
# 兼容别名：可派发 = 核心 + 专家（不含主 AI 人格）；旧调用点仍可用。
DISPATCHABLE_IDS = tuple(r for r in ROLE_IDS if r != PRIMARY_ID)

# ── 产品形态分轨（bot / 非 bot）────────────────────────────────────────────
# 同一套正本，两种装法。区别只在「人格几份」与「职位层装不装」，正本一个字都不改。
#   bot    ：多个 agent 各有独立记忆库（role-registry 的 memory.agents），彼此要认得出
#            对话对象，因此每个人格都要具名 → 用具名皮肤，职位（职业层）在这一侧生效。
#   非 bot ：只装一个主对话人格 + 若干职能子代理，职能子代理只做契约内的事、
#            不面向用户说话 → 用通用职业名皮肤，职业层不装，子代理默认不穿人格皮。
TARGETS = ("bot", "nonbot")
TARGET_SKIN = {"bot": "guild", "nonbot": "generic"}
# 非 bot 类：可派发角色默认走 `render_contract_only`（无人格契约投影）。
TARGET_CONTRACT_ONLY = {"bot": False, "nonbot": True}
# 职能 id → 装机侧子代理模板名（唯一正本：skills/set-kai-mode/agents/）。
# 非 bot 类只装这张表里有映射的职能；None = 该职能不进非 bot 类产品（缺模板，不硬凑）。
# 注：agents/ 下另有 Explore / Plan / general-purpose 三份是「覆盖宿主内置代理」，
# 属宿主层，不占职能命名；adjudicator 的裁决权在本框架里归 primary 的拍板权表 + 审查职能。
HOST_AGENT_BY_ROLE = {
    "researcher": "researcher",
    "engineer": "implementer",
    "reviewer": "reviewer",
    "architect": "Plan",
    "coordinator": None,
    "designer": None,
    "writer": None,
}
COVER_BUILTIN_AGENTS = ("Explore", "Plan", "general-purpose")
TIERS = ("fast", "standard", "strong", "inherit")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
HOSTS = ("qoder", "claude", "codex", "opencode", "copilot", "cursor")

# 角色正本必须宿主中立：这些词只许住 adapters/（ADR-0009 同口径，扫描面扩到 roles/）。
HOST_TOKENS = (
    ".qoder/", ".claude/", ".cursor/", ".github/agents", "disallowedTools",
    "maxTurns", "permissionMode", "codex exec", "opencode run", "mcp__",
)

# dispatch preset（ADR-0036 D4 / 计划 §7.5）：框架默认 + 项目覆盖，任务图只写名字。
PRESET_SCHEMA = "kai-dispatch-preset/2"
PRESETS_REL = "roles/presets"
PROJECT_PRESETS_REL = ".ai/presets"
PRESET_MODES = ("one-session", "separate-sessions", "subagents")
PRESET_TIERS = ("light", "medium", "careful", "heavy", "fable")
# ADR-0049 D3：/2 只加 6 键（holder / posture / permissions / target / equipment /
# expires_at），原 11 键语义一个字不改。升 schema 与三份 preset 改字段必须同批，
# 否则 chk_dispatch_preset 立刻红。
PRESET_TOP_KEYS = ("schema", "name", "description", "mode", "roles", "lead",
                   "tier", "budget", "isolation", "memory", "output",
                   "holder", "posture", "permissions", "target", "equipment",
                   "expires_at")
PRESET_BUDGET_KEYS = ("max_tokens", "max_minutes")
PRESET_ISOLATION_KEYS = ("worktree", "review")
PRESET_MEMORY_KEYS = ("read", "write")
PRESET_OUTPUT_KEYS = ("label_by_role", "final_owner")
PRESET_REVIEW_VALUES = ("separate", "none")
# ── ADR-0049 D2 词表先行：要进 preset schema 的取值，先落成可枚举常量 ─────────
# posture：任务姿态，与 mode（会话拓扑）正交，两者不互相翻译。
PRESET_POSTURES = ("build", "review", "rescue", "explore")
# permissions：动作面四档（读 / 写 / 执行 / 网络）。与 canon 的 access_need（能否
# 写文件）粒度不同，不得互相翻译（D7）；与技能 allowed-tools 取交集时只许加严。
PRESET_PERMISSIONS = ("read", "write", "exec", "network")
# target.kind：执行面只有两种合法形态，各自带固定必填键。
PRESET_TARGET_KINDS = ("project", "owner_home")
PRESET_TARGET_PROJECT_KEYS = ("project_id", "canonical_repo", "workspace", "runtime_root")
PRESET_TARGET_HOME_KEYS = ("project_id", "runtime_root")
# equipment：只写逻辑名与安装档位；正本里出现路径即判红（D5）。
PRESET_EQUIPMENT_KEYS = ("skills", "mcps", "profiles")
PRESET_EQUIPMENT_PROFILES = ("core", "full")
# expires_at：ISO8601，签发窗口上限 30 天（D3；先按 30 天观察两周再定）。
PRESET_EXPIRES_MAX_DAYS = 30
# resolve_preset 注入的回执私有键（回执溯源用）。校验时按白名单扣掉，
# 否则「解析结果再喂回 validate」会把自家注的键判成未知字段（ADR-0049 D4）。
PRESET_PRIVATE_KEYS = ("_source", "_path")
# 可发现预算（ADR-0036 D2）：主 AI 角色表 + 职能子代理描述与触发词；无 tokenizer 时按 字符/4 估算。
DISCOVERABLE_TOKEN_LIMIT = 15000

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
BLOCK_RE = re.compile(r"^## ([a-z_]+)\s*$", re.M)


class RoleError(Exception):
    """正本/皮肤/投影表不合契约。"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_normalized(data: bytes) -> str:
    """指纹用：先归一 LF 再哈希，不写回文件。

    `.gitattributes` 钉 `*.md text eol=lf`，但工作树可能被 Windows 文本工具落成 CRLF；
    raw 字节哈希会让同一 git blob 在不同机器产出两个指纹（#14）。归一后与 blob 同口径。
    """
    return sha256_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))


def canon_dir(root: Path) -> Path:
    return Path(root) / "roles" / "canon"


def skin_path(root: Path, skin: str) -> Path:
    return Path(root) / "roles" / "skins" / f"{skin}.json"


def hosts_path(root: Path) -> Path:
    return Path(root) / "adapters" / "role-hosts.json"


def parse_frontmatter(text: str) -> tuple[dict[str, str], list[str], str]:
    """返回 (键值, 键顺序, 正文)。只认标量；形状不对就抛。"""
    m = FM_RE.match(text)
    if not m:
        raise RoleError("缺 frontmatter（--- 开闭）")
    meta: dict[str, str] = {}
    order: list[str] = []
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            raise RoleError(f"frontmatter 行不是 key: value → {line!r}")
        key, val = line.split(":", 1)
        key, val = key.strip(), val.strip()
        if key in meta:
            raise RoleError(f"frontmatter 键重复：{key}")
        meta[key] = val
        order.append(key)
    return meta, order, text[m.end():]


def split_blocks(body: str) -> tuple[list[str], str]:
    """返回 (块名顺序, 去掉首个块标题前的空白后的正文)。块正文逐字保留。"""
    names = BLOCK_RE.findall(body)
    return names, body


def load_canon(root: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    d = canon_dir(root)
    if not d.is_dir():
        raise RoleError(f"缺角色正本目录：roles/canon")
    for p in sorted(d.glob("*.md")):
        raw = p.read_bytes()
        text = raw.decode("utf-8")
        meta, order, body = parse_frontmatter(text)
        blocks, body = split_blocks(body)
        out[p.stem] = {
            "path": p, "raw": raw, "text": text, "meta": meta, "order": order,
            "body": body, "blocks": blocks, "sha256": sha256_normalized(raw),
        }
    return out


def load_skin(root: Path, skin: str) -> dict:
    p = skin_path(root, skin)
    if not p.is_file():
        raise RoleError(f"缺皮肤：roles/skins/{skin}.json")
    data = json.loads(p.read_text(encoding="utf-8"))
    if data.get("skin") != skin:
        raise RoleError(f"皮肤内 skin 字段与文件名不符：{data.get('skin')!r} != {skin!r}")
    return data


def load_hosts(root: Path) -> dict:
    p = hosts_path(root)
    if not p.is_file():
        raise RoleError("缺宿主投影表：adapters/role-hosts.json")
    return json.loads(p.read_text(encoding="utf-8"))


def person_role_ids_path(root: Path) -> Path:
    return Path(root) / PERSON_ROLE_IDS_REL


def load_person_role_ids(root: Path) -> dict[str, dict]:
    """人物卡 ID 映射层（ADR-0038 二阶段）：读 adapters/role-person-ids.json。

    返回 {person_role_id: entry}。文件不存在时返回空 dict；损坏/不合规时抛错。
    本层只登记 person_role_id ↔ class_id ↔ 兼容 role_id，不写固定席位数。
    """
    p = person_role_ids_path(root)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RoleError(f"人物卡映射层不是合法 JSON：{e}") from e
    if data.get("schema") != PERSON_ROLE_ID_SCHEMA:
        raise RoleError(f"人物卡映射层 schema 不符：{data.get('schema')!r}"
                        f"（应为 {PERSON_ROLE_ID_SCHEMA!r}）")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise RoleError("人物卡映射层缺 entries 数组")
    out: dict[str, dict] = {}
    for i, e in enumerate(entries, 1):
        rid = str((e or {}).get("person_role_id") or "").strip()
        if not rid:
            raise RoleError(f"人物卡映射层第 {i} 条缺 person_role_id")
        if rid in out:
            raise RoleError(f"人物卡映射层 person_role_id 重复：{rid!r}")
        compat = (e or {}).get("compatibility_role_id")
        if compat is not None and compat not in ROLE_IDS:
            raise RoleError(f"人物卡映射层 {rid!r} 的 compatibility_role_id 不在旧 ROLE_IDS：{compat!r}")
        out[rid] = e
    return out


def resolve_role_id(root: Path, role_id: str) -> str:
    """把新人物卡 ID 解析到现行渲染键；旧 role_id 原样通过。

    本函数只做别名解析，不改正本主键。`kona → coordinator` 这类显式兼容才允许；
    没有兼容键的人物卡（如 `ellen_joe`）会得到明确缺件，不猜默认。
    """
    if role_id in ROLE_IDS:
        return role_id
    people = load_person_role_ids(root)
    e = people.get(role_id)
    if e is None:
        raise RoleError(f"没有这个角色：{role_id!r}")
    compat = e.get("compatibility_role_id")
    if compat not in ROLE_IDS:
        raise RoleError(
            f"{role_id!r} 缺 compatibility_role_id（ADR-0038 二阶段未迁移主键前，"
            f"无法用该人物卡直接渲染）"
        )
    return compat


# ── dispatch preset：加载 / 解析 / 校验（框架默认 → 项目覆盖 → 缺件）──────────
def preset_sources(root: Path, project: Path | None = None) -> dict[str, tuple[Path, str]]:
    """返回 {preset 名: (文件, 来源)}；项目同名覆盖框架，但两份文件都留着做校验。"""
    root = Path(root)
    out: dict[str, tuple[Path, str]] = {}
    fdir = root / PRESETS_REL
    if fdir.is_dir():
        for p in sorted(fdir.glob("*.json")):
            out[p.stem] = (p, "framework")
    if project is not None:
        pdir = Path(project) / PROJECT_PRESETS_REL
        if pdir.is_dir():
            for p in sorted(pdir.glob("*.json")):
                out[p.stem] = (p, "project")
    return out


def _kebab(name: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name or ""))


def _iso_date(value: object):
    """ISO8601 日期 / 时刻 → date；解析不了返回 None（不宽松猜补）。"""
    text = str(value or "").strip()
    if not text:
        return None
    for cand in (text, text[:10]):
        try:
            return datetime.date.fromisoformat(cand)
        except ValueError:
            continue
    try:
        return datetime.datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def validate_preset(data: dict, expected_name: str,
                    root: Path | None = None) -> list[str]:
    """单份 preset 的形状与规则；返回问题列表（空＝通过）。严格模式：未知字段拒绝。

    ``root`` 给了才核 ``holder`` 能否命中 ``adapters/role-person-ids.json`` 正本键
    （ADR-0049 D3「不许音译」）；不给则只核形状，供纯数据单测直调。
    """
    bad: list[str] = []
    if not isinstance(data, dict):
        return ["不是 JSON 对象"]

    unknown = sorted(set(data) - set(PRESET_TOP_KEYS) - set(PRESET_PRIVATE_KEYS))
    if unknown:
        bad.append(f"未知字段：{', '.join(unknown)}")
    missing = [k for k in PRESET_TOP_KEYS if k not in data]
    if missing:
        bad.append(f"缺字段：{', '.join(missing)}")
    if data.get("schema") != PRESET_SCHEMA:
        bad.append(f"schema 必须是 {PRESET_SCHEMA!r}：{data.get('schema')!r}")

    name = str(data.get("name") or "")
    if not _kebab(name):
        bad.append(f"name 必须是 kebab-case：{name!r}")
    elif name != expected_name:
        bad.append(f"name 与文件名不符：{name!r} != {expected_name!r}")
    if not str(data.get("description") or "").strip():
        bad.append("description 不能为空")
    if data.get("mode") not in PRESET_MODES:
        bad.append(f"mode 非法：{data.get('mode')!r}（{' / '.join(PRESET_MODES)}）")

    roles = data.get("roles")
    if not isinstance(roles, list) or not roles:
        bad.append("roles 必须是非空数组")
        roles = []
    else:
        all_str = all(isinstance(r, str) for r in roles)
        if not all_str or any(r not in ROLE_IDS for r in roles):
            bad.append(f"roles 含未知 role_id：{roles}")
        if all_str and len(set(roles)) != len(roles):
            bad.append(f"roles 有重复：{roles}")
        forbidden = sorted({r for r in roles if r in ("coordinator",)})
        if forbidden:
            bad.append(f"roles 不能含 coordinator：{', '.join(forbidden)}")
        if "reviewer" in roles and roles != ["reviewer"]:
            bad.append("reviewer 只能单独成 preset（review=none），不能与施工角色组合")

    lead = data.get("lead")
    if lead not in roles:
        bad.append(f"lead 必须 ∈ roles：{lead!r}")

    if data.get("tier") not in PRESET_TIERS:
        bad.append(f"tier 非法：{data.get('tier')!r}（{' / '.join(PRESET_TIERS)}）")

    budget = data.get("budget")
    if not isinstance(budget, dict):
        bad.append("budget 必须是对象")
    else:
        extra = sorted(set(budget) - set(PRESET_BUDGET_KEYS))
        if extra:
            bad.append(f"budget 未知字段：{', '.join(extra)}")
        for k in PRESET_BUDGET_KEYS:
            v = budget.get(k)
            if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
                bad.append(f"budget.{k} 必须是正整数：{v!r}")

    isolation = data.get("isolation")
    review = None
    if not isinstance(isolation, dict):
        bad.append("isolation 必须是对象")
    else:
        extra = sorted(set(isolation) - set(PRESET_ISOLATION_KEYS))
        if extra:
            bad.append(f"isolation 未知字段：{', '.join(extra)}")
        if not isinstance(isolation.get("worktree"), bool):
            bad.append("isolation.worktree 必须是布尔值")
        review = isolation.get("review")
        if review not in PRESET_REVIEW_VALUES:
            bad.append(f"isolation.review 只能是 separate 或 none：{review!r}")
    if roles == ["reviewer"] and review != "none":
        bad.append("reviewer 单独 preset 必须 isolation.review = none（没有施工可审）")

    memory = data.get("memory")
    if not isinstance(memory, dict):
        bad.append("memory 必须是对象")
    else:
        extra = sorted(set(memory) - set(PRESET_MEMORY_KEYS))
        if extra:
            bad.append(f"memory 未知字段：{', '.join(extra)}")
        reads = memory.get("read")
        if not isinstance(reads, list) or not reads or any(not isinstance(x, str) or not x for x in reads):
            bad.append("memory.read 必须是非空字符串数组")
        if memory.get("write") != "propose":
            bad.append(f"memory.write 固定为 propose（只有 shaman 能 commit）：{memory.get('write')!r}")

    output = data.get("output")
    if not isinstance(output, dict):
        bad.append("output 必须是对象")
    else:
        extra = sorted(set(output) - set(PRESET_OUTPUT_KEYS))
        if extra:
            bad.append(f"output 未知字段：{', '.join(extra)}")
        if not isinstance(output.get("label_by_role"), bool):
            bad.append("output.label_by_role 必须是布尔值")
        if output.get("final_owner") not in roles:
            bad.append(f"output.final_owner 必须 ∈ roles：{output.get('final_owner')!r}")

    # ── ADR-0049 D3：/2 新增 6 键，逐键按 D2 词表校验 ─────────────────────────
    holder = data.get("holder")
    if not isinstance(holder, str) or not holder.strip():
        bad.append(f"holder 必须是非空字符串：{holder!r}")
    elif root is not None:
        try:
            people = load_person_role_ids(Path(root))
        except RoleError as e:
            bad.append(f"holder 无处可核：{e}")
        else:
            # 映射层缺失（{}）＝本仓没接人物层（项目仓 / 渲染沙箱），无从可核，不判红；
            # 一旦有映射层，holder 就必须是其中的正本键，不许音译（ADR-0049 D3）。
            if people and holder not in people:
                bad.append(f"holder 必须是 {PERSON_ROLE_IDS_REL} 里的正本键：{holder!r}")

    posture = data.get("posture")
    if posture not in PRESET_POSTURES:
        bad.append(f"posture 非法：{posture!r}（{' / '.join(PRESET_POSTURES)}）")

    perms = data.get("permissions")
    if not isinstance(perms, list) or not perms:
        bad.append("permissions 必须是非空数组")
        perms = []
    else:
        unknown_p = sorted({p for p in perms
                           if not isinstance(p, str) or p not in PRESET_PERMISSIONS})
        if unknown_p:
            bad.append(f"permissions 含未知动作面：{unknown_p}"
                       f"（{' / '.join(PRESET_PERMISSIONS)}）")
        if len(set(map(str, perms))) != len(perms):
            bad.append(f"permissions 有重复：{perms}")

    target = data.get("target")
    if not isinstance(target, dict):
        bad.append("target 必须是对象")
    else:
        kind = target.get("kind")
        if kind not in PRESET_TARGET_KINDS:
            bad.append(f"target.kind 非法：{kind!r}（{' / '.join(PRESET_TARGET_KINDS)}）")
        else:
            need = (PRESET_TARGET_PROJECT_KEYS if kind == "project"
                    else PRESET_TARGET_HOME_KEYS)
            extra_t = sorted(set(target) - set(need) - {"kind"})
            if extra_t:
                bad.append(f"target 未知字段：{', '.join(extra_t)}")
            miss_t = [k for k in need if not str(target.get(k) or "").strip()]
            if miss_t:
                bad.append(f"target 缺字段：{', '.join(miss_t)}")
            if kind == "owner_home":
                isolation = data.get("isolation")
                if isinstance(isolation, dict) and isolation.get("worktree") is not False:
                    bad.append("target.kind=owner_home 要求 isolation.worktree=false")
                cap = PRESET_PERMISSIONS.index("exec")
                over = sorted({p for p in perms
                               if isinstance(p, str) and p in PRESET_PERMISSIONS
                               and PRESET_PERMISSIONS.index(p) > cap})
                if over:
                    bad.append(f"target.kind=owner_home 风险上限为 exec，不允许：{over}")

    equipment = data.get("equipment")
    if not isinstance(equipment, dict):
        bad.append("equipment 必须是对象")
    else:
        extra_e = sorted(set(equipment) - set(PRESET_EQUIPMENT_KEYS))
        if extra_e:
            bad.append(f"equipment 未知字段：{', '.join(extra_e)}")
        for key in ("skills", "mcps"):
            vals = equipment.get(key, [])
            if not isinstance(vals, list):
                bad.append(f"equipment.{key} 必须是数组")
                continue
            if any(not isinstance(v, str) or not v.strip() for v in vals):
                bad.append(f"equipment.{key} 只接受非空字符串（逻辑名）")
                continue
            paved = sorted({v for v in vals if "/" in v or "\\" in v})
            if paved:
                bad.append(f"equipment.{key} 只写逻辑名，不许写路径：{paved}")
        if "profiles" in equipment and equipment["profiles"] not in PRESET_EQUIPMENT_PROFILES:
            bad.append(f"equipment.profiles 非法：{equipment['profiles']!r}"
                       f"（{' / '.join(PRESET_EQUIPMENT_PROFILES)}）")
        # D5 装备准入：逻辑名必须在 manifests/plugins.lock.json 里登记过。
        if root is not None and isinstance(equipment.get("skills"), list):
            known = preset_equipment_names(root)
            if known:
                ghost = sorted(n for n in equipment["skills"] if n not in known)
                if ghost:
                    bad.append(f"equipment.skills 未在锁里登记（先登记再派活）：{', '.join(ghost)}")

    expires = data.get("expires_at")
    exp = _iso_date(expires)
    if exp is None:
        bad.append(f"expires_at 必须是 ISO8601 日期或时刻：{expires!r}")
    else:
        span = (exp - datetime.date.today()).days
        if span > PRESET_EXPIRES_MAX_DAYS:
            bad.append(f"expires_at 超上限：距今天 {span} 天 > {PRESET_EXPIRES_MAX_DAYS} 天")

    return [f"{expected_name}: {b}" for b in bad]


def preset_equipment_names(root: Path) -> set[str]:
    """锁文件里登记过的装备逻辑名（各插件技能全集）。ADR-0049 D5：装备准入靠锁。

    锁文件缺失或读不出时返回空集——缺锁本身归 ``plugin-manifest`` 检查管，
    这里不越权判红，免得一处缺件炸出两处红。
    """
    path = root / "manifests" / "plugins.lock.json"
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    names: set[str] = set()
    plugins = lock.get("plugins") if isinstance(lock, dict) else None
    if isinstance(plugins, dict):
        for info in plugins.values():
            if isinstance(info, dict) and isinstance(info.get("skills"), dict):
                names.update(info["skills"].keys())
    return names


def preset_warnings(data: dict) -> list[str]:
    """单份 preset 的语义软告警（只提示、不判红）：ADR-0049 D10.5。

    ``posture=review`` 是「只判不修」的姿态，此时再要 ``write`` 权限自相矛盾：
    要么姿态写错，要么权限给多。schema 判不出对错，所以不进 fail，只进回执尾巴。
    """
    out: list[str] = []
    if not isinstance(data, dict):
        return out
    perms = data.get("permissions") or []
    if data.get("posture") == "review" and "write" in perms:
        out.append("posture=review 却带 write 权限（只判不修落不了地：改 posture 或去掉 write）")
    return out


def preset_semantic_warnings(root: Path, project: Path | None = None) -> list[str]:
    """所有可见 preset 的软告警汇总（读不出来的跳过，形状问题交给 preset_problems）。"""
    out: list[str] = []
    for name, (path, origin) in sorted(preset_sources(root, project).items()):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.extend(f"{name}（{origin}）：{w}" for w in preset_warnings(data))
    return out


def preset_card(root: Path, name: str, project: Path | None = None) -> dict:
    """派活回执：把 preset 解析成「谁上／什么姿态／能干什么／带什么装备」。

    ADR-0049 D4：preset 必须有消费方，否则 /2 只是自娱的 schema。消费方拿到的就是
    这张卡；缺件或不合法一律抛 RoleError 停下（fail-closed，不猜默认 preset）。
    """
    data = resolve_preset(root, name, project)
    return {
        "preset": data["name"],
        "source": data["_source"],
        "path": data["_path"],
        "holder": data["holder"],
        "posture": data["posture"],
        "permissions": list(data["permissions"]),
        "target": dict(data["target"]),
        "equipment": dict(data["equipment"]),
        "expires_at": data["expires_at"],
        "roles": list(data["roles"]),
        "lead": data["lead"],
        "mode": data["mode"],
        "tier": data["tier"],
        "budget": dict(data["budget"]),
        "memory": dict(data["memory"]),
        "warnings": preset_warnings(data),
    }


def preset_problems(root: Path, project: Path | None = None) -> list[str]:
    """所有可见 preset 逐份校验；框架目录存在但为空也算问题（默认组合不能凭空消失）。"""
    root = Path(root)
    bad: list[str] = []
    fdir = root / PRESETS_REL
    pdir = (Path(project) / PROJECT_PRESETS_REL) if project is not None else None
    if not fdir.is_dir() and not (pdir and pdir.is_dir()):
        return []
    if fdir.is_dir() and not sorted(fdir.glob("*.json")):
        bad.append(f"{PRESETS_REL}: 框架默认 preset 目录是空的")
    seen: set[Path] = set()
    for d in (fdir, pdir):
        if d is None or not d.is_dir():
            continue
        for p in sorted(d.glob("*.json")):
            if p in seen:
                continue
            seen.add(p)
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                bad.append(f"{p.name}: 不是合法 JSON：{e}")
                continue
            bad.extend(validate_preset(data, p.stem, root))
    return bad


def resolve_preset(root: Path, name: str, project: Path | None = None) -> dict:
    """按「项目 .ai/presets → 框架 roles/presets → 缺件」解析；未知 preset 报缺件，不猜默认。"""
    sources = preset_sources(root, project)
    if name not in sources:
        where = [str(Path(root) / PRESETS_REL)]
        if project is not None:
            where.insert(0, str(Path(project) / PROJECT_PRESETS_REL))
        raise RoleError(f"缺件：dispatch preset {name!r} 不在 {' 或 '.join(where)}")
    path, origin = sources[name]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise RoleError(f"dispatch preset 读不出来：{path}（{e}）")
    bad = validate_preset(data, name, root)
    if bad:
        raise RoleError(f"dispatch preset 不合契约（{origin}）：" + "；".join(bad))
    out = dict(data)
    out["_source"] = origin
    out["_path"] = path.as_posix()
    return out


# ── 投影分层：主 AI 不进 agent 目录；核心进 dest_dir；专家进 profiles_dir ─────
def _rel_norm(value: object) -> str:
    return str(value or "").replace("\\", "/").strip("/")


def _same_or_under(child: str, parent: str) -> bool:
    c, p = _rel_norm(child), _rel_norm(parent)
    return bool(c and p) and (c == p or c.startswith(p + "/"))


def projection_problems(root: Path) -> list[str]:
    """宿主投影表必须能分出三层落点（ADR-0036 D3）：dest_dir / profiles_dir / primary。"""
    root = Path(root)
    try:
        hosts = (load_hosts(root).get("hosts") or {})
    except (RoleError, OSError, ValueError) as e:
        return [str(e)]
    bad: list[str] = []
    for host, cfg in sorted(hosts.items()):
        rel = f"adapters/role-hosts.json:{host}"
        dest = _rel_norm(cfg.get("dest_dir"))
        prof = _rel_norm(cfg.get("profiles_dir"))
        if not prof:
            bad.append(f"{rel} 缺 profiles_dir（历史兼容落点，双轨后装机不再写入）")
        prim = cfg.get("primary")
        if not isinstance(prim, dict):
            bad.append(f"{rel} 缺 primary（主 AI 人格的会话级落点）")
            continue
        pdir = _rel_norm(prim.get("dir"))
        pfile = str(prim.get("file") or "").strip()
        if prim.get("mode") != "session-prompt":
            bad.append(f"{rel} primary.mode 必须是 session-prompt")
        if not str(prim.get("landing") or "").strip():
            bad.append(f"{rel} primary.landing 不能为空")
        if not pdir or not pfile:
            bad.append(f"{rel} primary 缺 dir/file")
        if cfg.get("agent_file"):
            # 有 agent 定义文件层的宿主：核心与专家都必须离开 agent 目录，主 AI 也不许进去。
            if prof and (prof == dest or _same_or_under(prof, dest)):
                bad.append(f"{rel} profiles_dir 落在 agent 目录里：{prof}")
            if pdir and (pdir == dest or _same_or_under(pdir, dest)):
                bad.append(f"{rel} primary.dir 落在 agent 目录里：{pdir}")
        if prof and pdir and (pdir == prof or _same_or_under(pdir, prof)):
            bad.append(f"{rel} primary.dir 不能落在 profiles_dir 里：{pdir}")
    return bad


def discoverable_estimate(root: Path, skin: str = "guild") -> dict:
    """可发现预算：主 AI 角色表 + 职能子代理描述与触发词（无数据时用描述代估）。

    没有 tokenizer，按字符数 / 4 估算并标 estimate=True；超限裁描述，不裁契约。
    """
    root = Path(root)
    canon = load_canon(root)
    sk = load_skin(root, skin)
    entries = sk.get("roles") or {}
    parts: dict[str, int] = {}
    primary = render_primary(root, skin)
    table = primary.split("## 可调出的角色", 1)[-1] if "## 可调出的角色" in primary else ""
    parts["primary_table"] = len(table)
    # v2.4 起核心档取消，七份职能全走 specialist_triggers；键名保留给读端
    parts["core_descriptions"] = 0
    parts["specialist_triggers"] = sum(
        len(description_for((entries.get(r) or {}).get("name", ""), canon[r]["body"]))
        for r in SPECIALIST_IDS
    )
    chars = sum(parts.values())
    return {
        "skill": skin, "chars": chars, "tokens_est": (chars + 3) // 4,
        "limit": DISCOVERABLE_TOKEN_LIMIT, "estimate": True, "parts": parts,
        "over": (chars + 3) // 4 > DISCOVERABLE_TOKEN_LIMIT,
    }


def entry_sha256(entry: dict) -> str:
    """皮肤条目的指纹：只取三个契约键，按固定顺序序列化，空白与键序不影响结果。"""
    payload = {k: entry.get(k, "") for k in SKIN_KEYS}
    return sha256_bytes(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))


def yaml_scalar(value: str) -> str:
    """需要时加引号，避免 ': ' / 保留字符开头把 YAML 拆碎。"""
    if value == "":
        return '""'
    risky = (": " in value or " #" in value or value[0] in "@`&*!|>%{}[],\"'"
             or value != value.strip() or "\n" in value)
    if risky:
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return value


def yaml_list(values: list[str], style: str) -> str:
    if style == "comma":
        return ", ".join(values)
    return "[" + ", ".join(values) + "]"


def _mission_first_sentence(body: str) -> str:
    """取 mission 首段的首句。按行解析，不靠正则锚点（re.M 的 $ 会在行尾提前收口）。"""
    lines = body.splitlines()
    start = None
    for i, line in enumerate(lines):
        if line.strip() == "## mission":
            start = i
            break
    if start is None:
        return ""
    para: list[str] = []
    for line in lines[start + 1:]:
        if not line.strip():
            if para:
                break
            continue
        para.append(line.strip())
    text = ""
    for piece in para:
        if text and text[-1] not in "、，。；：":
            text += " "
        text += piece
    return re.split(r"(?<=。)", text)[0].strip()


def description_for(name: str, body: str) -> str:
    """宿主用 description 选代理：名字 ＋ mission 首段首句，整句优先，不截半句。"""
    first = _mission_first_sentence(body)
    desc = f"{name}：{first}" if first else name
    if len(desc) <= 120:
        return desc
    cut = desc.rfind("。", 0, 120)
    return desc[: cut + 1] if cut >= 40 else desc[:116] + "…"


def fingerprint(meta: dict, canon_sha: str, skin: str, skin_version: str,
                skin_sha: str) -> str:
    return ("<!-- kai-role "
            f"role_id={meta['role_id']} canon_version={meta['canon_version']} "
            f"canon_sha256={canon_sha} skin={skin} skin_version={skin_version} "
            f"skin_sha256={skin_sha} -->")


def role_frontmatter(host_cfg: dict, canon: dict, entry: dict) -> str:
    """只生成宿主 frontmatter；正文一律由 render_prompt 现拼——两条路同一个组装点。

    没有定义文件层的宿主返回空串，正文单独当提示词文件用。
    """
    meta = canon["meta"]
    body = canon["body"].lstrip("\n")
    name = entry["name"]
    access = meta["access_need"]
    lines: list[str] = []

    if not host_cfg.get("agent_file"):
        return ""
    fields = host_cfg.get("fields") or {}
    fm: list[str] = ["---"]
    if "name" in fields:
        fm.append(f"{fields['name']}: {yaml_scalar(name)}")
    if "description" in fields:
        fm.append(f"{fields['description']}: {yaml_scalar(description_for(name, body))}")
    tools_key = "readonly_tools" if access == "read_only" else "writable_tools"
    tools = host_cfg.get(tools_key) or []
    if "tools" in fields and tools:
        fm.append(f"{fields['tools']}: {yaml_list(tools, host_cfg.get('tools_style', 'array'))}")
    dis_key = "readonly_disallowed" if access == "read_only" else "writable_disallowed"
    # 主 AI 人格是派活的那一方：不许把 Agent 从它手里拿走，否则「由康娜自己调出来」就废了。
    dis = [] if meta.get("kind") == "primary" else (host_cfg.get(dis_key) or [])
    if "disallowed_tools" in fields and dis:
        fm.append(f"{fields['disallowed_tools']}: {yaml_list(dis, host_cfg.get('tools_style', 'array'))}")
    if "model" in fields:
        tiers = host_cfg.get("model_tiers") or {}
        model = tiers.get(meta["model_tier"], "inherit")
        # 宿主没确证认 inherit 就不写该字段，让它用自己的默认（不发明值）。
        if model != "inherit" or host_cfg.get("model_inherit"):
            fm.append(f"{fields['model']}: {yaml_scalar(model)}")
    if "effort" in fields:
        emap = host_cfg.get("effort_map") or {}
        eff = emap.get(meta["effort"], meta["effort"])
        if eff in (host_cfg.get("effort_values") or []):
            fm.append(f"{fields['effort']}: {eff}")
    turns = (host_cfg.get("max_turns") or {}).get(access)
    if "max_turns" in fields and turns:
        fm.append(f"{fields['max_turns']}: {turns}")
    for key, val in ((host_cfg.get("extra_by_access") or {}).get(access) or {}).items():
        fm.append(f"{key}: {json.dumps(val, ensure_ascii=False)}")
    fm.append("---")
    lines.extend(fm)
    return "\n".join(lines) + "\n"


def load_input_contract(root: Path) -> str:
    """输入契约唯一家：roles/input-contract.md。渲染器逐字前置，不复述第二遍。"""
    p = Path(root) / INPUT_CONTRACT_REL
    if not p.is_file():
        raise RoleError(f"缺输入契约：{INPUT_CONTRACT_REL}")
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        raise RoleError(f"输入契约是空的：{INPUT_CONTRACT_REL}")
    return text


def load_summary_convention(root: Path) -> str:
    """总结体例的唯一家：roles/summary-convention.md。渲染器逐字前置，各角色不复述。"""
    p = Path(root) / SUMMARY_CONVENTION_REL
    if not p.is_file():
        raise RoleError(f"缺总结体例：{SUMMARY_CONVENTION_REL}")
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        raise RoleError(f"总结体例是空的：{SUMMARY_CONVENTION_REL}")
    return text


def load_envelope_spec(root: Path) -> str:
    """信封规格唯一家：roles/envelope-header.md。渲染器逐字前置，各角色不复述。"""
    p = Path(root) / ENVELOPE_HEADER_REL
    if not p.is_file():
        raise RoleError(f"缺信封规格：{ENVELOPE_HEADER_REL}")
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        raise RoleError(f"信封规格是空的：{ENVELOPE_HEADER_REL}")
    return text


def load_output_contract(root: Path) -> str:
    """输出契约唯一家：roles/output-contract.md。渲染器逐字前置，各角色不复述。"""
    p = Path(root) / OUTPUT_CONTRACT_REL
    if not p.is_file():
        raise RoleError(f"缺输出契约：{OUTPUT_CONTRACT_REL}")
    text = p.read_text(encoding="utf-8").strip()
    if not text:
        raise RoleError(f"输出契约是空的：{OUTPUT_CONTRACT_REL}")
    return text


def load_summary_slots(root: Path) -> dict:
    """八角色总结措辞的唯一家：roles/summary-slots.json（数据面，与体例分开住）。"""
    p = Path(root) / SUMMARY_SLOTS_REL
    if not p.is_file():
        raise RoleError(f"缺总结措辞表：{SUMMARY_SLOTS_REL}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RoleError(f"总结措辞表不是合法 JSON：{e}")
    roles = data.get("roles") or {}
    if set(roles) != set(ROLE_IDS):
        raise RoleError(f"总结措辞表角色集不符：多 {sorted(set(roles) - set(ROLE_IDS))}，"
                        f"缺 {sorted(set(ROLE_IDS) - set(roles))}")
    for rid in ROLE_IDS:
        e = roles.get(rid) or {}
        vals = []
        for k in SUMMARY_SLOT_KEYS:
            v = str(e.get(k) or "").strip()
            if not v:
                raise RoleError(f"{SUMMARY_SLOTS_REL}: {rid} 缺 {k}")
            vals.append(v)
        if len(set(vals)) != len(vals):
            raise RoleError(f"{SUMMARY_SLOTS_REL}: {rid} 的措辞有重复（槽位必须互不相同）")
        src = e.get("slot_sources") or {}
        for k in SUMMARY_SLOT_SOURCE_KEYS:
            if not str(src.get(k) or "").strip():
                raise RoleError(f"{SUMMARY_SLOTS_REL}: {rid} 缺 slot_sources.{k}"
                                f"（每个槽位该装什么要绑到本角色自己的机器面字段）")
    titles = [str((roles.get(rid) or {}).get("title") or "").strip() for rid in ROLE_IDS]
    if len(set(titles)) != len(titles):
        raise RoleError(f"{SUMMARY_SLOTS_REL}: 八角色的 title 有重复"
                        f"（标记词按 personality 定制，须能认出是八个人）")
    return data


def override_enabled(root: Path) -> bool:
    """覆盖层总开关：`roles/output-override/ENABLED` 存在即开。默认关闭。

    关掉不需要改代码重新部署——删掉这一个文件就回到改造前状态（S1 回滚）。
    """
    return (Path(root) / OVERRIDE_ENABLE_REL).is_file()


def override_path(root: Path, role_id: str, kind: str) -> Path:
    """覆盖层文件位：`roles/output-override/<role_id>.<kind>.md`。"""
    if kind not in OVERRIDE_KINDS:
        raise RoleError(f"未知覆盖层类型：{kind}（只认 {OVERRIDE_KINDS}）")
    return Path(root) / OUTPUT_OVERRIDE_DIR_REL / f"{role_id}.{kind}.md"


def override_ids(root: Path) -> tuple[str, ...]:
    """覆盖层可以按职业模板写，也可以按人物写。

    按职业写＝该职业的渲染产物一起生效；按人物写（`ellen_joe`/`reinhardt` 这类
    直接由 OpenBot 承载、没有兼容 role_id 的人）＝只对该 agent 生效。人物 id 从
    映射层现读，新增成员自动可写覆盖层，不用回来改这里。
    """
    return tuple(ROLE_IDS) + tuple(load_person_role_ids(root))


def load_override(root: Path, role_id: str, kind: str) -> str:
    """读角色覆盖层正文；没有就返回空串（覆盖层是可选层，不抛错）。"""
    p = override_path(root, role_id, kind)
    if not p.is_file():
        return ""
    return p.read_text(encoding="utf-8").strip()


def effective_block(root: Path, role_id: str, kind: str) -> str:
    """有效块＝合成基准：开关开着且有该块覆盖层时用覆盖层正文，否则用正本。

    正本文件一字不改；覆盖层目录、开关或该角色覆盖层任缺一项，返回值与正本逐字
    相同，门的行为与改造前完全一致——这就是「回滚天然成立」的实现落点。
    """
    base = {
        "input": load_input_contract,
        "envelope": load_envelope_spec,
        "output": load_output_contract,
        "summary": load_summary_convention,
    }[kind](root)
    if not override_enabled(root):
        return base
    ov = load_override(root, role_id, kind)
    return ov or base


def check_override_text(role_id: str, kind: str, text: str) -> list[str]:
    """覆盖层反向检查：可以裁结构条文，但不许裁安全与红线句子。

    不比字数、不比风格，只比「这几句还在不在」。删了直接红。
    """
    errs: list[str] = []
    label = f"{OUTPUT_OVERRIDE_DIR_REL}/{role_id}.{kind}.md"
    body = (text or "").strip()
    if not body:
        return [f"{label} 是空的（要么写内容，要么删掉文件）"]
    for sentence in OVERRIDE_MUST_KEEP:
        if sentence not in body:
            errs.append(f"{label} 删了安全句「{sentence}」（覆盖层只许裁结构，不许裁红线）")
    return errs


def summary_slot_block(root: Path, role_id: str, emoji: str = "",
                       situational: dict | None = None) -> str:
    """本角色的总结措辞：从唯一家现读，渲染时随体例一并前置。

    `emoji` 是本角色自己的表情（来自皮肤的 summary_emoji）——必须渲进去，
    不能留占位符：角色看不到自己该写哪个表情。
    `situational` 是可选的情境表情映射（皮肤 summary_emoji_situational，
    表情→情境说明，键序即枚举顺序，首枚＝默认）。给了就多渲一行「情况换灯」，
    让角色知道什么时候该换标题表情；没给不渲，措辞块保持原样。
    """
    data = load_summary_slots(root)
    e = (data.get("roles") or {})[role_id]
    src = e.get("slot_sources") or {}
    head = f"{emoji} " if emoji else ""
    lines = [
        "## 我的总结措辞",
        "",
        f"- 标题：`## {head}{e['title']}`",
        f"- 第一行（本次结论）：`{e['done']}：` —— 取自：{src.get('done', '')}",
        f"- 第二行（未完成项）：`{e['open']}：` —— 取自：{src.get('open', '')}",
        f"- 第三行（待用户决定）：`{e['ask']}：` —— 取自：{src.get('ask', '')}",
        f"- 没有要用户决定的事时：`{e['ask']}：{e['none']}`",
    ]
    if situational:
        lamps = "；".join(f"{label}用 `{em}`" for em, label in situational.items())
        lines.append(f"- 情况换灯：{lamps}"
                     f"（首枚是默认、跟标题一致；换灯只换标题表情，槽位词与行序不动）")
    lines.append(f"- 人味上限：{e.get('tone_cap', '')}")
    lines.append("")
    return "\n".join(lines)


def render_body(canon: dict, skin_meta: dict, entry: dict, skin_name: str) -> str:
    """角色正文（无 frontmatter）：指纹 ＋ identity ＋ personality ＋ 四块共享契约 ＋ 正本四块逐字。

    「派发时现读」这条路用它：每次现算，永远跟正本同步，不需要重渲染任何文件。
    共享块只走这里前置，不在各 canon 里复述八遍。
    人格（identity/personality）排在契约条文前——先让模型代入「我是谁、我什么脾气」，
    再读规则；顺序对自述式人格的代入感有实测影响。
    """
    meta = canon["meta"]
    root = canon["path"].parents[2]
    rid = meta["role_id"]
    # 失败关闭：契约四块都是常驻层必件，缺了就抛，不静默降级成
    # 「没有输入契约／没有信封规格」的提示词。缺失由 validate() 兜住。
    # 走 effective_block：该角色有覆盖层且开关开着就用覆盖层，否则与正本逐字相同。
    input_block = effective_block(root, rid, "input")
    envelope_block = effective_block(root, rid, "envelope")
    output_contract_block = effective_block(root, rid, "output")
    # 失败关闭：体例与措辞表缺了就抛，不静默产出「没有总结体例」的提示词——
    # 体例恒在常驻层是设计，不是可选装饰。
    conv = effective_block(root, rid, "summary")
    parts = [
        fingerprint(meta, canon["sha256"], skin_name,
                    skin_meta.get("skin_version", ""), entry_sha256(entry)),
        "",
        "## identity",
        entry["identity"].strip(),
        "",
        "## personality",
        entry["personality"].strip(),
        "",
    ]
    # 口味属角色（人物皮），不属职业模板：generic 皮不带 output_taste 就不渲。
    taste = str(entry.get("output_taste") or "").strip()
    if taste:
        parts += [
            "## 输出口味",
            taste,
            "",
        ]
    parts += [
        input_block,
        "",
        envelope_block,
        "",
        output_contract_block,
        "",
        conv,
        "",
        summary_slot_block(root, meta["role_id"], entry.get("summary_emoji", ""),
                           entry.get("summary_emoji_situational")),
        "",
        canon["body"].lstrip("\n").rstrip("\n"),
    ]
    return "\n".join(parts) + "\n"


def render_prompt(root: Path, role_id: str, skin: str) -> str:
    """派发时现读：从正本与皮肤现组装一份角色提示词。改正本立刻生效，零同步成本。

    `role_id` 可以是旧渲染键（如 `coordinator`），也可以是映射层里的
    `person_role_id`（如 `kona`）；后者先经 `resolve_role_id()` 解析。
    """
    rid = resolve_role_id(root, role_id)
    canon = load_canon(root)
    if rid not in canon:
        raise RoleError(f"缺正本：roles/canon/{rid}.md")
    sk = load_skin(root, skin)
    entry = (sk.get("roles") or {}).get(rid)
    if entry is None:
        raise RoleError(f"皮肤 {skin} 缺角色 {rid}")
    return render_body(canon[rid], sk, entry, skin)


def render_specialist_profile(root: Path, role_id: str, skin: str) -> str:
    """专家 profile：历史渲染缓存（`.ai/roles/profiles/<role_id>.md`），标 generated；装机已不再写入。

    专家不进宿主 agent 目录（防止宿主自动派活），所以不加宿主 frontmatter；正文仍走
    同一个组装点 `render_prompt`，与现读结果逐字相同，只在前面加一行生成物标记。
    """
    if KIND_BY_ROLE.get(role_id) != "specialist":
        raise RoleError(f"{role_id!r} 不是 specialist，不能出 specialist profile")
    body = render_prompt(root, role_id, skin)
    marker = (f"<!-- generated: kai-role-profile; role_id={role_id}; "
              f"source=roles/canon/{role_id}.md; skin={skin}; render=render-roles.py --kind specialist -->")
    return marker + "\n\n" + body


def render_pack(root: Path, skin: str, with_primary: bool = False) -> str:
    """把可派发角色拼成一份包（默认七个，不含主 AI 人格）。同样是现读。"""
    ids = ROLE_IDS if with_primary else DISPATCHABLE_IDS
    parts = [f"# 角色包（skin={skin}，{len(ids)} 个）\n"]
    for rid in ids:
        parts.append(f"\n---\n\n<!-- role={rid} -->\n")
        parts.append(render_prompt(root, rid, skin))
    return "".join(parts)


def render_contract_body(canon: dict, skin_meta: dict, entry: dict, skin_name: str) -> str:
    """无人格契约投影正文：指纹 ＋ 一句身份 ＋ 输入契约 ＋ 信封规格 ＋ 正本四块逐字。

    与 `render_body` 的区别是**故意少三样**：没有 `## personality`（人格不进这条投影）、
    没有总结体例与措辞（那是面向用户说话的层）、没有载体路由（那是成品呈现的层）。
    留下的是「一个只做契约内的事、不面向用户的执行子代理」必须知道的最小集：
    输入契约、机器面信封、以及本角色的四块职责。四块一律逐字，不重排不摘要。
    """
    meta = canon["meta"]
    root = canon["path"].parents[2]
    # 失败关闭：与 render_body 同口径，缺了就抛，不静默产出没有契约的提示词。
    input_block = load_input_contract(root)
    envelope_block = load_envelope_spec(root)
    parts = [
        fingerprint(meta, canon["sha256"], skin_name,
                    skin_meta.get("skin_version", ""), entry_sha256(entry)),
        "",
        f"你是{entry['name']}执行子代理，只做契约内的事，不面向用户。",
        "",
        input_block,
        "",
        envelope_block,
        "",
        canon["body"].lstrip("\n").rstrip("\n"),
    ]
    return "\n".join(parts) + "\n"


def render_contract_prompt(root: Path, role_id: str, skin: str) -> str:
    """无人格契约投影：给「只做契约内的事」的执行子代理现拼一份。

    `role_id` 可以是旧渲染键，也可以是映射层里的 person_role_id；
    后者先经 `resolve_role_id()` 解析。主 AI 人格仍不是子代理。
    """
    rid = resolve_role_id(root, role_id)
    if rid == PRIMARY_ID:
        raise RoleError("主 AI 人格不是子代理：无人格契约投影只覆盖可派发角色")
    canon = load_canon(root)
    if rid not in canon:
        raise RoleError(f"缺正本：roles/canon/{rid}.md")
    sk = load_skin(root, skin)
    entry = (sk.get("roles") or {}).get(rid)
    if entry is None:
        raise RoleError(f"皮肤 {skin} 缺角色 {rid}")
    return render_contract_body(canon[rid], sk, entry, skin)


def render_contracts_pack(root: Path, skin: str) -> str:
    """七份无人格契约拼成一份包（现读，不落盘）。"""
    ids = DISPATCHABLE_IDS
    parts = [f"# 契约包（skin={skin}，{len(ids)} 个可派发角色，无人格）\n"]
    for rid in ids:
        parts.append(f"\n---\n\n<!-- role={rid} -->\n")
        parts.append(render_contract_prompt(root, rid, skin))
    return "".join(parts)


def render_primary(root: Path, skin: str) -> str:
    """主 AI 人格的会话提示词：本角色正文 ＋ 调度指针。

    常驻名单随宿主与项目编制变化，不在框架正本里复制旧职业表；
    需要能力时按当前 roster 派活，或用 Skill／工具／fresh subagent。
    """
    head = render_prompt(root, PRIMARY_ID, skin)
    return head + (
        "\n## 调度指针\n\n"
        "当前常驻名单与 agent id 以项目／宿主 roster 为准；不要按已退役的旧职业名点人。"
        "需要研究、架构、工程、设计、写作或审查能力时，优先用对应 Skill／工具；"
        "必须独立上下文时再起 fresh subagent，深度固定 1 层。\n"
    )


def render_depth(root: Path, role_id: str) -> str:
    """深度人格层（按需层）：从 roles/persona/<role_id>.json 的 depth 块现读现拼。

    这一层**默认不进 system prompt**——只有显式调用本函数才产出。
    `role_id` 可以是旧渲染键，也可以是映射层里的 person_role_id；后者先解析。
    """
    rid = resolve_role_id(root, role_id)
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    import persona as persona_lib
    data = persona_lib.load(Path(root), rid)
    depth = data.get("depth")
    if not depth:
        raise RoleError(f"{rid} 没有 depth 块（深度人格层未接入）")
    lines = [
        f"# 深度人格层 · {rid}",
        "",
        f"> depth_version={depth.get('depth_version', '')}｜{depth.get('layer', '')}",
        f"> 取用口：scripts/render-roles.py depth --role {rid}",
        "> 按需载入，不进 system prompt；人格本体仍在常驻层。",
        "",
    ]
    for key in persona_lib.DEPTH_SECTIONS:
        val = str(depth.get(key) or "").strip()
        if val:
            lines += [f"## {key}", val, ""]
    scope = str(depth.get("scope") or "").strip()
    if scope:
        lines += ["> scope：" + scope, ""]
    return "\n".join(lines)


def resolve_target(target: str) -> tuple[str, bool]:
    """产品形态 → (皮肤, 是否走无人格契约投影)。

    bot    ：多个 agent 各有独立记忆库，彼此要认得出对话对象 → 具名皮肤 + 保留完整人格。
    非 bot ：只装一个主对话人格，职能子代理只做契约内的事、不面向用户 → 通用职业名 + 契约投影。
    """
    if target not in TARGETS:
        raise RoleError(f"未知产品形态 {target!r}：可选 {TARGETS}")
    return TARGET_SKIN[target], TARGET_CONTRACT_ONLY[target]


def dispatchable_for_target(target: str) -> tuple[str, ...]:
    """该形态实际要装的职能子代理。非 bot 类只装有装机模板的职能（缺模板不硬凑）。"""
    if target not in TARGETS:
        raise RoleError(f"未知产品形态 {target!r}：可选 {TARGETS}")
    if target == "bot":
        return DISPATCHABLE_IDS
    return tuple(r for r in DISPATCHABLE_IDS if HOST_AGENT_BY_ROLE.get(r))


def render_all(root: Path, host: str, skin: str, with_primary: bool = False,
               contract_only: bool = False, kind: str | None = None,
               target: str | None = None) -> dict[str, str]:
    """返回 {文件名: 文本}。默认渲染七个可派发角色；`kind` 可分层过滤。

    R5: 本函数只做参数兼容外壳——形态先经 `resolve_render_spec` 解析成唯一
    `RenderSpec`，渲染只消费规格（`render_with_spec`），不再重新推导。把规格
    解析删掉，flag 优先级与角色集合会重新散回各调用点；若不会，resolver
    没有 depth（见 scripts/tests/test_render_spec.py）。
    """
    spec = resolve_render_spec(host, skin,
                               contract_only=contract_only, kind=kind,
                               target=target, with_primary=with_primary)
    return render_with_spec(root, spec)


class RenderSpec:
    """已解析的渲染规格：调用方只定产品形态，渲染只消费规格。

    不可变值对象（不用 dataclass：rolelib 会被 doctor/测试/CLI 以多个模块名
    重复加载，dataclass 的字符串注解解析依赖 sys.modules 注册，重复加载即崩；
    普通类无此耦合）。

    - `target` 与 `kind` 互斥：前者是产品形态（bot/nonbot），后者是分层
      遗留旋钮；同时给定即硬失败，不静默取胜者。
    - `kind="core"` 已退役（ADR-0042）：构造即抛错，不再静默产出空集——
      空集曾经让 `--target nonbot --kind specialist` 这类错误组合“成功”地
      产出错误产物。
    - `role_ids` 是该形态实际要装的职能（target=nonbot 只装有装机模板的，
      见 `dispatchable_for_target`）；渲染按此集合出文件，不再按 target
      二次推导。
    """

    __slots__ = ("host", "skin", "contract_only", "role_ids",
                 "with_primary", "kind", "target", "_frozen")

    def __init__(self, host: str, skin: str, contract_only: bool,
                 role_ids: tuple, with_primary: bool = False,
                 kind=None, target=None) -> None:
        object.__setattr__(self, "host", host)
        object.__setattr__(self, "skin", skin)
        object.__setattr__(self, "contract_only", bool(contract_only))
        object.__setattr__(self, "role_ids", tuple(role_ids))
        object.__setattr__(self, "with_primary", with_primary)
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "_frozen", True)

    def __setattr__(self, name, value) -> None:
        if getattr(self, "_frozen", False):
            raise AttributeError(f"{type(self).__name__} 不可变：{name!r}")
        object.__setattr__(self, name, value)

    def __eq__(self, other) -> bool:
        if not isinstance(other, RenderSpec):
            return NotImplemented
        return all(getattr(self, k) == getattr(other, k)
                   for k in self.__slots__ if k != "_frozen")

    def __hash__(self) -> int:
        return hash((self.host, self.skin, self.contract_only, self.role_ids,
                     self.with_primary, self.kind, self.target))

    def __repr__(self) -> str:
        return (f"{type(self).__name__}(host={self.host!r}, skin={self.skin!r}, "
                f"contract_only={self.contract_only!r}, role_ids={self.role_ids!r}, "
                f"with_primary={self.with_primary!r}, kind={self.kind!r}, "
                f"target={self.target!r})")


def resolve_render_spec(host: str, skin: str | None = None,
                        contract_only: bool = False,
                        kind: str | None = None,
                        target: str | None = None,
                        with_primary: bool = False) -> RenderSpec:
    """把调用方 flag 解析成唯一 RenderSpec；非法组合硬失败。"""
    if target is not None and kind is not None:
        raise RoleError(
            f"target 与 kind 互斥：target={target!r} kind={kind!r}"
            "（产品形态与分层旋钮一次只定一种；nonbot 形态已自带契约投影）")
    if kind == "core":
        raise RoleError(
            "kind=core 已退役（ADR-0042）：核心档取消，不再产出空集；"
            "要全量形态用 target=bot/nonbot，要专家 profile 用 kind=specialist")
    if kind is not None and kind != "specialist":
        raise RoleError(f"kind 只能是 specialist：{kind!r}")
    if target is not None:
        skin_r, co = resolve_target(target)
        ids = dispatchable_for_target(target)
        if with_primary:
            ids = (PRIMARY_ID,) + tuple(ids)
        return RenderSpec(host=host, skin=skin_r, contract_only=co,
                          role_ids=tuple(ids), with_primary=with_primary,
                          kind=None, target=target)
    sk = skin or "guild"
    if sk not in SKINS:
        raise RoleError(f"未知皮肤 {sk!r}：可选 {SKINS}")
    if kind == "specialist":
        return RenderSpec(host=host, skin=sk, contract_only=False,
                          role_ids=tuple(SPECIALIST_IDS),
                          with_primary=with_primary,
                          kind=kind, target=None)
    ids = ROLE_IDS if with_primary else DISPATCHABLE_IDS
    return RenderSpec(host=host, skin=sk, contract_only=bool(contract_only),
                      role_ids=tuple(ids), with_primary=with_primary,
                      kind=None, target=None)


def render_with_spec(root: Path, spec: RenderSpec) -> dict[str, str]:
    """按已解析规格渲染 `{文件名: 文本}`；只消费 `spec`，不再推导形态。"""
    hosts = load_hosts(root)
    if spec.host not in (hosts.get("hosts") or {}):
        raise RoleError(f"投影表里没有宿主 {spec.host!r}")
    cfg = hosts["hosts"][spec.host]
    canon = load_canon(root)
    sk = load_skin(root, spec.skin)
    entries = sk.get("roles") or {}
    suffix = cfg.get("suffix", ".md")
    out: dict[str, str] = {}
    for rid in spec.role_ids:
        if rid not in canon:
            raise RoleError(f"缺正本：roles/canon/{rid}.md")
        if rid not in entries:
            raise RoleError(f"皮肤 {spec.skin} 缺角色 {rid}")
        if rid == PRIMARY_ID:
            body = render_primary(root, spec.skin)
            # 主 AI 人格是会话级文件，不是宿主 agent 定义：文件名不跟宿主 suffix 变
            name = "_primary.md"
            out[name] = role_frontmatter(cfg, canon[rid], entries[rid]) + body
            continue
        if spec.kind == "specialist":
            name = f"{rid}.md"
            out[name] = render_specialist_profile(root, rid, spec.skin)
            continue
        body = (render_contract_prompt(root, rid, spec.skin) if spec.contract_only
                else render_prompt(root, rid, spec.skin))
        name = f"{rid}{suffix}"
        out[name] = role_frontmatter(cfg, canon[rid], entries[rid]) + body
    return out


def validate(root: Path) -> list[str]:
    """结构校验：doctor 的 role-canon 门与 CLI 共用。返回问题列表，空＝通过。"""
    root = Path(root)
    bad: list[str] = []
    try:
        canon = load_canon(root)
    except (RoleError, OSError, UnicodeDecodeError, ValueError) as e:
        return [f"正本读不出来：{e}"]

    extra = sorted(set(canon) - set(ROLE_IDS))
    missing = sorted(set(ROLE_IDS) - set(canon))
    if extra:
        bad.append(f"多出正本：{', '.join(extra)}")
    if missing:
        bad.append(f"缺正本：{', '.join(missing)}")

    for rid, c in sorted(canon.items()):
        meta, order = c["meta"], c["order"]
        rel = f"roles/canon/{rid}.md"
        if tuple(order) != META_KEYS:
            bad.append(f"{rel} frontmatter 键序不符：{order} != {list(META_KEYS)}")
        if meta.get("role_id") != rid:
            bad.append(f"{rel} role_id 与文件名不符：{meta.get('role_id')!r}")
        if not re.fullmatch(r"\d+\.\d+\.\d+", meta.get("canon_version", "")):
            bad.append(f"{rel} canon_version 不是 x.y.z：{meta.get('canon_version')!r}")
        if meta.get("access_need") not in ACCESS:
            bad.append(f"{rel} access_need 非法：{meta.get('access_need')!r}")
        kind = meta.get("kind")
        want_kind = KIND_BY_ROLE.get(rid)
        if kind not in KINDS:
            bad.append(f"{rel} kind 非法：{kind!r}（primary / core / specialist）")
        elif kind != want_kind:
            if kind == "primary":
                bad.append(f"{rel} 声明 primary，但主 AI 人格只能是 {PRIMARY_ID}")
            elif want_kind == "primary":
                bad.append(f"{rel} 是主 AI 人格，kind 只能是 primary（不能声明 {kind}）")
            else:
                bad.append(f"{rel} kind 与角色映射不符：{rid} 应为 {want_kind}，实际 {kind}")
        if meta.get("model_tier") not in TIERS:
            bad.append(f"{rel} model_tier 非法：{meta.get('model_tier')!r}")
        if meta.get("effort") not in EFFORTS:
            bad.append(f"{rel} effort 非法：{meta.get('effort')!r}")
        if tuple(c["blocks"]) != CANON_BLOCKS:
            bad.append(f"{rel} 正文块不符：{c['blocks']} != {list(CANON_BLOCKS)}")
        # 顶级块标题逐字校验：BLOCK_RE 只认小写英文，中文/变体标题会绕过 blocks 比对，
        # 所以单独扫正文行；子标题（###）放行，不靠改 BLOCK_RE（那会影响渲染路径）。
        allowed_headings = {f"## {name}" for name in CANON_BLOCKS}
        for i, line in enumerate(c["body"].splitlines(), 1):
            if line.startswith("## ") and line not in allowed_headings:
                bad.append(
                    f"{rel} 正文第 {i} 行顶级标题「{line}」越界："
                    f"块标题只许 {sorted(allowed_headings)} 四块（逐字），子标题请用 ###"
                )
        for i, line in enumerate(c["body"].splitlines(), 1):
            if "canon:allow-host" in line:
                continue
            for tok in HOST_TOKENS:
                if tok in line:
                    bad.append(f"{rel} 正文块第 {i} 行有宿主专有词「{tok}」（该住 adapters/）")

    for skin in SKINS:
        try:
            sk = load_skin(root, skin)
        except (RoleError, OSError, ValueError) as e:
            bad.append(str(e))
            continue
        rel = f"roles/skins/{skin}.json"
        if not re.fullmatch(r"\d+\.\d+\.\d+", str(sk.get("skin_version", ""))):
            bad.append(f"{rel} skin_version 不是 x.y.z")
        entries = sk.get("roles") or {}
        if set(entries) != set(ROLE_IDS):
            bad.append(f"{rel} 角色集不符：多 {sorted(set(entries) - set(ROLE_IDS))}，"
                       f"缺 {sorted(set(ROLE_IDS) - set(entries))}")
        for rid, e in sorted(entries.items()):
            for k in SKIN_KEYS:
                if not str(e.get(k, "")).strip():
                    bad.append(f"{rel} {rid} 缺 {k}")
            if not str(e.get("summary_emoji", "")).strip():
                bad.append(f"{rel} {rid} 缺 summary_emoji"
                           f"（标题要渲本角色自己的表情，不能留占位符）")
            if str(e.get("name", "")) and str(e.get("name")) not in str(e.get("identity", "")):
                bad.append(f"{rel} {rid} identity 里没写出名字「{e['name']}」"
                           f"（子代理看不到自己的类型名，必须写进正文）")

    for contract_rel in (INPUT_CONTRACT_REL, OUTPUT_CONTRACT_REL, ENVELOPE_HEADER_REL,
                         SUMMARY_CONVENTION_REL):
        p = Path(root) / contract_rel
        if not p.is_file():
            bad.append(f"缺唯一家文件：{contract_rel}")
        elif not p.read_text(encoding="utf-8").strip():
            bad.append(f"唯一家文件是空的：{contract_rel}")
    try:
        load_summary_slots(root)
    except RoleError as e:
        bad.append(str(e))
    try:
        _guild = load_skin(root, "guild")
        _emojis = [str((_guild.get("roles") or {}).get(r, {}).get("summary_emoji", "")) for r in ROLE_IDS]
        if any(not x.strip() for x in _emojis):
            bad.append("roles/skins/guild.json summary_emoji 缺项（八角色须齐全）")
        elif len(set(_emojis)) != len(_emojis):
            bad.append("roles/skins/guild.json summary_emoji 不唯一（八角色须各不相同）")
    except (RoleError, OSError, ValueError) as e:
        bad.append(str(e))

    try:
        hosts = load_hosts(root)
    except (RoleError, OSError, ValueError) as e:
        return bad + [str(e)]
    hd = hosts.get("hosts") or {}
    if set(hd) != set(HOSTS):
        bad.append(f"adapters/role-hosts.json 宿主集不符：多 {sorted(set(hd) - set(HOSTS))}，"
                   f"缺 {sorted(set(HOSTS) - set(hd))}")
    for h, cfg in sorted(hd.items()):
        rel = f"adapters/role-hosts.json:{h}"
        if not str(cfg.get("verified", "")).strip():
            bad.append(f"{rel} 缺 verified（证据状态必须如实标）")
        if cfg.get("readonly_hard") not in ("yes", "no", "unverified"):
            bad.append(f"{rel} readonly_hard 必须是 yes/no/unverified"
                       f"（只读到底硬不硬要如实标，别默认当硬）")
        if not cfg.get("dest_dir") or "suffix" not in cfg:
            bad.append(f"{rel} 缺 dest_dir/suffix")
        if cfg.get("agent_file"):
            tiers = cfg.get("model_tiers") or {}
            if set(tiers) != set(TIERS):
                bad.append(f"{rel} model_tiers 没覆盖四档：{sorted(tiers)}")
            if not (cfg.get("fields") or {}).get("name"):
                bad.append(f"{rel} 有定义文件层却没映射 name")
        else:
            if not cfg.get("own_cli"):
                bad.append(f"{rel} 无定义文件层必须给出本宿主自己的 CLI（ADR-0033 D3）")
    try:
        load_person_role_ids(root)
    except RoleError as e:
        bad.append(str(e))
    bad.extend(projection_problems(root))
    bad.extend(preset_problems(root))
    return bad


def render_bootstrap(root: Path, host: str, skin: str) -> str:
    """给「别的 AI」看的初始化卡片：它开局带谁、能调谁、怎么派、不许做什么。

    纯 markdown，不依赖任何宿主专有机制——换哪家 AI 都能照着做。
    """
    hosts = load_hosts(root)
    cfg = (hosts.get("hosts") or {}).get(host)
    if not cfg:
        raise RoleError(f"投影表里没有宿主 {host!r}")
    canon = load_canon(root)
    sk = load_skin(root, skin)
    entries = sk.get("roles") or {}
    prim = entries.get(PRIMARY_ID) or {}
    dest = _rel_norm(cfg.get("dest_dir")) or "?"
    prof = _rel_norm(cfg.get("profiles_dir")) or ".ai/roles/profiles"
    prim_cfg = cfg.get("primary") or {}
    prim_path = f"{_rel_norm(prim_cfg.get('dir'))}/{prim_cfg.get('file')}"
    suffix = cfg.get("suffix", ".md")
    lines = [
        f"# 这套东西怎么用（宿主 {host}｜皮肤 {skin}）",
        "",
        "> 本文件由 `scripts/render-roles.py bootstrap` 生成，别手改；正本改了就重跑。",
        "",
        "## 0. 你开局带哪份人格",
        "",
        f"主 AI 人格是 **{prim.get('name', '')}**（`{PRIMARY_ID}`）：`{prim_path}`。",
        "会话启动时把那一份整段读入（当 system prompt 或开场指令）。默认对话面就是它，",
        "**它自己不是可派发的角色**；按名派它等于「派自己」，会绕成一圈。",
        "主 AI 不进宿主 agent 目录：交互宿主用项目指令指针，headless 启动时现拼。",
        "",
        "## 1. 你能调出谁",
        "",
        "| role_id | 类型 | 名字 | 管什么 | 读写 | 文件 |",
        "|---|---|---|---|---|---|",
    ]
    for rid in DISPATCHABLE_IDS:
        e = entries.get(rid) or {}
        need = canon[rid]["meta"].get("access_need", "")
        desc = description_for(e.get("name", ""), canon[rid]["body"])
        desc = desc.split("：", 1)[1] if "：" in desc else desc
        role_kind = KIND_BY_ROLE.get(rid, "")
        path = f"{dest}/{rid}{suffix}" if cfg.get("agent_file") else f"{prof}/{rid}.md"
        lines.append(f"| {rid} | {role_kind} | {e.get('name', '')} | {desc} | "
                     f"{'只读' if need == 'read_only' else '可写'} | `{path}` |")
    lines += ["", "## 2. 派活怎么派（本宿主）", ""]
    if cfg.get("agent_file"):
        lines += [
            f"- 把职能子代理放到 `{dest}/`，宿主会把它们当可派发的定义"
            f"（选择键：{cfg.get('select_key')}）：bot 类七份、nonbot 类四份。",
            f"- 主 AI 人格**不进 `{dest}/`**：写进会话级 `{cfg['primary']['dir']}/_primary.md`，由会话激活。",
        ]
    else:
        lines += [
            f"- 本宿主**没有 agent 定义文件层**：把 `{dest}/<role_id>{suffix}` 整段拼进派发提示词即可，",
            "  格式与定义文件的正文完全一样（同一个组装点）。",
            f"- 主 AI 人格**不进 agent 目录**：写进会话级 `{cfg['primary']['dir']}/_primary.md`。",
        ]
    lines.append(
        "- dispatch preset：项目覆盖放 `.ai/presets/*.json`，任务图只写 `\"preset\": \"<名字>\"`；"
        "解析顺序项目 → 框架默认 → 缺件，不猜默认。")
    if cfg.get("kernel_cmd_keys"):
        keys = " / ".join(f"`{k}`" for k in cfg["kernel_cmd_keys"])
        cli = cfg.get("own_cli") or "（本宿主自己的 CLI）"
        lines.append(f"- 无人值守：在 `<项目>/.coding/config.json` 里配 {keys}，"
                     f"值用**本宿主自己的**入口 `{cli}`。")
    if cfg.get("readonly_flag"):
        lines.append(f"- 只读档位：`{cfg['readonly_flag']}`。")
    lines += [
        "",
        "## 3. 不许做的事（跟宿主无关，换哪家都生效）",
        "",
        "1. **只读角色的改动一律不收**：树上改了东西，报告入口直接判 returned。"
        "别指望宿主工具白名单——实测多数不执行。",
        "2. **不跨宿主借兵**：角色实例的入口必须属于当前宿主；别在 A 里拉 B 的 CLI。",
        "3. **发货单点**：只有主会话能合并／推送／关票，角色实例一律不发货。",
        "4. **记忆只有一个写者**：长期记忆由 `shaman` 读写改，别的角色只能提候选。",
        "5. 角色名与职业必须写进正文：子代理看不到自己的类型名，`identity` 块里逐字写。",
        "6. **主 AI 不自己做施工**：再小的修也派 worker；主 AI 只分诊、调度与验收。",
        "",
        "## 4. 项目侧另两份边界件",
        "",
        "- `.ai/dual-repo.md`：双仓库开发规范（五题结论，标「待定」的不许自行填默认值）。",
        "- `.ai/push-policy.md`：推送边界（默认工作区留本地，远端推送由用户执行）。",
        "",
        "## 5. 指纹",
        "",
        "| role_id | canon_version | canon_sha256（前 12） | 皮肤条目 sha256（前 12） |",
        "|---|---|---|---|",
    ]
    for rid in ROLE_IDS:
        meta = canon[rid]["meta"]
        lines.append(f"| {rid} | {meta.get('canon_version', '')} | "
                     f"{canon[rid]['sha256'][:12]} | {entry_sha256(entries.get(rid) or {})[:12]} |")
    lines += ["",
              f"皮肤：`{skin}` v{sk.get('skin_version', '')}。"
              "对不上指纹＝有人手改过派生物或正本升了版，重跑 bootstrap 覆盖回正本。",
              ""]
    return "\n".join(lines)


def host_programs(root: Path) -> dict[str, list[str]]:
    """从投影表导出「宿主 → 本宿主自己的 CLI 程序名」，供装机写进 .coding/host-programs.json。

    内核不写宿主名（engine/tests/test_purity.py 守着）：它只读这份数据。没写 own_cli 的宿主
    （如没有可当角色载体的 CLI）直接不进表。
    """
    hosts = (load_hosts(root).get("hosts") or {})
    out: dict[str, list[str]] = {}
    for host, cfg in hosts.items():
        cli = str(cfg.get("own_cli") or "").strip()
        if not cli:
            continue
        progs = [p.strip().lower() for p in str(cfg.get("own_cli_aliases") or "").split(",") if p.strip()]
        out[host] = sorted({cli.lower(), *progs})
    return out
