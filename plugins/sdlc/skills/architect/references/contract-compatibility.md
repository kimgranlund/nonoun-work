# Contract compatibility across versions

> `architect` reference. Use when a design changes a contract that is persisted (a saved document, a database row, a cache entry) or transported (a message, an export, a clipboard payload) and readers and writers update independently.

A passing round trip between the latest writer and the latest reader proves only one cell of the matrix below. An older reader still in the field, or a file written last year, is the case that breaks.

## Worked example (synthetic)

A versioned document format, version 2 to version 3. The document holds one editable item and one shared asset. Version 3 adds an optional `layout` hint on the item and a new item kind `vector`. Old readers can ignore the hint; they cannot render a `vector` item.

### 1. Version matrix

Fill one row per writer and reader pair, and name the outcome: preserve (data kept as written), degrade (data kept but shown or used in reduced form, and the user is told), migrate (data rewritten to the reader's version), reject (input refused with a diagnostic, nothing partial written).

| Writer | Reader | Missing optional `layout` | Unknown kind `vector` | Outcome and where it happens |
|---|---|---|---|---|
| legacy (v2) | current (v3) | absent, default applied | not present | migrate: the importer upgrades v2 to v3 on load, writes v3 only on save |
| current (v3) | current (v3) | present or absent | rendered | preserve |
| current (v3) | legacy (v2) | ignored | placeholder shown, item kept on resave | degrade: unknown fields and kinds pass through untouched; the reader warns once |
| malformed | current (v3) | n/a | n/a | reject: validator returns a diagnostic, no partial document is created |

Add rows for an unfamiliar diagnostic code (a v3 reader receives a diagnostic it does not know: show it by its code and a generic message, never drop it) and a resource limit (an item count or asset size past the reader's cap: reject with the limit named, or degrade by loading a stated subset, never truncate silently).

### 2. Fixtures

- A frozen legacy fixture: a v2 document written by the v2 writer and committed once. Never regenerate it from current code; a regenerated legacy fixture tests the current writer twice.
- A separate current fixture: a v3 document produced by the current writer in the test run.
- Each fixture set covers a missing optional field, an unknown kind, an unfamiliar diagnostic, and a resource limit, one document or case each.

### 3. Trace the field

List every place the new field and kind pass through, and mark where a fallback or a version bump belongs:

| Path | Touches `layout` / `vector` | Fallback or version change |
|---|---|---|
| schema validator | both | version-gated: v2 schema rejects `vector`, v3 accepts it |
| preview or thumbnail renderer | `vector` | placeholder fallback for an unknown kind |
| importer (v2 to v3) | `layout` | default applied here, not in the renderer |
| alternate encoder (export to another format) | both | drop `layout` with a warning; `vector` rasterized or refused, stated per target |

A path missing from this table is where the bug ships. Use the planner's search for contract dependents (every reader of the schema key) to fill it.

### 4. Negative control

Build a current-only reader (v3 parsing with no importer and no fallback). It must pass its own round trip on the current fixture and fail on the frozen legacy fixture. If it passes both, the legacy fixture does not exercise the change and the compatibility tests prove nothing.

### 5. Prediction versus run

The matrix above is a prediction until a test loads each fixture in the actual older reader (the v2 build pinned in the test environment). Report each cell as `predicted` or `ran: <test name> <result>`; a cell nobody ran stays `predicted` in the design and the plan carries a step to run it or states why it cannot.
