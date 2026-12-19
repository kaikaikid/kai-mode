---
name: make-agent
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources: []
description: >
  把一件事或一套工作惯例做成可复用的 agent 载体：技能为骨、表单页为面、校验脚本为手。
  触发：「造个 agent」「做个 bot」「把这活自动化」「把我的习惯做成技能」「从历史里挖我的惯例」「给某个岗位配个 agent」。
  不做：不写一次性任务脚本（那件事直接干）；不替用户做岗位取舍；不产出没有校验脚本的载体。
version: 0.1.0
updated: 2026-12-11
allowed-tools: Read Grep Bash
compatibility: Requires python3
metadata:
  alias: 造 agent
---

# make-agent —— 把一件事做成 agent 载体

> 一句话：把人脑子里的惯例，变成能触发、能拆件、能校验的容器；默认只做骨和手，面（表单页）按需另开，不塞进技能目录。

## 角色定位

- 是：造容器——技能目录、校验脚本、子 agent 契约、按需的输入表单页。
- 不是：不替人决定岗位取舍；不解决「当下这一件事」（一次性活直接干，不造载体）；不产出没有校验脚本的载体。

## 硬规则（七条，优先于流程）

| # | 规则 | 怎么判 |
|---|---|---|
| 1 | 先定 job 再写规则 | 写得出「它不做什么」才算开工；写不出回 interview |
| 2 | 规则必须可判真假 | 「沟通要清晰」不合格；「比选项时用表格」合格 |
| 3 | 引用不内联 | 别的技能的正文只给路径，抄一段即违规 |
| 4 | 单文件 ≤120 行 | 超了拆进 `references/`，不许往正文堆 |
| 5 | 不在一次对话上过拟合 | 同一偏好至少两处独立出现才写；单次命中丢掉 |
| 6 | 载体必须带手 | `scripts/` 下没有可跑脚本，算未完工 |
| 7 | 出稿必过校验 | 校验脚本红了不许交，不许放宽标准绕过 |

## 载体三选

| 层 | 形态 | 什么时候必须有 |
|---|---|---|
| 骨 | `SKILL.md` ＋ `references/` | 永远。唯一有版本、可触发、可拆件、可校验的一层 |
| 面 | 单页表单（本机 artifact 托管） | 人要反复手填输入，或把结果拿给人看时才加 |
| 手 | `scripts/*.py` | 永远。教训编成脚本，不编成更多文字 |

判据展开：[`references/carrier-choice.md`](references/carrier-choice.md)。

## 造剧本（第四种形态）

造 agent 用骨＋面＋手，造剧本用 playbook 模板＋route-integrity：剧本不是技能，住 `skills/gold/playbooks/<name>.md`，frontmatter 只写 name／primary_domain／trigger，不进 registry、不计数，面＝无。生成器 `--playbook` 模式起三段骨架（一句话立场、编号步骤、回报格式），步骤里按路径读技能；新剧本登记进 gold 路由表索引后，由 doctor `route-integrity` 项把关（引用路径存在、无孤儿、零撞词）。

```text
python scripts/new-carrier.py skills/gold/playbooks/<name>.md --playbook --from <来源或任务类型>
```

## 怎么走

每步都有能观察的终点；到终点进下一步，不回头补仪式。

1. **问出 job** —— 三轮内拿五项：job 一句话、入口、输出、不做什么、验收。**终点**：一句话说清「它干这一件、不干那些」。
2. **定载体** —— 骨必做；面按「人是否反复手填」判；手必做。骨架用生成器起，不手抄目录：`python scripts/new-carrier.py <目标目录> --name <kebab-case> --job "<一句话>"`。

   **终点**：写下本次的层清单，面的取舍写清理由；骨架已落盘并跑过一遍基线读数。
3. **起草** —— 名字与触发词、job、硬规则、路由表，细则下沉。**终点**：正文 ≤120 行，引用全是相对路径。
4. **配手** —— 挑一条能用机器判的教训写成脚本。**终点**：别人按一行命令跑得出 rc。
5. **验收** —— 跑校验脚本 ＋ 四条人工读。**终点**：脚本全绿，交差三行齐。

## 路由

| 场景 | 打开 |
|---|---|
| 人只有模糊想法，要问成岗位 | [`references/playbook-interview.md`](references/playbook-interview.md)（carrier-interview：造载体访谈，不是 gold 剧本） |
| 要从历史对话、提交里挖真实惯例 | [`references/playbook-mine-history.md`](references/playbook-mine-history.md) |
| 想看挖历史跑出来的真实读数与丢弃项 | [`references/mined-habits.md`](references/mined-habits.md) |
| 已有素材，要起草文件 | [`references/playbook-draft.md`](references/playbook-draft.md) |
| 稿子写完要验收 | [`references/playbook-verify.md`](references/playbook-verify.md) |
| 要设计角色（谁＋脾气＋记忆＋权限） | [`references/playbook-role.md`](references/playbook-role.md) |
| 要设计领域（流程＋判据＋门禁＋禁止项） | [`references/playbook-domain.md`](references/playbook-domain.md) |
| 要设计场景（call／prefer／absorbs 路由） | [`references/playbook-scene.md`](references/playbook-scene.md) |
| 要设计工具（技能／命令／脚本，可跑可检） | [`references/playbook-tool.md`](references/playbook-tool.md) |
| 不确定该做技能、提示词还是页面 | [`references/carrier-choice.md`](references/carrier-choice.md) |

## 派子 agent

启动任何子 agent，kickoff 第一行固定为：`Read <本技能目录>/worker.md before anything else.`

`<本技能目录>` 指本 `SKILL.md` 所在目录。缺这一行，子 agent 会漂移成通用助手。契约正文见同目录 `worker.md`。

## 原则指针

判据不在这里立第二个家，只按语义指到本仓已有正本（`../principles/SKILL.md`）：

| 你要判的事 | 去哪看 |
|---|---|
| 想加结构、加字段、加例外 | 「仪式随规模塌缩」 |
| 声称完成之前要证据 | 「能测就别问」 |
| 同一句话写第二遍 | 「一个语义一个家」 |
| 同一前提的两次修法都失败 | `../sharpen/SKILL.md` 的抬层判断 |
| 改完要不要推远端 | `../gold/SKILL.md`「不 push 不算发货」 |

## 交差格式（固定三行）

1. **做了什么**：载体路径 ＋ 文件数 ＋ 行数。
2. **证据**：校验脚本的真实输出（逐项 ＋ rc）。转述不算证据。
3. **还欠什么**：没覆盖的触发词、没验证的假设、要人拍板的分歧。

## 验证

```text
python scripts/check-skill.py <本技能目录>
```

两只手：`scripts/new-carrier.py` 起骨架，`scripts/check-skill.py` 验交付。骨架是 draft，红项来自未填项，属预期；红着交不算交付。

## 出处

形态取自上游 pstack 插件仓的可移植部分：原则拆叶子、子 agent 契约、按时间切片挖历史。只借形态，原则判据按本仓正本走，不搬第二套。
