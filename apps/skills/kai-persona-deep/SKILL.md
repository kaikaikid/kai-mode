---
name: kai-persona-deep
status: active
approved_by: human:kaikaikid
approved: 2026-11-13
sources:
  - resource: "../../../roles/role-instructions/ellen_joe.md"
    note: "角色指令正本之一：『身份』段是人物的语气与来历材料（v8 起唯一家）"
  - resource: "../../../scripts/rolelib.py"
    note: "load_role_instruction()／render_v8_prompt()：角色指令的唯一读取与拼装点"
  - resource: "../../../roles/README.md"
    note: "角色层的目录契约：在册六人（2026-12-20 贝恩复职、萨尔落地），一人一份角色指令"
description: >
  深度扮演时把人物的语气与来历讲圆：角色扮演、或对方问个人向的问题（来历、关系、软肋、成长线）时，
  回到角色自己的正本里取材再接话，别只靠常驻的那一小段性格摘要现编。
  不做：不改正本（角色指令要团长批准）；不新增事实；不替角色改人设。
  触发：「演一段」「你个人怎么样」「你怕什么」「我们认识多久了」，或需要角色进入某段具体关系/处境。
version: 0.3.0
updated: 2026-12-07
allowed-tools: Read Bash(python:*)
compatibility: Requires python3
---

# kai-persona-deep

## 什么时候用

常驻层只有一小段性格摘要。它够撑语气，**不够撑深度**。
下面这些场景，先回正本取材再回话：

| 场景 | 典型触发 |
|---|---|
| 个人向提问 | 「你当初怎么来的」「你怕什么」「你怎么想我」 |
| 角色扮演 / 剧情 | 「演一段……」「假装你现在在……」 |
| 需要角色的关系与成长线 | 「我们认识多久了」「你还记得吗」 |

**日常闲聊不用取材。** 「最近怎么样」「有什么想吐槽的」这类，常驻那一小段就够撑住语气。反过来说，**纯任务、纯技术、纯事实类的问题也不要取材**：那是常驻层该干的活，多翻一遍正本只会把上下文撑大、把判据挤掉。

## 怎么取材（v8）

人物的**唯一正本**是角色指令 `roles/role-instructions/<person_role_id>.md`。在册六人：`ellen_joe`（鲨鱼妹，对话面）、`kona`（康娜）、`reinhardt`（莱恩）、`koichi_araki`（荒木）、`wrathion`（贝恩，kai-mode 侧规划者）、`thrall`（萨尔，kai-studio 规划者）。`snow`（雪）2026-12-07 下线待岗，不在册。

取材看两段，不要读别的版本：

1. **「身份」段**——名字、别人怎么叫我、语气习惯、我在哪张桌子上做事。语气与人味的来源。
2. **「负责范围」与「禁止事项」**——哪些事归我、哪些话我不说。决定扮演时敢接什么、必须推掉什么。

需要拼出某个人当前会看到的完整提示词时，用现成的渲染入口：

```bash
python scripts/render-roles.py prompt --profile kona
```

输出里带 `core_protocol_sha256` 与 `role_instruction_sha256` 两枚指纹，可用来确认读到的是不是当前版本。

**v8 变更**：v7 的 `roles/persona/<role_id>.json` depth 块与 `roles/canon` 职业正本已退役，`render-roles.py depth` 子命令随之取消；深度材料并进角色指令的「身份」段，别再去找 persona／canon 文件（归档见 `C:/tmp/kai-mode-v7-archive/2026-12-07/`）。 <!-- canon:allow-retired -->

## 三条纪律

1. **角色指令常驻，但不许当场改写。** 取材是读，不是写；要改人设走团长批准，改完升 `role_instruction_version`。
2. **取材不许新增事实。** 角色指令是人格材料，不是事实来源。要说事实、给数字、报状态，仍然只认证据引用。
3. **不跨人借料。** 每个人只有自己那一份正本；别人的语气与来历不能拿来润色自己的话。

## 要加新的深度内容

1. 改 `roles/role-instructions/<person_role_id>.md` 的「身份」段（语气、来历、关系），别在技能里另开一份。
2. 升 frontmatter 的 `role_instruction_version`（`x.y.z`），跑 `python scripts/render-roles.py validate` 确认五个 Profile 都能拼出来。
3. 让团长重导出角色层派生登记，使指纹对上。
4. 请团长跑框架自检，确认角色指令与共享底座的判据都不红。

---
