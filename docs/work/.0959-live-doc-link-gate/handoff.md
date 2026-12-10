---
id: T-0959
title: "Link checks cover live docs only and block; .sdlc leftovers cleared"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0959-t0959
worktree: ../nonoun-work.worktrees/T-0959-t0959
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A broken link in a live document fails a check, while history (closed ticket folders, dated reports) no longer floods the output; and stale files that no one reads are gone from `.sdlc/`.

## Intent
- Do:
- First, confirm each finding below still holds on current main (the maintainer warns much may be stale after recent work). Drop any finding that no longer holds and say so in the report with the command that showed it; if none holds, report `already-fixed` with that evidence and change nothing.
  1. Fix the broken links in live docs that `python3 plugins/sdlc/scripts/docs_check.py` reports as D-10 outside `docs/reports/` and outside closed `docs/work/.NNNN-*` folders (for example `docs/specs/generative-constructs/` links into a sibling repo: make them plain text or a code span, not a link).
  2. Make D-10 an error for live docs only (not `docs/reports/`, not closed `.NNNN-*` ticket folders), with a selftest case and a negative control, so `docs_check.py` and the check that runs it fail on a new broken live link.
  3. Add `python3 -B scripts/refresh_profile.py --root . --profile profile.json --check` for `plugins/context/skills/context-system` to the context plugin's checks where its tests already run in `check.sh`, if that job exists; else report where it would go.
  4. Remove git-ignored leftovers at the top of `.sdlc/` that no current script reads: the old `.01xx-*`..`.05xx-*` task folders, `fleet-retro-*`, `verify-*`, `release-0.19.0`, `release-0.20.0`, `codex-*`, `dogfood`, `merge-tickets-23`, `plan-reliability-docs`, `.DS_Store`. First grep `plugins/` for each name; keep anything referenced. Never touch `runtime/` or `messages/`.
- Non-goals: no change to closed ticket folders or reports; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- `plugins/sdlc/AGENTS.md`; `plugins/sdlc/scripts/docs_check.py`; `plugins/sdlc/scripts/check.sh`; `plugins/context/AGENTS.md`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/docs_check.py` exits 0 with no D-10 line outside `docs/reports/` and `docs/work/.` folders.
- A planted broken link in a scratch copy of a live doc makes `docs_check.py` exit non-zero (show the run), and the docs_check selftest passes.
- `git status --short --ignored .sdlc | grep -v -e runtime -e messages` lists none of the removed names.
- `bash plugins/sdlc/scripts/check.sh --changed` passes; `git diff --check` is clean.

## Constraints
- No em dashes. Removing ignored files is local only; nothing tracked is deleted outside the listed live-doc link fixes.

## Outcome

2026-12-10 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 0f219c2efa59
- Changed: see commits
- Commits: 37205d3 T-0959: docs_check reads links outside code spans and can raise live-doc D-10 to an error; this repo opts in; 0ffd517 T-0959: record lane T-0959-t0959
- Check: 1 `docs_check.py` exits 0 with no D-10 line outside `docs/reports/` and `docs/work/.` folders: pass
- Check: 2 Planted broken link makes `docs_check.py` fail, and the selftest passes: pass
- Check: 3 `git status --short --ignored .sdlc | grep -v -e runtime -e messages` lists none of the removed n...: pass
- Check: 4 `check.sh --changed` passes and `git diff --check` is clean: pass
- Follow-up: note: .sdlc/.codex-scout-luna in the main checkout was kept although the... -> notes.md
- Follow-up: note: item 3 refresh_profile check was not added; the builder reported no... -> notes.md
