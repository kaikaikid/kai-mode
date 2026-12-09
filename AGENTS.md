# kai-mode

Framework repo, independent of any project repo; also the central entry and project index for all of them. Run `python scripts/doctor.py` before and after
every change — the 总结 line prints the check count; red means `rc=1`.  
`engine/skills/` holds the execution kernel (`fleet`) and our own method skill (`pk`); generic
methods are used by upstream name from the host library, never copied here (see `docs/method-pointers.md`);
`scripts/tests/` runs under `doctor.py --with-tests` (needs pytest) and is part of that gate; the three test segments take ~11m30s chained, so split with `--tests repo` (repo-level only) or `--tests skills` (skill-bundled only) when a single call would time out.

## Writing docs: run the script, don't hand-write

| What you're writing | Do this instead |
|---|---|
| New skill | `python scripts/new-skill.py <name> --summary "..."` (skeleton + frontmatter + registry in one go) |
| Handoff doc | copy `handoff/templates/HANDOFF-template.md` → land in `handoff/<slot>/<YYYY-MM>/` |
| Cross-agent task | `python scripts/handoff-board.py new \| claim \| close \| archive` |

Five hard rules (reasons live in the pointers below, they are **not** repeated here — this file
stays short on purpose, it is read every session):

1. frontmatter: fixed fields in fixed order — skill 8 / handoff 6; never new top keys
2. Paths are always repo-root relative; **no drive-letter absolute paths**
3. Terse, conclusion-first; no marketing words
4. One rule has one home — everywhere else, leave a pointer only
5. `python scripts/doctor.py` green before you stop

## Project map

Every project on this machine has exactly one map: `docs/projects-index.md` (scope, exclusions and path rules live there — not repeated here). Machine read: `python scripts/list-projects.py`. Never keep a second map; `map.json` + `map-check` / `map-write` are retired (ADR-0038, see GLOSSARY history entry).

## Communication

Explain professional problems in plain language — no jargon without explanation, use everyday analogies when possible. If a term is unavoidable, explain it first before using it.

## Agent effort policy

Sub-agents inherit the session's effort by default (currently max). To avoid wasting tokens, always pass `effort` explicitly when spawning agents:

| Task type | effort | Examples |
|---|---|---|
| Mechanical (read files, grep, rename, run tests) | low | scan files, run doctor, read single file |
| Standard work (bug fix, feature, code review) | medium | fix a bug, implement a function, review a PR |
| Complex (architecture, root-cause debug, multi-file refactor) | high | diagnose hard bug, design module interface |
| Extreme (deep reasoning, adversarial review) | xhigh/max | only when truly needed |

Rule: never omit `effort` and let it inherit max. Pass it explicitly per task type.

Outputs follow `roles/output-contract.md` (D0–D3 depth; carrier enum and hard rules there).

## Red lines (the only hard stops; everything else is a default)

| Red line | Meaning |
|---|---|
| Spend money | paid executors, cloud resources, third-party services |
| Publish outward | deploy, release, post publicly, send mail |
| Irreversible | history rewrite, force-push, data migration, destructive schema change, permission/security boundary change |
| Run on the host agent's private runtime | any gate, script or hook using the host's bundled interpreter or node (path like `.../<AgentHome>/<Agent>/<ver>/runtime/python*`); use the system default environment |
| Delete uncommitted work | anyone's uncommitted files, worktrees, or logs |
| Commit/push development data | runtime sessions, logs, DBs, caches, verification reports, agent data, this repo's own `handoff/` records |

Development data stays outside the repo (`KAI_AGENT_DATA_ROOT`) or in an ignored path. What a clone
should contain is methodology + installer only. If dev data is already tracked, remove it from the
index and add an ignore rule — never just hide it, never delete the on-disk evidence.

