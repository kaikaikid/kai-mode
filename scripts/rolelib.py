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
# 非 bot 类：可派发角色只出契约内的事，prompt 走 `render_v8_prompt`（角色指令正文，无人格副本）。
# 注：v8 已删旧 `render_contract_prompt` / `render_contracts_pack` / `render_bootstrap` 三函数，
# 上方 TARGET_SKIN / TARGET_CONTRACT_ONLY 仅作装机口径记录，渲染不再读取皮肤。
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
    """v8 已移除 canon 层（roles/canon/ 无正本）。

    保留函数只为让旧调用点**明确失败**——绝不静默返回空 dict，否则下游门禁会
    拿到空数据却判绿。v8 的等价入口是 ``render_v8_prompt(root, profile_id)``。
    """
    raise RoleError(
        "v8 已移除 canon 层（roles/canon/ 无正本）：旧渲染链已退役，"
        "请改用 render_v8_prompt(root, profile_id)。"
        "归档见 C:/tmp/kai-mode-v7-archive/2026-12-07/canon/"
    )


def load_skin(root: Path, skin: str) -> dict:
    """v8 已移除双皮（roles/skins/ 无皮肤）。

    同 ``load_canon``：失败关闭，不返回空数据。身份与表情已并入
    ``roles/role-instructions/*.md``（L1 唯一家）。
    """
    raise RoleError(
        f"v8 已移除皮肤层（roles/skins/{skin}.json 不存在）：身份与表情的唯一家已改为 "
        f"roles/role-instructions/。归档见 C:/tmp/kai-mode-v7-archive/2026-12-07/skins/"
    )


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
    # v8 口径：总结措辞绑「人」，不绑 v7 功能角色。谁的措辞该在这里——
    # 以 roles/role-instructions/ 下有指令的人为准（一个岗一份 Profile，一人一份措辞）。
    ri_dir = Path(root) / ROLE_INSTRUCTIONS_DIR_REL
    have = sorted(p.stem for p in ri_dir.glob("*.md")) if ri_dir.is_dir() else []
    if set(roles) != set(have):
        raise RoleError(f"总结措辞表角色集不符：多 {sorted(set(roles) - set(have))}，"
                        f"缺 {sorted(set(have) - set(roles))}"
                        f"（口径：roles/role-instructions/ 下有指令的人）")
    for rid in sorted(roles):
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
    titles = [str((roles.get(rid) or {}).get("title") or "").strip() for rid in sorted(roles)]
    if len(set(titles)) != len(titles):
        raise RoleError(f"{SUMMARY_SLOTS_REL}: 各人 title 有重复"
                        f"（标记词按 personality 定制，须能认出是不同的人）")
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


def render_depth(root: Path, role_id: str) -> str:
    """【v8 已退役】深度人格层：原文从 roles/persona/<role_id>.json 的 depth 块现读现拼。

    v8 删掉了 persona 层，本函数保留签名只为失败关闭：调用即报错，不再静默拼旧口径。
    角色的深度描述改由 `roles/role-instructions/<person_role_id>.md` 承载，
    prompt 统一走 `render_v8_prompt(root, profile_id)`。
    """
    raise RoleError(
        "深度人格层（depth）随 v8 退役：roles/persona 已移除，"
        "改为读 roles/role-instructions/<person_role_id>.md，渲染入口是 render_v8_prompt()"
    )


def validate(root: Path) -> list[str]:
    """v8 结构校验：核心协议（L0）＋ 角色指令（L1）＋ Profile 三层。返回问题列表，空＝通过。

    canon × 皮肤矩阵的判据已随 v8 退役（``load_canon`` / ``load_skin`` 现在失败关闭），
    这里不再校验它们；对应判据改由 ``core-protocol`` / ``role-instructions`` /
    ``profiles`` 三个门禁承担。
    """
    root = Path(root)
    bad: list[str] = []

    try:
        load_core_protocol(root)
    except (RoleError, OSError, UnicodeDecodeError) as e:
        bad.append(str(e))

    profiles: dict[str, dict] = {}
    try:
        profiles = load_profiles(root)
    except (RoleError, OSError, UnicodeDecodeError, ValueError) as e:
        bad.append(str(e))
    if not profiles:
        bad.append("adapters/profiles.json 没有可用 Profile（v8 要求一岗一 Profile）")

    for pid, pf in sorted(profiles.items()):
        role = str((pf or {}).get("role") or "").strip()
        if not role:
            bad.append(f"Profile {pid!r} 缺 role")
            continue
        ri_rel = str((pf or {}).get("role_instruction") or f"{ROLE_INSTRUCTIONS_DIR_REL}/{role}.md")
        target = root / ri_rel
        if not target.is_file():
            bad.append(f"Profile {pid!r} 的 role_instruction 不存在：{ri_rel}")
        elif not target.read_text(encoding="utf-8").strip():
            bad.append(f"角色指令是空的：{ri_rel}")

    for contract_rel in (INPUT_CONTRACT_REL, OUTPUT_CONTRACT_REL, ENVELOPE_HEADER_REL,
                         SUMMARY_CONVENTION_REL):
        cp = Path(root) / contract_rel
        if not cp.is_file():
            bad.append(f"缺唯一家文件：{contract_rel}")
        elif not cp.read_text(encoding="utf-8").strip():
            bad.append(f"唯一家文件是空的：{contract_rel}")

    try:
        load_summary_slots(root)
    except RoleError as e:
        bad.append(str(e))
    try:
        load_person_role_ids(root)
    except RoleError as e:
        bad.append(str(e))
    return bad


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


