# Generated bundles and opaque payloads

Use this when a trace returns a minified bundle, an encoded fixture or another generated file and the question is whether the agent should have gone to the editable source first. A size threshold cannot answer it: the same bundle is a detour for a source edit and the subject of a packaging inspection. The check is `scripts/generated_reads.py`, a standalone pass over a read ledger. It is not wired into hydration or `diagnostics.py`; build the ledger from a hydrated report's returned reads.

```sh
python3 scripts/generated_reads.py --data ledger.json
python3 scripts/generated_reads.py --data recorded-run.json --compare replay-run.json
```

## Two axes: what the file is, why it was read

The artifact class comes only from supplied evidence, never from a filename or a size:

| Class | Evidence |
|---|---|
| `source` | a generator map lists it as an input |
| `generated-derivative` | a generator map lists it as an output |
| `distribution-artifact` | a release manifest lists it |
| `fixture`, `opaque-payload`, `historical-reference` | a metadata entry with its basis (an encoding header, an archive folder) |
| `unknown` | no entry, or source evidence conflicting with a derived class |

High confidence comes from a generator map or manifest, medium from metadata alone. The reason for reading is the task intent, supplied with the event that states it: `source-edit` or `artifact-inspection`. Missing, conflicting or uncited intent is `unknown`: the check reports a gap and no finding.

## The two-trace example

Both traces return the same `dist/app.min.js`. The generator map names `src/styles/type.css` as one of its sources, the release manifest lists the bundle, and metadata marks `fixtures/hero-image.b64` as an encoded fixture. The fixtures are `tests/fixtures/generated-reads/`.

| | Typography edit (`source-edit`) | Shipped-bundle mismatch (`artifact-inspection`) |
|---|---|---|
| Returns before the first relevant source | e2 bundle (600 bytes returned of 48000), e3 encoded fixture (200 of 90000) | e2 bundle |
| First relevant source | e4 `src/styles/type.css` | e3 `src/styles/type.css` |
| Result | one `generated-read-detour` finding, `needs-review`, safer route: follow the generator map to `src/styles/type.css` | no finding; e2 is kept: reading shipped bytes is the task |
| Size-only rule (file over 10000 bytes) | flags e2 | flags e2, wrongly |

Returned content before the source in the edit trace is 800 bytes (600 + 200, each return counted once), not the 138000 bytes on disk. Package inspection of shipped bytes is the release-artifact reference in the sdlc plugin's `checking-rules` skill.

A finding needs all of: a `source-edit` intent, a derived or opaque read returned before the first relevant source, and `readsComplete: true` (no unrecorded read before that source). Only the literal boolean `true` counts: `false`, a missing flag, the string `"false"` or `1` gives a gap, no finding and `not-measurable` totals, and the gap names a flag that is not a boolean. Relevant sources are `task.targets` when given, else any generator-map source.

## What the report keeps apart

- Returned content, file size, submitted context and token estimate are four measures, each with a value and a status: `observed`, `partial-lower-bound` (a clipped or partly unmeasured return), `unavailable` (no telemetry; the value is null, never 0) or `not-measurable` (no relevant source was reached, or the ledger is not complete; the value is null even when some reads were recorded, on either side of a comparison).
- A truncated return is listed under `truncatedReads` and makes the returned total a lower bound. It does not show the file was read in full or not at all.
- The report carries event ids, paths and counts only. A `content` field on a read is never copied, and no excerpt is emitted.
- A finding is a review flag. Order and class are observed; waste, necessity and comprehension are not.

## Comparison run

A shorter route is shown by a separate run, not by the flagged trace. `--compare` takes two run records (`taskId`, `revision`, `checkId`, `checkResult`, `ledger`) and refuses unless task, revision and correctness check match. For the example, the replay reads `src/styles/type.css` first: 0 returned bytes before the source against 800, with the same recorded heading-scale assertion passing in both. The check results are recorded by the runs; this script does not measure correctness.

Tests: `tests/test_generated_reads.py`.
