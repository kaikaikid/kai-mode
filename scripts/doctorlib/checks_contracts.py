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


def chk_emoji_derivation(root: str, ms):
    """表情派生门（口径：表情归皮肤，不归角色）。

    表情的唯一家是皮肤（roles/skins/<skin>.json）：该角色的 summary_emoji
    是主表情，summary_emoji_situational 是分档表情。正本里硬抄一个字面量，
    就是皮肤与正本两份家——皮肤改了表情，正本会悄悄漂。

    两皮主题不同（酒馆皮 🦈／通用皮 📔，通用皮里 📔 表示「记了一条」），
    因此判据是「同皮内部自洽」：同一张皮里该角色出现的表情，必须落在本皮
    summary_emoji ＋ summary_emoji_situational 的允许集内；两皮之间不要求
    逐角色一致，各留各的主题表情。正本（roles/canon/*.md）只许引用皮肤给
    的表情概念，不许出现表情字面量。
    """
    import json as _json
    bad = []

    def _norm(e: str) -> str:
        # 变体选择符（VS15/VS16）会被 EMOJI_RE 切成独立字符，比较前先抹平。
        return e.replace("\ufe0f", "").replace("\ufe0e", "")

    seen = 0
    for skin in ("generic", "guild"):
        fp = os.path.join(root, "roles", "skins", f"{skin}.json")
        if not os.path.isfile(fp):
            return "skip", f"没有 roles/skins/{skin}.json"
        try:
            data = _json.loads(open(fp, encoding="utf-8").read())
        except Exception as e:
            return "fail", f"{skin}.json 读不出来：{e}"
        for rid, r in sorted((data.get("roles") or {}).items()):
            if not isinstance(r, dict):
                continue
            main = str(r.get("summary_emoji") or "")
            if not main:
                bad.append(f"{skin}/{rid}：没有 summary_emoji——表情必须由皮肤给值")
                continue
            situ = {str(k) for k in (r.get("summary_emoji_situational") or {})}
            allowed = {_norm(main)} | {_norm(k) for k in situ}
            allowed.discard("")

            def _ok(hit: str) -> bool:
                h = _norm(hit)
                if not h:
                    return True
                return h in allowed or any(a.startswith(h) or h.startswith(a) for a in allowed)

            # 同皮内部自洽：本皮该角色的其它字段不许出现放不进来的表情。
            for k, v in r.items():
                if k in ("summary_emoji", "summary_emoji_situational"):
                    continue
                for hit in EMOJI_RE.findall(_json.dumps(v, ensure_ascii=False)):
                    if not _ok(hit):
                        bad.append(f"{skin}/{rid}.{k}：表情「{hit}」不在本皮允许集"
                                   f"（{main}{'／' + ''.join(situ) if situ else ''}）里")
                        break
            seen += 1
            # 正本只该引用皮肤的表情，不硬抄字面量。
            canon_p = os.path.join(root, "roles", "canon", f"{rid}.md")
            if os.path.isfile(canon_p):
                body = open(canon_p, encoding="utf-8").read()
                hit = next((h for h in EMOJI_RE.findall(body) if _norm(h)), "")
                if hit:
                    bad.append(f"{rid}.md：正本里出现表情「{hit}」——表情的唯一家是皮肤，"
                               f"正本只该引用它，不硬抄字面量")
    if bad:
        return "fail", "表情派生漂移： " + "；".join(bad[:6])
    if not seen:
        return "skip", "皮肤里没有可校验的角色"
    return "ok", "每张皮内部表情自洽（同皮表达式只取本皮 summary_emoji 与分档表情；两皮各留各的主题）"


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
    """共享契约一个家：canon 不许抄共享块，渲染必须四块都在且顺序正确。

    机器面规格（信封头三行、claims 四类、状态词）与输出契约（详略 D0–D3、载体枚举）现在住共享块，
    由渲染器逐字前置。canon 里若还抄一份，就是第二个可写家——八份各抄一遍
    必然漂；抄之前那句「见 roles/xxx.md」更是死指针（子代理没有读仓的工具）。
    """
    from pathlib import Path as _P
    cdir = os.path.join(root, "roles", "canon")
    if not os.path.isdir(cdir):
        return "skip", "没有 roles/canon/（角色层未接入）"
    sys.path.insert(0, os.path.join(root, "scripts"))
    try:
        import rolelib as _rl
    except Exception as e:
        return "fail", f"scripts/rolelib.py 不可导入：{e}"
    errs = []
    # (1) canon 不许抄共享块内容，也不许留死指针
    banned = (
        "`schema_version`", "`idempotency_key`", "`fact` 必带 `evidence_refs`",
        "Writing（文字）", "Video（视频）",
        "状态词只用：完成 / 部分完成 / 阻塞 / 失败",
    )
    for rid in _rl.ROLE_IDS:
        p = _P(root) / "roles" / "canon" / f"{rid}.md"
        if not p.is_file():
            errs.append(f"{rid} 缺正本")
            continue
        text = p.read_text(encoding="utf-8")
        for b in banned:
            if b in text:
                errs.append(f"roles/canon/{rid}.md 抄了共享块内容「{b}」"
                            f"（规格只有共享块一个家）")
    # (2) 渲染：四块共享契约都在，且顺序正确
    # 判据是「合成基准」而不是「正本全文」：该角色有覆盖层且开关开着时，基准换成
    # 覆盖层正文（正本一字不改）。覆盖层不存在时 effective_block 逐字等于正本，
    # 行为与改造前完全一致——回滚天然成立，不用把门改回去。
    head_kinds = (
        ("## 输入契约", "input"),
        ("## 信封规格", "envelope"),
        ("## 输出契约", "output"),
        ("## 总结体例", "summary"),
    )
    for rid in _rl.ROLE_IDS:
        heads = [(h, _rl.effective_block(_P(root), rid, k)) for h, k in head_kinds]
        for sk in _rl.SKINS:
            try:
                rendered = _rl.render_prompt(_P(root), rid, sk)
            except Exception as e:
                errs.append(f"{rid}/{sk} 渲染失败：{e}")
                continue
            pos = []
            for head, block in heads:
                if block not in rendered:
                    errs.append(f"{rid}/{sk} 渲染里缺共享块「{head}」")
                    pos.append(-1)
                    continue
                pos.append(rendered.index(block))
            if pos[0] < 0:
                continue
            if rendered.find("## identity") > pos[0]:
                errs.append(f"{rid}/{sk} 的 identity 排在共享契约之后（人格应在前）")
            if any(pos[i] >= pos[i + 1] for i in range(len(pos) - 1)):
                errs.append(f"{rid}/{sk} 共享块顺序不对（应按 输入契约→信封规格→输出契约→总结体例）")
    # (3) 覆盖层反向检查：可以裁结构条文（首行结论／四段段名／三槽总结），
    # 但不许裁安全与红线句子。与开关无关——文件在就先验，关着也不放过。
    ovdir = _P(root) / _rl.OUTPUT_OVERRIDE_DIR_REL
    if ovdir.is_dir():
        for f in sorted(ovdir.glob("*.md")):
            if f.name == "README.md":
                continue
            stem = f.name[:-3]
            r, _, kind = stem.partition(".")
            if not kind or kind not in _rl.OVERRIDE_KINDS:
                errs.append(f"roles/output-override/{f.name} 命名不合规"
                            f"（应为 <角色>.<类型>.md，类型限 {_rl.OVERRIDE_KINDS}）")
                continue
            if r not in _rl.override_ids(_P(root)):
                errs.append(f"roles/output-override/{f.name} 的「{r}」既不在 ROLE_IDS 也不在"
                            f"人物卡映射层里（覆盖层只认这两类键）")
                continue
            errs += _rl.check_override_text(r, kind, f.read_text(encoding="utf-8"))
    if errs:
        return "fail", "共享契约一个家不过： " + "；".join(errs[:6])
    return "ok", (f"canon 零抄写（{len(_rl.ROLE_IDS)} 份）；"
                  f"四块共享契约在 {len(_rl.ROLE_IDS)}×{len(_rl.SKINS)} 份渲染里齐全且顺序正确")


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
    entry = (data.get("roles") or {}).get("coordinator") or {}
    marks = {k: str(entry.get(k) or "").strip() for k in ("done", "open", "ask", "none")}
    title = str(entry.get("title") or "").strip()
    from pathlib import Path as _P
    emoji = ""
    try:
        import rolelib as _rl
        emoji = str((_rl.load_skin(_P(root), "guild")["roles"]["coordinator"]
                     .get("summary_emoji") or "")).strip()
    except Exception as e:
        return "fail", f"读 coordinator 的 summary_emoji 失败：{e}"
    if not all(marks.values()) or not title:
        return "fail", "summary-slots.json 缺 coordinator 的槽位标记词或标题动作短语"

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

    gold = os.path.join(root, "core", "skills", "gold", "SKILL.md")
    if os.path.isfile(gold):
        text = open(gold, encoding="utf-8").read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/SKILL.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask", "none"):
            if marks[k] and marks[k] in text:
                bad.append(f"gold/SKILL.md：硬编码了 coordinator 的槽位词「{marks[k]}」；只许短指针")
        if not any(ptr in text for ptr in ("roles/output-contract.md", "roles/summary-convention.md", "roles/summary-slots.json")):
            bad.append("gold/SKILL.md：缺指向输出契约/总结体例/措辞唯一家的短指针")
    else:
        bad.append("gold/SKILL.md：文件不在")

    cmds = os.path.join(root, "core", "skills", "gold", "references", "commands.md")
    if os.path.isfile(cmds):
        with open(cmds, encoding="utf-8") as fh:
            text = fh.read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/references/commands.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask"):
            if marks[k] in text:
                bad.append(f"gold/references/commands.md：硬编码了 coordinator 的标记词"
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
    sanctioned = {"core/skills/gold/SKILL.md", "docs/eval-cases.md"}
    generated = "core/skills/kai-persona-deep/resources"   # 由 persona depth 生成的投影，不算拷贝
    home = "roles/summary-slots.json"                      # 唯一家自身
    for tree in ("core", "docs", "roles"):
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
                        bad.append(f"{rel}：出现了 coordinator 的槽位标记词「{marks[k]}」"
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
