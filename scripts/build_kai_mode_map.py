#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kai-mode 结构与数据流转图 —— 源驱动生成器。

设计原则：
  1. 页面里每一块内容都由本脚本现场读取源文件派生，不写死任何结论；
  2. 每个数据点带「来源徽标」（相对路径 + 行号/键路径）；
  3. 生成时记录所有源文件的 mtime 与 sha1 前 8 位，源文件一变、重跑即更新；
  4. 读不到的项显式标「未读取到」，绝不臆造。

用法（在仓根执行）：
  python scripts/build_kai_mode_map.py
  python scripts/build_kai_mode_map.py --out /tmp/x.html --doctor
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.dirname(_HERE)            # 本脚本在 <repo>/scripts/ 下，默认取上一级为仓根
OUT_DEFAULT = os.path.join(REPO_DEFAULT, "kai-mode-structure-flow.html")

if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import build_ui  # noqa: E402  统一外壳与令牌（scripts/build_ui.py）

# 首屏主图：archify 生成的矢量图（由 scripts/publish_structure.py 预处理后落到此路径）。
# 找不到就退回四张 CSS 卡片——绝不留空白首屏，也不静默假装有图。
INLINE_SVG_DEFAULT = os.path.join(REPO_DEFAULT, "temp", "structure.inline.svg")


_SVG_PALETTE = {
    # 导出工具新版本带入的冷色（Tailwind slate/cyan 系），统一归到主站令牌锚点
    "#0F172A": "#141310",   # 深底 / 遮罩 / 工具栏菜单底
    "#22D3EE": "#C9B8FF",   # 前端泳道描边（青 → 紫）
    "#67E8F9": "#C9B8FF",   # 同族浅青兜底
    "#0B0A09": "#141310",
    "#0B0A09": "#141310",
    "#0B0A09": "#141310",
    "#141310": "#141310",
    "#FFFFFF": "#FFFFFF",
    "#F2F2F0": "#F2F2F0",
    "#BE9344": "#BE9344",
    "#BE9344": "#BE9344",
    "#BE9344": "#BE9344",
    "#BE9344": "#BE9344",
    "#C9B8FF": "#C9B8FF",
    "#C9B8FF": "#C9B8FF",
    "#6C8544": "#6C8544",
    "#6C8544": "#6C8544",
}


def _retire_svg_palette(txt: str) -> str:
    """SVG 由外部工具产出、色板不受本仓控制；内联前统一过一次退役色映射。"""
    # 映射表键按可读性写大写，查找统一走小写，避免大小写失配导致映射空转
    table = {k.lower(): v for k, v in _SVG_PALETTE.items()}

    def repl(m):
        return table.get(m.group(0).lower(), m.group(0))
    return re.sub(r"#[0-9a-fA-F]{6}\b", repl, txt)


def load_inline_svg() -> str:
    """读取预处理好的内联 SVG 片段；不存在或不是 svg 时返回空串（调用方回退到卡片）。"""
    path = os.environ.get("KAI_STRUCTURE_SVG") or INLINE_SVG_DEFAULT
    try:
        with open(path, encoding="utf-8") as fh:
            txt = fh.read().strip()
    except OSError:
        return ""
    if "<svg" not in txt or "</svg>" not in txt:
        return ""
    return _retire_svg_palette(txt)

# 排障手册的 artifact 地址：本页只放「去排障」的出口，排障正文不在这里写。
# 换机器/换端口时用环境变量覆盖，不把地址散落在正文里。
TROUBLESHOOT_URL = os.environ.get(
    "KAI_TROUBLESHOOT_URL",
    "http://127.0.0.1:3425/a/fzy2gg4mvdy3nft5fik7waudzm/",
)

# 手册本体留在本地文件夹（九页 + assets），其余三页在 magpie artifacts 上。
# 与 manual/assets/manual.js 的 ENTRIES 保持同一套顺序与名字。
MANUAL_URL = os.environ.get(
    "KAI_MANUAL_URL",
    "file:///D:/kaikaikid/tools/kai-mode/manual/index.html",
)
STRUCTURE_URL = os.environ.get(
    "KAI_STRUCTURE_URL",
    "http://127.0.0.1:3425/a/dz7lr27xqsanj2vpmwoje7g6fi/",
)
CONSOLE_URL = os.environ.get(
    "KAI_CONSOLE_URL",
    "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/",
)


# ---------------------------------------------------------------- 四入口（唯一来源 ui/pages.json）
# 入口顺序、label 一律读注册表，本脚本不再手写跨页 href。
ENTRY_URL = {
    "manual": MANUAL_URL,
    "structure": STRUCTURE_URL,
    "troubleshoot": TROUBLESHOOT_URL,
    "console": CONSOLE_URL,
}


def _file_url(rel: str) -> str:
    return "file:///" + os.path.join(REPO_DEFAULT, rel.replace("/", os.sep)).replace("\\", "/")


def entries_html(active: str = "structure") -> str:
    """按 ui/pages.json 的 entries 渲染四入口；本页加 aria-current。注册表缺失直接报错。"""
    path = os.path.join(REPO_DEFAULT, "ui", "pages.json")
    if not os.path.exists(path):
        raise SystemExit("build_kai_mode_map: 缺少 ui/pages.json（四入口唯一来源）")
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    rows = []
    for ent in data.get("entries") or []:
        eid = ent.get("id", "")
        url = ENTRY_URL.get(eid) or _file_url(ent.get("href", ""))
        cur = ' aria-current="true"' if eid == active else ""
        rows.append('<a href="%s"%s>%s</a>' % (url, cur, ent.get("label", eid)))
    return "".join(rows)

# 顶部条：与手册页同一套「kai-mode / 角色徽标 / 四入口」。
# 配色走本页变量（--panel/--line/--txt），换皮后自动跟随，不写死色值。
TOPBAR_CSS = """
.kai-top{position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:12px;flex-wrap:wrap;
padding:9px clamp(14px,3vw,26px) 9px 250px;width:100%;box-sizing:border-box;margin:0;background:var(--bg);border-bottom:1px solid var(--line)}
.kai-top .kh{display:inline-flex;align-items:center;gap:8px;color:var(--txt);font-size:15px;
font-weight:700;letter-spacing:-.01em;text-decoration:none}
.kai-top .kh:hover{color:var(--l0);text-decoration:none}
.kai-top .kd{width:9px;height:9px;border-radius:50%;background:var(--l0)}
.kai-top .krb{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border:1px solid var(--line);
border-radius:999px;background:var(--panel2);color:var(--dim);font-size:12px;font-weight:600;white-space:nowrap}
.kai-top .krb::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--dim2)}
.kai-top .krb.structure::before{background:var(--l2)}
.kai-top .kentry{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap}
.kai-top .kentry a{padding:5px 10px;border:1px solid var(--line);border-radius:999px;color:var(--dim);
font-size:12.5px;white-space:nowrap;text-decoration:none}
.kai-top .kentry a:hover{border-color:var(--l0);color:var(--txt);text-decoration:none}
.kai-top .kentry a[aria-current="true"]{border-color:var(--l0);background:var(--panel2);color:var(--txt);font-weight:650}
"""

# 接入统一外壳后的布局归一：顶栏/侧栏/翻页条由 ui/kai-ui.js 提供，本页只负责内容区。
# 本页历史 CSS 里的 body{padding-left:236px} 与 .wrap 限宽在外壳内会双重偏移，这里统一抹平。
SHELL_FIX_CSS = """
body{padding-left:0;background:var(--bg)}
.kai-main .wrap{max-width:none;margin:0;padding:0}
.kai-main > header h1{font-size:var(--fs-page-title)}
.kai-main > header p{color:var(--dim);font-size:12.5px}
.kai-sidebar{margin-bottom:0}
@media (max-width:960px){body{padding-left:0}.kai-main .wrap{max-width:none}}
"""

TOPBAR_HTML = (
    '<header class="kai-top">'
    + f'<a class="kh" href="{MANUAL_URL}"><span class="kd"></span>kai-mode</a>'
    + '<span class="krb structure">结构快照</span>'
    + '<div class="kentry">' + entries_html("structure") + "</div></header>"
    + '<div id="crumb">'
    + f'<a href="{MANUAL_URL}">使用手册</a><span class="sp">/</span>'
    + f'<a href="{STRUCTURE_URL}">结构快照</a><span class="sp">/</span>'
    + '<span class="now" id="crumbNow">总览</span>'
    + '<span class="hero">四层 + 运行面 · 每节可折叠 · 点文件名可预览源码</span>'
    + "</div>"
)

SOURCES: list[dict] = []   # 源文件台账


# ---------------------------------------------------------------- 工具
def sha8(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:8]
    except OSError:
        return "—"


def mtime(path: str) -> str:
    try:
        return datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M")
    except OSError:
        return "—"


def rel(path: str, root: str) -> str:
    return os.path.relpath(path, root).replace("\\", "/")


def track(root: str, path: str, covers: str) -> str:
    """登记一份源文件，返回相对路径（用于徽标）。"""
    if not os.path.exists(path):
        return rel(path, root)
    r = rel(path, root)
    SOURCES.append({"file": r, "mtime": mtime(path), "sha": sha8(path), "covers": covers})
    return r


