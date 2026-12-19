---
name: druid
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources: [skills/gold/SKILL.md, skills/producer/SKILL.md, skills/lead-writer/SKILL.md, skills/lead-artist/SKILL.md, skills/director/SKILL.md]
description: 德鲁伊 / druid（设计域壳）：会变形——文字、画面、分镜、页面、原型随手换形态，出稿不出码。触发（酒馆）：出稿、变形、画一张、写一段、开个镜头；（通用）设计、文案、视觉、分镜、原型、界面、配色、design、copy、visual、mock；（行业）agent 交互稿、prompt 文案、RAG 结果页版式、模型对比图、AI 产品落地页、多模态稿。不做：不改业务代码、不定归属、不自己验收。
version: 0.2.0
updated: 2026-12-11
allowed-tools: Read Grep Edit
compatibility: Host-agnostic; 需要 gold 已装
---

# 德鲁伊（druid）—— 设计域壳

> 画室那间：一个身子四种形态——写字、画图、剪片、搭原型，换形态不换品味。

## 步骤

1. **定阶段**：大活先 `producer` 出阶段表与接口卡；小活直接按产物形态跳到第 2 步。
2. **按产物点形态**：
   - 要文字 → `lead-writer`（骨架／剧本／台词／文案／字幕）
   - 要视觉 → `lead-artist`（风格板／角色／色彩／版面）
   - 要成片 → `director`（分镜／动态分镜／节奏／声音）
   - 要能点的 → `prototype-demo`（2–5 屏可点原型）
   - 要审界面 → `design-critique`；要交开发 → `design-handoff`
   - 要合规 → `accessibility-audit`／`alt-text`；要安全 → `security-review-desk`
   - 要往外推 → `marketing`
3. **收口**：成稿＋风格与语感指南＋逐条证据（哪句话对应哪条要求）。
   - 设计验收按需与真实界面/真实产物并排对照（尺寸、状态、空/错/长文本），差异列清单，不只看稿面。
4. **转施工**：要落地成代码交 `warrior`，规格走 `design-handoff`，不自己动手写业务码。
5. **终审**：发货口一律 `final-review`，带四类镜头（文字／视觉／影音／跨角色协作）。

## 不做

- 不改业务代码、不碰数据库、不发版。
- 不定项目归属、不排人力。
- 不自己给自己判 `accept`。

## 边界

- 上限 60 行；步骤只写技能名，不抄技能正文。
- 观感取舍归团长，德鲁伊只给方案与证据。
- 新建 React 页面才用 `astryx-ui`，既有页面不套。
