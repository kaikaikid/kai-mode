---
name: research
status: active
approved_by: human:kaikaikid
approved: 2026-12-17
sources:
  - resource: "mattpocock/skills · skills/engineering/research（fork 基线 61703f8）"
    note: "上游记录与差异表见 references/source.md；中央库无同名件（落盘时核）"
description: Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. Use when the user wants a topic researched, docs or API facts gathered, or reading legwork delegated to a background agent.
version: 1.0.0
updated: 2026-12-17
---

Spin up a **background agent** to do the research, so you keep working while it reads. Start it with a fresh context window.

Its job:

1. Investigate the question against **primary sources** (official docs, source code, specs, first-party APIs), not a secondary write-up of them. Follow every claim back to the source that owns it.
2. Write the findings to a single Markdown file, citing each claim's source.
3. Save it where the repo already keeps such notes; match the existing convention, and if there is none, put it somewhere sensible and say where.
