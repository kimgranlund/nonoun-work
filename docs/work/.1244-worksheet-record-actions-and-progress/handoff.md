---
id: T-1244
issue: 583
title: "fill-worksheet: F2 Make record actions optional and add by-item progress"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1243]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1244-t1244
worktree: ../nonoun-work.worktrees/T-1244-t1244
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Hide unavailable record actions (#580) and offer a responsive interview view with accurate progress (#581).

## Context
Sources: #580, #581

Depends on F1 (T-1243 · #582). Wait for it to land. The grid uses its short and long field settings, and the two changes share the renderer, schema and browser checks.

**Check ownership first.** #580 and #581 describe an interview page with a fold and index that are absent from this revision. Look for the originating renderer and its spec before implementing. Reuse compatible work if it exists. If the UI belongs to a separate host, record its location and the scope decision on this ticket before introducing another renderer. The plan below assumes the shared skill owns the optional view. Do not treat the reported fold or index as reproduced on main.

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
1. #580 Inspect the record header. Rebuild with `"flags":false` on Harbor. Repeat with and without an `about` line.
2. #581 At 1440 px inspect the flat page, then rebuild with worksheet `"view":"by-item"` and record `"group":"Projects"` on both projects. Use F1’s short input for the first four fields and long input for the rest. Answer one question per record, reload and compare totals with exported decisions.

## Expected
- #580 A record with flags disabled has no empty disclosure or hidden feedback in the export. Its context and field controls still work.
- #581 The optional index shows 1/8 per project and 2/16 for Projects. The panel has room for adjacent short answers and full-width long answers.

## Actual
- #580 The current builder rejects the flags key. Its default renderer always shows Whole record controls and a note. The export reads stored record feedback independently of the controls.
- #581 The current page is a flat list capped at 860 px on a 1440 px viewport. It rejects view and group. The reported index width cannot be measured here.

## Acceptance criteria
- [ ] #580 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. A one-record, one-field fixture with flags false has no whole-record controls or empty disclosure. Adding about shows the context. Omitted and true retain working merge and drop. Reject string "false". Removing the render guard must expose the controls.
- [ ] #580 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. Save merge and a note, rebuild at the same URL with flags false, reload and verify both preview and clipboard omit the record entry but retain a field note. Re-enable flags and recover the draft. Removing the export guard must leak the old record entry.
- [ ] #581 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. At 1440 px the index takes at most a quarter of the content, the panel is wider than the old 860 px page and two or three short fields share a row. At 360 px use one column with no horizontal scroll. Verify keyboard selection, full titles and active focus after Recover. Restoring the old width fails the measurement.
- [ ] #581 Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit`. Group Harbor and Summit with eight open fields each, answer one per project and reload. Expect 1/8 each, 2/16 together and two exported decisions. A separate single-field group stays 0/1. Exclude blank, note-only, held and settled answers and record flags. Check clearing, a completed group staying open, and the flat demo. Counting all entries must overstate progress.

## Implementation plan

### Step 1: Make whole-record feedback optional
level: L2

#### Do
Read `plugins/design/AGENTS.md` and the skill’s SKILL.md sections on the spec and field revisions. Check for the originating interview renderer and its spec first. Design 0.17.0 has an always-visible Whole record row, no fold or index, and rejects flags. If the original implementation exists, align with its contract before adding anything. Otherwise extend the published skill under `plugins/design/skills/fill-worksheet`. Document optional record boolean `flags` in SKILL.md and schemas/worksheet.schema.json. Default to true. Gate the action row and its note in assets/worksheet.js renderRecord and the corresponding `field: "*"` entry in entries. Keep about and field notes independent. Preserve disabled record drafts locally, warn on suppressed prior feedback, and add no empty disclosure. Add strict positive and mutation cases in scripts/check.mjs.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit` for #580 and its negative controls. A one-record, one-field fixture with flags false has no whole-record controls or empty disclosure. Adding about shows the context. Omitted and true retain working merge and drop. Reject string "false". Removing the render guard must expose the controls.

### Step 2: Add by-item navigation and progress
level: L2

#### Do
Add optional worksheet view `by-item` and nonempty record group labels to the same schema and guide. Keep the flat default. In assets/worksheet.js reuse existing fieldsets, track active record by id and provide keyboard-operable index buttons with current state and full accessible names. Respect Show decided fields, keep selection through recovery and skip invisible records. Compute record and group totals from open field keys and decisions in the same payload used by summary, including on empty drafts. In assets/worksheet.css scope the wider layout to this mode. Constrain the index, expose truncated titles on hover and focus, and let the answer panel fill remaining space. Use a responsive grid for short fields, with long answers spanning it. Add strict fixtures to scripts/check.mjs.

#### Verification
Run `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit` for #581 and its negative controls. At 1440 px the index takes at most a quarter of the content, the panel is wider than the old 860 px page and two or three short fields share a row. At 360 px use one column with no horizontal scroll. Verify keyboard selection, full titles and active focus after Recover. Restoring the old width fails the measurement.

## Constraints
Keep feedback v1, revision keys and shared feedback assets unchanged. No automatic group collapse. Use local pages and stub clipboard only.

Use temporary local pages, a stub clipboard and synthetic input only. Verify each source independently. Record the failing baseline or precise mutation result, the corrected behavior in both browsers and the commit. A timeout or unrelated exception cannot satisfy a negative control. Run `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs` to check approval handling. Preserve schema v1 feedback, draft keys and held answers. Keep project write-back and release work out of this ticket.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4a1d8875be0c
- Changed: see commits
- Commits: 45df318 T-1244: record actions are optional and a by-item view shows progress (#583); 146a364 T-1244: record lane T-1244-t1244
- Check: 1 (#580 controls) flags false has no whole-record controls or empty disclosure; about shows; omitte...: pass
- Check: 2 (#580 export) merge and note saved, rebuild at same URL with flags false, reload: preview and cli...: pass
- Check: 3 (#581 layout, keys, Recover) at 1440 px index at most a quarter, panel wider than 860, 2 to 3 sho...: pass
- Check: 4 (#581 progress) Harbor and Summit with eight open fields, one answer each, reload: 1/8 each, 2/16...: pass
- Follow-up: note: node --test... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation: line, so no red... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/worksheet.js the solo... -> notes.md
