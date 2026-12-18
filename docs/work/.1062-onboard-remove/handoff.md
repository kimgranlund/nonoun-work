---
id: T-1062
issue: 213
title: "onboard.py remove takes out what setup added"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1062-t1062
worktree: ../nonoun-work.worktrees/T-1062-t1062
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Add `onboard.py remove`, which takes out what `onboard.py setup` added to a repository and leaves the repository's own text byte for byte. Context review finding D2 (`docs/reports/2026-12-17-context-review.md`, Findings table, `sdlc` D2, [V]).

## Context
- `onboard.py` has `setup`, `check`, `migrate-context` and `selftest` (`plugins/sdlc/scripts/onboard.py` near line 4755) and no remove step. A consumer who drops the plugin must hand-edit the managed blocks out.
- Scope of `remove`: strip each `<!-- sdlc:managed:start ... -->` to `<!-- sdlc:managed:end -->` block and the `<!-- sdlc:routes:start ... -->` block from the files setup manages; delete a file setup created only when nothing but whitespace remains after stripping. Never touch ticket folders, `docs/` content outside those blocks, `.sdlc/config`, or git-ignored runtime folders.
- A dry run by default that prints one line per file and action; `--yes` writes. A malformed block (unbalanced markers) is reported and that file is left unchanged.
- Document it where `setup` is documented: the `sdlc:onboard` skill and the onboard entry of `docs/references/sdlc-internals.md`.
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/skills/onboard/SKILL.md`, `docs/references/sdlc-internals.md`.
- outcome metric: review criterion D2, before: fail.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/onboard.py selftest` exits 0 and includes: a fixture with user text in `AGENTS.md` runs `setup --yes` then `remove --yes`, and every file's bytes equal the pre-setup bytes (files setup created are gone).
- A negative control in the selftest: a fixture with one unbalanced managed marker reports the file and leaves it byte-identical.
- `remove` without `--yes` writes nothing (the selftest compares the tree before and after).
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 69c6ed69b713
- Changed: see commits
- Commits: 67abfae T-1062: onboard.py remove takes out what setup added
- Check: 1 selftest exits 0 with a setup-then-remove fixture restoring bytes: pass
- Check: 2 negative control, unbalanced marker leaves file byte-identical: pass
- Check: 3 remove without --yes writes nothing: pass
- Check: 4 docs_check reports 0 errors: pass
- Check: 5 check.sh --changed exits 0: pass
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:4693 and the selftest: the fixture... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:2685: a doubled blank line before... -> notes.md