def read(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def load_json(path: str):
    try:
        return json.loads(read(path))
    except Exception:
        return None


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def badge(where: str, extra: str = "") -> str:
    """来源徽标。"""
    t = f"{where} {extra}".strip()
    return f'<code class="src" title="{esc(t)}">✓ {esc(where)}</code>'


def grep_line(path: str, pattern: str) -> int:
    try:
        for i, line in enumerate(read(path).splitlines(), 1):
            if re.search(pattern, line):
                return i
    except Exception:
        pass
    return 0


# ---------------------------------------------------------------- 采集
def collect(root: str, run_doctor: bool) -> dict:
    D: dict = {"root": root, "generated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

    # --- 版本与 git
    vp = os.path.join(root, "VERSION")
    D["version"] = read(vp).strip() or "未读取到"
    D["version_src"] = track(root, vp, "版本号")

    def git(*args: str) -> str:
        try:
            out = subprocess.run(["git", "-C", root, *args], capture_output=True,
                                 text=True, encoding="utf-8", errors="replace", timeout=30)
            return out.stdout.strip()
        except Exception:
            return ""

    D["head"] = (git("log", "-1", "--format=%h %s") or "未读取到")
    D["head_time"] = (git("log", "-1", "--format=%ci") or "未读取到")
    # 快照来源提交：唯一可对外引用的版本锚点（版本号由服务端自增，追号无意义）
    D["source_commit"] = (git("rev-parse", "--short", "HEAD") or "未读取到")
    D["branch"] = git("rev-parse", "--abbrev-ref", "HEAD") or "未读取到"
    ahead = git("rev-list", "--count", "@{upstream}..HEAD")
    D["ahead"] = ahead if ahead.isdigit() else "—"
    D["remote"] = (git("remote", "-v").splitlines() or ["—"])[0]
    st = [l for l in git("status", "--porcelain=v1", "-uall").splitlines() if l.strip()]
    D["dirty"] = [l.strip() for l in st]
    D["dirty_mod"] = [l for l in D["dirty"] if not l.startswith("??")]
    D["dirty_untracked"] = [l for l in D["dirty"] if l.startswith("??")]
    D["worktrees"] = [l.strip() for l in git("worktree", "list").splitlines() if l.strip()]

    # --- 插件与技能
    regp = os.path.join(root, "registry.json")
    reg = load_json(regp) or {}
    mp = os.path.join(root, ".claude-plugin", "marketplace.json")
    mk = {"plugins": reg.get("plugins") or (load_json(mp) or {}).get("plugins", [])}
    D["marketplace_src"] = track(root, regp, "插件源")
    plugins = []
    archived = 0
    for p in mk.get("plugins", []):
        sd = os.path.join(root, (p.get("source") or "").lstrip("./"))
        n = 0
        sk = os.path.join(sd, "skills")
        if os.path.isdir(sk):
            dirs = [d for d in os.listdir(sk) if os.path.isdir(os.path.join(sk, d))]
            # 有效技能以 SKILL.md 为准：无 SKILL.md 的目录（如 core/skills/.retired 归档区）不计入技能数
            n = len([d for d in dirs if os.path.exists(os.path.join(sk, d, "SKILL.md"))])
            archived += len(dirs) - n
        plugins.append({"name": p.get("name"), "display": p.get("displayName"),
                        "desc": p.get("description"), "skills": n})
    D["plugins"] = plugins
    D["skill_total"] = sum(p["skills"] for p in plugins)
    D["skill_archived"] = archived

    # --- roles
    rp = os.path.join(root, "roles")
    D["roles_files"] = sorted(rel(os.path.join(dp, f), root)
                              for dp, _, fs in os.walk(rp) for f in fs)
    D["roles_src"] = track(root, os.path.join(rp, "README.md"), "角色层说明")

    # v8：职业正本与人格层的目录采集整段删除——唯一正本是 roles/role-instructions/  # canon:allow-retired
    # 与 adapters/profiles.json（见下方 v8 三层）。旧目录已随 canon／skins／persona 退役，
    # 连空键也不再留给下游（2026-12-07）。

    # v8 三层：核心协议（L0）/ 角色指令（L1）/ Profile（人 × 运行空间）。
    # canon × 皮肤矩阵已随 v8 退役（文件已移归档区）；页面按 D["v8"]["enabled"] 渲染三层，
    # 读不到 Profile 正本时失败关闭，不回落到旧布局。
    v8 = {"enabled": False, "core_protocol": None, "role_instructions": [],
          "profiles": [], "retired": []}
    core_p = os.path.join(root, "core", "protocol", "agent-core-protocol.md")
    if os.path.isfile(core_p):
        v8["core_protocol"] = {"file": rel(core_p, root), "chars": len(read(core_p)),
                               "sha": sha8(core_p)}
        track(root, core_p, "核心协议 L0")
    ri_dir = os.path.join(rp, "role-instructions")
    if os.path.isdir(ri_dir):
        for f in sorted(os.listdir(ri_dir)):
            if f.endswith(".md"):
                fp = os.path.join(ri_dir, f)
                v8["role_instructions"].append({"role": f[:-3], "file": rel(fp, root),
                                                "chars": len(read(fp))})
    prof_p = os.path.join(root, "adapters", "profiles.json")
    for pf in ((load_json(prof_p) or {}).get("profiles") or []):
        v8["profiles"].append({"profile_id": pf.get("profile_id"), "role": pf.get("role"),
                               "status": pf.get("status"), "tier": pf.get("tier")})
    if v8["profiles"]:
        track(root, prof_p, "Profile ×%d" % len(v8["profiles"]))
        v8["enabled"] = True
        # 三层退役是既定事实：不探已删目录。探测只会让「目录被重建」看起来像复活，
        # 也会在页面拖出无意义的「未读取到」条目。
        v8["retired"] = ["canon", "skins", "persona"]
    D["v8"] = v8

    def jsons(d):
        out = []
        dd = os.path.join(rp, d)
        if os.path.isdir(dd):
            for f in sorted(os.listdir(dd)):
                if f.endswith(".json"):
                    out.append({"name": f, "data": load_json(os.path.join(dd, f)) or {},
                                "file": rel(os.path.join(dd, f), root)})
        return out

    # --- 场景层：roles/scenes/*.md 的 frontmatter（做什么事的流程层，先于角色层）
    sc_dir = os.path.join(rp, "scenes")
    scenes = []
    if os.path.isdir(sc_dir):
        for f in sorted(os.listdir(sc_dir)):
            if not f.endswith(".md") or f.endswith(".task.md"):
                continue
            fp = os.path.join(sc_dir, f)
            txt = read(fp)
            fm = {}
            if txt.startswith("---"):
                parts = txt.split("---", 2)
                if len(parts) >= 3:
                    for ln in parts[1].splitlines():
                        if ":" in ln and not ln.startswith((" ", "\t")):
                            k, v = ln.split(":", 1)
                            fm[k.strip()] = v.strip()
            tf = os.path.join(sc_dir, f[:-3] + ".task.md")
            scenes.append({
                "seq": int(fm.get("seq") or 99),
                "name": fm.get("name") or f[:-3],
                "display": fm.get("display") or "",
                "default": (fm.get("default") or "").lower() == "true",
                "call": fm.get("call") or "",
                "when": fm.get("when") or "",
                "prefer": [x.strip() for x in (fm.get("prefer") or "").strip("[]").split(",") if x.strip()],
                "task": fm.get("task") or "",
                "after": fm.get("after") or "",
                "absorbs": fm.get("absorbs") or "",
                "file": rel(fp, root),
                "task_tpl": rel(tf, root) if os.path.isfile(tf) else None,
            })
        scenes.sort(key=lambda s: s["seq"])
        track(root, sc_dir, "场景层 ×%d" % len(scenes))
    D["scenes"] = scenes

    # 退役层不再采集，也不再留空键：读活等于续命，留空键只会让下游以为还有这层。
    D["presets"] = jsons("presets")
    if D["presets"]:
        track(root, os.path.join(rp, "presets"), f"presets ×{len(D['presets'])}")

    ov = os.path.join(rp, "output-override")
    D["override"] = []
    if os.path.isdir(ov):
        for f in sorted(os.listdir(ov)):
            p2 = os.path.join(ov, f)
            sz = os.path.getsize(p2) if os.path.isfile(p2) else 0
            D["override"].append({"name": f, "size": sz,
                                  "is_dir": os.path.isdir(p2),
                                  "git": "未跟踪" if any(f"override/{f}" in x for x in D["dirty"]) else "已纳入"})
        track(root, ov, "简版输出覆盖层")

    D["contracts"] = [{"name": f, "file": rel(os.path.join(rp, f), root)}
                      for f in sorted(os.listdir(rp))
                      if f.endswith(".md") and f != "README.md"] if os.path.isdir(rp) else []
    D["roles_misc"] = [f for f in D["roles_files"]
                       if f.count("/") == 1 and (f.endswith(".json"))]

    # --- manifests
    mf = os.path.join(root, "manifests")
    lay = load_json(os.path.join(mf, "package-layout.json")) or {}
    D["layout_src"] = track(root, os.path.join(mf, "package-layout.json"), "打包边界")
    D["layout_schema"] = lay.get("schema", "未读取到")
    D["layout_version"] = lay.get("version", "未读取到")
    D["repo_only"] = lay.get("repo_only") or []
    hp = lay.get("host_payload")
    D["host_payload"] = (hp.get("keys") if isinstance(hp, dict) and "keys" in hp
                         else (list(hp.keys()) if isinstance(hp, dict) else [hp] if hp else []))
    sc = lay.get("project_scaffold") or {}
    D["scaffold_keys"] = list(sc.keys())
    hd = sc.get("handoff") or {}
    D["handoff_slots"] = hd.get("slots") or []
    D["handoff_monthly"] = hd.get("monthly_slots") or []
    D["handoff_board"] = hd.get("board_children") or []

    ip = load_json(os.path.join(mf, "install-profiles.json")) or {}
    D["profiles_src"] = track(root, os.path.join(mf, "install-profiles.json"), "安装档位")
    D["profiles_schema"] = ip.get("schema", "未读取到")
    D["profiles_version"] = ip.get("version", "未读取到")
    profs = ip.get("profiles") or {}
    D["profiles"] = {k: {"desc": (v or {}).get("description", ""), "skills": (v or {}).get("skills", [])}
                     for k, v in profs.items()}

    pa = load_json(os.path.join(mf, "project-aliases.json")) or {}
    D["aliases_src"] = track(root, os.path.join(mf, "project-aliases.json"), "项目别名桥")
    D["canonical"] = pa.get("canonical", "未读取到")
    projs = pa.get("projects") or []
    p0 = projs[0] if projs else {}
    D["legacy_names"] = p0.get("legacy") or []
    D["renamed_on"] = p0.get("renamed_on", "—")
    banks = p0.get("banks") or {}
    D["bank_moves"] = [{"from": k, **v} for k, v in banks.items()]
    D["data_face"] = len(p0.get("data_face") or [])

    # plugins.lock.json 是「多个顶层 JSON 对象首尾相接」的写法，需顺序 raw_decode
    lock = os.path.join(mf, "plugins.lock.json")
    D["lock_src"] = track(root, lock, "外挂工具准入")
    lk_plugins, lk_external, lk_schema = {}, {}, ""
    dec = json.JSONDecoder()
    s = read(lock)
    i = 0
    while i < len(s):
        while i < len(s) and s[i] in " \r\n\t":
            i += 1
        if i >= len(s):
            break
        try:
            obj, j = dec.raw_decode(s, i)
        except ValueError:
            break
        i = j
        if isinstance(obj, dict):
            lk_schema = lk_schema or obj.get("schema", "")
            lk_plugins.update(obj.get("plugins") or {})
            lk_external.update(obj.get("external") or {})
    D["lock_schema"] = lk_schema or "未读取到"
    D["lock_plugins"] = [{"name": k, "version": v.get("version"), "digest": (v.get("digest") or "")[:12],
                          "skills": v.get("skills") or {}} for k, v in lk_plugins.items()]
    D["lock_external"] = [{"name": k, **v} for k, v in lk_external.items()]

    # --- engine 常量
    cdir = os.path.join(root, "engine", "coding")
    consts = [
        ("TERMINAL_PHASES", "run 终态"), ("ACTIVE_PHASES", "run 进行态"),
        ("SESSION_MODES", "会话模式"), ("PER_RUN_SESSIONS", "每 run 会话数"),
        ("FLEET_MAX_SHIPS", "ship 上限"), ("FLEET_MAX_CREW", "crew 上限"),
        ("TASK_TERMINAL", "task 终态"), ("TASK_INFLIGHT", "task 在途"),
        ("BRANCH_PREFIX", "分支前缀"), ("SCHEMA_VERSION", "run schema"),
        ("TASK_SCHEMA_VERSION", "task schema"), ("TASK_MAX_WORKERS", "task 并发上限"),
    ]
    found = []
    for key, label in consts:
        hit = None
        for f in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
            if not f.endswith(".py"):
                continue
            p = os.path.join(cdir, f)
            for i, line in enumerate(read(p).splitlines(), 1):
                if re.match(rf"^\s*{key}\s*=", line):
                    val = line.split("=", 1)[1].split("#")[0].strip()
                    hit = {"key": key, "label": label, "value": val,
                           "src": f"engine/coding/{f}", "line": i}
                    break
            if hit:
                break
        found.append(hit or {"key": key, "label": label, "value": "未读取到", "src": "—", "line": 0})
    D["consts"] = found
    for f in ("state.py", "scheduler.py", "cli.py"):
        track(root, os.path.join(cdir, f), "执行内核常量")

    cli = read(os.path.join(cdir, "cli.py"))
    D["subcommands"] = re.findall(r'add_parser\("([A-Za-z0-9_-]+)"', cli)
    # rush / jump 走 _add_rush_parser(sub, "<名>") 注册，不经 add_parser，只认 add_parser 会漏
    D["subcommands"] += re.findall(r'_add_rush_parser\(sub,\s*"([A-Za-z0-9_-]+)"', cli)
    D["coding_files"] = sorted(f for f in os.listdir(cdir) if f.endswith(".py")) if os.path.isdir(cdir) else []
    mdir = os.path.join(root, "engine", "memory")
    D["memory_files"] = sorted(f for f in os.listdir(mdir) if f.endswith(".py")) if os.path.isdir(mdir) else []

    # --- 记忆策略
    mp2 = os.path.join(rp, "memory-bank-policy.md")
    txt = read(mp2)
    D["memory_src"] = track(root, mp2, "记忆分层与判据")
    rows = []
    for line in txt.splitlines():
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
        if not m:
            continue
        c1, c2 = m.group(1).strip(), m.group(2).strip()
        if c1 in ("层", "类别") or set(c1) <= {"-", " "} or set(c2) <= {"-", " "}:
            continue
        if not c2 or c2.startswith("---"):
            continue
        rows.append({"layer": c1, "bank": c2,
                     "in": re.sub(r"[`*]", "", m.group(3)), "out": re.sub(r"[`*]", "", m.group(4))})
    D["memory_layers"] = rows
    D["memory_rules"] = [re.sub(r"\*\*", "", l.strip()) for l in txt.splitlines()
                         if re.match(r"^\d\.\s", l.strip())][:6]

    # --- 人物
    pid = os.path.join(root, "adapters", "role-person-ids.json")
    pj = load_json(pid) or {}
    D["person_src"] = track(root, pid, "人物身份键")
    D["persons"] = pj.get("entries") or []
    ad = os.path.join(root, "adapters")
    D["adapters"] = sorted(rel(os.path.join(dp, f), root).replace("adapters/", "", 1)
                           for dp, _, fs in os.walk(ad) for f in fs) if os.path.isdir(ad) else []
    track(root, ad, f"宿主适配说明 ×{len(D['adapters'])}")

    # --- jobs / adr / scripts
    jd = os.path.join(root, "jobs")
    D["jobs"] = sorted(f for f in os.listdir(jd) if f.endswith(".json")) if os.path.isdir(jd) else []
    track(root, jd, "定时任务")
    adr = os.path.join(root, "docs", "adr")
    adrs = sorted(f for f in os.listdir(adr)
                  if f.endswith(".md") and f != "README.md") if os.path.isdir(adr) else []  # README 是索引件，不是 ADR
    D["adr_count"] = len(adrs)
    D["adr_last"] = adrs[-1] if adrs else "未读取到"
    D["adr_status"] = ""
    if adrs:
        t = read(os.path.join(adr, adrs[-1]))
        m = re.search(r"\*\*(proposed|accepted|superseded|deprecated)[^*]*\*\*", t)
        D["adr_status"] = m.group(0).replace("**", "") if m else "未读取到"
        track(root, os.path.join(adr, adrs[-1]), "最新 ADR")

    # --- 嵌入链路（ADR-0056）：启动参数、代理常量、登记行、补测结论一律现场读源
    emb = {"status": "未读取到", "cases": [], "params": [], "proxy": [],
           "modalities": [], "conclusions": [], "projects": []}
    D["emb_src"] = ""
    D["emb_proxy_src"] = ""
    emb_adr = os.path.join(adr, "0056-embed-backend-and-media-ingest.md")
    if os.path.exists(emb_adr):
        ot = read(emb_adr)
        D["emb_src"] = track(root, emb_adr, "嵌入链路 D1–D5 与补测 C1–C3")
        m = re.search(r"\*\*(accepted|proposed|superseded|deprecated)[^*]*\*\*", ot)
        emb["status"] = m.group(0).replace("**", "") if m else "未读取到"
        m = re.search(r"```\s*\n(llama-server[^\n]*)\n(.*?)```", ot, re.S)
        if m:
            emb["params"] = [m.group(1).strip()] + [x.strip() for x in m.group(2).splitlines() if x.strip()]
        emb["cases"] = re.findall(r"^### (C\d[^\n]*)$", ot, re.M)
        emb["conclusions"] = [x.strip() for x in re.findall(r"\*\*结论\*\*：([^\n]+)", ot)]
        for line in ot.splitlines():
            if re.match(r"^\|\s*(文本|图像|音频|视频)\s*\|", line):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 3:
                    emb["modalities"].append(cells[:3])
        px = os.path.join(root, "engine", "memory", "hindsight", "llama_embed_proxy.py")
        if os.path.exists(px):
            keys = ("SERVED_MODEL", "TARGET_DIM", "BACKEND_MODEL", "LISTEN_PORT", "ALLOWED_TYPES")
            for l in read(px).splitlines():
                mm = re.match(r"^([A-Z_]{3,})\s*=", l)
                if mm and mm.group(1) in keys:
                    emb["proxy"].append([mm.group(1), l.split("=", 1)[1].strip()])
            D["emb_proxy_src"] = track(root, px, "8890 代理常量")
        pi = os.path.join(root, "docs", "projects-index.md")
        if os.path.exists(pi):
            for l in read(pi).splitlines():
                if "llama" in l.lower() and l.strip().startswith("|"):
                    emb["projects"].append([c.strip() for c in l.strip().strip("|").split("|")])
    D["emb"] = emb
    sd = os.path.join(root, "scripts")
    D["script_count"] = len([f for f in os.listdir(sd) if f.endswith(".py")]) if os.path.isdir(sd) else 0
    D["doctorlib"] = sorted(f for f in os.listdir(os.path.join(sd, "doctorlib"))
                            if f.startswith("checks_")) if os.path.isdir(os.path.join(sd, "doctorlib")) else []

    # --- 解耦门
    common = os.path.join(sd, "doctorlib", "common.py")
    ctxt = read(common)
    m = re.search(r"DECOUPLE_DIRS\s*=\s*\(([^)]*)\)", ctxt)
    D["decouple_dirs"] = [x.strip().strip('"\'') for x in m.group(1).split(",")] if m else []
    m = re.search(r"DECOUPLE_PATTERNS\s*=\s*\(([^)]*)\)", ctxt, re.S)
    D["decouple_patterns"] = [x.strip().strip('"\'') for x in m.group(1).split(",") if x.strip()] if m else []
    D["decouple_src"] = track(root, common, "解耦门常量")

    # --- doctor
    D["doctor"] = None
    if run_doctor:
        try:
            r = subprocess.run([sys.executable, os.path.join(sd, "doctor.py")],
                               cwd=root, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=300)
            last = [l for l in r.stdout.splitlines() if "总结" in l]
            D["doctor"] = last[-1].replace("总结：", "").strip() if last else "已执行，未取到总结行"
        except Exception as e:
            D["doctor"] = f"未执行：{type(e).__name__}"

    SOURCES.append({"file": "—", "mtime": D["generated"], "sha": "—", "covers": "本页生成时刻"})
    return D


# ---------------------------------------------------------------- 渲染
CSS = """
:root{--bg:var(--paper);--panel:var(--paper);--panel2:var(--card);--txt:var(--ink);--dim:var(--ink-55);--dim2:var(--ink-42);
--l0:var(--ochre);--l1:var(--wine);--l2:var(--olive);--l3:var(--lilac);--l4:var(--ink-72);--halo-1:rgba(190,147,68,.45);--halo-2:rgba(190,147,68,.25);--warn:var(--wine);--ok:var(--olive);
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);
color:var(--txt);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
font-size:var(--fs-body);line-height:1.62;-webkit-font-smoothing:antialiased}
.wrap{max-width:1680px;margin:0 auto;padding:38px 22px 80px}
header{border-bottom:1px solid var(--line);padding-bottom:20px;margin-bottom:28px}
h1{font-size:var(--fs-screen-title);margin:0 0 10px;font-weight:650;letter-spacing:.3px}
h1 small{font-size:12.5px;color:var(--dim);font-weight:400;margin-left:12px}
.meta{display:flex;flex-wrap:wrap;gap:8px}
.tag{font-family:var(--mono);font-size:11.5px;padding:3px 9px;border-radius:20px;border:1px solid var(--line);
color:var(--dim);background:var(--panel2)}
.tag.ok{color:var(--ok);border-color:var(--card);background:var(--card)}
.tag.hi{color:var(--warn);border-color:var(--card);background:var(--soft)}
h2{font-size:var(--fs-sub-title);margin:40px 0 4px;font-weight:620;display:flex;align-items:center;gap:10px}
h2::before{content:"";width:3px;height:15px;border-radius:2px;background:linear-gradient(180deg,var(--l0),var(--l1))}
.sub{color:var(--dim2);font-size:12.5px;margin:0 0 16px}
details.layer{border:1px solid var(--line);border-radius:12px;background:linear-gradient(180deg,var(--panel),var(--panel2));
margin-bottom:10px;overflow:hidden;border-left:3px solid var(--c)}
details.layer>summary{cursor:pointer;padding:14px 18px;list-style:none;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
details.layer>summary::-webkit-details-marker{display:none}
details.layer>summary::before{content:"▸";color:var(--c);font-size:12px;transition:transform .15s}
details.layer[open]>summary::before{transform:rotate(90deg)}
summary b{font-size:14.5px;color:var(--txt);font-weight:600}
summary .cn{font-family:var(--mono);font-size:11.5px;color:var(--ochre);border:1px solid var(--line);
background:rgba(20,19,16,.05);padding:1px 7px;border-radius:5px}
summary .cnt{font-family:var(--mono);font-size:11px;color:var(--dim2);margin-left:auto}
.body{padding:2px 18px 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin-bottom:12px}
.box{background:var(--panel2);border:1px solid var(--line);border-radius:9px;padding:10px 12px}
.box .t{font-size:12.5px;font-weight:600;color:var(--txt);margin-bottom:4px}
.box .d{font-size:11.8px;color:var(--dim);line-height:1.55}
.box .v{font-family:var(--mono);font-size:11.5px;color:var(--c);margin-top:6px;word-break:break-all}
code.src{display:inline-block;font-family:var(--mono);font-size:10.5px;color:var(--ok);opacity:.72;
background:var(--card);border:1px solid var(--card);border-radius:4px;padding:0 5px;margin-top:7px;
max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:middle}
table{width:100%;border-collapse:collapse;font-size:12.3px;background:var(--panel2);border:1px solid var(--line);
border-radius:9px;overflow:hidden;margin-bottom:12px}
th,td{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:var(--panel2);color:var(--dim);font-weight:600;font-size:11.8px}
tr:last-child td{border-bottom:none}
td code,.mono,code.i{font-family:var(--mono);font-size:11.3px;color:var(--l2)}
.state{font-family:var(--mono);font-size:11.3px;padding:1px 6px;border-radius:4px;background:var(--panel2);
border:1px solid var(--line);color:var(--ink);display:inline-block;margin:1px 2px 1px 0}
.state.t{color:var(--ok);border-color:var(--card)}
.state.b{color:var(--warn);border-color:var(--card)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px}
.chip{font-family:var(--mono);font-size:11px;color:var(--dim);background:var(--panel2);border:1px solid var(--line);
border-radius:6px;padding:2px 8px}
.note{font-size:11.8px;color:var(--dim2);border-left:2px solid var(--line);padding-left:10px;margin:8px 0}
pre.tree{margin:0 0 12px;background:var(--panel2);border:1px solid var(--line);border-radius:9px;padding:14px 16px;
font-family:var(--mono);font-size:11.8px;line-height:1.7;color:var(--dim);overflow-x:auto;max-height:420px}
.two{display:grid;grid-template-columns:1.1fr .9fr;gap:16px;align-items:start}
@media(max-width:900px){.two{grid-template-columns:1fr}}
.callout{background:linear-gradient(180deg,var(--soft),var(--soft));border:1px solid var(--card);border-radius:10px;
padding:13px 16px;font-size:12.5px;color:var(--ochre);margin-bottom:12px}
.callout b{color:var(--ochre)}
.callout.ok{background:linear-gradient(180deg,var(--card),var(--soft));border-color:var(--card);color:var(--olive)}
.callout.ok b{color:var(--olive)}
.err{color:var(--warn);font-family:var(--mono);font-size:11.5px}
footer{margin-top:44px;padding-top:16px;border-top:1px solid var(--line);color:var(--dim2);font-size:11.5px;
display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.cmd{font-family:var(--mono);font-size:11.5px;background:var(--panel2);border:1px solid var(--line);border-radius:6px;color:var(--olive);
padding:6px 10px;color:var(--olive);display:inline-block;margin-top:6px}
.live{display:flex;align-items:center;gap:10px;margin:10px 0 6px;flex-wrap:wrap}
.live button{font-family:inherit;font-size:12px;color:var(--txt);background:var(--panel2);border:1px solid var(--line);
border-radius:6px;padding:6px 12px;cursor:pointer}
.live button:hover{border-color:var(--l0);color:var(--txt)}
.live button:disabled{opacity:.55;cursor:default}
.livehint{font-size:11.8px;color:var(--dim2)}
.okrow{color:var(--ok)}
.chgrow{color:var(--warn);font-weight:600}
.missrow{color:var(--dim)}
/* ---- loading 动画 ---- */
#pg{position:fixed;top:0;left:0;right:0;height:3px;z-index:9999;pointer-events:none;
background:linear-gradient(90deg,var(--l0),var(--l1),var(--l2));box-shadow:0 0 12px var(--halo-1);
transform:scaleX(0);transform-origin:0 50%;opacity:0;transition:opacity .32s ease}
#pg.on{opacity:1}
#pg.indet{animation:pgsweep 1.15s ease-in-out infinite}
@keyframes pgsweep{0%{transform:scaleX(.04)}55%{transform:scaleX(.72)}100%{transform:scaleX(.97)}}
.spin{display:inline-block;width:11px;height:11px;margin-right:7px;vertical-align:-1px;border-radius:50%;
border:2px solid var(--halo-2);border-top-color:var(--l0);animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.skel{height:12px;margin:9px 0;border-radius:6px;background:linear-gradient(90deg,var(--card) 25%,var(--soft) 37%,var(--card) 63%);
background-size:400% 100%;animation:skel 1.25s ease-in-out infinite}
@keyframes skel{0%{background-position:100% 0}100%{background-position:0 0}}
.skelwait{display:flex;align-items:center;color:var(--dim);font-size:12.5px;padding:6px 0 2px}
.skelrow{display:grid;grid-template-columns:1.9fr .7fr 1fr 1fr .9fr;gap:10px;margin:10px 0}
.skelrow .skel{margin:0}
button[disabled]{opacity:.62;cursor:progress}
.livehint.busy{color:var(--l2)}
"""


# ===== 交互层样式：目录导航 / 进度 / 文件悬停 / 阅读器 / 右键菜单 =====
NAV_CSS = """
  .wrap a{color:var(--ochre);text-decoration:none;border-bottom:1px solid rgba(179,84,47,.35)}
  .wrap a:hover{color:var(--ochre);border-bottom-color:var(--ochre)}
  .wrap code.i.nx{color:var(--ink);background:var(--panel2);border-bottom:1px dashed var(--card);cursor:not-allowed}
  .wrap code.i.nx:hover{background:var(--panel2);color:var(--ink)}
  #reader .ln.hl{background:var(--soft)}
  #reader .ln.hl .no{color:var(--ochre)}
body{padding-left:236px}
.wrap{max-width:1620px}
#prog{position:fixed;top:0;left:0;height:2px;width:0;z-index:70;
background:linear-gradient(90deg,var(--l0),var(--l1));box-shadow:0 0 8px var(--halo-1);transition:width .08s linear}
nav.toc{position:fixed;top:0;left:0;bottom:0;width:236px;z-index:60;overflow:auto;padding:20px 12px 24px 14px;
border-right:1px solid var(--line);background:var(--panel);scrollbar-width:thin}
nav.toc .ttl{margin:0 0 10px;padding-left:8px;font-size:10.5px;letter-spacing:.14em;color:var(--dim2);text-transform:uppercase}
nav.toc a{display:flex;gap:8px;align-items:baseline;padding:6px 9px;border-radius:7px;border-left:2px solid transparent;
color:var(--dim);text-decoration:none;line-height:1.35;font-size:12.6px}
nav.toc a .no{flex:0 0 auto;min-width:14px;font-family:var(--mono);font-size:10.5px;color:var(--dim2);text-align:right}
nav.toc a .tx{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
nav.toc a:hover{color:var(--txt);background:var(--panel2)}
nav.toc a.on{color:var(--txt);background:var(--soft);border-left-color:var(--l0);font-weight:600}
nav.toc a.on .no{color:var(--l0)}
nav.toc .tail{margin-top:12px;padding:12px 8px 0;border-top:1px solid var(--line);display:flex;flex-wrap:wrap;gap:6px}
nav.toc .tail button{flex:1 1 46%;font:inherit;font-size:11.5px;color:var(--dim);background:var(--panel2);
border:1px solid var(--line);border-radius:6px;padding:5px 6px;cursor:pointer}
nav.toc .tail button:hover{color:var(--txt);border-color:var(--l0)}
#tocBtn{display:none;position:fixed;left:14px;bottom:16px;z-index:65;font:inherit;font-size:12px;color:var(--txt);
background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:7px 13px;cursor:pointer;box-shadow:0 8px 20px rgba(20,19,16,.12)}
@media (max-width:1240px){
body{padding-left:0}
.kai-top{padding-left:clamp(14px,3vw,26px)}
nav.toc{transform:translateX(-101%);transition:transform .18s ease;box-shadow:14px 0 40px rgba(20,19,16,.16)}
nav.toc.open{transform:none}
#tocBtn{display:block}
}
.hintbar{margin:10px 0 16px;padding:10px 14px;border-left:3px solid var(--lilac);background:var(--card);
color:var(--ink);font-size:12.5px;line-height:1.6;border-radius:6px}
code.i.fn{position:relative;cursor:pointer;color:var(--ink);border-bottom:1px dotted var(--lilac);border-radius:4px;padding:0 2px;
transition:color .12s,background .12s,border-color .12s,box-shadow .12s}
code.i.fn::after{content:"\2197";position:absolute;right:-11px;top:-3px;font-size:8px;line-height:1;
color:var(--ink);opacity:.86;transition:opacity .12s}
code.i.fn:hover{color:var(--ink);background:var(--card);border-bottom-color:var(--ink);box-shadow:0 0 0 2px var(--card)}
code.i.fn:hover::after{opacity:1}
#reader{position:fixed;inset:0;z-index:90;display:none;background:rgba(20,19,16,.55)}
#reader.open{display:flex;align-items:center;justify-content:center;padding:34px 26px}
#reader .box{width:min(1080px,100%);max-height:100%;display:flex;flex-direction:column;overflow:hidden;
border:1px solid var(--line);border-radius:14px;background:linear-gradient(180deg,var(--paper),var(--paper));
box-shadow:0 26px 70px rgba(20,19,16,.18)}
#reader.big .box{width:min(1560px,100%)}
#reader .hd{flex:0 0 auto;display:flex;align-items:center;gap:8px;padding:11px 14px;border-bottom:1px solid var(--line)}
#reader .hd .p{font-family:var(--mono);font-size:12.4px;color:var(--txt);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#reader .hd .m{font-family:var(--mono);font-size:11px;color:var(--dim2);white-space:nowrap;margin-left:auto}
#reader .hd button{font:inherit;font-size:11.5px;color:var(--txt);background:var(--panel2);border:1px solid var(--line);
border-radius:6px;padding:5px 10px;cursor:pointer;white-space:nowrap}
#reader .hd button:hover{border-color:var(--l0);color:var(--txt)}
#reader .body{flex:1 1 auto;overflow:auto;background:var(--panel2);overscroll-behavior:contain}
#reader .code{width:max-content;min-width:100%;padding:10px 16px 26px}
#reader .ln{display:flex;gap:10px;font-family:var(--mono);font-size:12.3px;line-height:1.68;white-space:pre;color:var(--ink)}
#reader .ln:hover{background:var(--soft)}
#reader .ln .no{flex:0 0 46px;text-align:right;color:var(--card);user-select:none}
#reader .ln .lc{white-space:pre}
#reader .note2{padding:14px 16px;color:var(--dim);font-size:12px;white-space:pre-wrap;line-height:1.7}
#reader .ld{padding:40px 16px;color:var(--dim);font-size:12.5px;white-space:pre-wrap;line-height:1.8}
#ctx{position:fixed;z-index:95;display:none;min-width:250px;padding:6px;border:1px solid var(--line);border-radius:10px;
background:var(--panel);box-shadow:0 16px 40px rgba(20,19,16,.16);font-size:12.5px}
#ctx.open{display:block}
#ctx button{display:flex;width:100%;gap:8px;align-items:center;padding:7px 10px;border:0;border-radius:7px;
background:none;color:var(--txt);font:inherit;text-align:left;cursor:pointer}
#ctx button:hover{background:var(--panel2)}
#ctx button i{font-style:normal;color:var(--dim2);font-family:var(--mono);font-size:10.5px;margin-left:auto}
#ctx .sep{height:1px;margin:5px 6px;background:var(--line)}
#ctx .p{padding:5px 10px 7px;color:var(--dim2);font-family:var(--mono);font-size:10.5px;
overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#toast{position:fixed;left:50%;bottom:26px;z-index:99;max-width:min(760px,86vw);padding:9px 15px;border-radius:9px;
background:var(--ink);border:1px solid var(--ink);color:var(--soft);font-size:12.4px;line-height:1.6;
opacity:0;transform:translate(-50%,10px);transition:.18s;pointer-events:none}
#toast.on{opacity:1;transform:translate(-50%,0)}
.flow{margin:18px 0 6px}
.flow h2{margin-bottom:4px}
.frow{display:flex;align-items:stretch;gap:6px;flex-wrap:wrap;margin-top:12px}
.fnode{flex:1 1 150px;min-width:132px;display:flex;flex-direction:column;gap:4px;padding:13px 14px;
border:1px solid var(--line);border-radius:14px;background:var(--panel);text-decoration:none;
border-bottom:1px solid var(--line);transition:border-color .15s ease,transform .15s ease}
.fnode:hover{border-color:var(--l0);transform:translateY(-1px)}
.fnode .fi{width:22px;height:22px;border-radius:50%;background:var(--l0);color:var(--paper);font-size:12px;
font-weight:700;display:grid;place-items:center}
.fnode b{font-size:15px;color:var(--txt);letter-spacing:-.01em}
.fnode .fd{font-size:12.4px;color:var(--dim);line-height:1.45}
.fnode .fe{font-size:11.4px;color:var(--dim2);margin-top:auto}
.farrow{align-self:center;color:var(--dim2);font-size:17px;padding:0 1px}
.flow-svg{margin:14px 0 8px;padding:10px 6px 6px;border:1px solid var(--line);border-radius:16px;
background:var(--panel2);color:var(--txt);overflow-x:auto}
.flow-svg svg{display:block;width:100%;height:auto;min-width:0}
.flow-svg .t-primary{font-size:13px;font-weight:600}
.flow-svg .t-muted{font-size:12px;opacity:.78}
.flow-svg .t-meta{font-size:11.5px;opacity:.72}
.flow-svg .fgoal{margin:2px 4px 6px;display:flex;flex-wrap:wrap;gap:6px}
.flow-svg .fgoal a{font-size:11.6px;color:var(--dim);text-decoration:none;border:1px solid var(--line);
border-radius:999px;padding:3px 10px;background:var(--panel)}
.flow-svg .fgoal a:hover{color:var(--l0);border-color:var(--l0)}
.fbar{display:flex;align-items:center;gap:10px;margin-top:8px;padding:10px 14px;border:1px dashed var(--line);
border-radius:12px;background:var(--panel2);font-size:12.4px;color:var(--dim)}
.fbar b{color:var(--txt);font-size:12.8px}
@media (max-width:820px){.farrow{display:none}.fnode{flex:1 1 100%}}
.subh{font-size:13.4px;margin:15px 0 8px;font-weight:650;color:var(--txt);letter-spacing:-.01em}
h2{scroll-margin-top:96px}
.flow h2{scroll-margin-top:96px}
#crumb{position:fixed;top:47px;left:236px;right:0;z-index:59;display:flex;align-items:center;gap:8px;
padding:7px clamp(14px,3vw,26px);background:color-mix(in srgb,var(--paper) 94%,transparent);backdrop-filter:blur(6px);
border-bottom:1px solid var(--line);font-size:12.2px;color:var(--dim2)}
#crumb a{color:var(--dim);text-decoration:none;white-space:nowrap}
#crumb a:hover{color:var(--l0)}
#crumb .sp{color:var(--card)}
#crumb .now{color:var(--txt);font-weight:650;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#crumb .hero{margin-left:auto;white-space:nowrap;color:var(--dim);font-size:11.6px}
#toTop{position:fixed;right:20px;bottom:20px;z-index:66;display:none;align-items:center;gap:6px;
font:inherit;font-size:12.2px;color:var(--txt);background:var(--panel);border:1px solid var(--line);
border-radius:999px;padding:8px 15px;cursor:pointer;box-shadow:0 10px 24px rgba(20,19,16,.14)}
#toTop.on{display:inline-flex}
#toTop:hover{border-color:var(--l0);color:var(--l0)}
@media (max-width:1240px){#crumb{left:0}#crumb .hero{display:none}}
"""


# ===== 交互层脚本：目录导航 / 文件名悬停 / 阅读器 / 右键菜单 =====
SCOPE_CSS = """
.scope{margin:22px 0 26px;padding:13px 16px;border-left:3px solid var(--l0);background:var(--panel2);border-radius:0 8px 8px 0;font-size:13.5px;line-height:1.75;color:var(--txt)}
.scope b{color:var(--txt)}
.scope a{color:var(--l0);text-decoration:none;border-bottom:1px solid currentColor}
"""

# 首屏压缩：整幅结构图必须在一个 900px 视口里看得完。
# 头部只留标题 + 一行操作提示，repo/meta 徽标与「本页边界」下移到图之后，不占首屏。
FOLD_CSS = """
.wrap{padding-top:8px}
header h1{font-size:var(--fs-page-title);margin:0}
header h1 small{font-size:12px;margin-left:8px}
.hintbar{margin:10px 0 6px;padding:6px 10px;font-size:12.2px;line-height:1.5}
.flow{margin:2px 0 4px}
.flow h2{margin:2px 0 2px;font-size:var(--fs-card-title)}
.flow-svg{margin:4px 0 6px;padding:8px 8px 4px}
.flow-svg .fgoal{margin:0 2px 5px;gap:5px}
.flow-svg .fgoal a{font-size:11px;padding:2px 8px}
.flow-svg svg{width:min(100%,calc((100vh - 160px) * 1.571428));margin:0 auto}
.meta-facts{margin:12px 0 2px}
.scope{margin:14px 0 18px}
@media (max-width:780px){.flow-svg svg{width:100%}}
"""

NAV_JS = r"""
(() => {
  const LD = (() => {
    let bar = null, busy = 0, hideT = null, cur = .05, target = .05, raf = 0;
    function el() {
      if (!bar) { bar = document.createElement('div'); bar.id = 'pg'; document.body.appendChild(bar); }
      return bar;
    }
    function loop(b) {
      raf = 0;
      if (cur < target) { cur += Math.max((target - cur) * .12, .0015); }
      else { cur += .0007; }
      if (cur > .96) { cur = .96; }
      if (!busy) { return; }
      b.style.transform = 'scaleX(' + cur + ')';
      raf = requestAnimationFrame(() => loop(b));
    }
    function kick(b) {
      if (!raf && busy) { raf = requestAnimationFrame(() => loop(b)); }
    }
    return {
      start(frac) {
        busy++; clearTimeout(hideT);
        const b = el(); b.classList.add('on'); b.classList.remove('indet');
        cur = target = (frac || .12);
        b.style.transform = 'scaleX(' + cur + ')';
        kick(b);
      },
      tick(frac) {
        const b = el(); b.classList.add('on'); b.classList.remove('indet');
        target = Math.max(.05, Math.min(.95, frac));
        kick(b);
      },
      indet() {
        const b = el(); b.classList.add('on', 'indet');
      },
      done() {
        busy = Math.max(0, busy - 1);
        if (busy) return;
        if (raf) { cancelAnimationFrame(raf); raf = 0; }
        const b = el(); b.classList.remove('indet');
        cur = target = 1; b.style.transform = 'scaleX(1)';
        hideT = setTimeout(() => {
          b.classList.remove('on');
          setTimeout(() => {
            if (bar && !busy) {
              try { bar.remove(); } catch (e) {}
              bar = null; cur = target = .05;
            }
          }, 200);
        }, 180);
      },
      skeleton(text) {
        let out = '<div class="skelwait"><span class="spin"></span>' + (text || '正在读取…') + '</div>';
        for (let r = 0; r < 4; r++) out += '<div class="skelrow">' + '<div class="skel"></div>'.repeat(5) + '</div>';
        return out;
      }
    };
  })();
  window.LD = LD;

  const wrap = document.querySelector('.wrap');
  if (!wrap) return;
  const REPO = (typeof REPO_ROOT !== 'undefined' && REPO_ROOT) ? String(REPO_ROOT) : '';
  const MAXCHARS = 800 * 1024, MAXLINES = 4000;

  const fmtSize = (n) => { n = Number(n) || 0;
    if (n < 1024) return n + ' B';
    if (n < 1048576) return (n / 1024).toFixed(1) + ' KB';
    return (n / 1048576).toFixed(2) + ' MB'; };
  const absOf = (p) => REPO ? (REPO.replace(/[\\/]+$/, '') + '\\' + String(p).replace(/^[\\/]+/, '').replace(/\//g, '\\')) : String(p);

  let toastEl, toastTimer;
  function toast(msg, ms) {
    if (!toastEl) { toastEl = document.createElement('div'); toastEl.id = 'toast'; document.body.appendChild(toastEl); }
    toastEl.textContent = msg; toastEl.classList.add('on');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => toastEl.classList.remove('on'), ms || 4200);
  }
  function copy(text) {
    const done = () => toast('已复制：' + text, 2600);
    const fallback = (t) => {
      const ta = document.createElement('textarea'); ta.value = t;
      ta.style.cssText = 'position:fixed;opacity:0;top:0;left:0'; document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); } catch (e) { toast('复制失败，请手动选择：' + t); }
      ta.remove();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, () => fallback(text));
    else fallback(text);
  }

  /* ---------- 一、目录导航 + 阅读进度 ---------- */
  const h2s = [...wrap.querySelectorAll(':scope > h2')];
  h2s.forEach((h, i) => { if (!h.id) h.id = 'sec-' + (i + 1); });
  const labelOf = (h) => {
    const t = (h.textContent || '').replace(/\s+/g, ' ').trim();
    const m = t.match(/^([零一二三四五六七八九十百]+)((?:·[A-Z])?)、\s*(.*)$/);
    return m ? { no: m[1] + (m[2] || ''), tx: m[3] } : { no: '·', tx: t };
  };

  const nav = document.createElement('nav'); nav.className = 'toc';
  const ttl = document.createElement('p'); ttl.className = 'ttl';
  ttl.textContent = '目录 · ' + h2s.length + ' 节'; nav.appendChild(ttl);
  const links = [];
  h2s.forEach((h) => {
    const { no, tx } = labelOf(h);
    const a = document.createElement('a'); a.href = '#' + h.id;
    const n = document.createElement('span'); n.className = 'no'; n.textContent = no;
    const s = document.createElement('span'); s.className = 'tx'; s.textContent = tx;
    a.append(n, s);
    a.addEventListener('click', (ev) => {
      ev.preventDefault();
      h.scrollIntoView({ behavior: 'smooth', block: 'start' });
      try { history.replaceState(null, '', '#' + h.id); } catch (e) {}
      // 点到哪节就把那节的折叠块打开，避免「点了没内容」的有去无回
      let nx = h.nextElementSibling;
      while (nx && nx.tagName !== 'H2') {
        if (nx.tagName === 'DETAILS') nx.open = true;
        nx = nx.nextElementSibling;
      }
      nav.classList.remove('open');
    });
    nav.appendChild(a); links.push({ a, h });
  });
  const tail = document.createElement('div'); tail.className = 'tail';
  const mkb = (label, fn) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label;
    b.addEventListener('click', fn); tail.appendChild(b); };
  mkb('全部展开', () => document.querySelectorAll('details.layer').forEach(d => { d.open = true; }));
  mkb('全部收起', () => document.querySelectorAll('details.layer').forEach(d => { d.open = false; }));
  mkb('回到顶部', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  mkb('刷新数据', () => location.reload());
  nav.appendChild(tail);

  // 统一外壳在场时，顶栏/目录侧栏/回到顶部一律交给 ui/kai-ui.js，本页只留内容与交互。
  const SHELL = !!(document.querySelector('[data-kai-shell]') || document.querySelector('.kai-frame'));
  const bar = document.createElement('div'); bar.id = 'prog';
  const tabBtn = document.createElement('button'); tabBtn.id = 'tocBtn'; tabBtn.type = 'button'; tabBtn.textContent = '目录';
  tabBtn.addEventListener('click', () => nav.classList.toggle('open'));
  const toTop = document.createElement('button');
  toTop.id = 'toTop'; toTop.type = 'button'; toTop.textContent = '↑ 回到顶部';
  toTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  if (!SHELL) document.body.append(bar, nav, tabBtn, toTop);
  const crumbNow = document.getElementById('crumbNow');

  let ticking = false;
  function onScroll() {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => {
      const doc = document.documentElement;
      bar.style.width = (doc.scrollTop / Math.max(1, doc.scrollHeight - doc.clientHeight) * 100).toFixed(2) + '%';
      let cur = links[0];
      for (const it of links) { if (it.h.getBoundingClientRect().top <= 130) cur = it; }
      links.forEach(it => it.a.classList.toggle('on', it === cur && it.h.getBoundingClientRect().top <= 130));
      if (crumbNow) crumbNow.textContent = (cur && cur.h.getBoundingClientRect().top <= 130)
        ? (labelOf(cur.h).tx || '总览') : '总览';
      toTop.classList.toggle('on', doc.scrollTop > 620);
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll, { passive: true });
  onScroll();

  /* ---------- 二、文件能力（懒取，null 即无权限） ---------- */
  let apiCache, apiAsked = false, apiPending = false;
  async function fileApi() {
    if (apiAsked) return apiCache;
    apiAsked = true;
    const p = (typeof claude !== 'undefined' && claude.use) ? claude.use('files') : Promise.resolve(null);
    const guard = new Promise((r) => setTimeout(() => r('__pending__'), 3000));
    try { apiCache = await Promise.race([p, guard]); }
    catch (e) { apiCache = null; }
    if (apiCache === '__pending__') {
      // 授权请求还没回来：先把状态标成「等待授权」，授权成功后缓存下来，用户再点一次即可预览
      apiPending = true; apiCache = null;
      p.then((v) => { apiCache = v; apiPending = false; }).catch(() => { apiPending = false; });
    }
    return apiCache;
  }

  /* ---------- 三、阅读器 ---------- */
  let R = null;
  function ensureReader() {
    if (R) return R;
    const el = document.createElement('div'); el.id = 'reader';
    const box = document.createElement('div'); box.className = 'box';
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true');
    const hd = document.createElement('div'); hd.className = 'hd';
    const pEl = document.createElement('span'); pEl.className = 'p'; pEl.textContent = '—';
    const mEl = document.createElement('span'); mEl.className = 'm'; mEl.textContent = '';
    hd.append(pEl, mEl);
    [['abs', '复制完整路径'], ['copy', '复制全文'], ['dl', '下载'], ['max', '全屏'], ['close', '关闭 Esc']].forEach(([k, label]) => {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.act = k; b.textContent = label; hd.appendChild(b);
    });
    const body = document.createElement('div'); body.className = 'body';
    box.append(hd, body); el.appendChild(box); document.body.appendChild(el);
    R = { el, body, pEl, mEl, path: '', text: '', api: null };
    el.addEventListener('click', (ev) => {
      if (ev.target === el) return closeReader();
      const b = ev.target.closest('button[data-act]');
      if (!b) return;
      const act = b.dataset.act;
      if (act === 'close') closeReader();
      else if (act === 'max') el.classList.toggle('big');
      else if (act === 'abs') { copy(REPO ? absOf(R.path) : R.path); }
      else if (act === 'copy') { R.text ? copy(R.text) : toast('没有可复制的文本'); }
      else if (act === 'dl') {
        if (!R.api) return toast('当前视图拿不到文件权限，无法下载');
        LD.start(); R.api.download(R.path).catch((err) => toast('下载失败：' + ((err && (err.code || err.message)) || '未知原因'))).finally(() => LD.done());
      }
    });
    document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape') closeReader(); });
    return R;
  }
  function closeReader() {
    if (!R) return;
    R.el.classList.remove('open'); R.el.classList.remove('big');
    document.body.style.overflow = '';
  }
  function bodyMsg(text, spinning) {
    R.body.innerHTML = '';
    const d = document.createElement('div'); d.className = 'ld';
    if (spinning) { const sp = document.createElement('span'); sp.className = 'spin'; d.appendChild(sp); }
    d.appendChild(document.createTextNode(text)); R.body.appendChild(d);
  }
  function absBar() {
    const b = document.createElement('div'); b.className = 'note2';
    b.style.cssText = 'padding:8px 16px 2px;font-size:11.5px;color:#7f92ad;word-break:break-all';
    b.textContent = '完整路径：' + (REPO ? absOf(R.path) : R.path) + '  （点右上「复制完整路径」可粘到资源管理器地址栏）';
    return b;
  }
  function renderDir(path, entries) {
    R.body.innerHTML = '';
    R.body.appendChild(absBar());
    const head = document.createElement('div'); head.className = 'note2';
    head.textContent = '目录：' + (path || '.') + '（' + entries.length + ' 个条目，点击继续查看）';
    R.body.appendChild(head);
    const box = document.createElement('div'); box.className = 'code';
    entries.forEach((it) => {
      const row = document.createElement('div'); row.className = 'ln'; row.style.cursor = 'pointer';
      const nm = document.createElement('span'); nm.className = 'lc';
      nm.textContent = (it.isDirectory ? '▸ ' : '  ') + it.path;
      const sz = document.createElement('span'); sz.className = 'no';
      sz.style.flex = '0 0 auto'; sz.style.textAlign = 'left'; sz.textContent = it.isDirectory ? '' : fmtSize(it.size);
      row.append(nm, sz);
      row.addEventListener('click', () => openReader(it.path));
      box.appendChild(row);
    });
    R.body.appendChild(box);
    R.mEl.textContent = entries.length + ' 条目';
  }
  function renderText(text, size, line, end) {
    const lines = text.split('\n');
    const cutLines = lines.length > MAXLINES, cutBytes = size > text.length;
    const shown = cutLines ? lines.slice(0, MAXLINES) : lines;
    R.body.innerHTML = '';
    R.body.appendChild(absBar());
    const box = document.createElement('div'); box.className = 'code';
    const frag = document.createDocumentFragment();
    shown.forEach((ln, i) => {
      const row = document.createElement('div'); row.className = 'ln';
      const no = document.createElement('span'); no.className = 'no'; no.textContent = String(i + 1);
      const lc = document.createElement('span'); lc.className = 'lc'; lc.textContent = ln === '' ? ' ' : ln;
      row.append(no, lc); frag.appendChild(row);
    });
    box.appendChild(frag); R.body.appendChild(box);
    R.text = shown.join('\n');
    if (line) {
      const rows = box.querySelectorAll('.ln');
      const a = Math.max(1, Math.min(line, rows.length || 1));
      const bb = Math.max(a, Math.min(end || a, rows.length || a));
      for (let k = a - 1; k < bb; k++) rows[k].classList.add('hl');
      try { rows[a - 1].scrollIntoView({ block: 'center' }); } catch (e) {}
      R.mEl.textContent += ' · 定位 L' + a + (bb > a ? '-' + bb : '');
    }
    R.mEl.textContent = [lines.length + ' 行', fmtSize(size), (cutLines || cutBytes) ? '预览已截断' : '完整'].join(' · ');
    if (cutLines || cutBytes) {
      const n = document.createElement('div'); n.className = 'note2';
      n.textContent = '预览只显示前 ' + shown.length + ' 行 / ' + fmtSize(MAXCHARS) + '（原文件 ' + fmtSize(size)
        + '）。完整内容请右键「在资源管理器中打开」，或点「下载」。';
      R.body.appendChild(n);
    }
  }
  async function readRetry(api, path) {
    const waits = [0, 700, 1800];
    let last = null;
    for (let i = 0; i < waits.length; i++) {
      if (waits[i]) { R.mEl.textContent = '限流重试中…（第 ' + (i + 1) + ' 次）'; await new Promise(r => setTimeout(r, waits[i])); }
      try { return await api.read(path, { offset: 0, length: MAXCHARS }); }
      catch (e) { last = e; if (!(e && e.code === 'rate_limited')) throw e; }
    }
    throw last;
  }
  async function openReader(path, line, end) {
    ensureReader();
    R.el.classList.add('open');
    document.body.style.overflow = 'hidden';
    R.path = path; R.text = ''; R.pEl.textContent = path + (line ? (":" + line + (end && end > line ? "-" + end : "")) : ""); R.pEl.title = REPO ? absOf(path) : path;
    R.mEl.textContent = apiAsked ? '读取中…' : '正在申请文件授权…';
    LD.start(.25);
    bodyMsg('正在读取 ' + path + ' …（首次点击需向 magpie 申请文件授权，最多等 3 秒）', true);
    const api = await fileApi();
    R.api = api;
    if (!api) {
      if (apiPending) {
        R.mEl.textContent = '等待授权…';
        bodyMsg('正在等待 magpie 的文件访问授权：若刚弹出授权提示，请允许本页读取；授权完成后重新点一次文件名即可预览。\n\n'
          + (REPO ? '授权目标：' + REPO : ''));
        return;
      }
      R.mEl.textContent = '无文件权限';
      bodyMsg('当前视图拿不到文件权限（共享拷贝、或未在 magpie 中授权文件夹），因此读不到 ' + path + '。\n\n'
        + (REPO ? '完整路径（可复制到资源管理器地址栏）：\n' + absOf(path) + '\n' : '')
        + '在本机 magpie 中打开本页即可预览，或右键该文件名「在资源管理器中打开」。');
      return;
    }
    /* 只有文件名、没有目录时，按仓内常见前缀逐个探测，尽量把点击真正落到某个存在的文件上 */
  const CAND_PREFIX = ['manifests/', 'core/', 'engine/', 'roles/', 'roles/role-instructions/', 'roles/output-override/',
    'adapters/', 'docs/', 'scripts/', 'skills/', 'skills/core/', 'presets/', 'config/', 'data/', 'tests/', '.ai/'];
  const candidates = (raw) => {
    const sp = String(raw || '');
    if (/[\\/]/.test(sp)) return [sp];
    const out = [sp];
    CAND_PREFIX.forEach((pre) => out.push(pre + sp));
    return out;
  };
  {
    let got = null, used = path, lastErr = null;
    const order = candidates(path);
    for (let ci = 0; ci < order.length; ci++) {
      const cand = order[ci];
      try {
        got = (ci === 0) ? await readRetry(api, cand) : await api.read(cand, { offset: 0, length: MAXCHARS });
        used = cand;
        break;
      } catch (e0) {
        lastErr = e0;
        const c0 = e0 && e0.code;
        if (c0 === 'not_granted' || c0 === 'rate_limited' || c0 === 'invalid_argument') break;
      }
    }
    if (got) {
      R.path = used; R.pEl.textContent = used; R.pEl.title = REPO ? absOf(used) : used;
      const text = new TextDecoder('utf-8', { fatal: false }).decode(got.bytes);
      if (text.indexOf('\u0000') >= 0) {
        R.mEl.textContent = fmtSize(got.size);
        bodyMsg('这是二进制文件（' + fmtSize(got.size) + '），不做文本预览。\n右键可复制路径或下载。');
        return;
      }
      return renderText(text, got.size, line, end);
    }
    const e = lastErr || {};
      const code = e && e.code;
      if (code === 'not_found' || code === 'invalid_argument') {
        try {
          const res = await api.list({ path: String(used).replace(/[\\/]+$/, '').replace(/^[\\/]+/, ''), recursive: false });
          return renderDir(used, res.entries || []);
        } catch (e2) {
          R.mEl.textContent = '读不到';
          bodyMsg('读不到 ' + used + '：' + ((e2 && (e2.code || e2.message)) || '不存在或不在允许的目录内')
            + (REPO ? '\n\n完整路径：' + absOf(used) : ''));
          return;
        }
      }
      if (code === 'not_granted') {
        R.mEl.textContent = '未授权';
        bodyMsg('你拒绝了文件访问授权，无法预览。刷新页面后会重新询问。');
        return;
      }
      if (code === 'rate_limited') {
        R.mEl.textContent = '限流';
        bodyMsg('magpie 的文件读取被限流（短时间内读取次数过多），已自动重试 3 次仍失败。\n\n'
          + '等 10~20 秒后再点一次文件名即可；急看原文可右键「在资源管理器中打开」。');
        return;
      }
      R.mEl.textContent = '读取失败';
      bodyMsg('读取 ' + used + ' 失败：' + ((e && (e.code || e.message)) || '未知原因')
      + (REPO ? '\n\n完整路径：' + absOf(used) : ''));
    }
  }

  /* ---------- 四、右键菜单 ---------- */
  let ctxEl;
  function hideCtx() { if (ctxEl) ctxEl.classList.remove('open'); }
  function reveal(path) {
    const abs = absOf(path);
    const dir = /[\\/]/.test(abs) ? abs.replace(/[\\/][^\\/]*$/, '') : abs;
    if (location.protocol === 'file:') { window.location.href = 'file:///' + dir.replace(/\\/g, '/'); return; }
    copy(dir);
    toast('浏览器安全限制：网页不能直接唤起资源管理器。已复制目录 ' + dir
      + ' — 打开资源管理器后按 Ctrl+L 粘贴回车即可定位。', 7000);
  }
  function showCtx(x, y, path) {
    if (!ctxEl) { ctxEl = document.createElement('div'); ctxEl.id = 'ctx'; document.body.appendChild(ctxEl); }
    ctxEl.innerHTML = '';
    const head = document.createElement('div'); head.className = 'p'; head.textContent = path; ctxEl.appendChild(head);
    const mk = (label, hint, fn, sep) => {
      if (sep) { const s = document.createElement('div'); s.className = 'sep'; ctxEl.appendChild(s); }
      const b = document.createElement('button'); b.type = 'button';
      const t = document.createElement('span'); t.textContent = label; b.appendChild(t);
      if (hint) { const h = document.createElement('i'); h.textContent = hint; b.appendChild(h); }
      b.addEventListener('click', () => { hideCtx(); fn(); });
      ctxEl.appendChild(b);
    };
    mk('预览内容', '左键', () => openReader(path));
    mk('复制相对路径', 'path', () => copy(path));
    mk('复制完整路径', 'abs', () => copy(absOf(path)));
    mk('在资源管理器中打开', 'reveal', () => reveal(path), true);
    mk('下载到本地', 'download', () => {
      LD.start();
      fileApi().then((api) => api ? api.download(path).catch((e) => toast('下载失败：' + ((e && (e.code || e.message)) || '?')))
        : toast('当前视图拿不到文件权限')).finally(() => LD.done());
    });
    ctxEl.classList.add('open');
    const w = ctxEl.offsetWidth, h = ctxEl.offsetHeight;
    ctxEl.style.left = Math.max(8, Math.min(x, window.innerWidth - w - 10)) + 'px';
    ctxEl.style.top = Math.max(8, Math.min(y, window.innerHeight - h - 10)) + 'px';
  }
  document.addEventListener('click', hideCtx);
  document.addEventListener('scroll', hideCtx, true);

  /* ---------- 五、路径识别与可导航化（仓内索引驱动） ---------- */
  const LM = (typeof __LINKMAP !== 'undefined' && __LINKMAP) ? __LINKMAP : (window.__LINKMAP || {});
  const EXT = /\.(md|markdown|json|jsonl|py|txt|ya?ml|toml|ini|cfg|sh|ps1|js|mjs|cjs|ts|css|html|sql|csv|png|jpe?g|svg|pdf)$/i;
  const clean = (v) => String(v == null ? '' : v).replace(/^[\u2713\u00a0\s"\'\[]+/, '').replace(/[\s"\'\]]+$/, '').trim().replace(/^\.\//, '');
  const splitLine = (v) => {
    const t = String(v);
    const m = t.match(/^(.*?):(\d+)(?:-(\d+))?$/);
    if (!m || /^[A-Za-z]:[\\/]/.test(t)) return { p: t, a: 0, b: 0 };
    return { p: m[1], a: +m[2], b: m[3] ? +m[3] : +m[2] };
  };
  const isPathLike = (v) => !!v && !/\s/.test(v) && !/["*?<>|]/.test(v) && !/\\[0-7]{3}/.test(v)
    && !/:\/\//.test(v) && (/[\\/]/.test(v) || EXT.test(v));
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  /* 裸名别名：角色名 / 预设名 -> 仓内文件 */
  const ROLEMAP = {
    'ellen_joe': 'roles/role-instructions/ellen_joe.md',
    'koichi_araki': 'roles/role-instructions/koichi_araki.md',
    'araki': 'roles/role-instructions/koichi_araki.md',
    'kona': 'roles/role-instructions/kona.md',
    'reinhardt': 'roles/role-instructions/reinhardt.md',
    'snow': 'roles/role-instructions/snow.md',
    'tirion': 'roles/output-override/tirion.output.md',
    'wrathion': 'roles/output-override/wrathion.output.md',
    'content-small': 'roles/presets/content-small.json',
    'deep-build': 'roles/presets/deep-build.json',
    'review-only': 'roles/presets/review-only.json',
  };
  const LMKEYS = Object.keys(LM).length;
  const resolvePath = (raw) => {
    const t = clean(raw);
    if (!t) return null;
    const sl = splitLine(t);
    const key = sl.p.replace(/[\\/]+$/, '');
    if (has(LM, key)) return LM[key] ? { path: LM[key], a: sl.a, b: sl.b } : null;
    const alias = (key && !/[\\/]/.test(key) && !EXT.test(key)) ? ROLEMAP[key.toLowerCase()] : '';
    if (alias && has(LM, alias) && LM[alias]) return { path: LM[alias], a: sl.a, b: sl.b };
    if (has(LM, sl.p)) return LM[sl.p] ? { path: LM[sl.p], a: sl.a, b: sl.b } : null;
    if (!LMKEYS && isPathLike(key)) return { path: key, a: sl.a, b: sl.b };  /* 共享拷贝兜底 */
    return null;
  };
  const serve = (el, raw) => {
    const r = resolvePath(raw);
    if (!r) {
      const t = clean(raw), key = t ? splitLine(t).p.replace(/[\\/]+$/, '') : '';
      if (key && has(LM, key) && !LM[key]) {
        el.classList.add('nx'); el.title = '仓库内暂无此路径：' + key;
      }
      return false;
    }
    el.classList.add('fn');
    el.dataset.path = r.path;
    el.title = '点击预览 · 右键菜单：' + (REPO ? absOf(r.path) : r.path);
    if (r.a) { el.dataset.line = String(r.a); el.dataset.end = String(r.b); }
    el.style.cursor = 'pointer';
    const loc = r.path + (r.a ? (':' + r.a + (r.b > r.a ? '-' + r.b : '')) : '');
    el.title = (el.title ? el.title + ' · ' : '') + '点击预览 · 右键更多 · ' + loc;
    return true;
  };
  /* 1) 结构化的 code.i / 徽章：优先走索引 */
  wrap.querySelectorAll('code.i, code.src').forEach((c) => serve(c, c.textContent));
  /* 2) 正文里的裸路径文本：就地转成可点 code.i */
  const TPATH = /(?:[A-Za-z]:[\\/])?(?:[A-Za-z0-9_@~.\-]+[\\/])+[A-Za-z0-9_@~.\-]*|[A-Za-z0-9_@~\-][A-Za-z0-9_@~.\-]*\.(?:md|markdown|json|jsonl|py|txt|ya?ml|toml|ini|cfg|sh|ps1|js|mjs|cjs|ts|css|html|sql|csv|png|jpe?g|svg|pdf)/g;
  wrap.querySelectorAll('td, li, p, span.src, div.note2, footer span').forEach((nd) => {
    if (nd.closest('#reader, pre, code, .code')) return;
    if (!nd.textContent || !TPATH.test(nd.textContent)) { TPATH.lastIndex = 0; return; }
    TPATH.lastIndex = 0;
    const frag = document.createDocumentFragment();
    let last = 0, hit = 0;
    nd.textContent.replace(TPATH, (m0, off) => {
      if (!serve(document.createElement('span'), m0)) return m0;
      hit++;
      if (off > last) frag.appendChild(document.createTextNode(nd.textContent.slice(last, off)));
      const c = document.createElement('code'); c.className = 'i';
      c.textContent = m0; serve(c, m0);
      frag.appendChild(c); last = off + m0.length;
      return m0;
    });
    if (hit && last) {
      if (last < nd.textContent.length) frag.appendChild(document.createTextNode(nd.textContent.slice(last)));
      nd.parentNode.replaceChild(frag, nd);
    }
  });
  wrap.addEventListener('click', (ev) => {
    const c = ev.target.closest('code.i.fn');
    if (!c || !c.dataset.path) return;
    const sel = window.getSelection ? String(window.getSelection()) : '';
    if (sel && sel.length > 3) return;
    openReader(c.dataset.path, +(c.dataset.line || 0), +(c.dataset.end || 0));
  });
  wrap.addEventListener('contextmenu', (ev) => {
    const c = ev.target.closest('code.i.fn');
    if (!c || !c.dataset.path) return;
    ev.preventDefault();
    showCtx(ev.clientX, ev.clientY, c.dataset.path);
  });
  try { LD.indet(); setTimeout(() => LD.done(), 520); } catch (e) {}
})();
"""


def T(rows, head):
    """通用表格。rows: list[list[str]]（已含 HTML 片段）。"""
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


PATH_TOKEN_RE = re.compile(
    r'(?:[A-Za-z]:[\\/])?(?:[A-Za-z0-9_@~.\-\\]+[\\/])+[A-Za-z0-9_@~.\-\\]*'
    r'|[A-Za-z0-9_@~\-][A-Za-z0-9_@~.\-]*\.(?:md|markdown|json|jsonl|py|txt|ya?ml|toml|ini|cfg|sh|ps1|js|mjs|cjs|ts|css|html|sql|csv|png|jpe?g|svg|pdf)'
)
_SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".worktrees",
              ".mypy_cache", ".pytest_cache", ".idea", "dist", "build", ".next"}


def build_linkmap(page_text: str, root: str) -> dict:
    """扫描最终页面文本，把其中的路径串解析成仓内真实相对路径，供前端点击直达。"""
    if not root or not os.path.isdir(root):
        return {}
    files, dirs = set(), set()
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root).replace(os.sep, "/")
        rel = "" if rel == "." else rel
        dirnames[:] = [d for d in dirnames
                       if d not in _SKIP_DIRS and not (rel == ".claude" and d == "worktrees")]
        if rel:
            dirs.add(rel)
        for fn in filenames:
            if fn.endswith((".pyc", ".log")):
                continue
            files.add((rel + "/" + fn) if rel else fn)
    by_name = {}
    for f in files:
        by_name.setdefault(f.split("/")[-1], []).append(f)

    def unesc(t: str) -> str:
        def conv(m):
            try:
                return bytes(int(x, 8) for x in re.findall(r"\\([0-7]{3})", m.group(0))).decode("utf-8")
            except Exception:
                return m.group(0)
        return re.sub(r"(?:\\[0-7]{3})+", conv, t)

    def norm(t: str) -> str:
        t = unesc(str(t)).strip().strip('"\'[]').replace("\\", "/")
        if t.startswith("./"):
            t = t[2:]
        return t.rstrip("/")

    def resolve(tok: str):
        t = norm(tok)
        if not t or " " in t or any(ch in t for ch in '*?<>|"'):
            return None
        if re.match(r"^[A-Za-z]:/", t):
            try:
                t = os.path.relpath(t, root).replace(os.sep, "/")
            except ValueError:
                return None
        if t in files or t in dirs:
            return t
        if t.startswith("claude/"):
            alt = ".claude/worktrees/" + t[len("claude/"):]
            if alt in dirs or alt in files:
                return alt
        if t.startswith("tools/"):
            alt2 = t[len("tools/"):]
            if alt2 in dirs or alt2 in files:
                return alt2
        base = t.split("/")[-1]
        cands = by_name.get(base) or []
        if cands:
            return sorted(cands, key=lambda x: (x.count("/"), len(x)))[0]
        return None

    extra = {}
    for sub, ext, pref in (("roles/role-instructions", ".md", "roles/role-instructions/"),
                           ("roles/presets", ".json", "roles/presets/"),
                           ("adapters", ".md", "adapters/"),
                           ("adapters/channels", ".md", "adapters/channels/")):
        d = os.path.join(root, *sub.split("/"))
        if os.path.isdir(d):
            for fn in os.listdir(d):
                if fn.endswith(ext):
                    extra.setdefault(fn[: -len(ext)], pref + fn)

    toks = set()
    for m in PATH_TOKEN_RE.finditer(page_text):
        toks.add(m.group(0))
        toks.add(m.group(0).strip('"\'[]'))
    for m in re.finditer(r'<code class="i">([^<>]{1,160})</code>', page_text):
        t = m.group(1).replace("&quot;", "").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").strip()
        if t:
            toks.add(t)
    out = {}
    for t in sorted(toks):
        key = norm(t)
        if not key:
            continue
        hit = resolve(key) or extra.get(key)
        val = hit if hit else ""
        if hit:
            out[key] = hit
        elif "/" in key or re.search(r"\.[A-Za-z0-9]+$", key):
            out[key] = ""
        raw = str(t).strip().strip('"\'[]').strip()
        if raw and raw != key:
            out.setdefault(raw, val)
    return out


