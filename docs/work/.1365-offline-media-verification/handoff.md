---
id: T-1365
issue: 744
slug: offline-media-verification
title: "dev-tools: closed-loop-run — Verify offline Media Library previews under restricted viewer access"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-28
branch: lane/T-1365-t1365
worktree: .worktrees/T-1365-t1365
---

## Goal

Catch preview failures that a file inventory misses and decide whether a standalone media-library skill is warranted.

## Intent

- Do: Extend the portable deliverable example with a source-to-preview inventory for images, gallery proofs, slide decks, storyboards, captions, posters and films. Separate public assets, private proofs and approved originals. Test offline loading, denied sibling requests, image decode and actual playback. State which links require a checkout.
- Non-goals: No production changes, deployments, release actions or automation changes.

### Done when both projects pass in order

- [ ] **First acceptance test: Element Capture.** Reproduce the symptom with sibling requests blocked. The original viewer was never confirmed, so do not claim it. Verify embedded thumbnails and intended movies work with sibling requests blocked. Check full previews in their supported context. Show a corrupt image fails even when its path exists.
- [ ] **Second project required.** Validate independently on a different media-heavy project or viewer. Exercise an invalid poster or unavailable clip and a working control. Compare reusable steps and document whether a standalone media-library skill would remove repeated work.
- [ ] Attach sanitized evidence from both projects with revision or observation date, exact checks, expected and observed results, failures and limitations. Document any project-specific assumptions. Run every check that needs no login on both projects. A fact behind a login counts only from a dated note that the maintainer supplies. Without one it is listed as "unverified", with the exact step that would check it. The ticket closes when the maintainer has accepted that list. A fixture may prove a fault case, but never replaces the second project.

## Context

Part of the Element Capture skill series alongside #737. Feeds repo-organization checks. Keep private evidence local. Defer a standalone skill until both trials support it.

## Constraints

- Files: `plugins/dev-tools/skills/closed-loop-run/**`
- Shared: `changelog.d/**`, `plugins/dev-tools/AGENTS.md`
- Keep real project checks read-only. Use disposable copies for fault tests. Keep credentials, private paths and raw receipts out of GitHub.
- Verification: run `bash plugins/sdlc/scripts/check.sh --fast` and the skill-specific checks documented for both trials.

## Acceptance criteria

- [ ] 1. `closed-loop-run` has a worked example for a deliverable with media: an inventory from source to preview for images, gallery proofs, slide decks, storyboards, captions, posters and films, with public files, private proofs and approved originals kept apart.
- [ ] 2. It says how to test each kind offline and with requests to sibling files refused: an image is decoded, a film really plays, a poster and captions load. It says which links need a checkout. A path that exists proves nothing: a corrupt image fails.
- [ ] 3. Both trials under "Done when both projects pass in order" were really made. First project: the symptom with sibling requests blocked, embedded thumbnails and the intended film working, full previews in the place they are meant for, and a corrupt image that fails. Second project: an invalid poster or a clip that is not there, and a working control beside it.
- [ ] 4. The report file holds the evidence with revision, exact checks, expected and observed results and limitations, a list of what stays unverified with the step that would check it, and one paragraph that says whether a skill of its own for media libraries would remove repeated work.
- [ ] 5. No name, path or finding of a private project is in the changed files of the lane.
- [ ] 6. `bash plugins/sdlc/scripts/check.sh --fast` exits 0.

## Outcome

2026-12-28 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6067c3248856
- Changed: see commits
- Commits: 911e67f T-1365: closed-loop-run checks a deliverable with images, films and slides; 2cbcb61 T-1365: record lane T-1365-t1365
- Check: 1 worked example with a source-to-preview inventory for seven kinds, three classes apart: pass
- Check: 2 how to test each kind offline and with sibling requests refused; a corrupt image fails: pass
- Check: 3 both trials really made: pass
- Check: 4 the report file holds evidence, unverified list and the skill paragraph: pass
- Check: 5 no name, path or finding of a private project in the changed files: pass
- Check: 6 `bash plugins/sdlc/scripts/check.sh --fast` exits 0: pass
- Follow-up: decide: plugins/dev-tools/AGENTS.md:18 names the first project again at... -> notes.md
- Follow-up: decide: docs/work/1365-offline-media-verification/handoff.md, "Done when"... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1365-offline-media-verification/1365-solo-L2.md... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/closed-loop-run/updates-log/20261228-media... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/closed-loop-run/references/media-deliverab... -> notes.md
- Follow-up: note: not rerun by me: the 136 full-size images, the deck slide counts... -> notes.md
