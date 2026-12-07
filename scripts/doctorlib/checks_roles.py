#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""角色层：role-canon/projection/boundary/registry、dispatch-preset、landing-compare、persona-layer、slot-binding。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403
from .common import _load_rolelib  # noqa: F401


def _auto_landing_dirs(root: str):
    """除 OpenBot 约定目录外的自发现落点：仓根上级目录下的平铺宿主 agents 目录。

    形态是「一个目录里平铺八个 ``*.md``」（如 ``.claude/agents``／``.qoder/agents``，
    每份带 ``kai-role`` 指纹），OpenBot Agents 是「子目录＋AGENTS.md」。没有则空表，
    不硬编码本机路径——别的机器 clone 下来也能能量到。
    """
    base = _repo_parent(root)
    extra = []
    for rel in (".claude/agents", ".qoder/agents"):
        cand = os.path.join(base, rel)
        if os.path.isdir(cand) and cand not in extra:
            extra.append(cand)
    return extra


def _compare_file(base: str, name: str, path: str, checked: int, skipped: int, bad: list,
                  skip_skipped: int, canon: dict, skins: dict, rl):
    """两类宿主形态共用同一段指纹比对：读文件 → 取指纹 → 五项比对 → 计数。

    ``skip_skipped`` 是本形态的无指纹跳过计数，回传调用方做分形态 detail 报数。
    """
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        bad.append(f"{name}/{path} 读不出来：{e}")
        return
    m = KAI_ROLE_FP_RE.search(text)
    if not m:
        skip_skipped += 1
        return
    fields = dict(
        (kv.split("=", 1)[0].strip(), kv.split("=", 1)[1].strip())
        for kv in m.group(1).split()
        if "=" in kv
    )
    rid = fields.get("role_id")
    skin = fields.get("skin")
    c = canon.get(rid)
    if c is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：指纹里的 role_id={rid!r} 不在正本里")
        return
    sk = skins.get(skin)
    if sk is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：指纹里的 skin={skin!r} 不是已知皮肤")
        return
    entry = (sk.get("roles") or {}).get(rid)
    if entry is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：皮肤 {skin} 里没有角色 {rid}")
        return
    expected = {
        "canon_version": c["meta"].get("canon_version", ""),
        "canon_sha256": rl.sha256_normalized(c["raw"]),
        "skin_version": str(sk.get("skin_version", "")),
        "skin_sha256": rl.entry_sha256(entry),
    }
    checked += 1
    for key, want in expected.items():
        got = fields.get(key, "")
        if got != want:
            where = f"{name}/{os.path.basename(path)}"
            bad.append(
                f"{where}：{rid} 的 {key} 落点值 {got[:12]} ≠ 现渲值 {want[:12]}"
            )
    return checked


def _coordinator_diff_hits(node, in_coord: bool = False, faces=("ellen_joe",)) -> list[str]:
    """在一个 JSON 子树里找「对话面产出的 diff／代码改动」的结构性证据。

    v8 口径：不施工的是顶层路由人（adapters/role-person-ids.json 里 top_router 为真的），
    默认就是 ellen_joe；``coordinator`` 一并算进来是给 v7 旧记录留的残迹拦截。
    """
    hits: list[str] = []
    if isinstance(node, dict):
        role = node.get("role_id") or node.get("created_by") or node.get("role")
        coord = in_coord or (isinstance(role, str)
                             and (role in set(faces) or role == "coordinator"))
        if coord:
            for key in ("diff", "patch", "code_changes"):
                if node.get(key):
                    hits.append(key)
            changed = node.get("changed_files")
            if isinstance(changed, list) and changed:
                hits.append("changed_files")
            arts = node.get("artifacts")
            if isinstance(arts, list):
                for art in arts:
                    if not isinstance(art, dict):
                        continue
                    if str(art.get("type") or "") == "code":
                        hits.append("artifact type=code")
                    if str(art.get("format") or "").lower() in ("diff", "patch"):
                        hits.append(f"artifact format={art.get('format')}")
                    if str(art.get("uri") or "").lower().endswith((".diff", ".patch")):
                        hits.append("artifact uri=.diff/.patch")
        for value in node.values():
            hits.extend(_coordinator_diff_hits(value, coord, faces))
    elif isinstance(node, list):
        for value in node:
            hits.extend(_coordinator_diff_hits(value, in_coord))
    return hits


