---
id: T-1163
issue: 363
title: "feature: sdlc: onboard writes the talk block into the root AGENTS.md"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1163-t1163
worktree: ../nonoun-work.worktrees/T-1163-t1163
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Every main session in a repository that ran `onboard.py setup` talks in the sdlc format, whatever its session agent or host, while role sub-agents keep their own report formats.

## Context
The talk block (the 12 rules between `<!-- sdlc:talk:start -->` and `<!-- sdlc:talk:end -->` in `plugins/sdlc/output-styles/sdlc-feed.md`) reaches only the `factory`, `hybrid` and `live` session agents (byte-for-byte copies checked by `check.py` item 62) and sessions that pick the `sdlc-feed` output style. Any other agent, a plain session, and Codex without an sdlc agent miss it. The maintainer decided (2026-12-19) that every session in an onboarded repo gets it, through onboard's managed root `AGENTS.md` block, which Claude loads through `CLAUDE.md` and Codex reads directly.

Constraints settled before planning:
- Role sub-agents (builder, verifier, solo and the rest) also read the root `AGENTS.md`, and `results.py validate` parses their reports. Onboard's wrapper text, outside the talk markers, states that the rules cover the main session's chat with the user only, never role reports, handoffs or files.
- `ROOT_CONTEXT_TEMPLATE` and `ROOT_TYPED_TEMPLATE` derive from `ROOT_AGENTS_TEMPLATE` by `.replace`. Follow the T-1060 precedent: add the block to the typed template only and bump `TYPED_VERSION` from 4 to 5.
- One source: either onboard reads the block from `sdlc-feed.md` when it renders, or it embeds a copy that `check.py` item 62 compares byte for byte. Read how `onboard.py check` decides `current` and pick one; state the choice in the report.
- Check whether onboard or `docs_check.py` caps the root block or root `AGENTS.md` length; the block adds about 16 lines per consumer.
- Out of scope: shipping the per-emoji example lines (a separate ticket), the status format (`/board` stays), a SessionStart hook.

Outcome metric: session types that receive the talk block in an onboarded repo, before: 3 session agents plus opt-in output style; after: every main session on Claude and Codex.

Files: `AGENTS.md` (the root block refresh to template 5 that criterion 5 requires)

## Acceptance criteria
- [ ] `onboard.py setup` on a typed repo writes a template 5 root block holding the talk block byte for byte from `sdlc-feed.md`, plus the main-session-only scope sentence outside the markers.
- [ ] A drifted copy fails a check: `check.py` (or `onboard.py check`) reports it, shown with a negative control.
- [ ] `onboard.py selftest` covers a v4 root block refreshing to v5 and a hand-edited block left unchanged.
- [ ] A role run in a tree whose root `AGENTS.md` has the new block still writes a report that `results.py validate` accepts and ends with its single status line: the ticket's own verifier, run after the lane's `AGENTS.md` is refreshed, is that proof on Claude. Codex stays unverified.
- [ ] Same-change repairs: this repository's root `AGENTS.md` refreshed to template 5 with `onboard.py setup`; `plugins/sdlc/AGENTS.md` line 14 and `docs/specs/repo-onboarding/` updated; a `CHANGELOG.md` Unreleased line with an upgrade note telling consumers to rerun `onboard.py setup`.
- [ ] `bash plugins/sdlc/scripts/check.sh --changed` passes in the lane.

## Outcome

2026-12-19 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: bcb3b72362fa
- Changed: see commits
- Commits: dc87263 T-1163: feature: sdlc: onboard writes the talk block into the root AGENTS.md; 04782eb T-1163: onboard writes the talk block into the root AGENTS.md; f34b258 T-1163: skips.md matches the lane (drop a duplicate lane line); 652fcdd T-1163: record lane T-1163-t1163
- Check: 1 `onboard.py setup` on a typed repo writes a template 5 root block with the talk block byte for by...: pass
- Check: 2 A drifted copy fails a check, with a negative control: pass
- Check: 3 `onboard.py selftest` covers a v4 root block refreshing to v5 and a hand-edited block left unchanged: pass
- Check: 5 Same-change repairs: pass
- Check: 6 `bash plugins/sdlc/scripts/check.sh --changed` passes in the lane: pass
- Follow-up: note: AGENTS.md is now 67 lines, over onboard's 60-line target... -> notes.md
- Follow-up: note: the one-source choice is an embedded copy checked by item 62, not a... -> notes.md
