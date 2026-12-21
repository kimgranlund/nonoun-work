---
id: T-1247
issue: 586
title: "fill-worksheet: Wrap long record titles on narrow screens"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1247-t1247
worktree: ../nonoun-work.worktrees/T-1247-t1247
from: T-1244
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep the selected record’s full heading readable in the by-item view at 360 px without adding horizontal page scrolling.

## Context
Sources: #583, #581

Follow-up to #583. [The index title wraps](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.css#L71-L80), but the [selected record header](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.css#L62-L67) retains a minimum width set by an unbroken word. A temporary header wrap rule restored a 360 px document in all three engines. Keep the index tooltip fix separate.

Reproduced in Chromium, WebKit and Firefox on [main at a90c0cf5c](https://github.com/kimgranlund/nonoun-work/commit/a90c0cf5c38925a2af62ec75c07a5183e2ec831d) with Design 0.19.0.

## Repro
From the repository root, build the local examples in a temporary folder. Open them in a fresh browser profile.

```sh
F=plugins/design/skills/fill-worksheet
OUT=$(mktemp -d)
node - "$OUT" <<'JS'
const fs=require('node:fs')
const save=(id,s)=>fs.writeFileSync(process.argv[2]+'/'+id+'.json',JSON.stringify(s))
function projects(n,at,name) {
  return {schema:1,worksheet:'review'+n,title:'Project interviews',round:1,view:'by-item',
    records:Array.from({length:n},(_,i)=>({
      id:'p'+i,label:i===at?name:'Harbor '+i,group:'Projects',
      fields:Array.from({length:8},(_,j)=>({id:'q'+j,label:'Question '+j,
        kind:'fact',input:j<4?'short':'long'}))
    }))}
}
save('long',projects(2,1,'HarborWaterfrontRestorationAndRedevelopment'))
save('spaced',projects(2,1,'Harbor Waterfront Restoration And Redevelopment'))
JS
for spec in "$OUT"/*.json; do
  node "$F/scripts/build.mjs" "$spec" "${spec%.json}.html"
done
printf '%s\n' "$OUT"
```

1. Open `long.html` at 360 × 800 CSS px.
2. Select the second record.
3. Inspect the heading and compare `document.documentElement.scrollWidth` with `innerWidth`.
4. Apply `.fw-by-item .fw-record-head { overflow-wrap: anywhere }` temporarily in the inspector.
5. Repeat the measurement.
6. Open `spaced.html` at the same viewport and select the second record as a control.

## Expected
The selected title is visible in full across as many lines as needed. The document and all controls fit within the viewport.

## Actual
Selecting the unbroken name increases the document width to 450 px. The spaced control and the temporary wrap intervention both measure 360 px.

## Acceptance criteria
- [ ] #581 `grep -Fq HarborWaterfrontRestorationAndRedevelopment plugins/design/skills/fill-worksheet/scripts/check.mjs && node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` exits 0. All three engines report document width at most 360 px after selection, exact visible heading text and all wrapped line rectangles inside the heading and viewport horizontally. All three controls reproduce selected heading overflow.
- [ ] #581 `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` exits 0 with the flat demo still showing all records without an index and the 1440 px by-item case retaining its side index, panel wider than 860 px and field rows.

## Implementation plan
### Step 1: Wrap the selected record heading
level: L1

#### Read first
- `plugins/design/AGENTS.md`

#### Do
Add `overflow-wrap: anywhere` to `.fw-by-item .fw-record-head` in `plugins/design/skills/fill-worksheet/assets/worksheet.css`. The acceptance probe reduced document width from 450 to 360 px with this change. In `plugins/design/skills/fill-worksheet/scripts/check.mjs`, add a strict by-item case with the second label `HarborWaterfrontRestorationAndRedevelopment`. Select it at 360 × 800. Mutate only the new declaration back to normal in the control copy and expect the specific failure “selected heading overflow”. Keep the index unchanged. Set PW to the local Playwright project.

#### Verification
Run from the repository root with `PW` set to a local Playwright project with Chromium, WebKit and Firefox installed. Add the cases first and confirm the failures above on the unchanged worksheet. Re-run after the fix with each negative control enabled.

- Run the browser command in the first criterion. Verify all three engines reject the mutation for the specified overflow. An unmatched mutation, exception or timeout is a test failure.

## Constraints
Keep verification local with synthetic records and the existing clipboard stub. Use distinct named cases in `scripts/check.mjs` and preserve the other follow-ups’ cases when integrating. No release or external account is required.

## Outcome

2026-12-21 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: d00936b083a7
- Changed: see commits
- Commits: bf3a550 T-1247: a long word in the selected record's heading wraps (#586)
- Check: 1 #581 long word heading wraps at 360 px in all three engines, with controls: pass
- Check: 2 #581 flat demo and 1440 px by-item case unchanged: pass
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs:803 the word... -> notes.md
