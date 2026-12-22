---
id: T-1277
issue: 645
title: "brand-design: a council reply may defend only a row that holds a finding of its own"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1277-t1277
worktree: ../nonoun-work.wt/T-1277-t1277
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The Codex council runner refuses a deliberation reply that defends only other reviewers' findings, so the slot can be retried instead of reaching the Chair.

## Repro
1. Phase 2 fixture: `reader` owns F001 (Major); F002 (Minor) belongs to a peer.
2. Call `validate(text, 'reader', sealed)` of `plugins/brand-design/scripts/council_codex.py` with one row `| F001 | defend | A | unchanged |` and one row `| F002 | defend | B | unchanged |`.

## Expected
The reply is refused and the reason names the rule: a defense needs a finding of the reviewer's own in that row.

## Actual
The reply passes. `validate` checks the response type and that every owned finding is covered, then an unchanged severity skips the ownership check (`council_codex.py`, the loop over `table[2:]`).

## Context
Source: issue #644, found in a full council run on brand-design 0.21.0. `plugins/brand-design/agents/brand-judge.md` already reserves a defense for the reviewer's own finding, and `skills/council-rules/references/two-phase-model.md` says the same.

## Acceptance criteria
1. A `defend` row (any letter case) that cites no finding of the reviewer's own is refused with its own reason, with an unchanged and with an annotated severity.
2. These still pass: a grouped defense that holds an own finding and related peer findings, and `cross-examine` and `ideate` rows that cite only peers. A reviewer with no findings of its own may not defend, and may cross-examine and ideate.
3. A peer's severity still cannot change, and a retry still takes exactly the failed slots: a test shows a reply refused by the new rule makes its slot, and only that slot, eligible for retry.
4. The prompt text in `council_codex.py` and the reply rules in `skills/check-brand-council/references/codex.md` say the rule, including for a project that writes its own adapter. Any other text or script in the plugin that states the reply rules says the same.
5. Each new case fails when the rule is removed; the report lists the case and the red run.
6. The council's own tests, `python3 scripts/check-packaging.py`, `python3 plugins/sdlc/scripts/changelog.py check` and `git diff --check` pass, and `changelog.d/T-1277.md` names the change (Fixed, T-1277, #644).

## Constraints
- The failing test lands with the fix. No paid or live model call.
- Files: `plugins/brand-design/**`, `changelog.d/**`

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 208ebc40fe3c
- Changed: see commits
- Commits: 4728015 T-1277: record lane T-1277-t1277
- Check: 1 A `defend` row citing no own finding is refused with its own reason, any case, unchanged or annot...: pass
- Check: 2 Allowed replies still pass; a reviewer with no findings may not defend: pass
- Check: 3 Peer severity stays fixed, and only the refused slot is retried: pass
- Check: 4 Prompt and reply rules state the rule, including for a project adapter: pass
- Check: 5 Each new case fails when the rule is removed; the report lists case and red run: pass
- Check: 6 Council tests, packaging, changelog and diff checks pass, and the changelog entry exists: pass
- Follow-up: note: plugins/brand-design/AGENTS.md:15 the new bullet has a blank line... -> notes.md
- Follow-up: note: hooks/block-stray-worktree.sh sdlc 1.12.1 refused the brief's... -> notes.md
