---
name: implement
status: active
approved_by: human:kaikaikid
approved: 2026-12-17
sources:
  - resource: "mattpocock/skills · skills/engineering/implement（fork 基线 61703f8）"
    note: "上游记录与差异表见 references/source.md；中央库无同名件（落盘时核）"
description: "Implement a piece of work based on a spec or set of tickets."
version: 1.0.0
updated: 2026-12-17
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

Then call the Skill tool with "code-review" to review all commits made in this session. Commit any fixes on top.
