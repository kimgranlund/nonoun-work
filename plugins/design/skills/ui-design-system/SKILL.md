---
name: ui-design-system
description: Create, document, extend or audit a whole UI design system (brand, tokens, components, content, interaction, motion); NOT component code (ui-frameworks). Use for coverage, component sheets, UI component manifests for agents, or reconciling a guide with a product. NOT for palettes (ui-colors), lengths (ui-geometry), documentation sites (ui-docs-site), general manifests (context:agent-contracts) or one-off screens.
---

# UI design system

Write new guidance, examples and labels in American English. Keep product copy, quotations, official names and contract keys intact. Follow the user’s requested language or locale.

Help someone make a concrete design decision, find the implementation that owns it and check the result in a real product. Leave the next agent a short route to do the same.

Give every machine-readable deliverable (manifest, registry, taxonomy, lexicon) these properties, detailed in [agent-readable contracts](references/contracts.md):

- **Stable identity.** Each record has an ID that does not change with its name, file or position, and is never reused.
- **One owner per fact.** Each fact is edited in one place, in its owning project, and every other view is generated from it.
- **Typed relationships.** Each link names its kind, its direction and the kinds it may join. It grants no permission.
- **Validation.** The data is checked against the shape that ships with it, then for unique IDs, links that resolve and forbidden cycles.
- **Lookup by ID.** A name or alias resolves to one ID, and the reader loads only that record. Several matches return the choices; none returns unknown.

For more depth and a runtime reader, use `context:agent-contracts` if it is installed. Without it, the generator's own checks still run, but the paired validation, which builds and queries the output as a consuming agent would, does not: report it as not checked.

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
10. Preserve design intent through color conversion, optical adjustments and fallbacks.
11. Trace each binding in both directions, from decision to consumer and back.
12. Verify real behavior, record exceptions and distinguish measured results from release claims.

## Choose the job

- **Create** — Find representative product tasks, audiences, hosts and one brand application. Establish a small coherent example before expanding. Ask only about decisions with material consequences. Mark unresolved directions as proposals.
- **Extend** — Find the closest existing family. Check whether a variant, composition or naming fix covers the request. Show the difference in a real task. Update the owning code, examples, contracts and consumers in scope.
- **Document or extract** — Read existing authorities first. Generate the reference and agent index from them. Mark conflicting evidence. Preserve deliberate differences between hosts.
- **Audit or migrate** — Compare the spec, computed appearance, actual behavior, downloads and shipped build at named revisions. For a read-only request, report the smallest upstream fix and the verification steps. For a migration, retain aliases and document removals.

Create and audit also [ask what is missing](references/outside-list.md) against a list from outside, because a project's own checks see only what it already has. Ask once whether the project has a list of its own. If not, offer the Radix primitives as the list of parts and the twelve Radix color steps as the jobs of a palette. For a small project say that this is probably too much, and stop at the parts the product uses. Answer with a table (part, present, missing on purpose with a reason, open), and create nothing without a yes.

