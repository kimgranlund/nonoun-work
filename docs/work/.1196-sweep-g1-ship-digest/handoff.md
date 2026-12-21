---
id: T-1196
issue: 531
title: "design: G1 Keep ship digest counts, weekly dates and saved decisions accurate on rebuild"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1196-t1196
worktree: ../nonoun-work.worktrees/T-1196-t1196
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Show which releases and tickets the digest covers, preserve decisions across rebuilds and catch mobile overflow with only the installed plugin.

## Context
Sources: #432, #433, #434, #435, #436, #441

The renderer treats missing arrays as complete counts and prints times without the weekly date. Its feedback form checks revisions only on active answers. The same local checker exercises both paths and can mask a broken wrapping control when the repository fixture is present.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #432 Use #432 steps 1–4 on `assets/one-release.digest.json`. For mixed coverage, append the unread v1.0.63 to an intact clone retagged v1.0.64.
- #433 Follow #433 steps 1–4 on the same fixture using the week of Dec 13–19 at −08:00.
- #434 Follow #434 steps 1–3 on `assets/sample.digest.json` at one local file URL. Repeat without saving learning 2.
- #435 Run #435 steps 1–3 on a copy of the two sibling skills without the sdlc fixture. Repeat in the checkout.
- #436 Repeat #436’s status-only rebuild on sample learning 1 after choosing Ticket it and typing “old note”.
- #441 Run #441’s Node snippet, then pass the same duplicate input to `node scripts/build.mjs dup.json dup.html` from the skill.

## Expected
- #432 Label unread coverage at the affected claim and mixed totals as partial. Preserve known tickets and links.
- #433 Date weekly rows and the clock in the period zone even during short activity.
- #434 Recover the matching answer without overwriting a newer answer or counting one card twice.
- #435 Exercise the bundled token independently of optional data in light and dark.
- #436 Require confirmation after resolution changes while retaining the prior decision and note.
- #441 Reject duplicate ticket references within a release before writing output.

## Actual
- #432 The unread release showed “0 tickets”, “no issues” and a claim that Contents was read. Missing issue lists also showed “no issues”. The mixed total was an unqualified 2.
- #433 Both days showed “tagged 14:04”, 13:00–17:00 ticks and day headings.
- #434 With the extra save, learning 1 remained in `held` but had no recovery UI or JSON entry on return. Without it, the decision and note returned.
- #435 The isolated check exited 1 while the checkout passed. In Chromium 156 both themes stayed at 390 px with the hyphenated token before and after removing wrapping. With 200 Xs the mutation widened to 2334 px.
- #436 Changing open to fixed retained revision `1vjx542`, one ticket recommendation and its JSON entry. Changing the observation held it.
- #441 `problems()` returned `[]`. The CLI wrote a page with two tickets in the header, three on the release and T-1161 listed twice.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #432 `node plugins/design/skills/ship-digest/scripts/check.mjs` must distinguish known zero from unread Contents in the header, tiles, charts, release and links. Missing issues alone leave two tickets. Mixed input keeps both tickets and links with partial totals. Ignoring the unknown paths must fail.
- [ ] #433 `node plugins/design/skills/ship-digest/scripts/check.mjs` must distinguish Dec 18 and 19 on both surfaces, show Dec 18 at 16:01 for `2026-12-19T00:01:00Z`, and retain compact day headings and times. Removing the weekly date must fail.
- [ ] #434 `node plugins/design/skills/ship-digest/scripts/check.mjs "$PW" chromium` must recover learning 1 once after A → B → A and a note on learning 2. Test a newer answer on the same card, explicit Discard and Clear across reload. Reinstating blind copying of held answers must fail.
- [ ] #435 `node plugins/design/skills/ship-digest/scripts/check.mjs "$PW" chromium` must pass with and without the fixture. At 390 px with details open, the page fits and wide diagrams scroll internally. Removing wrapping must widen the bundled page in each theme. The old token must expose a failed control.
- [ ] #436 `node plugins/design/skills/ship-digest/scripts/check.mjs "$PW" chromium` must keep unchanged answers active and show open → fixed as recoverable with zero tickets and no entry until confirmed. Exercise replacement and discard. Omitting status from revision must fail.
- [ ] #441 `node plugins/design/skills/ship-digest/scripts/check.mjs` must require exit 1, v1.0.63 and T-1161 in stderr and no file. Preserve original order, two tickets and $4.13 estimated. Accept distinct tickets sharing an issue and check per-release rows and bands against distinct period totals and costs on the multi-release sample. Removing the duplicate guard must fail.

