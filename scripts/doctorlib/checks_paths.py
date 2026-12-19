#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路径与引用：machine-path、broken-link、pointer-targets、tracked-cache、gitattributes、decoupling-gate、host-neutral。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403


def _dead_sources(root: str, rel: str, skill_dir: str, text: str) -> tuple:
    """sources[].resource 里的路径必须指向随装件（本技能自己的文件或 skills/<名>/…）。
    不含 "/" 或含空白的条目是自然语言引用（项目配置字段、票源、上游出处），不判路径。
    只校 install:auto 的技能：manual 件本来就不随装，它的 sources 指向框架仓文档是设计内。"""
    bad, checked = [], 0
    for m in RESOURCE_RE.finditer(text):
        res = m.group(1).strip()
        if "/" not in res or any(ch.isspace() for ch in res):
            continue  # 自然语言引用（项目配置字段、票源、上游出处）不判路径；路径项不含空白
        for variant in _expand_braces(res.split("#", 1)[0]):
            checked += 1
            if variant.startswith("skills/"):
                p = os.path.join(root, *variant.split("/"))
            else:
                p = os.path.join(skill_dir, *variant.split("/"))
            if not os.path.exists(p):
                bad.append(f"{rel}/SKILL.md sources → {variant}")
    return bad, checked


def _decouple_whitelisted(rel: str) -> bool:
    """解耦门白名单（仓内相对路径、正斜杠）：docs/adr（出处注记区）、_superseded/ 归档、
    缓存产物、本门自己的测试 fixture（scripts/tests/；当前扫描面不含 scripts/，这条防扫描面日后扩大）。"""
    segs = rel.split("/")
    if rel.endswith(".pyc") or "__pycache__" in segs or ".pytest_cache" in segs:
        return True
    if "_superseded" in segs[:-1]:  # 归档目录（仓根或任意层级）不算正本
        return True
    if any(segs[i] == "docs" and segs[i + 1] == "adr" for i in range(len(segs) - 1)):
        return True
    return rel.startswith("scripts/tests/")


def _expand_braces(value: str) -> list:
    m = BRACE_RE.search(value)
    if not m:
        return [value]
    out = []
    for alt in m.group(1).split(","):
        out.extend(_expand_braces(value[:m.start()] + alt.strip() + value[m.end():]))
    return out


