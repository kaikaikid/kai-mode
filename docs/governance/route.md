---
name: route
status: active
approved_by: human:kaikaikid
approved: 2026-12-18
sources: []
description: 落地结构与路线：已冻结阶段与收口顺序正本。
version: 1.0.0
updated: 2026-12-18
---
# 落地结构与路线

> 来源：白皮书 V1.0 第十章的目录部分、第十二章、附录 A-D、最终治理定义。
> 维护：kai-mode 规范维护。v1.1 增量 G2 相关节并入。
> 路线图以第十二章 Phase 1–5 为准；Archify 章的阶段一–五只管索引/校验/可视化/诊断/追踪，不管治理落地节奏，详见 index-tooling.md 附篇 A。

## 第十二章｜实施路线

## Phase 1：治理底座

1. 确认 L0–L3 层级与规则性质。
2. 确认适用范围和冲突处理。
3. 建立规范元信息与生命周期。
4. 确认 Standards / Skills / Reference / Hindsight / Improvement 的职责。
5. 保持中央 [AGENTS.md](http://AGENTS.md) 精简。

交付：治理基础文件和规则模板。

## Phase 2：规范制定手册

1. UI / UX 规范制定方法。
2. 代码与软件工程规范制定方法。
3. 架构、API、数据和测试规范制定方法。
4. 项目规范设计方法。
5. 文本债务审计与消融方法。

交付：可复用的规范制定方法，不急于填满所有专业规范。

## Phase 3：首批共享规范

优先从真实需求开始：

1. UI / UX 设计。
2. 前端工程。
3. 软件架构。
4. 代码质量。
5. 测试与验证。

每份规范先在真实任务试运行，再正式发布。

## Phase 4：项目试点

选择一个正在开发的项目：

1. 只读审计现状。
2. 建立项目事实清单。
3. 映射共享规范。
4. 编写项目专属决策和规则。
5. 验证 Agent 加载。
6. 执行真实任务。
7. 做文本债务审计与消融。

## Phase 5：自动化与推广

逐步建设：

- 规则元信息校验。
- 引用有效性检查。
- 规范重复与冲突检查。
- [AGENTS.md](http://AGENTS.md) 加载审计。
- Lint / 类型 / Schema / 测试门禁。
- 共享规范升级影响分析。


---

## 附录 A｜规范制定模板

```markdown
---
id: 
title: 
level: L0 | L1 | L2 | L3
domain: 
status: proposed | draft | trial | active | deprecated | retired
version: 1.0.0
scope:
  - 
owner: 
references: []
verification: 
---

## 标题（示例占位）

## 1. 目标
解决什么问题。

## 2. 适用范围
适用与不适用的情况。

## 3. 依据
正式标准、官方文档、真实失败案例。

## 4. 规范要求
使用 MUST / MUST NOT / SHOULD / SHOULD NOT / MAY。

## 5. 方法
如何实现或执行；复杂流程引用 Skill。

## 6. 验证
如何证明符合要求。

## 7. 例外
允许的例外及批准方式。

## 8. 变更记录
版本、日期、变化和原因。
```


---

## 附录 B｜项目规范映射模板

| Rule / Standard ID | 状态 | 项目决策 / 调整 | 依据 | 验证方式 |
| --- | --- | --- | --- | --- |
| shared-rule-001 | adopted | 无 | — | lint |
| shared-rule-002 | tailored | 项目使用自有令牌 | ADR-001 | token check |
| shared-rule-003 | not-applicable | 项目没有移动端 | 项目范围 | — |
| shared-rule-004 | exception | 记录替代方案和风险 | ADR-002 | integration test |


---

## 附录 C｜文本债务审计表

| 文件 / 内容 | 加载范围 | 问题类型 | 建议动作 | 验证结果 |
| --- | --- | --- | --- | --- |
| root [AGENTS.md](http://AGENTS.md) | 常驻 | 内容过多 | 下沉 / 删除 / 指针 | A/B 对照 |
| skill X | 按需 | 重复流程 | 合并 | 任务回归 |
| project rule Y | 局部 | 已过时 | 删除 | 搜索引用 |
| prose rule Z | 常驻 | 可由 Lint 验证 | 下沉自动化 | CI |


---

## 附录 D｜参考资料与来源说明

官方 / 一手资料

- Anthropic Claude Code 文档与最佳实践：[https://code.claude.com/docs/](https://code.claude.com/docs/) 、[https://www.anthropic.com/research/claude-code-best-practices](https://www.anthropic.com/research/claude-code-best-practices)
- OpenAI Codex [AGENTS.md](http://AGENTS.md) 与定制文档：[https://developers.openai.com/codex/guides/agents-md](https://developers.openai.com/codex/guides/agents-md) 、[https://developers.openai.com/codex/customization](https://developers.openai.com/codex/customization)
- Google Gemini CLI 上下文文件：[https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md)
- W3C WCAG 2.2：[https://www.w3.org/TR/WCAG22/](https://www.w3.org/TR/WCAG22/)
- DTCG 2025.10：[https://www.designtokens.org/tr/2025.10/format/](https://www.designtokens.org/tr/2025.10/format/)
- OWASP ASVS：[https://owasp.org/www-project-application-security-verification-standard/](https://owasp.org/www-project-application-security-verification-standard/)

实践参考

- Matt Pocock, The Home Repo Pattern：[https://www.aihero.dev/the-home-repo-pattern](https://www.aihero.dev/the-home-repo-pattern)
- Lauren Tan (@poteto), Start with nothing：[https://poteto.fyi/en/prompts/start-with-nothing-and-let-rules-grow-out-of-failures/](https://poteto.fyi/en/prompts/start-with-nothing-and-let-rules-grow-out-of-failures/)
- [poteto.fyi](http://poteto.fyi), Fix an agent failure：[https://poteto.fyi/en/fix/](https://poteto.fyi/en/fix/)

来源使用原则： 官方文档用于确认产品实际机制；Matt 的文章用于参考 Home Repo 组织模式；Lauren 的公开帖子用于参考失败驱动和文本债务治理。它们的权威性质不同，不应混称为统一行业标准。


---

## 最终治理定义

kai-mode 规范治理体系是一套以中央 Home Repo 为共享资产源、以适用范围为加载依据、以项目决策为具体配置、以确定性验证为质量保障、以真实失败为改进来源的持续治理机制。

它不追求让所有项目采用相同的技术和设计，而是确保：

- 共同底线一致；
- 专业标准可复用；
- 项目决策有自主权；
- 任务上下文不过载；
- 规则冲突可识别；
- 重要要求可验证；
- 无效文本可删除；
- 有效经验可晋升；
- 所有变更可追溯、可复审、可撤回。

最终原则：少量稳定的常驻规则，按需加载的专业知识，项目自主的具体决策，机器可验证的质量门禁，以及从真实失败中持续生长的规范。


---

### G2 安全域

流程位：G2 共享规范域的安全域条目；正文正本见 [docs/governance/README.md](README.md)「G2 共享规范域（v1.1）」段，本文件只留指针、不复述。


