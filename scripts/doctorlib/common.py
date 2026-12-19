#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""doctor 公共层：常量、注册表读取、frontmatter 解析、口径尺等跨域共用件。

本文件由 scripts/doctor.py 的常量区与公共 helper 抽出，判据一字未改。
各域模块 `from .common import *` 复用；下划线开头的名字需显式导入。
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

try:  # Windows 控制台下中文输出
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# import magpie-sync 时别在技能目录里落 __pycache__（那会被装机尺当成正本差异带进中央库）
sys.dont_write_bytecode = True

PKG_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.dirname(PKG_DIR)
# 沿用原 doctor.py 口径：HERE 指 scripts/ 目录，仓根＝scripts/ 上一级
HERE = SCRIPTS_DIR
OWN_ROOT = os.path.abspath(os.path.join(HERE, ".."))
MAGPIE_SYNC = os.path.join(OWN_ROOT, "skills", "set-kai-mode-home", "scripts", "magpie-sync.py")

FRONTMATTER_ORDER = ("name", "status", "approved_by", "approved", "sources", "description", "version", "updated")


TEXT_EXT = (".md", ".py", ".bat", ".cmd", ".ps1", ".json", ".yml", ".yaml", ".txt", ".cfg", ".ini", ".sh")


# 机器绝对路径：盘符路径、\Users\ 家目录、/home/、%USERPROFILE%
MACHINE_RE = (
    (re.compile(r"[A-Za-z]:\\"), "drive"),
    (re.compile(r"\\Users\\"), "other"),
    (re.compile(r"/home/"), "other"),
    (re.compile(r"%USERPROFILE%"), "other"),
)


# 用法例句豁免要显式标记：早期版本只认一个「例」字，正文里「例外」「比例」也会整行放行（体检 M8）。
EXAMPLE_RE = re.compile(r"示例|例如[：:]|例句|用法[:：]|e\.g\.|\bexample\b", re.IGNORECASE)


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


ALLOW_MARK = "# doctor:allow-machine-path"


# ── 14 解耦门（ADR-0004「代价与迁移」）：项目硬路径不许回流进框架正本 ──────────
DECOUPLE_DIRS = ("core", "board", "intake", "ops", "templates", "roles")


DECOUPLE_EXT = (".md", ".py", ".json", ".bat", ".tsv")


# 模式按 ADR 判据的 grep 口径（大小写敏感）；命中行报「文件:行号:模式」。
# 项目专名不写死在这里（ADR-0049 D9「解自锁 1」）：legacy 名由 manifests/project-aliases.json
# 运行时提供，判据按条数与该表 data_face 对账，避免扫描器把自己的模式表判红。
DECOUPLE_PATTERNS = (".ai/router", ".ai/tasks", "docs/artifacts/adrs", ".ai/scope")
DECOUPLE_ALIAS_REL = "manifests/project-aliases.json"


# 配置模板本体是项目差异层的载体：audit_dir 等字段采样值就是硬路径的合法新家（ADR-0004 D2 把
# .ai/scope/audit 收编进 paths.audit_dir），所以模板只对 .ai/scope 豁免；退役面（.ai/router）与
# 项目专名（别名表里的 legacy 名）在模板里同样不许出现，照扫。
CONFIG_TEMPLATE_REL = "templates/kai-mode.project.json"


CONFIG_TEMPLATE_EXEMPT = (".ai/scope",)


# 模型 slug 黑名单：框架仓与配置模板都不许写死具体模型（ADR-0008 D3：模型是用户的决定）。
SLUG_MARKS = ("group/", "-xhigh", "claude", "grok", "gpt", "gemini", "deepseek", "qwen",
              "kimi", "glm-", "minimax", "anthropic")


DECOUPLE_FIX = ("修法：硬路径改读项目配置实例字段（<项目仓根>/.ai/kai-mode.project.json，schema 4），"
                "字段映射见 docs/adr/0004-project-config-schema.md D2；读不到实例就 rc≠0 报缺件清单，别猜路径；"
                "模型只按人格配（models.agents.<人格>.model，null=宿主默认），见 docs/adr/0008")


