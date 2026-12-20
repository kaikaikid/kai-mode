#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""共享契约与派生：spec-shared、output-contract、summary-derived、emoji-derived、canon-dup。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403


def chk_canon(root, ms):
    """18 判据归属：退役词黑名单 + 每个判据键只许住 home，不许出现在 forbidden 目录。"""
    hits, scanned, err = canon_scan(root)
    if err:
        return "fail", err
    try:
        with open(os.path.join(root, CANON_REL), encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    if hits:
        bad = [f"{relf}:{i} {kind}「{term}」" for relf, i, kind, term in hits]
        return "fail", "；".join(bad[:6]) + (
            f"（共 {len(bad)} 处；逐条清单跑 doctor.py --list-retired）" if len(bad) > 6 else "")
    return "ok", (f"{scanned} 个文件：退役词 {len(cfg.get('retired_terms') or [])} 个零命中，"
                  f"判据键 {len(cfg.get('canon_keys') or [])} 条单点住家")


def chk_naming(root, ms):
    """52 命名审计：旧词／AI 称团长／宿主私有化（调用 naming-audit.py）。"""
    script = os.path.join(root, "scripts", "naming-audit.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/naming-audit.py（旧仓不适用）"
    p = subprocess.run([sys.executable, script, "--root", root, "--json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        data = json.loads(p.stdout)
    except ValueError:
        return "fail", f"naming-audit 输出不是 JSON：{(p.stderr or p.stdout or '').strip()[:160]}"
    if data.get("ok"):
        return "ok", (f"命名审计通过：{data.get('scanned')} 文件、"
                      f"退役词 {data.get('retired_terms')} 个零命中")
    bad = data.get("violations") or []
    tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
    return "fail", "；".join(
        f"{v.get('class')} {v.get('file')}:{v.get('line')} {v.get('term')}"
        for v in bad[:6]) + tail


def chk_kai_team_align(root, ms):
    """kai-team 活文档单一源对齐：退役名／未知 agent id／在册覆盖／席位计数／
    歧义退役／旧头衔／roster 与 registry 一致（align-02 四守卫）。

    扫描面在仓外（~/OpenBot/Shared/kai-team），本机未装 OpenBot 或未设
    KAI_TEAM_ROOT 时跳过，不判红（跨机可移植）。
    """
    script = os.path.join(root, "scripts", "kai-team-align-check.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/kai-team-align-check.py（旧仓不适用）"
    shared = os.environ.get("KAI_TEAM_ROOT") or os.path.join(
        os.path.expanduser("~"), "OpenBot", "Shared", "kai-team")
    if not os.path.isdir(shared):
        return "skip", f"本机未找到 Shared/kai-team（{shared}），跳过"
    p = subprocess.run([sys.executable, script, "--root", shared, "--json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        data = json.loads(p.stdout)
    except ValueError:
        return "fail", f"kai-team-align-check 输出不是 JSON：{(p.stderr or p.stdout or '').strip()[:160]}"
    if data.get("ok"):
        return "ok", (f"Shared 活文档对齐通过：扫描 {data.get('scanned')} 件、"
                      f"allowlist {len(data.get('allowlisted') or [])} 件历史豁免、"
                      "在册覆盖与席位计数守卫通过、roster 与 registry 一致")
    bad = data.get("violations") or []
    tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
    return "fail", "；".join(
        f"{v.get('kind')} {v.get('file')}:{v.get('line')} {v.get('term') or v.get('match')}"
        for v in bad[:6]) + tail


def chk_zero_copy(root, ms):
    """53 零拷贝门禁：agent  face 上的库技能必须是 junction；本地独有名册齐全。"""
    script = os.path.join(root, "scripts", "openbot-zero-copy.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/openbot-zero-copy.py（旧仓不适用）"
    p = subprocess.run([sys.executable, script, "--root", root, "--json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        data = json.loads(p.stdout)
    except ValueError:
        return "fail", f"zero-copy 输出不是 JSON：{(p.stderr or p.stdout or '').strip()[:160]}"
    if data.get("ok"):
        tail = ""
        if data.get("unaccounted_local"):
            tail = f"；本地独有未登记 {len(data['unaccounted_local'])} 项"
        return "ok", (f"零拷贝通过：{data.get('checked')} 份库技能全是 junction{tail}")
    bad = data.get("violations") or []
    tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
    return "fail", "；".join(bad[:6]) + tail


def chk_emoji_derivation(root: str, ms):
    """表情派生门（v8 口径：表情归角色指令，不归共享层）。

    表情的唯一家是本人的角色指令 `roles/role-instructions/<person>.md` 的 frontmatter：
    `summary_emoji` 是主表情，`summary_emoji_situational` 是分档表情（键是表情、值是场合说明）。
    人是唯一运行实体，因此判据是「本人内部自洽」：正文里不许出现表情字面量（表情只在 frontmatter），
    各人表情互不要求一致，各留各的主题。v7 的皮肤层已退役，旧判据（同皮内部自洽）随之作废。
    """
    bad = []
    seen = 0
    d = os.path.join(root, "roles", "role-instructions")
    if not os.path.isdir(d):
        if not os.path.isdir(os.path.join(root, "roles")):
            return "skip", "没有 roles/（v8 角色层未接入，表情派生不适用）"
        return "fail", "没有 roles/role-instructions（角色层残缺）"
    def _norm(e: str) -> str:
        return e.replace("\ufe0f", "").replace("\ufe0e", "")

    for name in sorted(os.listdir(d)):
        if not name.endswith(".md"):
            continue
        path = os.path.join(d, name)
        pid = name[:-3]
        text = open(path, encoding="utf-8").read()
        fm = _frontmatter(path) or {}
        main = str(fm.get("summary_emoji") or "").strip()
        if not main:
            bad.append(f"{pid}：frontmatter 没有 summary_emoji——表情必须由本人角色指令给值")
            continue
        seen += 1
        if not EMOJI_RE.search(main):
            bad.append(f"{pid}.summary_emoji={main!r} 不是表情字符")
            continue
        # 正文不得硬抄表情（唯一家在 frontmatter）
        parts = text.split("---", 2)
        body = parts[2] if len(parts) == 3 else text
        for hit in EMOJI_RE.findall(body):
            if _norm(hit):
                bad.append(f"{pid}.md 正文出现表情「{hit}」——表情唯一家在 frontmatter，正文只该引用它")
                break
        situ = fm.get("summary_emoji_situational")
        if situ is not None:
            if not isinstance(situ, dict):
                bad.append(f"{pid}.summary_emoji_situational 不是映射（键表情 → 值说明）")
            else:
                for k in situ:
                    if not EMOJI_RE.search(str(k)):
                        bad.append(f"{pid}.summary_emoji_situational 的键 {k!r} 不是表情字符")

    if bad:
        return "fail", "表情派生漂移： " + "；".join(bad[:6])
    if not seen:
        return "fail", "角色指令里没有一份声明 summary_emoji"
    return "ok", f"{seen} 份角色指令各自给表情（frontmatter 唯一家，人各留各的主题，正文零字面量）"


def chk_output_contract(root: str, ms):
    """Reuse the single output-contract CLI; discover external roots, never hardcode them."""
    script = os.path.join(root, "scripts", "output-contract.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/output-contract.py（旧仓不适用）"
    def run(extra):
        try:
            return subprocess.run(
                [sys.executable, script, "check", "--repo", root, *extra],
                cwd=root, capture_output=True, text=True,
                encoding="utf-8", errors="replace",
            )
        except (OSError, ValueError) as exc:
            return None, f"跑不动 output-contract：{exc}"

    def failure(p, fallback="跑不动 output-contract"):
        if isinstance(p, tuple):
            return "fail", p[1]
        out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
        if p.returncode == 2:
            return "fail", "output-contract 参数/解析失败"
        return "fail", out[:500] or "output-contract 违规"

    # Repo canon is mandatory and always gates first. External discovery must
    # not mask a repo violation, and no external roots never means skip.
    repo_result = run([])
    if isinstance(repo_result, tuple) or repo_result.returncode != 0:
        return failure(repo_result)

    extra, used = [], []
    lib = None
    homes = set()
    if ms is not None:
        try:
            lib = ms.find_library()
            if lib and os.path.isdir(lib):
                extra += ["--library-root", lib]
                used.append("library")
                try:
                    marked = ms.marked_root(ms.library_root(lib))
                except Exception:
                    marked = None
                if marked and os.path.isdir(marked):
                    extra += ["--installed-copy", marked]
                    used.append("install")
                for face in ms.find_kai_faces(lib):
                    homes.add(os.path.dirname(os.path.dirname(face)))
        except Exception as exc:
            return "fail", f"外部根发现失败：{exc}"
    if lib and not homes:
        homes.add(os.path.expanduser("~"))
    for home in sorted(homes):
        candidate = os.path.join(home, "OpenBot", "Agents")
        if os.path.isdir(candidate):
            extra += ["--agent-root", candidate]
            used.append("agent")
            break
    for home in sorted(homes):
        candidate = os.path.join(home, "OpenBot", "Shared", "kai-team")
        if os.path.isdir(candidate):
            extra += ["--shared-root", candidate]
            used.append("shared")
            break
    if extra:
        external_result = run(extra)
        if isinstance(external_result, tuple) or external_result.returncode != 0:
            return failure(external_result)
    return "ok", "output-contract 全过（repo" + ("＋" + "＋".join(used) if used else "") + "）"


def chk_spec_shared(root: str, ms):
    """共享契约一个家（v8 口径：L0 核心协议 + L1 角色指令 + Profile 授权面）。

    v7 判的是 canon×皮肤矩阵：canon 零抄写、四块共享块在每份渲染里齐全有序。
    v8 没有 canon、没有皮肤，判据改成三条同强度的事：
    (1) 角色指令零抄写共享块——共享契约只能在 roles/ 的四个底座文件里，角色指令里出现即为第二个家；
    (2) 四块共享底座各一份且非空（输入契约／信封规格／输出契约／总结体例）；
    (3) 拼装顺序不死：每个 Profile 现拼一次，必须是指纹行 → L0 核心协议 → L1 角色指令 → 授权面，
        且指纹里的两个 hash 与实际正文逐字对得上（对不上就是抄了旧指纹，等于第二份正本）。
    """
    sys.path.insert(0, os.path.join(root, "scripts"))
    try:
        import rolelib as _rl
    except Exception as e:
        return "fail", f"scripts/rolelib.py 不可导入：{e}"

    from pathlib import Path as _Path
    base = _Path(root)
    rid_dir = base / "roles" / "role-instructions"
    if not rid_dir.is_dir():
        if not os.path.isdir(os.path.join(root, "roles")):
            return "skip", "没有 roles/（v8 角色层未接入，共享底座判据不适用）"
        return "fail", "没有 roles/role-instructions/（v8 角色层残缺）"
    try:
        core = _rl.load_core_protocol(base)
    except Exception as e:
        return "fail", f"核心协议读不出来：{e}"
    try:
        profiles = _rl.load_profiles(base)
    except Exception as e:
        return "fail", f"profiles.json 读不出来：{e}"
    if not profiles:
        return "fail", "adapters/profiles.json 没有可用 Profile"

    errs = []

    # (2) 四块共享底座：各一份、非空
    bases = ("input-contract.md", "envelope-header.md", "output-contract.md",
             "summary-convention.md")
    for fn in bases:
        f = base / "roles" / fn
        if not f.is_file():
            errs.append(f"缺共享底座 roles/{fn}")
        elif not f.read_text(encoding="utf-8").strip():
            errs.append(f"roles/{fn} 是空的（共享契约不能空转）")

    # (1) 角色指令零抄写
    banned = (
        "`schema_version`", "`idempotency_key`", "`fact` 必带 `evidence_refs`",
        "Writing（文字）", "Video（视频）",
        "状态词只用：完成 / 部分完成 / 阻塞 / 失败",
        "不越红线", "不直接改角色正本", "不自动记录闲聊", "判不了归属就不写",
    )
    rids = sorted(f.stem for f in rid_dir.glob("*.md"))
    if not rids:
        return "fail", "roles/role-instructions/ 里没有角色指令"
    for rid in rids:
        text = (rid_dir / f"{rid}.md").read_text(encoding="utf-8")
        for b in banned:
            if b in text:
                errs.append(f"roles/role-instructions/{rid}.md 抄了共享块内容「{b}」"
                            f"（这条只有共享底座一个家）")

    # (3) 拼装顺序与指纹自洽
    for pid in sorted(profiles):
        try:
            text = _rl.render_v8_prompt(base, pid)
        except Exception as e:
            errs.append(f"Profile {pid} 拼装失败：{e}")
            continue
        pf = profiles[pid] or {}
        role = str(pf.get("role") or "")
        ri_rel = str(pf.get("role_instruction") or f"roles/role-instructions/{role}.md")
        ri_path = base / ri_rel
        if not ri_path.is_file():
            errs.append(f"Profile {pid} 的 role_instruction 不存在：{ri_rel}")
            continue
        ri_body = ri_path.read_text(encoding="utf-8").strip()
        p_core, p_ri = text.find(core), text.find(ri_body)
        if p_core < 0:
            errs.append(f"Profile {pid} 的拼装里没有 L0 核心协议")
        if p_ri < 0:
            errs.append(f"Profile {pid} 的拼装里没有 L1 角色指令正文")
        if p_core >= 0 and p_ri >= 0 and p_core > p_ri:
            errs.append(f"Profile {pid} 的顺序反了：核心协议必须排在角色指令之前")
        p_auth = text.find("## 本 Profile 的授权面")
        if p_auth >= 0 and p_ri >= 0 and p_auth < p_ri:
            errs.append(f"Profile {pid} 的授权面跑到了角色指令之前")
        head = text.splitlines()[0] if text.splitlines() else ""
        if "core_protocol_sha256=" not in head or "role_instruction_sha256=" not in head:
            errs.append(f"Profile {pid} 首行缺 v8 指纹（core_protocol_sha256／role_instruction_sha256）")
        else:
            if _rl._sha_text(core) not in head:
                errs.append(f"Profile {pid} 指纹里的 core_protocol_sha256 与核心协议实际正文不符")
            if _rl._sha_text(ri_body) not in head:
                errs.append(f"Profile {pid} 指纹里的 role_instruction_sha256 与角色指令实际正文不符")

    if errs:
        return "fail", "共享契约一个家不过： " + "；".join(errs[:6])
    return "ok", (f"角色指令 {len(rids)} 份零抄写共享块；四块共享底座各一份；"
                  f"{len(profiles)} 个 Profile 拼装顺序为指纹→核心协议→角色指令→授权面，指纹自洽")


def chk_summary_derived(root: str, ms):
    """派生体例检查：安装面里出现的总结措辞必须与 summary-slots.json 的 coordinator 条目一致。

    判据是**位置性**的，不��「标记词字面出现过就算」——那会让散文里的「搞定／还欠着／
    等你拍板」把模板本身的漂移盖住（prose 里出现过，模板已经改了，门还是绿的）。
    - roles/summary-convention.md：三槽语义、顺序、指向 summary-slots.json 的指针。
    - roles/summary-slots.json：各角色槽位标记与标题短语（唯一家）。
    - gold/SKILL.md：只许短指针，不要求模板块；不得硬编码 coordinator 的标记词或退役标签。
    - gold/references/commands.md：角色无关的通用表述，不许硬编码康娜的标记词，
      且必须指向唯一家。
    - eval-cases.md：COM-01 与 COM-05 **逐行**判，各行各自要含现行标记词。
    退役标签一律零命中。
    """
    import json as _json
    sp = os.path.join(root, "roles", "summary-slots.json")
    if not os.path.isfile(sp):
        return "skip", "没有 roles/summary-slots.json"
    try:
        data = _json.loads(open(sp, encoding="utf-8").read())
    except Exception as e:
        return "fail", f"summary-slots.json 读不出来：{e}"
    # v8：对话面是 ellen_joe（总调度），总结措辞与表情都挂号到这个人
    entry = (data.get("roles") or {}).get("ellen_joe") or {}
    marks = {k: str(entry.get(k) or "").strip() for k in ("done", "open", "ask", "none")}
    title = str(entry.get("title") or "").strip()
    ri = os.path.join(root, "roles", "role-instructions", "ellen_joe.md")
    if not os.path.isfile(ri):
        return "fail", "缺 roles/role-instructions/ellen_joe.md（表情与措辞的挂号人）"
    emoji = str((_frontmatter(ri) or {}).get("summary_emoji") or "").strip()
    if not emoji:
        return "fail", "ellen_joe.md frontmatter 没有 summary_emoji"
    if not all(marks.values()) or not title:
        return "fail", "summary-slots.json 缺 ellen_joe 的槽位标记词或标题动作短语"

    bad = []
    conv_path = os.path.join(root, "roles", "summary-convention.md")
    if not os.path.isfile(conv_path):
        bad.append("roles/summary-convention.md：文件不在")
    else:
        conv = open(conv_path, encoding="utf-8").read()
        for phrase in ("三槽", "本次结论", "未完成项", "待用户决定", "roles/summary-slots.json"):
            if phrase not in conv:
                bad.append(f"roles/summary-convention.md：缺固定语义/指针「{phrase}」")
    for rid, slot in (data.get("roles") or {}).items():
        for key in ("title", "done", "open", "ask", "none", "tone_cap"):
            if not str(slot.get(key) or "").strip():
                bad.append(f"summary-slots.json：{rid} 缺 {key}")
        for key in ("done", "open", "ask"):
            if not str((slot.get("slot_sources") or {}).get(key) or "").strip():
                bad.append(f"summary-slots.json：{rid} 缺 slot_sources.{key}")

    gold = os.path.join(root, "skills", "gold", "SKILL.md")
    if os.path.isfile(gold):
        text = open(gold, encoding="utf-8").read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/SKILL.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask", "none"):
            if marks[k] and marks[k] in text:
                bad.append(f"gold/SKILL.md：硬编码了 ellen_joe 的槽位词「{marks[k]}」；只许短指针")
        if not any(ptr in text for ptr in ("roles/output-contract.md", "roles/summary-convention.md", "roles/summary-slots.json")):
            bad.append("gold/SKILL.md：缺指向输出契约/总结体例/措辞唯一家的短指针")
    else:
        bad.append("gold/SKILL.md：文件不在")

    cmds = os.path.join(root, "skills", "gold", "references", "commands.md")
    if os.path.isfile(cmds):
        with open(cmds, encoding="utf-8") as fh:
            text = fh.read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/references/commands.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask"):
            if marks[k] in text:
                bad.append(f"gold/references/commands.md：硬编码了 ellen_joe 的标记词"
                           f"「{marks[k]}」——这里应是角色无关表述")
        if "summary-slots.json" not in text:
            bad.append("gold/references/commands.md：没指向唯一家 roles/summary-slots.json")
    else:
        bad.append("gold/references/commands.md：文件不在")

    ev = os.path.join(root, "docs", "eval-cases.md")
    if os.path.isfile(ev):
        with open(ev, encoding="utf-8") as fh:
            rows = [l for l in fh.read().splitlines()
                    if l.strip().startswith("| COM-01") or l.strip().startswith("| COM-05")]
        if len(rows) != 2:
            bad.append(f"eval-cases.md：COM-01／COM-05 应各一行，实到 {len(rows)} 行")
        # 逐行判：两行各自都要含现行标记词——否则一行对了能盖住另一行漂移。
        for row in rows:
            tag = row.strip().split("|")[1].strip() if "|" in row else "?"
            for k in ("done", "open", "ask", "none"):
                if marks[k] not in row:
                    bad.append(f"eval-cases.md：{tag} 行里缺现行标记词「{marks[k]}」")
            if tag == "COM-05" and title not in row:
                bad.append(f"eval-cases.md：{tag} 行里缺现行标题动作短语「{title}」")
            hit = RETIRED_SUMMARY_RE.search(row)
            if hit:
                bad.append(f"eval-cases.md：{tag} 行仍有退役标签「{hit.group(0)}」")
    else:
        bad.append("eval-cases.md：文件不在")

    # 反向扫描：三个标记词只许出现在唯一家与两份受准派生件里；别处出现即第二个家。
    sanctioned = {"skills/gold/SKILL.md", "docs/eval-cases.md"}
    generated = "apps/skills/kai-persona-deep/resources"   # 由 persona depth 生成的投影，不算拷贝（R5 已随技能迁 apps/）
    home = "roles/summary-slots.json"                      # 唯一家自身
    for tree in ("skills", "apps/skills", "board", "studio", "engine", "ops", "intake", "dna", "core", "docs", "roles"):
        base = os.path.join(root, *tree.split("/"))
        for dirpath, _dirs, files in os.walk(base):
            rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
            if rel_dir.startswith(generated):
                continue
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                rel = f"{rel_dir}/{fn}"
                if rel in sanctioned or rel == home:
                    continue
                fp = os.path.join(dirpath, fn)
                try:
                    body = open(fp, encoding="utf-8").read()
                except OSError:
                    continue
                for k in ("done", "open", "ask"):
                    if marks[k] and marks[k] in body:
                        bad.append(f"{rel}：出现了 ellen_joe 的槽位标记词「{marks[k]}」"
                                   f"——只有唯一家与受准派生件可以带它")
                        break
    if bad:
        return "fail", "派生体例漂移： " + "；".join(bad[:6])
    return "ok", "summary-convention／summary-slots 派生一致；gold 仅短指针；commands／eval-cases 对齐，退役标签零命中"

ALIAS_STATES = ("pending", "done")


def chk_project_aliases(root: str, ms):
    """新增「项目别名桥」（ADR-0049 D9）：manifests/project-aliases.json 是项目专名的唯一登记处——
    解耦门靠它取 legacy 名与 data_face 条数，改名归位靠它的 banks 映射对账。表不在、schema 不对、
    canonical 与 legacy 混用、banks 目标解析不到 canonical、state=pending 缺 blocked_by、
    data_face 指向不存在的文件或 count 非正、class/reason 为空，任一条即红。"""
    path = os.path.join(root, *DECOUPLE_ALIAS_REL.split("/"))
    if not os.path.isfile(path):
        return "fail", (f"{DECOUPLE_ALIAS_REL} 不存在：项目专名没有登记处，解耦门拿不到 legacy 名，"
                        f"改名归位也没有 banks 映射表（ADR-0049 D9）")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"{DECOUPLE_ALIAS_REL} 不是合法 JSON：{exc}"
    problems = []
    if data.get("schema") != "kai-project-aliases/1":
        problems.append(f"schema={data.get('schema')!r}，期望 kai-project-aliases/1")
    top_canonical = data.get("canonical")
    if not isinstance(top_canonical, str) or not top_canonical:
        problems.append("canonical 必须是非空字符串（新名的唯一口径）")
    projects = data.get("projects")
    if not isinstance(projects, list) or not projects:
        problems.append("projects 必须是非空列表")
        projects = []
    canon_names, legacy_count, banks_count, pending, face_count = set(), 0, 0, 0, 0
    seen_face = set()
    for idx, proj in enumerate(projects):
        where = f"projects[{idx}]"
        canon = proj.get("canonical")
        if not isinstance(canon, str) or not canon:
            problems.append(f"{where}.canonical 缺失")
            continue
        if canon != top_canonical:
            problems.append(f"{where}.canonical={canon!r} 与顶层 canonical={top_canonical!r} 不一致")
        canon_names.add(canon)
        legacy = proj.get("legacy")
        if not isinstance(legacy, list) or not legacy:
            problems.append(f"{where}.legacy 必须是非空列表")
            legacy = []
        for name in legacy:
            if not isinstance(name, str) or not name:
                problems.append(f"{where}.legacy 有空项或非字符串")
            elif name == canon:
                problems.append(f"{where}.legacy 里出现了 canonical 本身（{name}）")
            else:
                legacy_count += 1
    for idx, proj in enumerate(projects):
        where = f"projects[{idx}]"
        legacy = [x for x in (proj.get("legacy") or []) if isinstance(x, str) and x]
        banks = proj.get("banks") or {}
        if not isinstance(banks, dict):
            problems.append(f"{where}.banks 必须是对象")
            banks = {}
        for old, item in banks.items():
            banks_count += 1
            if old not in legacy:
                problems.append(f"{where}.banks 键 {old!r} 不在 legacy 列表里")
            if not isinstance(item, dict):
                problems.append(f"{where}.banks[{old}] 必须是对象")
                continue
            target = item.get("target")
            if target not in canon_names:
                problems.append(f"{where}.banks[{old}].target={target!r} 对不上任何 canonical")
            state = item.get("state")
            if state not in ALIAS_STATES:
                problems.append(f"{where}.banks[{old}].state={state!r}，只认 {'/'.join(ALIAS_STATES)}")
            if state == "pending":
                pending += 1
                if not (item.get("blocked_by") or "").strip():
                    problems.append(f"{where}.banks[{old}] state=pending 必须写 blocked_by（谁卡住、等什么）")
        face = proj.get("data_face")
        if not isinstance(face, list):
            problems.append(f"{where}.data_face 必须是列表")
            face = []
        for j, item in enumerate(face):
            fen = f"{where}.data_face[{j}]"
            rel = item.get("file")
            if not isinstance(rel, str) or not rel:
                problems.append(f"{fen}.file 缺失")
                continue
            if rel in seen_face:
                problems.append(f"{fen}.file={rel} 重复登记")
            seen_face.add(rel)
            face_count += 1
            if not os.path.isfile(os.path.join(root, *rel.split("/"))):
                problems.append(f"{fen}.file={rel} 在仓里不存在")
            count = item.get("count")
            if not isinstance(count, int) or count <= 0:
                problems.append(f"{fen}.count={count!r}，必须是正整数")
            if not (item.get("class") or "").strip():
                problems.append(f"{fen}.class 必写（bank-binding / ticket-prefix / project-binding / doc-example …）")
            if not (item.get("reason") or "").strip():
                problems.append(f"{fen}.reason 必写理由（ADR-0049 W5：豁免逐条理由）")
    if problems:
        return "fail", "；".join(problems)
    return "ok", (f"{DECOUPLE_ALIAS_REL}：canonical={top_canonical}，{len(projects)} 个项目 / legacy 名 "
                  f"{legacy_count} 个；banks 映射 {banks_count} 条（pending {pending}，均写阻塞）；"
                  f"data_face 登记 {face_count} 份、各带 class 与理由")


ROLE_CAND_REL = "adapters/role-person-candidates.json"
ROLE_CAND_SCHEMA = "kai-person-role-candidates/3"
ROLE_CAND_STATUS = ("on_call", "commissioned", "dropped")
SKIN_FILES = ("guild", "generic")


def _frontmatter(path):
    """取正本首段 frontmatter 的键值（够用来对账，不引第三方 YAML）。"""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    meta = {}
    for line in parts[1].splitlines():
        line = line.split("#", 1)[0]
        if ":" in line:
            key, val = line.split(":", 1)
            meta[key.strip()] = val.strip().strip('"').strip("'")
    return meta


def chk_role_person_candidates(root: str, ms):
    """临时工池门禁（口径：GLOSSARY「临时工／岗位」，v8 版）。

    v7 的池子登记「人物皮 + 职业 canon」一对；v8 里 canon／皮肤都退役了，借皮改成借
    **技能包**——临时工不再对着某份职业正本，而是对着仓里真实存在的技能。三条硬线不变：  # canon:allow-retired
    ① 池里任何一条都不许有在册痕迹——openbot_agent_id／badge_file／memory_bank 为 null，
      全文件不许出现 assistant: 库名，出现就是把临时工当团队成员；
    ② status 封闭为 on_call／commissioned／dropped，出现 commissioned 即红
      （建了编制就该移出本池），旧的 activated 字段残留也算红；
    ③ 借的能力得是真东西——skill_pack 非空，每个名字在 skills/<名>/SKILL.md 有正本，
      proposed_person_role_id 不得与 role-person-ids.json 在册重名。任一条即红。
    """
    path = os.path.join(root, *ROLE_CAND_REL.split("/"))
    if not os.path.isfile(path):
        # 角色层没接进来的仓（假仓／旧仓）不判红：这条门要核的是「池与真文件对得上」。
        if not os.path.isdir(os.path.join(root, "roles", "role-instructions")):
            return "skip", "没有 roles/role-instructions/（角色层未接入，临时工池不适用）"
        return "fail", (f"{ROLE_CAND_REL} 不存在：临时工池没有正本，借皮无据，"
                        f"也没法核对「池里不许出现在册痕迹」")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"{ROLE_CAND_REL} 不是合法 JSON：{exc}"
    problems = []
    if data.get("schema") != ROLE_CAND_SCHEMA:
        problems.append(f"schema={data.get('schema')!r}，期望 {ROLE_CAND_SCHEMA}")
    raw = json.dumps(data.get("candidates") or [], ensure_ascii=False)
    if "assistant:" in raw:
        problems.append("候选条目里出现 assistant: 库名——临时工不建记忆银行，在册才有")

    policy = data.get("policy") or {}
    if not isinstance(policy, dict) or not policy:
        problems.append("policy 必须是非空对象")
        policy = {}
    if policy.get("engagement") != "on_call":
        problems.append(f"policy.engagement={policy.get('engagement')!r}，期望 on_call")
    if policy.get("occupies_seat") is not False:
        problems.append("policy.occupies_seat 必须是 false（临时工不占岗位）")
    requires = policy.get("commission_requires")
    if not isinstance(requires, list) or not requires:
        problems.append("policy.commission_requires 必须是非空列表（建编制要齐哪几步）")
    vocab = policy.get("status_vocabulary")
    if not isinstance(vocab, dict):
        problems.append("policy.status_vocabulary 必须是对象")
        vocab = {}
    extra = sorted(set(vocab) - set(ROLE_CAND_STATUS))
    missing = sorted(set(ROLE_CAND_STATUS) - set(vocab))
    if extra:
        problems.append(f"status_vocabulary 有多余状态 {'/'.join(extra)}，词表封闭只认 on_call/commissioned/dropped")
    if missing:
        problems.append(f"status_vocabulary 缺状态 {'/'.join(missing)}")

    roster_path = os.path.join(root, "adapters", "role-person-ids.json")
    try:
        with open(roster_path, encoding="utf-8") as f:
            roster = json.load(f)
    except (OSError, ValueError):
        problems.append("adapters/role-person-ids.json 读不到：无法核对池中条目是否已在册")
        roster = {}
    enrolled = {e.get("person_role_id") for e in (roster.get("entries") or [])
                if isinstance(e, dict) and e.get("person_role_id")}
    skills_root = os.path.join(root, "skills")

    cands = data.get("candidates")
    if not isinstance(cands, list) or not cands:
        problems.append("candidates 必须是非空列表")
        cands = []
    seen_id, on_call, dropped = set(), 0, 0
    pack_total = 0
    for idx, cand in enumerate(cands):
        where = f"candidates[{idx}]"
        if not isinstance(cand, dict):
            problems.append(f"{where} 必须是对象")
            continue
        cid = cand.get("candidate_id")
        if not isinstance(cid, str) or not cid:
            problems.append(f"{where}.candidate_id 缺失")
            cid = where
        elif cid in seen_id:
            problems.append(f"{where}.candidate_id={cid} 重复登记")
        seen_id.add(cid)

        if "activated" in cand:
            problems.append(f"{cid}.activated 是旧字段（已改为 commissioned），半迁移要先清干净")
        if "canon_source" in cand or "persona_source" in cand or "skin_names" in cand:
            problems.append(f"{cid} 还留着 v7 的 canon_source／persona_source／skin_names："
                            f"canon 与皮肤已退役，借皮改成借技能包")
        if cand.get("commissioned") is not False:
            problems.append(f"{cid}.commissioned 必须是 false")
        if cand.get("occupies_seat") is not False:
            problems.append(f"{cid}.occupies_seat 必须是 false")
        status = cand.get("status")
        if status not in ROLE_CAND_STATUS:
            problems.append(f"{cid}.status={status!r}，只认 {'/'.join(ROLE_CAND_STATUS)}")
        if status == "commissioned":
            problems.append(f"{cid}.status=commissioned：已建编制就该移出本池，池里不留在册条目")
        elif status == "on_call":
            on_call += 1
        elif status == "dropped":
            dropped += 1

        host = cand.get("host_identity") or {}
        if not isinstance(host, dict):
            problems.append(f"{cid}.host_identity 必须是对象")
            host = {}
        if host.get("openbot_agent_id") is not None:
            problems.append(f"{cid}.host_identity.openbot_agent_id 必须是 null（无宿主 agent 才是临时工）")
        if host.get("badge_file") is not None:
            problems.append(f"{cid}.host_identity.badge_file 必须是 null（不渲染工牌）")
        if cand.get("memory_bank") is not None:
            problems.append(f"{cid}.memory_bank 必须是 null（不建记忆银行）")

        prid = cand.get("proposed_person_role_id")
        if not isinstance(prid, str) or not prid:
            problems.append(f"{cid}.proposed_person_role_id 缺失")
        elif prid in enrolled:
            problems.append(f"{cid}.proposed_person_role_id={prid} 已在 role-person-ids.json 在册（池里重复造人）")

        pack = cand.get("skill_pack")
        if not isinstance(pack, list) or not pack:
            problems.append(f"{cid}.skill_pack 必须是非空列表（v8 借皮＝借技能包，得说清借哪几件）")
            pack = []
        local = set()
        for name in pack:
            if not isinstance(name, str) or not name:
                problems.append(f"{cid}.skill_pack 里有非字符串项 {name!r}")
                continue
            if name in local:
                problems.append(f"{cid}.skill_pack 里 {name} 重复")
            local.add(name)
            if not os.path.isfile(os.path.join(skills_root, name, "SKILL.md")):
                problems.append(f"{cid}.skill_pack 里的 {name} 在 skills/ 下没有 SKILL.md 正本")
        pack_total += len(local)

    if problems:
        return "fail", "；".join(problems)
    return "ok", (f"{ROLE_CAND_REL}：临时工 {len(cands)} 条（on_call {on_call}，dropped {dropped}），"
                  f"均在册外、无宿主机／工牌／记忆银行；借的技能包共 {pack_total} 件，"
                  f"逐个在 skills/ 有正本")


def chk_adr_index(root: str, ms):
    """ADR 索引：`docs/adr/README.md` 必须与目录内 ADR 正文一致（派生视图不许腐化）。

    索引由 `scripts/gen-adr-index.py` 生成，单一真相是各 ADR 正文；本条只跑 `--check`，
    不替人刷新——不一致即红，提示跑一次生成器。没有 `docs/adr` 的旧仓跳过。
    """
    adr_dir = os.path.join(root, "docs", "adr")
    if not os.path.isdir(adr_dir):
        return "skip", "没有 docs/adr（旧仓/不适用）"
    script = os.path.join(root, "scripts", "gen-adr-index.py")
    if not os.path.isfile(script):
        return "fail", "缺件：scripts/gen-adr-index.py（索引生成器不在，索引无法对账）"
    p = subprocess.run([sys.executable, script, "--root", root, "--check"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
    tail = out[-1][:160] if out else "生成器无输出"
    if p.returncode != 0:
        return "fail", tail
    return "ok", tail


def chk_profiles(root: str, ms):
    """Profile 层门禁（v1.1 §4.1 / §10）：Profile 是独立 Agent 运行空间，不是角色也不是 Bot。

    判的都是能机械判的——Profile 最大的风险是「共用状态目录」与「写权越界」，
    这两样判得了就必须判，不能只靠提示词约束。
    """
    import json as _json
    import os as _os

    path = _os.path.join(root, "adapters", "profiles.json")
    if not _os.path.isfile(path):
        # v8 一旦接入（有 roles/ 或 L0 核心协议），Profile 授权面就不是可选项：
        # 缺了等于「谁能在哪个状态目录里写」没有声明面，必须判红，不能静默跳过。
        if (_os.path.isdir(_os.path.join(root, "roles"))
                or _os.path.isfile(_os.path.join(root, "core", "protocol", "agent-core-protocol.md"))):
            return "fail", "缺 adapters/profiles.json（v8 已接入，Profile 授权面不能缺）"
        return "skip", "没有 adapters/profiles.json（Profile 层未接入）"
    try:
        with open(path, encoding="utf-8") as fh:
            doc = _json.load(fh)
    except (OSError, ValueError) as exc:
        return "fail", f"adapters/profiles.json 读不出来：{exc}"
    if not isinstance(doc, dict) or doc.get("schema") != "kai-profiles/1":
        return "fail", "adapters/profiles.json schema 应为 kai-profiles/1"

    profiles = doc.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        return "fail", "adapters/profiles.json 缺 profiles 数组"

    ids_path = _os.path.join(root, "adapters", "role-person-ids.json")
    known_roles, role_status = {}, {}
    try:
        with open(ids_path, encoding="utf-8") as fh:
            ids = _json.load(fh)
        for e in (ids.get("entries") or []):
            if isinstance(e, dict) and e.get("person_role_id"):
                known_roles[e["person_role_id"]] = e
                role_status[e["person_role_id"]] = str(e.get("status") or "")
    except (OSError, ValueError) as exc:
        return "fail", f"adapters/role-person-ids.json 读不出来：{exc}"

    bad, state_dirs, seen_ids = [], {}, set()
    for i, pf in enumerate(profiles, 1):
        where = f"profiles[{i}]"
        if not isinstance(pf, dict):
            bad.append(f"{where} 不是对象")
            continue
        pid = str(pf.get("profile_id") or "").strip()
        if not pid:
            bad.append(f"{where} 缺 profile_id")
            continue
        if pid in seen_ids:
            bad.append(f"profile_id 重复：{pid!r}")
        seen_ids.add(pid)
        role = str(pf.get("role") or "").strip()
        if role not in known_roles:
            bad.append(f"{pid}：role {role!r} 不在 adapters/role-person-ids.json 里")
        status = str(pf.get("status") or "").strip()
        if status not in ("active", "retired"):
            bad.append(f"{pid}：status {status!r} 非法（应为 active／retired）")
        # 状态自洽：正本说在岗，Profile 就得在岗；反之亦然。
        if role in role_status and role_status[role] and status != role_status[role]:
            bad.append(f"{pid}：status={status!r} 与正本 {role!r} 的 status={role_status[role]!r} 不一致"
                       f"（状态唯一家在 role-person-ids.json）")
        # 角色指令文件必须真在。
        ri = str(pf.get("role_instruction") or "").strip()
        if not ri:
            bad.append(f"{pid}：缺 role_instruction")
        elif not _os.path.isfile(_os.path.join(root, *ri.split("/"))):
            bad.append(f"{pid}：role_instruction 指向的文件不存在 {ri}")
        # 运行状态目录不许共用——共用即串状态（v1.1 §10 硬约束）。
        sd = str(pf.get("state_dir") or "").strip()
        if not sd:
            bad.append(f"{pid}：缺 state_dir（Profile 隔离的基础）")
        elif sd in state_dirs:
            bad.append(f"{pid} 与 {state_dirs[sd]} 共用 state_dir {sd!r}——共用即串运行状态")
        else:
            state_dirs[sd] = pid
        # 写权不得越界（memory-bank-policy §十）：只有记忆治理归口能写团队库/项目库。
        mem = pf.get("memory") if isinstance(pf.get("memory"), dict) else {}
        writes = mem.get("write") if isinstance(mem.get("write"), list) else []
        if status == "retired" and writes:
            bad.append(f"{pid}：已退役（retired）不该有写权 {writes}")
        for w in writes:
            if not isinstance(w, str):
                bad.append(f"{pid}：memory.write 含非字符串 {w!r}")
                continue
            if w.startswith("assistant:"):
                owner = w.split(":", 1)[1]
                if owner != role:
                    bad.append(f"{pid}：写 {w!r} 不是自己的库——写权门禁只允许写本人库"
                               f"（跨库写是记忆治理归口的专项职责）")
            elif w == "agent-30bc9422":
                # 团队库（跨项目共享）只有记忆治理归口可写——队长写它就是越界。
                if role != "reinhardt":
                    bad.append(f"{pid}：写 {w!r} 超出授权——团队库只有记忆治理归口可写")
            elif w.startswith("project:"):
                # 项目库：团长可写**自己的**项目；写别的项目是越界。
                # 记忆治理归口例外——跨项目写是它的专项职责（v1.1 §5.3），
                # 但每条仍按 memory-bank-policy 分层判据判归属，判不了就不写。
                if role == "reinhardt":
                    continue
                own = str((pf.get("sandbox") or {}).get("scope") or "")
                if own.startswith("project:") and w != own:
                    bad.append(f"{pid}：写 {w!r} 不是自己的项目（sandbox.scope={own!r}）——跨项目写需明确授权")
            elif w == "personal":
                # 用户库：只有团长亲口说的偏好可写，且只限总调度（v1.1 §9.2）。
                if role != "ellen_joe":
                    bad.append(f"{pid}：写 {w!r} 超出授权——personal 只限总调度按团长亲口偏好写")
        # sandbox 必须声明权限档位（实际校验由工具层做，这里只查声明在不在）。
        sb = pf.get("sandbox")
        if not isinstance(sb, dict) or not sb.get("level"):
            bad.append(f"{pid}：缺 sandbox.level（Profile 不等于 Sandbox，但权限档位要声明）")
    if bad:
        return "fail", f"Profile 层不自洽（{len(bad)} 处）：" + "；".join(bad[:6])
    n_active = sum(1 for pf in profiles if isinstance(pf, dict) and pf.get("status") == "active")
    return "ok", (f"{len(profiles)} 个 Profile（在岗 {n_active}）：state_dir 互不共用、"
                  f"写权不越界、角色指令文件在位、状态与正本一致")


def chk_core_protocol(root: str, ms):
    """v8 L0 核心协议门禁：全员一份常驻工作契约，缺失或被削即红。

    这是 v8 取消 canon 后最要紧的一道门——Skill 按需加载，没有协议就没有兜底工作契约。
    """
    import os as _os
    import re as _re

    path = _os.path.join(root, "core", "protocol", "agent-core-protocol.md")
    if not _os.path.isfile(path):
        if not _os.path.isdir(_os.path.join(root, "roles")):
            return "skip", "没有 roles/ 也没有核心协议（v8 角色层未接入）"
        return "fail", "缺 core/protocol/agent-core-protocol.md（v8 L0 核心协议）"
    try:
        with open(path, encoding="utf-8") as fh:
            txt = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        return "fail", f"核心协议读不出来：{exc}"

    bad = []
    # v1.1 §4.2 十项常驻内容，缺一项就是「某类约束没进常驻层」。
    # 查的是「段落标题在不在」，不是「词在不在」——只查词的话，
    # 把段名改掉但正文留着（或反之）都能骗过门禁。实测踩过这个坑。
    required = (
        ("输入契约", "## 一、输入契约"),
        ("任务信封", "### 跨 Agent 任务信封"),
        ("输出契约", "## 二、输出契约"),
        ("总结槽位", "## 四、总结体例"),
        ("真实性要求", "## 五、真实性与证据"),
        ("权限边界", "## 六、权限边界与红线"),
        ("失败处理", "## 七、失败处理"),
        ("无 Skill 回退", "## 八、无 Skill 回退"),
    )
    for label, heading in required:
        if heading not in txt:
            bad.append(f"核心协议缺「{label}」段（要有 {heading!r} 标题，v1.1 §4.2 要求常驻）")
    # 「无 Skill 回退」是这个架构的关键——它没了，按需加载就等于没契约。
    if "不得假装拥有未加载的专业能力" not in txt:
        bad.append("核心协议的无 Skill 回退缺「不得假装拥有未加载的专业能力」这条")
    # 状态词封闭：四词之外的状态词会让「完成/失败」判读漂移。
    if "完成／部分完成／阻塞／失败" not in txt:
        bad.append("核心协议没有封死状态四词（完成／部分完成／阻塞／失败）")
    # 常驻层不许长胖：核心协议是每次任务都付的代价。
    n = len(txt)
    if n > 40000:
        bad.append(f"核心协议 {n} 字符超上限 40000——常驻层每多一句，全团每次任务都付代价")
    if bad:
        return "fail", "核心协议不合规： " + "；".join(bad[:5])
    return "ok", (f"核心协议在位（{n} 字符）：输入/信封/输出/总结/真实性/权限/失败处理/"
                  f"无 Skill 回退八段齐，状态四词封死")


def chk_role_instructions(root: str, ms):
    """v8 L1 角色指令门禁：按人一份，职责与权限必须明确。

    v1.1 §5.2 八项内容——缺一项就是「这个角色没有边界」，越界与推诿都从这里开始。
    """
    import json as _json
    import os as _os

    d = _os.path.join(root, "roles", "role-instructions")
    if not _os.path.isdir(d):
        if not _os.path.isdir(_os.path.join(root, "roles")):
            return "skip", "没有 roles/（v8 角色层未接入）"
        return "fail", "缺 roles/role-instructions/（v8 L1 角色指令层残缺）"

    ids_path = _os.path.join(root, "adapters", "role-person-ids.json")
    try:
        with open(ids_path, encoding="utf-8") as fh:
            ids = _json.load(fh)
    except (OSError, ValueError) as exc:
        return "fail", f"adapters/role-person-ids.json 读不出来：{exc}"
    roster = {}
    for e in (ids.get("entries") or []):
        if isinstance(e, dict) and e.get("person_role_id"):
            roster[e["person_role_id"]] = str(e.get("status") or "")

    bad, checked = [], 0
    for person, status in sorted(roster.items()):
        # 永久退役的（不在 Profile 里）不需要角色指令；待岗保留模板的（snow）需要。
        p = _os.path.join(d, f"{person}.md")
        if not _os.path.isfile(p):
            if status == "retired":
                continue  # 拉希奥/提里奥：活已由临时执行者承接，不留模板
            bad.append(f"{person}：在册（status={status}）却缺角色指令")
            continue
        try:
            with open(p, encoding="utf-8") as fh:
                txt = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            bad.append(f"{person}：角色指令读不出来：{exc}")
            continue
        checked += 1
        for label in ("## 身份", "## 核心职责", "## 负责范围", "## 管理权限",
                      "## 禁止事项", "## 任务接收与转交", "## 冲突升级", "## 交付责任"):
            if label not in txt:
                bad.append(f"{person}：角色指令缺「{label}」段（v1.1 §5.2）")
        # 待岗模板必须自报状态，免得有人照着它当在岗角色用。
        if status == "retired" and "下线待岗" not in txt:
            bad.append(f"{person}：正本 status=retired，角色指令却没写明「下线待岗」"
                       f"——会被误当在岗模板照抄")
    if bad:
        return "fail", f"角色指令不合规（{len(bad)} 处）：" + "；".join(bad[:5])
    return "ok", (f"{checked} 份角色指令：身份/职责/范围/权限/禁止/转交/升级/交付八段齐，"
                  f"待岗模板自报状态")


def chk_workflows(root: str, ms):
    """v8 L4 工作流门禁：多步骤流程必须有步骤、门点、异常分支。

    判据（v1.1 §8.1）：没有检查点与异常分支的「流程」只是文档，不是 workflow。
    """
    import os as _os

    d = _os.path.join(root, "workflows")
    # v8 已接入（有 roles/ 或 L0 核心协议）时，L4 工作流层不能缺；
    # 旧仓（两样都没有）仍按不适用跳过。
    _v8 = (_os.path.isdir(_os.path.join(root, "roles"))
           or _os.path.isfile(_os.path.join(root, "core", "protocol", "agent-core-protocol.md")))
    if not _os.path.isdir(d):
        if _v8:
            return "fail", "缺 workflows/（v8 已接入，L4 工作流层不能缺）"
        return "skip", "没有 workflows/（工作流层未接入）"
    files = sorted(f for f in _os.listdir(d) if f.endswith(".md"))
    if not files:
        return "fail", "workflows/ 是空的（目录建了就得有流程，否则只是空壳）"
    bad, checked = [], 0
    for fn in files:
        p = _os.path.join(d, fn)
        try:
            with open(p, encoding="utf-8") as fh:
                txt = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            bad.append(f"{fn} 读不出来：{exc}")
            continue
        checked += 1
        if "## 步骤" not in txt:
            bad.append(f"{fn}：缺「## 步骤」（workflow 必须有步骤顺序）")
        if "门点" not in txt:
            bad.append(f"{fn}：缺门点（每步要有能判的终点，否则是文档不是流程）")
        if "异常" not in txt:
            bad.append(f"{fn}：缺异常分支（v1.1 §8.1 要求检查点与异常处理）")
        if "## 适用" not in txt:
            bad.append(f"{fn}：缺「## 适用」（什么时候走这条、什么时候不走）")
        if "## 交付物" not in txt:
            bad.append(f"{fn}：缺「## 交付物」（转交必须有明确交付物）")
    if bad:
        return "fail", f"工作流不合规（{len(bad)} 处）：" + "；".join(bad[:5])
    return "ok", f"{checked} 条工作流：步骤/门点/异常分支/适用/交付物五项齐"
