---
id: T-1260
issue: 614
title: "ui-design-system: case differences, duplicate keys and an ungated fixture"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1260-t1260
worktree: ../nonoun-work.worktrees/T-1260-t1260
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-design-system` gives the same answer on every host, names the input that is wrong, and its token fixture and paired check run in the design gate.

## Context
Found in the review of #612 (head `84c846a7c`). Paths are under `plugins/design/skills/ui-design-system/`.

1. `scripts/generate.mjs:270`: an inventory with a JSON key given twice exits 0 and the last one wins.
2. `scripts/generate.mjs:66`: the source path `CONTROLS.css` for a file named `controls.css` passes on a case-insensitive disk and is recorded in that case; it should fail on one that is case-sensitive (not tried there).
3. `scripts/generate.mjs:87`: `discovered: ["Repair"]` stops the run, while `references/sheets.md` tells the reader to investigate case differences; the error does not name the entry.
4. `scripts/check-design.sh` runs only `node --test` for this skill. The 27 fixture checks and `scripts/exercise-contracts.mjs` run nowhere, so a change to `context:agent-contracts` can break the pair unseen.
5. The descriptions in both `plugin.json` files of the design plugin do not name design systems.

## Acceptance criteria

1. An inventory with a repeated key at any depth exits 1 and names the key.
2. A source whose written case differs from the file's name exits 1 and names both, on a case-insensitive disk too.
3. A `discovered` entry in another case or with spaces is reported as a difference in `coverage.json`, or the reference says it is refused; an entry that is refused is named in the error.
4. The design gate runs the fixture checks and the paired check in a disposable copy without install scripts, and prints a named skip when npm cannot fetch the packages. A changed record makes the paired check fail.
5. Both `plugin.json` descriptions name design systems, and `python3 scripts/check-packaging.py`, the skill's `node --test` and `git diff --check` pass.

## Constraints

- Each fix has a test that fails on the present code.
- No new dependency in the generator.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (sonnet) · base: d51fde62a372
- Changed: see commits
- Commits: 045a9e9 T-1260: record lane T-1260-t1260
- Check: 1 An inventory with a repeated key at any depth exits 1 and names the key: pass
- Check: 2 A source whose written case differs from the file's name exits 1 and names both, on a case-insens...: pass
- Check: 3 A `discovered` entry in another case or with spaces is reported as a difference in `coverage.json...: pass
- Check: 4 The design gate runs the fixture checks and the paired check in a disposable copy without install...: pass
- Check: 5 Both `plugin.json` descriptions name design systems, and packaging, the skill's `node --test` and...: pass
- Follow-up: note: plugins/design/skills/ui-design-system/scripts/generate.mjs:64 by... -> notes.md
