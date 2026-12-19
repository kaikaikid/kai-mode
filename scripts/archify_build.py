#!/usr/bin/env python3
"""archify_build.py — 从 build_kai_mode_map 的取数结果生成 archify architecture 候选图。

用途：结构快照页首屏矢量图的唯一数据来源。不改动 build_kai_mode_map.py，
只复用其 collect(root, run_doctor=False) 返回的字典 D，保证页面图与页面文字同源。

四层口径：场景 → 角色 → 工具 → 执行，记录层横向贯穿，装配不算一层。

归口交接（R5）：本脚本是结构页图数据的继任归口（smith 技能已迁应用层
`apps/skills/smith/`，不再是本链 owner；页面侧门禁归口在
`scripts/doctorlib/checks_page.py`）。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- helpers


def _load_collect(root: str):
    """按路径加载 build_kai_mode_map.collect，避免依赖 sys.path 与包结构。"""
    src = os.path.join(root, "scripts", "build_kai_mode_map.py")
    if not os.path.isfile(src):
        src = os.path.join(HERE, "build_kai_mode_map.py")
    spec = importlib.util.spec_from_file_location("_bkm_map", src)
    if spec is None or spec.loader is None:
        raise SystemExit("无法加载 build_kai_mode_map.py: %s" % src)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.collect


def slug(raw: str, prefix: str = "n") -> str:
    """合法 id：^[a-zA-Z][a-zA-Z0-9_-]*$。"""
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(raw or "")).strip("_")
    if not s:
        s = prefix
    if not s[0].isalpha():
        s = prefix + "_" + s
    return s[:48]


def clip(text: str, limit: int) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= limit else t[: limit - 1] + "…"


# ---------------------------------------------------------------- layers


def scene_nodes(D: dict, top: int):
    """第一层：场景层（roles/scenes/*.md 的非 task 文件）。"""
    out, ids = [], []
    scenes = D.get("scenes") or []
    for i, sc in enumerate(scenes):
        nid = "scene_" + slug(sc.get("name") or sc.get("display") or i)
        label = clip(sc.get("display") or sc.get("name") or nid, 18)
        sub = clip(sc.get("call") or sc.get("when") or "", 26)
        out.append({
            "id": nid,
            "type": "external",
            "label": label,
            "sublabel": sub or "入口场景",
            "icon": "flag",
            "pos": [70 + i * 176, top],
            "size": [150, 58],
            "sources": [{"path": sc.get("file") or "", "label": "scene"}],
        })
        ids.append(nid)
    return out, ids


def role_nodes(D: dict, top: int):
    """第二层：角色层（roles/role-instructions/*.md）。"""
    out, ids = [], []
    roles = ((D.get("v8") or {}).get("role_instructions")) or []
    for i, r in enumerate(roles):
        nid = "role_" + slug(r.get("role") or i)
        out.append({
            "id": nid,
            "type": "backend",
            "label": clip(r.get("role") or nid, 20),
            "sublabel": "%s 字" % (r.get("chars") or 0),
            "icon": "person",
            "pos": [70 + i * 176, top],
            "size": [150, 58],
            "sources": [{"path": r.get("file") or "", "label": "role"}],
        })
        ids.append(nid)
    return out, ids


def tool_nodes(D: dict, top: int):
    """第三层：工具层（marketplace 插件与其技能数）。"""
    out, ids = [], []
    for i, p in enumerate(D.get("plugins") or []):
        nid = "tool_" + slug(p.get("name") or i)
        out.append({
            "id": nid,
            "type": "cloud",
            "label": clip(p.get("display") or p.get("name") or nid, 18),
            "sublabel": "%d 技能" % int(p.get("skills") or 0),
            "icon": "briefcase",
            "pos": [70 + i * 176, top],
            "size": [150, 58],
            "sources": [{"path": "skills", "label": "skills"}],
        })
        ids.append(nid)
    return out, ids


def exec_nodes(D: dict, top: int):
    """第四层：执行面（门禁 / 棘轮 / 发布 / 看板）。"""
    dirty = D.get("dirty") or []
    spec = [
        ("exec_doctor", "doctor 门禁", "专职门禁 · checks", "security", "security",
         "scripts/doctor.py"),
        ("exec_keepfit", "keep-fit 棘轮", "基线只降不升", "database", "moon",
         "manifests/keep-fit-baseline.json"),
        ("exec_publish", "artifact 发布", "版本号单调递增", "cloud", "cloud",
         "scripts/publish_structure.py"),
        ("exec_board", "看板 live", "本机钩子直刷", "database", "clock",
         "scripts/board_live.py"),
    ]
    out, ids = [], []
    for i, (nid, label, sub, typ, icon, src) in enumerate(spec):
        out.append({
            "id": nid,
            "type": typ,
            "label": label,
            "sublabel": sub,
            "icon": icon,
            "pos": [70 + i * 176, top],
            "size": [150, 58],
            "sources": [{"path": src, "label": "source"}],
        })
        ids.append(nid)
    # 工作区状态做成第五个执行节点，读数来自 D["dirty"]
    out.append({
        "id": "exec_worktree",
        "type": "security",
        "label": "工作区状态",
        "sublabel": "%d 改动待提交" % len(dirty),
        "icon": "active",
        "pos": [70 + 4 * 176, top],
        "size": [150, 58],
        "sources": [{"path": ".git", "label": "worktree"}],
    })
    ids.append("exec_worktree")
    return out, ids


def record_layer(D: dict, top: int):
    """记录层：横向贯穿四层，不是第五层。"""
    ov = D.get("override") or []
    total = len(ov)
    node = {
        "id": "record_ledger",
        "type": "messagebus",
        "label": "记录层",
        "sublabel": "override %d · 贯穿留痕" % total,
        "icon": "clock",
        # 左端头要容下三条留痕边（每条约 30px 端口），54px 只够两条，
        # 会给 finalize 报 "fits 2 ports" 并要求重摆；84px 刚好放下三条。
        # x 必须和各层首列（70）错开：两端同列时路由只能往画布左侧外扩，
        # 会被门禁判成负坐标越界（-3）。
        "pos": [290, top],
        "size": [930, 84],
        "sources": [{"path": "roles/output-override", "label": "override"}],
    }
    return [node], ["record_ledger"]


# ---------------------------------------------------------------- main


def repository_evidence(root: str):
    """节点带 sources 时 archify 要求 meta.repository（url + 40 位 revision）。"""
    import subprocess

    def git(*args):
        try:
            return subprocess.run(["git", "-C", root] + list(args),
                                  capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception:
            return ""

    rev = git("rev-parse", "HEAD")
    url = git("remote", "get-url", "origin")
    if len(rev) != 40 or not url:
        return None
    provider = None
    low = url.lower()
    if "github.com" in low:
        provider = "github"
    elif "gitee.com" in low:
        provider = "gitee"
    elif "gitlab" in low:
        provider = "gitlab"
    meta = {"url": url, "revision": rev, "link_mode": "local-only"}
    if provider:
        meta["provider"] = provider
    return meta


def rev_files(root: str):
    """pinned revision 内的全部路径；archify 会逐条核验 sources。"""
    import subprocess

    try:
        out = subprocess.run(["git", "-C", root, "ls-tree", "-r", "--name-only", "HEAD"],
                             capture_output=True, text=True, timeout=40).stdout
    except Exception:
        return None
    files = [ln.strip() for ln in out.splitlines() if ln.strip()]
    return set(files) or None


def keep_existing_sources(node: dict, tracked) -> dict:
    """sources 里的路径必须在 pinned revision 中存在，否则整条摘掉。"""
    srcs = node.get("sources")
    if not srcs:
        return node
    if tracked is None:
        node.pop("sources", None)
        return node
    kept = []
    for s in srcs:
        p = (s.get("path") or "").strip("/")
        if not p:
            continue
        if p in tracked or any(f.startswith(p + "/") for f in tracked):
            kept.append(s)
    if kept:
        node["sources"] = kept[:3]
    else:
        node.pop("sources", None)
    return node


def apply_sources(nodes, tracked):
    return [keep_existing_sources(dict(n), tracked) for n in nodes]


def build(root: str, quality: str = "showcase") -> dict:
    collect = _load_collect(root)
    D = collect(root, False)
    repo_meta = repository_evidence(root)
    tracked = rev_files(root)

    # 行距 160：图要在 900px 视口里整幅可见，行距过大会把图顶出首屏
    row_y = [120, 280, 440, 600]
    s_nodes, s_ids = scene_nodes(D, row_y[0])
    r_nodes, r_ids = role_nodes(D, row_y[1])
    t_nodes, t_ids = tool_nodes(D, row_y[2])
    e_nodes, e_ids = exec_nodes(D, row_y[3])
    l_nodes, l_ids = record_layer(D, 700)

    components = (apply_sources(s_nodes, tracked) + apply_sources(r_nodes, tracked)
                  + apply_sources(t_nodes, tracked) + apply_sources(e_nodes, tracked)
                  + apply_sources(l_nodes, tracked))
    missing = [c["id"] for c in components if not c.get("sources")]
    if missing:
        print("[warn] 以下节点在 pinned revision 中无对应源文件，已不挂 sources: %s"
              % ", ".join(missing), file=sys.stderr)

    boundaries = [
        {"kind": "region", "label": "场景层 · 做什么", "wraps": s_ids, "pad": 18},
        {"kind": "region", "label": "角色层 · 谁来做", "wraps": r_ids, "pad": 18},
        {"kind": "region", "label": "工具层 · 用什么", "wraps": t_ids, "pad": 18},
        {"kind": "region", "label": "执行层 · 落到哪", "wraps": e_ids, "pad": 18},
        {"kind": "region", "label": "记录层 · 贯穿四层", "wraps": l_ids, "pad": 14},
    ]

    connections = [
        {"id": "s_to_r", "from": s_ids[0] if s_ids else "record_ledger",
         "to": r_ids[0] if r_ids else "record_ledger", "label": "选场景 → 定角色",
         "variant": "emphasis"},
        {"id": "r_to_t", "from": r_ids[0] if r_ids else "record_ledger",
         "to": t_ids[0] if t_ids else "record_ledger", "label": "角色 → 取技能",
         "variant": "emphasis"},
        {"id": "t_to_e", "from": t_ids[0] if t_ids else "record_ledger",
         "to": e_ids[0] if e_ids else "record_ledger", "label": "技能 → 门禁",
         "variant": "emphasis"},
    ]
    # 记录层贯穿：四层各引一条虚线回到记录层
    for idx, (layer_name, lids) in enumerate((("场景层", s_ids), ("角色层", r_ids),
                                             ("工具层", t_ids), ("执行层", e_ids))):
        if not lids:
            continue
        connections.append({
            "id": "ledger_%d" % (idx + 1),
            "from": "record_ledger",
            "to": lids[0],
            "label": "留痕",
            "variant": "dashed",
        })

    cards = [
        {"dot": "cyan", "title": "场景层", "items": [
            "roles/scenes/*.md 共 %d 个场景" % len(s_ids),
            "seq 决定行进顺序，task.md 是任务模板"]},
        {"dot": "emerald", "title": "角色层", "items": [
            "roles/role-instructions/ 共 %d 份正本" % len(r_ids),
            "唯一正本，不再有 canon / skins 副本"]},
        {"dot": "violet", "title": "工具层", "items": [
            "%d 个插件 · %d 个技能" % (len(t_ids), int(D.get("skill_total") or 0)),
            "技能以 SKILL.md 为准计数"]},
        {"dot": "rose", "title": "执行层", "items": [
            "doctor 门禁 + keep-fit 棘轮双闸",
            "发布走 artifact 版本号，失败不递增"]},
    ]

    views = []
    for vid, vlabel, vids in (("v_scene", "只看场景", s_ids), ("v_role", "只看角色", r_ids),
                              ("v_tool", "只看工具", t_ids), ("v_exec", "只看执行", e_ids)):
        if vids:
            views.append({"id": vid, "label": vlabel, "focus": vids})

    return {
        "schema_version": 1,
        "diagram_type": "architecture",
        "meta": dict({
            "title": "kai-mode · 结构快照",
            "subtitle": "场景 → 角色 → 工具 → 执行，记录层横向贯穿",
            "output": "structure.html",
            "quality_profile": quality,
            "visual_preset": "signal-flow",
            "animation": "trace",
            "legend": {
                # auto：只列图中真出现的语义类型。用 all 会把 frontend 之类
                # 本图根本没有的项也列出来，图例反成噪音。
                "mode": "auto",
                "entries": {
                    "external": {"label": "场景 · 做什么"},
                    "backend": {"label": "角色 · 谁来做"},
                    "cloud": {"label": "工具 · 用什么"},
                    "database": {"label": "落点 · 写哪里"},
                    "security": {"label": "门禁 · 拦什么"},
                    "messagebus": {"label": "记录层 · 贯穿"},
                },
            },
            "views": views,
            "viewBox": [1320, 880],
        }, **({"repository": repo_meta} if repo_meta else {})),
        "components": components,
        "boundaries": boundaries,
        "connections": connections,
        "cards": cards,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 kai-mode 结构快照的 archify architecture JSON")
    ap.add_argument("--repo", default=".", help="kai-mode 仓根")
    ap.add_argument("--out", default=os.path.join("temp", "structure.architecture.json"))
    ap.add_argument("--quality", default="showcase", choices=["standard", "showcase"])
    args = ap.parse_args()

    root = os.path.abspath(args.repo)
    data = build(root, args.quality)
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("components=%d boundaries=%d connections=%d cards=%d -> %s"
          % (len(data["components"]), len(data["boundaries"]),
             len(data["connections"]), len(data["cards"]), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
