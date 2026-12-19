# Pipeline fidelity rubric

A preview that matches the source proves the preview matches. When work moves an item through
a pipeline (extract, encode, then show or import it), the outcome is the state of the final
object, and the rubric follows one item across every boundary it crosses.

The example is synthetic. Its item is the canonical `badge-01` that the other sdlc skill
references reuse: a 120 x 32 frame with a fill and three visible children, an editable outline
path, one editable text layer `label` reading `NEW`, and a placement of the shared asset
`star.svg` that two other items also reference. The frame and its three children are four new
objects; the fill is a property and the pre-existing asset is not a new object. The
checks-that-bite reference on simulated versus native evidence uses a different item, `badge-04`
(a group, an outline and four editable text layers).

## 1. Stages and parallel consumers

```
source --extract--> item record --encode--> badge-01.json --+--> preview (renders pixels)
                                                            +--> import  (builds editor objects)
```

Extraction and encoding are stages: each consumes the previous output, so a loss there reaches
everything downstream. Preview and import are parallel consumers: both read the same
`badge-01.json`, byte for byte (record its SHA-256 once and check both read that hash). Neither
consumer's output feeds the other, so a match in one says nothing about the other.

Follow the item by its stable id `badge-01` at every boundary: the source layer id, the record
key, the JSON `id` field, the preview's element id and the imported object's name. A boundary
where the id cannot be found fails the trace before any property is compared.

## 2. Properties per boundary

| Boundary | Content | Geometry | Appearance | Structure | Editability |
|---|---|---|---|---|---|
| source to record (extract) | text `NEW`, asset ref `star.svg` | outline path points, bounds 120 x 32 | fill, stroke, font name | frame holding outline + label + asset ref | outline stored as path data, label as text |
| record to JSON (encode) | same text and asset ref | same points, bounds within 0.01 px | same values, colors as hex | same tree, asset stored once and referenced | path and text kept as typed fields |
| JSON to preview | text visible | rendered bounds within 1 px | pixel diff under 0.5 percent | not checked (pixels only) | not checkable |
| JSON to import | text layer reads `NEW` | object bounds within 0.5 px | fill and stroke equal; font may substitute if the name is recorded | one frame, three children, asset linked not copied | outline is a vector path, label is a text layer |

Allowed degradation: anti-aliasing and font hinting in the preview; a substituted font in the
import when the substitution is logged. Never allowed: a path or text layer arriving as a bitmap,
the asset duplicated per item, or the item id missing.

The preview column cannot test structure or editability. That is why the rubric has an import
column and an outcome check, not a second screenshot.

## 3. Outcome check: edit and resize the final object

In the editor, on the imported `badge-01`:

1. Change the label text to `SALE`. Expected: the text layer reads `SALE` and wraps within the badge.
2. Resize the frame to 200 percent width. Expected: the outline path scales as vector (its point
   count is unchanged and the edge stays sharp), the label reflows, and `star.svg` stays one linked asset.

Both edits pass on the editable control: the clean pipeline, where every row above holds.

## 4. Two failures and where each starts

Compare the boundaries in order; the first one whose required property differs is the stage
responsible.

| Case | extract | encode | preview | import | First differing boundary |
|---|---|---|---|---|---|
| A: extraction drops the outline | outline missing from the record | outline missing | badge renders without its border | no path object | source to record (extract) |
| B: only import flattens | holds | holds | matches the source within tolerance | frame arrives as one bitmap | JSON to import (the import consumer) |

Case A points at extraction: every later boundary inherits the loss, and the preview shows it.
Case B points at the import consumer alone: the JSON still carries the path and text, and the
preview, a parallel consumer of the same bytes, matches. Fixing extraction would not touch B.

In case B the outcome check fails at step 1: there is no text layer to edit. Step 2 scales
pixels, so the edge blurs. The preview pixels passed, and they cannot establish this outcome,
because the preview never builds an editor object.

## Negative control

The variable that bites is the import's flatten flag. Set it on (case B) and keep the source,
the JSON hash and the preview unchanged. The preview criterion stays green; the import
editability row and the outcome check must go red. A rubric that stays green on case B is
reading pixels, not the final object.

Minimum useful outcomes for a partly lossy import (which losses a user could still accept) are in
[the minimum useful outcome rubric](minimum-outcome.md).
