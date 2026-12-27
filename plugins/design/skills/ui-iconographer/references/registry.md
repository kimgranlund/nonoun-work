# Registry and release

## Trace the live family

Search the component library, local SVGs, CSS masks, form affordances, inline paths, pseudo-elements, font glyphs and generated assets. A toolbar can bypass the shared icon helper. Map each use back to one source, including duplicates at other sizes. Group by meaning and surface. Mark definitions without a live consumer separately.

Use the existing project contract. If there is none, start with the [family template](family.template.json) and map its decisions to the records below. See the [authoring process](family.md) for how the rules carry over to new drawings.

| Record | Values to carry |
|---|---|
| Family | coordinate system, optical sizes, keylines, stroke or fill, caps, joins, corner policy, role colour, source and licence |
| Drawing | stable ID, aliases, meaning, family, native viewBox, geometry reference, exceptions and reason, version |
| Usage | surface, control, display size, alignment, accessible action or decorative role, RTL policy, supported states |
| Review | current, proposed, approved or retired, evidence, decision and remaining checks |

Keep adoption and approval separate. Preserve old names through explicit aliases until consumers migrate. Store the drawing once. Derive sprites, path helpers, CSS masks, documentation, manifests and downloads from it. If a source cannot be shared, pin the version and compare generated outputs on rebuild. Keep proof-only handles out of exported artwork. Retain an existing native box for a solid symbol if normalising would alter its fit.

## Verify the selected drawing

Record the decision relative to a named baseline. A retained guide outline can still require a change to an older app. Keep the review result, source revision, delivery status and per-consumer verification separate. Count spare definitions, later additions and brand marks explicitly. Update tests that intentionally recorded earlier differences as each surface adopts the approved drawing.

Compare the actual resolved paths in paint order, viewBox and transforms, stroke per path, pin radii, fills and joins. Check a target-size download against the catalogue tile and the reference against its own expected weight. Compare a reused slot too. A shared ID alone cannot establish parity. In a scratch fixture, restore an old weight or scale a solid twice and confirm the test fails.

## Production checks

1. Compare registry IDs with live uses and downloadable files in both directions. Reject duplicate IDs, alias cycles, missing paths, undocumented overrides and stale generated output. Mark deliberately unused drawings.
2. Inspect the actual SVG tree. Preserve viewBox, stroke widths, cap, join, fill rule, transforms, dot size and holes. Scope fragment IDs. Avoid external dependencies in standalone files. Preserve precision until the final export. Test a downloaded file on a transparent background.
3. Use the host ink token or currentColor for monochrome UI glyphs. Confirm that masks inherit the intended foreground. Check dark and light surfaces, forced colours when supported, and that focus or hover styling does not alter the slot or clip ink.
4. Give icon-only controls an accessible action name. Hide decorative SVGs inside named buttons. Give informative standalone graphics a text equivalent. For toggles, choose a stable name with a state or a changing action appropriate to the control. Confirm that the visible action matches the accessible one. Test directional navigation in RTL separately from time, physical orientation and media conventions.
5. Render the reference row and dense real controls. Check button target, baseline, adjacent labels, clipping, counter survival and perceived weight. Compare screenshots at 1× and 2× where applicable. Keep vector checks and raster checks distinct. A passing registry test cannot establish optical quality.
6. Repeat the check of the controls in every layout density the product has, such as compact and comfortable. In each one, measure the rendered size of the icon and of the text beside it. A larger target can still hold a small label.

Hand off a small decision table with ID, size, issue, chosen change or reason to keep, affected surfaces, renderer, proof size and verification status. State what is still a proposal. Publish only when requested.
