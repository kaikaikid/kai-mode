# kai-mode 采用的共享规范（G3 试点）

> 每条 adopted / tailored / exception / not-applicable / pending。
> 高风险动作（写、付款、外发）强制人工确认；不可逆动作批准前禁止执行。
> 状态计数由 `scripts/gen-governance-registry.py` 汇总进 `docs/governance/registry/projects.json`。

| 规范 | 状态 | 说明 |
|---|---|---|
| architecture-single-home-001 唯一代码正本单一仓 | adopted | doctor decoupling-gate + project-aliases |
| architecture-registry-002 架构元数据由 Registry 承载 | adopted | doctor governance-registry |
| architecture-host-neutral-003 内核宿主中立 | adopted | doctor host-neutral |
| code-quality-registry-001 注册表单一源 | adopted | doctor registry-file/registry-fields/plugin-manifest |
| code-quality-frontmatter-002 frontmatter 八字段 | adopted | doctor skill-frontmatter/frontmatter-yaml |
| code-quality-machine-path-003 禁机器绝对路径 | adopted | doctor machine-path |
| code-quality-generated-004 生成物禁手改 | adopted | doctor governance-registry + plugin-check |
| common-single-source-001 一语义一个家 | adopted | doctor canon-dup + summary-derived |
| common-generated-002 能用脚本管理的数据不手填 | adopted | doctor governance-registry + capability-registry |
| common-verifiable-003 每条强制规则可验证 | adopted | doctor governance-registry |
| data-api-schema-001 JSON 契约带 schema 版本 | adopted | scripts/check-registry.py + 人工清单 |
| data-api-boundary-002 数据层显式接口 | pending | 规则 trial，待补跨层盘点 |
| data-api-error-003 结构化错误 | pending | 规则 trial，待补失败分支用例 |
| ui-tokens-001 令牌唯一源 | adopted | doctor board-tokens-sync |
| design-ui-page-spec-002 页面规格 page-spec | adopted | scripts/render_page_spec.py --check |
| design-ui-no-bare-003 规格与页面禁裸值 | adopted | render_page_spec 校验 + doctor ui-dangling-tokens |
| design-ui-a11y-004 可访问性走令牌 | tailored | 规则 trial，对比度读数按令牌值 |
| design-ui-astryx-flow-005 工作台默认 astryx | adopted | astryx doctor --built 0 fail |
| design-ui-workbench-layout-006 工作台三栏布局 | adopted | 结构审查 + astryx doctor --built |
| documentation-adr-001 ADR 三门槛 | adopted | gen-adr-index.py --check + 人工三问 |
| frontend-single-file-001 前端产物单文件自包含 | adopted | 无外链检查 + astryx doctor --built |
| frontend-tokens-002 组件样式只用令牌 | adopted | doctor ui-dangling-tokens + ui-scale |
| frontend-keyboard-003 交互控件键盘可达 | tailored | 人工 Tab 走查 + 对比度读数 |
| testing-regression-001 每次改动跑相关 pytest | adopted | pytest scripts/tests + doctor skill-tests --with-tests |
| testing-negative-002 新门禁带正例与反例 | adopted | pytest 含 negative 用例 |
| testing-fresh-003 提交产物与源码一致 | adopted | test_console_build.py::test_committed_artifact_is_fresh |
| security-guardrail-001 护栏 | tailored | 沙箱/白名单/凭证隔离按本机落地，待验证证据 |
| security-scope-002 权限 | tailored | 透传与逐事实授权按调用点落地，待验证证据 |
| security-policy-003 策略 | tailored | 审批人=主人，可承诺边界见团队默认表 |
| security-enforce-004 执行点 | tailored | 调用前强制校验，待网关/钩子证据 |

## 项目档案与写权限人

档案见 `project-profile.json`：agent 清单 4 位在岗角色（reinhardt／kona／ellen_joe／koichi_araki）、写权限人 `human:kaikaikid`、写路径单线程。