def _in_git_repo(root):
    """linked worktree 的 .git 是文件不是目录——isdir 会误判；以 git rev-parse 为准（体检 M6）。"""
    try:
        p = subprocess.run(["git", "-C", root, "rev-parse", "--git-dir"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return p.returncode == 0
    except (OSError, ValueError):
        return False


def _is_tracked_handoff_flow(path):
    """本仓 handoff/ 里被跟踪的文件，哪些算开发流水（GitHub 上不该看见）。"""
    if not path.startswith("handoff/"):
        return False
    parts = path.split("/")
    if any(HANDOFF_MONTH_SEGMENT_RE.match(seg) for seg in parts[1:-1]):
        return True                              # 住在日期目录里的，连 .gitkeep 一起
    if SCAFFOLD_HANDOFF_SOURCE_RE.match(path):
        return False                             # 四件规范／模板＝init-project 的骨架源
    if parts[-1] == ".gitkeep":
        return len(parts) > 4                    # 槽位与看板状态目录之外的占位
    return True                                  # 其余（看板工单等）


def _template_models_problems(tpl, personas=()) -> list:
    """schema 3/4 配置模板的 models 子检查（ADR-0008 D3）：只许 {_note, agents}；
    `agents.<人格>.model` 只许 null（框架不写死模型）；键集与盘上人格双向一致。
    models 段已被移除（schema 4+），只检查当它存在时。"""
    problems = []
    models = tpl.get("models")
    if not models:
        return []  # models 段已退役，不报错
    if not isinstance(models, dict):
        return ["models 段不是对象（模型配置必须有家）"]
    for k in ("tiers", "default", "roles"):
        if k in models:
            problems.append(f"models.{k} 已退役（六档词表已退役，ADR-0008 D3）——模型只按人格配")
    extra = sorted(k for k in models if k not in ("_note", "agents"))
    if extra:
        problems.append(f"models 多余键 {', '.join(extra)}（只许 _note/agents）")
    agents = models.get("agents")
    if not isinstance(agents, dict):
        problems.append("models.agents 缺失或不是对象")
        return problems
    for name, spec in sorted(agents.items()):
        if not isinstance(spec, dict):
            problems.append(f"models.agents.{name} 不是对象")
            continue
        junk = sorted(k for k in spec if k != "model")
        if junk:
            problems.append(f"models.agents.{name} 多余键 {', '.join(junk)}（只许 model）")
        if "model" not in spec:
            problems.append(f"models.agents.{name} 缺 model（写 null = 宿主默认）")
        elif spec["model"] is not None:
            problems.append(f"models.agents.{name}.model={spec['model']!r}（模板只许 null：框架不写死模型）")
    if personas:
        missing = sorted(set(personas) - set(agents))
        ghost = sorted(set(agents) - set(personas))
        if missing:
            problems.append(f"models.agents 缺人格：{', '.join(missing)}")
        if ghost:
            problems.append(f"models.agents 有盘上不存在的人格：{', '.join(ghost)}")
    return problems


def _tracked_dev_records(root, paths):
    """返回 git 跟踪文件里属于「开发期间数据」的那些：缓存／运行产物 + 本仓 handoff 流水。"""
    roots = tuple(d + "/" for d in TRACKED_DATA_ROOT_DIRS)
    has_layout = os.path.isfile(os.path.join(root, *LAYOUT_REL.split("/")))
    out = []
    for x in paths:
        path = x.replace("\\", "/")
        if (path.endswith(TRACKED_DATA_SUFFIXES)
                or any(seg in TRACKED_DATA_DIRS for seg in path.split("/"))
                or path.startswith(roots)):
            out.append(x)
        elif has_layout and _is_tracked_handoff_flow(path):
            out.append(x)
    return out


def chk_broken_link(root, ms):
    """07 SKILL.md 里的相对 markdown 链接 + sources 随装件路径，指向的东西不存在 ⇒ 红。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    broken, scanned, res_checked = [], 0, 0
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        md = os.path.join(root, *rel.split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue
        scanned += 1
        with open(md, encoding="utf-8") as f:
            text = f.read()
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "/")):
                continue
            if re.match(r"^[A-Za-z]:[\\/]", target):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(md), *target.split("/")))
            if not os.path.exists(resolved):
                broken.append(f"{rel}/SKILL.md → {target}")
        if str(entry.get("install") or "") == "auto":
            dead, n = _dead_sources(root, rel, os.path.join(root, *rel.split("/")), text)
            broken.extend(dead)
            res_checked += n
    if broken:
        return "fail", "；".join(broken[:6]) + (f"（共 {len(broken)} 处）" if len(broken) > 6 else "")
    return "ok", f"{scanned} 份 SKILL.md 的相对链接都在；sources 随装件路径 {res_checked} 条都在"


def _load_project_aliases(path: str) -> tuple:
    """读项目别名桥（manifests/project-aliases.json，ADR-0049 D9）。返回 (aliases, note)：
    aliases = {"legacy": [按长度降序的旧名], "data_face": {仓内相对路径: {count, class, reason}}}。
    读不到或结构不对返回 (None, 说明)，由调用方判红——解耦门依赖这张表提供项目 legacy 名，缺表不能静默放行。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None, f"{DECOUPLE_ALIAS_REL} 不在，项目 legacy 名未纳入扫描", False
    except (OSError, ValueError) as exc:
        return None, f"{DECOUPLE_ALIAS_REL} 读不了或不是合法 JSON：{exc}", True
    if data.get("schema") != "kai-project-aliases/1":
        return None, f"{DECOUPLE_ALIAS_REL} schema={data.get('schema')!r}，期望 kai-project-aliases/1", True
    legacy, face = [], {}
    for proj in data.get("projects") or []:
        for name in proj.get("legacy") or []:
            if isinstance(name, str) and name and name not in legacy:
                legacy.append(name)
        for item in proj.get("data_face") or []:
            rel = item.get("file")
            if not isinstance(rel, str) or not rel:
                continue
            face[rel] = {"count": int(item.get("count") or 0),
                         "class": item.get("class") or "",
                         "reason": item.get("reason") or ""}
    legacy.sort(key=len, reverse=True)  # 长名先匹配：长名命中不再报被它包含的短名
    return {"legacy": legacy, "data_face": face}, "", False


def chk_decoupling(root, ms):
    """14 解耦门（ADR-0004「代价与迁移」/ ADR-0049 D6+D9）：core/ board/ intake/ ops/ templates/ roles/ 的文本文件里
    不许有静态项目硬路径（.ai/router、.ai/tasks、docs/artifacts/adrs、.ai/scope），也不许出现别名表登记的项目 legacy 名。
    legacy 名只在 manifests/project-aliases.json 的 data_face 按条数登记过的文件里合法：登记数与实际命中数不等即红
    （多 = 未登记命中，少 = 僵尸豁免），每条登记必带理由。白名单：docs/adr（出处注记）、_superseded/、缓存产物、
    本门测试 fixture；配置模板本体只对 .ai/scope 豁免（字段采样值是硬路径的合法新家），其余模式照扫。
    子检查：配置模板 schema==3/4 时，models 段只许按人格配、值只许 null（ADR-0008 D3）。"""
    alias, alias_note, alias_fatal = _load_project_aliases(
        os.path.join(root, *DECOUPLE_ALIAS_REL.split("/")))
    legacy = alias["legacy"] if alias else []
    legacy_set = set(legacy)
    face = alias["data_face"] if alias else {}
    bases = [os.path.join(root, d) for d in DECOUPLE_DIRS if os.path.isdir(os.path.join(root, d))]
    if not bases:
        return "skip", "没有插件目录或 templates/（不适用）"
    hits, scanned = [], 0
    for base in bases:
        for b, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache", ".retired")]
            for fn in sorted(files):
                if not fn.lower().endswith(DECOUPLE_EXT):
                    continue
                p = os.path.join(b, fn)
                rel = os.path.relpath(p, root).replace("\\", "/")
                if _decouple_whitelisted(rel):
                    continue
                scanned += 1
                pats = [x for x in list(DECOUPLE_PATTERNS) + legacy
                        if rel != CONFIG_TEMPLATE_REL or x not in CONFIG_TEMPLATE_EXEMPT]
                try:
                    with open(p, encoding="utf-8") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                for i, line in enumerate(lines, 1):
                    # 票号前缀（旧名#数字）是既成事实、不可重编，属结构自证豁免：
                    # 先把它们抠掉再判，免得上线改名后票号还得靠 data_face 挂着（ADR-0049 D9）
                    probe = line
                    for x in legacy:
                        probe = re.sub(re.escape(x) + r"#\d+", "", probe, flags=re.IGNORECASE)
                    # legacy 名按大小写不敏感比对（任意大小写组合都算命中）：
                    # 大小写不能当遮羞布，与 rename-project.py 的 scan_text 同口径。
                    # 静态硬路径仍按字面量比对（路径本身大小写敏感）。
                    matched = [x for x in pats
                               if (x.lower() in probe.lower() if x in legacy_set else x in line)]
                    # 长模式命中就不再报被它包含的短模式
                    matched = [x for x in matched if not any(x != y and x in y for y in matched)]
                    hits.extend((rel, i, x) for x in matched)
    static_hits = [h for h in hits if h[2] not in legacy_set]
    legacy_hits = [h for h in hits if h[2] in legacy_set]
    counted = {}
    for rel, _i, _x in legacy_hits:
        counted[rel] = counted.get(rel, 0) + 1
    problems = []
    if alias_fatal:  # 表在场却坏了：有人正在改坏它，判红；表整个不在由 project-aliases 判据兜
        problems.append(alias_note)
    if static_hits:
        head = "；".join(f"{r}:{i}:{x}" for r, i, x in static_hits[:6])
        more = f"（共 {len(static_hits)} 处）" if len(static_hits) > 6 else ""
        problems.append(f"硬路径残留：{head}{more}")
    unregistered = [h for h in legacy_hits if h[0] not in face]
    if unregistered:
        head = "；".join(f"{r}:{i}:{x}" for r, i, x in unregistered[:6])
        more = f"（共 {len(unregistered)} 处）" if len(unregistered) > 6 else ""
        problems.append(f"项目 legacy 名落在未登记文件（先改读项目配置实例字段，或在 {DECOUPLE_ALIAS_REL} 的 data_face 登记并写理由）：{head}{more}")
    drifted = {r: (face[r]["count"], n) for r, n in counted.items()
               if r in face and face[r]["count"] != n}
    if drifted:
        head = "；".join(f"{r} 登记 {a} 实际 {b}" for r, (a, b) in sorted(drifted.items()))
        problems.append(f"别名表条数对不上（多 = 未登记命中，少 = 僵尸豁免，两边都要清零）：{head}")
    zombie = {r: v["count"] for r, v in face.items() if v["count"] and r not in counted}
    if zombie:
        problems.append("僵尸豁免（文件里已无该名，台账还留着）：" +
                        "；".join(f"{r}:{n} 处" for r, n in sorted(zombie.items())))
    reasonless = [r for r, v in face.items() if not (v.get("reason") or "").strip()]
    if reasonless:
        problems.append(f"data_face 登记缺理由（ADR-0049 W5 要求逐条理由）：{'、'.join(sorted(reasonless))}")
    tpl_note = ""
    tpl_path = os.path.join(root, *CONFIG_TEMPLATE_REL.split("/"))
    if os.path.isfile(tpl_path):
        try:
            with open(tpl_path, encoding="utf-8") as f:
                tpl = json.load(f)
        except (OSError, ValueError) as exc:
            problems.append(f"{CONFIG_TEMPLATE_REL} 不是合法 JSON：{exc}")
        else:
            if tpl.get("schema") in (3, 4):
                problems.extend(_template_models_problems(tpl))
            else:
                tpl_note = f"；配置模板 schema={tpl.get('schema')!r}，models 子检查只对 schema 3/4 生效"
    else:
        tpl_note = "；配置模板不在，models 子检查跳过"
    if problems:
        return "fail", "；".join(problems) + "。" + DECOUPLE_FIX
    detail = (f"{'/'.join(DECOUPLE_DIRS)} 扫了 {scanned} 份文本文件，静态硬路径 0 命中；"
              f"项目 legacy 名 {len(legacy_hits)} 处 / {len(counted)} 份文件与 {DECOUPLE_ALIAS_REL} "
              f"data_face 逐条对上（登记 {len(face)} 份、各带理由）；"
              f"配置模板 models 只按人格配、无模型 slug{tpl_note}")
    if alias is None:
        detail += f"；注：{alias_note}，由 project-aliases 判据兜"
    return "ok", detail


def chk_gitattributes(root, ms):
    """09 .gitattributes 里要有 `*.bat text eol=crlf`（.bat 落回 LF 会让 cmd 直接崩）。"""
    path = os.path.join(root, ".gitattributes")
    if not os.path.isfile(path):
        return "fail", f"没有 .gitattributes：{path}"
    with open(path, encoding="utf-8") as f:
        lines = [l.strip() for l in f.read().splitlines()]
    want = "*.bat text eol=crlf"
    if want in lines:
        return "ok", f".gitattributes 有 `{want}`"
    near = [l for l in lines if l.startswith("*.bat")]
    return "fail", f".gitattributes 缺 `{want}`（现有：{near or '无 *.bat 行'}）"


def chk_host_neutral(root: str, ms):
    """宿主专有 token 不许进 skills/ loops/ agents/：那些细节归 adapters/<宿主>.md。
    需要保留的说明行写 `canon:allow-host`。

    扫描面声明（#109，2026-12-18）：只扫 HOST_NEUTRAL_DIRS 下 TEXT_EXT 文本文件
    （commands/ 豁免、HOST_NEUTRAL_ALLOW 目录豁免、逐行 canon:allow-host 豁免、
    diagram-design 的 references/host-exempt.json 登记豁免）；token 清单见
    doctorlib/common.py 的 HOST_TOKENS（环境变量与路径形态 + 大小写敏感的
    自然语言宿主专名）。README、模型名（如 GPT）等不在此门扫描面内——GPT 靠
    cast-route 行内 canon:allow-host 豁免，不是被扫后放行。本门绿只证明扫描面
    内零命中，不得读成「全仓已证宿主中立」（ADR-0072 D1 的证明范围以此为准）。"""
    hits, scanned = [], 0
    host_exempt = host_exemptions(root)
    for d in HOST_NEUTRAL_DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for b, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache", "commands")]
            for fn in sorted(files):
                if not fn.lower().endswith(TEXT_EXT):
                    continue
                p = os.path.join(b, fn)
                rel = os.path.relpath(p, root).replace("\\", "/")
                if rel.startswith(HOST_NEUTRAL_ALLOW) or rel.endswith("references/host-exempt.json"):
                    continue
                try:
                    with open(p, encoding="utf-8") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                scanned += 1
                for i, line in enumerate(lines, 1):
                    if "canon:allow-host" in line:
                        continue
                    for rx, label in HOST_TOKENS:
                        if rx.search(line):
                            if (rel, i, label) in host_exempt:
                                continue
                            hits.append(f"{rel}:{i}:{label}")
    if hits:
        return "fail", ("宿主专有 token 进正本： " + "；".join(hits[:6])
                        + ("（共 %d 处）" % len(hits) if len(hits) > 6 else "")
                        + "。修法：宿主细节移入 adapters/<宿主>.md，本处留指针")
    return "ok", f"插件目录（commands/ 是宿主面，豁免）扫了 {scanned} 份文本文件，宿主专有 token 0 命中"


def chk_machine_path(root, ms):
    """06 技能正文/脚本里的机器绝对路径 ⇒ 红。
    豁免三种（都不放行真实机器路径以外的误伤）：
      · 该行有 `# doctor:allow-machine-path` 标记
      · 该文件在仓根 `doctor.allowlist.json` 里（没有这个文件就不建）
      · 该行是用法例句（例/示例/example）或转义字面量（`"D:\\\\"` 这种，不是路径）"""
    allow_path = os.path.join(root, "doctor.allowlist.json")
    allow_files = set()
    if os.path.isfile(allow_path):
        try:
            with open(allow_path, encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("files") if isinstance(data, dict) else data
            allow_files = {str(x).replace("\\", "/") for x in (raw or [])}
        except (OSError, ValueError):
            allow_files = set()
    # 2026-10-28：扫描面从根 skills/ 扩到插件 skills×5 ＋ templates/adapters/manifests。
    # 旧扫描面在本仓只含一个 .vbs（不在 TEXT_EXT）——循环 0 次执行、构造性恒绿（体检 H5）。
    scan_roots = [os.path.join(root, "skills"), os.path.join(root, "apps", "skills")]
    # 2026-12-15 迁移后正本为顶层 skills/：插件技能已搬入，保留 board（阶段4未搬）
    # 与 studio/engine/ops/intake/dna（阶段3已搬空）作回落。
    scan_roots += [os.path.join(root, p, "skills") for p in ("board", "studio", "engine", "ops", "intake", "dna")]
    scan_roots += [os.path.join(root, d) for d in ("templates", "adapters", "manifests")]
    scan_roots = [d for d in scan_roots if os.path.isdir(d)]
    if not scan_roots:
        return "skip", "没有 skills/ 目录"
    scan_files = []
    for skills_dir in scan_roots:
        for base, dirs, files in os.walk(skills_dir):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".retired")]
            scan_files.extend(os.path.join(base, fn) for fn in files if fn.lower().endswith(TEXT_EXT))
    hits, exempt = [], []
    for p in scan_files:
        rel = os.path.relpath(p, root).replace("\\", "/")
        if rel in allow_files:
            exempt.append(f"{rel}（allowlist）")
            continue
        try:
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for i, line in enumerate(lines, 1):
            if ALLOW_MARK in line:
                continue
            real, escaped = [], False
            for rx, kind in MACHINE_RE:
                for m in rx.finditer(line):
                    # 转义字面量＝`"D:\\"` 这种描述转义本身的写法；`Path("D:\\data")` 是真硬编码，
                    # 早期版本只要盘符后跟反斜杠就放行，等于给真路径开了后门（体检 M8）。
                    if kind == "drive" and line.startswith("\\\\", m.end()):
                        if line[m.end() + 2:].strip()[:1] in ("", '"', "'", ")"):
                            escaped = True
                            continue
                    real.append(m)
            if real:
                if EXAMPLE_RE.search(line):
                    exempt.append(f"{rel}:{i}（用法例句）")
                else:
                    hits.append(f"{rel}:{i}：{line.strip()[:80]}")
            elif escaped:
                exempt.append(f"{rel}:{i}（转义字面量）")
    if not scan_files:
        return "fail", "扫描面为空（0 个文件被量）——machine-path 的尺是瞎的，先修扫描面"
    if hits:
        return "fail", "；".join(hits[:6]) + (f"（共 {len(hits)} 处）" if len(hits) > 6 else "")
    tail = f"，豁免 {len(exempt)} 处" if exempt else ""
    return "ok", f"没有机器绝对路径（量了 {len(scan_files)} 个文件{tail}）"


def chk_pointer_targets(root, ms):
    """?? 正文（md）里的仓内路径指针必须可解析——反引号路径与 bash 块里的脚本路径都要真实存在。
    broken-link 只查 markdown 链接与 sources；反引号与代码块里的死命令（体检 H3/H8/H12 类）此前全放行。
    三级解析：仓根 → 所在文件目录 → 上一级目录（references/ 内引用技能目录件）。
    含 <占位>/~/*/http 的 token 与 docs/adr、docs/design、handoff（历史与前瞻）豁免。
    ReferenceKind 分类：docs/canon.json 的 runtime_roots 下只校验根与路径形状；
    其余 token 仍按 source 严格判存在。generated 由 producer 存在性校验（当前无声明时不放行）。"""
    canon_path = os.path.join(root, CANON_REL)
    if not os.path.isfile(canon_path):
        return "skip", "缺 canon.json（扫描面无从派生）"
    try:
        with open(canon_path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return "skip", "canon.json 读不出来"
    exempt = tuple(cfg.get("exempt") or ()) + ("docs/design",)
    pointer_exempt_path = os.path.join(root, "skills", "diagram-design", "references", "pointer-exempt.json")
    repo_only = set()
    if os.path.isfile(pointer_exempt_path):
        try:
            with open(pointer_exempt_path, encoding="utf-8") as f:
                pcfg = json.load(f)
            for item in pcfg.get("items") or []:
                tok = str(item.get("path") or "").strip()
                if (tok and item.get("source") and item.get("reason")
                        and "/" in tok and not any(c in tok for c in "<>*~$")):
                    repo_only.add(tok)
        except (OSError, ValueError):
            repo_only = set()
    runtime_roots = tuple(cfg.get("runtime_roots") or ())
    files = []
    for rel in cfg.get("scan_roots") or []:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirs, names in os.walk(p):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache", ".retired")]
                files.extend(os.path.join(dirpath, fn) for fn in names if fn.endswith(".md"))
    missing, scanned, runtime_hits = [], 0, 0
    for fp in files:
        relf = os.path.relpath(fp, root).replace("\\", "/")
        if any(relf == e or relf.startswith(e.rstrip("/") + "/") for e in exempt):
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        # `.coding/` 是运行期目录（gitignore，永不进仓）：指向它的指针不可能是仓内文件，
        # 指过去是「让读的人去自己的仓里找」，不是死链。
        tokens = {m.group(1).strip() for m in BACKTICK_RE.finditer(text)
                  if not m.group(1).strip().startswith(".coding/")}
        for fb in FENCE_RE.finditer(text):
            for line in fb.group(1).splitlines():
                for rx in (PY_SCRIPT_RE, PS1_SCRIPT_RE):
                    tokens.update(m.group(1) for m in rx.finditer(line))
        base_dir = os.path.dirname(fp)
        bases = (root, base_dir, os.path.dirname(base_dir))
        for tok in sorted(tokens):
            if (tok in POINTER_ALLOW or tok.startswith("paths.")  # 配置键（paths.state_dir/…），不是仓内文件
                    or "/" not in tok or any(c in tok for c in "<>*~${(")):
                continue
            if tok in repo_only and relf.startswith("skills/diagram-design/"):
                continue
            if (relf.startswith("skills/diagram-design/references/presets/")
                    and (tok.startswith("references/") or tok in {"scripts/self_check.py", "scripts/verify-contrast.py"})):
                # preset 是完整 style-guide 快照，其相对链接按安装根目录写；
                # 判据的上一级目录基址只到 references/，所以这里按技能根目录再解一次。
                skill_root = os.path.join(root, "skills", "diagram-design")
                if os.path.isfile(os.path.join(skill_root, *tok.split("/"))):
                    continue
            if not POINTER_PATH_RE.match(tok):
                continue
            if any(tok == r or tok.startswith(r.rstrip("/") + "/") for r in runtime_roots):
                runtime_hits += 1
                continue
            if any(os.path.isfile(os.path.join(b, *tok.split("/"))) for b in bases):
                continue
            missing.append(f"{relf} → {tok}")
    if missing:
        uniq = sorted(set(missing))
        return "fail", "指针断了：" + "；".join(uniq[:6]) + (f"（共 {len(uniq)} 处）" if len(uniq) > 6 else "")
    if scanned == 0:
        return "skip", "扫描面为空"
    detail = f"{scanned} 份正文的仓内路径指针都可解析"
    if runtime_hits:
        detail += f"（runtime {runtime_hits} 处按根与形状核验）"
    return "ok", detail


def chk_tracked_cache(root, ms):
    """08 git 跟踪的文件里出现缓存、运行数据或本仓开发流水 ⇒ 红。"""
    if not _in_git_repo(root):
        return "skip", "不是 git 仓（不适用）"
    try:
        p = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return "skip", f"git 不可用：{exc}"
    if p.returncode != 0:
        return "skip", "git ls-files 失败（不适用）"
    bad = _tracked_dev_records(root, p.stdout.splitlines())
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", "git 跟踪的文件里没有缓存/运行数据/开发流水"
