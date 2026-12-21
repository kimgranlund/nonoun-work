---
id: T-1245
issue: 584
title: "fill-worksheet: Keep multiline edits and references consistent"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1245-t1245
worktree: ../nonoun-work.worktrees/T-1245-t1245
from: T-1243
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep an edited answer, its validation, its entity references and the caret consistent when a source uses Windows line endings.

## Context
Sources: #582, #578, #579

Follow-up to #582. The default copy textarea on Design 0.18.0 also showed the edit failure. It affects the short editor’s multiline fallback in 0.19.0. [Edit and input](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.js#L350-L361) mix raw CRLF and the textarea’s normalized LF. [Completion](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.js#L276-L288) uses the original text length to set the caret. [Export](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.js#L165-L178) filters references by literal string inclusion.

Reproduced in Chromium, WebKit and Firefox on [main at a90c0cf5c](https://github.com/kimgranlund/nonoun-work/commit/a90c0cf5c38925a2af62ec75c07a5183e2ec831d) with Design 0.19.0.

## Repro
From the repository root, build the local examples in a temporary folder. Open them in a fresh browser profile.

```sh
F=plugins/design/skills/fill-worksheet
OUT=$(mktemp -d)
node - "$OUT" <<'JS'
const fs=require('node:fs')
const save=(id,s)=>fs.writeFileSync(process.argv[2]+'/'+id+'.json',JSON.stringify(s))
for(const [id,sep] of [['lf','\n'],['crlf','\r\n']]){
  const value='Harbor'+sep+'Hill'
  save(id,{schema:1,worksheet:id,title:'Line endings',round:1,
    dictionaries:{d:{label:'Names',entries:[{id:'h',text:value}]}},
    records:[{id:'one',label:'Project',fields:[
      {id:'name',kind:'copy',label:'Name',input:'short',noSeeds:'No drafts',
       constraints:{maxLength:11},candidates:[{id:'m',value,source:'Example',refs:[{dictionary:'d',id:'h'}]}]},
      {id:'place',kind:'fact',label:'Place',input:'short',dictionaries:['d']}
    ]}]})
}
JS
for spec in "$OUT"/*.json; do
  node "$F/scripts/build.mjs" "$spec" "${spec%.json}.html"
done
printf '%s\n' "$OUT"
```

1. Open `crlf.html`.
2. Click Edit on Name.
3. Compare the live check and preview with the 11 displayed characters.
4. At the end, type `x`.
5. Press Backspace.
6. Inspect the same check and preview, including `refs`.
7. Choose Write my own for Place.
8. Type `Ha+tail`.
9. Put the caret immediately after `Ha`.
10. Press ArrowDown, then Enter to pick the suggestion.
11. Type `X`.
12. Repeat with `lf.html` as the control.

## Expected
The unchanged 11-character edit keeps the same verdict and dictionary reference. The caret sits at offset 11, immediately before the suffix. Typing X yields `Harbor\nHillX+tail` with the reference intact.

## Actual
The initial edit reports 12 characters and a violation. After the text returns to the same visible value, the violation disappears and `refs` is empty. Completion sets offset 12 and yields `Harbor\nHill+Xtail` with a lost reference. The LF control passes both cases.

## Acceptance criteria
- [ ] #579 The CRLF editor case uses a short copy field, maximum 11 and referenced Harbor followed by a newline and Hill. Edit, append x, Backspace and reload. Live and copied validation pass initially, fail with x and pass again through reload. Raw Edit assignment reproduces the initial 12-character violation.
- [ ] #578 The CRLF reference case retains the original edit source and dictionary ID in preview and copied feedback through the round trip, then drops the reference when Hill is deleted. Raw substring comparison loses the reference with the complete name intact. Approve still exports the exact source value and ID. Existing stale-revision controls pass.
- [ ] #578 The CRLF completion case places the caret after Ha in Ha+tail and selects the multiline name via ArrowDown and Enter. Focus stays in the textarea at offset 11. Typing X exports Harbor followed by LF and HillX+tail with the reference. Using raw insertion length yields offset 12 and Hill+Xtail.

## Implementation plan
### Step 1: Align edited text and caret positions with the browser
level: L2

#### Read first
- `plugins/design/AGENTS.md`
- `plugins/design/skills/fill-worksheet/SKILL.md`

#### Do
In `plugins/design/skills/fill-worksheet/assets/worksheet.js`, convert CRLF and lone CR to LF for editable text on Edit, draft restoration, recovery and insertion, before validation and export. The textarea exposes LF on input. Use the same conversion for reference containment in entryOf and first-mention matching. In combobox pick, splice the converted text and advance by its UTF-16 length, preserving focus across editor replacement. Keep original option values, fromValue, dictionary metadata and revision comparisons exact per Reading the feedback and Rounds.

Add three strict cases to `plugins/design/skills/fill-worksheet/scripts/check.mjs` using the existing stub clipboard. Run each with LF and CRLF. Each mutation must reproduce its stated symptom only on CRLF. Reject page errors, timeouts and unmatched mutations.

#### Verification
Run from the repository root with `PW` set to a local Playwright project with Chromium, WebKit and Firefox installed. Add the cases first and confirm the failures above on the unchanged worksheet. Re-run after the fix with each negative control enabled.

- `for name in editor refs completion; do grep -Fq "CRLF $name" plugins/design/skills/fill-worksheet/scripts/check.mjs || exit 1; done` finds all three cases.
- `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` exits 0 and reports holds and control fails for each named case in every engine, including the observations below.
- `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs` passes including exact approval matching.
- `git diff --check -- plugins/design/skills/fill-worksheet` exits 0.

## Constraints
Keep verification local with synthetic records and the existing clipboard stub. Use distinct named cases in `scripts/check.mjs` and preserve the other follow-ups’ cases when integrating. No release or external account is required.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5bbe038eb3a3
- Changed: see commits
- Commits: 22500ac T-1245: worksheet edits, references and the caret agree when a source uses Windows line endings (#584); 4c82675 T-1245: record lane T-1245-t1245
- Check: 1 #579 CRLF editor case (short copy, max 11, Harbor/Hill; Edit, x, Backspace, reload; raw Edit assi...: pass
- Check: 2 #578 CRLF reference case (source and id kept, dropped with Hill, raw substring control, Approve e...: pass
- Check: 3 #578 CRLF completion case (caret after Ha, ArrowDown+Enter, focus in textarea at 11, X gives Hill...: pass
- Follow-up: decide: plugins/design/skills/fill-worksheet/assets/worksheet.js:39: note... -> notes.md
- Follow-up: decide: plugins/design/skills/fill-worksheet/assets/worksheet.js:286: note... -> notes.md
- Follow-up: note: the builder's claim that autocomplete still matches raw CRLF names... -> notes.md
- Follow-up: note: plan checks all green: grep for the three CRLF names found them... -> notes.md
- Follow-up: note: Firefox 1 px allowance is justified: the unchanged tree at... -> notes.md
- Follow-up: note: own breaks chromium, scratch copy all caught: draft-restore lf... -> notes.md
