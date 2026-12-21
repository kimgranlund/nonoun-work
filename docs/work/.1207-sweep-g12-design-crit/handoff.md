---
id: T-1207
issue: 542
title: "design: G12 Show how to critique mode switches, app handoffs and live displays"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1207-t1207
worktree: ../nonoun-work.worktrees/T-1207-t1207
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Give reviewers three optional worked examples that separate visible evidence from behavior they still need to verify.

## Context
Sources: #426, #427, #438

The existing design-crit rubrics cover continuity, action labels and recovery. Their return trace starts with a user action and leaves reviewers to supply the evidence needed for comparisons, cross-app outcomes and passive readings.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #426 Run `grep -nE 'before/after|viewport|Continuity|switching' plugins/design/skills/design-crit/SKILL.md plugins/design/skills/design-crit/references/02-experience.md` and apply the prompts to #426’s editable and flattened card.
- #427 Read `sed -n '69,75p' plugins/design/skills/design-crit/SKILL.md` with #427’s two “Copied” messages. Trace the next action from visible cues alone.
- #438 Run `sed -n '18,37p' plugins/design/skills/design-crit/references/04-clarity.md` and apply the trace to #438’s rising number and shrinking dominant region.

## Expected
- #426 Isolate the format effect from incidental framing, data or state changes.
- #427 Trace both routes from destination cues through creation, a promised edit and a recoverable wrong turn.
- #438 Check the mark a viewer follows against a known signal and distinguish a reversed mapping from misleading emphasis.

## Actual
- #426 The matched viewport check applies to revisions. Stage 2 asks about switching but gives no within-version comparison or edit-and-return test.
- #427 The Retry example addresses duplicate sends. It gives no way to test whether a newcomer can find an importer or distinguish copying from creating the editable object.
- #438 Stage 4 starts its trace with an action and has no controlled input, expected direction or held-peak example.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #426 `grep -A 10 -F 'Compare modes' plugins/design/skills/design-crit/references/02-experience.md` must expose a fixed-viewport A → B → A example where changing chart data is misleading but labelled sample outlines on unchanged data are valid. Repeat after editing the amount. A still pair supports visible drift only and leaves retention unknown.
- [ ] #427 `grep -A 10 -F 'First-use handoff' plugins/design/skills/design-crit/SKILL.md` must show equal copy feedback leading to different paste targets. A simulated expert success with a hidden importer still fails discoverability. A wrong canvas paste must prompt a retry without reselection. Sender-only evidence leaves creation unknown.
- [ ] #438 `grep -A 10 -F 'Live reading' plugins/design/skills/design-crit/references/04-clarity.md` must show expected and observed current values 20 → 80 → 30 with peak 80 on the drop. A shrinking dominant remainder with correct values needs a hierarchy correction. Reversed values go to the mapping owner. One still leaves timing and binding unknown.

## Implementation plan

### Step 1: Add three worked examples to the existing rubrics and return trace
level: L1

#### Do
Under `references/02-experience.md` Evaluate add “Compare modes” (#426). Name the question, compare the preview and selector on identical data, then edit the amount and distinguish an original snapshot from a current one on return. Allow explained differences. In `SKILL.md` Reverse integration pass add “First-use handoff” (#427) contrasting structured paste into an importer field with image paste onto a canvas. Use a simulated independent amount edit and label observed, simulated and inferred transitions. In `references/04-clarity.md` Evaluate add “Live reading” (#438). Predict and replay the example at normal size and speed, distinguish zero, current and peak, and quiet the misleading remainder. Connect Stage 4 Exit and the reverse pass to a signal change as an optional trigger.

#### Verification
Run `grep -nE "Compare modes|First-use handoff|Live reading|signal change" plugins/design/skills/design-crit/SKILL.md plugins/design/skills/design-crit/references/02-experience.md plugins/design/skills/design-crit/references/04-clarity.md` and inspect the examples with the commands above. Walk the three counterexamples. Reject any trace that infers persistence from a still, creation from copy success or live direction from a single frame. Run `git diff --check -- plugins/design/skills/design-crit` for clean Markdown.

## Constraints
Use paths relative to `plugins/design/skills/design-crit` for the edits. Preserve the four stages and one reverse pass. Keep examples conditional and simulated. Require no external actions, fixed visual treatment, orientation or animation.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 096651fbcd15
- Changed: see commits
- Commits: a014765 T-1207: design-crit shows how to critique mode switches, app handoffs and live displays; e32b20c T-1207: record lane T-1207-t1207
- Check: 1 (#426) Compare modes worked example: pass
- Check: 2 (#427) First-use handoff worked example: pass
- Check: 3 (#438) Live reading worked example: pass
