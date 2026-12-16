#!/usr/bin/env python
"""上手前体检：判断目标路径能不能被安全删除或改写。

用法:
    python preflight.py <路径...> [--backup-root <备份根>] [--json]

检查项固定五条，任一红即 rc=1，rc=1 不许上手：
  1 路径存在
  2 不在系统禁区
  3 不命中敏感项
  4 在 git 仓下，或已显式备份（否则不可恢复）
  5 真实路径不逃出仓根

新规则先问「能不能机器判」，能判才加，加一条就在 CHECKS 里补一句。
"""
import json
import os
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


def main():
    args = [a for a in sys.argv[1:]]
    backup_root = None
    as_json = False
    if "--json" in args:
        args.remove("--json")
        as_json = True
    if "--backup-root" in args:
        i = args.index("--backup-root")
        if i + 1 < len(args):
            backup_root = args[i + 1]
            del args[i:i + 2]
    if not args:
        print(__doc__)
        return 2

    out = [check_one(p, backup_root) for p in args]
    bad = [o for o in out if not o["ok"]]

    if as_json:
        print(json.dumps({"ok": not bad, "targets": out}, ensure_ascii=False, indent=2))
    else:
        for o in out:
            print("目标: %s" % o["path"])
            for r in o["checks"]:
                print("  [%s] %-18s %s" % ("OK" if r["ok"] else "RED", r["check"], r["note"]))
        print("%d 个目标 ｜ 绿 %d ｜ 红 %d ｜ rc=%d"
              % (len(out), len(out) - len(bad), len(bad), 1 if bad else 0))
        if bad:
            print("有红项：不许上手。红项原样报团长，不绕过、不改判据。")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
