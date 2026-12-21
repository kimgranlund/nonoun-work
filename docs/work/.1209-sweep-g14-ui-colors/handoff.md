---
id: T-1209
issue: 544
title: "design: G14 Keep scoped color modes independent and report requested contrast pairs"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1209-t1209
worktree: ../nonoun-work.worktrees/T-1209-t1209
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make forced section colors match their selected mode, and let callers check the contrast of a translucent role on a chosen background.

## Context
Sources: #396, #397, #413

Work in `plugins/design/skills/ui-colors` and run commands there. Set `PW` to the absolute path of an installed Playwright package with local Chromium. The generator qualifies only the last scope branch and changes only color-scheme under lightDark. Its contrast matrix has a fixed list of pairs, even when it emits additional roles.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #396 Use #396 Steps to reproduce with `.toolbar, .panel` and compare `.panel` and `:is(.toolbar, .panel)` under both scheme preferences.
- #397 Run #397 Steps to reproduce with `{"lightDark":true}` and `{}`. Also load split attribute output with system.base.css before the extra modes.
- #413 Run #413 Reproduction, then add `"contrastPairs":[{"fg":"prompt-ink","bg":"bg","intent":"hint"}]` to the same request and regenerate into a fresh folder.

## Expected
- #396 Each region follows the preference until explicitly overridden. A marker affects only that region.
- #397 Explicit sections restore the matching palette and native scheme even inside an inherited dim or contrast override.
- #413 Opt-in pairs use the composited colors and mode thresholds, count toward failure totals and never change generated colors.

## Actual
- #396 In Chromium 151 `.toolbar, .panel.dark` matched an unmarked toolbar under light preference. Its background L was 0.1766 versus 0.9785 for the panel. The single selector and :is() controls switched correctly.
- #397 A light child in dim kept background L 0.2584 instead of 0.9785. With increased contrast, forced dark under light retained 0.9785 and forced light under dark retained 0.1766. Split attribute output also failed. Regular CSS switched correctly.
- #413 Both modes emitted prompt-ink at 0.01 alpha but listed 57 pairs, zero prompt rows and zero failures in either gamut. The explicit pair request exited 2 with unknown key contrastPairs.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #396 `node scripts/check.mjs --browser-modes "$PW"` compares computed scheme, color and background against single-scope controls for both preferences, both override locations, class and attribute markers and the :is() form. An unrelated sibling stays unstyled. Qualifying only the last selector fails.
- [ ] #397 `node scripts/check.mjs --browser-modes "$PW"` compares color-scheme plus rendered bg, fg, primary-solid and primary-on-solid against regular CSS. Cover light and dark inside dim and automatic contrast, forced contrast descendants and unchanged siblings, both selector styles and combined and split CSS. A scheme-only override fails.
- [ ] #413 `node scripts/check.mjs` checks 58 rows per minimal mode with one failed 1% hint on bg in both gamuts. Alpha 1 passes, darkAlpha 1 changes only dark, and bg-muted gets its own calculation. Invalid names or intents exit 2. Removing a requested row or substituting opaque measurements fails the checks. Omission preserves default digests.

## Implementation plan

### Step 1: Qualify each scope branch independently
level: L2

#### Do
For #396 in scripts/system.mjs separate the mode suffix used by pageSel from the scoped selector. Apply forced markers and automatic exclusions to each top-level branch in on and rulesFor. Respect parentheses, attribute brackets, comments, strings and escapes. In scripts/check.mjs add an optional --browser-modes path using runSystem, temporary output folders, local Playwright media emulation and getComputedStyle on the two sections and a sibling. Document scope lists in references/system.md.

#### Verification
`node scripts/check.mjs --browser-modes "$PW"` matches each single-region control before and after either override. The original unqualified toolbar rule must fail. Preserve nested commas in :is() and quoted attributes.

### Step 2: Restore light and dark values inside override sections
level: L2

#### Do
For #397 update parts in scripts/system.mjs to redeclare light-dark pairs and aliases on forced light and dark sections with their own color-scheme. Include P3 upgrades and split base output. Preserve the more specific forced contrast declarations. Update references/system.md and extend checkLightDark and the browser cases in scripts/check.mjs with nested controls consuming all four roles.

#### Verification
`node scripts/check.mjs --browser-modes "$PW"` compares generated CSS with and without lightDark under both OS schemes and normal or increased contrast. Load split base first. A light child retaining dim colors fails even if its scheme says light.

### Step 3: Measure explicitly requested foreground and background pairs
level: L2

#### Do
For #413 add optional contrastPairs to scripts/system.mjs. Validate array entries, role names, and text, hint, ui or label intents. Append them in contrastPairs and use lcPair in contrastOf for each emitted gamut. Reject missing roles with exit 2 naming the pair and mode instead of skipping them. In scripts/check.mjs verify presence, independently composite the fixture colors and check totals. Document a second ground, darkAlpha and an unmeasured decorative role in references/system.md.

#### Verification
`node scripts/check.mjs` checks the #413 minimal cases, including a second ground, invalid names and intents, unchanged CSS and digest fixtures. Mutate a copy to omit a row or measure opaque fg and require each mutation to fail.

## Constraints
Keep default output byte-identical and preserve existing APCA thresholds, selectors and split load order. Reporting must never adjust generated colors. Keep the normal headless check independent of Playwright and use local browser fixtures only.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5d62c0ca0866
- Changed: see commits
- Commits: e6c5bcf T-1209: Keep scoped color modes independent and report requested contrast pairs; 6fc3e96 T-1209: record lane T-1209-t1209
- Check: 1 #396 `node scripts/check.mjs --browser-modes "$PW"`: pass
- Check: 2 #397 `node scripts/check.mjs --browser-modes "$PW"`: pass
- Check: 3 #413 `node scripts/check.mjs`: pass
- Follow-up: note: no gate runs --browser-modes scripts/check-design-browser.sh would... -> notes.md
- Follow-up: note: neighbor checks green: ui-materials node scripts/check.mjs 31... -> notes.md
