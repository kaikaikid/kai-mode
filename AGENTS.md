# kai-mode

框架仓，独立于任何项目仓；也是全项目的中央入口与项目索引。

## 定位

只放跨项目通用件。项目专属内容留在项目仓，本仓只放指针。
项目地图唯一家：`docs/projects-index.md`（机器读：`python scripts/list-projects.py`）。

## 入口

- 治理总纲：`docs/governance/README.md`；四份正文：`charter.md`、`manual.md`、`index-tooling.md`、`route.md`。
- 注册视图：`docs/governance/registry/`（生成物，禁手改）；技能清单正本：`registry.json`。
- 方法指针：`docs/method-pointers.md`；技能与 frontmatter 契约：`docs/skill-layout.md`。
- 详细规则只在正本，本文件只留指针。

## 命令

```bash
python scripts/doctor.py
python scripts/plugin-check.py
python scripts/check-instance.py --repo <项目仓>
python scripts/new-skill.py <n> --summary "..."
python scripts/source-check.py
python scripts/handoff-board.py list
python scripts/gen-governance-registry.py
python scripts/render_page_spec.py --spec <规格.json> --check
python scripts/install-hooks.py
python skills/harness-audit/scripts/scan_instructions.py --root .
python skills/long-running-setup/scripts/scan_long_running.py --root .
```

Windows：解释器只用系统默认（`KAI_PYTHON` 或 PATH），禁止宿主私有 runtime（见红线）。

## 边界

- 一条规则一个家；其余位置只留指针。
- 路径一律仓根相对；禁止机器绝对路径。
- 技能只用上游原版（按名索引，见方法指针）；本仓原创方法才进 `skills/`。

## 验证

- 改动前后各跑一次 `python scripts/doctor.py`（含 `--with-tests` 长跑时拆 `--tests repo` / `--tests skills`）。
- 发版前看：plugin-check、doctor、magpie-sync check、pytest。
- 钩子：已装钩子与 `scripts/hooks/` 一致（doctor `git-hooks`）。

## 红线（只有这些硬停；其余为默认）

| 红线 | 含义 |
|---|---|
| 花钱 | 付费执行器、云资源、第三方服务 |
| 对外发布 | 部署、发版、公开投稿、发邮件 |
| 不可逆 | 历史重写、force-push、数据迁移、破坏性 schema、权限/安全边界变更 |
| 跑宿主私有 runtime | 门禁/脚本/钩子用宿主捆绑解释器；只用系统默认环境 |
| 删除未提交内容 | 他人未提交文件、worktree、日志 |
| 提交/推送开发数据 | 运行时会话、日志、DB、缓存、验证报告、agent 数据、`handoff/` 记录 |

触红线：只停当前票，记原因，问人。不得自己改批准规则先行。

---

### 细节正本（指针）

- 五条写作硬规则与写作脚本：`docs/governance/manual.md`（§4）、`scripts/new-skill.py`、`handoff/README.md`。
- 人力分工表（子代理 effort）：`skills/fleet/SKILL.md`；输出契约：`roles/output-contract.md`。
- 单入口 fence（鲨鱼妹路由）：`docs/adr/0053-role-architecture-v7.md`。
- 规则归位表（每种规则的家）：`docs/governance/charter.md`。
- 开票归属（gh 必须带 `--repo`）：`docs/agents/issue-tracker.md`、`docs/adr/`（ADR-0052）。
- Triage 标签：`docs/agents/triage-labels.md`；领域文档：`docs/agents/domain.md`。
- 钩子下游同步：`README.md`「提交后自动同步下游」。
