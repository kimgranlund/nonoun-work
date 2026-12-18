---
id: T-1080
issue: 231
title: "context_review probes match the trimmed listing"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1080-t1080
worktree: ../nonoun-work.worktrees/T-1080-t1080
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`python3 scripts/context_review.py selftest` passes again after wave D hid skills from the listing.

## Context
- Wave D (T-1073, T-1074, T-1075) made ten skills user-only: brand-design brand-advertising-facts, brand-guidelines, brand-identity-facts, brand-strategy-facts, brand-voice-facts, file-brand, make-council, make-critic; dev-tools macos-build-and-verify; rsi stance-catalog.
- `scripts/context_review_probes.json` still holds probes that target them, so two selftest cases fail.
- code-projects skills `context`, `instructions`, `memory` have no probes (the plugin came after T-1052), so the third case fails.
- The clean-arm probe rerun after wave D reads this file.

## Do
- Drop the positive and near-miss probes of the ten user-only skills. Where a near-miss probe of another skill expects one of them, change its expected route to the skill or `none` a user would now reach.
- Add two positive probes and one near-miss probe for each code-projects skill, in the file's existing shape.
- Keep the negative set at 30 probes and every probe id unique.

## Acceptance criteria
- `python3 scripts/context_review.py selftest` exits 0.
- `grep -c 'code-projects:' scripts/context_review_probes.json` prints at least 3.
- No line of `scripts/context_review_probes.json` names `rsi:stance-catalog` or `dev-tools:macos-build-and-verify`: `! grep -qE 'rsi:stance-catalog|dev-tools:macos-build-and-verify' scripts/context_review_probes.json`.

## Files
- scripts/context_review_probes.json

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: cf49285b99b8
- Changed: see commits
- Commits: dc0960d T-1080: context_review probes match the trimmed listing; 0861977 T-1080: record lane T-1080-t1080
- Check: 1 `python3 scripts/context_review.py selftest` exits 0: pass
- Check: 2 `grep -c 'code-projects:' scripts/context_review_probes.json` prints at least 3: pass
- Check: 3 `! grep -qE 'rsi:stance-catalog|dev-tools:macos-build-and-verify' scripts/context_review_probes.j...: pass
