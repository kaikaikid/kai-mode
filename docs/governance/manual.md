---
name: manual
status: active
approved_by: human:kaikaikid
approved: 2026-12-18
sources: []
description: 规范编写手册：治理文档的写法与流程正本。
version: 1.0.0
updated: 2026-12-18
---
# 规范编写手册

> 来源：白皮书 V1.0 第二章、第五章、第六章、第八章。
> 维护：各领域 owner。

## 第二章｜行业实践对照与 kai-mode 的取舍

## 2.1 Anthropic：按职责与加载时机选择载体

Anthropic 的 Claude Code 文档区分 [CLAUDE.md](http://CLAUDE.md)、Rules、Skills、Subagents、Hooks、Output Styles 与系统提示追加内容。它们的加载时机、上下文成本和控制能力不同。

kai-mode 应吸收：

- 根级常驻文件只放跨任务稳定、每次都需要的事实和约定。
- 目录级规则只对相关路径生效。
- Skills 用于可重复的程序性流程，而不是塞入全部常识。
- 子 Agent 用于隔离调查、并行分析或独立审查，主上下文只接收必要摘要。
- Hooks / 自动化用于确定性门禁，不能依赖模型“记得执行”。
- 通过上下文检查工具观察实际加载内容和 Token 成本。

不应照搬：Claude Code 的文件名、加载行为和优先级不能直接假定适用于 Codex、Gemini CLI、OpenBot 或 Magpie。

参考：

- [Anthropic：Steering Claude Code — CLAUDE.md, skills, hooks, rules, subagents](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more)
- [Anthropic：Claude Code Best Practices](https://www.anthropic.com/research/claude-code-best-practices)
- [Anthropic：How Claude Code works](https://code.claude.com/docs/en/how-claude-code-works)

## 2.2 OpenAI：[AGENTS.md](http://AGENTS.md)、Skills、MCP 各司其职

OpenAI Codex 的定制体系将项目指令、记忆、Skills、MCP 和子 Agent 视为互补机制。[AGENTS.md](http://AGENTS.md) 用于持久项目约定、命令、验证步骤和评审要求；更深层目录可以有更具体的指令。

kai-mode 应吸收：

- [AGENTS.md](http://AGENTS.md) 只保存 Agent 每次处理该范围任务都需要的内容。
- 项目根 [AGENTS.md](http://AGENTS.md) 负责介绍项目、指出重要路径、命令、约束和验证入口。
- 深层 [AGENTS.md](http://AGENTS.md) 只在子目录确有局部差异时使用。
- Skill 封装重复工作流，不代替项目事实。
- MCP 负责连接外部数据和动作，不作为规范正文仓库。
- 项目指令应与实际仓库结构、命令和测试一致。

参考：

- [OpenAI：Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md)
- [OpenAI：Codex customization](https://developers.openai.com/codex/customization)
- [OpenAI：Skills](https://developers.openai.com/codex/skills)

## 2.3 Google：层级上下文与加载可观察性

Gemini CLI 使用 [GEMINI.md](http://GEMINI.md) 组织全局、工作区 / 项目和更细粒度的上下文；支持导入其他文件，并可通过 /memory show 检查最终加载内容。

kai-mode 应吸收：

- 全局、项目、子目录按作用范围分层。
- 更具体的上下文可以补充或覆盖一般约定，但不能取消更高层安全底线。
- 提供“实际加载了什么”的检查方式，而不是只看文件是否存在。
- 导入和引用要可追踪，避免隐式重复注入。
- 子目录规范应随任务触达而加载，避免无关模块污染上下文。

注意：Gemini CLI 的层级合并语义属于它自己的实现。kai-mode 需要为每种 Harness 编写适配规则，不能把其拼接顺序直接当作通用标准。

参考：

- [Google Gemini CLI：GEMINI.md context files](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/gemini-md.md)
- [Google Gemini CLI：Memory management](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/tutorials/memory-management.md)

## 2.4 Matt Pocock：Home Repo 作为中央工作仓库

Home Repo 的核心不是把所有项目合并，而是把跨项目共享资产集中维护。

集中在 Home Repo：

- 共享 [AGENTS.md](http://AGENTS.md) / 导航入口。
- 跨项目 Skills。
- 通用工具。
- 共享编码标准、术语表和系统级决策。
- 指向其他仓库的路径与远端指针。

留在项目仓库：

- 项目代码。
- 项目自己的 [AGENTS.md](http://AGENTS.md)。
- 构建、测试和部署命令。
- 项目架构、业务规则和项目专属文档。

工作方式：

- 从 Home Repo 启动跨项目 Agent 会话。
- [AGENTS.md](http://AGENTS.md) 通过指针指向其他仓库。
- Agent 需要时打开本地仓库，缺失时才按批准方式克隆。
- 多项目并行工作可使用 Git Worktree。
- 仓库数量增长后，按业务领域拆分 repo index，实行渐进式披露。
- 搬迁共享文件前先盘点、分类、比对、批准计划；不要直接批量移动。

kai-mode 的适配：

- kai-mode 就是 Home Repo，不另造 Kai-Home。
- kai-mode 是共享规范、通用 Skills、共享知识与项目索引的唯一权威源。
- 收编与指针并存：已按 ADR-0068 收编的上游技能在本仓落正文并以本仓为权威源，上游只留 `skills/<名字>/references/source.md` 来源记录；未收编的内容继续按名调用、用短指针导航。
- 项目代码和项目专属事实继续留在各项目仓库。
- 项目仓库不需要把共享规范复制一份，只保留入口和项目特有内容。
- 中央仓库中的文件不会自动注入其他仓库；由 Magpie / Harness 显式分发，并验证实际加载结果。

参考：

- [Matt Pocock：The Home Repo Pattern](https://www.aihero.dev/the-home-repo-pattern)
- [Matt Pocock：Home Repo — AI Coding Dictionary](https://www.aihero.dev/ai-coding-dictionary/home-repo)

## 2.5 Lauren Tan（@poteto）：文本债务与失败驱动

土豆姐的公开提示词强调：从零开始，先直接工作并观察失败；重复出现的问题才沉淀为 Skill；更好的办法是通过 Lint 或代码结构让错误变得不可能。

她的后续问题诊断还强调：

- 重复低级错误应从聊天提醒迁移到确定性环境约束。
- 当 [AGENTS.md](http://AGENTS.md)、Rules、Skills 文档不断增长且影响表现时，应整体审计 Agent 可见文本。
- 删除无价值文字；把可以成为类型、Lint、测试的要求下沉到确定性代码。
- 用实际证据验证修复，而不是只接受 Agent 的“已完成”声明。

kai-mode 将其制度化为“文本债务治理”：

1. 先确认错误是否真实、重复、可复现。
2. 找根因，不直接追加提示词。
3. 优先修结构和自动检查。
4. 只有流程性知识才沉淀 Skill。
5. 只有稳定、跨任务、必须常驻的规则才进入 [AGENTS.md](http://AGENTS.md)。
6. 定期做文本审计、消融测试和回归验证。

pstack 插件（[cursor/plugins](https://github.com/cursor/plugins/tree/main/pstack)，MIT，2026-12-18 核，ref `21fd23b`）是同一作者的更大方法库：22 个 playbook、24 条工程原则。kai-mode 只借通用方法：调查只读、修复追运行时证据、假设树、预注册评测、先解释数字、把重复纠正转成门禁或测试、验证功能图、性能与取证剧本、安全暂停、决策留痕。宿主专属件（setup-pstack、benny、make-bot-ui、poteto-agent 定义等）不吞；默认多模型赛马、重复盲测流水线和跨模型裁判不纳入，重验证只在团长点名或大改时触发，默认轻量。角色域按五个角色域各取所需，核心仓不写宿主专名，宿主差异只走 `adapters/`。

来源说明：[poteto.fyi](http://poteto.fyi) 是对 Lauren 原始公开帖子和提示词的整理 / 翻译页面，不是正式行业标准。引用时保留其来源性质，不将其包装成规范组织发布的标准。

参考：

- [Lauren Tan：Start with nothing and let rules grow out of failures](https://poteto.fyi/en/prompts/start-with-nothing-and-let-rules-grow-out-of-failures/)
- [poteto.fyi：Fix an agent failure](https://poteto.fyi/en/fix/)
- [cursor/plugins：pstack](https://github.com/cursor/plugins/tree/main/pstack)（MIT；2026-12-18 核，ref `21fd23b`）


---

## 第五章｜专业规范的制定方法论

## 5.1 通用制定流程

Step 1｜定义领域边界
说明解决的问题、适用对象、不适用情况，以及与其他规范的边界。

Step 2｜收集权威依据
优先查正式标准、官方文档和成熟框架文档；社区经验作为补充。记录来源、版本、发布日期和适用范围。

Step 3｜审计真实实践
检查 kai-mode 已有项目、真实代码、设计稿、失败记录和维护成本。不要只根据理论编写规范。

Step 4｜提炼稳定原则
把跨项目共通、长期有效、可验证的内容提炼为共享规范。具体工具和项目数值留给项目决策。

Step 5｜分离四种内容

- 原则：为什么这样做。
- 标准：必须达到什么。
- 方法：如何完成。
- 实现：当前项目用什么工具和配置。

Step 6｜分配载体
判断每项内容应该进入 Standards、[AGENTS.md](http://AGENTS.md)、Skill、Reference、代码检查还是 ADR。

收编外部技能时，本步必须同时留 `skills/<名字>/references/source.md` 四件：上游 repo 与路径、基线 commit/hash、差异表、对账命令；缺任一项不算完成收编。

Step 7｜建立验证
优先使用自动化检查；无法自动化的部分提供明确人工检查清单。

Step 8｜试运行与消融
在真实任务中验证收益，并删除无价值规则，检查是否限制了合理方案。

Step 9｜发布
记录版本、依据、范围、例外、验证结果和迁移要求。

## 5.2 UI / UX 设计规范制定方法

### 目标

建立跨项目可复用的设计方法和质量标准，而不是让所有产品拥有同一种视觉风格。

### 共享规范覆盖范围

视觉系统方法

- 颜色角色与语义命名。
- 字体层级与排版。
- 间距、尺寸、圆角、边框和阴影。
- 主题和状态令牌。
- 图标、插画和动效使用原则。

布局与信息结构

- 信息层级。
- 栅格、容器和对齐。
- 内容密度。
- 响应式行为。
- 页面结构与导航可发现性。

组件方法

- 组件职责和边界。
- Props / Slots / Events 契约。
- 变体和状态。
- 组合优于无边界的大组件。
- 组件复用与抽象门槛。

交互状态

- 默认、悬停、焦点、按下、禁用、加载、成功、错误、空状态。
- 键盘操作和快捷键。
- 反馈时机。
- 危险操作确认与撤销。
- 长任务进度和中断恢复。

可访问性

- 语义结构。
- 键盘可操作。
- 焦点可见。
- 色彩对比。
- 屏幕阅读器支持。
- 触控目标与缩放。

设计交付与验证

- 设计令牌。
- 组件状态表。
- 页面规格。
- 设计与代码一致性。
- 截图对比和视觉回归。

### 共享规范不应规定

- 所有项目使用同一品牌色。
- 所有项目使用相同字体。
- 所有项目使用同一组件库。
- 所有项目必须使用同一种布局。
- 所有项目采用同一种视觉风格。

### 项目级 UI 规范负责

- 品牌和视觉 DNA。
- 主题色与具体令牌值。
- 字体和图标库。
- 组件库及其变体。
- 页面布局和导航结构。
- 项目特定交互模式。
- 动效参数与视觉验收基准。

### UI 规范验证

- 令牌是否统一且无重复定义。
- 组件状态是否完整。
- 页面是否符合设计稿和项目视觉系统。
- 键盘操作与对比度是否满足目标。
- 不同视口和主题是否正常。
- 视觉回归是否发现非预期变化。

参考：

- [W3C Design Tokens Community Group](https://www.designtokens.org/)
- [DTCG Format Module 2025.10](https://www.designtokens.org/tr/2025.10/format/)
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/)
- [WAI-ARIA](https://www.w3.org/WAI/ARIA/)

## 5.3 代码与软件工程规范制定方法

### 共享规范覆盖范围

- 可读性、命名和复杂度。
- 模块边界与依赖方向。
- 类型安全与数据校验。
- 错误处理与日志。
- 配置和密钥管理。
- API 契约与兼容性。
- 测试策略与可验证性。
- 依赖管理和供应链安全。
- 代码审查与变更风险。
- 构建、发布、迁移和回滚。

### 共享规范不应规定

- 所有项目使用同一语言。
- 所有项目使用同一框架。
- 所有项目使用同一目录结构。
- 所有项目必须采用微服务或某种架构模式。
- 所有项目使用同一数据库或测试框架。

### 项目级代码规范负责

- 技术栈和版本。
- 目录结构和模块职责。
- 命名细则。
- 状态管理和数据流。
- API 与数据模型。
- 测试框架和命令。
- 构建、部署和回滚。
- 项目特有性能与兼容性要求。

### 代码规范验证

- 类型检查。
- Linter / Formatter。
- 单元、集成和端到端测试。
- 构建。
- 依赖和安全扫描。
- API 契约测试。
- 数据迁移验证。
- 关键性能基准。

参考：

- [Google Engineering Practices](https://google.github.io/eng-practices/)
- [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/)
- [OpenAPI Specification](https://spec.openapis.org/oas/latest.html)

## 5.4 其他专业领域

采用同一制定流程，按需建设：

| 领域 | 重点 |
| --- | --- |
| 软件架构 | 模块边界、依赖方向、扩展点、ADR |
| API | 契约、版本、错误模型、兼容性 |
| 数据库 | 数据模型、索引、事务、迁移、备份 |
| 测试 | 测试层级、边界条件、回归和验收 |
| 安全 | 身份、权限、秘密、输入、依赖和数据保护 |
| 文档 | 信息架构、术语、指针、版本与生命周期 |
| Agent | 指令、Skills、工具权限、上下文、交接和评估 |


---

## 第六章｜项目规范设计方法论

## 6.1 项目规范的定位

项目规范不是中央规范副本，而是项目对共享标准的采用配置和专属决策。

项目规范回答：

1. 项目是什么，不是什么？
2. 当前真实技术栈和运行方式是什么？
3. 采用哪些共享规范？
4. 哪些共享默认值被项目调整？
5. 项目自己的架构、设计和业务约束是什么？
6. 如何验证项目质量？

## 6.2 项目规范制定流程

Step 1｜只读审计现状
先查看仓库、目录、代码、依赖、配置、测试、文档和 Git 历史。不得只根据旧文档或口头描述推断当前事实。

Step 2｜建立项目事实清单
区分已核实事实、当前决策、历史遗留、未知 / 待确认和计划中的目标状态。不得把计划当成已实现。

Step 3｜明确项目边界
写清项目目标、非目标、外部依赖、接口、运行环境、数据边界和权限边界。

Step 4｜建立项目决策
技术栈、架构、设计系统、数据存储、部署方式等重大选择记录为 ADR（架构决策记录），包含背景、决策、备选方案、后果和复审条件。

Step 5｜映射共享规范
逐项标记：

- adopted：采用。
- tailored：采用但有项目化配置。
- exception：明确例外。
- not-applicable：不适用。
- pending：待确认。

Step 6｜编写项目专属规范
只写共享规范无法确定的项目内容。不要重复上游规则。

Step 7｜建立验证入口
项目根规范必须指出真实可运行的命令、检查和验收方式。命令必须在仓库中核实，不能凭空编造。

Step 8｜真实任务试运行
选取一个真实开发任务，观察 AI 是否能找到正确文件、理解边界、完成实现和验证。

Step 9｜清理与发布
删除重复、过时和未使用内容；记录版本与变更理由。

## 6.3 项目规范推荐结构

```txt
project/
├── AGENTS.md                 # 短入口：项目事实、导航、命令、验证
├── docs/
│   ├── README.md             # 文档地图
│   ├── architecture/         # 架构说明与 ADR
│   ├── design/               # 项目设计系统
│   ├── engineering/          # 项目工程约定
│   ├── api/                  # 接口契约（需要时）
│   └── quality/              # 测试与验收
└── src/
```

不要求所有项目创建全部目录。小项目保持简单，复杂后再拆分。

## 6.4 项目 [AGENTS.md](http://AGENTS.md) 必须回答

1. 这是哪个项目，目标是什么？
2. 核心目录在哪里？
3. 哪些文件是重要入口？
4. 项目使用什么技术和版本？
5. 如何安装、运行、测试、构建？
6. 当前任务需要先读哪些文档？
7. 哪些操作有风险或需要批准？
8. 完成后必须提供哪些验证证据？

详细架构、设计和业务规则通过指针读取，不塞进根文件。


---

## 第八章｜文本债务治理与规范消融

## 8.1 什么是文本债务

Agent 可见文本存在以下情况，就形成文本债务：

- 重复规则。
- 过时规则。
- 互相矛盾的指令。
- 超出适用范围的内容。
- 过度细化的流程约束。
- 已能由工具确定性检查的文字要求。
- 不再使用的 Skill。
- 过长且没有清晰导航的文档。
- 项目事实被复制到中央库，或中央规则被复制到项目库。
- Agent 无法区分事实、建议和强制要求。

## 8.2 文本债务审计流程

1. 盘点所有 Agent 可见文本：[AGENTS.md](http://AGENTS.md)、[CLAUDE.md](http://CLAUDE.md)、[GEMINI.md](http://GEMINI.md)、Rules、Skills、系统提示、项目说明、模板和自动注入内容。
2. 为每份文件记录来源、范围、加载时机、Token / 字数成本、引用者和维护责任。
3. 将内容分类：保留、合并、下沉到代码、转为 Skill、转为 Reference、删除。
4. 检查重复与矛盾。
5. 检查真实加载结果。
6. 执行代表性任务对照测试。
7. 发布变更并记录收益与风险。

## 8.3 规则下沉阶梯

遇到反复失败时，优先考虑：

1. 数据结构或架构能否让错误无法发生？
2. 类型系统能否在开发阶段阻止错误？
3. Schema / Lint 能否自动检测？
4. 测试能否覆盖？
5. Hook / CI 能否在关键时点拦截？
6. Skill 能否稳定引导重复流程？
7. 是否确实需要常驻文字规则？

越靠前通常越确定，但也要评估实现成本。不要为了消灭一个低频小问题，建立复杂的自动化系统。

## 8.4 规范消融测试

新增或修改规则后，使用相同任务集比较：

- 无该规则。
- 有该规则。
- 使用精简版本。
- 使用自动化门禁替代文字版本（若可行）。

观察：

- 正确率与任务完成率。
- 违规次数。
- 回归缺陷。
- 任务耗时。
- 上下文 Token 消耗。
- 过度拒绝和不必要确认。
- 方案多样性与解决新问题的能力。

如果规则没有可测量收益，或造成明显副作用，应修改或删除。

## 8.5 文本审计触发条件

- [AGENTS.md](http://AGENTS.md) / Skills 持续增长。
- 同一错误被多次提醒。
- 项目开始出现互相矛盾的提示词。
- Harness 升级后加载行为变化。
- 规则导致 AI 过度保守或频繁拒绝。
- 项目技术栈或架构发生重大变化。
- 定期审计周期到期。

