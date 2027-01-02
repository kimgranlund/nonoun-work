# Review registered drawings

Run `node --test tests/icon-drift.test.mjs` in this skill. The local fixtures include an exact copy, a revised cab, an approved mirror and a filled outgroup. The test prints catalogue size, comparisons, recomputations, render misses with dependency revisions and milliseconds for cold, warm, edited, wheel change and clean runs.

## Inputs and scope

Resolve the candidate, approved baseline and construction neighbours into [measurement inputs](icon-geometry.md). Use the project’s approved registry revision and the relevant lookup results. Keep meaning and confusable references available for human review even if their construction excludes comparison. A shared wheel alone does not explain a copied silhouette.

Import `reviewDrift` from `scripts/icon-drift.mjs`. Pass current entries in stable order, one per ID, master, state and target. Each has `drawing`, `options` for measurement and `dependencies`, an ordered list of direct and transitive component IDs and revisions. Supply resolved art again after changing a component. Optional `baseline` holds the same fields plus `status` set to `approved` for the same ID. A missing baseline stays visible. The pickup replay uses `driftTrial(before,after)` with two resolved reports. It explicitly labels the earlier proposal as the source and grants no approval.

```js
const cache = new Map()
const options = {cache,limit:8,near:0.12,drift:0.01,relations:[]}
const {review,stats} = reviewDrift(entries,options)
```

Peers share family, role, style, construction, state and optical master name. Give corresponding optical tiers a common name. The box, alignment origin, CSS slot, pixel phase, density, renderer, sampling and flattening settings must also match. State variants of one ID stay in separate groups. Supply no invented group fields to compare an incomplete drawing.

## Read the findings

Distance is the sum of absolute alpha differences divided by the sum of per-pixel maximum alpha. Zero means identical sampled ink. Distinct source geometry can rasterize identically. Empty unions are indeterminate. Keep thresholds with each review. The example values above are adjustable screening defaults.

- Exact copies share a digest of effective source geometry across IDs. A changed path spelling can instead appear as a resemblance.
- Resemblance covers different peer sources at or below `near`. Drift covers a changed source against its baseline at or above `drift`.
- Exact copies rank first. Remaining priorities use one minus distance for similar neighbours and distance for revisions. Input order breaks ties. `total` records the count before the limit. Recognition remains a human judgement.
- Each result includes the pair, source revisions, master, measurement digests, group, registered SVG overlay and deltas from first to second. Match the measurement digest to the SHA-256 of the JSON serialization of its report's `target`. The overlay shows shared dark ink, removed orange and added teal at the CSS slot. Only preview opacity rounds up to sixteenths. Compare painted bounds and matched clearances in source units, centroid shifts in CSS pixels and the two stroke samples. Missing probes leave the clearance unknown. Handle lengths alone do not trigger a review.

Pass an explicit relationship in `relations` to explain a pair. Include `from`, `to`, `fromRevision`, `toRevision`, `master`, `state`, `cssSize`, `deviceScale`, `status` set to `approved`, `kind`, `reason` and a `review` trigger. Kinds include alias, mirror, component, exception and acknowledged. A decision applies only at the named revisions and display context. Use the applicable family’s decisions and reassess them when their trigger occurs. The tool records these pairs in `explained`. It never writes an alias or approval.

## Incremental checks

Reuse a local Map for one catalogue and renderer version. Entries key the resolved input, target settings and dependency pins. Pair distances key the two inputs. Each review still visits comparable pairs and reapplies decisions and thresholds. Only changed inputs and pairs involving them need new measurements and distances. Overlays are built for the bounded result list. Discard the map to release old entries or obtain a clean run. Compare `review` directly across runs. Runtime and cache activity live separately in `stats`.

For a large family, pass a shortlist from [reference lookup](icon-lookup.md) as `neighbours: [['pickup','van'],['pickup','bus']]`. Each edge works in both directions. The index still checks all identical source digests and each approved baseline. Other resemblance checks cover only those edges. An empty list skips other resemblance checks. Omitting the option compares every pair in each group, which costs quadratic time. Report the scope with any findings.
