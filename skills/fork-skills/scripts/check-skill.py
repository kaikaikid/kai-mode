#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""校验一个 agent 载体目录是否达到交付标准。

用法:
    python scripts/check-skill.py <技能目录>

只查本仓体检不查的那几项：引用指向、叶子体积、表情符号、机器绝对路径、未替换占位、带手。
frontmatter 八字段、主文件行数、name 三处一致归仓级体检，本脚本不重复。
红了 rc=1。要加检查先问：能不能机器判；能判才加，加一条就补进下面的 CHECKS 说明。
"""
import os
import re
import sys

LIMIT_LEAF = 80
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")
REF = re.compile(r"`((?:references|scripts|templates)/[A-Za-z0-9._\-/]+\.[A-Za-z]+)`")
ABS = re.compile(r"^([A-Za-z]:[\\/]|\\\\)")
PLACEHOLDER = re.compile(r"<[^<>\n]{0,20}(占位|TODO|待填|xxx|XX)[^<>\n]{0,20}>")
# 骨架天然带 TODO，所以只把 .md 里的 TODO 判红；脚本里作正则/注释出现属正常。
TODO_MARK = re.compile(r"\bTODO\b|待填|FIXME")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check(root):
    res = []

    # 收编件按显式清单豁免：只认技能内 references/leaf-exempt.json 与
    # emoji-exempt.json 的逐路径登记；全局阈值不变，别的技能不受影响。
    leaf_exempt, emoji_exempt = set(), {}
    ref_dir = os.path.join(root, "references")
    for fn, target in (("leaf-exempt.json", leaf_exempt), ("emoji-exempt.json", emoji_exempt)):
        p = os.path.join(ref_dir, fn)
        if not os.path.isfile(p):
            continue
        try:
            import json
            with open(p, encoding="utf-8") as f:
                cfg = json.load(f)
            for item in cfg.get("items") or []:
                path = str(item.get("path") or "")
                if not path or not item.get("reason"):
                    continue
                full = os.path.join(root, *path.split("/"))
                if not os.path.isfile(full):
                    continue
                if target is leaf_exempt:
                    target.add(path)
                else:
                    target[(path, int(item.get("line", 0)))] = item["reason"]
        except (OSError, ValueError, TypeError):
            pass

    def add(name, ok, note=""):
        res.append((name, ok, note))

    main = os.path.join(root, "SKILL.md")
    if not os.path.isfile(main):
        add("SKILL.md 存在", False, "缺主文件")
        return res
    body = read(main)
    add("SKILL.md 存在", True, "%d 行" % len(body.splitlines()))

    missing = [r for r in sorted(set(REF.findall(body))) if not os.path.exists(os.path.join(root, *r.split("/")))]
    add("正文引用路径全部存在", not missing, "缺 " + ", ".join(missing) if missing else "全通")

    over = []
    for sub in ("references", "templates"):
        d = os.path.join(root, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".md"):
                n = len(read(os.path.join(d, fn)).splitlines())
                rel = "%s/%s" % (sub, fn)
                if n > LIMIT_LEAF and rel not in leaf_exempt:
                    over.append("%s/%s(%d)" % (sub, fn, n))
    add("叶子文件 ≤%d 行" % LIMIT_LEAF, not over, ", ".join(over) if over else "全通")

    emoji, absol, holder = [], [], []
    for dirpath, _, files in os.walk(root):
        for fn in files:
            if not fn.endswith((".md", ".py")):
                continue
            p = os.path.join(dirpath, fn)
            rel = os.path.relpath(p, root)
            for i, line in enumerate(read(p).splitlines(), 1):
                if EMOJI.search(line):
                    if (rel.replace("\\", "/"), i) not in emoji_exempt:
                        emoji.append("%s:%d" % (rel, i))
                if ABS.search(line.strip()):
                    absol.append("%s:%d" % (rel, i))
                if PLACEHOLDER.search(line) or (fn.endswith(".md") and TODO_MARK.search(line)):
                    holder.append("%s:%d" % (rel, i))
    add("无表情符号", not emoji, ", ".join(emoji[:3]) if emoji else "全清")
    add("无机器绝对路径", not absol, ", ".join(absol[:3]) if absol else "全清")
    add("无未替换占位", not holder, ", ".join(holder[:3]) if holder else "全清")

    has_script = os.path.isdir(os.path.join(root, "scripts")) and any(
        f.endswith(".py") for f in os.listdir(os.path.join(root, "scripts"))
    )
    add("带手（scripts/*.py）", has_script, "有" if has_script else "缺校验脚本")
    return res


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    res = check(root)
    bad = [r for r in res if not r[1]]
    print("技能目录: %s" % root)
    for name, ok, note in res:
        print("  [%s] %-20s %s" % ("OK" if ok else "RED", name, note))
    print("%d 项 ｜ 绿 %d ｜ 红 %d ｜ rc=%d" % (len(res), len(res) - len(bad), len(bad), 1 if bad else 0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
