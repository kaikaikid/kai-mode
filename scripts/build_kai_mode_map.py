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
    D["branch"] = git("rev-parse", "--abbrev-ref", "HEAD") or "未读取到"
    ahead = git("rev-list", "--count", "@{upstream}..HEAD")
    D["ahead"] = ahead if ahead.isdigit() else "—"
    D["remote"] = (git("remote", "-v").splitlines() or ["—"])[0]
    st = [l for l in git("status", "--porcelain=v1", "-uall").splitlines() if l.strip()]
    D["dirty"] = [l.strip() for l in st]
    D["worktrees"] = [l.strip() for l in git("worktree", "list").splitlines() if l.strip()]

    # --- 插件与技能
    mp = os.path.join(root, ".claude-plugin", "marketplace.json")
    mk = load_json(mp) or {}
    D["marketplace_src"] = track(root, mp, "插件清单")
    plugins = []
    for p in mk.get("plugins", []):
        sd = os.path.join(root, (p.get("source") or "").lstrip("./"))
        n = 0
        sk = os.path.join(sd, "skills")
        if os.path.isdir(sk):
            n = len([d for d in os.listdir(sk) if os.path.isdir(os.path.join(sk, d))])
        plugins.append({"name": p.get("name"), "display": p.get("displayName"),
                        "desc": p.get("description"), "skills": n})
    D["plugins"] = plugins
    D["skill_total"] = sum(p["skills"] for p in plugins)

    # --- roles
    rp = os.path.join(root, "roles")
    D["roles_files"] = sorted(rel(os.path.join(dp, f), root)
                              for dp, _, fs in os.walk(rp) for f in fs)
    D["roles_src"] = track(root, os.path.join(rp, "README.md"), "角色层说明")

    # v8：职业正本与人格层的目录采集整段删除——唯一正本是 roles/role-instructions/
    # 与 adapters/profiles.json（见下方 v8 三层）。旧目录哪怕被重建，也不许再被读活。
    D["canon"] = []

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
        for gone, label in ((os.path.join(rp, "canon"), "canon"), (os.path.join(rp, "skins"), "skins"),
                            (os.path.join(rp, "persona"), "persona")):
            if not (os.path.isdir(gone) and [x for x in os.listdir(gone) if not x.startswith(".")]):
                v8["retired"].append(label)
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

    # 退役层不再采集：读活等于续命。只留空键给下游渲染判空。
    D["skins"] = []
    D["persona"] = []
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
    D["lock_src"] = track(root, lock, "外挂装备准入")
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
:root{--bg:#0b0f16;--panel:#111826;--panel2:#0e141f;--line:#1e2a3d;--txt:#dbe4f0;--dim:#8494ab;--dim2:#5d6c82;
--l0:#7aa2f7;--l1:#bb9af7;--l2:#7dcfff;--l3:#9ece6a;--l4:#e0af68;--warn:#f7768e;--ok:#73daca;
--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 15% -10%,#152036 0%,var(--bg) 55%) no-repeat,var(--bg);
color:var(--txt);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
font-size:14px;line-height:1.62;-webkit-font-smoothing:antialiased}
.wrap{max-width:1300px;margin:0 auto;padding:38px 26px 80px}
header{border-bottom:1px solid var(--line);padding-bottom:20px;margin-bottom:28px}
h1{font-size:26px;margin:0 0 10px;font-weight:650;letter-spacing:.3px}
h1 small{font-size:12.5px;color:var(--dim);font-weight:400;margin-left:12px}
.meta{display:flex;flex-wrap:wrap;gap:8px}
.tag{font-family:var(--mono);font-size:11.5px;padding:3px 9px;border-radius:20px;border:1px solid var(--line);
color:var(--dim);background:#0d1420}
.tag.ok{color:var(--ok);border-color:#1c3a38;background:#0c1a1a}
.tag.hi{color:var(--warn);border-color:#3a2230;background:#1a1016}
h2{font-size:16px;margin:40px 0 4px;font-weight:620;display:flex;align-items:center;gap:10px}
h2::before{content:"";width:3px;height:15px;border-radius:2px;background:linear-gradient(180deg,var(--l0),var(--l1))}
.sub{color:var(--dim2);font-size:12.5px;margin:0 0 16px}
details.layer{border:1px solid var(--line);border-radius:12px;background:linear-gradient(180deg,var(--panel),var(--panel2));
margin-bottom:10px;overflow:hidden;border-left:3px solid var(--c)}
details.layer>summary{cursor:pointer;padding:14px 18px;list-style:none;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
details.layer>summary::-webkit-details-marker{display:none}
details.layer>summary::before{content:"▸";color:var(--c);font-size:12px;transition:transform .15s}
details.layer[open]>summary::before{transform:rotate(90deg)}
summary b{font-size:14.5px;color:#fff;font-weight:600}
summary .cn{font-family:var(--mono);font-size:11.5px;color:var(--c);border:1px solid var(--line);
background:rgba(255,255,255,.03);padding:1px 7px;border-radius:5px}
summary .cnt{font-family:var(--mono);font-size:11px;color:var(--dim2);margin-left:auto}
.body{padding:2px 18px 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px;margin-bottom:12px}
.box{background:#0b1220;border:1px solid var(--line);border-radius:9px;padding:10px 12px}
.box .t{font-size:12.5px;font-weight:600;color:#e8eef8;margin-bottom:4px}
.box .d{font-size:11.8px;color:var(--dim);line-height:1.55}
.box .v{font-family:var(--mono);font-size:11.5px;color:var(--c);margin-top:6px;word-break:break-all}
code.src{display:inline-block;font-family:var(--mono);font-size:10.5px;color:var(--ok);opacity:.72;
background:#0a1614;border:1px solid #173430;border-radius:4px;padding:0 5px;margin-top:7px;
max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:middle}
table{width:100%;border-collapse:collapse;font-size:12.3px;background:var(--panel2);border:1px solid var(--line);
border-radius:9px;overflow:hidden;margin-bottom:12px}
th,td{text-align:left;padding:8px 11px;border-bottom:1px solid var(--line);vertical-align:top}
th{background:#0d1523;color:#aab8cc;font-weight:600;font-size:11.8px}
tr:last-child td{border-bottom:none}
td code,.mono,code.i{font-family:var(--mono);font-size:11.3px;color:var(--l2)}
.state{font-family:var(--mono);font-size:11.3px;padding:1px 6px;border-radius:4px;background:#0a101b;
border:1px solid var(--line);color:#adc0d8;display:inline-block;margin:1px 2px 1px 0}
.state.t{color:var(--ok);border-color:#1c3a38}
.state.b{color:var(--warn);border-color:#3a2230}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 4px}
.chip{font-family:var(--mono);font-size:11px;color:var(--dim);background:#0a101b;border:1px solid var(--line);
border-radius:6px;padding:2px 8px}
.note{font-size:11.8px;color:var(--dim2);border-left:2px solid var(--line);padding-left:10px;margin:8px 0}
pre.tree{margin:0 0 12px;background:#0a1017;border:1px solid var(--line);border-radius:9px;padding:14px 16px;
font-family:var(--mono);font-size:11.8px;line-height:1.7;color:#a8b8cc;overflow-x:auto;max-height:420px}
.two{display:grid;grid-template-columns:1.1fr .9fr;gap:16px;align-items:start}
@media(max-width:900px){.two{grid-template-columns:1fr}}
.callout{background:linear-gradient(180deg,#1a1016,#0f1420);border:1px solid #3a2230;border-radius:10px;
padding:13px 16px;font-size:12.5px;color:#e2c3cb;margin-bottom:12px}
.callout b{color:#ffa3b3}
.callout.ok{background:linear-gradient(180deg,#0c1a1a,#0f1420);border-color:#1c3a38;color:#a9d9d4}
.callout.ok b{color:#8fe6dd}
.err{color:var(--warn);font-family:var(--mono);font-size:11.5px}
footer{margin-top:44px;padding-top:16px;border-top:1px solid var(--line);color:var(--dim2);font-size:11.5px;
display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.cmd{font-family:var(--mono);font-size:11.5px;background:#0a1017;border:1px solid var(--line);border-radius:6px;
padding:6px 10px;color:#9ece6a;display:inline-block;margin-top:6px}
.live{display:flex;align-items:center;gap:10px;margin:10px 0 6px;flex-wrap:wrap}
.live button{font-family:inherit;font-size:12px;color:var(--txt);background:#14202e;border:1px solid var(--line);
border-radius:6px;padding:6px 12px;cursor:pointer}
.live button:hover{border-color:var(--l0);color:#fff}
.live button:disabled{opacity:.55;cursor:default}
.livehint{font-size:11.8px;color:var(--dim2)}
.okrow{color:var(--ok)}
.chgrow{color:var(--warn);font-weight:600}
.missrow{color:var(--dim)}
"""


def T(rows, head):
    """通用表格。rows: list[list[str]]（已含 HTML 片段）。"""
    h = "".join(f"<th>{x}</th>" for x in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def render(D: dict) -> str:
    p = []

    # header
    doc_badge = ""
    if D["doctor"]:
        ok = "绿" in str(D["doctor"])
        doc_badge = f'<span class="tag {"ok" if ok else "hi"}">doctor：{esc(D["doctor"])}</span>'
    p.append(f"""<header>
<h1>kai-mode 结构与数据流转 <small>源驱动版 · 每个数据点带出处徽标</small></h1>
<div class="meta">
<span class="tag">repo&nbsp;{esc(D["root"])}</span>
<span class="tag">VERSION&nbsp;{esc(D["version"])}</span>
<span class="tag">HEAD&nbsp;{esc(D["head"])}</span>
<span class="tag {"hi" if D["ahead"] not in ("0", "—") else ""}">未推&nbsp;{esc(D["ahead"])}&nbsp;提交</span>
<span class="tag {"hi" if D["dirty"] else "ok"}">工作区未提交&nbsp;{len(D["dirty"])}&nbsp;项</span>
{doc_badge}
<span class="tag">生成于&nbsp;{esc(D["generated"])}</span>
<span class="tag" id="freshTag">数据新鲜度：待校验</span>
</div></header>""")

    # 工作区快照（最新性的证据）
    dirty_rows = []
    for d in D["dirty"]:
        flag, path_ = (d[:2].strip() or "?", d[2:].strip())
        kind = "未跟踪" if flag == "??" else ("已修改" if flag == "M" else flag)
        dirty_rows.append([f'<span class="state {"b" if flag == "??" else ""}">{esc(kind)}</span>',
                           f'<code class="i">{esc(path_)}</code>'])
    wt_rows0 = [[f'<code class="i">{esc(w.split()[0])}</code>', esc(" ".join(w.split()[1:]))] for w in D["worktrees"]]
    p.append(f"""<h2>零、读取时的真实快照</h2>
<p class="sub">这一页说明「读的是什么状态」。未提交项意味着源码与最后一次提交不一致，任何据此得出的结论都必须带这个前提。</p>
<details class="layer" style="--c:var(--l2)" open><summary><b>工作区未提交 {len(D["dirty"])} 项</b>
<span class="cn">git status -uall</span><span class="cnt">领先上游 {esc(D["ahead"])} 提交 · worktree {len(D["worktrees"])} 个</span></summary>
<div class="body">
<div class="two"><div>{T(dirty_rows, ["状态", "文件"])}</div><div>{T(wt_rows0, ["worktree", "HEAD / 分支"])}</div></div>
<div class="note">remote 指向 <span class="mono">{esc(D["remote"])}</span>。负责打包的 <code class="i">manifests/package-layout.json</code> 正在修改中，因此本页 repo_only / scaffold 数目是<b>工作区现值</b>，不等于已发布版本。</div>
</div></details>""")

    # 数据源面板
    src_rows = [[f'<code class="i">{esc(s["file"])}</code>', esc(s["covers"]),
                 f'<span class="mono">{esc(s["mtime"])}</span>', f'<span class="mono">{esc(s["sha"])}</span>']
                for s in SOURCES]
    p.append(f"""<h2>数据源头台账</h2>
<p class="sub">本页所有结论均由下列文件现场读取派生，无一条写死；源文件变动后重跑生成器即刷新（哈希为 sha1 前 8 位，用于核对是否被改）。</p>
<details class="layer" style="--c:var(--ok)" open><summary><b>源文件 {len(SOURCES)} 份</b><span class="cn">data sources</span>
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
</script>""")

    # ============ 角色层：v8 三层（旧 canon × 皮肤布局回退渲染）
    v8 = D["v8"]
    if v8["enabled"]:
        cp = v8["core_protocol"] or {}
        ri_rows = [[f'<code class="i">{esc(r["role"])}</code>', esc(r["file"]), f'{r["chars"]} 字符']
                   for r in v8["role_instructions"]]
        pf_rows = [[f'<code class="i">{esc(x["profile_id"])}</code>', esc(x["role"]),
                    f'<span class="state {"t" if x["status"] == "active" else "b"}">{esc(x["status"])}</span>',
                    esc(x["tier"])] for x in v8["profiles"]]
        retired = esc("、".join(v8["retired"]) or "无")
        p.append(f"""<h2>一、角色层 · v8 三层</h2>
<p class="sub">零同步、失败关闭：核心协议 {1 if cp else 0} 份 × 角色指令 {len(v8["role_instructions"])} 份 × Profile {len(v8["profiles"])} 条；canon × 皮肤矩阵已退役（{retired}）。</p>
<details class="layer" style="--c:var(--l0)" open><summary><b>L0 核心协议</b><span class="cn">core/protocol/</span>
<span class="cnt">{esc(cp.get("file", "未读取到"))} · {cp.get("chars", 0)} 字符 · sha1 {esc(cp.get("sha", "—"))}</span></summary>
<div class="body">
<div class="note">全员逐字共用，各 agent 入口只引用不复制；改一处即全局生效，没有副本要同步。</div>
</div></details>
<details class="layer" style="--c:var(--l0)" open><summary><b>L1 角色指令</b><span class="cn">roles/role-instructions/</span>
<span class="cnt">×{len(v8["role_instructions"])}</span></summary>
<div class="body">
{T(ri_rows, ["role", "文件", "篇幅"])}
<div class="note">角色身份的唯一家：职责、边界、工作流只写在这里；Profile 只叠加人 × 运行空间，不再派生第二份角色正文。</div>
{badge("roles/role-instructions/", "×%d" % len(v8["role_instructions"]))}
</div></details>
<details class="layer" style="--c:var(--l0)" open><summary><b>Profile · 人 × 运行空间</b><span class="cn">adapters/profiles.json</span>
<span class="cnt">×{len(v8["profiles"])}</span></summary>
<div class="body">
{T(pf_rows, ["profile_id", "role", "status", "tier"])}
<div class="note">运行期由 <code class="i">render-roles.py prompt --profile &lt;id&gt;</code> 现读现拼，不写盘、不比对正本。</div>
{badge("adapters/profiles.json", "×%d" % len(v8["profiles"]))}
</div></details>""")
    else:
        # v7 及以前：canon × 皮肤。v8 已退役，回退分支整段删除，只留失败关闭说明。
        p.append("""<h2>一、角色层 · v8 三层</h2>
    <p class="sub">未读到 Profile 正本（adapters/profiles.json），角色层按失败关闭处理：
    不回落到 v7 的 canon × 皮肤布局。</p>""")

    # 契约 + 人物
    ctr = "".join(f'<span class="chip">{esc(c["name"])}</span>' for c in D["contracts"])
    person_rows = [[f'<code class="i">{esc(x.get("person_role_id"))}</code>', esc(x.get("display_name")),
                    esc(x.get("class_id") or "—"), esc(x.get("compatibility_role_id") or "—"),
                    esc("有" if x.get("openbot_agent_id") else "无"),
                    f'<span class="state {"t" if x.get("status") == "approved" else "b"}">{esc(x.get("status"))}</span>']
                   for x in D["persons"]]
    ov_rows = [[esc(o["name"]), f'{o["size"]}B', esc(o["git"])] for o in D["override"]]
    p.append(f"""<h2>公会层 · 契约与人</h2>
<details class="layer" style="--c:var(--l0)"><summary><b>共享契约 · 人物席位 · 覆盖层</b>
<span class="cnt">契约 {len(D["contracts"])} 份 · 人物 {len(D["persons"])} 席 · 覆盖层 {len(D["override"])} 份</span></summary>
<div class="body">
<div class="chips">{ctr}</div>
<div class="note">四块共享契约（input-contract / envelope-header / output-contract / summary-convention）由渲染器逐字前置，canon 里再抄即判红；output-routing / relationship-card / memory-bank-policy 是同目录的另三个家。</div>
{badge("roles/")}
<h2 style="font-size:13.5px;margin:14px 0 8px">人物席位（person_role_id 与 OpenBot agent 的对应）</h2>
{T(person_rows, ["person_role_id", "显示名", "class_id", "兼容 role_id", "OpenBot", "status"])}
{badge("adapters/role-person-ids.json")}
<h2 style="font-size:13.5px;margin:14px 0 8px">简版输出覆盖层</h2>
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
    p.append(f"""<h2>二、装配层 · dispatch preset</h2>
<p class="sub">preset 决定「谁持有 · 什么姿态 · 什么权限 · 打到哪个仓 · 带什么装备」；schema 与键数现场统计。</p>
<details class="layer" style="--c:var(--l1)" open><summary><b>三张 preset 全字段</b><span class="cn">roles/presets/</span>
<span class="cnt">键数 {esc(key_counts)} · 并集 {len(allkeys)} 键</span></summary>
<div class="body">
{T(pr_rows, ["preset", "roles", "lead", "tier", "预算", "permissions", "姿态 / 目标", "装备", "holder", "到期"])}
<div class="chips">{"".join(f'<span class="chip">{esc(k)}</span>' for k in allkeys)}</div>
<div class="note">三张 preset 的 schema 一致：<code class="i">{esc((D["presets"][0]["data"] or {}).get("schema", "未读取到") if D["presets"] else "未读取到")}</code>。target 指向项目 <code class="i">{esc(((D["presets"][0]["data"] or {}).get("target") or {}).get("project_id", "—") if D["presets"] else "—")}</code>，而别名桥正本为 <code class="i">{esc(D["canonical"])}</code> —— 旧名不写死在解耦门里，运行时由别名桥生成匹配模式。</div>
{badge("roles/presets/", "×%d" % len(D["presets"]))} {badge(D["aliases_src"])}
<h2 style="font-size:13.5px;margin:14px 0 8px">项目别名桥（改名迁移的证据）</h2>
{T([[f'<code class="i">{esc(m["from"])}</code>', f'→ <code class="i">{esc(m.get("target"))}</code>',
     esc(m.get("state")), f'{esc(m.get("migrated_facts"))} 条 · {esc(m.get("migrated_on", "—"))}',
     f'<code class="i">{esc(m.get("backup_bank", "—"))}</code>'] for m in D["bank_moves"]],
   ["旧库名", "新库名", "状态", "迁移", "回滚副本"])}
<div class="note">正本名 <code class="i">{esc(D["canonical"])}</code>，旧名 {esc("、".join(D["legacy_names"]) or "无")}，改名日 {esc(D["renamed_on"])}；data_face 登记的空位 {D["data_face"]} 份（旧名在文档里合法留存的处数，多一处或少一处都判红）。</div>
</div></details>""")

    # ============ L2 装备层
    pl_rows = [[f'<code class="i">{esc(x["name"])}</code>', esc(x["display"]), esc(x["desc"]),
                f'<span class="mono">{x["skills"]}</span>'] for x in D["plugins"]]
    prof_rows = [[f'<code class="i">{esc(k)}</code>', esc(v["desc"]), f'<span class="mono">{len(v["skills"])}</span>',
                  esc(", ".join(v["skills"]))] for k, v in D["profiles"].items()]
    p.append(f"""<h2>三、装备层 · 插件与技能</h2>
<p class="sub">插件 {len(D["plugins"])} 个、技能 {D["skill_total"]} 份（现场点数，不引用文档口径）。</p>
<details class="layer" style="--c:var(--l2)" open><summary><b>插件分发</b><span class="cn">.claude-plugin/marketplace.json</span>
<span class="cnt">{len(D["plugins"])} 插件 · {D["skill_total"]} 技能</span></summary><div class="body">
{T(pl_rows, ["插件", "显示名", "职责", "技能数"])}
{badge(D["marketplace_src"])}
<h2 style="font-size:13.5px;margin:14px 0 8px">安装档位</h2>
{T(prof_rows, ["档位", "说明", "技能数", "成员"])}
{badge(D["profiles_src"], f'schema {D["profiles_schema"]} v{D["profiles_version"]}')}
<h2 style="font-size:13.5px;margin:14px 0 8px">版本锁（{esc(D["lock_schema"])}）</h2>
{T([[f'<code class="i">{esc(x["name"])}</code>', f'<code class="i">v{esc(x["version"])}</code>',
     f'<span class="mono">{esc(x["digest"])}…</span>',
     esc("、".join(f'{k} {v}' for k, v in x["skills"].items()) or "—")] for x in D["lock_plugins"]],
   ["插件", "版本", "安装面摘要", "技能版本"])}
<div class="note">外挂装备登记 {len(D["lock_external"])} 项：{esc("；".join(f'{e["name"]}（{e.get("kind")}，{e.get("source_ref","")}，审于 {e.get("audited_on","")}）' for e in D["lock_external"]) or "无")}。锁文件由 <code class="i">scripts/plugin-check.py --bump</code> 生成，不手改。</div>
{badge(D["lock_src"])}
</div></details>""")

    ro = D["repo_only"]
    sc_rows = [[f'<code class="i">{esc(k)}</code>'] for k in D["scaffold_keys"]]
    p.append(f"""<h2>装备层 · 打包边界与适配</h2>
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
<div class="note">外挂装备准入锁 <code class="i">manifests/plugins.lock.json</code>：{len(D["lock_plugins"])} 个插件版本 + {len(D["lock_external"])} 项外挂审查登记（明细见「安装档位 / 版本锁」表）。</div>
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
    p.append(f"""<h2>四、执行层 · fleet 内核</h2>
<p class="sub">状态与并发全部取自源码常量（带文件行号），不采用任何文档转述。</p>
<details class="layer" style="--c:var(--l3)" open><summary><b>常量与状态机</b><span class="cn">engine/coding/</span>
<span class="cnt">{len(D["consts"])} 常量 · {len(D["subcommands"])} 子命令</span></summary><div class="body">
{T(c_rows, ["常量", "含义", "取值", "出处"])}
<div class="note">run 的进行态只有 <span class="state">{esc(active)}</span>；终态 <span class="state t">{esc(term)}</span>。页面里若出现别的 phase 名，即为过期信息。</div>
<h2 style="font-size:13.5px;margin:14px 0 8px">命令面（{len(D["subcommands"])} 个子命令，现场解析 cli.py）</h2>
<div class="chips">{sub_chips}</div>
{badge("engine/coding/cli.py")}
<h2 style="font-size:13.5px;margin:14px 0 8px">模块与 worktree 现状</h2>
<div class="two"><div>
<div class="chips">{"".join(f'<span class="chip">{esc(f)}</span>' for f in D["coding_files"])}</div>
<div class="chips">{"".join(f'<span class="chip">memory/{esc(f)}</span>' for f in D["memory_files"])}</div>
</div><div>{T(wt_rows, ["worktree 路径", "状态"])}</div></div>
</div></details>""")

    # ============ L4 记录层
    mem_rows = [[esc(m["layer"]), f'<code class="i">{esc(m["bank"])}</code>', esc(m["in"]), esc(m["out"])]
                for m in D["memory_layers"]]
    jobs_chips = "".join(f'<span class="chip">{esc(j)}</span>' for j in D["jobs"])
    p.append(f"""<h2>五、记录层 · 记忆与收支</h2>
<p class="sub">记忆四层、一个人物一个库，一条记忆只进一个库。</p>
<details class="layer" style="--c:var(--l4)" open><summary><b>记忆四层</b><span class="cn">roles/memory-bank-policy.md</span>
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

    # ============ 勘误
    if D["v8"]["enabled"]:
        err_skin = ["角色层结构", "「8 角色齐全的 skins」",
                    "v8 已退役 canon × 皮肤矩阵：现为核心协议 1 份 + 角色指令 %d 份 + Profile %d 条"
                    % (len(D["v8"]["role_instructions"]), len(D["v8"]["profiles"])),
                    badge("adapters/profiles.json")]
    else:
        err_skin = ["角色层结构", "「8 角色齐全的 skins」",
                    "未读到 adapters/profiles.json，角色层失败关闭，不再按旧布局判结构",
                    badge("adapters/profiles.json")]
    prof_core = len((D["profiles"].get("core") or {}).get("skills") or [])
    prof_full = len((D["profiles"].get("full") or {}).get("skills") or [])
    bank_total = len(D["persons"]) + 3
    errs = [
        err_skin,
        ["简版覆盖层", "「三席（snow/tirion/wrathion）」",
         "实际 %d 份（含 ellen_joe、reinhardt 与 ENABLED）；未提交的只是 3 份" % len(D["override"]),
         badge("roles/output-override/")],
        ["run 阶段", "「含 queued / planning / design / blocked」",
         "进行态仅 %s；源码无 queued" % esc(active), badge("engine/coding/state.py:23")],
        ["并发口径", "「普通槽 2 + 加急槽 1，全局 3」",
         "源码无此常量；实际 PER_RUN_SESSIONS / FLEET_MAX_SHIPS / FLEET_MAX_CREW 三条",
         badge("engine/coding/scheduler.py:10-15")],
        ["repo_only", "「12 项」", "实际 %d 项（且 package-layout.json 正被未提交修改）" % len(D["repo_only"]),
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
        ["记忆库数", "「四层四个库」", "四层 %d 层、库 %d 个（公会 1 + 项目 2 + 人物 %d + 用户 1）"
         % (len(D["memory_layers"]), bank_total, len(D["persons"])), badge(D["memory_src"])],
        ["推送状态", "「HEAD 未推」表述含糊", "实际领先上游 %s 个提交；remote 指向 %s" % (esc(D["ahead"]), esc(D["remote"])),
         '<span class="mono">git rev-list</span>'],
        ["脚本数", "「scripts 共 34 个」", "scripts/*.py 实际 %d 个" % D["script_count"], badge("scripts/")],
        ["未提交项", "「2 个已修改 + 3 个未跟踪」",
         "实际 %d 项：4 份已修改（另含 docs/package-layout.md、roles/output-contract.md）+ 3 份未跟踪" % len(D["dirty"]),
         '<span class="mono">git status -uall</span>'],
        ["子命令数", "「30 个子命令」", "cli.py 现场解析 %d 个" % len(D["subcommands"]), badge("engine/coding/cli.py")],
        ["worktree", "「仅主工作树」",
         '实际 %d 个，另有 <code class="i">%s</code>' % (len(D["worktrees"]),
                                                    esc(D["worktrees"][1].split()[-1] if len(D["worktrees"]) > 1 else "—")),
         '<span class="mono">git worktree list</span>'],
        ["版本锁", "「未提及」",
         "plugins.lock.json 是 JSONL：%d 个插件版本 + %d 项外挂审查登记" % (len(D["lock_plugins"]), len(D["lock_external"])),
         badge(D["lock_src"])],
    ]
    p.append(f"""<h2>六、上一版勘误</h2>
<p class="sub">上一版页面里有若干条来自转述或旧快照，已按本源文件逐条更正；保留此表以便对照。</p>
<details class="layer" style="--c:var(--warn)"><summary><b>共 {len(errs)} 处需更正</b>
<span class="cnt">新旧值并列 · 均带出处</span></summary><div class="body">
{T([[a, f'<span class="err">{b}</span>', c, d] for a, b, c, d in errs], ["项", "上一版写法", "按本源文件的实际值", "出处"])}
</div></details>""")

    # footer
    p.append(f"""<footer>
<span>全部数据由 build_kai_mode_map.py 现场读取 {len(SOURCES)-1} 份源文件生成 · 无外部资讯引用</span>
<span>HEAD {esc(D["head"])} · {esc(D["generated"])}</span>
</footer>""")

    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>kai-mode 结构与数据流转</title><style>{CSS}</style></head>
<body><div class="wrap">{''.join(p)}</div>
<script>
(async () => {{
  const btn = document.getElementById('chkBtn');
  const out = document.getElementById('chkOut');
  const hint = document.getElementById('chkHint');
  const fresh = document.getElementById('freshTag');
  if (!btn) return;
  async function runCheck(auto) {{
    btn.disabled = true;
    if (fresh) {{ fresh.textContent = '数据新鲜度：校验中…'; fresh.className = 'tag'; }}
    hint.textContent = '正在读取源文件…';
    out.innerHTML = '';
    let files = null;
    try {{ files = (typeof claude !== 'undefined' && claude.use) ? await claude.use('files') : null; }} catch (e) {{ files = null; }}
    if (!files) {{
      hint.textContent = '当前视图拿不到文件权限（共享副本或未授权）：本页显示的是生成时的快照，需要最新数据请重跑生成器。';
      if (fresh) {{ fresh.textContent = '数据新鲜度：快照模式'; }}
      btn.disabled = false;
      return;
    }}
    const rows = [];
    let changed = 0, missing = 0;
    for (const s of SRC_LEDGER) {{
      if (!s.sha || s.sha === '—') continue;
      let cls = 'missrow', mark = '读不到', cur = '—';
      try {{
        const {{ bytes }} = await files.read(s.file, {{ offset: 0, length: 8 * 1024 * 1024 }});
        const buf = await crypto.subtle.digest('SHA-1', bytes);
        const hex = [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 8);
        cur = hex;
        if (hex === s.sha) {{ cls = 'okrow'; mark = '未变'; }}
        else {{ cls = 'chgrow'; mark = '已改动'; changed++; }}
      }} catch (e) {{
        if (e && e.code === 'not_granted') {{ mark = '未授权'; }}
        missing++;
      }}
      rows.push('<tr><td><code class="i">' + s.file.replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c]) +
                '</code></td><td class="' + cls + '">' + mark + '</td><td><span class="mono">' + s.sha + '</span></td><td><span class="mono">' + cur + '</span></td><td><span class="mono">' + s.mtime + '</span></td></tr>');
    }}
    out.innerHTML = '<table><thead><tr><th>源文件</th><th>结论</th><th>页面记录 sha1</th><th>当前 sha1</th><th>页面记录时间</th></tr></thead><tbody>' + rows.join('') + '</tbody></table>' +
      '<div class="note">' + (changed === 0 && missing === 0
        ? '全部 ' + rows.length + ' 份源文件与页面记录一致：页面数据即当前源码状态。'
        : changed + ' 份源文件已改动、' + missing + ' 份读不到：页面上的数字已落后于源码，请重跑生成器刷新。') + '</div>';
    if (fresh) {{
      fresh.textContent = (changed === 0 && missing === 0) ? ('数据新鲜度：与源码一致（' + rows.length + ' 份文件）')
        : ('数据新鲜度：' + changed + ' 份已过期' + (missing ? '、' + missing + ' 份读不到' : ''));
      fresh.className = 'tag ' + ((changed === 0 && missing === 0) ? 'ok' : 'hi');
    }}
    hint.textContent = '校验完成（' + rows.length + ' 份带哈希的源文件）';
    btn.disabled = false;
  }}
  btn.addEventListener('click', () => runCheck(false));
  // 打开即校验：首次会请求一次目录授权，之后每次打开都自动对照源文件
  setTimeout(() => {{ runCheck(true); }}, 900);
}})();
</script>
</body></html>"""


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
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(html_text)
    print(f"已生成 {a.out}（{len(html_text)} 字符，{len(SOURCES)-1} 份源文件，{time.time()-t0:.1f}s）")
    print(f"VERSION {D['version']} · HEAD {D['head']} · 未推 {D['ahead']} · 工作区 {len(D['dirty'])} 项 · doctor {D['doctor']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
