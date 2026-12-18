---
id: T-1069
issue: 220
title: "brand-design and context descriptions name their near-miss neighbours"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1069-t1069
worktree: ../nonoun-work.worktrees/T-1069-t1069
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Stop the `brand-design` skills and their `context` neighbours from taking each other's requests: each description names the neighbour that owns the near miss, within its first 120 characters where the cut listing still shows it. Context review findings `brand-design` A2 and `context` A2 (`docs/reports/2026-12-17-context-review.md`, Findings table, [V]).

## Context
- Misroutes measured on the clean arm (`docs/reports/2026-12-17-context-review/score.json` `confusions`, `probes.tsv`): `brand-corpus` and `file-brand-corpus` swap both ways; `file-brand` went to `file-brand-corpus`, `brand-corpus` and `context:corpus-kit`; `make-brand-stack` went to `brand-corpus`; `context:council-system` took `brand-design:make-council`; `context:corpus-kit` took `brand-design:file-brand`.
- brand-design and rsi never reference each other; context may name brand-design and the reverse.
- The listing cuts descriptions at about 123 to 134 characters when over budget, so the distinguishing clause goes first. Keep each description under the 1,024-character packaging limit.
- Files: `SKILL.md` front matter of `brand-design` `brand-corpus`, `file-brand-corpus`, `file-brand`, `make-brand-stack`, `make-council`, and `context` `council-system`, `corpus-kit`.
- outcome metric: brand-design clean-arm confusions, before: 13 of 60.

## Acceptance criteria
- For each pair above, each side's description names the other skill (`grep` per file shows it), and the name sits in the first 160 characters of the description.
- `grep -rn 'rsi' plugins/brand-design/skills/*/SKILL.md` prints nothing new.
- `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ffc153183321
- Changed: see commits
- Commits: 190694d T-1069: brand-design and context descriptions name their near-miss neighbours; 0c4c6ae T-1069: record lane T-1069-t1069
- Check: 1 each side names the other, name within first 160 chars of the description: pass
- Check: 2 `grep -rn 'rsi' plugins/brand-design/skills/*/SKILL.md` prints nothing new: pass
- Check: 3 `python3 scripts/check-packaging.py` prints PASS: pass
- Follow-up: decide: plugins/brand-design/skills/make-brand-stack/SKILL.md:4: the... -> notes.md