# ── v8 渲染口：Profile × L0 核心协议 × L1 角色指令 ──────────────────────────
# v8 取消 canon 作为独立架构层（docs/design/2026-12-07-v8-canon-removal.md）。
# 角色提示词改由三样拼成：核心协议（常驻，全员一份）＋ 角色指令（常驻，按人一份）
# ＋ Profile 元信息。专业能力走 Skill 按需加载，不再进常驻。
# 与旧 render_prompt 并存：P4 第四刀删 canon 后，旧口一并退场。

CORE_PROTOCOL_REL = "core/protocol/agent-core-protocol.md"
PROFILES_REL = "adapters/profiles.json"
ROLE_INSTRUCTIONS_DIR_REL = "roles/role-instructions"


def load_core_protocol(root: Path) -> str:
    """L0 核心协议：全员一份，缺失即抛（失败关闭，不静默降级成「没有工作契约」）。"""
    p = Path(root) / CORE_PROTOCOL_REL
    if not p.is_file():
        raise RoleError(f"缺核心协议：{CORE_PROTOCOL_REL}")
    body = p.read_text(encoding="utf-8").strip()
    if not body:
        raise RoleError(f"核心协议是空的：{CORE_PROTOCOL_REL}")
    return body


def load_profiles(root: Path) -> dict:
    """Profile 正本：{profile_id: profile}。文件不在返回空 dict（未接入）。"""
    p = Path(root) / PROFILES_REL
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RoleError(f"profiles.json 不是合法 JSON：{e}") from e
    if not isinstance(data, dict) or data.get("schema") != "kai-profiles/1":
        raise RoleError(f"profiles.json schema 不符：{data.get('schema')!r}（应为 'kai-profiles/1'）")
    out = {}
    for e in data.get("profiles") or []:
        if isinstance(e, dict) and e.get("profile_id"):
            out[str(e["profile_id"])] = e
    return out


def load_role_instruction(root: Path, role: str) -> str:
    """L1 角色指令：按人一份。缺失即抛——角色没有职责正文等于没有边界。"""
    p = Path(root) / ROLE_INSTRUCTIONS_DIR_REL / f"{role}.md"
    if not p.is_file():
        raise RoleError(f"缺角色指令：{ROLE_INSTRUCTIONS_DIR_REL}/{role}.md")
    body = p.read_text(encoding="utf-8").strip()
    if not body:
        raise RoleError(f"角色指令是空的：{p.as_posix()}")
    return body


def render_v8_prompt(root: Path, profile_id: str) -> str:
    """v8 角色提示词：指纹 ＋ L0 核心协议 ＋ L1 角色指令 ＋ Profile 授权面。

    与旧口的差别：不再拼 canon 四块与皮肤人格——那些内容已分别归入
    L0（工作契约）、L1（角色职责与语气）、L3（专业能力，按需加载）。
    """
    root = Path(root)
    profiles = load_profiles(root)
    pf = profiles.get(profile_id)
    if pf is None:
        raise RoleError(f"没有这个 Profile：{profile_id!r}"
                        f"（现有：{'、'.join(sorted(profiles)) or '无'}）")
    role = str(pf.get("role") or "")
    if not role:
        raise RoleError(f"Profile {profile_id!r} 缺 role")
    ri_rel = str(pf.get("role_instruction") or f"{ROLE_INSTRUCTIONS_DIR_REL}/{role}.md")
    ri_path = root / ri_rel
    if not ri_path.is_file():
        raise RoleError(f"Profile {profile_id!r} 的 role_instruction 不存在：{ri_rel}")
    ri_body = ri_path.read_text(encoding="utf-8").strip()
    core = load_core_protocol(root)

    # 指纹：v8 不再有 canon_sha256 / skin_sha256，改为协议与角色指令的稳定哈希。
    fp = (f"<!-- kai-v8 profile={profile_id} role={role} "
          f"core_protocol_sha256={_sha_text(core)} "
          f"role_instruction_sha256={_sha_text(ri_body)} "
          f"source={ri_rel} -->")

    # Profile 授权面：让模型知道能调什么、能读写哪些库——这是权限声明，不是身份。
    skills = pf.get("skills") or []
    mem = pf.get("memory") or {}
    sb = pf.get("sandbox") or {}
    auth = [
        "## 本 Profile 的授权面（权限声明，不改变角色身份）",
        "",
        f"- 可加载技能（按需）：{'、'.join(f'`{x}`' for x in skills) if skills else '无'}",
        f"- 可读记忆库：{'、'.join(f'`{x}`' for x in (mem.get('read') or [])) or '无'}",
        f"- 可写记忆库：{'、'.join(f'`{x}`' for x in (mem.get('write') or [])) or '无'}",
        f"- 权限档位：`{sb.get('level', '?')}`"
        + (f"（范围 {sb.get('scope')}）" if sb.get("scope") else ""),
        "",
        "> 技能按需加载：匹配到才读完整指令；没匹配到就走核心协议的无 Skill 回退，"
        "不得假装拥有未加载的专业能力。",
        "",
    ]

    parts = [fp, "", core, "", "---", "", ri_body, "", "---", ""] + auth
    return "\n".join(parts) + "\n"


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