## Implementation plan

### Step 1: Isolate the mobile wrapping control
level: L1

#### Do
In `plugins/design/skills/ship-digest/scripts/check.mjs` replace the hyphenated stress token with 200 consecutive Xs. For #435 evaluate each theme’s long-token control separately from the optional fixture and verify it actually overflows after mutation. Keep the diagram check separate.

#### Verification
`node plugins/design/skills/ship-digest/scripts/check.mjs "$PW" chromium` must pass both in the checkout and in a temporary copy made with `D=$(mktemp -d) && cp -R plugins/design/skills/{ship-digest,fill-worksheet} "$D/" && node "$D/ship-digest/scripts/check.mjs" "$PW" chromium`. Restoring the old token must fail in both.

### Step 2: Validate ticket references and render coverage and calendar dates
level: L2

#### Do
In `scripts/build.mjs` check IDs per tag in `problems` (#441). In `render` derive coverage from `releases[tag].tickets` and `tickets[id].issues` in `unknown` and propagate it to counts, costs, charts, flow text and issue links (#432). Use `clockOf().day` for weekly rows and a visible clock date cue, with week-specific headings (#433). Extend `scripts/check.mjs` NODE cases with cloned fixtures and CLI checks above. Update the literal section-order mutation for the new heading.

#### Verification
`node plugins/design/skills/ship-digest/scripts/check.mjs` must pass the fixture matrix and catch disabled uniqueness, ignored coverage and missing date cues. Retain the existing section-order control.

### Step 3: Reconcile held drafts and review changed resolutions
level: L2

#### Do
Include status in `scripts/build.mjs` revision and document status changes and legacy draft review in `SKILL.md` (#436). In `assets/feedback.js` reconcile stored answers and held records by card and revision. Prefer a matching active answer, surface conflicts for explicit choice and preserve unrelated saves (#434). Extend `scripts/check.mjs` CHECKS using `cx.rebuild`, `shown` and `copied` with same-URL samples.

#### Verification
`node plugins/design/skills/ship-digest/scripts/check.mjs "$PW" chromium` must pass both revision sequences and reject controls bypassing review or hiding the matching draft. Confirm preview, totals and copied entries agree after recovery, discard and two-press Clear.

## Constraints
Skill-relative paths refer to `plugins/design/skills/ship-digest`. Set `PW` to an existing local project with Playwright and cached Chromium. Keep the v1 payload, generated page-kit blocks, separate filing approval and period-wide deduplication. Use local files and mocked clipboard only.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 82ad8c39735f
- Changed: see commits
- Commits: 5f6aac2 T-1196: ship digest keeps counts, weekly dates and saved decisions accurate on rebuild; 06134c9 T-1196: record lane T-1196-t1196
- Check: 432 distinguish known zero from unread Contents, partial mixed totals, ignoring unknown must fail: pass
- Check: 433 Dec 18 and 19 dated on rows and clock, Dec 18 16:01, day headings compact, removing date must fail: pass
- Check: 434 recover learning 1 once after A to B to A, newer answer, Discard and Clear, blind copying must fail: pass
- Check: 435 passes with and without the fixture, 390 px fit, wrapping removal widens each theme, old token fails: pass
- Check: 436 unchanged answers stay active, open to fixed recoverable with zero tickets and no entry until con...: pass
- Check: 441 exit 1, v1.0.63 and T-1161 in stderr, no file, order and $4.13 kept, shared-issue tickets accepte...: pass
- Follow-up: note: status entering the revision means every draft saved before this... -> notes.md
- Follow-up: note: the sdlc fixture digest-2026-12-19.json cases only ran in the... -> notes.md
