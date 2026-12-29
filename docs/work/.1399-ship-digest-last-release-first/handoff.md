---
id: T-1399
issue: 781
title: "design: ship-digest opens with the last release and keeps its answers"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-29
branch: lane/T-1399-t1399
worktree: .worktrees/T-1399-t1399
---

## Goal
A page made by `ship-digest` answers in a few minutes what shipped last, whether it worked, and what still needs the reader.

## Intent
- Do: give the page the order that the maintainer chose, one address per release and learning, and answers that survive when the page grows.
- Non-goals: collecting new data by another way than `digest.py`; filing tickets from the page; one table, four answers or one timeline as the opening (explored, not chosen).
- Done when: the criteria below hold.

## Context
The maintainer compared five openings on 2026-12-27 and chose: the last release first, then the open learnings with an answer in place, then the trend. His page "What shipped" has that layout since then. It fell from 22 screens to 7 on a desktop and from 45 to 11 on a phone, with 34 releases.
Six reviews of the old layout found: one word, "unverified", covered three facts; bars were cut, so 49 tickets looked like 15; two measures were both called CI time; a missing cost was printed as $0.00; and saved answers hang on the dates of the period, so a page that grows loses them.
Build it after the release 1.0.96.

## Acceptance criteria
- [ ] 1. The page opens with the newest release: result of each check it knows, what to do, what is not tested yet, known limits, what changed, and one line each for the two releases before. A part without data says so in one line. The headline names a failed check when there is one.
- [ ] 2. Open learnings come second, newest first, whatever the period, each with cause, next step, age and three answers: ask for a ticket, no action needed, no answer yet. The last one takes an answer back.
- [ ] 3. Answers are saved under a name that does not change with the period. A test builds the page twice, the second time with one more release, and finds the answers again. Answers of the old kind are offered and not lost.
- [ ] 4. One copy button stands at the end of the open learnings. After copying, the page says that nothing is filed yet. With no answer it says that there is nothing to copy.
- [ ] 5. The trend shows every release on one scale: cost per ticket, release CI from start to end, and tickets by plugin. A release without a cost is a gap, left out of the average, and named.
- [ ] 6. The last ten releases have one row each with their time on one axis. Older releases, the other learnings and the flow diagram open on a click.
- [ ] 7. Each release and each learning has an address of letters, digits and hyphens. Opening it opens the closed part, shows the entry and moves the focus there. No inner link leads nowhere.
- [ ] 8. On 390 px the page never scrolls sideways and shows the newest release without a side scroll. Only the opened flow may.
- [ ] 9. The words follow one list in the skill: not tested yet, no independent check, not confirmed, partly fixed, no action needed, cost not recorded. "CI passed" is never written as "it worked".
- [ ] 10. The JSON contract changes by addition only, and an older JSON still builds. A test shows it with the two samples.

## Constraints
- The parts between the `page-kit` marks stay generated. Fix them in `plugins/design/shared/page-kit/`.
- `references/digest.schema.json` is the home of the contract. The copy for sdlc is written by `scripts/schema-copy.mjs`.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ship-digest/**`, `docs/specs/ship-digest.md`, `plugins/sdlc/scripts/digest.py`, `plugins/sdlc/scripts/fixtures/digest.schema.json`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-29 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: a0b7554e6106
- Changed: see commits
- Commits: 54b28aa T-1399: a pipe in a report row cannot hide a failed check; 809497d T-1399: ship-digest opens with the newest release and keeps answers across periods
- Check: 1 The page opens with the newest release, with its checks, parts and two releases before, and the h...: pass
- Check: 2 Open learnings second, newest first, with cause, next step, age and three answers: pass
- Check: 3 Answers saved under a name that does not change with the period, old answers offered and not lost: pass
- Check: 4 One copy button at the end of the open learnings, with its two messages: pass
- Check: 5 Trend shows every release on one scale, a release without a cost is a gap: pass
- Check: 6 Last ten releases one row each, the rest opens on a click: pass
- Check: 7 Addresses of letters, digits and hyphens that open, show and focus; no dead inner link: pass
- Check: 8 390 px with no sideways scroll: pass
- Check: 9 Words follow the list in the skill, "CI passed" never written as "it worked": pass
- Check: 10 Contract changes by addition only, older JSON builds, shown with the two samples: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: check.mjs as main has it tests the old page, so it refuses in its two runs (ship-digest and @digest-day) and nothing else does: 135 jobs and the 9 other design checks pass. The removed cases belong to page parts that are gone or stand in the new check under new names (#432, #433, #441, #592, the CLI and the refused clipboard). The new check has 361 lines ok with 294 controls in Chromium and WebKit at the review commit; six rules removed by the verifier each went red: plugins/design/skills/ship-digest/scripts/check.mjs: checks of removed page parts are gone (cards per group cap, CI wall time tile of T-1294, week clock axis, every wide diagram scrolls, shared-issue and partial totals of #441 and #432), and the browser check that every page link is in the input JSON is gone (a Node link check remains).
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: check.mjs as main has it tests the old page, so it refuses in its two runs (ship-digest and @digest-day) and nothing else does: 135 jobs and the 9 other design checks pass. The removed cases belong to page parts that are gone or stand in the new check under new names (#432, #433, #441, #592, the CLI and the refused clipboard). The new check has 361 lines ok with 294 controls in Chromium and WebKit at the review commit; six rules removed by the verifier each went red: plugins/sdlc/scripts/digest.py: the learning shape check now accepts an optional `next` key.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: check.mjs as main has it tests the old page, so it refuses in its two runs (ship-digest and @digest-day) and nothing else does: 135 jobs and the 9 other design checks pass. The removed cases belong to page parts that are gone or stand in the new check under new names (#432, #433, #441, #592, the CLI and the refused clipboard). The new check has 361 lines ok with 294 controls in Chromium and WebKit at the review commit; six rules removed by the verifier each went red: gate files: plugins/design/skills/ship-digest/scripts/check.mjs: main's own checks refused the change
- Follow-up: decide: plugins/sdlc/scripts/digest.py:117 cells treats a pipe in a code... -> notes.md
- Follow-up: decide: plugins/design/skills/ship-digest/scripts/build.mjs headline: an... -> notes.md
- Follow-up: decide: plugins/design/skills/ship-digest/references/digest.schema.json... -> notes.md
- Follow-up: decide: plugins/design/skills/ship-digest/SKILL.md: "whatever the period"... -> notes.md
- Follow-up: fix-now: plugins/design/AGENTS.md:26 still describes the old page; the... -> notes.md
- Follow-up: note: scripts/check-design-browser.sh: ship-digest's browser half is in... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh: neither round 2 of the builder nor... -> notes.md
