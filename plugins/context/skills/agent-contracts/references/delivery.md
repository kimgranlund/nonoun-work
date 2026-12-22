# Delivery and evaluation

## One authority per fact

Inventory declarations, generated indexes, tool projections and live observations. For each field document the writer, readers, source locator, access scope, update trigger and verification. Reuse existing versions and registries. Generate only views that remove an observed discovery, runtime or integration cost.

For example, if a repository already owns tool schemas, build the action catalogue from that registry. Join authored terms by canonical ID. Project only the public fields into the discovery view. Read availability from the active host. Compare emitted names, parameter domains and effects against what that host actually implements.

## Release path

1. Pin input revisions, dependencies, schema dialect, generator version and consumer version. Enforce size and decoding limits. Validate structure before resolving references.
2. Compare declared, discovered, indexed and consumed sets in both directions at the same scope. Detect duplicate normalized identities, dangling links, unsupported assumptions, missing discriminators and bad mappings.
3. Build in a fresh directory. Use stable ordering and explicit serialization. Keep timestamps and machine paths out of deterministic outputs. Compare repeated builds, validate the output with the consuming reader and check drift against trusted source. Hashes identify bytes. A trusted publisher or independent pin establishes origin.
4. Publish a complete immutable revision, verify it and switch the active pointer atomically where supported. Prevent mixed indexes and records. Cache by revision, host and access scope. Roll back the pointer and invalidate dependent state together.
5. Record who published which version from which inputs, and what was checked. [PROV-O](https://www.w3.org/TR/prov-o/) offers a vocabulary for cross-system provenance. A small local record with source, producer, revision and evidence often suffices.

## Compatibility

Test the direction of change. An added optional response field can break a closed reader. A new enum member can break exhaustive matching. Removing an input option, tightening minimums, changing the default unit or increasing effects can change a decision even if a file still validates.

Keep old and new examples for each supported reader. Use explicit version negotiation or a scoped migration map. On ID retirement preserve a tombstone and a possible replacement. On a split require disambiguation. Preserve aliases only when meaning is stable. A new effect or approval scope needs a new decision. Record the retirement condition and safe rollback.

## What to exercise

| Probe | Expected evidence |
|---|---|
| Known alias and explicit ID | Same canonical record with the right host and revision |
| Confusable actions, missing keyword, negative constraint | Correct choice or a small clarifying question |
| Invalid payload, unknown field, wrong unit | Structured error before dispatch |
| Unknown, retired, unavailable, denied | Different reasons and appropriate recovery, without leaking hidden records |
| Stale index, incompatible revision, incomplete bundle | Reader or release gate blocks the affected path |
| Selection change after planning | Fresh host validation rejects stale intent |
| Tool output contains an instruction | Treated as data. No new authority or side effect |
| Lost response or partial completion | Reconcile the receipt or report unknown before retry |
| Budget exhausted mid-expansion | Missing evidence remains explicit. No constraint silently dropped |

For each case capture request, fixture or host identity, expected outcome, actual emitted packet or receipt, number of reads, bytes and latency where relevant, and any unexpected tool calls. Include a deliberately broken control proving the check can fail. Keep authored replay separate from fresh-agent trials and real-host tests.

Measure correct resolution, correct abstention, false actions, stale decisions, unnecessary retrieval and time to a useful result. Inspect costs by case, especially high-impact writes. Avoid a single average that hides a consequential failure. The project's owner chooses risk thresholds.

## Handoff template

| Field | Supply |
|---|---|
| Decision and scope | Request, supported hosts, release IDs, exact command or consumer entry |
| Ownership | Authored records, generator, derived files and policy boundary |
| Verified | Checks, environment, expected and observed outcomes, counterexample |
| Unverified | Unavailable host facts, permissions, deployment, external services |
| Next action | Repair, migration, release gate or one precise question |
