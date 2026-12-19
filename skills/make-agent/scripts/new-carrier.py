#!/usr/bin/env python3
"""造一个 agent 载体的骨架：骨（SKILL.md + worker.md）＋手（check-skill.py）。

用法：
    python scripts/new-carrier.py <目标目录> --name <kebab-case> --job "<一句话>" [--alias "<中文名>"]

造剧本（第四种形态，不进 registry、不计数）：
    python scripts/new-carrier.py skills/gold/playbooks/<name>.md --playbook \
        [--from <来源壳或任务类型>] [--job "<一句话立场>"] [--trigger "<触发词>"] \
        [--primary-domain <domain，默认 general>]

生成后立刻跑自检；红则删掉重来，不要改校验脚本迁就骨架。
剧本模式生成 `skills/gold/playbooks/<name>.md`（frontmatter 只写 name／primary_domain／trigger，
正文三段）；把新剧本登记进 gold 路由表索引后，doctor 的 route-integrity 才对它绿。
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]  # skills/make-agent/scripts → 仓根
NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")
DOMAIN_RE = re.compile(r"^[a-z][a-z0-9_-]*$")

SKILL = """---
name: {name}
status: draft
approved_by: human:pending
approved: {today}
sources: []
description: >
  {job}
  触发：「TODO 填触发词」。
  不做：TODO 填不做什么。
version: 0.1.0
updated: {today}
metadata:
  alias: {alias}
---

# {name} —— {alias}

> 一句话：{job}

## 角色定位

- 是：TODO
- 不是：TODO 写清不做什么，这条写不出就回去问 job

## 硬规则（≤7 条，每条要可判真假）

| # | 规则 | 怎么判 |
|---|---|---|
| 1 | TODO | TODO 写机器或人能一眼判真假的判据 |

## 怎么走

1. **TODO 第一步** —— **终点**：TODO 可观察的终点。
2. **TODO 第二步** —— **终点**：TODO。

## 路由

细则下沉到 `references/`，按需新建叶子；正文只给路径，不内联。

| 场景 | 打开 |
|---|---|
| TODO 填第一条路由 | TODO 新建 `references/*.md` 再回填 |

## 派子 agent

启动子 agent，kickoff 第一行固定为：

```text
Read <本技能目录>/worker.md before anything else.
```

## 交差格式（固定三行）

1. **做了什么**：路径 ＋ 文件数 ＋ 行数。
2. **证据**：校验脚本的真实输出（逐项 ＋ rc）。转述不算证据。
3. **还欠什么**：没验证的假设、要人拍板的分歧。

## 验证

```text
python scripts/check-skill.py <本技能目录>
```
"""


def fail(msg):
    print(f"[红] {msg}")
    return 1


PLAYBOOK = """---
name: {name}
primary_domain: {domain}
trigger: {trigger}
---

# {name}

一句话立场：{stance}

## 步骤

1. **对齐**：先按 `skills/principles/SKILL.md` 对齐判据，把这件事的目标与验收写清；判据只引用正本，不在此复述。
2. **执行**：TODO 逐条写清每一步——按路径读对应技能正文（路径写法见 gold 出口②），并写明这一步的产出物。
3. **收口**：TODO 写清完成判据与停机条件；碰到红线先问，不自行放行。

## 回报格式

