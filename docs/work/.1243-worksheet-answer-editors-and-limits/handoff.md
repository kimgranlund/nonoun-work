---
id: T-1243
issue: 582
title: "fill-worksheet: F1 Size answer editors and show useful field limits"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1243-t1243
worktree: ../nonoun-work.worktrees/T-1243-t1243
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Let authors choose the space an answer needs and show readers the field label and effective limit without exposing internal categories by default.

## Context
Sources: #578, #579

An interview needs short values and full paragraphs in the same record. The field kind controls where answers come from. It should remain independent of editor size.

Work under `plugins/design/skills/fill-worksheet`. Use `schemas/worksheet.schema.json` and `assets/demo.worksheet.json` for the spec and demo. The paths in #578 differ from the actual tree. Baseline [Design 0.17.0 on main](https://github.com/kimgranlund/nonoun-work/tree/9f31301c8e59625874a3b83b1bf864d89e6f41b1/plugins/design/skills/fill-worksheet). Keep the protections delivered by #532.

### Local interview fixture

From the repository root set `PW` to a local Playwright project with Chromium and WebKit as described in `plugins/design/AGENTS.md`. Run the following with synthetic data. Give changed specs the same worksheet ID, round and file URL to exercise draft restoration.

```sh
F=plugins/design/skills/fill-worksheet
OUT=$(mktemp -d)
node - <<'JS' > "$OUT/interview.json"
const questions = ['Year','Status','Project name','Your role','Why did you start it?','Where did it get stuck?','What changed?','What would you try next?']
const records = ['Harbor','Summit'].map((label,i) => ({
  id:'p'+i, label,
  fields: questions.map((label,j) => ({
    id:'q'+j, label, kind:j<2?'fact':'copy',
    ...(j<2?{}:{noSeeds:'Use your own words.'}),
    ...(j===2?{constraints:{maxLength:80}}:{})
  }))
}))
console.log(JSON.stringify({schema:1,worksheet:'interview-probe',round:1,title:'Project interviews',records},null,2))
JS
node "$F/scripts/build.mjs" "$OUT/interview.json" "$OUT/interview.html"
```

## Repro
1. #578 Open the local page, choose Write my own for the fifth question and paste nine lines. Repeat after adding `"input":"long"` to that field and `"input":"short","placeholder":"YYYY"` to Year, then rebuilding.
2. #579 Inspect the Year and Project name legends. Repeat after adding `"showKind":true` at the worksheet root.

## Expected
- #578 Short answers fit on one line. A long answer grows to show all its text. Omitted options preserve existing editors.
- #579 Show the label and effective limit. Show the kind only when enabled.

## Actual
- #578 Chromium and WebKit both kept the two-row editor at 58 px while its content required 232 px. The builder rejected input and placeholder as unknown keys.
- #579 Both browsers showed FACT and COPY and omitted the 80-character maximum. The builder rejected showKind.

## Acceptance criteria
- [ ] #578 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. Accept short copy with its hint and long fact without seeds. Reject bad enums and non-string hints. Check both omitted defaults. A control reverting to kind-based selection must report the wrong editor.
- [ ] #578 In the same run, enter six lines, reload, then rebuild at the same URL as short. Check the full text and line breaks in the editor, preview and stubbed clipboard. Repeat with a multiline Edit and held-answer recovery. Verify growth without clipping, Enter with and without an active suggestion, and a blank answer staying pending. Disabling growth must expose clipped content.
- [ ] #579 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. For both kinds require no badge by default or when false, a badge when true, and rejection of string booleans. Forcing an unconditional badge must expose unexpected label text.
- [ ] #579 In that run check a 160 field limit, an 80 rule limit, both together showing only 80, and no maximum showing no label. Ignoring the rule must expose 160 instead of 80. Confirm the same choices export identically across display settings.

## Implementation plan

### Step 1: Allow short and long answers independently of field kind
level: L2

#### Do
Work under `plugins/design/skills/fill-worksheet`. For #578 add optional field `input` (short or long) and string `placeholder` to `schemas/worksheet.schema.json`. Document both in SKILL.md and exercise them in `assets/demo.worksheet.json` without changing record IDs or counts. Keep the default fact input and two-row copy textarea. In `assets/worksheet.js` renderField, make short a text input and long a four-row textarea. Keep a visible label, spellchecking and option eligibility tied to field semantics. In `assets/worksheet.css` and the editor sync path size long answers to their content after reveal, typing, Edit, completion, recovery, restore and reflow. Preserve embedded newlines when a multiline option or saved answer enters a short field by using a textarea for that edit. Keep IDs, combobox handlers, references, revision hashes, draft keys and feedback v1 stable. Add build and strict browser cases to `scripts/check.mjs`.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit` for #578 and its negative controls. Accept short copy with its hint and long fact without seeds. Reject bad enums and non-string hints. Check both omitted defaults. A control reverting to kind-based selection must report the wrong editor.

### Step 2: Show answer limits in clean field legends
level: L1

#### Do
For #579 add optional worksheet-level boolean `showKind` to the same schema and document its default of false. In renderField append the Fact or Copy badge only when enabled. Keep data-kind, candidate sources and draft badges. Render one visible “≤ N” for the smallest defined constraints.maxLength or referenced length-rule max. Match breaks() and allow over-limit answers to show violations. Cover the legend and schema in scripts/check.mjs.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit` for #579 and its negative controls. For both kinds require no badge by default or when false, a badge when true, and rejection of string booleans. Forcing an unconditional badge must expose unexpected label text.

## Constraints
Single-line controls strip line breaks on assignment. Select the safe editor before assigning its value. Keep presentation settings outside the revision hash.

Use temporary local pages, a stub clipboard and synthetic input only. Verify each source independently. Record the failing baseline or precise mutation result, the corrected behavior in both browsers and the commit. A timeout or unrelated exception cannot satisfy a negative control. Run `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs` to check approval handling. Preserve schema v1 feedback, draft keys and held answers. Keep project write-back and release work out of this ticket.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 709fd1a7c56c
- Changed: see commits
- Commits: 19ff7a9 T-1243: worksheet editors take a size and a hint, and legends show the limit (#582); ae4f216 T-1243: record lane T-1243-t1243
- Check: 1 #578 editors (short copy with hint, long fact without seeds, bad enums and non-string hints rejec...: pass
- Check: 2 #578 text, growth, Enter, pending: pass
- Check: 3 #579 kind badge: pass
- Check: 4 #579 limits and export: pass
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/demo.worksheet.json... -> notes.md
