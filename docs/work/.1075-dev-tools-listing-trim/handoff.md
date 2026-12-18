---
id: T-1075
issue: 226
title: "dev-tools skills fit the listing; macos-build-and-verify user-only"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1075-t1075
worktree: ../nonoun-work.worktrees/T-1075-t1075
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Bring the `dev-tools` plugin's share of the Claude skill listing under 2000 characters, so its descriptions show whole instead of cut. Context review finding A-G1 (`docs/reports/2026-12-17-context-review.md`, Findings table: the listing is 60,075 characters against a 30,000 budget; 72 of 91 marketplace descriptions are cut). This plugin today: 4872 characters over 9 model-visible skills.

## Context
- The maintainer chose on 2026-12-17: hide user-led and reference skills from the model (user-only) and front-load each description's trigger and NOT clause. A user-only skill stays callable by `/name`.
- Mechanics: `disable-model-invocation: true` in the SKILL.md front matter removes the description from the Claude listing. Precedent in this repo: `plugins/rsi/skills/council-convene/` (front matter plus `agents/openai.yaml` for Codex). Follow the same pair so both hosts agree, and keep any check that compares them passing.
- A skill an agent preloads through its `skills:` front matter must keep loading for that agent. Confirm from the Claude Code docs (the `claude-code-guide` agent or the docs pages) before hiding such a skill; if you cannot confirm it, leave that skill visible and say so in the report.
- Trim rule: the first 120 characters say when to use the skill and the main NOT neighbour; drop restated detail the body already holds. Keep the meaning; never drop a NOT clause, shorten it.
- Measure with `python3 scripts/context_review.py inventory --out <scratch>/inv.json` and sum `description_characters` over this plugin's items with `kind` skill and `model_invocable` true.
- Runs after T-1069, T-1070 and T-1071, which edit some of the same descriptions.
- User-only: `macos-build-and-verify` (it serves one project at a fixed path; maintainer decision 2026-12-17). Trim the rest.
- Files: the plugin's `skills/*/SKILL.md` front matter and, for each skill made user-only, its `agents/openai.yaml`.
- outcome metric: model-visible description characters for `dev-tools`, before: 4872.

## Acceptance criteria
- The inventory sum of `description_characters` over `dev-tools` skills with `model_invocable` true is at most 2000.
- Each skill named above as user-only has `disable-model-invocation: true`; every skill the report does not list as user-only stays model-invocable.
- Every remaining description keeps a NOT clause where it had one (`has_not_clause` in the inventory does not drop for any skill).
- `python3 scripts/check-packaging.py` prints `PASS` and `claude plugin validate .` passes.
- The checks named in `plugins/dev-tools/AGENTS.md` pass.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 7f360eb0638d
- Changed: see commits
- Commits: c5c31ec T-1075: dev-tools skills fit the listing; macos-build-and-verify user-only; a42a694 T-1075: record lane T-1075-t1075
- Check: 1 Sum of description_characters over model-invocable dev-tools skills at most 2000: pass
- Check: 2 macos-build-and-verify user-only, all others stay model-invocable: pass
- Check: 3 has_not_clause does not drop for any skill: pass
- Check: 4 check-packaging prints PASS and claude plugin validate passes: pass
- Check: 5 Checks named in plugins/dev-tools/AGENTS.md pass: pass
