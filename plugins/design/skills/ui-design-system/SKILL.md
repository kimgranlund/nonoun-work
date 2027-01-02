---
name: ui-design-system
description: Create a combined brand and UI guide, or create, document, extend or audit a whole UI design system (brand, tokens, components, content, interaction, motion); NOT component code (ui-frameworks). Use for coverage, component sheets, UI component manifests for agents, or reconciling a guide with a product. NOT for palettes (ui-colors), lengths (ui-geometry), documentation sites (ui-docs-site), general manifests (context:agent-contracts) or one-off screens.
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

For a combined brand and UI system, follow [the brand foundation](references/foundations.md#combined-brand-and-ui-guide) before styling. Link the decisions from the first guide view and test them in the workflow below. For a narrow request like “document the pressed state of this button,” stay with that state. Trace the existing role, show the change from rest and check pointer and keyboard behavior. Skip strategy and territory work.

- **Create** from representative tasks, audiences, hosts and one brand application. Start with a small coherent example. Ask only about consequential decisions. Mark unresolved directions as proposals.
- **Extend** the closest family. Try a variant, composition or naming fix first. Show the difference in a real task. Update owning code, examples, contracts and consumers in scope.
- **Document or extract** from existing authorities. Generate the reference and agent index. Flag conflicts. Preserve deliberate host differences.
- **Audit or migrate** at named revisions. Compare the spec, computed appearance, behavior, downloads and shipped build where available. For read-only work, report the smallest upstream fix and how to verify it. When migrating, retain aliases and document removals.

For creation and audits, [ask what is missing](references/outside-list.md). Ask about a project list only if unanswered. If none, offer Radix primitives and the twelve Radix color steps. For small projects say this is probably too much and stick to parts in use. Report a table (part, present, missing on purpose with a reason, open). Create nothing without a yes.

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

When using specialists for colors, geometry, materials, icons, content or implementation, [carry decisions between steps](references/foundations.md#carry-decisions-between-steps). Keep the design system responsible for relationships, consistency and the release boundary. Each reference works independently.

## Compare the guide with the running product

Bundled scripts need Node.js 22+. Run both browser commands from a project with Playwright 1.49+ and its Chromium. Replace `<skill>` with this folder’s path and use your pages and selectors.

Use `scripts/drift.mjs` to compare a running guide and product after token, theme or component changes, before release or when a control looks wrong. For up to five pairs, give the addresses and selectors directly. It reports differences at rest, hovered, focused and pressed in each theme and width.

```sh
node "<skill>/scripts/drift.mjs" --pair 'guide.html .save => http://localhost:5173/settings .app-save'
```

For more controls it reads [a list, or the project's own list](references/drift.md#use-the-list-you-have). If the project already has a check that compares the two, run that one first and use this for what it leaves out.

It cannot see whether a control does anything ([the next command](#press-every-control-of-the-guide) looks for that), what no one listed, the elements inside a control, or a mistake that both sides share. It says which controls, states, themes and widths it looked at; repeat that in your report. Without a running product or without Playwright, report the comparison as not checked.

## Press every control of the guide

Before publishing a guide, after changing examples or when a control seems inert, run `scripts/press.mjs`. It finds controls, activates each by pointer and keyboard on fresh pages and lists inert controls, refusals and marked illustrations. Blocked requests, downloads and links to other pages count as reactions.

```sh
node "<skill>/scripts/press.mjs" guide.html
```

A reaction is no proof of the right reaction: read what each control did. If the project already tests its controls, run that first. The command also reads [the list for the comparison](references/press.md#use-the-list-you-have), and ends with what it did not look at; repeat that in your report.

## Check anatomy and return paths

For a live specimen, changing customer identity, export or multi-page guide, follow [anatomy and journeys](references/anatomy-journeys.md). Measure the control before magnifying it. Verify the same non-default selection survives the round trip and changes the rendered result. Independent presses alone cannot prove continuity.

## Build one traceable example

1. Inventory app, website, docs, embeds, exports and host adapters. Record each surface’s entry point and owner. Check package exports, existing tests, CSS, design files and product copy. Name the source of each observed fact.
2. For each applicable area, identify what's reused, missing, in conflict or explicitly unnecessary. Give missing pieces a priority based on user impact, recurrence and dependency. Never invent brand decisions, capabilities or passing checks to fill a template.
3. When auditing sources, trace each shared role through aliases to every use in the same host, theme and state. For example, adapt `grep -nE -- '--action|#[[:xdigit:]]' tokens.css parts.css` to find token references and possible hex literals. Inspect other color forms by hand. Cite both values at file:line and the rule that decides. If project policy requires both buttons to use `--action`, `tokens.css:2` (`#163480`) governs. Propose replacing Reset’s copy at `parts.css:2` (`#183480`) with `var(--action)` like Save and rechecking both. Without clear authority leave the decision open. For source-only audits, report runtime checks as unverified and stop.
4. Prove one workflow end to end with the installed implementation when possible. Check persistence, recovery, narrow layouts, keyboard and reduced motion. Label simulations visibly.
5. For a combined guide, start at the delivered entry point. Can a reader find the idea, explain the primary action and recover from the hard case using the linked decisions? Follow each link and check the source revision. A gallery or empty outline fails. Try the [repair example](references/repair-guide.md).
6. Link examples, tests and outputs to each decision’s owner. Start with one manifest and a few records. Split for retrieval or ownership. Keep internal provenance private. Verify against the product. Provide guide deep links, agent entry point, lookup example and repeatable checks. Report proposed, approved, built, verified and released work by surface, gaps and next decision.

A product-specific rule stays with its product. Import the method, then derive values from context. When designing the guide, lead with a working example and the decision it illustrates. Put experiments, editors and long comparisons on separately linked pages.

## Generate and check

Start with [the component generator](references/sheets.md#generate-a-local-reference) for an offline HTML catalog, per-component JSON, reverse links and a coverage report. It runs without installing packages. It emits a read-only resource catalog. Runtime compatibility needs the optional [paired check](references/contracts.md#check-a-release) with `context:agent-contracts`; without it, report runtime compatibility as not checked.

### Optional token and action fixture

In a disposable copy of this folder with npm and `NODE_PATH` unset, run `npm ci --ignore-scripts`, `npm test` and `npm run check`. Open [the example](assets/example/index.html) directly. See [agent contracts](references/contracts.md) for lookup and CSS generation. Use project tools in production.
