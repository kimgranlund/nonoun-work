---
id: T-1051
issue: 178
title: "corpus-kit: optional controlled-language lint for governed layers"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1    # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1051-t1051
worktree: ../nonoun-work.worktrees/T-1051-t1051
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`corpus-kit` tells a kit author when and how to add a controlled-language lint to a kit's checks, so a corpus layer whose sentences must have one reading (requirements, policies, decision questions) gets a check that refuses a vague sentence. Today the skill names no such check, and controlled language appears nowhere in it.

## Context
- Asked by the maintainer on 2026-12-17 after confirming that `corpus-kit` uses no controlled natural language (CNL). Inputs are kept as verbatim sources, YAML front matter (`contributors`, `sources`) and a JSON provenance record; the lint, provenance and migrate scripts check only structure.
- The CNL tooling already exists in `context-system`: the statements layer (`references/statements/guide.md`, `patterns.md`), `templates/rules.json`, `templates/vocabulary.json`, `templates/decision-question.rules.json` and `scripts/lint_cnl.py`.
- `corpus-kit/SKILL.md` line 191 already gives vocabulary to `context-system`; the jobs table in area 3 lists the kit's checks (`SKILL.md` around line 107); review checklist K3 covers jobs and checks (`references/review-checklist.md`).
- Dependency closure (K3.2) applies: a kit step that calls `context-system`'s `lint_cnl.py` needs a fallback that runs with the kit alone, for example a vendored copy of the script with its selftest.
- Optional, not a default: a corpus of narrative prose gets no CNL check (`context-system` boundaries: out of scope for narrative prose).
- outcome metric: `grep -c 'lint_cnl' plugins/context/skills/corpus-kit/SKILL.md plugins/context/skills/corpus-kit/references/*.md`, before: 0.

## Acceptance criteria
- `corpus-kit/SKILL.md` area 3 (the jobs table or a line under it) names an optional controlled-statements lint: when to choose it (a layer of governed statements), what carries it (`context-system`'s `rules.json`, `vocabulary.json` and `lint_cnl.py`), and its K3.2 fallback (a vendored copy with its selftest).
- `references/review-checklist.md` gains one item under K2 or K3 that flags a layer declared as governed statements with no CNL lint, and passes a narrative-prose corpus that has none.
- The `context-system` row in `corpus-kit`'s Boundaries section names controlled statements next to vocabulary.
- `python3 scripts/check-packaging.py` from the repository root prints `PASS`, and `claude plugin validate .` passes.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: fa8756bad4fa
- Changed: see commits
- Commits: ab84ed9 T-1051: corpus-kit optional controlled-statements lint; 9b51258 T-1051: record lane T-1051-t1051
- Check: 1 SKILL.md area 3 names an optional controlled-statements lint with when, what carries it, and K3.2...: pass
- Check: 2 review-checklist gains a K3 item flagging governed layer without CNL lint and passing narrative p...: pass
- Check: 3 Boundaries context-system row names controlled statements next to vocabulary: pass
- Check: 4 check-packaging PASS and claude plugin validate passes: pass
