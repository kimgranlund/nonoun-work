---
id: T-1203
issue: 538
title: "design: G8 Keep exploration previews, control checks and feedback decisions consistent"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1203-t1203
worktree: ../nonoun-work.worktrees/T-1203-t1203
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Preserve live variant styling in Compare, detect visible control responses and carry reviewer choices faithfully through revision changes and interpretation.

## Context
Sources: #410, #411, #412, #418

Chromium 161 exposed mismatches between the displayed specimen and its checks, and between saved feedback and the decision a reader sees. The existing Playwright checks already exercise shared controls, Compare and held answers.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #410 Use the CSS and markup in #410 Steps to reproduce with the feedback assets. Measure both buttons before natural Compare, inside it and after Escape.
- #411 Inline the assets into #411’s review.html. Toggle theme and run `node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" --page review.html`. Repeat with `data-fb-ignores="theme"` on A.
- #412 Follow #412 Steps to reproduce with Layout under Works and Color under Does not. Compare the exported variant and an untouched form with Reading the feedback step 2 and `filled` in `assets/feedback.js`.
- #418 Follow #418 Steps to reproduce on one intercepted origin and path. Pick A and C, bump only A to revision 2, select B and apply A’s held answer.

## Expected
- #410 The documented variant selector and inherited tokens continue to style the same live stage throughout Compare.
- #411 Only B ignores theme. A visible CSS-only change counts, while scrolling or metadata alone does not.
- #412 Summarize Layout as working and Color as failing, leave the verdict open and ask only for the missing pick.
- #418 Apply gives A revision 2 the guide win, demotes B and preserves C in app.

## Actual
- #410 Moving the live stage outside its section changed A from 48px blue to 32px gray in Compare and back on close. B stayed 48px blue.
- #411 A turned orange and moved 24px. B only updated an attribute. The checker compared dimensions and outerHTML, flagged only A and exited 0 when A was exempt.
- #412 Both forms have null verdicts and empty notes. The written rule classifies both as empty, although the export retains both aspect lists and `filled` accepts the checked response alone.
- #418 A became unjudged on revision change. Apply then restored Pursue without demoting B. Page radios, JSON and reload showed all three winners and Compare showed both guide winners.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #410 `node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` must keep both buttons 48px blue on first open. An A-only mirrored token change must survive Escape and reopen without affecting B or adding extra sections or JSON entries. Removing the scope carrier must fail the case.
- [ ] #411 `node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` must report only `b ignores theme` for #411 and no flags with B exempt. Test color and relative movement independently, a static stage, an unused data attribute and whole-page translation. Earlier rounds stay excluded and the hard-coded size case still flags only t-b.
- [ ] #412 `sed -n '/^## Reading the feedback/,/^3\./p' plugins/design/skills/explore-variants/SKILL.md` must show the checked example as partial feedback and the untouched example as empty. Apply the rule to either list alone and to empty lists with remembered Next. Only the first two convey aspect feedback and none independently authorizes another round.
- [ ] #418 `node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` must agree across page, Compare, JSON and reload for A/B/C as first/last/first, including custom verdict keys. Preserve notes, aspects, middle verdicts and multi-pick moments. Discard must keep B winning. Bypassing exclusivity on Apply must fail.

## Implementation plan

### Step 1: Keep variant styles attached to live Compare stages
level: L2

#### Do
For #410 update `assets/feedback.js` mount and unmount to carry the variant selector on a non-section wrapper around the live stage. Recompute inherited custom properties and typography from the source parent on each mount, including after mirrored redraws. Clear transient styles on return. Align `references/ui.md` and add a natural-size case in `scripts/check.mjs` with a control removing the wrapper scope.

#### Verification
`node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` passes #410’s computed-size and color sequence and the existing copied-control redraw checks. Removing scope must lose A’s styling.

### Step 2: Check rendered changes instead of markup differences
level: L2

#### Do
For #411 replace `stress` outerHTML comparison in `scripts/check.mjs` with visible text, computed paint, dimensions and positions relative to the stage after settling. Keep the current round and exemption filters. Make `scripts/check.page.html` actually style `.ink` from the stage’s `data-size` so the existing hard-coded control remains meaningful. Add the theme fixture and isolated paint, motion and inert cases.

#### Verification
`node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` flags B alone in the theme fixture. Restoring markup comparison must break the test and moving the entire page must leave an inert stage flagged.

### Step 3: Apply the same decision rules to restored and partial feedback
level: L2

#### Do
For #418 share the `assets/feedback.js` verdict update across page inputs, Compare and explicit Apply. Use nearest pick policy, moment, FIRST and LAST, then repaint affected radios before saving. Preserve current revisions and keep Discard separate. Add `site.put` revision cases and an Apply bypass control to `scripts/check.mjs`. For #412 amend `SKILL.md` step 2 to require both aspect lists empty for no answer, with checked and untouched examples. Preserve unasked, unticked and explicit judgments.

#### Verification
`node plugins/design/skills/explore-variants/scripts/check.mjs "$PW" chromium` passes the held-answer sequence and rejects the bypass. `sed -n '/^## Reading the feedback/,/^3\./p' plugins/design/skills/explore-variants/SKILL.md` distinguishes aspect-only responses from remembered Next alone without assigning a verdict.

## Constraints
Work under `plugins/design/skills/explore-variants`. Set `PW` to an existing local Playwright project with Chromium. Use the local fixture and intercepted routes. Keep the generated page-kit blocks, draft keys and JSON schema unchanged. Keep selectors scoped and reuse live nodes.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: ae369223693d
- Changed: see commits
- Commits: a0ece75 T-1203: Keep exploration previews, control checks and feedback decisions consistent; bf4b38c T-1203: record lane T-1203-t1203
- Check: 410 check.mjs chromium keeps both buttons 48px blue on first open, an A-only token change survives Es...: pass
- Check: 411 check.mjs chromium reports only `b ignores theme` and no flags with B exempt; colour, movement, s...: pass
- Check: 412 the sed range of SKILL.md shows the checked example as partial feedback and the untouched example...: pass
- Check: 418 check.mjs chromium agrees across page, Compare, JSON and reload for A/B/C as first/last/first inc...: pass
- Follow-up: note: plugins/design/skills/explore-variants/scripts/check.mjs:10 adds a... -> notes.md
