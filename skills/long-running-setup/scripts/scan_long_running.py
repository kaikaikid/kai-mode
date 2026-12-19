#!/usr/bin/env python3
"""长会话就绪度机械盘点（long-running-setup 的确定性腿）。

按十项清单只读探查：项目说明、权限模式、拒绝规则、沙箱、云端环境、
验收检查、Stop 钩子、CI、审查、Projects。只报告检出状态，不装任何东西；
「未检出」可能是宿主私有配置（如全局 settings），报告里写清探法与限制。

用法::
    python scan_long_running.py [--root <仓根>] [--json] [--strict]
"""
import argparse
import glob
import json
import os
import sys

SKIP = {"node_modules", ".git", "__pycache__", ".coding", ".venv"}


def load_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def settings_files(root):
    out = []
    for rel in (".claude/settings.json", ".claude/settings.local.json"):  # canon:allow-host 宿主项目级配置面（本工具职责即盘点该面）
        p = os.path.join(root, *rel.split("/"))
        if os.path.exists(p):
            out.append(p)
    return out


def scan(root):
    rows = []

    def add(item, status, evidence):
        rows.append({"item": item, "status": status, "evidence": evidence})

    # 1 项目说明
    notes = [n for n in ("CLAUDE.md", "AGENTS.md") if os.path.exists(os.path.join(root, n))]
    add("1 项目说明", "已检出" if notes else "未检出",
        ("、".join(notes) if notes else "根目录无 CLAUDE.md / AGENTS.md"))

    cfgs = [(p, load_json(p)) for p in settings_files(root)]
    cfgs = [(p, c) for p, c in cfgs if isinstance(c, dict)]

    # 2 权限模式（自动模式）
    mode_found = None
    for p, c in cfgs:
        perm = c.get("permissions") or {}
        mode_found = perm.get("defaultMode") or c.get("permissionMode") or mode_found
    add("2 自动模式", "已检出" if mode_found else "需人工确认",
        (f"settings.json 权限模式={mode_found}" if mode_found
         else "项目级 settings 未写权限模式；宿主全局配置不在扫描面，须人工确认"))

    # 3 拒绝规则
    deny = []
    hooks_bash = False
    for p, c in cfgs:
        deny.extend(((c.get("permissions") or {}).get("deny") or []))
        hooks_bash = hooks_bash or bool((c.get("hooks") or {}).get("PreToolUse"))
    add("3 拒绝规则", "已检出" if deny else "未检出",
        (f"permissions.deny {len(deny)} 条" if deny
         else "项目级 settings 无 permissions.deny（可另查 PreToolUse 守卫）"))
    add("3b 命令守卫钩子", "已检出" if hooks_bash else "未检出",
        ("hooks.PreToolUse 已挂" if hooks_bash else "hooks.PreToolUse 未挂"))

    # 4 沙箱
    sandbox = any("sandbox" in c for _, c in cfgs)
    add("4 沙箱", "已检出" if sandbox else "需人工确认",
        ("settings.json 含 sandbox 配置" if sandbox
         else "项目级配置未检出沙箱键；宿主沙箱档位须人工确认"))

    # 5 云端环境
    add("5 云端环境", "不适用",
        "本地部署口径：无云会话配置也不阻塞；真要上云会话另案")

    # 6 验收检查
    verifiers = []
    if os.path.exists(os.path.join(root, "scripts", "doctor.py")):
        verifiers.append("scripts/doctor.py")
    if glob.glob(os.path.join(root, "scripts", "pre-apply-check*")):
        verifiers.append("scripts/pre-apply-check*")
    pkg = load_json(os.path.join(root, "package.json"))
    if isinstance(pkg, dict) and (pkg.get("scripts") or {}).get("test"):
        verifiers.append("package.json test 脚本")
    if os.path.exists(os.path.join(root, "Makefile")):
        verifiers.append("Makefile")
    add("6 验收检查", "已检出" if verifiers else "未检出",
        ("、".join(verifiers) if verifiers else "未发现 doctor / 测试脚本等可机检入口"))

    # 7 Stop 钩子
    stop_hook = any(bool((c.get("hooks") or {}).get("Stop")) for _, c in cfgs)
    add("7 Stop 钩子", "已检出" if stop_hook else "未检出",
        ("hooks.Stop 已挂" if stop_hook else "hooks.Stop 未挂（收尾验收靠流程门而非钩子）"))

    # 8 CI
    ci = glob.glob(os.path.join(root, ".github", "workflows", "*.y*ml"))
    add("8 CI", "已检出" if ci else "未检出",
        (f"{len(ci)} 个 workflow" if ci else ".github/workflows 不存在"))

    # 9 审查（独立 reviewer 面）
    reviewer_hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP]
        for fn in filenames:
            if "reviewer" in fn.lower() and fn.endswith(".md"):
                reviewer_hits.append(os.path.relpath(os.path.join(dirpath, fn), root))
        if len(reviewer_hits) > 3:
            break
    add("9 审查", "已检出" if reviewer_hits else "需人工确认",
        ("、".join(reviewer_hits[:3]) if reviewer_hits
         else "未找到 reviewer 定义文件；子代理三职是否启用须人工确认"))

    # 10 Projects（项目级配置面）
    proj = [p for p in (".ai/kai-mode.project.json", ".claude")
            if os.path.exists(os.path.join(root, *p.split("/")))]
    add("10 Projects", "已检出" if proj else "未检出",
        ("、".join(proj) if proj else "无 .ai 实例与 .claude 项目级配置"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="长会话就绪度只读盘点")
    ap.add_argument("--root", default=os.getcwd(), help="仓根（默认当前目录）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--strict", action="store_true", help="有「未检出」即 exit 1")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    rows = scan(root)
    if a.json:
        print(json.dumps({"root": root, "rows": rows}, ensure_ascii=False, indent=1))
    else:
        print(f"长会话就绪度盘点（只读）— {root}")
        for r in rows:
            print(f"- [{r['status']}] {r['item']}：{r['evidence']}")
        missing = [r["item"] for r in rows if r["status"] == "未检出"]
        print(f"小结：未检出 {len(missing)} 项" + (f"（{', '.join(missing)}）" if missing else ""))
    return 1 if (a.strict and any(r["status"] == "未检出" for r in rows)) else 0


if __name__ == "__main__":
    sys.exit(main())
