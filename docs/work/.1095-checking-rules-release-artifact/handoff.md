---
id: T-1095
issue: 270
title: "checking-rules: verify the packaged artifact through installation"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1095-t1095
worktree: ../nonoun-work.worktrees/T-1095-t1095
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`checking-rules` shows how a verifier checks the packaged artifact a project ships, through generation, build, packaging and installation, not only the build tree (#256).

## Context
- Source: issue #256 (P0).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Put each worked example in a `references/` file of the skill and add one pointer line to SKILL.md, so the skill body and the sdlc skill listing stay inside their caps (`scripts/check-packaging.py`). These skills are preloaded into roles: keep the pointer short.
- Examples are synthetic and project-neutral. Name no real product, person or private project.
- Read `plugins/sdlc/AGENTS.md` (Checks) before editing.
- Target: `plugins/sdlc/skills/checking-rules/` (new `references/release-artifact.md`).

## Do
- Add the release example: drift check on tracked generated files before any command rewrites them, archive contents derived from release inputs and compared by membership and bytes, manifest, entry point and version checked, one user-visible action from a clean install, and an install that cannot run marked unverified.
- Include the two fixtures as a worked table: an extra file, and an older bundle under the correct name, each with the check that catches it.

## Acceptance criteria
- `plugins/sdlc/skills/checking-rules/SKILL.md` links `references/release-artifact.md`, and that file covers the drift check order, the archive comparison, both fixtures with their catching check, and the unverified-install rule.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes.
- `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 55c5868b4d0e
- Changed: see commits
- Commits: 65c5df2 T-1095: checking-rules release artifact example; bce0c7f T-1095: record lane T-1095-t1095
- Check: 1 SKILL.md links references/release-artifact.md and the file covers drift order, archive comparison...: pass
- Check: 2 `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` passes: pass
- Check: 3 `python3 plugins/sdlc/scripts/prompt_lint.py` and `python3 scripts/check-packaging.py` pass: pass
- Follow-up: note: criterion 1 is content coverage with no executable check that can... -> notes.md
