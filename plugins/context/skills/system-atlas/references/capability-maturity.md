# Capability maturity and simulated execution

Optional. Read it when the system mixes maturity: some capabilities ship, some exist only in
source, some run in a demo against a simulated host, some are experiments or plans, some were
retired. An atlas of such a system can cite a real file for every node and still lead a reader to
believe everything ships. A diagram that does not use this legend stays valid; every rule in
`evidence-rules.md` still applies to it.

## Two axes, recorded apart

Each capability gets one stable ID (`C1`, `C2`, ...) and two independent fields.

- Maturity: exactly one of planned, experimental, implemented, shipped, retired.
- Execution: how it was seen to run, if at all: native (the real host), simulated (a stand-in
  host), or none.

They are separate because they move separately. An implemented capability can have a simulated
demo, and a working demo says nothing about whether the capability ships. The intended versus
observed label from `evidence-rules.md` stays on every claim as well.

## The legend

Every label is a word in brackets, so it survives monochrome output, a screen reader, a printed
page and a copy into plain text. Never carry maturity by color, fill or line style alone; the
page's status colors (`DESIGN.md`) may sit beside a tag, never replace it.

| Tag | State | Evidence the claim needs (both paths) | It does not claim |
|---|---|---|---|
| `[SHIPPED]` | In a release users install | A named release (name, version, and the digest of the distributed artifact), and the capability's code found inside that artifact | That it works on every host |
| `[IMPL]` | Built in source, not in a release | The source location at the footer sha, and a caller or test that reaches it | That any user has it |
| `[EXP]` | Experiment, behind a flag or in a branch | The flag or branch, and the code it gates | That it will stay |
| `[PLAN]` | Planned, no code | The plan record (ticket, issue, spec) and its date | That anything exists |
| `[RETIRED]` | Removed or disabled | The commit or release note that removed it, and the absent or refusing entry point | That old records using it are wrong |
| `[SIM]` | Execution: ran against a simulated host | The demo's run record, and the stand-in it uses, with the host behavior it substitutes | Any native host behavior |
| `[NATIVE]` | Execution: ran on the real host | The host and version, and the run record | Behavior on other hosts |

A node label reads `C3 [IMPL][SIM] export: save as PDF`. The ID comes first so the same
capability is found by search in the inventory, every diagram and the findings. The key table
above goes on the page once, in the inventory section, whenever any tag is used. The assembler
adds it when a tag appears in `capabilities`, a diagram, the section text or a table.

## Carrying the rows into the page

Put the typed inventory in the optional `capabilities` list of `atlas.json`, beside the four-column
`inventory`, never in place of it. Each row has six plain-text cells in the order of the worked
inventory below: ID, Capability, Tags, Path 1, Path 2, Kind.

```json
"capabilities": [
  ["C2", "Tag suggestions", "[IMPL]", "src/tags/suggest.js at a1b2c3d",
   "test/tags.test.js reaches it; the file is absent from the 2.3.0 archive", "Observed"]
]
```

Cells are escaped, so write no HTML or Markdown in them. `atlas_build.py` refuses a row without six
filled cells, an ID that is not `C` and a number or is used twice, and tags that are not exactly one
maturity tag with at most one execution tag after it. It does not open the evidence paths or compare
the tags across views: both stay the author's job, as in "Removed release evidence" below.

For a shipped claim, how to prove the archive holds what the release says is the job of the
sdlc plugin's `checking-rules` skill (its release-artifact reference). For a simulated run, the
four fields (environment, behavior observed, substituted, remaining uncertainty) come from the
sdlc plugin's `checks-that-bite` skill (its simulated-versus-native reference). Cite them by name.

## The strongest supported claim

Each capability shows the highest maturity its evidence carries, and no higher. Walk down from
the claimed state until both evidence paths exist:

1. `[SHIPPED]` needs release identity plus membership in the distributed artifact. Without both,
   go to step 2.
2. `[IMPL]` needs the source location at the footer sha plus a caller or test.
3. `[EXP]` or `[PLAN]` by their own evidence.
4. Nothing left: the label is cut, per the source-truth check in `evidence-rules.md`.

A demo never raises maturity. `[SIM]` is an execution tag; it rides beside whatever maturity the
evidence supports. Each downgrade is a finding that names the missing evidence.

## Worked example

Synthetic: a note-taking tool `quill-notes` with a desktop client and a browser demo. The demo
replaces the desktop file system with an in-memory store. Footer sha `a1b2c3d`. Release
`quill-notes 2.3.0`, archive `quill-notes-2.3.0.zip`, SHA-256 recorded in `releases/2.3.0.json`.