In create, put the scales in order before any component: raw values with the sizes first, then roles, then parts. Each layer reads only the one below. To calculate the sizes use `ui-geometry` if it is installed; [the order of work](references/outside-list.md#order-of-work-when-you-create) says what to do without it.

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
| Color spaces, precision, gamut and contrast | [Color management](references/color.md) |
| CSS ownership, cascade layers, selector budgets or host drift | [Style audit and shared regression suite](references/style-audit.md) |
| Source, graph and release enforcement | [Lint strategy](references/lint.md) |
| Labels, steps, errors and agent replies | Keep one term per thing in the UI, help and agent replies. Start an action with its verb and name the object where two are offered; name a field by its quantity, show the unit and keep the label visible after entry; make a repeated icon name its item; keep a toggle's name stable and its state separate; keep the visible words in the accessible name. Put a prerequisite or an irreversible consequence before the step, give one action per step and say what the reader should then see. Let a confirmation name the object, the consequence and a safe way out. Let an error say what went wrong, what was kept and the next valid action, promise undo only where it works, and let a reply say who acts, keep a suggestion, an attempt and a completed change apart, and report only a verified change. For more depth, use `ui-content` if it is installed. Record preferred terms, action, object, visible and accessible names, state, consequence and recovery in the existing component contract. Verify each affected surface. |
| Editorial standards and content inventory | When available, use brand-design:brand-methodology-rules for the author brief and audit queue. Otherwise record audience, decision, evidence, canonical source, destinations, owner and retest. |
| Component families, rich text, keyboard, states, motion | [Behavior and content](references/behavior.md) |
| TS or JSON, ownership, naming, lookup and publication | [Agent-readable contracts](references/contracts.md) |
| Release matrix, exceptions, browser probes and regression fixtures | [Conformance checks](references/conformance.md) |
| Comparing one guide control with its product counterpart | [Matched controls](references/conformance.md#compare-the-same-control) |
| Finding where the guide and the running product show different things, and copies in the guide | [Guide and product](references/drift.md) |
| Finding the controls of a guide that do nothing when they are used | [Press every control](references/press.md) |
| Proving adoption and finding drift | [Verification](references/verification.md) |
| Checking the guide as packaged, below its real path | [Packaged guide](references/verification.md#check-the-packaged-guide) |
| Documenting a product whose design is older than its guide | [Design archaeology](references/archaeology.md) |
| Finding which parts and color jobs are missing, and the order to build them in | [Ask what is missing](references/outside-list.md) |
| Comparing the guide with peer guides and planning what to build | [Peer comparison](references/comparison.md) |

Use the project's specialist skills when available for deep work on colors, geometry, materials, icons, content or implementation. Keep the design system responsible for relationships, consistency and the release boundary. Each reference works independently.

## Compare the guide with the running product

Use Node.js 22 or newer for the bundled scripts.

Use `scripts/drift.mjs` when a guide and a product both run, and somebody asks whether they still match: after a change to tokens, themes or a component, before a release, or when a control looks wrong although every name is right. It opens named controls on both sides, at rest, hovered, focused and pressed, in each theme and width, and prints each value that differs. It needs no preparation for up to five pairs. Run it in the project, which supplies Playwright; `<skill>` is this folder:

```sh
node <skill>/scripts/drift.mjs --pair 'guide.html .save => http://localhost:5173/settings .app-save'
```

For more controls it reads [a list, or the project's own list](references/drift.md#use-the-list-you-have). If the project already has a check that compares the two, run that one first and use this for what it leaves out.

It cannot see whether a control does anything ([the next command](#press-every-control-of-the-guide) looks for that), what no one listed, the elements inside a control, or a mistake that both sides share. It says which controls, states, themes and widths it looked at; repeat that in your report. Without a running product or without Playwright, report the comparison as not checked.

## Press every control of the guide

Use `scripts/press.mjs` before a guide is published or after its examples change, and when somebody reports a control that does nothing. It finds the controls of a page without a list, activates each by pointer and by keyboard on a fresh page, and names those where nothing changed, those that look available but refuse, and those that the page marks as an illustration. Requests, downloads and links to other pages are stopped and count as a reaction.

```sh
node <skill>/scripts/press.mjs guide.html
```

A reaction is no proof of the right reaction: read what each control did. If the project already tests its controls, run that first. The command also reads [the list for the comparison](references/press.md#use-the-list-you-have), and ends with what it did not look at; repeat that in your report.

## Check anatomy and return paths

For a live specimen, changing customer identity, export or multi-page guide, follow [anatomy and journeys](references/anatomy-journeys.md). Measure the control before magnifying it. Verify the same non-default selection survives the round trip and changes the rendered result. Independent presses alone cannot prove continuity.

## Build one traceable example

1. Inventory app, website, docs, embeds, exports and host adapters. Record each surface’s entry point and owner. Check package exports, existing tests, CSS, design files and product copy. Name the source of each observed fact.
2. For each applicable area, identify what's reused, missing, in conflict or explicitly unnecessary. Give missing pieces a priority based on user impact, recurrence and dependency. Never invent brand decisions, capabilities or passing checks to fill a template.
3. Prove one real workflow end to end. For instance, change a setting, wait for persistence, recover from failure and see the updated value. Include narrow, keyboard and motion-reduced cases. Use the installed implementation when possible. Label simulations visibly.
4. Make each decision once. Point examples, tests and machine-readable outputs back to that authority. Start with one manifest and a few records. Split by task when retrieval or ownership benefits. Keep internal provenance out of public bundles.
5. Verify the generated result against the product. Give a person a live guide with deep links and an agent an entry path, lookup example and repeatable checks. Distinguish what was proposed, approved, built, verified or released on each surface. Report untested combinations and the next decision.

A product-specific rule stays with its product. Import the method, then derive values from context. When designing the guide, lead with a working example and the decision it illustrates. Put experiments, editors and long comparisons on separately linked pages.

## Generate and check

Start with [the component generator](references/sheets.md#generate-a-local-reference) for an offline HTML catalog, per-component JSON, reverse links and a coverage report. It runs without installing packages. It emits a read-only resource catalog. Runtime compatibility needs the optional [paired check](references/contracts.md#check-a-release) with `context:agent-contracts`; without it, report runtime compatibility as not checked.

### Optional token and action fixture

For a runnable example use a disposable copy of this folder with npm. Run `npm ci --ignore-scripts`, `npm test` and `npm run check` there. Open [the example](assets/example/index.html) directly for a small selection workflow. The [agent contracts](references/contracts.md) explain lookup and CSS generation. Use the project's own tools in production.
