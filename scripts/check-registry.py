#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""能力登记册门禁：ADR-0059 T2 六项校验，全通过 rc=0，任一失败 rc=1。

用法：python scripts/check-registry.py
只读：不改任何文件。Python3 标准库，Windows 可跑。

六项：①path 真实存在 ②id 唯一 ③owns 全册无重复 ④domain/layer 取值合法
      ⑤load 取值合法 ⑥实体与登记双向无遗漏
"""
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "manifests" / "capability-registry.json"

DOMAINS = (None, "planning", "coding", "design", "ops", "governance", "general")
LOADS = ("resident", "on-demand", "reference")
LAYERS = ("core", "app")
FIELDS = ("id", "kind", "path", "job", "domain", "layer", "scene", "load", "owns", "not_owns")


def entities():
    """实体清单：(kind, 相对仓根 path)。与入册范围一一对应。

    R5 起应用层 12 件住 apps/skills/（layer=app），与本体 skills/ 同口径入册：
    SKILL.md 与 references/*.md 同样双向无遗漏；apps/skills/.retired/ 同理。
    """
    out = []
    for skills in (ROOT / "skills", ROOT / "apps" / "skills"):
        if not skills.is_dir():
            continue
        for p in sorted(skills.glob("*/SKILL.md")):
            out.append(("skill", p))
        retired = skills / ".retired"
        if retired.is_dir():
            for p in sorted(retired.rglob("SKILL.md")):
                out.append(("skill", p))
        for p in sorted(skills.glob("*/references/*.md")):
            out.append(("playbook", p))
        if retired.is_dir():
            for p in sorted(retired.rglob("references/*.md")):
                out.append(("playbook", p))
    for p in sorted((ROOT / "core" / "commands").glob("*.md")):
        out.append(("command", p))
    retired_cmds = ROOT / "core" / "commands" / ".retired"
    if retired_cmds.is_dir():
        for p in sorted(retired_cmds.glob("*.md")):
            out.append(("command", p))
    for p in sorted((ROOT / "scripts").glob("*.py")):
        out.append(("script", p))
    return out


def rel(p):
    return p.resolve().relative_to(ROOT).as_posix()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    try:
        doc = json.loads(REG.read_text(encoding="utf-8"))
        caps = doc["capabilities"]
        assert isinstance(caps, list) and caps
    except Exception as e:
        print("FAIL 读 registry: %s -> %s" % (REG, e))
        print("SUMMARY FAIL 0/6")
        return 1

    fails = 0

    # ① path 真实存在
    bad = []
    for c in caps:
        p = c.get("path") or ""
        if not p or not (ROOT / p).is_file():
            bad.append("%s -> %s" % (c.get("id", "?"), p or "(空)"))
    ok = len(caps) - len(bad)
    if bad:
        fails += 1
        print("FAIL ① path 存在 %d/%d" % (ok, len(caps)))
        for b in bad:
            print("     - 不存在：%s" % b)
    else:
        print("PASS ① path 存在 %d/%d" % (ok, len(caps)))

    # ② id 唯一
    seen, dup = {}, []
    for c in caps:
        i = c.get("id")
        if i in seen:
            dup.append(i)
        seen[i] = 1
    if dup:
        fails += 1
        print("FAIL ② id 唯一 %d/%d" % (len(seen), len(caps)))
        for d in sorted(set(dup)):
            print("     - 重复 id：%s" % d)
    else:
        print("PASS ② id 唯一 %d/%d" % (len(seen), len(caps)))

    # ③ owns 全册无重复
    own, clash = {}, []
    for c in caps:
        for o in c.get("owns") or []:
            if o in own:
                clash.append("%s <- %s / %s" % (o, own[o], c.get("id")))
            else:
                own[o] = c.get("id")
    if clash:
        fails += 1
        print("FAIL ③ owns 无重复 %d/%d" % (len(own), len(own) + len(clash)))
        for x in clash:
            print("     - 重复语义：%s" % x)
    else:
        print("PASS ③ owns 无重复 %d/%d" % (len(own), len(own)))

    # ④ domain/layer 取值合法（layer：本体 core／应用层 app，R5 起双值）
    bad = ["%s -> domain=%r" % (c.get("id"), c.get("domain"))
           for c in caps if c.get("domain") not in DOMAINS]
    bad += ["%s -> layer=%r" % (c.get("id"), c.get("layer"))
            for c in caps if c.get("layer") not in LAYERS]
    ok = len(caps) - len(bad)
    if bad:
        fails += 1
        print("FAIL ④ domain/layer 合法 %d/%d" % (ok, len(caps)))
        for b in bad:
            print("     - 非法取值：%s" % b)
    else:
        print("PASS ④ domain/layer 合法 %d/%d" % (ok, len(caps)))

    # ⑤ load 取值合法
    bad = ["%s -> %r" % (c.get("id"), c.get("load"))
           for c in caps if c.get("load") not in LOADS]
    ok = len(caps) - len(bad)
    if bad:
        fails += 1
        print("FAIL ⑤ load 合法 %d/%d" % (ok, len(caps)))
        for b in bad:
            print("     - 非法取值：%s" % b)
    else:
        print("PASS ⑤ load 合法 %d/%d" % (ok, len(caps)))

    # ⑥ 实体与登记双向无遗漏
    ents = [(k, rel(p)) for k, p in entities()]
    ent_set = set(ents)
    reg_set = set()
    for c in caps:
        k, p = c.get("kind"), c.get("path")
        if k in ("skill", "playbook", "command", "script"):
            reg_set.add((k, p))
    miss = sorted(ent_set - reg_set)      # 实体有、登记无
    extra = sorted(reg_set - ent_set)     # 登记有、实体无
    cnt = {}
    for k, _ in ents:
        cnt[k] = cnt.get(k, 0) + 1
    detail = "、".join("%s %d" % (k, cnt.get(k, 0))
                       for k in ("skill", "playbook", "command", "script"))
    if miss or extra:
        fails += 1
        print("FAIL ⑥ 双向无遗漏（%s）" % detail)
        for k, p in miss:
            print("     - 实体未入册：%s %s" % (k, p))
        for k, p in extra:
            print("     - 登记无实体：%s %s" % (k, p))
    else:
        print("PASS ⑥ 双向无遗漏（%s）" % detail)

    total = 6
    if fails:
        print("SUMMARY FAIL %d/%d 未通过项 %d" % (total - fails, total, fails))
        return 1
    print("SUMMARY PASS %d/%d 全部通过" % (total, total))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(2)