### Inventory

| ID | Capability | Tags | Path 1 | Path 2 | Kind |
|---|---|---|---|---|---|
| C1 | Save a note | `[SHIPPED][SIM]` | `releases/2.3.0.json` names the archive and digest; `app/save.js` is in the unpacked archive with matching bytes | `demo/run-0412.log`: save ran against `demo/memstore.js`, which substitutes the desktop file write and its permission prompt | Observed |
| C2 | Tag suggestions | `[IMPL]` | `src/tags/suggest.js` at `a1b2c3d` | `test/tags.test.js` reaches it; the file is absent from the 2.3.0 archive | Observed |
| C3 | Export as PDF | `[IMPL][SIM]` | `src/export/pdf.js` at `a1b2c3d` | `demo/run-0412.log`: export ran with `demo/fake-print.js` standing in for the host print dialog; native page layout unverified | Observed |
| C4 | Voice capture | `[EXP]` | Flag `voice_capture` default off in `config/flags.json` | `src/voice/capture.js`, reached only behind that flag | Intended |
| C5 | Sync to cloud | `[PLAN]` | Issue 88 (2026-11-02) | `docs/specs/sync.md`, no code | Intended |
| C6 | Legacy import | `[RETIRED]` | Commit `9f8e7d6` removes `src/import/legacy.js` | `CHANGELOG.md` 2.0.0 entry; `quill import --legacy` exits 2 with "removed in 2.0" | Observed |

### Diagram

```mermaid
flowchart LR
  U(["Writer"]) -- "saves" --> C1["C1 [SHIPPED][SIM] save a note"]
  U -- "exports" --> C3["C3 [IMPL][SIM] export as PDF"]
  C1 -- "suggests tags" --> C2["C2 [IMPL] tag suggestions"]
  U -- "tries" --> C4["C4 [EXP] voice capture"]
  U -- "would sync" --> C5["C5 [PLAN] sync to cloud"]
  U -- "imports (exits 2)" --> C6["C6 [RETIRED] legacy import"]
```

### Findings

| Status | Finding | Detail |
|---|---|---|
| 🟡 | C2 implemented, not shipped | `src/tags/suggest.js` is not in `quill-notes-2.3.0.zip`; the release notes do not mention it |
| 🟡 | C3 demonstrated only in simulation | The demo replaces the host print dialog; native PDF layout is unverified |
| 🟢 | C6 retired cleanly | Entry point refuses with a message; no caller remains at `a1b2c3d` |

### Removed release evidence

Delete `releases/2.3.0.json` and treat the archive as unavailable. The demo still runs.
Recompute all three views by ID:

| View | C1 before | C1 after |
|---|---|---|
| Inventory | `[SHIPPED][SIM]`, path 1 the release record | `[IMPL][SIM]`, path 1 `app/save.js` at `a1b2c3d`, path 2 `demo/run-0412.log` (the save ran, file write simulated) |
| Diagram | `C1 [SHIPPED][SIM] save a note` | `C1 [IMPL][SIM] save a note` |
| Findings | none for C1 | 🟡 C1 shipped claim dropped: no release record (`releases/2.3.0.json`) or distributed artifact; demo `demo/run-0412.log` still passes with the file write simulated, which proves the code path, not the release |

The demo's scope is kept, not promoted: it still says what `demo/memstore.js` substitutes. No
view keeps `[SHIPPED]` for C1; search the page for `C1 [SHIPPED` and expect zero hits. C2 to C6 do
not change. Restore the record and the claim returns, for 2.3.0 only: a later release needs its
own record.

### Missing evidence and stale references

Report each as a finding, never as a silent downgrade.

- Missing evidence: name the claim, the state it fell from and to, and the absent path, as in the
  C1 row above. A claim with neither path left is cut from the diagram and listed as a finding.
- Stale reference: the atlas is stale once a cited path changes past the footer sha (SKILL.md step
  6). Example: `src/export/pdf.js` changes in commit `b4c5d6e` after `a1b2c3d`. The finding reads
  "🟡 C3 evidence stale: `src/export/pdf.js` changed in `b4c5d6e` after footer `a1b2c3d`; maturity
  and demo not rechecked". Find these with `git log --oneline a1b2c3d..HEAD -- <cited paths>`.

### Monochrome check

Before publishing, read the page with color removed (a grayscale filter, a print preview, or the
page text alone). Every capability must still show its ID and tags. If a state is only told by a
color or a dashed line, add the tag.
