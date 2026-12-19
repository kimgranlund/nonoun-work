---
id: T-1114
issue: 305
title: "dev-tools: browser-extension-verify skill"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1114-t1114
worktree: ../nonoun-work.worktrees/T-1114-t1114
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
dev-tools has a `browser-extension-verify` skill: verify an installed extension in a real Chromium, from toolbar invocation to exported bytes (#289).

## Context
- Source: issue #289 (P0). It measured a case where Playwright's page screenshot hid a device-scale difference that `chrome.tabs.captureVisibleTab` showed.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- A new skill needs a trigger-first description with its main NOT neighbour, `agents/openai.yaml` for Codex, and a row in `plugins/dev-tools/AGENTS.md`. The dev-tools model-visible descriptions must stay under 2,000 characters in total: check with `python3 scripts/context_review.py inventory --out <tmp>`, and shorten descriptions to fit (replan 2026-12-19: other dev-tools descriptions may be shortened too, since 33 free characters cannot hold a new one, but each keeps its main trigger phrases and names its NOT neighbours by skill id).
- Relates to #256 and #257 (T-1095, T-1096): name those skills, never link across plugins.

## Do
- Write the skill and a runnable Chromium example: an isolated persistent profile, the production build loaded, waiting for its service worker and action listener, cleanup after failure; a toolbar invocation on the intended tab; a closed shadow tree observed; real keyboard or pointer input.
- Record browser version, launch options, CSS viewport, reported scale and decoded bitmap size, with a case where assuming DPR gives a wrong crop. Check clipboard and download contents with synthetic data; keep pre-granted access, simulated denial and real prompt checks apart; keep test overrides out of the shipping manifest.
- The example finds Chrome or Playwright the way `design`'s checks do and prints `skip` without one.
- Replan (2026-12-19, after verifier L3 fail): a new model-invocable skill needs its probes in `scripts/context_review_probes.json`: two positive probes and one near-miss for `dev-tools:browser-extension-verify` in the file's existing shape, the negative set unchanged, ids unique. Re-check the probes of every skill whose description was shortened (for example `dev-tools.app-as-cli.n1` expects `dev-tools:author-cross-harness-plugins` by id).

## Acceptance criteria
- `plugins/dev-tools/skills/browser-extension-verify/SKILL.md` exists with `agents/openai.yaml`, and the plugin AGENTS.md lists it.
- The example's command is in the result and either runs (with the DPR crop case failing as intended) or prints its skip reason.
- `python3 scripts/context_review.py inventory --out <tmp>` keeps dev-tools under 2,000 description characters.
- `python3 scripts/context_review.py selftest` exits 0.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 66a06f961f2a
- Changed: see commits
- Commits: cce2343 T-1114: browser-extension-verify probes; restore trimmed description ids and triggers; 1ccb903 T-1114: replan after verifier fail (probes, selftest criterion, description trims); 6995bf4 T-1114: record lane T-1114-t1114
- Check: 1 `plugins/dev-tools/skills/browser-extension-verify/SKILL.md` exists with `agents/openai.yaml`, an...: pass
- Check: 2 The example's command is in the result and either runs (with the DPR crop case failing as intende...: pass
- Check: 3 `python3 scripts/context_review.py inventory --out <tmp>` keeps dev-tools under 2,000 description...: pass
- Check: 4 `python3 scripts/context_review.py selftest` exits 0: pass
- Check: 5 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: plugins/dev-tools/skills/app-as-cli/SKILL.md:3 NOT neighbours by... -> notes.md
- Follow-up: decide: plugins/dev-tools/skills/app-as-cli/SKILL.md:3 main trigger... -> notes.md
- Follow-up: note: plan gates on issue #305 are read here as the header line and the... -> notes.md
- Follow-up: note: plan gate "Independent verification required", met... -> notes.md
- Follow-up: note: plan gate "Run the example in a real browser and record its exact... -> notes.md
- Follow-up: note: plan gate "Show that the DPR-based crop fails and the measured crop... -> notes.md
- Follow-up: note: plan gate "Separate pre-granted access, simulated denial and an... -> notes.md
- Follow-up: note: plan gate "If unavailable, print a skip reason and the outstanding... -> notes.md
- Follow-up: decide: plan gate "Keep the combined dev-tools descriptions under 2,000... -> notes.md
- Follow-up: note: plan gate, the command block inventory, check-packaging.py, git... -> notes.md
- Follow-up: note: plan gate "Record the command, failing control, passing result and... -> notes.md
- Follow-up: note: plan gate "Preserve the ticket's existing acceptance criteria"... -> notes.md
- Follow-up: note: added check 1 real browser; command, browser version, loaded build... -> notes.md
- Follow-up: decide: added check 2 skip reported as unverified; outstanding command and... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/browser-extension-verify/SKILL.md:95 names... -> notes.md
- Follow-up: note: plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mj... -> notes.md
- Follow-up: note: scripts/context_review.py:361 inventory returns 0 whatever the... -> notes.md
- Follow-up: note: scripts/context_review_probes.json:1546 routing is unmeasured: no... -> notes.md
- Follow-up: note: scripts/context_review_probes.json:2 the about line says the probes... -> notes.md
