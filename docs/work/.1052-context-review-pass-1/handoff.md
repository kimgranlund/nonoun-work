---
id: T-1052
issue: 179
title: "context review pass 1: inventory and routing probes"
type: spike           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1052-t1052
worktree: ../nonoun-work.worktrees/T-1052-t1052
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Run the first pass of the marketplace context review in `docs/planning/marketplace-context-review.md`: the static inventory plus routing and false-fire probes on one model family (Sonnet), and write a scored report. The maintainer chose this scope on 2026-12-17. Ablation runs (B1, B4, B6) and other families are out of scope.

## Context
- Rubrics and method: `docs/planning/marketplace-context-review.md` (rubrics A to D, method steps 1, 2 and 5). Read it whole first.
- Host facts the rubric cites (from the Claude Code docs, checked 2026-12-17): the skill listing budget is 1 percent of the context window and drops descriptions of the least-invoked skills first; `disable-model-invocation: true` removes a description from context; compaction re-attaches the first 5,000 tokens of each skill, 25,000 in all.
- Probe harness facts: `claude -p` takes `--model`, `--tools` (built-in tools; `Skill` alone is enough to see routing), `--output-format stream-json`, `--max-budget-usd`, `--plugin-dir` (load a plugin from this checkout) and `--setting-sources`.
- Two probe arms: `clean` (run from an empty scratch dir with `--setting-sources project` and one `--plugin-dir` per plugin under `plugins/`, so the tree is tested and no personal skill loads) and `as-installed` (the machine's own settings and personal skills, which shows shadows). The first skill a probe invokes is its route; none is a valid answer.
- Probe sets: 3 positive requests per model-invocable skill, written from its description (2) and from a near miss its NOT clause excludes (1, expected route: the named neighbour or none); 30 negative requests, ordinary coding asks where no marketplace skill should load. Store the sets as data next to the harness.
- Cost: run a 5-probe pilot first and record cost per probe from the stream's result line. Stop and report `blocked: budget` when the projected total for both arms passes 40 USD.
- Probes never act: built-in tools limited to `Skill`, one turn, run outside any repo. Post nothing, push nothing, write nothing outside the scratch dir and the records dir.
- outcome metric: false-fire count on the negative set (clean arm), before: unmeasured.

## Acceptance criteria
- `python3 scripts/context_review.py inventory --out .sdlc/runtime/tasks/<this folder>/inventory.json` exits 0, and its item count equals `find plugins -path '*/skills/*/SKILL.md' -o -path 'plugins/*/agents/*.md' | wc -l` plus one entry per plugin hooks file; each item records plugin, kind, characters, model-invocable flag, description characters, emphasis count (NEVER, MUST, capitals), model ids named and other plugins named.
- `python3 scripts/context_review.py selftest` exits 0 and includes a negative control: a fixture skill with a 1,600-character description fails the A-G2 check.
- `probes.jsonl` in the records dir holds one line per probe (arm, set, request, expected, routed skill, cost), with both arms complete or the run stopped by the budget rule.
- `docs/reports/2026-12-17-context-review.md` scores rubrics A, C and D and the static criteria of B per plugin, with A2 and A3 from the probes. Every finding row carries an evidence pointer and [V] or [U]; B1, B4, B6 and C5 are marked `not run`.
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-17 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 31424f46a771
- Changed: see commits
- Commits: 786f4ec T-1052: verifier corrections; redact personal skills from public evidence; 8fa6387 T-1052: context review pass 1 (inventory, probes, report); 6fc6a09 T-1052: record lane T-1052-t1052
- Check: 1 `python3 scripts/context_review.py inventory --out .sdlc/runtime/tasks/<this folder>/inventory.js...: pass
- Check: 2 `python3 scripts/context_review.py selftest` exits 0 and includes a negative control (a 1,600-cha...: pass
- Check: 3 `probes.jsonl` holds one line per probe (arm, set, request, expected, routed skill, cost), both a...: pass
- Check: 4 `docs/reports/2026-12-17-context-review.md` scores rubrics A, C and D and the static criteria of ...: pass
- Check: 5 `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors: pass
- Follow-up: fix-now: docs/reports/2026-12-17-context-review.md:22 says the first 35... -> notes.md
- Follow-up: fix-now: docs/reports/2026-12-17-context-review.md:24 and :167 say 34 probes... -> notes.md
- Follow-up: fix-now: docs/reports/2026-12-17-context-review.md:151 says "the 13 blocking... -> notes.md
- Follow-up: decide: docs/reports/2026-12-17-context-review.md:78 the B table scores... -> notes.md
- Follow-up: decide: docs/reports/2026-12-17-context-review/listing-echo-as-installed.tx... -> notes.md
