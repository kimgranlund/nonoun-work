---
id: T-1115
issue: 306
title: "dev-tools: embedded-app-verify skill"
type: feature        # feature | bug | chore | spike | idea
status: ready       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: [T-1114]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
dev-tools has an `embedded-app-verify` skill: verify editor plugins, embedded widgets and webviews against the host's real frame relationships and message contract (#296).

## Context
- Source: issue #296 (P2).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- A new skill needs a trigger-first description with its main NOT neighbour, `agents/openai.yaml` for Codex, and a row in `plugins/dev-tools/AGENTS.md`. The dev-tools model-visible descriptions must stay under 2,000 characters in total: check with `python3 scripts/context_review.py inventory --out <tmp>`, and shorten the new description, not others, to fit.
- Relates to #289 (T-1114) and #291 (T-1111); evidence reporting follows #257 (T-1096). Name those skills, never link across plugins.

## Do
- Write the skill with direct-child and nested-frame fixtures, showing a parent-only implementation that passes the first and misses an authorized reply in the second.
- Check sender, origin, payload shape and pending operation; ignore unrelated windows, lookalike origins, stale replies and messages after dismissal. Cover resize limits, focus, shortcut ownership, inherited themes, unavailable capabilities, teardown, and that the installed entry point uses the intended resources.
- Report simulated and native evidence apart, with a short installed-host walkthrough and the fixture-only checks marked.

## Acceptance criteria
- `plugins/dev-tools/skills/embedded-app-verify/SKILL.md` exists with `agents/openai.yaml`, and the plugin AGENTS.md lists it.
- The nested-frame fixture shows the parent-only failure (command in the result, or a skip reason without a browser).
- `python3 scripts/context_review.py inventory --out <tmp>` keeps dev-tools under 2,000 description characters.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
