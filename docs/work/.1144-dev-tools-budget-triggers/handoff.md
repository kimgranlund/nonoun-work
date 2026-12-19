---
id: T-1144
issue: 344
title: "dev-tools: raise the description budget to 2,200 and restore triggers"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1144-t1144
worktree: ../nonoun-work.worktrees/T-1144-t1144
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
dev-tools' description budget rises from 2,000 to 2,200 characters, and the room routes two kinds of ask: embedded apps reach `browser-extension-verify`, and the app-as-cli trigger phrases dropped in T-1114 are back.

## Context
- Maintainer decision 2026-12-19: raise the dev-tools budget and do both. The factory picked 2,200 as the new total, enough for both changes with headroom.
- The budget is stated, not enforced in code: `plugins/dev-tools/AGENTS.md` line 19 says "Keep the dev-tools model-visible descriptions under 2,000 characters in total (`scripts/context_review.py inventory`)". Today's total is 1,969.
- `browser-extension-verify`'s description does not mention embedded apps, webviews or iframes, though T-1115 added `references/embedded-frames.md` and frame fixtures to it.
- T-1114 dropped two quoted `Use for` triggers from `app-as-cli`: "audit for a command kernel" and one more; see `docs/work/NOTES.md` (the `app-as-cli/SKILL.md:3` follow-up) and `git show` of the T-1114 commits for the old description.
- Keep each description trigger-first with its main NOT neighbour; descriptions must pass `scripts/check-packaging.py`. Update each skill's `agents/openai.yaml` short description if it mirrors the long one.
- outcome metric: an embedded-app ask names a trigger phrase in `browser-extension-verify`'s description, before: none.

## Acceptance criteria
- `plugins/dev-tools/AGENTS.md` states the 2,200 budget.
- `browser-extension-verify`'s description names embedded apps (host frames, webviews or iframes).
- `app-as-cli`'s description quotes the dropped trigger phrases again.
- `python3 scripts/context_review.py inventory --out <tmp>` shows dev-tools under 2,200 description characters.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 13fd41243a43
- Changed: see commits
- Commits: 8c37099 T-1144: dev-tools budget 2,200; embedded-app and app-as-cli triggers; 785a74b T-1144: record lane T-1144-t1144
- Check: 1 `plugins/dev-tools/AGENTS.md` states the 2,200 budget: pass
- Check: 2 `browser-extension-verify`'s description names embedded apps: pass
- Check: 3 `app-as-cli`'s description quotes the dropped trigger phrases again: pass
- Check: 4 inventory shows dev-tools under 2,200: pass
- Check: 5 check-packaging and git diff --check pass: pass
- Follow-up: note: docs/work/NOTES.md:977 the second dropped quote, "set up this repo... -> notes.md
