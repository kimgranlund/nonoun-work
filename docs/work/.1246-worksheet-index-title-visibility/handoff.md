---
id: T-1246
issue: 585
title: "fill-worksheet: Keep index titles visible on hover and focus"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1246-t1246
worktree: ../nonoun-work.worktrees/T-1246-t1246
from: T-1244
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Let a reader inspect the complete title of any truncated record with the pointer or keyboard, including near the bottom of a scrolling index.

## Context
Sources: #583, #581

Follow-up to #583. [Index positioning](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.js#L487-L509) starts the tip at the button’s top even when the last line cannot fit. [Scroll handlers](https://github.com/kimgranlund/nonoun-work/blob/a90c0cf5c38925a2af62ec75c07a5183e2ec831d/plugins/design/skills/fill-worksheet/assets/worksheet.js#L525-L527) hide the tip when navigation scrolls the page or the index. The accessible name remains present. Scope this change to by-item title disclosure. Mobile record heading wrapping is a separate fix.

Reproduced in Chromium, WebKit and Firefox on [main at a90c0cf5c](https://github.com/kimgranlund/nonoun-work/commit/a90c0cf5c38925a2af62ec75c07a5183e2ec831d) with Design 0.19.0.

## Repro
From the repository root, build the local examples in a temporary folder. Open them in a fresh browser profile.

```sh
F=plugins/design/skills/fill-worksheet
OUT=$(mktemp -d)
node - "$OUT" <<'JS'
const fs=require('node:fs')
const save=(id,s)=>fs.writeFileSync(process.argv[2]+'/'+id+'.json',JSON.stringify(s))
const title='A very long project title about signs, lights and wayfinding for the northern quays and the ferry terminal'
function projects(n,at,name) {
  return {schema:1,worksheet:'review'+n,title:'Project interviews',round:1,view:'by-item',
    records:Array.from({length:n},(_,i)=>({
      id:'p'+i,label:i===at?name:'Harbor '+i,group:'Projects',
      fields:Array.from({length:8},(_,j)=>({id:'q'+j,label:'Question '+j,
        kind:'fact',input:j<4?'short':'long'}))
    }))}
}
save('edge',projects(18,14,title))
save('scroll',projects(30,18,title))
JS
for spec in "$OUT"/*.json; do
  node "$F/scripts/build.mjs" "$spec" "${spec%.json}.html"
done
printf '%s\n' "$OUT"
```

1. Open `edge.html` at a 1440 × 768 CSS px viewport, at the top of the page.
2. Hover the 15th index button (`p14`).
3. Move the pointer away.
4. Focus that button with the keyboard.
5. Compare the visible tip’s bottom edge with the viewport height.
6. Open `scroll.html` at 1440 × 900.
7. Focus the Harbor 17 button (`p17`).
8. Move to the next button using Tab (Alt+Tab in Playwright WebKit).
9. Wait three animation frames for automatic scrolling to settle.
10. Check the focused button and the visibility of its complete title.

## Expected
The complete title stays within the viewport on hover and keyboard focus after scrolling. Escape dismisses it without changing selection or moving focus.

## Actual
In all three engines the tip runs from y≈703 to y≈787 in a 768 px viewport. In the keyboard case, p18 retains focus while Chromium and WebKit hide its tip. Firefox leaves the tip open to y≈944 in a 900 px viewport. The final words cannot be read.

## Acceptance criteria
- [ ] #581 `grep -F 'index title at viewport edge' plugins/design/skills/fill-worksheet/scripts/check.mjs` finds the case for item 15 of 18 at 1440 × 768. Hover and focus independently show every line. Restoring the button’s raw top clips the last line.
- [ ] #581 `grep -F 'index title after keyboard scroll' plugins/design/skills/fill-worksheet/scripts/check.mjs` finds the case at 1440 × 900. Tab from item 18 of 30 (Alt+Tab in WebKit) to item 19. After scrolling settles, item 19 retains focus and its visible full title. Exercise a further real scroll with the anchor visible even if the engine skipped automatic scrolling. Restoring scroll dismissal hides the focused title. Escape followed by scrolling keeps the tip hidden.

## Implementation plan
### Step 1: Keep the full index title in view
level: L2

#### Read first
- `plugins/design/AGENTS.md`

#### Do
Update only `plugins/design/skills/fill-worksheet/assets/worksheet.js` and `plugins/design/skills/fill-worksheet/scripts/check.mjs`. In indexButton, measure the revealed tip and bound its fixed position to the viewport. In renderIndex, reposition open tips on index and window scroll while their anchors remain visible. Keep Escape, blur and pointer exit dismissal. Never reopen a dismissed tip on scroll. Leave record headings unchanged.

Add two browser cases with eight fields per record, one Projects group and a clamped title ending in “the ferry terminal”. After layout settles, check the exact full text, the tip bounds and the final line’s rendered range inside the viewport and tip. Use strict mutation controls for unclamped placement and scroll dismissal. A timeout, exception or unmatched mutation fails the check.

#### Verification
Run from the repository root with `PW` set to a local Playwright project with Chromium, WebKit and Firefox installed. Add the cases first and confirm the failures above on the unchanged worksheet. Re-run after the fix with each negative control enabled.

- `node plugins/design/skills/fill-worksheet/scripts/check.mjs "$PW" chromium,webkit,firefox` exits 0. Both new cases run in every engine and reject their respective mutations for the stated reasons. Existing checks retain unclipped labels without tips, a single accessible title with progress, current selection, Enter and Space activation, blur and Escape dismissal.

## Constraints
Keep verification local with synthetic records and the existing clipboard stub. Use distinct named cases in `scripts/check.mjs` and preserve the other follow-ups’ cases when integrating. No release or external account is required.

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d00936b083a7
- Changed: see commits
- Commits: f27dfd1 T-1246: a cut index title stays inside the window and follows its button through a scroll (#585)
- Check: 1 #581 `grep -F 'index title at viewport edge' check.mjs` finds the case (item 15 of 18 at 1440 x 768): pass
- Check: 2 #581 `grep -F 'index title after keyboard scroll' check.mjs` finds the case (Tab from item 18 of ...: pass
- Check: 3 (Verification) `check.mjs "$PW" chromium,webkit,firefox` exits 0: pass
- Follow-up: note: plugins/design/skills/fill-worksheet/scripts/check.mjs index title... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/worksheet.js placeTips... -> notes.md
- Follow-up: note: plugins/design/skills/fill-worksheet/assets/worksheet.js placeTips... -> notes.md
- Follow-up: note: breaking the fix in scratch copies, chromium only: dropping the... -> notes.md