RESOURCE_RE = re.compile(r'^\s*-\s*resource:\s*["\']?([^"\'\n]+?)["\']?\s*$', re.M)


BRACE_RE = re.compile(r"\{([^{}]+)\}")


TRACKED_DATA_SUFFIXES = (".pyc", ".pyo", ".db", ".db-wal", ".db-shm", ".db-journal",
                         ".sqlite", ".sqlite3", ".log", ".tmp", ".pid", ".jsonl")


TRACKED_DATA_DIRS = ("__pycache__", ".pytest_cache", ".workbuddy")


TRACKED_DATA_ROOT_DIRS = ("agent-data", ".agent-data", "verify", "logs", ".cache")


HANDOFF_MONTH_SEGMENT_RE = re.compile(r"^\d{4}-\d{2}$")


PROFILES_REL = "manifests/install-profiles.json"


PROFILES_SCHEMA = "kai-mode-install-profiles/1"


LAYOUT_REL = "manifests/package-layout.json"


LAYOUT_SCHEMA = "kai-mode-package-layout/1"


SCAFFOLD_HANDOFF_SOURCE_RE = re.compile(
    r"^handoff/(?:README\.md|60-board/README\.md|templates/[^/]+\.md)$")


CFG_ASKED_GATES = ("finish_cmd",)


MACHINE_PATH_RE = re.compile(r"^([A-Za-z]:[\\/]|[\\\\]{2})")


PAYLOAD_TEXT_SUFFIXES = (".md", ".py", ".json", ".ps1", ".sh", ".sql", ".yaml", ".yml", ".txt")


PAYLOAD_FORBIDDEN = (
    ("框架 ADR 文件名", re.compile(r"docs/adr/0\d{3}")),
    ("框架 ADR 编号", re.compile(r"ADR-?\s?0\d{3}")),
    ("维护者门禁命令", re.compile(r"(?<!env-)doctor\.py")),
    ("裸 ADR 编号", re.compile(r"(?<![\w/`.-])0\d{3}(?![\d.])")),
)


# ── 15 交接文档分类（handoff/）：两级路径 / 命名 / frontmatter / 类型词与槽位一致 ────
HANDOFF_SLOTS = ("00-inbox", "10-session", "20-plan", "30-research", "40-review",
                 "50-comms", "60-board", "90-archive")


# 60-board 按「工作流状态」分（角色与人格划分还在演进，目录不绑架未定概念）
HANDOFF_BOARD_STATES = ("open", "claimed", "done")


HANDOFF_ARCHIVE = "archive"  # 看板归档：60-board/archive/YYYY-MM/ + 月度索引 YYYY-MM.md


# 类型词 → 槽位（正本在 handoff/README.md §二 槽位判定表，两处必须一致）
HANDOFF_TYPE2SLOT = {
    "handoff": "10-session", "carry": "10-session",
    "plan": "20-plan", "fixplan": "20-plan", "design": "20-plan", "spec": "20-plan", "roadmap": "20-plan",
    "research": "30-research", "analysis": "30-research", "comparison": "30-research",
    "census": "30-research", "survey": "30-research",
    "review": "40-review", "audit": "40-review", "triage": "40-review",
    "postmortem": "40-review", "acceptance": "40-review",
    "msg": "50-comms", "ask": "50-comms", "answer": "50-comms", "notice": "50-comms",
    "task": "60-board", "dispatch": "60-board", "claim": "60-board", "blocked": "60-board",
    "hotfix": "60-board",
}


HANDOFF_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(.+)\.md$")


HANDOFF_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


# 仓根常驻说明件：README/AGENTS/CHANGELOG/GLOSSARY 四份加 ADR-0064 D2 的
# THIRD-PARTY-NOTICES.md（依赖许可告知，正本要求建在仓根，不是交接件）。
# 只放这三类：已在册的四份、ADR 明写落仓根的依赖声明。散落文档照旧判红。
ROOT_MD_ALLOWED = ("README.md", "AGENTS.md", "CHANGELOG.md", "GLOSSARY.md", "THIRD-PARTY-NOTICES.md",
                   "DESIGN.md", "SECURITY.md", "CONTRIBUTING.md", "CLAUDE.md")