def render(D: dict) -> str:
    p = []

    # 未提交项派生口径：同时给出笔数与「已修改 / 未跟踪」份数，避免旧写死描述与现场数字打架
    dirty_mod = D.get("dirty_mod") or []
    dirty_untracked = D.get("dirty_untracked") or []
    dirty_n = len(D["dirty"])
    dirty_breakdown = (f"{dirty_n}&nbsp;项（{len(dirty_mod)}&nbsp;份已修改"
                       f" + {len(dirty_untracked)}&nbsp;份未跟踪）")
    pl_in_dirty = any("manifests/package-layout.json" in (d[2:].strip() if len(d) > 2 else d)
                      for d in D["dirty"])
    pl_note = "正在修改中，因此" if pl_in_dirty else "当前无未提交修改，因此"

    # header
    doc_badge = ""
    if D["doctor"]:
        ok = "绿" in str(D["doctor"])
        doc_badge = f'<span class="tag {"ok" if ok else "hi"}">doctor：{esc(D["doctor"])}</span>'
    p.append(f"""<header>
<h1>kai-mode 结构与数据流转 <small>源驱动版 · 每个数据点带出处徽标</small></h1>
</header>""")
    # 点击说明不进首屏：它只解释徽标怎么点，图才是首屏主体
    hintbar_html = """<p class="hintbar">蓝色带虚线下划线的文件名均可点击：左键预览文件内容，右键复制相对路径 / 完整路径、下载，或在资源管理器中定位。灰色虚线框为仓内不存在的标识，不可点击。</p>"""
    # 底数徽标不占首屏：放到结构图之后，图上沿就能顶到视口顶部
    meta_html = f"""<div class="meta meta-facts">
<span class="tag">repo&nbsp;{esc(D["root"])}</span>
<span class="tag">VERSION&nbsp;{esc(D["version"])}</span>
<span class="tag">HEAD&nbsp;{esc(D["head"])}</span>
<span class="tag {"hi" if D["ahead"] not in ("0", "—") else ""}">未推&nbsp;{esc(D["ahead"])}&nbsp;提交</span>
<span class="tag {"hi" if D["dirty"] else "ok"}">工作区未提交&nbsp;{dirty_breakdown}</span>
{doc_badge}
<span class="tag">生成于&nbsp;{esc(D["generated"])}</span>
<span class="tag" id="freshTag">数据新鲜度：待校验</span>
</div>"""

    # 工作区快照（最新性的证据）
    dirty_rows = []
    for d in D["dirty"]:
        flag, path_ = (d[:2].strip() or "?", d[2:].strip())
        kind = "未跟踪" if flag == "??" else ("已修改" if flag == "M" else flag)
        dirty_rows.append([f'<span class="state {"b" if flag == "??" else ""}">{esc(kind)}</span>',
                           f'<code class="i">{esc(path_)}</code>'])
    wt_rows0 = [[f'<code class="i">{esc(w.split()[0])}</code>', esc(" ".join(w.split()[1:]))] for w in D["worktrees"]]
    # 首屏主图：有 archify 矢量图就用图，没有就退回四张 CSS 卡片（回退可见，不静默降级）
    inline_svg = load_inline_svg()
    if inline_svg:
        flow_visual = (
            '<div class="flow-svg" id="flowSvg">'
            '<div class="fgoal">'
            '<a href="#scene">1 场景 · 要什么结果</a>'
            '<a href="#role">2 角色 · 谁来说</a>'
            '<a href="#tool">3 工具 · 带什么技能</a>'
            '<a href="#exec">4 执行 · 怎么真跑</a>'
            '</div>'
            + inline_svg
            + '</div>'
            '<div class="fbar"><b>读图</b>实线是主线流转：场景定结果 → 角色定口吻 → 工具定手段 → 执行落地；'
            '虚线是记录层横向贯穿，跑前读记忆、跑完记账。图下方四节按同一顺序展开细节。</div>'
        )
    else:
        flow_visual = f"""<div class="frow">
<a class="fnode" href="#scene"><span class="fi">1</span><b>场景</b><span class="fd">这趟活要什么结果</span><span class="fe">{len(D["scenes"])} 个场景</span></a>
<span class="farrow">→</span>
<a class="fnode" href="#role"><span class="fi">2</span><b>角色</b><span class="fd">谁来说这句话</span><span class="fe">{len(D["v8"]["role_instructions"])} 份角色指令</span></a>
<span class="farrow">→</span>
<a class="fnode" href="#tool"><span class="fi">3</span><b>工具</b><span class="fd">带什么技能进场</span><span class="fe">{len(D["plugins"])} 插件 / {D["skill_total"]} 技能</span></a>
<span class="farrow">→</span>
<a class="fnode" href="#exec"><span class="fi">4</span><b>执行</b><span class="fd">活怎么真跑起来</span><span class="fe">fleet 内核</span></a>
</div>
<div class="fbar"><b>记录层</b>贯穿四层：跑前读记忆、跑完记账，胜负与收支都落在这里。装配（preset）是开跑前的持票、权限与预算。</div>"""
    # 图要占首屏：说明文字放到图之后，别把主图往下顶
    p.append(f"""<section class="flow" id="flow">
<h2>先看图：四层怎么连起来</h2>
{flow_visual}
{hintbar_html}
{meta_html}
<p class="sub">从「要干什么」一路走到「干完记什么」，四层是一条链，不是四个孤立目录。点任意一格跳到对应章节。</p>
<div class="scope"><b>本页边界</b>：这页只讲仓库里有什么、数据怎么流；出问题怎么认、怎么处置，看 <a href="{esc(TROUBLESHOOT_URL)}">排障手册</a>，两边不重复写。</div>
</section>""")

    p.append(f"""<h2 id="src">零、这份页面的数据从哪来</h2>
<p class="sub">这一页说明「读的是什么状态」。未提交项意味着源码与最后一次提交不一致，任何据此得出的结论都必须带这个前提。</p>
<details class="layer" style="--c:var(--l2)"><summary><b>工作区未提交 {dirty_breakdown}</b>
<span class="cn">git status -uall</span><span class="cnt">领先上游 {esc(D["ahead"])} 提交 · worktree {len(D["worktrees"])} 个</span></summary>
<div class="body">
<div class="two"><div>{T(dirty_rows, ["状态", "文件"])}</div><div>{T(wt_rows0, ["worktree", "HEAD / 分支"])}</div></div>
<div class="note">remote 指向 <span class="mono">{esc(D["remote"])}</span>。负责打包的 <code class="i">manifests/package-layout.json</code> {pl_note}本页 repo_only / scaffold 数目是<b>工作区现值</b>，不等于已发布版本。</div>
</div></details>""")

    # 数据源面板
    src_rows = [[f'<code class="i">{esc(s["file"])}</code>', esc(s["covers"]),
                 f'<span class="mono">{esc(s["mtime"])}</span>', f'<span class="mono">{esc(s["sha"])}</span>']
                for s in SOURCES]
    p.append(f"""<h2 id="ledger">零·B、源文件台账</h2>
<p class="sub">本页所有结论均由下列文件现场读取派生，无一条写死；源文件变动后重跑生成器即刷新（哈希为 sha1 前 8 位，用于核对是否被改）。</p>
<details class="layer" style="--c:var(--ok)"><summary><b>源文件 {len(SOURCES)} 份</b><span class="cn">data sources</span>
<span class="cnt">点击展开/收起</span></summary><div class="body">
{T(src_rows, ["源文件", "支撑内容", "mtime", "sha1"])}
<div class="cmd">python build_kai_mode_map.py --repo "{esc(D["root"])}" --doctor</div>
<div class="live">
<button id="chkBtn" type="button">对照源文件实时校验</button>
<span class="livehint" id="chkHint">点一下，直接读仓里的源文件算 sha1，与上面台账逐个比对；变了的会标出来。</span>
</div>
<div id="chkOut"></div>
</div></details>
<script>
const SRC_LEDGER = {json.dumps([{"file": s["file"], "sha": s["sha"], "mtime": s["mtime"]} for s in SOURCES], ensure_ascii=False)};
const REPO_ROOT = {json.dumps(D["root"], ensure_ascii=False)};
window.__LINKMAP = {{}};
</script>""")

    # ============ L-1 场景层（做什么事 → 谁来做 → 用什么 → 怎么跑）
    sc_rows = [[
        f'<code class="i">{esc(x["name"])}</code><br><span class="state {"t" if x["default"] else "b"}">{esc(x["display"])}</span>',
        f'<code class="i">{esc(x["call"])}</code>',
        esc(x["when"]),
        "".join(f'<span class="chip">{esc(t)}</span>' for t in x["prefer"]) or "—",
        esc(x["task"]),
        esc(x["after"]),
        esc(x["absorbs"] or "—"),
    ] for x in D["scenes"]]
    p.append(f"""<h2 id="scene">一、场景层 · 先定做什么事</h2>
<p class="sub">场景层在最前：先按「这趟活要什么结果」选场景，场景再指定谁来干（角色层）、带什么技能（工具层）、跑完交给谁。
全 {len(D["scenes"])} 个场景，正本在 <code class="i">roles/scenes/</code>，每份 frontmatter 的 <code class="i">call</code> 就是角色名。</p>
<details class="layer" style="--c:var(--l0)"><summary><b>八个场景一览</b><span class="cn">roles/scenes/*.md</span>
<span class="cnt">×{len(D["scenes"])}</span></summary><div class="body">
{T(sc_rows, ["场景", "派给谁", "什么时候用", "自带技能", "这一轮做什么", "做完之后", "并入的旧职业"])}
<div class="note">标「默认」的是没点名任务时的兜底场景（<code class="i">ask</code>，只读作答、不动文件）。
每个场景下的 <code class="i">*.task.md</code> 是派给执行方时的任务书模板，施工类场景才有。</div>
{badge("roles/scenes/", "×%d" % len(D["scenes"]))}
</div></details>""")

    # ============ 角色层：v8 三层（旧 canon × 皮肤布局回退渲染）
    v8 = D["v8"]
    if v8["enabled"]:
        cp = v8["core_protocol"] or {}
        ri_rows = [[f'<code class="i">{esc(r["role"])}</code>', f'<code class="i">{esc(r["file"])}</code>', f'{r["chars"]} 字符']
                   for r in v8["role_instructions"]]
        pf_rows = [[f'<code class="i">{esc(x["profile_id"])}</code>', esc(x["role"]),
                    f'<span class="state {"t" if x["status"] == "active" else "b"}">{esc(x["status"])}</span>',
                    esc(x["tier"])] for x in v8["profiles"]]
        retired = esc("、".join(v8["retired"]) or "无")
        p.append(f"""<h2 id="role">二、角色层 · v8 三层</h2>
<p class="sub">零同步、失败关闭：核心协议 {1 if cp else 0} 份 × 角色指令 {len(v8["role_instructions"])} 份 × Profile {len(v8["profiles"])} 条；canon × 皮肤矩阵已退役（{retired}）。</p>
<details class="layer" style="--c:var(--l0)"><summary><b>L0 核心协议</b><span class="cn">core/protocol/</span>
<span class="cnt">{esc(cp.get("file", "未读取到"))} · {cp.get("chars", 0)} 字符 · sha1 {esc(cp.get("sha", "—"))}</span></summary>
<div class="body">
<div class="note">全员逐字共用，各 agent 入口只引用不复制；改一处即全局生效，没有拷贝要同步。</div>
</div></details>
<details class="layer" style="--c:var(--l0)"><summary><b>L1 角色指令</b><span class="cn">roles/role-instructions/</span>
<span class="cnt">×{len(v8["role_instructions"])}</span></summary>
<div class="body">
{T(ri_rows, ["role", "文件", "篇幅"])}
<div class="note">角色身份的唯一家：职责、边界、工作流只写在这里；Profile 只叠加人 × 运行空间，不再派生第二份角色正文。</div>
{badge("roles/role-instructions/", "×%d" % len(v8["role_instructions"]))}
</div></details>
<details class="layer" style="--c:var(--l0)"><summary><b>Profile · 人 × 运行空间</b><span class="cn">adapters/profiles.json</span>
<span class="cnt">×{len(v8["profiles"])}</span></summary>
<div class="body">
{T(pf_rows, ["profile_id", "role", "status", "tier"])}
<div class="note">运行期由 <code class="i">render-roles.py prompt --profile &lt;id&gt;</code> 现读现拼，不写盘、不比对正本。</div>
{badge("adapters/profiles.json", "×%d" % len(v8["profiles"]))}
</div></details>""")
    else:
        # v7 及以前：canon × 皮肤。v8 已退役，回退分支整段删除，只留失败关闭说明。
        p.append("""<h2 id="role-off">二、角色层 · v8 三层</h2>
    <p class="sub">未读到 Profile 正本（adapters/profiles.json），角色层按失败关闭处理：
    不回落到 v7 的 canon × 皮肤布局。</p>""")

    # 契约 + 人物
    ctr = "".join(f'<span class="chip">{esc(c["name"])}</span>' for c in D["contracts"])
    person_rows = [[f'<code class="i">{esc(x.get("person_role_id"))}</code>', esc(x.get("display_name")),
                    esc(x.get("class_id") or "—"), esc(x.get("compatibility_role_id") or "—"),
                    esc("有" if x.get("openbot_agent_id") else "无"),
                    f'<span class="state {"t" if x.get("status") == "approved" else "b"}">{esc(x.get("status"))}</span>']
                   for x in D["persons"]]
    ov_rows = [[f'<code class="i">{esc(o["name"])}</code>', f'{o["size"]}B', esc(o["git"])] for o in D["override"]]
    p.append(f"""<h2 id="team">二·A、团队层 · 契约与人</h2>
<details class="layer" style="--c:var(--l0)"><summary><b>共享契约 · 人物席位 · 覆盖层</b>
<span class="cnt">契约 {len(D["contracts"])} 份 · 人物 {len(D["persons"])} 席 · 覆盖层 {len(D["override"])} 份</span></summary>
<div class="body">
<div class="chips">{ctr}</div>
<div class="note">四块共享契约（input-contract / envelope-header / output-contract / summary-convention）由渲染器逐字前置，canon 里再抄即判红；output-routing / relationship-card / memory-bank-policy 是同目录的另三个家。</div>
{badge("roles/")}
<div class="subh">人物席位（person_role_id 与 OpenBot agent 的对应）</div>
{T(person_rows, ["person_role_id", "显示名", "class_id", "兼容 role_id", "OpenBot", "status"])}
{badge("adapters/role-person-ids.json")}
<div class="subh">简版输出覆盖层</div>
{T(ov_rows, ["文件", "大小", "git 状态"])}
{badge("roles/output-override/")}
</div></details>""")

    # ============ L1 装配层
    pr_rows = []
    for pr in D["presets"]:
        d = pr["data"]
        tgt = d.get("target") or {}
        eq = d.get("equipment") or {}
        pr_rows.append([
            f'<code class="i">{esc(d.get("name"))}</code><br><span style="font-size:11px;color:var(--dim2)">{esc(d.get("description", ""))}</span>',
            esc(" + ".join(d.get("roles") or [])), f'<code class="i">{esc(d.get("lead"))}</code>',
            esc(d.get("tier")), f'{esc((d.get("budget") or {}).get("max_tokens"))} tok / {esc((d.get("budget") or {}).get("max_minutes"))} min',
            esc(", ".join(d.get("permissions") or [])),
            f'{esc(d.get("posture"))}<br><span style="font-size:11px">{esc(tgt.get("kind"))}: {esc(tgt.get("project_id"))}</span>',
            esc(", ".join(eq.get("skills") or []) or "—"),
            esc(d.get("holder")), esc(d.get("expires_at")),
        ])
    key_counts = [len((pr["data"] or {}).keys()) for pr in D["presets"]]
    allkeys = sorted({k for pr in D["presets"] for k in (pr["data"] or {}).keys()})
    p.append(f"""<h2 id="preset">三、装配 · dispatch preset</h2>
<p class="sub">装配不是第五层：它是开跑前的持票、权限与预算，落在角色层与工具层之间。preset 决定「谁持有 · 什么姿态 · 什么权限 · 打到哪个仓 · 带什么工具」；schema 与键数现场统计。</p>
<details class="layer" style="--c:var(--l1)"><summary><b>三张 preset 全字段</b><span class="cn">roles/presets/</span>
<span class="cnt">键数 {esc(key_counts)} · 并集 {len(allkeys)} 键</span></summary>
<div class="body">
{T(pr_rows, ["preset", "roles", "lead", "tier", "预算", "permissions", "姿态 / 目标", "工具", "holder", "到期"])}
<div class="chips">{"".join(f'<span class="chip">{esc(k)}</span>' for k in allkeys)}</div>
<div class="note">三张 preset 的 schema 一致：<code class="i">{esc((D["presets"][0]["data"] or {}).get("schema", "未读取到") if D["presets"] else "未读取到")}</code>。target 指向项目 <code class="i">{esc(((D["presets"][0]["data"] or {}).get("target") or {}).get("project_id", "—") if D["presets"] else "—")}</code>，而别名桥正本为 <code class="i">{esc(D["canonical"])}</code> —— 旧名不写死在解耦门里，运行时由别名桥生成匹配模式。</div>
{badge("roles/presets/", "×%d" % len(D["presets"]))} {badge(D["aliases_src"])}
<div class="subh">项目别名桥（改名迁移的证据）</div>
{T([[f'<code class="i">{esc(m["from"])}</code>', f'→ <code class="i">{esc(m.get("target"))}</code>',
     esc(m.get("state")), f'{esc(m.get("migrated_facts"))} 条 · {esc(m.get("migrated_on", "—"))}',
     f'<code class="i">{esc(m.get("backup_bank", "—"))}</code>'] for m in D["bank_moves"]],
   ["旧库名", "新库名", "状态", "迁移", "回滚备份"])}
<div class="note">正本名 <code class="i">{esc(D["canonical"])}</code>，旧名 {esc("、".join(D["legacy_names"]) or "无")}，改名日 {esc(D["renamed_on"])}；data_face 登记的空位 {D["data_face"]} 份（旧名在文档里合法留存的处数，多一处或少一处都判红）。</div>
</div></details>""")

    # ============ L2 工具层
    pl_rows = [[f'<code class="i">{esc(x["name"])}</code>', esc(x["display"]), esc(x["desc"]),
                f'<span class="mono">{x["skills"]}</span>'] for x in D["plugins"]]
    prof_rows = [[f'<code class="i">{esc(k)}</code>', esc(v["desc"]), f'<span class="mono">{len(v["skills"])}</span>',
                  esc(", ".join(v["skills"]))] for k, v in D["profiles"].items()]
    p.append(f"""<h2 id="tool">四、工具层 · 插件与技能</h2>
<p class="sub">插件 {len(D["plugins"])} 个、有效技能 {D["skill_total"]} 份（现场点数，不引用文档口径）；另有 {D["skill_archived"]} 个无 SKILL.md 的目录（如 core/skills/.retired 归档区）不计入技能数。</p>
<div class="note">流程件按名引用宿主中央库原版，不在本仓复制正文：<code class="i">leader</code>（开工前任务书）、<code class="i">neat-freak</code>（收尾知识对齐，gold §6.5）、<code class="i">triage</code>（来料分诊）、<code class="i">to-spec</code>（任务转票面）。跨模型派发走 <code class="i">cast-route</code>（engine/skills/cast-route/，本仓自带，只定路由不钉模型）。</div>
<details class="layer" style="--c:var(--l2)"><summary><b>插件分发</b><span class="cn">registry.json</span>
<span class="cnt">{len(D["plugins"])} 插件 · {D["skill_total"]} 技能</span></summary><div class="body">
{T(pl_rows, ["插件", "显示名", "职责", "技能数"])}
{badge(D["marketplace_src"])}
<div class="subh">安装档位</div>
{T(prof_rows, ["档位", "说明", "技能数", "成员"])}
{badge(D["profiles_src"], f'schema {D["profiles_schema"]} v{D["profiles_version"]}')}
<div class="subh">版本锁（{esc(D["lock_schema"])}）</div>
{T([[f'<code class="i">{esc(x["name"])}</code>', f'<code class="i">v{esc(x["version"])}</code>',
     f'<span class="mono">{esc(x["digest"])}…</span>',
     esc("、".join(f'{k} {v}' for k, v in x["skills"].items()) or "—")] for x in D["lock_plugins"]],
   ["插件", "版本", "安装面摘要", "技能版本"])}
<div class="note">外挂工具登记 {len(D["lock_external"])} 项：{esc("；".join(f'{e["name"]}（{e.get("kind")}，{e.get("source_ref","")}，审于 {e.get("audited_on","")}）' for e in D["lock_external"]) or "无")}。锁文件由 <code class="i">scripts/plugin-check.py --bump</code> 生成，不手改。</div>
{badge(D["lock_src"])}
</div></details>""")

    ro = D["repo_only"]
    sc_rows = [[f'<code class="i">{esc(k)}</code>'] for k in D["scaffold_keys"]]
    p.append(f"""<h2 id="pack">四·B、工具层 · 打包边界与适配</h2>
<details class="layer" style="--c:var(--l2)"><summary><b>三份清单 + 宿主适配</b>
<span class="cnt">repo_only {len(ro)} · scaffold {len(D["scaffold_keys"])} · adapters {len(D["adapters"])}</span></summary>
<div class="body">
<div class="chips">{"".join(f'<span class="chip">{esc(x)}</span>' for x in ro)}</div>
<div class="note">repo_only（仓内自有、不随装）共 <b>{len(ro)}</b> 项，现场点数；另有 host_payload（安装面）与 project_scaffold（装进项目）两段。</div>
{badge(D["layout_src"], f'schema {D["layout_schema"]} v{D["layout_version"]}')}
<div class="two" style="margin-top:12px">
<div>{T(sc_rows, ["project_scaffold 段"])}</div>
<div>
<div class="chips">{"".join(f'<span class="chip">{esc(a)}</span>' for a in D["adapters"])}</div>
{badge("adapters/", "×%d" % len(D["adapters"]))}
<div class="note">外挂工具准入锁 <code class="i">manifests/plugins.lock.json</code>：{len(D["lock_plugins"])} 个插件版本 + {len(D["lock_external"])} 项外挂审查登记（明细见「安装档位 / 版本锁」表）。</div>
</div></div>
</div></details>""")

    # ============ L3 执行层
    c_rows = [[f'<code class="i">{esc(c["key"])}</code>', esc(c["label"]),
               f'<code class="i">{esc(c["value"])}</code>',
               f'<span class="mono">{esc(c["src"])}:{esc(c["line"])}</span>'] for c in D["consts"]]
    term = next((c["value"] for c in D["consts"] if c["key"] == "TERMINAL_PHASES"), "")
    active = next((c["value"] for c in D["consts"] if c["key"] == "ACTIVE_PHASES"), "")
    sub_chips = "".join(f'<span class="chip">{esc(s)}</span>' for s in D["subcommands"])
    wt_rows = [[f'<code class="i">{esc(w.split()[0])}</code>', esc(" ".join(w.split()[1:]))] for w in D["worktrees"]]
    p.append(f"""<h2 id="exec">五、执行层 · fleet 内核</h2>
<p class="sub">状态与并发全部取自源码常量（带文件行号），不采用任何文档转述。</p>
<details class="layer" style="--c:var(--l3)"><summary><b>常量与状态机</b><span class="cn">engine/coding/</span>
<span class="cnt">{len(D["consts"])} 常量 · {len(D["subcommands"])} 子命令</span></summary><div class="body">
{T(c_rows, ["常量", "含义", "取值", "出处"])}
<div class="note">run 的进行态只有 <span class="state">{esc(active)}</span>；终态 <span class="state t">{esc(term)}</span>。页面里若出现别的 phase 名，即为过期信息。</div>
<div class="subh">命令面（{len(D["subcommands"])} 个子命令，现场解析 cli.py）</div>
<div class="chips">{sub_chips}</div>
<div class="note"><code class="i">warp</code> = 开团（无人值守跑到验收门停，等人发货）；<code class="i">rush</code> = 速推（无人值守跑到底并自动过门发货，只在用户明说「速推 / 一把做完」时用）；<code class="i">jump</code> 是 <code class="i">rush</code> 的隐藏兼容别名，不在 help 里宣传。三者共用同一 handler，只差停不停在门口。</div>
{badge("engine/coding/cli.py")}
<div class="subh">模块与 worktree 现状</div>
<div class="two"><div>
<div class="chips">{"".join(f'<span class="chip">{esc(f)}</span>' for f in D["coding_files"])}</div>
<div class="chips">{"".join(f'<span class="chip">memory/{esc(f)}</span>' for f in D["memory_files"])}</div>
</div><div>{T(wt_rows, ["worktree 路径", "状态"])}</div></div>
</div></details>""")

    # ============ L4 记录层
    mem_rows = [[esc(m["layer"]), f'<code class="i">{esc(m["bank"])}</code>', esc(m["in"]), esc(m["out"])]
                for m in D["memory_layers"]]
    jobs_chips = "".join(f'<span class="chip">{esc(j)}</span>' for j in D["jobs"])
    p.append(f"""<h2 id="rec">六、记录层 · 记忆与收支</h2>
<p class="sub">记忆四层、一个人物一个库，一条记忆只进一个库。</p>
<details class="layer" style="--c:var(--l4)"><summary><b>记忆四层</b><span class="cn">roles/memory-bank-policy.md</span>
<span class="cnt">{len(D["memory_layers"])} 层</span></summary><div class="body">
{T(mem_rows, ["层", "bank_id", "收什么", "不收什么"])}
<div class="note">{"<br>".join(esc(x) for x in D["memory_rules"])}</div>
{badge(D["memory_src"])}
</div></details>
<details class="layer" style="--c:var(--l4)"><summary><b>定时任务 · ADR · 门禁</b>
<span class="cnt">jobs {len(D["jobs"])} · ADR {D["adr_count"]} 份</span></summary><div class="body">
<div class="two"><div>
<div class="chips">{jobs_chips}</div>
<div class="note">最新 ADR：<code class="i">{esc(D["adr_last"])}</code>，状态 <b>{esc(D["adr_status"])}</b>；共 {D["adr_count"]} 份。</div>
{badge("docs/adr/")}
</div><div>
<div class="note">doctor 检查域：{esc(" / ".join(x.replace("checks_", "").replace(".py", "") for x in D["doctorlib"]))}</div>
<div class="note">解耦门目录：{esc("、".join(D["decouple_dirs"]))}<br>解耦门模式：{esc("、".join(D["decouple_patterns"]))}</div>
{badge(D["decouple_src"])}
</div></div>
</div></details>""")

    # ============ 嵌入链路
    e = D.get("emb") or {}
    param_html = "<br>".join(f'<code class="i">{esc(x)}</code>' for x in e.get("params", [])) or "未读取到"
    modal_rows = [[esc(a), f'<code class="i">{esc(b)}</code>', esc(c)]
                  for a, b, c in e.get("modalities", [])]
    proxy_rows = [[f'<code class="i">{esc(k)}</code>', f'<code class="i">{esc(v)}</code>']
                  for k, v in e.get("proxy", [])]
    proj_rows = [[esc(x[0]), f'<code class="i">{esc(x[1])}</code>', esc(x[3] if len(x) > 3 else "—")]
                 for x in e.get("projects", []) if len(x) >= 2]
    case_chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in e.get("cases", []))
    concl_note = "<br>".join(f'<b>{i + 1}</b>｜{esc(c)}' for i, c in enumerate(e.get("conclusions", []))) \
        or "未读取到"
    p.append(f"""<h2 id="embed">七、嵌入链路 · 统一端口（ADR-0056）</h2>
<p class="sub">嵌入只有一处入口：8888 消费、8890 归一、8899 计算。参数与硬上限取自本 ADR 与代理源码，页面不另立口径。</p>
<details class="layer" style="--c:var(--l2)"><summary><b>三节点与启动参数</b>
<span class="cn">docs/adr/0056-embed-backend-and-media-ingest.md</span>
<span class="cnt">状态 {esc(e.get("status", "未读取到"))}</span></summary><div class="body">
<div class="two"><div>
<div class="note">调用链：<code class="i">8888 hindsight</code> → <code class="i">POST 8890/v1/embeddings</code> → <code class="i">8899 llama-server</code>；下游一律打 8890，禁止直连 8899。</div>
<div class="note">{param_html}</div>
{badge(D["emb_src"]) if D["emb_src"] else ""}
</div><div>
{T(proxy_rows, ["代理常量", "源码取值"])}
{badge(D["emb_proxy_src"]) if D["emb_proxy_src"] else ""}
</div></div>
</div></details>
<details class="layer" style="--c:var(--l2)"><summary><b>模态支持矩阵</b>
<span class="cnt">{len(modal_rows)} 类</span></summary><div class="body">
{T(modal_rows, ["模态", "入参写法", "状态"])}
</div></details>
<details class="layer" style="--c:var(--l2)"><summary><b>补测结论（C1–C3）</b>
<span class="cnt">{len(e.get("cases", []))} 条</span></summary><div class="body">
<div class="chips">{case_chips}</div>
<div class="note">{concl_note}</div>
{badge(D["emb_src"]) if D["emb_src"] else ""}
</div></details>
<details class="layer" style="--c:var(--l2)"><summary><b>仓外计算面登记</b>
<span class="cnt">{len(proj_rows)} 行</span></summary><div class="body">
{T(proj_rows, ["目录", "路径", "说明"])}
<div class="note">非 git 目录，按 ADR-0016 D1 归 tools/ 区一级目录；升级为目录级替换，替换后须重跑三模态冒烟并回填 ADR-0056 验证节。</div>
</div></details>""")

    # ============ 勘误
    # 角色层结构一条已撤：「8 角色齐全的 skins」是 v7 说法，v8 连同 canon／skins／persona
    # 一起退役，勘误表里再端一次旧概念只会续命。角色层现状由上方 v8 三层渲染承担。
    prof_core = len((D["profiles"].get("core") or {}).get("skills") or [])
    prof_full = len((D["profiles"].get("full") or {}).get("skills") or [])
    bank_total = len(D["persons"]) + 3
    errs = [
        ["简版覆盖层", "「三席（snow/tirion/wrathion）」",
         "实际 %d 份（含 ellen_joe、reinhardt 与 ENABLED）；其中当前未提交 %d 份"
         % (len(D["override"]), len([o for o in D["override"] if o["git"] == "未跟踪"])),
         badge("roles/output-override/")],
        ["run 阶段", "「含 queued / planning / design / blocked」",
         "进行态仅 %s；源码无 queued" % esc(active), badge("engine/coding/state.py:23")],
        ["并发口径", "「普通槽 2 + 加急槽 1，全局 3」",
         "源码无此常量；实际 PER_RUN_SESSIONS / FLEET_MAX_SHIPS / FLEET_MAX_CREW 三条",
         badge("engine/coding/scheduler.py:10-15")],
        ["repo_only", "「12 项」", "实际 %d 项；该文件当前%s未提交修改"
         % (len(D["repo_only"]),
            "有" if any("manifests/package-layout.json" in x for x in D["dirty"]) else "无"),
         badge(D["layout_src"])],
        ["handoff 槽位", "「九槽位 00-inbox…90-archive」",
         "实际 %d 槽：%s；月档 %d 槽" % (len(D["handoff_slots"]), esc("、".join(D["handoff_slots"])), len(D["handoff_monthly"])),
         badge(D["layout_src"])],
        ["打包清单版本", "「package-layout v2」",
         "schema %s，version %s" % (esc(D["layout_schema"]), esc(D["layout_version"])), badge(D["layout_src"])],
        ["安装档位", "「core 10 / full 27」", "core %d / full %d" % (prof_core, prof_full), badge(D["profiles_src"])],
        ["解耦门目录", "「不含 roles/skills」", "实际含 roles：%s" % esc("、".join(D["decouple_dirs"])),
         badge(D["decouple_src"])],
        ["解耦门模式", "「DECOUPLE_PATTERNS 含 legacy 名」",
         "实际模式 %s；旧项目名走别名桥 data_face 登记" % esc("、".join(D["decouple_patterns"])),
         badge(D["decouple_src"])],
        ["记忆库数", "「四层四个库」", "四层 %d 层、库 %d 个（团队 1 + 项目 2 + 人物 %d + 用户 1）"
         % (len(D["memory_layers"]), bank_total, len(D["persons"])), badge(D["memory_src"])],
        ["推送状态", "「HEAD 未推」表述含糊", "实际领先上游 %s 个提交；remote 指向 %s" % (esc(D["ahead"]), esc(D["remote"])),
         '<span class="mono">git rev-list</span>'],
        ["脚本数", "「scripts 共 34 个」", "scripts/*.py 实际 %d 个" % D["script_count"], badge("scripts/")],
        ["未提交项", "「2 个已修改 + 3 个未跟踪」",
         "实际 %d 项：%d 份已修改（%s）+ %d 份未跟踪"
         % (len(D["dirty"]), len(D["dirty_mod"]),
            esc("、".join(x.split()[-1] for x in D["dirty_mod"][:3]) or "无"),
            len(D["dirty_untracked"])),
         '<span class="mono">git status -uall</span>'],
        ["子命令数", "「30 个子命令」", "cli.py 现场解析 %d 个" % len(D["subcommands"]), badge("engine/coding/cli.py")],
        ["worktree", "「仅主工作树」",
         '实际 %d 个，另有 <code class="i">%s</code>' % (len(D["worktrees"]),
                                                    esc(" ".join(D["worktrees"][1].split()[1:]) if len(D["worktrees"]) > 1 else "—")),
         '<span class="mono">git worktree list</span>'],
        ["版本锁", "「未提及」",
         "plugins.lock.json 是 JSONL：%d 个插件版本 + %d 项外挂审查登记" % (len(D["lock_plugins"]), len(D["lock_external"])),
         badge(D["lock_src"])],
    ]
    p.append(f"""<h2 id="chg">八、上一版勘误 · 口径变更记录</h2>
<p class="sub">上一版页面里有若干条来自转述或旧快照，已按本源文件逐条更正；保留此表以便对照。</p>
<details class="layer" style="--c:var(--warn)"><summary><b>共 {len(errs)} 处需更正</b>
<span class="cnt">新旧值并列 · 均带出处</span></summary><div class="body">
{T([[a, f'<span class="err">{b}</span>', c, d] for a, b, c, d in errs], ["项", "上一版写法", "按本源文件的实际值", "出处"])}
</div></details>""")

    # footer
    p.append(f"""<footer>
<span>全部数据由 build_kai_mode_map.py 现场读取 {len(SOURCES)-1} 份源文件生成 · 无外部资讯引用</span>
<span>本页只讲结构与数据流；出问题怎么处置，看 <a href="{esc(TROUBLESHOOT_URL)}">排障手册 →</a></span>
<span>HEAD {esc(D["head"])} · commit {esc(D["head_time"])} · 页面生成 {esc(D["generated"])} · source_commit {esc(D["source_commit"])}</span>
</footer>""")

    body_html = "".join(p)
    page_css_html = "<style>" + CSS + TOPBAR_CSS + NAV_CSS + SCOPE_CSS + FOLD_CSS + SHELL_FIX_CSS + "</style>"
    head_extra_html = (
        '<meta name="kai-source-commit" content="' + esc(D["source_commit"]) + '">\n'
        '<meta name="kai-generated" content="' + esc(D["generated"]) + '">\n'
        '<meta name="kai-page-role" content="structure">\n'
        '<meta name="kai-peer" content="' + esc(TROUBLESHOOT_URL) + '">\n'
        + page_css_html
    )
    tail_html = f"""<script>
(async () => {{
  const btn = document.getElementById('chkBtn');
  const out = document.getElementById('chkOut');
  const hint = document.getElementById('chkHint');
  const fresh = document.getElementById('freshTag');
  if (!btn) return;
  let chkRunning = false;
  function resetBtn() {{
    chkRunning = false;
    btn.disabled = false;
    btn.textContent = btn.dataset.label || '对照源文件实时校验';
    hint.classList.remove('busy');
    if (window.LD) LD.done();
  }}
  async function runCheck(auto) {{
    if (chkRunning) return;
    chkRunning = true;
    btn.disabled = true;
    if (!btn.dataset.label) btn.dataset.label = btn.textContent;
    btn.innerHTML = '<span class="spin"></span>校验中…';
    hint.classList.add('busy');
    if (window.LD) LD.start(.1);
    if (fresh) {{ fresh.textContent = '数据新鲜度：校验中…'; fresh.className = 'tag'; }}
    hint.textContent = '正在读取 ' + SRC_LEDGER.length + ' 份源文件…';
    if (window.LD) LD.indet();
    out.innerHTML = window.LD ? LD.skeleton('正在准备校验…') : '';
    let files = null;
    try {{ files = (typeof claude !== 'undefined' && claude.use) ? await claude.use('files') : null; }} catch (e) {{ files = null; }}
    if (!files) {{
      hint.textContent = '当前视图拿不到文件权限（共享拷贝或未授权）：本页显示的是生成时的快照，需要最新数据请重跑生成器。';
      if (fresh) {{ fresh.textContent = '数据新鲜度：快照模式'; }}
      resetBtn();
      return;
    }}
    const rows = [];
    let changed = 0, missing = 0, limited = 0;
    for (const [i, s] of SRC_LEDGER.entries()) {{
      if (window.LD) LD.tick((i + 1) / SRC_LEDGER.length);
      hint.textContent = '校验中 ' + (i + 1) + '/' + SRC_LEDGER.length + '：' + s.file;
      if (!s.sha || s.sha === '—') continue;
      let cls = 'missrow', mark = '读不到', cur = '—';
      let bytes = null, err = null;
      for (let k = 0; k < 3 && !bytes; k++) {{
        if (k) {{ hint.textContent = '读取限流，正在重试第 ' + k + ' 次…'; await new Promise(r => setTimeout(r, 800 * k)); }}
        try {{ bytes = (await files.read(s.file, {{ offset: 0, length: 8 * 1024 * 1024 }})).bytes; }}
        catch (e) {{ err = e; if (!(e && e.code === 'rate_limited')) break; }}
      }}
      if (bytes) {{
        const buf = await crypto.subtle.digest('SHA-1', bytes);
        const hex = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 8);
        cur = hex;
        if (hex === s.sha) {{ cls = 'okrow'; mark = '未变'; }}
        else {{ cls = 'chgrow'; mark = '已改动'; changed++; }}
      }} else if (err && err.code === 'rate_limited') {{
        mark = '限流'; limited++;
      }} else {{
        if (err && err.code === 'not_granted') {{ mark = '未授权'; }}
        missing++;
      }}
      await new Promise(r => setTimeout(r, 150));
      rows.push('<tr><td><code class="i">' + s.file.replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c]) +
                '</code></td><td class="' + cls + '">' + mark + '</td><td><span class="mono">' + s.sha + '</span></td><td><span class="mono">' + cur + '</span></td><td><span class="mono">' + s.mtime + '</span></td></tr>');
    }}
    out.innerHTML = '<table><thead><tr><th>源文件</th><th>结论</th><th>页面记录 sha1</th><th>当前 sha1</th><th>页面记录时间</th></tr></thead><tbody>' + rows.join('') + '</tbody></table>' +
      '<div class="note">' + (changed === 0 && missing === 0 && limited === 0
        ? '全部 ' + rows.length + ' 份源文件与页面记录一致：页面数据即当前源码状态。'
        : changed + ' 份源文件已改动、' + missing + ' 份读不到' + (limited ? '、' + limited + ' 份被限流（可稍后重试）' : '')
          + '：未改动项以页面记录为准，已改动项请重跑生成器刷新。') + '</div>';
    if (fresh) {{
      fresh.textContent = (changed === 0 && missing === 0 && limited === 0) ? ('数据新鲜度：与源码一致（' + rows.length + ' 份文件）')
        : ('数据新鲜度：' + changed + ' 份已过期' + (missing ? '、' + missing + ' 份读不到' : '') + (limited ? '、' + limited + ' 份限流' : ''));
      fresh.className = 'tag ' + ((changed === 0 && missing === 0 && limited === 0) ? 'ok' : 'hi');
    }}
    hint.textContent = '校验完成（' + rows.length + ' 份带哈希的源文件）';
    resetBtn();
  }}
  btn.addEventListener('click', () => runCheck(false));
  // 打开页面不自动全量校验：artifact 的文件读取有速率限制，20 份一次性读会把配额耗掉，
  // 反而让「点文件名预览」失败。校验改为用户按需点击，且每份间隔重试。
  if (hint) {{ hint.textContent = '按需校验：点右侧按钮对照源文件（会读取 ' + SRC_LEDGER.length + ' 份文件，可能触发限流）'; }}
}})();
</script>
<script>{NAV_JS}</script>
"""
    return build_ui.document(
        "kai-mode · 结构快照",
        "structure",
        '<div class="wrap">' + body_html + "</div>",
        "四层 + 运行面 · 每节可折叠 · 点文件名可预览源码",
        head_extra=head_extra_html,
        tail=tail_html,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=REPO_DEFAULT)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--doctor", action="store_true", help="实跑 doctor 取当前门禁结果（较慢）")
    a = ap.parse_args()

    if not os.path.isdir(a.repo):
        print(f"repo 不存在：{a.repo}", file=sys.stderr)
        return 2
    t0 = time.time()
    D = collect(a.repo, a.doctor)
    html_text = render(D)
    _lm = build_linkmap(html_text, D.get("root") or "")
    _lm_json = json.dumps(_lm, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    html_text = html_text.replace("window.__LINKMAP = {};", "window.__LINKMAP = " + _lm_json + ";")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html_text)
    print(f"已生成 {a.out}（{len(html_text)} 字符，{len(SOURCES)-1} 份源文件，{time.time()-t0:.1f}s）")
    print(f"VERSION {D['version']} · HEAD {D['head']} · 未推 {D['ahead']} · "
          f"工作区 {len(D['dirty'])} 项（{len(D.get('dirty_mod') or [])} 份已修改"
          f" + {len(D.get('dirty_untracked') or [])} 份未跟踪） · doctor {D['doctor']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