def _first_registry_diff(want, got, path="root"):
    """首个差异的可读路径；用于点名哪份文件/哪条/哪个字段漂了。"""
    if type(want) is not type(got):
        return f"{path} 类型 {type(got).__name__} ≠ 期望 {type(want).__name__}"
    if isinstance(want, dict):
        missing = sorted(set(want) - set(got))
        extra = sorted(set(got) - set(want))
        if missing:
            return f"{path} 缺字段 {missing[0]!r}"
        if extra:
            return f"{path} 多字段 {extra[0]!r}"
        for k in want:
            d = _first_registry_diff(want[k], got[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(want, list):
        if len(want) != len(got):
            return f"{path} 条数 {len(got)} ≠ 期望 {len(want)}"
        key = next((k for k in ("profile_id", "role_id", "profession_id")
                    if all(isinstance(x, dict) and k in x for x in want + got)), None)
        if key:
            def _key(x):
                base = str(x[key])
                return f"{base}:{x['skin']}" if "skin" in x else base
            wm = {_key(x): x for x in want}
            gm = {_key(x): x for x in got}
            for k in sorted(set(wm) | set(gm)):
                if k not in gm:
                    return f"{path} 缺 {k}"
                if k not in wm:
                    return f"{path} 多 {k}"
                d = _first_registry_diff(wm[k], gm[k], f"{path}[{k}]")
                if d:
                    return d
            return None
        for i, (a, b) in enumerate(zip(want, got)):
            d = _first_registry_diff(a, b, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if want == got else f"{path} 期望 {want!r} 实际 {got!r}"


def _landing_dirs(root: str):
    """落点目录列表：环境变量优先，其次 OpenBot 宿主约定目录，再自发现平铺宿主目录。

    环境变量 ``KAI_LANDING_DIRS`` 用分号或 os.pathsep 分隔；没配且
    ``~/OpenBot/Agents`` 不存在 ⇒ 空表（调用方按「未配置」跳过，不判红）。
    自发现只在环境变量未配置时追加，已配则完全按变量，不叠加。
    """
    raw = os.environ.get("KAI_LANDING_DIRS", "")
    dirs = []
    for chunk in re.split(r"[;%s]" % re.escape(os.pathsep), raw or ""):
        chunk = chunk.strip()
        if chunk:
            dirs.append(chunk)
    if dirs:
        return dirs
    home = os.environ.get("KAI_DOCTOR_FAKE_HOME") or os.path.expanduser("~")
    default = os.path.join(home, "OpenBot", "Agents")
    if os.path.isdir(default):
        dirs.append(default)
    dirs.extend(_auto_landing_dirs(root))
    return dirs


def _load_openbot_plan(root: str):
    """按路径加载 scripts/openbot_plan.py；CLI 与 doctor 消费同一 plan（R6）。"""
    import importlib.util
    p = os.path.join(root, "scripts", "openbot_plan.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_openbot_plan", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_memory_bindings(root: str):
    """按路径加载 scripts/memory_bindings.py；export 与 doctor 共用同一 validator（R7）。"""
    import importlib.util
    p = os.path.join(root, "scripts", "memory_bindings.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_memory_bindings", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_registry_export(root: str):
    """按路径加载 scripts/export-role-registry.py；registry 门与导出命令共用同一份。"""
    import importlib.util
    p = os.path.join(root, "scripts", "export-role-registry.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_registry_export", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _repo_parent(root: str):
    """doctor 仓根的上级目录（自发现项目宿主落点的父级锚点，不写死本机路径）。"""
    return os.path.dirname(os.path.abspath(os.path.expanduser(root)))


def chk_dispatch_preset(root: str, ms):
    """dispatch preset：框架默认 + 项目覆盖逐份校验；未知 preset 由解析口报缺件。

    ADR-0049 D6/W4：项目覆盖层（<项目>/.ai/presets）优先级最高，必须是同一批校验对象，
    否则「最高优先级的一层反而没人看」。仓根自己带 .ai/presets 时就按项目层核一遍。
    D10.5：posture=review 却带 write 只做软告警（写进 detail），不判红——schema 判不出
    语义对错，硬判会把「确实要写一点的审查」逼成改 schema。
    """
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None:
        return "skip", "没有 scripts/rolelib.py（角色层未接入）"
    r = _P(root)
    project = r if (r / rl.PROJECT_PRESETS_REL).is_dir() else None
    bad = rl.preset_problems(r, project)
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "dispatch preset 不合契约： " + "；".join(bad[:6]) + tail
    sources = rl.preset_sources(r, project)
    if not sources:
        return "skip", "没有 roles/presets（preset 未接入）"
    fw = sorted(n for n, (_, o) in sources.items() if o == "framework")
    pj = sorted(n for n, (_, o) in sources.items() if o == "project")
    msg = f"{len(fw)} 个框架 preset 合法：{'、'.join(fw)}"
    if pj:
        msg += f"；项目覆盖 {len(pj)} 份（{'、'.join(pj)}）"
    warns = rl.preset_semantic_warnings(r, project)
    if warns:
        msg += "；软告警：" + "；".join(warns[:4])
        if len(warns) > 4:
            msg += f"（共 {len(warns)} 条）"
    return "ok", msg


def chk_landing_compare(root: str, ms):
    """落点对照（v8 口径）：落点里的 v8 指纹必须与现拼一致。

    治的病与 v7 一样——正本改了、落点没跟上。变的是比对物：v8 不再有 canon×皮肤，
    指纹换成 ``<!-- kai-v8 profile=… role=… core_protocol_sha256=… role_instruction_sha256=… -->``。
    判据：
    - 落点里带 kai-v8 指纹的，四项逐字比对现拼结果（profile／role／两个 hash），且 source 指向真实文件；
    - 落点里还留 v7 的 ``<!-- kai-role … -->`` 指纹，算旧链残留（旧链已退役，落点不该再声称自己是它）；
    - 没有任何指纹的宿主文件按宿主自维护处理，只计数不判红（v8 的提示词是现拼现用，不落盘）。
    """
    import re as _re
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None:
        return "skip", "没有 scripts/rolelib.py（角色层未接入）"
    dirs = _landing_dirs(root)
    if not dirs:
        return "skip", "未配置落点目录（KAI_LANDING_DIRS 或 ~/OpenBot/Agents），跳过"
    try:
        profiles = rl.load_profiles(_P(root))
    except Exception as e:
        return "fail", f"profiles.json 读不出来：{e}"
    if not profiles:
        return "fail", "adapters/profiles.json 没有可用 Profile：落点无从对照"

    # 现拼一份索引：profile → 应为的指纹字段
    expect = {}
    for pid in sorted(profiles):
        try:
            text = rl.render_v8_prompt(_P(root), pid)
        except Exception as e:
            return "fail", f"Profile {pid} 拼不出来：{e}"
        head = text.splitlines()[0]
        fields = dict((kv.split("=", 1)[0].strip(), kv.split("=", 1)[1].strip())
                      for kv in head.strip("<!-> ").split() if "=" in kv)
        expect[pid] = fields

    fp_v8 = _re.compile(r"<!--\s*kai-v8\s+(.*?)-->", _re.S)
    fp_v7 = _re.compile(r"<!--\s*kai-role\s+")
    checked = 0
    skipped = 0
    bad = []
    for base in dirs:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            sub = os.path.join(base, name)
            path = os.path.join(sub, "AGENTS.md")
            if not os.path.isfile(path):
                path = sub if name.endswith(".md") and os.path.isfile(sub) else None
            if not path:
                continue
            try:
                text = open(path, encoding="utf-8").read()
            except OSError as e:
                bad.append(f"{name} 读不出来：{e}")
                continue
            if fp_v7.search(text) and not fp_v8.search(text):
                bad.append(f"{name}：仍是 v7 的 kai-role 指纹，旧渲染链已退役，落点不该再声称 v7")
                continue
            m = fp_v8.search(text)
            if not m:
                skipped += 1
                continue
            got = dict((kv.split("=", 1)[0].strip(), kv.split("=", 1)[1].strip())
                       for kv in m.group(1).split() if "=" in kv)
            pid = got.get("profile", "")
            want = expect.get(pid)
            if want is None:
                bad.append(f"{name}：指纹里的 profile={pid!r} 不在 adapters/profiles.json")
                continue
            checked += 1
            for key in ("role", "core_protocol_sha256", "role_instruction_sha256"):
                if got.get(key, "") != want.get(key, ""):
                    bad.append(f"{name}：{pid} 的 {key} 落点值 {str(got.get(key))[:12]} "
                               f"≠ 现拼值 {str(want.get(key))[:12]}")
            src = got.get("source", "")
            if src and not os.path.isfile(os.path.join(root, *src.split("/"))):
                bad.append(f"{name}：指纹里的 source={src} 在仓里找不到")
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "落点与现拼不一致：" + "；".join(bad[:6]) + tail
    return "ok", (f"{checked} 份落点带 v8 指纹且与现拼一致；"
                  f"{skipped} 份宿主自维护文件无指纹（v8 提示词现拼不落盘，不计红）")


def chk_role_boundary(root: str, ms):
    """角色边界对账（ADR-0036 D6，v8 口径）：对话面 ellen_joe 只调度；产物含 diff / 代码改动即红。"""
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None or not os.path.isdir(os.path.join(root, "roles")):
        return "skip", "没有 roles/ 或 scripts/rolelib.py（角色层未接入）"
    bad: list[str] = []
    # v8：对话面是 ellen_joe（总调度），边界对账挂到这个人的角色指令上
    coord = os.path.join(root, "roles", "role-instructions", "ellen_joe.md")
    if not os.path.isfile(coord):
        bad.append("缺 roles/role-instructions/ellen_joe.md（对话面角色指令）")
    else:
        text = open(coord, encoding="utf-8").read()
        for phrase in ("小修补", "小调查", "自办硬门槛"):
            if phrase in text:
                bad.append(f"ellen_joe 角色指令仍写「{phrase}」：旧口径把「不干」焊在调度上"
                           f"（v8 口径：干不干看角色指令给的职责，对话面只调度）")
    gold = os.path.join(root, "core", "skills", "gold", "SKILL.md")
    if os.path.isfile(gold):
        text = open(gold, encoding="utf-8").read()
        for phrase in ("免票热修", "默认 0 个子代理"):
            if phrase in text:
                bad.append(f"gold 仍写「{phrase}」：热修例外已退役，施工一律派 worker")
    adr20 = os.path.join(root, "docs", "adr", "0020-ace-pilot-expedited-lane.md")
    if os.path.isfile(adr20):
        text = open(adr20, encoding="utf-8").read()
        if "ADR-0036" not in text:
            bad.append("ADR-0020 D5 未登记退役（应由 ADR-0036 D6 取代）")

    # 谁是对话面（只调度、不施工）：顶层路由人，默认 ellen_joe（ADR-0053 D2）
    faces = {"ellen_joe"}
    try:
        _rlm = _load_rolelib(root)
        if _rlm is not None:
            for _pid, _rec in (_rlm.load_person_role_ids(root) or {}).items():
                _tr = str((_rec or {}).get("top_router") or "").strip().lower()
                if _tr in ("true", "1", "yes"):
                    faces.add(_pid)
    except Exception:
        pass
    faces_t = tuple(sorted(faces))

    runs = os.path.join(root, ".coding", "runs")
    scanned = 0
    if os.path.isdir(runs):
        for base, dirs, files in os.walk(runs):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
            for fn in sorted(files):
                if not fn.lower().endswith(".json"):
                    continue
                p = os.path.join(base, fn)
                try:
                    data = json.loads(open(p, encoding="utf-8").read())
                except (OSError, ValueError):
                    continue
                scanned += 1
                rel = os.path.relpath(p, root).replace("\\", "/")
                for hit in _coordinator_diff_hits(data, False, faces_t):
                    bad.append(f"{rel}：对话面（{'、'.join(faces_t)}）产物含 {hit}（主 AI 不施工）")
                    if len(bad) >= 6:
                        break
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "角色边界对账失败： " + "；".join(bad[:6]) + tail
    run_note = f"运行记录 {scanned} 份，无对话面代码产物" if runs else "无 .coding/runs（运行面未接入）"
    return "ok", (f"对话面（{'、'.join(faces_t)}）只调度、gold 无热修例外、"
                  f"ADR-0020 D5 已退役；{run_note}")


def chk_role_registry(root: str, ms):
    """registry 与正本一致：canon/skin/persona 任一漂移或手改 registry 都红。

    R7: 先跑 memory bindings 完整性（人物存在／bank 命名与层归属／退役／
    唯一活跃绑定）；绑定坏了直接红，不只比“生成物等于生成器结果”。
    缺绑定正本失败关闭（不再输出空绑定当待办）。
    """
    from pathlib import Path as _P
    mb = _load_memory_bindings(root)
    if mb is None:
        return "skip", "没有 scripts/memory_bindings.py（绑定校验未接入）"
    binding_problems = mb.validate(_P(root))
    if binding_problems:
        tail = f"（共 {len(binding_problems)} 处）" if len(binding_problems) > 6 else ""
        return "fail", "memory 绑定不合完整性： " + "；".join(binding_problems[:6]) + tail
    mod = _load_registry_export(root)
    if mod is None:
        return "skip", "没有 scripts/export-role-registry.py（registry 导出未接入）"
    if not os.path.isdir(os.path.join(root, "roles", "registry")):
        return "fail", "registry 未导出：缺 roles/registry/"
    try:
        expected = mod.build_registries(_P(root))
    except Exception as exc:
        return "fail", f"registry 重建失败：{exc!r}"
    for rel, want in sorted(expected.items()):
        p = os.path.join(root, "roles", "registry", *rel.split("/"))
        if not os.path.isfile(p):
            return "fail", f"registry 未导出：缺 {rel}"
        try:
            with open(p, encoding="utf-8") as f:
                got = json.load(f)
        except Exception as exc:
            return "fail", f"{rel} 不是合法 JSON：{exc}"
        if got != want:
            return "fail", (f"registry 与正本不一致：{rel} → "
                            f"{_first_registry_diff(want, got)}；手改或未重导出")
    return "ok", "1 份 profile registry 与各 Profile 的核心协议＋角色指令指纹一致"


def chk_slot_binding(root: str, ms):
    """槽位绑定：slot_sources 里点名的机器面字段，必须还活着在该人的角色指令里。

    「绑定」光查得出「没写」不够——还要查得出「写的那个字段已经不存在了」。
    提取 slot_sources 里的 ASCII 标识符（字段名／枚举值），逐个在该人的
    roles/role-instructions/<person>.md 里找。找不到即红。
    v8 起正本是角色指令（人是唯一运行实体；canon 层已退役）。
    """
    import json as _json
    import re as _re
    sp = os.path.join(root, "roles", "summary-slots.json")
    if not os.path.isfile(sp):
        return "skip", "没有 roles/summary-slots.json"
    try:
        data = _json.loads(open(sp, encoding="utf-8").read())
    except Exception as e:
        return "fail", f"summary-slots.json 读不出来：{e}"
    roles = data.get("roles") or {}
    if not roles:
        return "fail", "summary-slots.json 没有 roles"

    ident = _re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[\])?")
    bad = []
    checked = 0
    for rid, entry in sorted(roles.items()):
        src = (entry or {}).get("slot_sources") or {}
        canon_p = os.path.join(root, "roles", "role-instructions", f"{rid}.md")
        if not os.path.isfile(canon_p):
            bad.append(f"{rid}：缺角色指令正本 roles/role-instructions/{rid}.md")
            continue
        with open(canon_p, encoding="utf-8") as fh:
            canon_text = fh.read()
        haystack = canon_text
        for k in ("done", "open", "ask"):
            blob = str(src.get(k) or "")
            for tok in ident.findall(blob):
                if len(tok) < 5:
                    continue
                checked += 1
                if tok not in haystack:
                    bad.append(f"{rid}.slot_sources.{k}：点名的「{tok}」在该人的角色指令里"
                               f"找不到（字段被删或改名了？）")
    if bad:
        return "fail", "槽位绑定失效： " + "；".join(bad[:6])
    return "ok", f"槽位绑定有效：{len(roles)} 个人的 {checked} 个字段名都能在各自角色指令里找到"


def chk_openbot_projection(root: str, ms):
    """OpenBot agent 的 AGENTS.md 必须是仓内正本 adapters/openbot/agents/<person>.md 的投影。

    R6: 与 render-openbot.py 消费同一 plan（scripts/openbot_plan.py）。
    「未配置」（无映射／无源目录）→ skip；「已配置但缺源」→ fail，不静默缩小验证集合。
    OpenBot 的「助手设置 → 指令」只认工作区内的实体文件（指向工作区外的路径会被
    拒），所以判据是「落点 == 正本＋指纹」：落后、缺失或被换成软链都判红。
    """
    plan_mod = _load_openbot_plan(root)
    if plan_mod is None:
        return "skip", "没有 scripts/openbot_plan.py（OpenBot 投影 plan 未接入）"
    plan = plan_mod.build_plan(root)
    if not plan["configured"]:
        return "skip", plan["reason"] or "OpenBot 投影未配置"
    # 已配置但缺源：先报缺件——落点目录在不在都不影响这个结论。
    if plan["problems"]:
        tail = f"（共 {len(plan['problems'])} 处）" if len(plan["problems"]) > 6 else ""
        return "fail", "OpenBot 投影缺正本源：" + "；".join(plan["problems"][:6]) + tail
    home = os.environ.get("KAI_DOCTOR_FAKE_HOME") or os.path.expanduser("~")
    agents_root = os.path.join(home, "OpenBot", "Agents")
    if not os.path.isdir(agents_root):
        return "skip", "没有 ~/OpenBot/Agents（OpenBot 未装在本机）"
    pending = plan.get("pending") or []
    pend_tail = (f"；候选席位 {len(pending)} 席未落点（{'、'.join(pending)}，待 OpenBot 建 agent）"
                 if pending else "")
    checked, bad = 0, []
    for e in plan["entries"]:
        person, agent, src = e["person"], e["agent"], e["source"]
        target = os.path.join(agents_root, agent, "AGENTS.md")
        want = plan_mod.fingerprint(person, src, root)
        if os.path.islink(target):
            bad.append(f"{person}: AGENTS.md 是软链（OpenBot 不接受工作区外的指令路径）")
            continue
        if not os.path.isfile(target):
            bad.append(f"{person}: 缺 AGENTS.md")
            continue
        with open(target, encoding="utf-8-sig") as f:
            got = f.read()
        with open(src, encoding="utf-8") as f:
            src_body = f.read()
        # 投影期望值＝正本正文 + 本角色覆盖层段（开关关着时 with_override 原样返回）。
        want_body = plan_mod.with_override(person, root, src_body).strip()
        head = got.splitlines()[0].strip() if got.strip() else ""
        if head != want:
            bad.append(f"{person}: 投影指纹落后于正本")
        elif got.split("\n\n", 1)[-1].strip() != want_body:
            bad.append(f"{person}: 投影正文与正本（含覆盖层）不一致")
        else:
            checked += 1
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "OpenBot 投影落后于正本：" + "；".join(bad[:6]) + tail
    return "ok", f"{checked} 份 OpenBot AGENTS 投影与正本一致{pend_tail}"


def chk_memory_quality(root: str, ms):
    """记忆质量：只判可判定项（ADR-0049 D11.5），不做语义评分。

    判据：① bank↔layer 双射（一个库恰属一层）；② canon 的 bank_id 恒 null；
    ③ 策略里的四小节在（常驻预算／数据分治／过期不删／分层用模型），防口径漂移。
    """
    import json as _json
    import os as _os
    import re as _re

    mb_path = _os.path.join(root, "roles", "memory-bindings.json")
    pol_path = _os.path.join(root, "roles", "memory-bank-policy.md")
    if not _os.path.isfile(mb_path) or not _os.path.isfile(pol_path):
        return "skip", "记忆层未接入（缺 memory-bindings.json 或 memory-bank-policy.md）"
    try:
        with open(mb_path, encoding="utf-8") as fh:
            mb = _json.load(fh)
    except (OSError, ValueError) as exc:
        return "fail", f"memory-bindings.json 读不出：{exc}"

    bad = []
    banks = mb.get("banks") if isinstance(mb.get("banks"), dict) else {}
    layers = mb.get("layers") if isinstance(mb.get("layers"), dict) else {}
    if not banks or not layers:
        return "fail", "memory-bindings.json 缺 banks 或 layers（绑定表被掏空）"
    declared = set()
    for name in sorted(layers):
        spec = layers[name]
        ids = spec.get("bank_ids") if isinstance(spec, dict) else None
        if not isinstance(ids, list) or not ids:
            bad.append(f"层 {name} 没有 bank_ids")
            continue
        for b in ids:
            if b in declared:
                bad.append(f"bank {b} 同时挂在两层（双射破坏）")
            declared.add(b)
    for b in sorted(set(banks) - declared):
        bad.append(f"bank {b} 没归到任何一层")
    for b in sorted(declared - set(banks)):
        bad.append(f"层里声明的 bank {b} 在 banks 里没说明")

    # v8：职业模板层（roles/canon）已退役，bank_id 恒 null 的口径改由角色指令承接。
    roles_dir = _os.path.join(root, "roles", "role-instructions")
    if _os.path.isdir(roles_dir):
        for name in sorted(_os.listdir(roles_dir)):
            if not name.endswith(".md"):
                continue
            with open(_os.path.join(roles_dir, name), encoding="utf-8") as fh:
                for no, line in enumerate(fh, 1):
                    if _re.match(r"^\s*bank_id\s*:\s*(?!null\s*$|~\s*$|$)\S", line):
                        bad.append(f"roles/role-instructions/{name}:{no} 的 bank_id 非 null（角色指令恒 null）")

    with open(pol_path, encoding="utf-8") as fh:
        pol_txt = fh.read()
    for section in ("常驻预算", "数据分治", "过期不删除", "分层用模型"):
        if section not in pol_txt:
            bad.append(f"memory-bank-policy.md 缺「{section}」口径")

    # §七 写入时机分级：枚举就是窄口的边界（ADR-0049 W6），少一类等于有人把口子改宽，
    # 多一类也得人看——这里只判「还在不在」，判不了改得对不对。
    sec7 = pol_txt.split("## 七", 1)
    if len(sec7) < 2:
        bad.append("memory-bank-policy.md 缺 §七（写入时机分级与分层写权）")
    else:
        body7 = sec7[1]
        for label in ("纠正", "明确偏好", "明确约定", "重要时刻判定", "重复模式"):
            if label not in body7:
                bad.append(f"§七 缺「{label}」这一类，窄口边界已漂移")
        if "立即写入" not in body7:
            bad.append("§七 没有任何「立即写入」类，即时窄口被关死")
        if "先候选" not in body7:
            bad.append("§七 没有「先候选」类，推断项会绕过候选直写")

    # §十 写权门禁（ADR-0053 D2 红线）：先于工服复用上线。
    # 判的都是能机械判的——判不了的语义留给人和 §二 判据。
    sec10 = pol_txt.split("## 十、", 1)
    if len(sec10) < 2:
        bad.append("memory-bank-policy.md 缺 §十（写权门禁）")
    else:
        body10 = sec10[1].split("## 十一", 1)[0]
        for label in ("只写自己的库", "临时工不写库", "单一执笔人", "禁止臆造 bank_id"):
            if label not in body10:
                bad.append(f"§十 缺「{label}」这条写权约束，口子被改宽了")
    # §九 创作域四层判据：不新增第五层，复用四层。
    sec9 = pol_txt.split("## 九、", 1)
    if len(sec9) < 2:
        bad.append("memory-bank-policy.md 缺 §九（创作域写入判据）")
    else:
        body9 = sec9[1].split("## 十、", 1)[0]
        if "不新增第五层" not in body9:
            bad.append("§九 没说清「创作域不新增第五层」——有人加层就没人拦")
        if "不建替代库" not in body9:
            bad.append("§九 缺占位期规则「不建替代库」（会出现一人两库）")

    # 写权门禁的机械面：绑定表里每人只有一个可写人物库，工服模板恒 null。
    # 「一人两库」是串库的起点，这条能机械判——判得了就必须判。
    agents_map = mb.get("agents") if isinstance(mb.get("agents"), dict) else {}
    person_bank_count = {}
    for aid, spec in agents_map.items():
        if not isinstance(spec, dict):
            continue
        bid = spec.get("bank_id")
        if not isinstance(bid, str) or not bid.startswith("assistant:"):
            continue
        person_bank_count.setdefault(bid, []).append(aid)
    for bid, aids in sorted(person_bank_count.items()):
        if len(aids) > 1:
            bad.append(f"人物库 {bid} 被绑给多个人（{'、'.join(sorted(aids))}）"
                       f"——一人一库破了，串库从这里开始")

    # dream.py 阈值：档位只认 light/strong 两个抽象值，写死模型名即违反 D11.4；
    # 分歧阈值必须在 (0,1) 开区间，否则「交 strong 判」永远不会触发。
    dream_path = _os.path.join(root, "scripts", "dream.py")
    if not _os.path.isfile(dream_path):
        bad.append("缺 scripts/dream.py（记忆整理 job 执行体）")
    else:
        with open(dream_path, encoding="utf-8") as fh:
            dr = fh.read()
        for const, want in (("MODEL_TIER_LIGHT", "light"), ("MODEL_TIER_STRONG", "strong")):
            m = _re.search(r'^%s\s*=\s*"([^"]*)"' % const, dr, _re.M)
            if not m:
                bad.append(f"dream.py 缺常量 {const}")
            elif m.group(1) != want:
                bad.append(f'dream.py 的 {const}="{m.group(1)}"，档位只许抽象名 "{want}"，不许写死模型')
        m = _re.search(r"^ESCALATE_SCORE\s*=\s*([0-9.]+)", dr, _re.M)
        if not m:
            bad.append("dream.py 缺 ESCALATE_SCORE 分歧阈值")
        else:
            try:
                esc = float(m.group(1))
            except ValueError:
                esc = -1.0
            if not 0.0 < esc < 1.0:
                bad.append(f"dream.py 的 ESCALATE_SCORE={m.group(1)} 不在 (0,1) 开区间，升档永远不触发")
        for fn in ("tier_for_conflict", "write_channel", "apply_resident_budget"):
            if ("def %s(" % fn) not in dr:
                bad.append(f"dream.py 缺 {fn}()，分层/窄口/预算无落点")
        m = _re.search(r"^RESIDENT_MAX_PER_BANK\s*=\s*(\d+)", dr, _re.M)
        if not m:
            bad.append("dream.py 缺 RESIDENT_MAX_PER_BANK 常驻预算上限")
        elif not 1 <= int(m.group(1)) <= 50:
            bad.append(f"dream.py 的 RESIDENT_MAX_PER_BANK={m.group(1)} 不在 1~50 合理区间")
        if _re.search(r'^\s*MODEL_TIER_\w+\s*=\s*"(?!light"|strong")', dr, _re.M):
            bad.append("dream.py 出现 light/strong 之外的档位名")

    if bad:
        return "fail", "；".join(bad[:6])
    return "ok", (f"{len(banks)} 个库 / {len(layers)} 层双射，canon bank_id 恒 null，"
                  f"四节口径齐，§七 枚举在，dream 档位与阈值在")

