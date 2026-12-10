---
id: T-0971
title: "design: fill-worksheet, a worksheet page for facts and short copy that returns feedback JSON"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0971-t0971
worktree: ../nonoun-work.worktrees/T-0971-t0971
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Issue #112: a new `design` skill next to `explore-variants`. A project exports a worksheet spec (JSON); the skill's script builds one self-contained HTML page where a reader approves, edits or writes many small values (facts and short copy, one per field) and copies back one feedback JSON object, the way `explore-variants` does. The issue body is the design: read it in full with `gh issue view 112`.

## Intent
- Do:
  1. `plugins/design/skills/fill-worksheet/`: SKILL.md (when to use it versus `explore-variants`, the rounds loop, how to read the feedback), the build script, a JSON schema for the spec and one for the feedback, the page assets, one made-up demo fixture.
  2. The spec and page follow the issue: `fact` fields offer only sourced candidates plus "write my own" and "don't know yet" (never drafted); `copy` fields get up to three seeds that differ in kind, each marked as a draft, or none with the reason; named dictionaries with autocomplete that keep picked entities by id; rules as data (banned words, regex patterns, length) checked live on the reader's text and the seeds; per-field approve, edit (keeping origin), own value, don't know, drop, note; per-record flag; the overall "what next" and note; Copy feedback JSON in the issue's shape (`skill`, `schema`, `worksheet`, `round`, `entries`, `overall`, `capturedAt`).
  3. Rounds: the SKILL.md says the agent saves each paste as `feedback.round-<n>.json` beside the page, applies it with the project's own tooling, and rebuilds with only open fields (decided ones hidden until asked for).
  4. The feedback module (draft kept in the browser, copy with clipboard fallback, preview): copy it from `explore-variants/assets/` into the new skill, adapted, so each skill stays self-contained; add a note in the new SKILL.md naming the source file it came from. Do not change `explore-variants`.
  5. `scripts/check.mjs` in the style of `explore-variants/scripts/check.mjs`: builds the demo page and, in Chromium and WebKit, checks a fact field has no seeds, a rule failure shows on typed text, an autocomplete pick returns its id, and the copied JSON validates against the feedback schema; with a negative control (a broken rule or a seed on a fact field must fail).
  6. Register the skill: a row in `plugins/design/AGENTS.md`'s skill table (a new line, not the explore-variants row), and wherever `python3 scripts/check-packaging.py` requires (catalogs, README skill lists).
- Non-goals: no project-specific rules or write-back in the skill; no change to `explore-variants`; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- Source: GitHub issue #112 (https://github.com/kimgranlund/nonoun-work/issues/112), filed by the maintainer. Read it with `gh issue view 112`; its text is the request, quoted in Goal above.
- Skill files: `plugins/design/skills/explore-variants/` (SKILL.md, `references/ui.md`, `assets/template.html`, `assets/feedback.js`, `scripts/check.mjs`, `scripts/check.page.html`). Plugin rules and checks: `plugins/design/AGENTS.md`.
- Browser check: Playwright is already installed at `/private/tmp/claude-501/s/979436078817/scratchpad/pw`; run `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/explore-variants` (Chromium and WebKit).
- Four explore-variants tickets run in parallel; this ticket changes no explore-variants file.
- Related closed tickets: T-0951 (Compare fix, issue #110), T-0952 (group control re-read). Read their Outcome before changing the code they touched.

## Acceptance criteria
- `node scripts/check.mjs /private/tmp/claude-501/s/979436078817/scratchpad/pw` inside `plugins/design/skills/fill-worksheet` passes in Chromium and WebKit, and its negative control fails (show the run).
- The demo fixture builds to one self-contained HTML file (no network fetches; show the command).
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- No em dashes. Standard library or Node built-ins only, plus the Playwright the check already uses.

## Outcome

2026-12-10 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 2125890ebe53
- Changed: see commits
- Commits: 6ca4fe6 T-0971: design fill-worksheet skill, a worksheet page for facts and short copy that returns feedback JSON (#112)
- Check: 1 `node scripts/check.mjs <pw>` inside `plugins/design/skills/fill-worksheet` passes in Chromium an...: pass
- Check: 2 Demo fixture builds to one self-contained HTML file, no network fetches: pass
- Check: 3 `python3 scripts/check-packaging.py` exits 0 and `git diff --check` is clean: pass
- Follow-up: note: .sdlc/runtime/tasks/0971-fill-worksheet-skill/0971-solo-L3.md says... -> notes.md
