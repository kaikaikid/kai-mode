#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装面与打包边界：package-layout、config-instance、payload-refs、payload-budget、depth-publish。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403
from .common import _safe_rel  # noqa: F401


def _cfg_leaves(node, prefix=""):
    out = set()
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_") or k == "schema":
                continue
            p = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict) and v:
                out |= _cfg_leaves(v, p)
            elif isinstance(v, list) and v and isinstance(v[0], dict):
                out |= {f"{p}.{kk}" for kk in v[0] if not str(kk).startswith("_")}
            else:
                out.add(p)
    return out


def _cfg_values(node, prefix=""):
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_"):
                continue
            p = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)):
                out.extend(_cfg_values(v, p))
            else:
                out.append((p, v))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            p = f"{prefix}[{i}]"
            if isinstance(v, (dict, list)):
                out.extend(_cfg_values(v, p))
            else:
                out.append((p, v))
    return out


def _framework_url_rx(root: str):
    """框架仓 URL 的匹配式从插件源派生（owner + name），换组织不用改代码（体检 L9）。
    registry.json 是唯一源；旧仓没有 owner/name 时才回落到市场清单。"""
    owner = name = None
    try:
        with open(os.path.join(root, "registry.json"), encoding="utf-8") as f:
            reg = json.load(f)
        if isinstance(reg, dict):
            owner = (reg.get("owner") or {}).get("name") if isinstance(reg.get("owner"), dict) else None
            name = reg.get("name")
    except (OSError, ValueError):
        pass
    if not (isinstance(owner, str) and isinstance(name, str) and owner and name):
        try:
            with open(os.path.join(root, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            return None
        owner = (m.get("owner") or {}).get("name") if isinstance(m.get("owner"), dict) else None
        name = m.get("name")
    if not (isinstance(owner, str) and isinstance(name, str) and owner and name):
        return None
    return re.compile(r"github\.com/" + re.escape(owner) + r"/" + re.escape(name), re.IGNORECASE)


def chk_config_instance(root: str, ms):
    """26 配置实例零虚构值：实跑一次 init-project，生成的实例必须
    ①键集与模板一致 ②值里不留 <占位>（没问出来就 null）③不留机器绝对路径
    ④gates 里非 null 的键只能是问答过的门。模板没问的字段预置本仓的值 ⇒ 红。"""
    tpl_rel = os.path.join(root, *LAYOUT_REL.split("/"))
    if not os.path.isfile(tpl_rel):
        return "skip", f"没有 {LAYOUT_REL}（不适用）"
    try:
        with open(tpl_rel, encoding="utf-8") as f:
            layout = json.load(f)
        spec = layout["project_scaffold"]
        cfg_from = os.path.join(root, *spec["config"]["from"].split("/"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return "fail", f"{LAYOUT_REL} 读不出配置模板落点：{exc}"
    init_py = os.path.join(root, "scripts", "init-project.py")
    if not (os.path.isfile(cfg_from) and os.path.isfile(init_py)):
        return "skip", "没有配置模板或初始化器（不适用）"
    tmp = tempfile.mkdtemp(prefix="kai-doctor-cfg-")
    try:
        if subprocess.run(["git", "-C", tmp, "init", "-q"], capture_output=True).returncode != 0:
            return "skip", "git 不可用（不适用）"
        answers = {
            "project": "doctor-probe", "ticket_source": "github", "repo_slug": "probe/proj",
            "handoff_dir": "handoff", "ideas_dir": "ideas",
            "adr_dir": "docs/adr", "rules_dir": ".ai/rules", "host": "qoder", "finish_gate": "",
            "boom_summary_ticket": "", "agent_models": None, "push_policy": "workspace-local",
        }
        ans_file = os.path.join(tmp, "answers.json")
        with open(ans_file, "w", encoding="utf-8") as f:
            json.dump(answers, f, ensure_ascii=False)
        p = subprocess.run([sys.executable, init_py, "--repo", tmp, "--answers", ans_file],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        inst = os.path.join(tmp, *spec["config"]["to"].split("/"))
        if p.returncode != 0 or not os.path.isfile(inst):
            return "fail", "实跑 init-project 没生成实例（rc=%s）：%s" % (
                p.returncode, (p.stdout or p.stderr or "").strip()[:160])
        with open(cfg_from, encoding="utf-8") as f:
            tpl = json.load(f)
        with open(inst, encoding="utf-8") as f:
            got = json.load(f)
        problems = []
        tkeys, gkeys = _cfg_leaves(tpl), _cfg_leaves(got)
        if tkeys != gkeys:
            miss = sorted(tkeys - gkeys)
            extra = sorted(gkeys - tkeys)
            problems.append("键集不一致（模板缺 %s／实例多 %s）" % (miss[:4] or "无", extra[:4] or "无"))
        for k, v in _cfg_values(got):
            if isinstance(v, str) and "<" in v and ">" in v:
                problems.append(f"占位没答就落盘：{k}")
            elif isinstance(v, str) and MACHINE_PATH_RE.match(v):
                problems.append(f"机器绝对路径进了实例：{k}")
        fake = sorted(k.split(".")[-1] for k, v in _cfg_values(got.get("gates") or {})
                      if v not in (None,) and k.split(".")[-1] not in CFG_ASKED_GATES)
        if fake:
            problems.append("模板预置了没被问答的门：" + "、".join(fake[:5]))
        if problems:
            return "fail", "；".join(problems[:5]) + (f"（共 {len(problems)} 处）"
                                                    if len(problems) > 5 else "")
        gates_live = [k for k in (got.get("gates") or {}) if not k.startswith("_")]  # 注释键不算门
        return "ok", ("实跑生成实例通过：%d 个叶子键与模板一致，零占位、零机器路径；"
                      "gates %d 键里只有问答过的非 null" % (len(gkeys), len(gates_live)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def chk_package_layout(root: str, ms):
    """24 三层打包边界（ADR-0011）：本仓开发件不进宿主库，也不进项目骨架。
    静态查清单与安装面；有 scripts/init-project.py 就实跑一次，生成文件集合必须与清单逐件相等。"""
    path = os.path.join(root, *LAYOUT_REL.split("/"))
    if not os.path.isfile(path):
        return "skip", f"没有 {LAYOUT_REL}（旧仓不适用）"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"{LAYOUT_REL} 读不出：{exc}"
    if not isinstance(data, dict) or data.get("schema") != LAYOUT_SCHEMA:
        return "fail", f"{LAYOUT_REL} schema 不是 {LAYOUT_SCHEMA}"
    problems = []
    repo_only = data.get("repo_only")
    if (not isinstance(repo_only, list) or not repo_only
            or not all(isinstance(x, str) and x for x in repo_only)):
        problems.append("repo_only 必须是非空字符串数组")
    hp = data.get("host_payload") if isinstance(data.get("host_payload"), dict) else {}
    if hp.get("source") != "registry.json#plugins":
        problems.append("host_payload.source 必须指向 registry.json#plugins（名单不另抄一份）")
    dirs = hp.get("exclude_dirs")
    sufs = hp.get("exclude_suffixes")
    need_dirs = {"tests", "__pycache__", ".pytest_cache"}
    if not isinstance(dirs, list) or not need_dirs <= set(dirs):
        problems.append("host_payload.exclude_dirs 必须含 " + "／".join(sorted(need_dirs)))
    if not isinstance(sufs, list) or ".pyc" not in sufs:
        problems.append("host_payload.exclude_suffixes 必须含 .pyc")
    spec = data.get("project_scaffold") if isinstance(data.get("project_scaffold"), dict) else {}
    if not spec:
        problems.append("缺 project_scaffold")
    else:
        pp = spec.get("push_policy")
        if not (isinstance(pp, dict) and pp.get("from") and pp.get("to")):
            problems.append("缺 project_scaffold.push_policy（初始化必铺推送边界）")
        dr = spec.get("dual_repo")
        if not (isinstance(dr, dict) and dr.get("from") and dr.get("to")):
            problems.append("缺 project_scaffold.dual_repo（初始化必铺双仓库开发规范）")
        nm = spec.get("norms")
        if not (isinstance(nm, dict) and isinstance(nm.get("files"), dict) and nm["files"]):
            problems.append("缺 project_scaffold.norms.files（初始化必铺项目规范三件）")
    # 安装面实量：payload 不得含被排除的开发件（防安装器与清单脱钩）
    reg, reg_err = registry(root, ms) if ms is not None else (None, "magpie-sync 读不出来")
    if reg is None:
        problems.append(f"注册表不可用：{reg_err}")
    else:
        rules = ms.payload_rules(root)
        dirs_ex = set(rules.get("exclude_dirs") or ())
        suf_ex = tuple(rules.get("exclude_suffixes") or ())
        for entry in reg.get("skills") or []:
            if not isinstance(entry, dict) or entry.get("install") != "auto":
                continue
            rel = str(entry.get("path") or "")
            src = os.path.join(root, *rel.split("/")) if rel else ""
            if not src or not os.path.isdir(src):
                continue
            leaked = sorted(
                p for p in ms.payload_files(src, rules)
                if any(seg in dirs_ex for seg in p.split("/")[:-1]) or p.endswith(suf_ex)
            )
            if leaked:
                problems.append(
                    f"{entry.get('name')} 安装面混入开发件（清单排除没生效）：{'、'.join(leaked[:4])}")
    # 骨架源与落点
    cfg = spec.get("config") if isinstance(spec.get("config"), dict) else {}
    gloss = spec.get("glossary") if isinstance(spec.get("glossary"), dict) else {}
    ppol = spec.get("push_policy") if isinstance(spec.get("push_policy"), dict) else {}
    drep = spec.get("dual_repo") if isinstance(spec.get("dual_repo"), dict) else {}
    nrm = spec.get("norms") if isinstance(spec.get("norms"), dict) else {}
    nfiles = nrm.get("files") if isinstance(nrm.get("files"), dict) else {}
    hand = spec.get("handoff") if isinstance(spec.get("handoff"), dict) else {}
    sources = []
    for label, item in (("config", cfg), ("glossary", gloss),
                        ("push_policy", ppol), ("dual_repo", drep)):
        frm, to = item.get("from"), item.get("to")
        if not isinstance(frm, str) or not frm or not _safe_rel(to):
            problems.append(f"project_scaffold.{label} 的 from/to 不合法")
            continue
        sources.append(frm)
        if not os.path.isfile(os.path.join(root, *frm.split("/"))):
            problems.append(f"{label} 源件不存在：{frm}")
    for frm, to in nfiles.items():
        if not isinstance(to, str) or not _safe_rel(to):
            problems.append(f"project_scaffold.norms 落点不合法：{to!r}")
            continue
        sources.append(frm)
        if not os.path.isfile(os.path.join(root, *frm.split("/"))):
            problems.append(f"norms 源件不存在：{frm}")
    hand_files = hand.get("files") if isinstance(hand.get("files"), dict) else {}
    if not hand_files:
        problems.append("project_scaffold.handoff.files 必须是非空映射")
    for frm, to in hand_files.items():
        sources.append(frm)
        if not SCAFFOLD_HANDOFF_SOURCE_RE.match(frm):
            problems.append(f"交接骨架源越界（只许 README／看板 README／templates 模板）：{frm}")
        if not isinstance(to, str) or not to.startswith("handoff/") or not _safe_rel(to):
            problems.append(f"交接骨架落点必须留在 handoff/：{to!r}")
        if not os.path.isfile(os.path.join(root, *frm.split("/"))):
            problems.append(f"交接骨架源件不存在：{frm}")
    for frm in sources:
        if frm == "docs" or frm.startswith("docs/"):
            problems.append(f"骨架源件来自 docs/（本仓正本，不许复制）：{frm}")
    if not _safe_rel(spec.get("adr_dir")):
        problems.append("project_scaffold.adr_dir 必须是仓内相对路径")
    placeholder = spec.get("placeholder")
    if not isinstance(placeholder, str) or not placeholder:
        problems.append("project_scaffold.placeholder 必须是非空文件名")
    slots = hand.get("slots") if isinstance(hand.get("slots"), list) else []
    monthly = hand.get("monthly_slots") if isinstance(hand.get("monthly_slots"), list) else []
    board_slot = hand.get("board_slot")
    board_children = hand.get("board_children") if isinstance(hand.get("board_children"), list) else []
    if not slots:
        problems.append("handoff.slots 必须是非空数组")
    if board_slot not in slots:
        problems.append("handoff.board_slot 必须在 slots 里")
    if not board_children:
        problems.append("handoff.board_children 必须是非空数组")
    if set(monthly) | {board_slot} != set(slots):
        problems.append("handoff.monthly_slots ＋ board_slot 必须正好覆盖 slots")
    # repo_only 落地：被 git 跟踪的顶层项必须都在清单里，清单才算判据而不是描述
    if isinstance(repo_only, list) and repo_only and os.path.isdir(os.path.join(root, ".git")):
        try:
            gp = subprocess.run(["git", "-c", "core.quotepath=false", "-C", root, "ls-files"],
                                capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            gp = None
        if gp is not None and gp.returncode == 0:
            declared = {x.rstrip("/") for x in repo_only if isinstance(x, str)}
            tops = {ln.strip().strip('"').split("/")[0] for ln in gp.stdout.splitlines() if ln.strip()}
            missing = sorted(t for t in tops if t not in declared)
            if missing:
                problems.append("repo_only 漏登记被跟踪的顶层项：" + "、".join(missing[:8])
                                + (f"（共 {len(missing)} 项）" if len(missing) > 8 else ""))
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    # 实跑对账：生成面必须与清单逐件相等
    init = os.path.join(root, "scripts", "init-project.py")
    if not os.path.isfile(init):
        return "ok", "清单与安装面通过（没有 scripts/init-project.py，未实跑骨架）"
    with tempfile.TemporaryDirectory(prefix="kai-layout-") as tmp:
        target = os.path.join(tmp, "proj")
        os.makedirs(target)
        answers = {
            "project": "layout-probe", "ticket_source": "github", "repo_slug": "probe/probe",
            "handoff_dir": "handoff", "ideas_dir": "ideas",
            "adr_dir": spec["adr_dir"], "rules_dir": ".ai/rules", "host": "qoder",
            "finish_gate": "scripts/finish.py",
            "boom_summary_ticket": "", "agent_models": None, "push_policy": "workspace-local",
        }
        apath = os.path.join(tmp, "answers.json")
        with open(apath, "w", encoding="utf-8") as f:
            json.dump(answers, f, ensure_ascii=False)
        p = subprocess.run([sys.executable, init, "--repo", target, "--answers", apath],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=root)
        if p.returncode != 0:
            tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-2:]
            return "fail", f"init-project 实跑失败 rc={p.returncode}：{' '.join(tail)[:240]}"
        actual = set()
        for base, _d, files in os.walk(target):
            for fn in files:
                actual.add(os.path.relpath(os.path.join(base, fn), target).replace(os.sep, "/"))
        adr_src = os.path.join(root, "docs", "adr")
        # 索引 `README.md` 是派生视图（gen-adr-index.py 生成），不是 ADR 本体；
        # 把它算进「本仓 ADR 文件名」会让骨架里任何提到 README.md 的说明件被误判夹带。
        adr_names = sorted(fn for fn in os.listdir(adr_src)
                           if fn.endswith(".md") and fn != "README.md") if os.path.isdir(adr_src) else []
        leaked = []
        if adr_names:
            for rel in sorted(actual):
                try:
                    with open(os.path.join(target, *rel.split("/")), encoding="utf-8",
                              errors="replace") as f:
                        text = f.read()
                except OSError:
                    continue
                hit = [n for n in adr_names if n in text]
                if hit:
                    leaked.append(f"{rel} ← {'、'.join(hit[:2])}")
        if leaked:
            return "fail", "骨架夹带本仓 ADR 文件名（开发记录混入）：" + "；".join(leaked[:4])
        month = dt.date.today().strftime("%Y-%m")
        expected = {cfg["to"], gloss["to"], ppol["to"], f"{spec['adr_dir']}/{placeholder}"}
        if drep.get("to"):
            expected.add(drep["to"])
        expected |= set(nfiles.values())
        expected |= set(hand_files.values())
        for slot in slots:
            subs = board_children if slot == board_slot else [month]
            for sub in subs:
                expected.add(f"handoff/{slot}/{sub}/{placeholder}")
        missing, extra = sorted(expected - actual), sorted(actual - expected)
        if missing or extra:
            bits = []
            if missing:
                bits.append("缺：" + "、".join(missing[:6]))
            if extra:
                bits.append("多：" + "、".join(extra[:6]))
            return "fail", "骨架实跑与清单不一致（" + "；".join(bits) + "）"
    n_auto = sum(1 for e in (reg.get("skills") or [])
                 if isinstance(e, dict) and e.get("install") == "auto")
    return "ok", (f"三层边界通过：安装面 {n_auto} 条无开发件；骨架 {len(slots)} 槽／"
                  f"{len(expected)} 件与清单逐件一致")


def chk_payload_budget(root: str, ms=None):
    """反膨胀的尺：按层卡字节，绿也打印每层最大件与余量（半盲的 ✅ 不算尺）。"""
    import glob as _glob

    lines, over, total = [], [], 0
    exempts = {}
    exempt_path = os.path.join(root, "skills", "diagram-design", "references", "budget-exempt.json")
    if os.path.isfile(exempt_path):
        try:
            with open(exempt_path, encoding="utf-8") as f:
                cfg = json.load(f)
            for item in cfg.get("items") or []:
                rel = str(item.get("path") or "").replace("\\", "/")
                full = os.path.join(root, *rel.split("/"))
                if not rel.startswith("skills/diagram-design/") or not os.path.isfile(full):
                    continue
                import hashlib
                digest = hashlib.sha256(open(full, "rb").read()).hexdigest()
                if digest == item.get("sha256") and item.get("bytes") == os.path.getsize(full):
                    exempts[rel] = item.get("reason") or "逐文件豁免"
        except (OSError, ValueError):
            exempts = {}
    for label, patterns, cap in BUDGETS:
        files = []
        for pat in patterns:
            files.extend(_glob.glob(os.path.join(root, pat), recursive=True))
        files = [f for f in files if "__pycache__" not in f.split(os.sep)]
        if label == "技能内其它 md":
            files = [f for f in files if os.path.basename(f) != "SKILL.md"]
        if not files:
            continue
        sizes = {f: os.path.getsize(f) for f in files}
        total += sum(sizes.values())
        top = max(sizes, key=sizes.get)
        size = sizes[top]
        rel = os.path.relpath(top, root).replace(os.sep, "/")
        for fp, fsize in sorted(sizes.items(), key=lambda kv: -kv[1]):
            fp_rel = os.path.relpath(fp, root).replace(os.sep, "/")
            if fsize <= cap or fp_rel in exempts:
                continue
            over.append(f"{fp_rel} {fsize / 1024:.1f}KB > {cap // 1024}KB")
            break
        note = f"；逐文件豁免 {len(exempts)} 件（全局上限不变）" if exempts else ""
        lines.append(f"{label} ≤{cap // 1024}KB：最大 {rel} {size / 1024:.1f}KB（{size * 100 // cap}%）{note}")
    if not lines:
        return "fail", "五层一层都没量到——量具覆盖为空＝这把尺是瞎的"
    if over:
        return "fail", "；".join(over[:4]) + f"（共 {len(over)} 层超限；量了 {len(lines)} 层 / 合计 {total / 1024:.0f}KB）"
    return "ok", "；".join(lines) + f"（合计 {total / 1024:.0f}KB）"


def chk_payload_refs(root: str, ms):
    """25 安装面零开发史（ADR-0013）：install:auto 的 payload 里不得出现框架仓 URL、
    ADR 编号／文件名、维护者门禁命令，Markdown 相对链接也不得指向装不走的本仓开发件。
    `install:manual` 是维护侧件，豁免。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    rules = ms.payload_rules(root)
    active = []
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict) or entry.get("install") != "auto":
            continue
        rel = str(entry.get("path") or "").strip("/")
        if rel:
            active.append((entry.get("name"), rel))
    allowed = [rel for _name, rel in active]
    url_rx = _framework_url_rx(root)
    rules_all = ([("框架仓 URL", url_rx)] if url_rx else []) + list(PAYLOAD_FORBIDDEN)
    scanned, bad = 0, []
    for name, rel in active:
        src = os.path.join(root, *rel.split("/"))
        if not os.path.isdir(src):
            continue
        for path in ms.payload_files(src, rules).values():
            if not path.endswith(PAYLOAD_TEXT_SUFFIXES):
                continue
            scanned += 1
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()  # 只读一遍：早期版本 md 被读两次（体检 L13）
            where = f"{name}/{os.path.relpath(path, src)}"
            for label, rx in rules_all:
                for lineno, line in enumerate(lines, 1):
                    if rx.search(line):
                        bad.append(f"{where}:{lineno} → {label}「{line.strip()[:40]}」")
            if not path.endswith(".md"):
                continue
            fenced = False
            for lineno, line in enumerate(lines, 1):
                stripped = line.lstrip()
                if stripped.startswith("```") or stripped.startswith("~~~"):
                    fenced = not fenced
                    continue
                if fenced:
                    continue
                for m in LINK_RE.finditer(line):
                    raw = m.group(1).strip()
                    if (not raw or raw.startswith(("#", "mailto:", "/"))
                            or re.match(r"^[A-Za-z]:[\\/]", raw)):
                        continue
                    where = f"{name}/{os.path.relpath(path, src)}:{lineno}"
                    if raw.startswith(("http://", "https://")):
                        continue
                    target = raw.split("#", 1)[0]
                    if not target:
                        continue
                    resolved = os.path.normpath(os.path.join(os.path.dirname(path), *target.split("/")))
                    relres = os.path.relpath(resolved, root).replace(os.sep, "/")
                    if relres == ".." or relres.startswith("../"):
                        bad.append(f"{where} → {m.group(1)}（越出本仓）")
                    elif not any(relres == d or relres.startswith(d + "/") for d in allowed):
                        bad.append(f"{where} → {m.group(1)}（指向 {relres}，不随技能安装）")
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份安装面文本：框架仓 URL／ADR 编号与文件名／维护者门禁命令 0 处（manual 件豁免）"