The system default environment is the only execution environment: `python` / `node` come from the OS
PATH, never from a host agent's bundled runtime, which sits under a versioned directory (e.g.
`.../<ver>/runtime/python311`) and vanishes on the next host upgrade. An entry point finds its
interpreter as `KAI_PYTHON`, then the OS install location, then the first PATH candidate outside an agent
private tree (`*Marvis*`, `*/runtime/python*`); with none, record why and exit 0, never fall back to the
bundle. Covered: `kai_python()` in `scripts/hooks/post-commit` / `post-merge`, `Resolve-Python` in
`scripts/kai-jobs-*.ps1` / `scripts/release.ps1`, `kai_python()` in `engine/bin/_host-python.{sh,cmd}`
(the `coding` / `fleet` / `kai` / `travel` launchers), `engine/memory/hindsight/start-console.ps1`, and
`KAI_EMBED_PYTHON` in `start-memory.ps1`. Scripts spawn children via `sys.executable`; start them with
the system interpreter. `node` follows the same rule; the repo has no node entry point today.

On a red line: stop that ticket only, record why, ask the human. Never self-approve by editing the
approval rule (or your own permissions) first. An approval must be traceable — it binds ticket +
scope + risk, and goes stale when scope changes.

## Entry fence

One conversational surface and one default entry: 鲨鱼妹（艾莲·乔 / `ellen_joe`, `default_entry` + `top_router`).
She routes work to project leads (康娜 = Kai-vass, 莱恩 = Kai-mode, 露伴 = creation) and picks up unowned work herself.
`gold` is 康娜's method, not a separate role or the default entry. Work clothes (role keys) declare
capabilities and tools; a person wears them on demand. Temporary subagents wear a role key for one turn
and return only a summary. Source of truth: `docs/adr/0053-role-architecture-v7.md`
(entry shape inherited from `docs/adr/0028-bridge-entry-and-airport-retirement.md`).

## Where each kind of rule lives (one kind, one home)

| Kind | Only home | Elsewhere |
|---|---|---|
| Non-negotiable constraints (red lines) | this file | pointer |
| Run-level protocol (slots, fail/retry counts, receipt, shipping) | `engine/skills/fleet/SKILL.md` | pointer |
| Dispatch (when to delegate, context budget, report shape) | `engine/skills/fleet/SKILL.md` | pointer |
| Method (how to explore / review / plan / implement) | 宿主中央库上游原版（按名调用；索引见 `docs/method-pointers.md`） | pointer |
| Output contract (depth D0–D3; carrier enum and hard rules) | `roles/output-contract.md` | pointer |
| Host differences (launcher per role, how a persona becomes a native agent file, permissions, model) | `adapters/README.md` + `adapters/<host>.md` | pointer |
| Artifact packaging (dev records vs host payload vs project scaffold) | `manifests/package-layout.json` + `docs/package-layout.md` | pointer |
| Agent global data layout (non-project data root, per-agent override, project boundary) | `docs/agent-data-layout.md` | pointer in adapters |
| Project config instance: key set | `docs/adr/0015-schema-4-keys-with-consumers.md` (a key must have a live consumer) | pointer |
| Project config instance: default-value policy | `docs/adr/0014-config-instance-no-invented-values.md` + `templates/kai-mode.project.json` | pointer |
| Role wake permissions (who may wake whom) | `docs/adr/0010-role-wake-fence.md` | pointer in role skills |
| Role layer (primary agent, role template vs instance, memory writer, own-host-only dispatch) | `docs/adr/0033-guild-role-layer.md` | pointer; per-sentence conflict ledger in `docs/design/2026-11-08-guild-role-layer-conflicts.md` |
| Dual-repo policy (dev vs release repo, export chain, immutable tags) | `templates/dual-repo.md` | pointer; QA answers land in each project's `<项目>/.ai/dual-repo.md` |
| Runtime mechanics (retry, timeout, circuit breaker, budget, TTL) | **not in docs** — belongs to the host runtime | — |
| Project instance values (thresholds, paths, ticket ids) | project config instance | template only |

Dependency direction is one-way: project config may point at framework skills; installed skills
must never point back at the project. `docs/canon.json` + doctor's `canon-dup` check enforce this
mechanically. To write about a retired mechanism on purpose, mark that line `canon:allow-retired`.

## Where the rules actually live