INBOX_TTL_DAYS = 7


# 交接件生命周期：交接层是工作区不是档案库。一件从文件名日期起算满 14 天
# 仍未进 90-archive/ 的，视为沉淀失败（该提炼的没提炼、该丢的没丢）。
# 判黄不判红：与 INBOX_TTL_DAYS 同理，超期天数随日期自己变，判红会把
# 「停机前必须绿」变成跨天时间弹（体检 L8）。硬约束靠 README §寿命 + 批次归档动作兑现。
HANDOFF_TTL_DAYS = 14
# 到期前预警线：剩 2 天开始提示，给归档动作留窗口
HANDOFF_TTL_WARN_DAYS = 2


# ── 16 技能格式对齐 Agent Skills 规范 1.2（Anthropic 开放标准，Claude/Codex/Cursor/Copilot 采纳）──
# 规范要点：name 与目录名一致（小写字母数字+连字符）、version 必填且 semver、
# description ≤1024 字符、SKILL.md < 500 行、未知顶层字段忽略（故本仓扩展字段不违规）。
SPEC_MAX_LINES = 500


SPEC_MAX_DESC = 1024


SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


# ── 18 判据归属门（ADR-0007）：一条判据一个家，退役词与平行正本都要红 ──────────
CANON_REL = "docs/canon.json"


# ── 宿主中立（ADR-0008）：宿主专有 token 只许住 adapters/ ─────────────────
HOST_NEUTRAL_DIRS = ("skills", "apps/skills", "board", "intake", "ops", "methods", "studio", "engine", "dna", "core")


HOST_TOKENS = (
    (re.compile(r"\$\{?CLAUDE_"), "CLAUDE_*"),
    (re.compile(r"\$\{?ARGUMENTS\}?"), "$ARGUMENTS"),
    (re.compile(r"\bqoder_cron\b"), "qoder_cron"),
    (re.compile(r"\bcreate_chat_session\b"), "create_chat_session"),
    (re.compile(r"~/\.claude/"), "~/.claude"),
    (re.compile(r"\.claude/"), ".claude/"),
    (re.compile(r"\.opencode/"), ".opencode/"),
    (re.compile(r"\.codex/"), ".codex/"),
    (re.compile(r"\bcodex exec\b"), "codex exec"),
    (re.compile(r"\bopencode run\b"), "opencode run"),
    (re.compile(r"\bmcp__[A-Za-z0-9_]+"), "mcp__*"),
    # 自然语言点名宿主（体检 M2）：字面 token 黑名单抓不到「Claude Code / Qoder」这类正文措辞。
    # 大小写敏感是有意的——CSS 的 `cursor:pointer` 不能算命中。
    (re.compile(r"\bClaude Code\b"), "Claude Code"),
    (re.compile(r"\bQoder\b"), "Qoder"),
    (re.compile(r"\bCodex\b"), "Codex"),
    (re.compile(r"\bOpenCode\b"), "OpenCode"),
)


# 安装器按宿主分腿，点名宿主是它的职责（各宿主 flag 仍应下沉 adapters，见体检 M2 未完成项）
HOST_NEUTRAL_ALLOW = ("skills/set-kai-mode-home/", "skills/set-kai-mode/references/host-install.md", "skills/set-kai-mode/agents/")


def host_exemptions(root: str):
    """逐行宿主 token 豁免：只读收编件的显式登记清单（path+line+token+reason）。

    清单不存在或字段不齐时不放行；全局零命中判据不变。
    """
    p = os.path.join(root, "skills", "diagram-design", "references", "host-exempt.json")
    if not os.path.isfile(p):
        return {}
    try:
        with open(p, encoding="utf-8") as f:
            cfg = json.load(f)
        result = {}
        for item in cfg.get("items") or []:
            rel = str(item.get("path") or "").replace("\\", "/")
            if not rel.startswith("skills/diagram-design/") or not item.get("reason"):
                continue
            labels = item.get("tokens") or []
            for label in labels:
                result[(rel, int(item.get("line")), str(label))] = item["reason"]
        return result
    except (OSError, ValueError, TypeError):
        return {}


