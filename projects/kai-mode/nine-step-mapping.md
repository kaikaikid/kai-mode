# kai-mode 九步映射（G3 试点）

> 对应 `docs/governance/manual.md` §6.2「项目规范制定流程」Step 1–9。每步只记落点与证据，不复制正文。

| Step | 名称 | 本项目落点 | 证据 / 读数 |
|---|---|---|---|
| 1 | 只读审计现状 | `projects/kai-mode/project-profile.json`、`docs/governance/registry/*.json` | 仓库、技能、规则与关系均由 Registry 生成物汇总 |
| 2 | 建立项目事实清单 | 本文件「事实与未知」小节 | 已核实事实与待确认项分开列，不把计划当已实现 |
| 3 | 明确项目边界 | `project-profile.json`（repo／owner／agents／write_owners） | 写权限人 `human:kaikaikid`，写路径单线程 |
| 4 | 建立项目决策 | `docs/adr/`（0051、0058、0059、0062、0063、0064–0067） | `python scripts/gen-adr-index.py --check` |
| 5 | 映射共享规范 | `projects/kai-mode/adopted-standards.md` | 30 条规则逐条标 adopted／tailored／pending；计数见 `registry/projects.json` |
| 6 | 编写项目专属规范 | 仓根 `AGENTS.md`、`roles/`、`skills/` | 只写共享规范未覆盖的项目约定，不重复上游规则 |
| 7 | 建立验证入口 | `scripts/doctor.py`、`scripts/check-registry.py`、`scripts/check-goals.py`、`pytest scripts/tests` | doctor 66 项无 fail（2 skip）；check-registry 6/6；check-goals 7/7 |
| 8 | 真实任务试运行 | 2026-12-17 本轮 #60–#65（doctor 门禁、治理臂 P0、五域规则、项目试点、三视图、G1/G5 实物） | 每票有命令＋读数＋测试，见各票回执 |
| 9 | 清理与发布 | `main` 分支提交（不 push）；版本号与 CHANGELOG 待发布批 | `git status` 干净、`git rev-parse --short HEAD` 记录在回执 |

## 事实与未知

- 已核实：单仓正本 `D:/kaikaikid/tools/kai-mode`、`main` 单支、tag 发布；运行数据在 `D:/kaikaikid/data/kai-mode`；技能 47、插件 7、规则 30（含 security 4 条 draft 观察档）。
- 待确认：`docs/governance/goals.md` 的 G-07–G-15 尚未迁入目标表（本轮只在备注登记 G-04 落地）；LICENSE 选型待团长拍板。
- 计划中（未实现）：`docs/governance/README.md` 提到的 11 域扩张与 examples/verify 填充不在本轮范围。