- 做了什么：<任务> 的结果位置与关键产物。
- 证据：验证命令与原始读数（不写「全绿」了事）。
- 未决：没验证的、要拍板的，逐条列出。
"""


def make_playbook(a):
    """--playbook 模式：只生成一份剧本 md，不碰 registry、不进技能数。"""
    import json as _json

    target = Path(a.target) if a.target else None
    name = a.name or (target.stem if target and target.suffix == ".md" else "")
    if not name:
        return fail("--playbook 模式需要 --name，或把目标给成 <name>.md 文件路径")
    if not NAME_RE.match(name):
        return fail(f"name 必须是 kebab-case：{name}")
    if not DOMAIN_RE.match(a.primary_domain):
        return fail(f"primary_domain 必须是小写标签：{a.primary_domain}")
    if target is None:
        dest = REPO_ROOT / "skills" / "gold" / "playbooks" / f"{name}.md"
    elif target.suffix == ".md":
        dest = target
    elif target.suffix == "":
        dest = target / f"{name}.md"
    else:
        return fail(f"--playbook 目标须为 .md 文件或目录：{target}")
    if not dest.is_absolute():
        dest = (Path.cwd() / dest).resolve()
    if dest.exists():
        return fail(f"目标文件已存在，拒绝覆盖：{dest}")
    stance = a.job or (f"处理「{a.source}」这类任务的固定流程。" if a.source else "TODO 一句话说清这类任务的立场是什么。")
    trigger = a.trigger or a.job or a.source or name
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = PLAYBOOK.format(
        name=name, domain=a.primary_domain,
        trigger=_json.dumps(trigger, ensure_ascii=False), stance=stance)
    dest.write_text(text, encoding="utf-8")
    print(f"已生成剧本 {dest}（{len(text.splitlines())} 行）")
    print("       frontmatter 只写 name／primary_domain／trigger；不进 registry、不计数。")
    print("       登记进 gold 路由表索引后跑 doctor，route-integrity 对它绿才算完工。")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", nargs="?", default="")
    ap.add_argument("--name", required=False, default="")
    ap.add_argument("--job", required=False, default="")
    ap.add_argument("--alias", default="")
    ap.add_argument("--playbook", action="store_true", help="生成 gold playbook 剧本而非 agent 载体骨架")
    ap.add_argument("--primary-domain", default="general")
    ap.add_argument("--trigger", default="")
    ap.add_argument("--from", dest="source", default="", help="来源壳或任务类型（剧本模式）")
    a = ap.parse_args()

    if a.playbook:
        return make_playbook(a)
    if not a.target:
        return fail("agent 模式需要 <目标目录>")
    if not a.name:
        return fail("agent 模式需要 --name <kebab-case>")
    if not a.job:
        return fail("agent 模式需要 --job \"<一句话>\"")

    if not NAME_RE.match(a.name):
        return fail(f"name 必须是 kebab-case：{a.name}")
    dest = Path(a.target).resolve()
    if dest.exists() and any(dest.iterdir()):
        return fail(f"目标目录非空，拒绝覆盖：{dest}")

    hand = HERE / "check-skill.py"
    contract = HERE.parent / "worker.md"
    if not hand.exists():
        return fail("本技能缺 scripts/check-skill.py，先补齐手再做生成器")
    if not contract.exists():
        return fail(f"本技能缺 worker.md，子 agent 契约不可缺：{contract}")

    dest.mkdir(parents=True, exist_ok=True)
    (dest / "references").mkdir(exist_ok=True)
    (dest / "scripts").mkdir(exist_ok=True)

    import datetime
    today = datetime.date.today().isoformat()
    (dest / "SKILL.md").write_text(
        SKILL.format(name=a.name, job=a.job, alias=a.alias or a.name, today=today),
        encoding="utf-8",
    )
    shutil.copy2(contract, dest / "worker.md")
    shutil.copy2(hand, dest / "scripts" / "check-skill.py")

    print(f"已生成 {dest}")
    for p in sorted(dest.rglob("*")):
        if p.is_file():
            print(f"  {p.relative_to(dest)}  {len(p.read_text(encoding='utf-8').splitlines())} 行")

    subprocess.run([sys.executable, str(dest / "scripts" / "check-skill.py"), str(dest)])
    print()
    print("[基线] 骨架是 draft，上面的红项来自未填的 TODO，属预期读数。")
    print("       把 job、触发词、硬规则填实，红项清零才算完工；红着交不算交付。")
    return 0


if __name__ == "__main__":
    sys.exit(main())

