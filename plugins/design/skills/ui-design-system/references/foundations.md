# Foundations and coverage

Start with evidence from one frequent workflow, one edge case and one outward-facing surface where available. Ask which constraints define the product, where expression can expand, and who can approve a departure. Keep a coverage ledger with area, applicability, owner, existing evidence, gaps, next action and test. “Unknown” warrants investigation. “Out of scope” needs a reason.

## Brand minimum

Write one sentence saying who the product serves, what it enables and the idea that connects visual and verbal choices. Keep claims tied to evidence. Identify a few characteristic words and what each changes in the work. For each candidate territory show a comparable product moment and brand application, the recurring visual device, what to avoid and how to choose. Preserve the difference between direction and adoption.

Inventory the mark, wordmark, horizontal and stacked lockups, color and inverse treatments, small-size variants, motion permission and assets. Measure alignment from a declared landmark, including asymmetric optical centers. Record clear space, minimum legible use, background restrictions, production formats and rights. Include a failure specimen. A missing mark is an open design task. Derive voice from real labels, instructions, errors and confirmations. Include a tone shift for bad news.

## Combined brand and UI guide

1. Reuse the project's working foundation. If it needs work, use `brand-system` when available. It can draw on `brand-design:check-brand-orientation` for evidence and `brand-design:make-brand` for a draft. With any peer missing, name the deeper work skipped and continue here. Follow the brief through the owner's decision, observed use and any test. Preserve approved decisions within their scope. Mark conflicts and unknowns. Draft only gaps, marking assumptions and what would change them. Give the audience a reason to choose this promise over their alternative. Keep a new draft in the response unless authorized to write it.
2. Beside the opening example, state the choice and link directly to the idea, audience, promise, pillars, creative territories, voice and unresolved decisions. Show status at the point of use. Use stable destinations in one project-owned source or generate those views from it. Keep private excerpts, locators and provenance out of public output. Link only shareable material there. If unavailable, flag the gap and keep the full trace internal. A draft grants no approval or permission to publish.
3. Follow one task from evidence through each pillar to a component or copy decision. Show the primary action, review, failure and recovery, and an outward-facing application. Explain a tempting shortcut, its harm and the cost of refusing it. If direction is open, compare two expressions of the same principle across those moments. Vary visual devices and wording, hold the task and protections fixed, and say what evidence favors each. Logo variants alone count as one direction. If settled, test the chosen direction.
4. Record which source revision informed the examples. In a disposable copy change a decision, then reload or rebuild and check the affected examples against it. If stale, report drift with the changed decision, affected uses and what to retest. Reconcile before claiming agreement. A working link alone cannot detect changed meaning.

## Separate independent axes

- **Expression** — functional product, editorial or guidance, and expressive brand are useful starting points. List what carries across and what can vary, including type, illustration, color and motion. Shared product controls embedded on marketing pages keep their interaction rules.
- **Environment** — record supported themes, contrast preferences, input methods, platforms, direction, density, host overrides and reduced motion independently. Define defaults, unsupported combinations and override order. Test interactions between axes.
- **Token structure** — raw values → semantic roles → optional component bindings. A role explains intent. A component binding earns its place when it needs independent evolution. Avoid duplicating a value for every combination of axes.

## Visual decisions

| Area | What to establish | Proof |
|---|---|---|
| Color | Neutral and accent ramps, text and icon roles, status and data palettes, foreground/background pairs including overlays, disabled and selected combinations | Resolve both sides on the real backdrop, measure after compositing, check color-independent cues and forced colors |
| Surfaces and materials | Canvas, panel, control, recess, floating layer and scrim. For each specify fill, ink, edge, occlusion, elevation, pressed response and fallback when transparency or blur is unavailable | Compare adjacent levels in context. Separate contact, cast and highlight only when justified. A shadow cannot carry the only essential boundary |
| Typography | Families, licenses, fallbacks, role scale, weight, leading, tracking, measure, numerals, units, signs and truncation | Test real UI, long text, accents, mixed scripts, large text and font failure. Evaluate native spacing first |
| Iconography | Families, metaphors, grid, keylines, weight, joins, caps, curves, angles, counters, optical size, label policy, RTL mirroring and motion | Compare related marks at equal and deployed sizes, then enlarged. Inspect junctions, clipping, dot placement, optical alignment and high contrast |
| Geometry | Choose a base unit from baseline, type and hit targets. Define spacing factors, optical exceptions, insets, strokes, nested corners, curvature and fallback radii | Measure visible face, content box, hit box and focus ring separately. Test nested surfaces and fractional zoom |
| Layout | Content-driven breakpoints, max measures, column count, margin, gutter, stack rhythm, alignment, safe areas, scroll ownership, overlays and density | Stress long labels, RTL, container widths, line wrap, zoom, sticky elements and portal positioning |

For equal columns use (available width − both margins − total gutters) / column count. Check minimum usable width before adding a column. For controls, (face height − type size) / 2 is a possible inline inset to test, distinct from line-box centring. Adapt for icons and stroke thickness. An inner concentric circular corner usually starts at outer radius minus inset, clamped to zero. Test the rendered curvature. None of these relationships dictates one product’s pixel sizes.

Build a specimen using the same content, subject and scale in every alternative. Name the variable and the decision criterion. Keep the identity artwork and the live UI palette separately addressable even where they share colors.

## Linked sizes

Record the active profile. In a linked theme, trace body size to text step, height and control unit. Trace layout density separately to layout unit. Use the project's published rows or the ui-geometry linked profile for the lengths. Test a second height because text and control units can coincide at the standard size.
