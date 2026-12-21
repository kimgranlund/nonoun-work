---
id: T-1193
issue: 528
title: "sdlc: S7 Require valid reciprocal goal links for active KPIs"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1193-t1193
worktree: ../nonoun-work.worktrees/T-1193-t1193
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Reject an active KPI unless it names at least one existing goal and each named goal lists the KPI back.

## Context
Sources: #506

G-2 treats any nonblank value as present. G-3 extracts recognizable IDs, skips malformed entries and checks reciprocity only from goals to KPIs. The charter requires links in both directions.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #506 From `plugins/sdlc`, run the temporary fixture in #506 Steps to reproduce. Then set G-001 to `kpis: [K-001, K-003]` and rerun K-003 with `[G-001]` and `[G-001, oops]`.

## Expected
- #506 Validate each active KPI list in full and check every backlink. Keep the goal-only `none: <reason>` exemption and existing archive handling.

## Actual
- #506 The goals check returned 0 for `[]`, `[oops]` and one-way `[G-001]`. Only missing `[G-003]` returned 1 with G-3. After adding the backlink, the valid list and the mixed list both passed.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #506 `PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import docs_check as d; d.gate_rules(d._real)'` exits 0. Each invalid #506 variant and the mixed list yield G-3 at `docs/kpi/003-website.md`. A reciprocal pair, an exempt goal and an archived retired KPI remain clean. An archived goal alone cannot satisfy a live link.

## Implementation plan

### Step 1: Validate every active KPI link in G-3
level: L1

#### Do
In `plugins/sdlc/scripts/docs_check.py` extend `_cases` and `gate_rules` with temporary #506 variants using `_goal`, `_kpi` and `_write`. In `concept_rules`, validate the complete comment-stripped active `goals` list for one or more `G-NNN` IDs, then use `by_id` to check each target and its `kpis` membership. Report the offending KPI path. Align G-3 in `plugins/sdlc/skills/charter/references/templates.md` and `docs/specs/repo-onboarding/goals-and-kpi.md`.

#### Verification
`PYTHONPATH=plugins/sdlc/scripts python3 -B -c 'import docs_check as d; d.gate_rules(d._real)'` exits 0. Repeat #506 with `--only goals`. All four original variants exit 1. Adding K-003 to G-001 makes `[G-001]` exit 0 while `[G-001, oops]` still exits 1.

## Constraints
Keep existing checks on proposed and retired KPIs, goal-to-KPI checks, G-4 and archive exclusions. Use synthetic files only and never run a KPI measure.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: fbaa35c077e1
- Changed: see commits
- Commits: d716e76 T-1193: require valid reciprocal goal links for active KPIs; acc3662 T-1193: record lane T-1193-t1193
- Check: 1 #506 gate_rules exits 0, invalid and mixed lists yield G-3 at docs/kpi/003-website.md, reciprocal...: pass
- Follow-up: note: plugins/sdlc/scripts/docs_check.py:151 front_matter reads one line... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/docs_check.py:628 _id_list now rejects two... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/docs_check.py:630 a bare goals: G-001 without... -> notes.md
