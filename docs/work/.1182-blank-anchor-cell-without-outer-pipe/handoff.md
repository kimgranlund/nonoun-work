---
id: T-1182
issue: 382
title: "bug: sdlc: accept anchor rows without a trailing pipe"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1182-t1182
worktree: ../nonoun-work.worktrees/T-1182-t1182
from: T-1180
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Accept equivalent Markdown rows with or without outer pipes while keeping empty-example diagnostics precise.

## Context
Follow-up to #380 (T-1180). Rewording works. The new [blank-cell fixture](https://github.com/kimgranlund/nonoun-work/blob/34b1457d99fd00f2760a970e20b999c0992d831e/plugins/sdlc/scripts/check.py#L1843-L1861) blanks the last cell of a row without a closing pipe. That leaves the separator followed by whitespace. [The parser](https://github.com/kimgranlund/nonoun-work/blob/34b1457d99fd00f2760a970e20b999c0992d831e/plugins/sdlc/scripts/check.py#L1749-L1754) trims the whitespace and treats the separator as a closing pipe. The fixture now has three cells, so a valid input fails the test.

## Repro
Run the probe below from a clean clone of `34b1457d99fd00f2760a970e20b999c0992d831e` using Python 3, Git, PyYAML and `markdown-it-py` 4.0.0. It varies only the first data row’s outer pipes in a disposable copy and checks that all four versions render the same table. Repeat with `🟢 T-0452 is complete` as the example.

<details>
<summary>Standalone reproduction from the repository root</summary>

```sh
python3 -B - <<'PY'
# Run in a trusted disposable git clone with Python, markdown-it-py and PyYAML.
from pathlib import Path
import tempfile,subprocess,sys
from markdown_it import MarkdownIt
with tempfile.TemporaryDirectory() as td:
    subprocess.run(['git','clone','--quiet','.',td],check=True)
    p=Path(td)/'plugins/sdlc/references/visual-anchors.md'
    lines=p.read_text().splitlines(keepends=True)
    for desc,ending in [('both',' |'),('neither',''),('leading',''),('trailing',' |')]:
        lines[6]=('|' if desc in ['both','leading'] else '')+' State | 🟢 | done, ok | 🟢 T-0452 merged and closed'+ending+'\n'
        text=''.join(lines)
        p.write_text(text)
        html=MarkdownIt('commonmark').enable('table').render(text).split('<tbody>',1)[1].split('</tbody>',1)[0]
        if desc=='both': control=html
        assert html==control
        r=subprocess.run([sys.executable,'-B','plugins/sdlc/scripts/check.py'],cwd=td,text=True,capture_output=True)
        print(desc,'same rendered table',r.returncode,r.stdout[:192])
PY
```

</details>

## Expected
The checker exits 0 for all four pipe layouts with each valid wording. A blank example triggers the specific empty-example diagnostic with its line and anchor.

## Actual
| Outer pipes | v1.0.68, original wording | 34b1457, original wording | 34b1457, revised wording |
|---|---|---|---|
| Both | 0 | 0 | 0 |
| Neither | 0 | 1 | 1 |
| Leading only | 0 | 1 | 1 |
| Trailing only | 0 | 0 | 0 |

`FAIL check.py: anchor examples: an empty example control for line 7 of the shipped table changed more than the example cell`

## Acceptance criteria
- [ ] All eight valid combinations pass without editing the published table.
- [ ] Empty and whitespace-only controls target only the fourth cell and identify the correct line and glyph. The extra-row rejection from #368 still works.

## Implementation plan

### Step 1: Preserve four cells in generated blank rows
level: L1

#### Do
1. In `plugins/sdlc/scripts/check.py` item 63, add regression cases covering both, neither, leading-only and trailing-only outer pipes for the original and revised wording. Confirm the two missing-trailing-pipe cases fail before the change.
2. In `_anch_set_example`, give a generated blank or whitespace-only example an explicit closing pipe when the row lacks one. Reuse the existing delimiter handling. Preserve the first three cells, escaped pipes, line endings and all other rows. A disposable trial of this change passed all eight combinations.
3. Assert that each generated blank still parses into four cells and triggers the specific empty-example diagnostic. Keep the existing all-row checks, normalization, extra-row and route controls.

#### Verification
- Run `python3 -B plugins/sdlc/scripts/check.py` on clean input and the eight variants. Require exit 0 for valid input. Check both empty cases against the expected line and glyph, and reject an extra row without outer pipes.
- Restore the old fixture in a disposable copy to reproduce the failure. Run `git diff --check` and record the candidate SHA and before/after matrix.

## Constraints
Limit the fix to fixture construction and regression coverage. Keep the production parser, published examples and lookup routes unchanged. The renderer is for independent verification only. Add no runtime dependency. This can run in parallel with the ticket-closure fix.

## Outcome

2026-12-20 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: e8eea06d6327
- Changed: see commits
- Commits: b6c2641 T-1182: check.py's blank-example control keeps four cells for rows without outer pipes; f0c72f1 T-1182: record lane T-1182-t1182
- Check: 1 All eight valid combinations pass without editing the published table: pass
- Check: 2 Empty and whitespace-only controls target only the fourth cell with correct line and glyph; extra...: pass
- Follow-up: note: markdown-it-py is not installed on this host, so the rendered-table... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation lines. -> notes.md
