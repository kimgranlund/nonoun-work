---
name: ui-design-system
description: Create, document, extend or audit a whole UI design system (brand, tokens, components, content, interaction, motion); NOT component code (ui-frameworks). Use for coverage, component sheets, UI component manifests for agents, or reconciling a guide with a product. NOT for palettes (ui-colors), lengths (ui-geometry), general manifests (context:agent-contracts) or one-off screens.
---

# UI design system

Help someone make a concrete design decision, find the implementation that owns it and check the result in a real product. Leave the next agent a short route to do the same.

For every machine-readable deliverable use `context:agent-contracts` (local `agent-contracts`) for contract design, identity, relationships, validation and runtime lookup. Follow the [UI mapping and paired checks](references/contracts.md) for manifests, registries, taxonomies and lexicons. Keep the component definitions and token values in their owning project.

## Guiding principles for CSS and design tokens

Distinguish a **principle** (the outcome to protect), a **recommended default** (a starting choice) and a **project policy** (an adopted rule with a source and scope). Follow the project's supported conventions. When authority is missing or conflicting, flag the question. Only report a policy violation against an applicable rule.

1. Start with the user task and the system relationships it needs.
2. Give each reusable decision one editable authority. Generate its other representations.
3. Name tokens by purpose. Share a role when its consumers should change together.
4. Keep scales small, typed and precise. Derive meaningful relationships.
5. Introduce a new token, variant or layer only when it earns independent control.
6. Give each property an owner. Compose components through their public contracts.
7. Make cascade precedence explicit and keep selectors easy to override intentionally.
8. Bound context and inheritance. Adapt to the available space in each host.
9. Specify combined states. Protect focus, geometry, accessibility and user preferences.
10. Preserve design intent through colour conversion, optical adjustments and fallbacks.
11. Trace each binding in both directions, from decision to consumer and back.
12. Verify real behaviour, record exceptions and distinguish measured results from release claims.

## Choose the job

- **Create** — Find representative product tasks, audiences, hosts and one brand application. Establish a small coherent example before expanding. Ask only about decisions with material consequences. Mark unresolved directions as proposals.
- **Extend** — Find the closest existing family. Check whether a variant, composition or naming fix covers the request. Show the difference in a real task. Update the owning code, examples, contracts and consumers in scope.
- **Document or extract** — Read existing authorities first. Generate the reference and agent index from them. Mark conflicting evidence. Preserve deliberate differences between hosts.
- **Audit or migrate** — Compare the spec, computed appearance, actual behaviour, downloads and shipped build at named revisions. For a read-only request, report the smallest upstream fix and the verification steps. For a migration, retain aliases and document removals.

## Read selectively

| Need | Read |
|---|---|
| Deciding what to recommend, adopt or enforce | [Principles, defaults and project policies](references/principles.md) |
| Assigning style ownership, cascade order, contexts and overrides | [CSS architecture](references/css-architecture.md) |
| Choosing selectors, states, specificity budgets and lint boundaries | [Selector taxonomy](references/selector-taxonomy.md) |
| Classifying components, choosing a sheet or generating a manifest | [Taxonomy, templates and generator](references/sheets.md) |
| Finding a control by its visible words, or linking to one example state | [Search and state links](references/sheets.md#find-a-control-by-its-visible-words) |
| Coverage, tiers, visual choices and layout | [Foundations](references/foundations.md) |
| Naming, scales, alias hierarchy and context resolution | [Design tokens](references/tokens.md) |
| Colour spaces, precision, gamut and contrast | [Colour management](references/colour.md) |
| CSS ownership, cascade layers, selector budgets or host drift | [Style audit and shared regression suite](references/style-audit.md) |
| Source, graph and release enforcement | [Lint strategy](references/lint.md) |
| Labels, steps, errors and agent replies | Keep one term per thing, start an action with its verb and name the object where two are offered, put a prerequisite or an irreversible consequence before the step, and let an error say what went wrong, what was kept and the next valid action. For more depth, use `ui-content` (task language) if it is installed. Record preferred terms, action, object, visible and accessible names, state, consequence and recovery in the existing component contract. Verify each affected surface. |
| Editorial standards and content inventory | When available, use brand-design:brand-methodology-rules for the author brief and audit queue. Otherwise record audience, decision, evidence, canonical source, destinations, owner and retest. |
| Component families, rich text, keyboard, states, motion | [Behaviour and content](references/behaviour.md) |
| TS or JSON, ownership, naming, lookup and publication | [Apply agent-contracts](references/contracts.md) |
| Release matrix, exceptions, browser probes and regression fixtures | [Conformance checks](references/conformance.md) |
| Comparing one guide control with its product counterpart | [Matched controls](references/conformance.md#compare-the-same-control) |
| Proving adoption and finding drift | [Verification](references/verification.md) |
| Checking the guide as packaged, below its real path | [Packaged guide](references/verification.md#check-the-packaged-guide) |
| Documenting a product whose design is older than its guide | [Design archaeology](references/archaeology.md) |
| Comparing the guide with peer guides and planning what to build | [Peer comparison](references/comparison.md) |

Use the project's specialist skills when available for deep work on colours, geometry, materials, icons, content or implementation. Keep the design system responsible for relationships, consistency and the release boundary. Each reference works independently.

## Build one traceable example

1. Inventory app, website, docs, embeds, exports and host adapters. Record each surface’s entry point and owner. Check package exports, existing tests, CSS, design files and product copy. Name the source of each observed fact.
2. For each applicable area, identify what's reused, missing, in conflict or explicitly unnecessary. Give missing pieces a priority based on user impact, recurrence and dependency. Never invent brand decisions, capabilities or passing checks to fill a template.
3. Prove one real workflow end to end. For instance, change a setting, wait for persistence, recover from failure and see the updated value. Include narrow, keyboard and motion-reduced cases. Use the installed implementation when possible. Label simulations visibly.
4. Make each decision once. Point examples, tests and machine-readable outputs back to that authority. Start with one manifest and a few records. Split by task when retrieval or ownership benefits. Keep internal provenance out of public bundles.
5. Verify the generated result against the product. Give a person a live guide with deep links and an agent an entry path, lookup example and repeatable checks. Distinguish what was proposed, approved, built, verified or released on each surface. Report untested combinations and the next decision.

A product-specific rule stays with its product. Import the method, then derive values from context. When designing the guide, lead with a working example and the decision it illustrates. Put experiments, editors and long comparisons on separately linked pages.

## Generate and check

Start with [the component generator](references/sheets.md#generate-a-local-reference) for an offline HTML catalogue, per-component JSON, reverse links and a coverage report. It runs with Node 20+ without installing packages. It emits a read-only resource catalogue. [Build and check it](references/contracts.md#check-a-release) with the companion skill before claiming runtime compatibility.

### Optional token and action fixture

For a runnable example use a disposable copy of this folder with Node 20+ and npm. Run `npm ci --ignore-scripts`, `npm test` and `npm run check` there. Open [the example](assets/example/index.html) directly for a small selection workflow. The [agent contracts](references/contracts.md) explain lookup and CSS generation. Use the project's own tools in production.
