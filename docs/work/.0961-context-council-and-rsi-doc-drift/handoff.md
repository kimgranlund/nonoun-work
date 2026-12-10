---
id: T-0961
title: "council-system, council engine spec and rsi README match their sources"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0961-t0961
worktree: ../nonoun-work.worktrees/T-0961-t0961
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The context plugin's council-system skill, the council engine spec and the rsi README state what their own files say.

## Intent
- Do:
- First confirm each item still holds on current main (it was found by the T-0957 triage on 2026-12-10). Drop an item that no longer holds and name the command that showed it; if none holds, report `already-fixed`.
  1. `plugins/context/skills/council-system/SKILL.md:132`: "at a cap" becomes the verdicts `protocol.md:90` names (`capped` or `split`).
  2. `plugins/context/skills/council-system/references/enforcement.md:7`: "last column" becomes the column it means (column 3).
  3. `plugins/context/skills/council-system/SKILL.md:32`: the roster template is a filled example, not "A blank roster".
  4. `docs/specs/council/engine.md:140`: the "two model-only rsi skills" claim matches the lines it cites, or the citation is fixed.
  5. `plugins/rsi/README.md:121` names the hooks file at its present path (`adapters/claude/hooks.json`), and `plugins/rsi/README.md:18-19` installs from `kimgranlund/nonoun-work` as `rsi@nonoun-work` instead of `adiahealth/adia-harness` and `rsi@adia`.
- Non-goals: brand-design and rsi stay separate (no name or link of one in the other's shipped files); no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Found by the T-0957 NOTES.md triage; the item text is in `docs/work/NOTES.md` under its source ticket heading. `plugins/sdlc/AGENTS.md` holds the sdlc rules and checks.
- Related closed tickets: T-0912 (council-system skill), T-0902 and T-0905 (council engine spec), T-0898, T-0899 and T-0904 (rsi plugin and hooks). Read their Outcome before changing the code they touched.

## Acceptance criteria
- Each kept item: the changed line agrees with the file it cites (quote both in the report).
- `grep -n 'adia' plugins/rsi/README.md | grep -v 'v0\.'` prints no install line.
- `cd plugins/context/skills/council-system` has no tests; run `python3 scripts/check-packaging.py` (exit 0) and `git diff --check`.

## Constraints
- No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 316a5116ca1d
- Changed: see commits
- Commits: 5c74c0a T-0961: council-system, council engine spec and rsi README match their sources; 651be29 T-0961: record lane T-0961-t0961
- Check: 1 Each kept item: the changed line agrees with the file it cites: pass
- Check: 2 `grep -n 'adia' plugins/rsi/README.md | grep -v 'v0\.'` prints no install line: pass
- Check: 3 `python3 scripts/check-packaging.py` exit 0 and `git diff --check`: pass
