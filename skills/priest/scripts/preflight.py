#!/usr/bin/env python
"""上手前体检：判断目标路径能不能被安全删除或改写。

用法:
    python preflight.py <路径...> --prescription <处方.json> [--backup-root <备份根>] [--json]

检查项固定六条，任一红即 rc=1，rc=1 不许上手：
  1 路径存在
  2 不在系统禁区
  3 不命中敏感项
  4 在 git 仓下，或已显式备份（否则不可恢复）
  5 真实路径不逃出仓根
  6 处方 JSON 在位且过圣骑士校验（缺处方或缺团长签字即红）

新规则先问「能不能机器判」，能判才加，加一条就在 CHECKS 里补一句。
"""
import json
import os
import subprocess
import sys

_DRIVE = os.environ.get("SystemDrive", "C:")
FORBIDDEN_ROOTS = [
    os.path.join(_DRIVE + os.sep, "Windows"),
    os.environ.get("ProgramFiles", os.path.join(_DRIVE + os.sep, "Program Files")),
    os.environ.get("ProgramFiles(x86)", os.path.join(_DRIVE + os.sep, "Program Files (x86)")),
    os.environ.get("ProgramData", os.path.join(_DRIVE + os.sep, "ProgramData")),
]
SENSITIVE = {".git", ".svn", ".ssh", ".aws", ".kube", ".env"}


def under(path, root):
    p = os.path.normcase(os.path.abspath(path))
    r = os.path.normcase(os.path.abspath(root))
    return p == r or p.startswith(r + os.sep)


def git_root(path):
    cur = os.path.abspath(path)
    if os.path.isfile(cur):
        cur = os.path.dirname(cur)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def backed_up(path, backup_root):
    if not backup_root:
        return False
    name = os.path.basename(os.path.normpath(path))
    for cand in (name, name + ".bak", name + ".zip", name + ".tar.gz"):
        if os.path.exists(os.path.join(backup_root, cand)):
            return True
    return False


def check_one(path, backup_root):
    res = []

    def add(name, ok, note=""):
        res.append({"check": name, "ok": ok, "note": note})

    real = os.path.realpath(path)
    exists = os.path.exists(path)
    add("路径存在", exists, real if not exists else "")

    hit = [r for r in FORBIDDEN_ROOTS if under(real, r)]
    add("不在系统禁区", not hit, ", ".join(hit))

    parts = {p.lower() for p in real.replace("/", os.sep).split(os.sep)}
    sens = sorted(parts & SENSITIVE)
    add("不命中敏感项", not sens, ", ".join(sens) if sens else "无")

    groot = git_root(real)
    recovered = bool(groot) or backed_up(real, backup_root)
    add("可恢复（git 或已备份）", recovered, groot or ("备份根 " + str(backup_root) if recovered else "无 git、无备份"))

    if groot:
        add("不逃出仓根", under(real, groot), groot)
    else:
        add("不逃出仓根", True, "无仓根，跳过")

    return {"path": real, "checks": res, "ok": all(r["ok"] for r in res)}


def check_prescription(path):
    """处方消费校验：处方缺失、读不出、缺团长签字或字段不齐，一律红。"""
    res = []

    def add(name, ok, note=""):
        res.append({"check": name, "ok": ok, "note": note})

    if not path:
        add("处方在位（--prescription）", False, "未提供处方 JSON")
        return {"path": "", "checks": res, "ok": False}
    real = os.path.realpath(path)
    if not os.path.isfile(real):
        add("处方在位（--prescription）", False, "处方不存在：%s" % real)
        return {"path": real, "checks": res, "ok": False}
    add("处方在位（--prescription）", True, real)
    validator = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "paladin", "scripts", "check-prescription.py")
    if not os.path.isfile(validator):
        add("处方校验器在位", False, "找不到 %s" % validator)
        return {"path": real, "checks": res, "ok": False}
    proc = subprocess.run([sys.executable, validator, real], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    lines = [x.strip() for x in ((proc.stdout or "") + (proc.stderr or "")).splitlines() if x.strip()]
    note = lines[-1] if lines else "校验器无输出"
    add("处方过圣骑士校验（字段齐＋团长签字）", proc.returncode == 0, note)
    return {"path": real, "checks": res, "ok": all(r["ok"] for r in res)}


def main():
    args = [a for a in sys.argv[1:]]
    backup_root = None
    prescription = None
    as_json = False
    if "--json" in args:
        args.remove("--json")
        as_json = True
    if "--backup-root" in args:
        i = args.index("--backup-root")
        if i + 1 < len(args):
            backup_root = args[i + 1]
            del args[i:i + 2]
    if "--prescription" in args:
        i = args.index("--prescription")
        if i + 1 < len(args):
            prescription = args[i + 1]
            del args[i:i + 2]
        else:
            args.remove("--prescription")
    if not args:
        print(__doc__)
        return 2

    out = [check_one(p, backup_root) for p in args]
    presc = check_prescription(prescription)
    bad = [o for o in out if not o["ok"]]
    all_ok = not bad and presc["ok"]

    if as_json:
        print(json.dumps({"ok": all_ok, "targets": out, "prescription": presc},
                         ensure_ascii=False, indent=2))
    else:
        for o in out:
            print("目标: %s" % o["path"])
            for r in o["checks"]:
                print("  [%s] %-18s %s" % ("OK" if r["ok"] else "RED", r["check"], r["note"]))
        print("处方: %s" % (presc["path"] or "（未提供）"))
        for r in presc["checks"]:
            print("  [%s] %-18s %s" % ("OK" if r["ok"] else "RED", r["check"], r["note"]))
        print("%d 个目标 ｜ 绿 %d ｜ 红 %d ｜ rc=%d"
              % (len(out), len(out) - len(bad), len(bad), 0 if all_ok else 1))
        if not all_ok:
            print("有红项：不许上手。红项原样报团长，不绕过、不改判据。")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
