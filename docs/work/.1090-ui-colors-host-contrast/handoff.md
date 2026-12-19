---
id: T-1090
issue: 251
title: "ui-colors: contrast against light and dark hosts"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1090-t1090
worktree: ../nonoun-work.worktrees/T-1090-t1090
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-colors` guides a rendered contrast check against light and dark hosts, so a panel whose palette passes cannot vanish on a host that paints the other scheme (#244).

## Context
- Source: issue #244.
- The source issue is a spec written by the maintainer: read it in full with `gh issue view <n>`. Treat its acceptance checks as the intent; the criteria below are what this ticket must show.
- `ui-geometry`, `ui-colors`, `ui-interaction-dev` and `explore-variants` are synced from a MacBook source. A local change must be named in that skill's row of `plugins/design/AGENTS.md` ("differs from source ... keep it on the next sync"), as earlier tickets did.
- Checks for design are in `plugins/design/AGENTS.md`, section Checks.
- Target: `plugins/design/skills/ui-colors/SKILL.md` application guidance (or a reference it links), plus a link from `wireframe-review` where embedded surfaces are evaluated.

## Do
- Add the guidance: host background and component scheme as independent inputs, an explicit foreground and background per opaque surface, full owned area including sticky regions and gutters, transparent artwork kept apart.
- Add the four-combination check (light and dark host by light and dark panel) as a runnable fixture where the skill's tooling allows, with the transparent-panel negative control that must fail.

## Acceptance criteria
- `grep -n -i 'host' plugins/design/skills/ui-colors/SKILL.md` reaches the new guidance or its reference.
- The four combinations and the transparent-panel negative control are stated, and run if a fixture was added (its command is in the result).
- `(cd plugins/design/skills/ui-colors && node scripts/check.mjs)` passes.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` pass.
- The `ui-colors` row of `plugins/design/AGENTS.md` names this change.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f6e09a1b8a26
- Changed: see commits
- Commits: d87db71 T-1090: ui-colors contrast against light and dark hosts; 239efa1 T-1090: record lane T-1090-t1090
- Check: 1 `grep -n -i 'host' plugins/design/skills/ui-colors/SKILL.md` reaches the new guidance: pass
- Check: 2 Four combinations and the transparent-panel negative control are stated and run: pass
- Check: 3 `(cd plugins/design/skills/ui-colors && node scripts/check.mjs)` passes: pass
- Check: 4 `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` and `python3 scripts/check-packaging.py` ...: pass
- Check: 5 The `ui-colors` row of `plugins/design/AGENTS.md` names this change: pass
- Follow-up: note: check.mjs covers contrast arithmetic only system.md says so; the... -> notes.md