| Topic | Source of truth |
|---|---|
| Skill layout & frontmatter contract | `docs/skill-layout.md` |
| Writing a SKILL / AGENTS doc | skill `writing-for-agents`（宿主中央库上游原版） |
| Sub-session dispatch contract (depth, context budget, report shape) | `engine/skills/fleet/SKILL.md` |
| Handoff docs & cross-agent board | `handoff/README.md` · `handoff/60-board/README.md` |
| External skills kept as reference material | `docs/skill-sources/README.md` |
| Architecture decisions | `docs/adr/` |
| Run lifecycle (one issue, one run) | `engine/skills/fleet/SKILL.md` |

## Issue tracker

Issues live in GitHub Issues, driven by the `gh` CLI. See `docs/agents/issue-tracker.md`.

**开票归属**：本仓 Issue 只收框架自身问题，项目票一律开到项目仓。`gh issue create` / `gh pr create`
必须显式带 `--repo <owner/name>`，**不得靠 cwd 推断**——cwd 在项目仓时 `gh` 会自动落到项目仓，
这就是「票开错仓」的常见成因。目标仓从项目配置实例或 `git remote -v` 读；读不到就停手问人。

**能否杜绝**：只写在 AGENTS.md **不能**机械杜绝，模型仍可能不带 `--repo` 直接跑。真正的拦截靠宿主
hook（PreToolUse 拦 `gh issue create|gh pr create`，缺 `--repo` 即拒）：脚本 `issue-guard.py`、
接法与验收住 `adapters/claude.md`「开票归属钩子」，**只能由 `set-kai-mode` 第 6 步探到缺口并问过用户后安装**。
**本仓当前未装该 hook ⇒ 状态＝规则约束、未机械拦截**；装好后把这句改成「已机械拦截」并写 hook 落点。

## Triage labels

The five canonical triage labels are listed in `docs/agents/triage-labels.md`. The V1 lane labels
(`main-queue`, `deputy-queue`, `second-queue`, `ace-queue`) are retired with the airport system;
no skill reads them anymore.

## Domain docs

Single-context: one `GLOSSARY.md` plus `docs/adr/` at the repo root, this repo's own numbering from `0001`. See `docs/agents/domain.md`.

## Handoff docs

Session handoffs and one-off working docs live in `handoff/`, sorted by purpose into numbered slots
(`10-session/` `20-plan/` `30-research/` `40-review/`, plus `00-inbox/` and `90-archive/`).
Pick the slot from the type word in the filename. Full rules: `handoff/README.md`.

## Hooks: every commit syncs all downstreams

After **every** commit (and every merge) in this repo, a git hook runs `scripts/downstream-sync.py`:
host manifests, the Magpie central skill bank, the zh skill copies and the OpenBot `AGENTS.md` projections.
It never blocks a commit; failures land in `logs/downstream-sync.log` (check `red=` there after committing).
Hooks do not travel with a clone: run `python scripts/install-hooks.py` once per machine.
The central bank is written on every commit, tagged or not (团长决定 2026-12-08); `pre-apply-check.ps1`
guards only `release.ps1 -Apply`. Downstream list and details: `README.md` → 「提交后自动同步下游」.

## Commands

Run these with the system interpreter (see Red lines); export it first, since bare `python` may be the host's
bundle:

```bash
export KAI_PYTHON="C:/Users/<user>/AppData/Local/Programs/Python/Python312/python.exe"   # PowerShell: $env:KAI_PYTHON = '...'
```

```bash
python scripts/doctor.py [--with-tests]          # 项数以 stdout 汇总行为准；--with-tests 含 scripts/tests
python scripts/check-instance.py --repo <项目仓>   # 校验项目仓那份配置实例（键集/占位/机器路径/落点/退役键）
python scripts/new-skill.py <n> --summary "..."  # skill scaffold
python scripts/source-check.py                   # external source drift / 30-day reconcile reminder (forked methods included)
python scripts/handoff-board.py list             # cross-agent board
powershell -File scripts/setup-agent-data.ps1 -Root "<本机数据根>"   # agent 全局数据根（dry-run；加 -Apply）
```
