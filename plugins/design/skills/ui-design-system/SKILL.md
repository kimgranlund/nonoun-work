---
name: ui-design-system
description: Create, document, extend or audit a whole UI design system (brand, tokens, components, content, interaction, motion); NOT component code (ui-frameworks). Use for coverage, component sheets, UI component manifests for agents, or reconciling a guide with a product. NOT for palettes (ui-colors), lengths (ui-geometry), general manifests (context:agent-contracts) or one-off screens.
---

# UI design system

Help someone make a concrete design decision, find the implementation that owns it and check the result in a real product. Leave the next agent a short route to do the same.

For every machine-readable deliverable use `context:agent-contracts` (local `agent-contracts`) for contract design, identity, relationships, validation and runtime lookup. Follow the [UI mapping and paired checks](references/contracts.md) for manifests, registries, taxonomies and lexicons. Keep the component definitions and token values in their owning project.

## Choose the job

- **Create** — Find representative product tasks, audiences, hosts and one brand application. Establish a small coherent example before expanding. Ask only about decisions with material consequences. Mark unresolved directions as proposals.
- **Extend** — Find the closest existing family. Check whether a variant, composition or naming fix covers the request. Show the difference in a real task. Update the owning code, examples, contracts and consumers in scope.
- **Document or extract** — Read existing authorities first. Generate the reference and agent index from them. Mark conflicting evidence. Preserve deliberate differences between hosts.
- **Audit or migrate** — Compare the spec, computed appearance, actual behaviour, downloads and shipped build at named revisions. For a read-only request, report the smallest upstream fix and the verification steps. For a migration, retain aliases and document removals.

## Read selectively

| Need | Read |
|---|---|
| Classifying components, choosing a sheet or generating a manifest | [Taxonomy, templates and generator](references/sheets.md) |
| Finding a control by its visible words, or linking to one example state | [Search and state links](references/sheets.md#find-a-control-by-its-visible-words) |
| Coverage, tiers, visual choices and layout | [Foundations](references/foundations.md) |
| Naming, scales, alias hierarchy and context resolution | [Design tokens](references/tokens.md) |
| Colour spaces, precision, gamut and contrast | [Colour management](references/colour.md) |
| CSS ownership, cascade layers, selector budgets or host drift | [Style audit and shared regression suite](references/style-audit.md) |
| Source, graph and release enforcement | [Lint strategy](references/lint.md) |
| Component families, rich text, keyboard, states, motion | [Behaviour and content](references/behaviour.md) |
| TS or JSON, ownership, naming, lookup and publication | [Apply agent-contracts](references/contracts.md) |
| Release matrix, exceptions, browser probes and regression fixtures | [Conformance checks](references/conformance.md) |
| Comparing one guide control with its product counterpart | [Matched controls](references/conformance.md#compare-the-same-control) |
| Proving adoption and finding drift | [Verification](references/verification.md) |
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