# 角色提示词指纹注释解析正则（落点对照门与自发现共用，只扫一次）。
KAI_ROLE_FP_RE = re.compile(r"<!--\s*kai-role\s+(.*?)\s*-->")


# 退役的总结标签「家族」——不只两串精确串，同族变体也算退役：
# 「待拍板：无」／「待拍板（无则写…）」／「做完了：」／「还差什么：」／旧标题式。
# 「等你拍板：」是现行措辞，不算；日报的「待拍板」段与正文里的「待拍板项」是另一件东西，排除。
RETIRED_SUMMARY_RE = re.compile(
    r"结果总结｜只看这里"
    r"|结果总结规则"
    r"|(?<!等)待拍板(?![」项])"
    r"|(?<!等)做完了："
    r"|(?<!等)还差什么："
    r"|要你拍(?!板)"
    r"|不用你管"
)


# 真正的表情（不含 → ≤ 这类箭头与数学符号）
EMOJI_RE = re.compile("[☀-➿⬀-⯿️🀀-🫿]")


# ── 21 frontmatter YAML 形状（skills / agents）：不引 PyYAML，只拦最常见的粘连 ──
YAML_RESERVED_START = ("@", "`")


# ── 28 命令面覆盖：技能正文 ```bash 块里声明要跑的命令，必须在它自己的 allowed-tools 里 ──
CMD_FENCE_RE = re.compile(r"^```[ \t]*(?:bash|sh|shell|console)[ \t]*\n(.*?)^```", re.S | re.M)


CMD_LEAD_RE = re.compile(r"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*([A-Za-z][A-Za-z0-9._-]{1,24})\b")


CMD_SKIP_WORDS = {"cd", "export", "set", "echo", "if", "then", "else", "elif", "for", "while",
                  "do", "done", "true", "false", "source", "exit", "test", "and", "or"}


CMD_PREFIX_WORDS = {"command", "sudo", "time", "env", "nohup", "npx"}


BUDGETS = (  # 层 → (glob 列表, 上限字节)。与项目仓治理体量的上限同尺，项目可更严、不可更松
    ("AGENTS.md", ("AGENTS.md",), 12 * 1024),
    ("适配说明", ("adapters/*.md",), 16 * 1024),
    ("安装面 SKILL.md", ("*/skills/*/SKILL.md", "skills/*/SKILL.md"), 40 * 1024),
    ("技能内其它 md", ("*/skills/**/*.md", "skills/**/*.md"), 64 * 1024),
)


# ── 指针可解析性（2026-10-28 体检新增）：正文引用的仓内路径必须真实存在 ──────────
POINTER_PATH_RE = re.compile(
    r"^[A-Za-z0-9._][A-Za-z0-9._-]*(?:/[A-Za-z0-9._-]+)*\.(?:md|py|json|ya?ml|txt|ps1|vbs|sh|bat|cmd|cfg|ini)$")


PY_SCRIPT_RE = re.compile(r"\bpython3?\s+((?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.py)")


PS1_SCRIPT_RE = re.compile(r"-File\s+((?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.ps1)")


FENCE_RE = re.compile(r"```[^\n]*\n(.*?)```", re.S)


BACKTICK_RE = re.compile(r"`([^`\n]+)`")


# 条件提及（路径在本仓不存在是正当的）：宿主侧落点、项目仓脚本、已知缺件
POINTER_ALLOW = {
    "loops/loop-protocol.md",       # 协议正本头部：项目仓旧镜像位（条件提及）
    ".ai/kai-mode.project.json",    # 项目侧配置实例，不进本仓
    "set-kai-mode-home/scripts/issue-guard.py",  # adapters 按「宿主技能目录」相对引用，装机后存在
    # 宿主侧落点：adapters 描述的是装到宿主机器上的文件，本仓没有
    ".claude/settings.json",
    ".claude/agents/Explore.md",   # 子代理模板：装到项目 agent 目录后才存在
    ".claude/agents/Plan.md",
    ".claude/agents/general-purpose.md",
    ".qoder-plugin/plugin.json",
    ".qoder/scheduled_tasks.json",
    # 项目仓脚本：技能正文明写「脚本在项目仓」，框架仓不提供
    "scripts/env-doctor.py",
    "scripts/framework-gate.py",
    "scripts/ready.py",
    "scripts/main-tree-residue-census.py",
    # 已知缺件（体检 H3）：量具只住项目仓，协议已降级为「约定（无门）」
    "scripts/inflight-budget.py",
}


