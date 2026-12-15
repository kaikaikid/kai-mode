#!/usr/bin/env python3
"""造一个 agent 载体的骨架：骨（SKILL.md + worker.md）＋手（check-skill.py）。

用法：
    python scripts/new-carrier.py <目标目录> --name <kebab-case> --job "<一句话>" [--alias "<中文名>"]

生成后立刻跑自检；红则删掉重来，不要改校验脚本迁就骨架。
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--name", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--alias", default="")
    a = ap.parse_args()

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

