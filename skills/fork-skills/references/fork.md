# fork 子命令：收编上游 skill

适用：团长明确决定把某个上游 skill 收编成 kai-mode 自有件。

## 步骤

1. 确认上游 repo/path、当前 commit 与 SKILL.md 的 sha256；没有就不动手，写清缺件。
2. `skills/<原名>/` 落正文；目录名＝frontmatter name，沿用原名不加前缀。
3. 微调只做用户明说的几处；每处进所收编技能的源记录差异表（位于该技能 references 下的 source.md），不复写全文。
4. 所收编技能的源记录四件：上游 repo+路径、基线 commit/hash、差异表、对账命令。
5. 登记四处：`registry.json`、`manifests/capability-registry.json`、`docs/method-pointers.md` 第五节、`docs/governance/registry/skills.json` 由 `scripts/gen-governance-registry.py` 重生成；plugin 锁用 `scripts/plugin-check.py --bump`。
6. 撤中央库同名上游件并注册本仓版（2026-12-18 改口径）：记录前读数 → `magpie.exe library skill rm <name>` 撤上游原版 → 记录后读数 → `magpie-sync.py apply` 按 `install:auto` 注册本仓版（中央库只许本仓版）。不手改 library.json。
7. 门禁：`doctor`、`check-registry`、`plugin-check`、`gen-governance-registry`、本技能 `check-skill.py`。

## 正例

`grilling`：上游 mattpocock/skills（skills/productivity/grilling），本仓 forks 后改名不加前缀，差异为宿主默认选项卡口径，中央库上游条目撤除。

## 反例

上游叫 `handoff`，本仓另起 `kai-handoff`：违反不加前缀，判红。
只拷正文不写所收编技能自己的 source.md：无上游记录，判红。
直接编辑 library.json 删条目：违反 magpie 流程，判红。
