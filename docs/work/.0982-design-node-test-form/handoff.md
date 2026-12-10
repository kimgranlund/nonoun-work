---
id: T-0982
title: "ui-interaction-dev and ui-showcase-bento SKILL.md give a test command that runs on Node 24"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0982-t0982
worktree: ../nonoun-work.worktrees/T-0982-t0982
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
ui-interaction-dev and ui-showcase-bento SKILL.md give a test command that runs on Node 24.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Both SKILL.md files say `node --test scripts/`, which exits 1 on Node 24; change them to the form `plugins/design/AGENTS.md` names (`node --test`), and fix the sentence at `plugins/design/AGENTS.md:63` that says their SKILL.md uses the failing form; record the change in that file's differs-from-source notes if the skills are synced from a source.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0853, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > plugins/design/skills/ui-interaction-dev/SKILL.md and ui-showcase-bento/SKILL.md: note: say `node --test scripts/`, which exits 1 on Node 24; plain `node --test` is green; imported text left as authored, the builder named the working form in AGENTS.md.
- Related closed ticket: T-0853. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- `node --test` exits 0 inside `plugins/design/skills/ui-interaction-dev` and inside `plugins/design/skills/ui-showcase-bento`; `grep -rn "node --test scripts/" plugins/design` prints nothing.
- The changed lines agree with the code or file they describe (quote both in the report).
- `python3 scripts/check-packaging.py` exits 0 and `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors; `git diff --check` is clean.

## Constraints
- Docs only. No em dashes.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 4f943f139f79
- Changed: see commits
- Commits: 2c434f6 T-0982: node --test form for design skills; 2e76327 T-0982: record lane T-0982-t0982
- Check: 1 `node --test` exits 0 in ui-interaction-dev and ui-showcase-bento; grep for `node --test scripts/...: pass
- Check: 2 Changed lines agree with what they describe: pass
- Check: 3 check-packaging exits 0, docs_check 0 errors, `git diff --check` clean: pass
- Follow-up: note: plugins/design/AGENTS.md:10 the ui-geometry row is synced from... -> notes.md
