---
id: T-1309
issue: 682
title: "code-projects: threads work from complete briefs, one writer by default, and proof before a merge"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1308]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1309-t1309
worktree: ../nonoun-work.wt/T-1309-t1309
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The skills for Claude Code projects tell threads to work from complete briefs, with one writer by default and independent proof before a merge.

## Context
The maintainer wrote a spec of context engineering for several agents and asked on 2026-12-24 that the project skills follow it. Compared with that spec the skills already cover: one home per fact, entry files and routing with a test by a fresh agent, a reviewer on another model than the builder, a gate that a PR cannot change, and a planted mistake that each CI check must catch. These parts differ or are missing:

| Spec | Today |
|---|---|
| A brief stands alone: the goal, the owned paths, how the work is judged, when to stop | `instructions` section 2 asks only for a finish line; the cloud handoff prompt has no owned paths and no stop condition |
| One writer by default. A second only when neither needs to know what the other decided, the shared contract is merged, one example is finished and the check has rejected a broken one | section 6 allows 3 build threads at once |
| The correctness review runs in a context that did not write the code | section 4 and 5 let the building thread review its own diff in the Standard lane |
| A result carries the commit, command, exit status, decisive output and a link to the log. `blocked`, missing or malformed never merges; what a reviewer could not test is `untested`, a gap | nothing |
| Writers do not change what judges them: shared tests, thresholds, golden files, check scripts | section 5 protects only the merge gate's own files |
| After a failure: reproduce, name the cause, change a file, replay the task in a fresh session | the optional milestone review only |
| Start fresh when a task is finished or two corrections failed; no safety rule lives only in chat | nothing |
| Spend and concurrency caps; stop for a person at a contract change, a new dependency or two failed gates; text from the web, issues and packages is data | nothing in `code-projects`; secrets are covered for cloud sessions |

The spec marks as untested whether a second writer saves time, and whether its scripts work with live agents. On protected checks the maintainer later decided, for SDLC, that a person approves only when a check loosens; adding or tightening one needs no approval.

`instructions/SKILL.md` is near the packaging limit of 18,000 characters, so detail goes into a reference. T-1308 left 45 characters: an addition has to move text into a reference first.

Since T-1308 `references/owner-threads.md` quotes rules of sections 4, 5 and 12 in its part on local verification. When a quoted rule changes, its row changes with it. Two things its check noted, to settle here: section 2 says "A thread ends in something concrete" without saying that an owner thread is exempt, and owner-threads.md tells a project to keep separate knowledge files and, one line later, one word list.

## Acceptance criteria
- [ ] 1. `code-projects/skills/instructions/references/agent-work.md` holds the eight rows above as rules a project can copy, one per line in plain words, each saying what enforces it: a script, a setting, a person, or nothing yet.
- [ ] 2. It holds a brief template (goal, facts needed, owned paths, how it is judged, stop conditions, what to return) and a result template (status `done`, `blocked` or `partial`; commit, command, exit status, decisive output, log), each with one filled-in example.
- [ ] 3. `SKILL.md` section 6 says one writing thread by default and names the conditions for a second; up to 3 only while finished work is not waiting for review. Threads that only read are not limited.
- [ ] 4. Sections 4 and 5 say that a change of behaviour, also in the Quick lane, is reviewed in a fresh context on another model than the builder. A Quick change with no change of behaviour (copy, a comment, a rename the checks cover) needs only the gate. The builder may still review its own diff first; that never counts as the review.
- [ ] 5. Section 5 adds shared tests, thresholds, golden files and check scripts to what is protected: a person approves a change that loosens one.
- [ ] 6. `memory` says when to start fresh and what must be written down first. The milestone review keeps its rules, and a repeated mistake follows the four steps of the table.
- [ ] 7. `dev-tools/skills/claude-code-projects/templates/handoff-prompt.md` has owned paths, a stop condition and the evidence to return, and its skill links the template by the same names. Nothing else of that skill changes.
- [ ] 8. The reference says what the spec has not proved: that parallel writers save time or money.
- [ ] 9. Each rule that `owner-threads.md` quotes still stands word for word in `SKILL.md`, and the two notes of T-1308 above are settled.
- [ ] 10. No rule is stated twice across the four `code-projects` skills; the others link to it. Every `SKILL.md` stays under the limit. `python3 scripts/check-packaging.py`, `python3 -B -m unittest discover -s plugins/code-projects/tests` and `python3 -B plugins/dev-tools/skills/claude-code-projects/scripts/test_templates.py` pass.

## Constraints
- Starts after T-1308 (owner threads) has landed: both change `instructions/SKILL.md`.
- Release 1.0.88 does not wait for it.
- Out of scope: gate scripts, agent files, hooks and settings for a project; and SDLC's own process.
- No GitHub writes, no CI, no paid calls, no installs. The spec is a private document: do not link or quote it.
- Files: `plugins/code-projects/skills/**`, `plugins/code-projects/AGENTS.md`, `plugins/code-projects/README.md`, `plugins/dev-tools/skills/claude-code-projects/**`
- Shared: `plugins/code-projects/CHANGELOG.md`, `changelog.d/**`

## Outcome

2026-12-24 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d08dae44919c
- Changed: see commits
- Commits: 8786ff2 T-1309: project threads work from complete briefs, with one writer by default; 9e4c459 T-1309: record lane T-1309-t1309
- Check: 1 agent-work.md holds the eight rows as copyable rules with an enforcer each: pass
- Check: 2 brief and result templates, each with a filled example: pass
- Check: 3 section 6, one writing thread by default: pass
- Check: 4 sections 4 and 5, independent review of every change of behaviour: pass
- Check: 5 section 5 protects tests, thresholds, golden files and check scripts: pass
- Check: 6 memory, start fresh, and the four steps: pass
- Check: 7 handoff prompt has owned paths, stop condition, evidence: pass
- Check: 8 the reference says what is not proved: pass
- Check: 9 quoted rules still word for word, and both T-1308 notes settled: pass
- Check: 10 no rule stated twice across the four skills, sizes, three commands: pass
- Follow-up: decide: plugins/code-projects/skills/memory/SKILL.md:53 hands unfinished... -> notes.md
- Follow-up: decide: plugins/code-projects/skills/instructions/SKILL.md:61 the tiers can... -> notes.md
- Follow-up: note: plugins/code-projects/skills/instructions/references/agent-work.md:... -> notes.md
- Follow-up: note: plugins/code-projects/skills/instructions/references/owner-threads.... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1309-projects-follow-the-spec/1309-solo-L2.md... -> notes.md
- Follow-up: note: plugins/code-projects/changelog.d/T-1309.md is outside the... -> notes.md
- Follow-up: note: all 14 changed files are .md git diff --name-only filtered by grep... -> notes.md
