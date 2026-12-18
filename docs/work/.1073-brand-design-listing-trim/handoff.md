---
id: T-1073
issue: 224
title: "brand-design skills fit the listing"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1073-t1073
worktree: ../nonoun-work.worktrees/T-1073-t1073
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Bring the `brand-design` plugin's share of the Claude skill listing under 4000 characters, so its descriptions show whole instead of cut. Context review finding A-G1 (`docs/reports/2026-12-17-context-review.md`, Findings table: the listing is 60,075 characters against a 30,000 budget; 72 of 91 marketplace descriptions are cut). This plugin today: 13468 characters over 20 model-visible skills.

## Context
- The maintainer chose on 2026-12-17: hide user-led and reference skills from the model (user-only) and front-load each description's trigger and NOT clause. A user-only skill stays callable by `/name`.
- Mechanics: `disable-model-invocation: true` in the SKILL.md front matter removes the description from the Claude listing. Precedent in this repo: `plugins/rsi/skills/council-convene/` (front matter plus `agents/openai.yaml` for Codex). Follow the same pair so both hosts agree, and keep any check that compares them passing.
- A skill an agent preloads through its `skills:` front matter must keep loading for that agent. Confirm from the Claude Code docs (the `claude-code-guide` agent or the docs pages) before hiding such a skill; if you cannot confirm it, leave that skill visible and say so in the report.
- Trim rule: the first 120 characters say when to use the skill and the main NOT neighbour; drop restated detail the body already holds. Keep the meaning; never drop a NOT clause, shorten it.
- Measure with `python3 scripts/context_review.py inventory --out <scratch>/inv.json` and sum `description_characters` over this plugin's items with `kind` skill and `model_invocable` true.
- Runs after T-1069, T-1070 and T-1071, which edit some of the same descriptions.
- User-only: the user-led procedures `file-brand` ("Always asks which form"), `make-council` and `make-critic`, and the reference packs among `*-facts` and `brand-guidelines` that a maker skill or agent preloads rather than a user calls; decide each from its body. brand-design and rsi never name each other.
- Files: the plugin's `skills/*/SKILL.md` front matter and, for each skill made user-only, its `agents/openai.yaml`.
- outcome metric: model-visible description characters for `brand-design`, before: 13468.

## Acceptance criteria
- The inventory sum of `description_characters` over `brand-design` skills with `model_invocable` true is at most 4000.
- Each skill named above as user-only has `disable-model-invocation: true`; every skill the report does not list as user-only stays model-invocable.
- Every remaining description keeps a NOT clause where it had one (`has_not_clause` in the inventory does not drop for any skill).
- `python3 scripts/check-packaging.py` prints `PASS` and `claude plugin validate .` passes.
- The checks named in `plugins/brand-design/AGENTS.md` pass.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: b8539d9371ef
- Changed: see commits
- Commits: 04fd099 T-1073: brand-design skills fit the listing; 103375f T-1073: record lane T-1073-t1073
- Check: 1 Inventory sum of `description_characters` over `brand-design` skills with `model_invocable` true ...: pass
- Check: 2 Each named user-only skill has `disable-model-invocation: true`; every unlisted skill stays model...: pass
- Check: 3 Every remaining description keeps a NOT clause where it had one: pass
- Check: 4 `python3 scripts/check-packaging.py` prints PASS and `claude plugin validate .` passes: pass
- Check: 5 The checks named in `plugins/brand-design/AGENTS.md` pass: pass
- Follow-up: decide: plugins/brand-design/AGENTS.md:36: the "Differs from source" list... -> notes.md
- Follow-up: decide: plugins/brand-design/skills/make-brand-guidelines/SKILL.md and... -> notes.md
- Follow-up: decide: Handoff Context says the starting total was 13468; base inventory... -> notes.md
