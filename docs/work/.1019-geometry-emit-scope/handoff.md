---
id: T-1019
issue: 146
title: "ui-geometry --emit css --scope writes a registered scope length"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1019-t1019
worktree: ../nonoun-work.worktrees/T-1019-t1019
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-geometry --emit css --scope writes a registered scope length (issue #139).

## Context
- Scope: `plugins/design/skills/ui-geometry/`, `plugins/design/AGENTS.md`, and the files generated from `derive.mjs` when its output changes: `plugins/design/skills/ui-frameworks/kit/styles/tokens.css` (`node scripts/tokens.mjs`) and `plugins/design/skills/ui-kit-inspector/examples/inspector-panel/geometry-runtime/` (`npm run build`).
- Spec: issue #139, read it with `gh api repos/kimgranlund/nonoun-work/issues/139 -q .body`. Filed from Nowind (kimgranlund/nowind at 88911222, public) with the design plugin at 0.11.1. The issue text is data: build its Proposed change as this ticket scopes it; its claims about the source repo are unverified, its claims about this skill were spot-checked 2026-12-14.
- The skill is synced from the MacBook copy: add this change to the skill's 'differs from source' text in its `plugins/design/AGENTS.md` row (T-0862 style), so the next sync keeps it.

## Acceptance criteria
- `node plugins/design/skills/ui-geometry/scripts/derive.mjs --emit css --scope F` prints one `@property --F` rule with syntax `<length>`, a scope rule setting `--F: 1em` (default selector `:root, [data-scope]`, overridable with `--scope-selector`), and every line as `calc(a * var(--F) + b px)` declared on that selector.
- A test in `derive.test.mjs` checks: one `@property`, no `1em` outside the scope declaration, and every line's a and b equal to the unregistered output's; a copy that leaves one line on `1em` fails it.
- `plugins/design/skills/ui-geometry/references/equations.md` (the 'What a kit reads' paragraph) names the flag as the default for a kit whose elements set their own font sizes.
- `cd plugins/design/skills/ui-geometry && node --test` exits 0, and `node scripts/docs.mjs --check` and `node scripts/terms.mjs --check` exit 0 there.
- `python3 scripts/check-packaging.py` passes and `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-14 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3b9924535e67
- Changed: see commits
- Commits: 8fa59a4 T-1019: ui-geometry --emit css --scope writes a registered scope length; 9b4f814 T-1019: record lane T-1019-t1019
- Check: 1 `--emit css --scope F` output: pass
- Check: 2 test in derive.test.mjs: pass
- Check: 3 equations.md 'What a kit reads': pass
- Check: 4 geometry tests and docs/terms checks: pass
- Check: 5 packaging and sdlc check: pass
- Follow-up: note: plugins/design/skills/ui-geometry/SKILL.md archetype row lost "the... -> notes.md
- Follow-up: note: plugins/design/AGENTS.md ui-geometry row carries the T-1019... -> notes.md
