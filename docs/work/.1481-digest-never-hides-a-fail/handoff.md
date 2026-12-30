---
id: T-1481
issue: 959
title: "design, sdlc: the release page never hides a failed check, and says which learnings it left out"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A reader of the release page sees each failed check of a report, also when a row of the report is badly written.

## Intent
- Do: repair the reading of table rows, the headline, and the words about older learnings.
- Non-goals: a new look of the page; a change to the format of the reports.
- Done when: the criteria below hold.

## Context
Notes of the check of T-1399 in `docs/work/NOTES.md`. `cells()` in `plugins/sdlc/scripts/digest.py` treats a pipe inside a code span as text, but GitHub splits the row there. With a stray backtick, as in ``| T-1163 | an open ` tick | `fail` |``, the row counts as unreadable and the headline says that the release passed, while GitHub shows `fail`. A Contents row that cannot be read does not reach the headline, and the page then says `independent check not recorded`, which has another meaning. `collect` gathers only learnings of its period, though `SKILL.md` says that open learnings stand whatever the period.

## Acceptance criteria
- [ ] 1. A row is split as GitHub splits it, checked with the rules for pipes and backslashes in tables of GitHub Flavored Markdown. The last ten release reports give the same result as before; the report names each difference.
- [ ] 2. A row that still cannot be read is named in the headline as not readable, with its ticket when it has one. The page never says that all checks passed beside it.
- [ ] 3. The words `independent check not recorded` appear only when the report does not say who checked.
- [ ] 4. When open learnings from before the period exist, `collect` says how many and which `--since` includes them. `SKILL.md` says what the page holds.
- [ ] 5. Each rule has a case that is red without it. `digest.schema.json` stays as it is, or both copies change together.
- [ ] 6. On this repository `collect --since` with a date three days back takes at most twice the time it took before the change, and what it says about older open learnings is short and useful: a line of a notes file that nobody called a learning is not counted. The time and the printed line of a run on the real history stand in the report.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/digest.py`, `plugins/design/skills/ship-digest/**`, `plugins/sdlc/scripts/fixtures/digest.schema.json`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #967, checked by nonoun-author at 64653b52e, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
