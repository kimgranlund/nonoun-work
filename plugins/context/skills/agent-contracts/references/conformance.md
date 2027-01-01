# Verify a release and its evidence

Use this optional profile across consumers including `design:ui-design-system`. Keep the project’s own definitions. Use a small adapter for each release. For a label or operation alone use [catalogue lookup](catalog.md).

## Run the reference

In a disposable skill copy with Node 22+ run `npm ci --ignore-scripts`, then run the following commands. The [example](../assets/conformance/release.json) and [receipts](../assets/conformance/report.json) are fictional.

```sh
node scripts/conformance.mjs assets/conformance/release.json
node scripts/conformance.mjs assets/conformance/release.json assets/conformance/report.json
npm test
```

The first command checks dependencies and lists expected targets and the release digest. The second matches every observation to one expected target. To start an exception register and evidence report, run `node scripts/conformance.mjs assets/conformance/release.json --template` and save its output separately. Every check starts unknown. The commands use the [exchange schema](../assets/conformance.schema.json) and [checker](../scripts/conformance.mjs). Exit 0 means current graph or passing assessment, 1 means invalid input, 2 means a valid result requiring interpretation. Inspect the state and counts. No command publishes anything.

## Build the graph

1. Start with a trusted list of what the consumer actually reads. Compare that list with the release graph and the files on the intended public route. Include side registries, schemas, recipe inputs and capabilities. Trace which independently delivered resources may change. No validator can discover a dependency the producer hid from both inventories.
2. Use sibling JSON envelopes with stable IDs, version, audience, provided features and required dependencies. See [root](../assets/conformance/guide.json) and [dependency](../assets/conformance/symbols.json). Pin exact bytes with lowercase SHA-256 in the release index. Use a new directory for each snapshot. Keep paths flat and each JSON file within 1 MiB. Model external binary assets in a project-specific receipt and verify those actual bytes with the native checker.
3. Require an exact supported version and every needed capability on each edge. A version alone can cover both an older payload and one with new optional fields. Verify each advertised feature against real data with a domain check. Never just re-pin an untrusted release. Validate public links separately from internal provenance. An internal source name need not be a public file. Reject private dependency edges in a public graph.
4. Keep release dependencies acyclic and reachable. Separate that graph from typed domain relationships. A sheet **illustrates** a component, a control **uses-token** or **renders-icon**, and an adapter **implements** an interface. Only **composes** establishes containment. Define endpoint kinds and inverses in the producer. Scope canonical IDs such as `control.history` and `icon.history`. Resolve `id:icon.history` exactly. Present choices for a shared label. See [scoped lookup tests](../tests/catalog.test.mjs). Use [meaning](meaning.md) for aliases and retirement.
5. Freeze the index before observing. Bind the external evidence report to the exact release digest and source revision. Keep the report outside the hashed dependency graph. Pin changed environments, renderers and inputs in new target keys or releases. Compare public artifacts with a retained build. Digest equality cannot authenticate a publisher, prove an observation or detect a stale snapshot when both files were rolled back. Use an independently trusted expected revision.

## Seven independent questions

Declare each target by subject, surface, variant and environment. Include browser/version, appearance, input and host identity where relevant. Preserve design decisions independently of implementation status. The example profile uses a product adoption claim for publication. A guide demo can be published as documentation while the depicted product remains unshipped. Record those as different subjects.

| Check | Evidence to request |
|---|---|
| declared | Which requirement, decision and owner apply? |
| resolved | Which actual value, path, capability or dependency was selected? |
| rendered | What appeared in the target host or returned representation? |
| behavioural | Which input changed what, and how did rejection or recovery work? |
| accessible | Could the intended consumer perceive and operate it with relevant adaptations? |
| published | Which approved implementation was actually delivered to this audience? |
| verified | Which independent check reproduced the claim on this artifact? |

Record `pass` with an evidence locator, `fail` with evidence and reason, `unknown` with a missing fact, or `not-applicable` with a scoped rationale. Only an approved, implemented target can claim product publication. Leave verification unknown on pending or failing dimensions. Use not-applicable for verification only when the whole target is out of scope. The checker lists these target keys in `excluded`. Review each exclusion before signing off on the remaining targets. `accepted-exception` preserves the observation, reason, owner, decision reference and UTC review date (`reviewBy`, inclusive). Use the report’s target and dimension as its scope. Review overdue exceptions again. Never infer approval from an exception. The checker validates the evidence structure. Reviewers must still inspect the receipts.

## Prove the checker can fail

Use the synchronous `challenge(fixture, check, cases)` export with trusted test code. Each case supplies a name, an edit function and an expected diagnostic regex. The clean control must pass. Each test receives a fresh clone and the validator must throw for the intended reason. First change just the bytes. Then recompute dependent copies and pins after changing one semantic fact. Verify a missing dependency, old capability set, invalid unit, inaccessible source, conflicting lifecycle, omitted context, expired exception and stale evidence separately. Keep the old supported fixture passing on its own. The example adapter accepts the earlier reader and payload together, rejects the same payload with a new reader, and checks the presence and positive numeric size of each advertised drawing. Apply equivalent checks to units, enumerations, cardinalities and referenced IDs in the actual serialized release. See [negative controls](../tests/conformance.test.mjs). Never load executable checks from the records under test.
