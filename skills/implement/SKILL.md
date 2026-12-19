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

## 第二段：整份 spec 一把跑完（原 implement-spec 并入）

一段是逐件施工；已有整份 spec 和配套工单、要一口气跑完时走本段。任务图 frontier 与合并拓扑原文保留如下。

You have been provided a spec. This spec should have tickets associated with it, describing how to implement the spec.

Local adaptation: tracker setup comes from this repo's initializer (`skills/set-kai-mode/SKILL.md` → `docs/agents/issue-tracker.md`), not the upstream setup skill; dispatch mapping follows below. The tracker doc should have been provided to you.

The goal is the entire spec implemented on a single **integration branch**, with every ticket resolved the way the issue tracker closes work.

Local adaptation (kai-mode): the **integration branch** is the run's work branch — this repo keeps a single long-lived main branch, so integration lands back on main through the normal report/review merge, never as a second permanent branch. Each **implementer subagent** runs in its own worktree claimed through the repo's dispatch layer (`skills/fleet/SKILL.md`, borrowing via `apps/skills/cast-route/SKILL.md` when a fresh context on another member is needed), not an ad-hoc worktree. The **merger subagent** step is the main session's merge under that same layer (single writer merges); do not spawn a separate merger agent. Closing tickets follows the tracker doc, locally mirrored on the board.

The tickets are not a list of steps. They are a **task graph** with blocking relationships between them. This means there is always a **frontier** of tickets which are ready to be grabbed.

Delegate all hands-on work, including debugging, to subagents, each started with a fresh context window.

Communication to and from subagents should be sparse. Communicate primarily through **context pointers**: to the spec, tickets, research notes, and previous commits. Don't duplicate information already available via pointers.

**Implementer subagents** should be run in the background where possible for maximum concurrency.

## Steps

1. Read the spec and tickets to understand the task graph.

2. (optional) Use an **exploration subagent** to conduct any exploration required by the tickets - relevant codebase files or external documentation. Ensure the exploration subagent can save files - it should save its markdown notes in a directory outside the repo, accessible by all future subagents. This lets **implementer subagents** focus on implementation rather than exploration.

3. Create the integration branch. If the issue tracker closes work through PRs, or the user asks for one, open a draft PR after the first merge in step 5 (a branch with no commits ahead of main can't open one), marked as closing the spec and tickets.

4. Use a fresh **implementer subagent** for each ticket, each in its own worktree on its own branch. Each implementer subagent:
   - confirms its worktree is based on the integration branch before starting, and resets onto it if not;
   - calls the Skill tool with `tdd` to build the ticket;
   - merges the integration branch tip into its own branch before reporting done

5. Once an **implementer subagent** completes, merge its work to the integration branch with a **merger subagent**.

6. If this changes the **frontier** of available tickets, kick off more **implementer subagents** to work on the new tickets. This allows for maximum concurrency.

7. Once all tickets are complete, call the Skill tool with `code-review` on the integration branch. Fix all issues raised by the code review in a single fresh **implementer subagent**.

8. If a draft PR exists, rewrite its body (keeping the closing references), comment the code review's reports on it and mark it ready for review. Otherwise, resolve each ticket the way the issue tracker closes work, and report the integration branch.

9. Clean up all **implementer subagent** worktrees.
