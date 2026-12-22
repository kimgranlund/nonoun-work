# From a design principle to a project policy

Use this reference when setting direction, choosing a default or deciding whether a finding should block a release. Start with one change a maintainer expects to make. Ask what should change with it, what should stay fixed and how someone could tell.

## Classify the guidance

| Level | Question | Example | How to use it |
|---|---|---|---|
| Principle | Which outcome must survive a redesign? | A person using the keyboard can always locate focus. | Preserve the outcome across technologies. |
| Recommended default | What would we try first? | Draw a separate focus outline that survives hover and selection. | Test it in the host. An equally effective technique can replace it. |
| Project policy | What has this project adopted, where and on whose authority? | In a particular kit, every selected toolbar key retains the approved focus ring while hovered. | Cite the decision, identify applicable controls and test the combined state. |

A default becomes policy through an explicit decision by the project. A common implementation is an observation. A design experiment is a proposal. If the guide, implementation and tests disagree, report the conflict and their revisions. Preserve applicable accessibility and platform requirements independently of local preferences.

For a new policy record a stable ID, purpose, authority, owner, scope, requirement, positive example, failing example and check. Identify the effective version and any review date. Keep approval, enforcement, observed compliance and release status separate. Only block on a rule within its scope or an applicable requirement. Report reproducible usability defects even when a local rule is missing.

## Decide what belongs in the system

- **Start with relationships.** Establish the smallest foundation needed for a real workflow. Build a representative component and a composition before generalising. Keep one editable authority for each decision and preserve the rationale in its record.
- **Share by intent.** Ask whether a change should affect both consumers. A brand mark and an error message may share a red today and still need separate roles. A slider and a switch can share a track role if the team wants them to evolve together.
- **Keep variation predictable.** Express recurring differences as independent axes such as product tier, theme, material, density, direction, contrast and motion. Define valid combinations, fallback and precedence per property. Avoid creating a variant for every combination.
- **Keep the model small.** Reuse an existing role before adding another. A one-off width can remain a local calculation. Add a component token when a part needs independent evolution or a supported override. Make the ownership boundary visible to consumers.

## Choose token structure and scales

A useful starting path is **reference → semantic → optional component → rendered property**. A reference names a typed value or scale step. A semantic role expresses purpose across contexts. A component binding gives a variant or part its own contract. A component can consume a semantic role directly. Preserve established naming and alias structures when they support the same decisions.

Use consistent segment order and controlled terms. Keep units, source precision and colour spaces intact. Retain the alias chain alongside resolved diagnostics. Treat published names as APIs. Check transformations for collisions, identify consumers before changing a role, preserve migration aliases and document removals. See [token design](tokens.md) for naming, ladders, resolution and interchange.

For each ladder identify its purpose, anchors, progression, meaningful adjacent steps and justified exceptions. Check neighbouring samples together at intended sizes. Remove redundant steps only after checking their consumers.

| Scale | What to test |
|---|---|
| Colour | Perceptual progression and actual foreground/background pairs after mapping and compositing |
| Spacing | Rhythm of related padding, gaps, margins and gutters across widths |
| Typography | Hierarchy, fallback, optical size, weight, leading, tracking and legibility |
| Geometry | Relationship between face, content, hit area, icon and alignment |
| Curvature | Nested contours, insets, corner families and fallback shape |
| Stroke | Optical weight at output sizes, scaling and joins |
| Elevation | Surface hierarchy, contact and cast shadows under the same lighting |
| Motion | Timing, interruption, continuity and reduced-motion alternatives |
| Density | Information per area, readability and reachable targets at each setting |
| Opacity | Result over each permitted backdrop, including overlapping states |

## Separate physical and semantic decisions

**Colour** describes chromatic values. **Surface** identifies the object's place in a hierarchy. **Material** combines face, ink, edge, shadow and texture. **State** describes the current interaction or value. **Mode** adapts these decisions to a context. Specify foreground with background, keep functional roles independent of decoration and test nested surfaces.

Prefer OKLCH for designing perceptual ramps and floating-point sRGB for precise sRGB sources. Preserve an existing tagged master. Use hex when the output precision is sufficient. Check gamut, alpha and contrast on the rendered pair. See [colour management](colour.md).

For geometry, try a relationship before duplicating dimensions. In a compact text control, a 28 px face and 12 px type suggest an 8 px inline inset from half the difference. That example estimates horizontal breathing room. Check the line box, borders, glyphs, target and focus ring separately. Test long labels, actual sizes, zoom and both directions. Document optical corrections and their range. See [foundations](foundations.md#visual-decisions).

## Preserve evidence across the lifecycle

Trace a decision from the owning record through selectors, matched declarations, winning binding, alias chain and computed result. Follow reverse links to see which consumers a change affects. Check real interaction and the shipped build separately. Use [agent-readable contracts](contracts.md) for the views and [conformance](conformance.md) for evidence.

Start migration with a measured baseline. Validate types and aliases, parse source, check generated outputs, exercise the real host and require a deliberate defect to fail for the intended reason. Scope exceptions to the affected property, state, host and revision with an owner, reason, evidence and review date. Follow [lint and rollout](lint.md) for enforcement.
