---
id: T-1547
issue: 1098
title: "dev-tools: app-as-cli names three shapes for the tool list and how to make one smaller"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Somebody who builds an app with commands can choose how many tools the model sees, and knows what to try first when the list gets too long.

## Intent
- Do: Make the changes that issue #1082 proposes in `references/registry.md`, section "How many tools (B1)", and the one sentence for D3 in `references/the-doors.md`.
- Non-goals: A measurement with a paid model; a change to the rules in `check_app.py` that makes today's apps fail; names or sizes of the apps that were looked at.
- Done when: the criteria below hold.

## Context
Read issue #1082 first: it holds the five changes and their sources. Today `registry.md` says that nobody has measured how many tools suit a model, and gives advice without the shapes. The pages of the model makers are the source of every number: read them again on the day you write and give that day. What you cannot confirm on the page is left out, also when the issue says it.

## Acceptance criteria
- [ ] 1. The section names the three shapes, each with when it fits and what it costs.
- [ ] 2. Each number and each statement about a provider carries its page and the day it was read, and is marked as advice.
- [ ] 3. The text says that `defer_loading` leaves the size of the request as it is, with the page that says so, and that only the model's context gets smaller.
- [ ] 4. The order for a list that is too long has the four steps of the issue, in that order, and the warning sign stands after it.
- [ ] 5. A test expands one tool with a definition written out many times and the same tool with `$defs`, and finds the same schema. With one field dropped from the shared definition the test fails.
- [ ] 6. D3 asks that a test of the budget names the largest tools.
- [ ] 7. The sentence that nobody has measured it stays.
- [ ] 8. `SKILL.md` stays under its size limit and its description does not change. `check-packaging.py` passes, and the new test runs in a job of `plugin-tests.py`.

## Constraints
- Files: `plugins/dev-tools/skills/app-as-cli/references/registry.md`, `plugins/dev-tools/skills/app-as-cli/references/the-doors.md`, `plugins/dev-tools/skills/app-as-cli/scripts/test_tool_list.py`, `scripts/plugin-tests.json`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1547: Read in full. In batch 4 the long check (173 jobs) and the design check (56 checks) passed on the joined commit. Commit f562e6c489459a1baabd0dbc36a81a9bef605677 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
