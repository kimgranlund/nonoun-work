# Offline walkthrough

The example is a simulated library. It has no integration with a real tool, host, identity provider or policy service. Its status output never authorizes a call. Work in a disposable copy of the skill with Node 22+, npm and a shell. Run the following from the copy's root. The installed local copy may already have dependencies.

```sh
npm ci --ignore-scripts
npm test
work=$(mktemp -d)
src=assets/example
bundle="$work/bundle"
node scripts/cli.mjs build "$src" "$bundle"
node scripts/cli.mjs check "$src" "$bundle"
node scripts/cli.mjs resolve "$bundle" proof
node scripts/cli.mjs plan "$bundle" id:preview "$src/host.json" "$src/preview-args.json"
```

The preview resolves to one active action. A valid PNG request with a selection yields `ready-for-host-check`. Try each of these boundary cases individually. They deliberately exit 2.

```sh
node scripts/cli.mjs resolve "$bundle" export
node scripts/cli.mjs resolve "$bundle" "ship now"
node scripts/cli.mjs plan "$bundle" id:publish "$src/host.json" "$src/publish-args.json"
```

“Export” returns both senses. “Ship now” is retired. Publishing to the team channel needs a ready destination. In a **separate simulated host file** add `channel-ready` to facts, then rerun the final command with that file. It should still stop at `needs-approval`. Actual host facts and approval must come from the trusted host.

### Try a change

In a disposable copy, add “quick look” to preview’s aliases in the lexicon. Advance the model revision and the **simulated** host revision together. Keep the old bundle, run `check` against the edited sources and expect failure. Build into a new directory and resolve “quick look”. It should lead to preview. Planning against a host that still reports the older revision should stop. In a real system read the version from the host independently.

For a producer that already owns a domain catalogue, see [read-only resource catalogues](catalog.md). The same commands accept that projection as a file in place of the source directory.

## Two agents on one host

In this fictional shop, Orders takes orders and cannot refund. Only Returns may refund, with approval, up to USD 50.00 total per order, inclusive. Above that, stop and refer the whole request to the shop manager. Never split it.

Both agents see both actions. The [Orders](../assets/shop/orders.json) and [Returns](../assets/shop/returns.json) fixtures simulate separate host observations for order O1 with no previous refund. Match each action's `requires` to host `facts`. The manifest's `owner` maintains the definition. It grants no rights.

After setup above, use the same shell. Run each plan individually because each deliberately exits 2.

```sh
shop=assets/shop
out="$work/shop"
node scripts/cli.mjs build "$shop" "$out"
node scripts/cli.mjs check "$shop" "$out"
node scripts/cli.mjs resolve "$out" refund
node scripts/cli.mjs plan "$out" id:take-order "$shop/orders.json" "$shop/new.json"
node scripts/cli.mjs plan "$out" id:refund "$shop/orders.json" "$shop/5000.json"
node scripts/cli.mjs plan "$out" id:refund "$shop/returns.json" "$shop/5000.json"
node scripts/cli.mjs plan "$out" id:refund "$shop/returns.json" "$shop/5001.json"
```

Expect `needs-approval`, `blocked` (missing `refund-allowed`), `needs-approval`, then `invalid-input` at `/usdCents`. The [refund schema](../assets/shop/items/refund.manifest.json) caps one request. Input errors precede fact checks and omit recovery, so the consumer handles escalation. At dispatch the trusted host must verify the caller, approval and order balance and enforce the cumulative limit atomically.

## File roles

| Read | Role |
|---|---|
| [Model](../assets/example/model.json) | Release revision, categories and typed, directed predicates |
| [Lexicon](../assets/example/lexicon.json) | English labels, aliases and retired terms keyed to item IDs |
| [Preview](../assets/example/items/preview.manifest.json) and [publish](../assets/example/items/publish.manifest.json) | One action per file with a constrained argument schema, effect, required facts, output description and recovery |
| [Asset](../assets/example/items/asset.manifest.json) and [channel](../assets/example/items/channel.manifest.json) | Resource endpoints, separate from actions |
| [Host](../assets/example/host.json), [preview arguments](../assets/example/preview-args.json) and [publish arguments](../assets/example/publish-args.json) | Request-time fixtures excluded from the generated bundle |
| [Schema](../assets/contracts.schema.json) | Draft 2020-12 definitions for source records, argument declarations, host and index |
| [Reader and builder](../scripts/contracts.mjs) | Parsing, validation, deterministic projection, lookup and advisory preflight |

## What the example guarantees

- The source folder holds `model.json`, `lexicon.json` and an `items/` directory of `<id>.manifest.json` files. Each ID has one term. The builder checks IDs, category parents, cycles, link endpoint kinds, active dependencies, retired labels and the correspondence of external writes to write edges.
- The output directory must be new. Publish only after a successful check. The generated `registry.json` maps terms to candidates and records the source digest. An item resolves to `<id>.json` with projected meanings, labels and its original constraints. The reader needs only the registry and one selected record. Its digest checks consistency against a trusted index. Run `check` against trusted source before use to detect stale or extra files.
- Lookups reserve `id:` for canonical IDs. English terms use NFC, trimming, lowercase and whitespace folding. Ambiguous, unknown, retired and deprecated cases stop. A resource cannot be planned as an action.
- Planning checks revision and host availability, validates supplied arguments without coercion or defaults, then tests required facts. `invalid-input` reports paths. `blocked` reports missing facts and recovery. Write readiness always requires a further approval decision.
- Exit 0 means build, check, unambiguous resolution or readiness for a host check. Exit 2 is a domain stop. Exit 1 indicates an invalid file, inconsistent bundle, bad invocation or other tool error. Read the JSON state as well as the exit code.

## Adaptation limits

This miniature profile accepts English, one release, one parent per category, one public visibility scope, two kinds, read and external-write effects, and bounded flat arguments. Files are local regular JSON up to 1 MiB each. Use small trusted directories. The reader checks duplicate keys and limits numeric values. It does not sandbox untrusted directories, authenticate a registry, verify live state or validate actual tool results. The output description is illustrative. In production bind a result schema and verify the receipt.

To adapt, map existing stable IDs, categories, terms and signatures through a project-owned exporter into a temporary source folder. Retain unmapped items and unsupported effects in a gap report. Never turn an unknown effect into a read. Keep real permissions and secrets outside the exporter. Compare one round trip against the actual consumer and exercise a rejected request. The generator is optional and its field names are local conventions.
