---
id: T-1042
issue: 169
title: "wireframe-review renders the four review-pattern families"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-15
claimed_by: nonoun-author 2026-12-15
branch: lane/T-1042-t1042
worktree: ../nonoun-work.worktrees/T-1042-t1042
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
The four review-pattern families `wireframe-review` restored in T-1039 (`evidence-comparison`, `interval-timeline`, `allocation`, `kbd`) are rendered by a headless check the design gate runs: each family's markup from `references/review-patterns.md`, styled by `assets/wireframe.css`, lays out without overflow at 390 px and 1100 px and its owned classes take effect.

## Context
- Scope: `plugins/design/skills/wireframe-review/` (a new `scripts/check-review-patterns.mjs`, fixes to `assets/wireframe.css` or `references/review-patterns.md` if the render finds a defect), a `CHECKS` row in `scripts/check-design.sh`, the wireframe-review row and check list in `plugins/design/AGENTS.md`.
- T-1039 (#166) shipped the families in 1.0.48 checked only as JSON (`check-implementation-ownership.mjs`, `check-corpus-graph.mjs`); nobody has rendered them. The 1.0.48 report lists this as unverified.
- Use headless Chrome with no Playwright import, as `ui-geometry/scripts/check-emit-browser.mjs` does (`findChrome()`, skip with `skip: no chrome` and exit 0 when none is found; honor the CI flags `ui-showcase-bento/scripts/check-fixtures.mjs` `chromeFlags()` adds for `CI`). Take the markup from the fenced HTML in `review-patterns.md` so the guide and the check cannot drift.
- `check-composition-specimens.mjs` is the Playwright precedent for the overflow and anchor asserts; it is in `SKIPS` and must stay there.
- outcome metric: review-pattern families rendered by a gate check, before: 0 of 4.

## Acceptance criteria
- (red) `node scripts/check-review-patterns.mjs` in the skill prints one ok line per family and width and exits 0; a scratch copy of `wireframe.css` with the `interval__fill` rule removed (or the guide's markup for one family emptied) makes it exit 1.
- With `GEOMETRY_CHROME=none` (or the check's own documented override) it prints a skip line and exits 0.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0 and lists the new check as `ok`.

## Outcome

2026-12-15 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ae9333595d57
- Changed: see commits
- Commits: 7f416d6 T-1042: wireframe-review renders the four review-pattern families in headless Chrome; 1b8ca9d T-1042: record lane T-1042-t1042
- Check: 1 (red) check prints one ok line per family and width, exits 0; broken css or emptied markup exits 1: pass
- Check: 2 `GEOMETRY_CHROME=none` prints a skip line and exits 0: pass
- Check: 3 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exits 0 and lists the new check as ok: pass
- Follow-up: note: plugins/design/skills/wireframe-review/scripts/check-review-pattern... -> notes.md