# ── 角色层（ADR-0033）：正本／皮肤／宿主投影 ────────────────────────────────
def _load_rolelib(root: str):
    """按路径加载 scripts/rolelib.py：与 render-roles.py 共用同一套判据，不写第二份。"""
    import importlib.util
    p = os.path.join(root, "scripts", "rolelib.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_rolelib", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _safe_rel(value) -> bool:
    """落点必须留在目标仓内：非空、相对、不含 ..。"""
    if not isinstance(value, str) or not value.strip():
        return False
    norm = value.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return False
    return ".." not in norm.split("/")


def canon_scan(root):
    """扫判据归属：返回 (hits, scanned, err)。hits 逐条 (relf, lineno, kind, term)。
    与 chk_canon 共用同一把尺——`--list-retired` 打印的就是门自己会红的那些条，
    不是另写一份 grep（两份尺必然漂）。"""
    path = os.path.join(root, CANON_REL)
    if not os.path.isfile(path):
        return [], 0, f"缺件：{CANON_REL}（判据归属表正本）"
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [], 0, f"{CANON_REL} 读不出来：{exc!r}"
    retired = cfg.get("retired_terms") or []
    exempt = tuple(cfg.get("exempt") or ())
    keys = cfg.get("canon_keys") or []
    # 口径面比通用文本面宽：手册 .html/.js 与看板 .sql 注释也是人读的活文案。
    exts = tuple(cfg.get("canon_text_ext") or TEXT_EXT)
    files = []
    for rel in cfg.get("scan_roots") or []:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirs, names in os.walk(p):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache")]
                for fn in names:
                    if fn.endswith(exts):
                        files.append(os.path.join(dirpath, fn))
    hits, scanned = [], 0
    for fp in files:
        relf = os.path.relpath(fp, root).replace("\\", "/")
        if any(relf.startswith(e) for e in exempt):
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        for i, ln in enumerate(text.splitlines(), 1):
            if "canon:allow-retired" in ln:
                continue  # 显式声明某词已退役的那一行，豁免
            for term in retired:
                if term in ln:
                    hits.append((relf, i, "退役词", term))
            for ck in keys:
                if relf == ck.get("home"):
                    continue
                if not any(relf.startswith(x) for x in (ck.get("forbidden") or [])):
                    continue
                try:
                    if re.search(ck["pattern"], ln):
                        hits.append((relf, i, "平行正本", f"{ck['key']}（家={ck['home']}）"))
                except re.error:
                    hits.append((relf, i, "判据键正则非法", str(ck.get("key"))))
    return hits, scanned, None


def load_magpie_sync():
    """import 本仓的 magpie-sync（注册表口径只有它一份）。"""
    if not os.path.isfile(MAGPIE_SYNC):
        return None
    spec = importlib.util.spec_from_file_location("kai_mode_magpie_sync", MAGPIE_SYNC)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_frontmatter(path: str):
    """返回 (顶层键顺序, name 值, 错误)：只认顶层 `key:`，缩进块（sources/description）不算键。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None, "没有 frontmatter"
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, None, "frontmatter 没闭合"
    keys, name = [], None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        keys.append(key)
        if key == "name":
            name = val.strip().strip('"').strip("'")
    return keys, name, None


def registry(root, ms):
    """注册表读不出来就返回 (None, 说明)，不抛。"""
    if ms is None:
        return None, "magpie-sync 读不出来"
    data, err = ms.read_skill_registry(root)
    if err:
        return None, err
    if data is None:
        return None, "注册表不存在"
    return data, None
