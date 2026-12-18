---
id: T-1060
issue: 211
title: "onboard managed block says the repository's own guidance wins"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1060-t1060
worktree: ../nonoun-work.worktrees/T-1060-t1060
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Make the managed block that `onboard.py setup` writes into a consumer's root `AGENTS.md` say that the repository's own guidance wins where the two differ. Context review finding D3 (`docs/reports/2026-12-17-context-review.md`, Findings table, `sdlc` D3, [V]).

## Context
- The block today states no order against the repo's own rules (`AGENTS.md:52` to `:71` in this repo). The plugin supplies defaults; a repository's own rules are the user's decisions and outrank them.
- The managed block text and its template version live in `plugins/sdlc/scripts/onboard.py` (`ROOT_AGENTS_TEMPLATE` near line 470 is the example; find the constant setup renders). A template change bumps the template version so existing consumers see the block as stale and `setup` refreshes it.
- One sentence, at most 25 words, inside the managed block, near its top. No other wording change.
- After the change, refresh this repository's own root `AGENTS.md` with `python3 plugins/sdlc/scripts/onboard.py setup --yes` in the lane, and commit only the managed-block change it makes.
- Files: `plugins/sdlc/scripts/onboard.py`, `AGENTS.md`, and the onboard entry of `docs/references/sdlc-internals.md` if it quotes the block.
- outcome metric: review criterion D3, before: fail.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/onboard.py selftest` exits 0, and a selftest case asserts the precedence sentence is in the rendered managed block.
- `grep -c "guidance wins\|own guidance" AGENTS.md` prints at least 1, and the line sits between `<!-- sdlc:managed:start` and `<!-- sdlc:managed:end -->`.
- `python3 plugins/sdlc/scripts/onboard.py check` reports the root `AGENTS.md` block as current.
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 94e634d60dd8
- Changed: see commits
- Commits: 54205b4 T-1060: onboard managed block says the repository's own guidance wins; 3461f78 T-1060: record lane T-1060-t1060
- Check: 1 onboard.py selftest exits 0 with a precedence assertion: pass
- Check: 2 grep count >= 1 inside the managed block: pass
- Check: 3 onboard.py check reports root AGENTS.md current: pass
- Check: 4 docs_check 0 errors: pass
- Check: 5 check.sh --changed $SDLC_BASE_SHA exits 0: pass
