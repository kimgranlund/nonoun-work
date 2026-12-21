# Agent-readable design contracts

## Decide what owns each fact

Start from existing CSS, components, typed definitions, design decisions, writing guidance, asset masters and release evidence. Keep one editing location per fact. Different sources can own the intended and observed values. If they disagree, report a discrepancy with both sources and the affected scope. Do not let an extraction silently approve the current product.

For each surface expose the route from an agent entry file to a small manifest. Include public pages, documentation, plugins, embeds and exports. A useful request is “What can I show when a selection is missing?” The agent should find the decision, the relevant component, accepted vocabulary, valid actions, implementation and test without reading an entire site.

| Structure | Question | Minimum useful information |
|---|---|---|
| Manifest | Where do I start? | Format version, product, revision, audiences, supported contexts, record and schema locations, regeneration and checks |
| Registry | Which record is authoritative? | Stable IDs independent of filenames or display text, owner, source locator, example, dependencies and lifecycle |
| Taxonomy | How do I browse it? | Functional families, parent categories and independent facets such as platform, tier and density. Detect cycles |
| Ontology | How are records connected? | Allowed entity kinds, typed relationships, direction and cardinality. Examples include a component using a token, a pattern composing controls and an action requiring a condition |
| Lexicon | Which words identify this concept? | Preferred label, locale, meaning, aliases, discouraged terms, context and examples. Flag ambiguous lookups rather than guessing |
| Decision and evidence | May I rely on it? | Rationale, decision authority, applicability, known exceptions, superseded IDs, consumer, implementation revision, verification method, environment and result |
| Coverage report | What needs work? | Declared, discovered and exercised sets, missing items in either direction, unresolved conflicts, intentional omissions and review dates |

These are logical roles. One small file can cover several. At scale, index by ID and task and load the smallest relevant records. Generate reverse dependency lists, avoid maintaining both directions manually.

## Author and publish

1. Follow the repo's native authority. TypeScript projects can use typed objects with `as const satisfies`, exporting data-only JSON deterministically. JSON-first projects can validate at read time and generate types. A TS annotation cannot validate an external file. Consume untrusted input as data.
2. Use [DTCG Format](https://www.designtokens.org/tr/2025.10/format/) for token interchange where supported and [Resolver](https://www.designtokens.org/tr/2025.10/resolver/) for context resolution. Keep token references typed, detect cycles, missing aliases and unsupported combinations. Prefer a semantic layer between values and uses as discussed in [Paths’ foundations guide](https://www.paths.design/articles/design-system-foundations-guide). Token values and component behaviour have different schemas.
3. Use [JSON Schema 2020-12](https://json-schema.org/draft/2020-12) or the project’s established dialect for data shape. Add graph checks for target kinds, uniqueness, scopes and consistency. Use repository-relative paths, versioned schema IDs and an explicit root. Separate private file locators from public URLs. Reject path escape, secrets and internal notes in published output.
4. Keep design status, per-surface implementation, verification and public release independent. Require evidence before marking a shipped claim. Keep unsupported, absent, unknown and deliberately omitted distinct. Give changed IDs aliases, migration notes and a removal policy. Keep schema version and content revision separate.
5. Generate sorted stable exports, documentation, lookup and coverage views from the same records. Rebuild twice and compare. Fail on stale generated data. For changes to a rule, trace consumers and show which checks and guides need updates.

## Small working example

The [example manifest](../assets/example/system.json) is a fictional internal fixture. Its records combine registry, categories, terms and typed edges in one document. The [schema](../assets/system.schema.json) describes this compact profile. It illustrates a project contract, not a universal industry format. The token records point to base.tokens.json. The CSS is generated from this DTCG subset.

Run these examples in a disposable copy of the skill root with Node 20 or newer and npm. The CSS command emits the compiled result to standard output for comparison.

```sh
npm ci --ignore-scripts
node scripts/inspect.cjs assets/example/system.json
node scripts/inspect.cjs assets/example/system.json component.repair --context no-selection
node scripts/inspect.cjs assets/example/system.json "button ink"
node scripts/inspect.cjs assets/example/system.json --css
node scripts/inspect.cjs assets/example/system.json "fix selection"
node scripts/inspect.cjs assets/example/system.json action.repair --context no-selection
node scripts/inspect.cjs assets/example/system.json action.repair --context editable-selection
node --test && node scripts/fixture-check.cjs
```

The inspector validates this profile, resolves a term, includes related records and evaluates one declared context. It never executes record content or launches the example. Extend the profile to match a real owner's contracts or build a read-only adapter. Use the guide checks in [Verification](verification.md) to measure the rendered and deployed product.
