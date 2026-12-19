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

## Resource budgets (synthetic)

The resource limit row above needs numbers before it can be tested. A budget names, per bound: the unit, whether it is per item or aggregate, the inclusive limit (the limit itself passes, one unit over fails), the stage that enforces it, whether the cost belongs to a unique resource or to each use, and the diagnostic code. The numbers below are local to this example; choose a real product's limits from its own constraints.

The same v3 document, holding `badge-01` (a 120 x 32 frame with a fill, an outline vector, a text layer `label` and a linked `star.svg`, rasterized at 10 x 10).

### 6. Budget table

| Bound | Unit | Scope | Limit (inclusive) | Enforced at | Charged to | Code |
|---|---|---|---|---|---|---|
| R1 raw input | UTF-8 encoded bytes of the serialized document | per document, whole input | 65,536 | consumer: on the received buffer, before parsing; producer: on the serialized output, before writing the file | the input | `LIMIT_INPUT_BYTES` |
| R2 nodes | nodes, the root included | aggregate | 64 | after parsing, before materializing | each node | `LIMIT_NODES` |
| R3 depth | levels below the root; the root is depth 0 | per path | 8 | after parsing, before materializing | each path | `LIMIT_DEPTH` |
| R4 vector size | points in one vector | per item | 256 | after parsing, before building geometry | each vector | `LIMIT_VECTOR_POINTS` |
| R5 geometry | points, summed over every vector | aggregate | 1,024 | after parsing, before building geometry | each vector | `LIMIT_GEOMETRY_TOTAL` |
| R6 asset size | decoded pixels (width x height read from the asset header) | per unique asset | 100 | after reading headers, before allocating any decode buffer | the unique asset | `LIMIT_ASSET_PIXELS` |
| R7 decoded total | decoded pixels, summed over unique assets | aggregate | 150 | after reading headers, before allocating any decode buffer | the unique asset, once | `LIMIT_DECODED_PIXELS` |
| R8 placements | asset placements in one layer | per layer | 32 | after parsing, before materializing | each use | `LIMIT_PLACEMENTS` |

Raw input and materialized cost are separate questions. R1 is checked on the whole input before anything is parsed, so no selection can reduce it. R2 to R8 are charged on the final selected subset, the one the user commits after review (the `plan-verification` skill's minimum outcome reference recomputes the outcome on that subset; recompute the budget there too).

A shared asset decodes once: its pixels count once against R6 and R7, however many times it is placed. Each placement still counts against R8. Charging every reference as a fresh decode overcounts; counting only unique assets misses a layer with hundreds of placements.

Producer and consumer use the same limits. The stages differ: the producer checks R2 to R8 on its in-memory model before serializing and R1 on the serialized bytes before writing; the consumer checks R1 before parsing and R2 to R8 before touching the host. There is no intentional difference in limits. If one is added, the consumer's limit is never below the producer's, or the producer writes files its own reader rejects; state the difference and its reason in this table.

### 7. Fixtures

Each over-limit fixture trips exactly one bound, so its first rejection point is unambiguous. Width and depth vary independently.

| Fixture | Content | Use against its bound | Expected |
|---|---|---|---|
| B1 bytes at limit | `badge-01` with `label` padded with U+20AC (3 bytes in UTF-8): 1,036 ASCII bytes plus 21,500 of that character | R1: 65,536 bytes (22,536 characters) | pass |
| B2 bytes over | B1 plus one ASCII space in `label` | R1: 65,537 bytes (22,537 characters) | reject at R1, before parsing |
| N1 wide | root plus 63 children, depth 1 | R2: 64 nodes | pass |
| N2 too wide | root plus 64 children, depth 1 | R2: 65 nodes | reject at R2 |
| D1 deep | a chain whose deepest node is at depth 8 (9 nodes) | R3: 8 | pass |
| D2 too deep | the same chain one level deeper (10 nodes) | R3: 9 | reject at R3 |
| G1 geometry at limit | 4 vectors of 256 points | R4: 256 each; R5: 1,024 | pass |
| G2 geometry over | 5 vectors of 256 points, each valid alone | R5: 1,280 | reject at R5 |
| G3 one vector over | 1 vector of 257 points | R4: 257 | reject at R4 |
| A1 shared asset | `star.svg` (10 x 10) placed twice in one layer | R7: 100 pixels, 1 decode; R8: 2 | pass |
| A2 placements at limit | `star.svg` placed 32 times in one layer | R7: 100 pixels, 1 decode; R8: 32 | pass |
| A3 placements over | `star.svg` placed 33 times in one layer | R7: 100 pixels; R8: 33 | reject at R8 only |
| A4 distinct assets | `star.svg` and `ring.png`, both 10 x 10, one placement each | R6: 100 each; R7: 200 | reject at R7 only |
| A4s A4, subset | A4 with the `ring.png` placement deselected before commit | R7: 100 | pass |
| A5 one large asset | one 11 x 10 asset | R6: 110 | reject at R6 |

The document for A4 is about 1 KB; the bytes say nothing about the 200 decoded pixels. B2 under a deselection stays rejected, because R1 runs before there is anything to select.

### 8. Trace at producer and consumer

Run every fixture through both sides. A diagnostic names the code, the bound, the unit, the observed use, the limit, where it was found and what to do, for example: `LIMIT_DECODED_PIXELS: 200 decoded pixels over the limit of 150 (star.svg 100, ring.png 100). Deselect or remove an asset, or reduce its size.`

| Fixture | First rejection, producer | First rejection, consumer | Parses | Decodes | Host writes | Remediation |
|---|---|---|---|---|---|---|
| B1 | none | none | 1 | 1 | 1 | none |
| B2 | before writing the file | before parsing | 0 | 0 | 0 | shorten `label` by one byte or more |
| N2 | before serializing | before materializing | 1 | 0 | 0 | remove a node, or group children |
| D2 | before serializing | before materializing | 1 | 0 | 0 | flatten one level |
| G2 | before serializing | before building geometry | 1 | 0 | 0 | simplify or remove a vector (256 points over) |
| G3 | before serializing | before building geometry | 1 | 0 | 0 | simplify the vector to 256 points |
| A1 | none | none | 1 | 1 | 1 | none |
| A3 | before serializing | before materializing | 1 | 0 | 0 | move a placement to another layer, or remove one |
| A4 | before serializing | after reading headers, before any decode buffer | 1 | 0 | 0 | deselect or shrink an asset (50 pixels over) |
| A4s | none | none | 1 | 1 | 1 | none |

Host writes count changes to the host document on the consumer side and file writes on the producer side; a rejected fixture leaves both at 0. A partial import or a truncated file is a failed case, not a degrade.

Two wrong models, walked against the same table:

| Accounting | A1 shared | A4 distinct | Verdict |
|---|---|---|---|
| bytes only (R1 alone) | pass | pass: about 1 KB of input | misses the decoded cost |
| every reference decodes (pixels times placements) | reject: 200 pixels charged for 100 decoded | reject | overcounts the shared asset and refuses a valid document |
| this budget | pass: 100 pixels, 1 decode, 2 placements | reject at R7 | |

This table is a worked trace, not a measurement. Report each cell as `predicted` or `ran: <test name> <observed>`, as in step 5. The negative controls for each bound are in the `checks-that-bite` skill's resource budgets reference.
