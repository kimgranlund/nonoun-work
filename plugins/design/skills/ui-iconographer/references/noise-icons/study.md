# NOISE Markings · drawing notes

NOISE is a modular instrument. A player navigates, edits, patches and starts playback in adjacent controls. Navigation and editing icons initially looked heavier than the instrument symbols. A common nominal width alone could not answer why. We compared the family at its different output sizes, aligned long strokes where that helped and protected the relationships that made the hardware recognisable.

## What the review settled

Use the Optical drawings with grid fitting on long straight runs. The original 32-symbol review selected 12 reference drawings, then adopted 15 more trials. Five stayed as drawn. The logo belongs to a separate identity system. Treat those figures as a snapshot of that review.

| NOISE decision | Reason | Transfer to another family |
|---|---|---|
| 256-unit square, 16-unit step and stroke, round ends and joins, filled dots of radius 12 | A common skeleton makes editing and hardware symbols feel related | Measure a trusted neighbour and keep dot size independent of line weight |
| At 16 CSS px and 1×, try 8 + 16n for long stroke axes | A one-pixel line then falls between integer edges | Recompute for each display size, transform and pixel origin |
| Keep the studio rail at 18 px and proof the small select caret at 11 px | The same outline paints at 1.125 px and 0.6875 px respectively | Check the actual slot before attributing heaviness to the path |
| Solid playback shapes use a 16-unit square | Their outside edges define their weight | Fit edges directly and compare their mass with nearby controls |
| Rack lock uses a 10 × 12 box with a filled body and a stroked shackle | A tiny inline status still needs an open counter | Treat it separately from the larger password field outline |

## How to inspect the family

1. **Undo and redo.** Start at the opening between the arrow and return. Keep the turn smooth where the two cubics meet. Reflect both handles with the anchors. Compare the mirrored pair with a straight chevron. A clean arrow can still read as navigation if the return disappears.
2. **Patch and tracks.** Start from the physical part. A patch cable leaves two sockets vertically and turns through a low horizontal tangent. The cassette tape touches both reels at their lower tangent. Snapping that horizontal to the nearest pixel can disconnect it. Keep the tangent.
3. **MIDI and look.** Give the two rings one outside diameter. Identify MIDI with a semicircle of five pins at 45° intervals and a bottom key. For the appearance symbol, trim each vertical to the circular rim. Inspect the narrowest crescent for clogging. Compare the gaps before comparing the area of black.
4. **Modules and input.** Keep the dial pointer on its pivot. Preserve symmetry about the plug axis even if its two shoulders fall off the preferred pixel phase. Document these exceptions so a later cleanup preserves them.
5. **Play, pause and stop.** Balance a triangle by its mass, then compare the clear channel between pause bars with the solid stop square. The existing pause and stop, beat, caret and rack lock survived review. Redrawing a whole set can mean leaving five drawings alone.

## Repeat the experiment

Use [the proof input](catalogue.json) with [the proof instructions](../proof.md). These newly drawn teaching examples isolate individual decisions from the NOISE review. Use the application registry for production masters.

Compare undo-heavy, undo and redo in that order. Read the turn at actual size before checking the handles. Compare patch with the filled transport and inspect the dot spacing in the connector. For interaction studies mount the drawings in the project's actual buttons and selects. Keep the same label, control size and state. Verify that the design guide and the application resolve the same geometry.

## Brief for a new addition

Read the [example family record](family.example.json) alongside the [teaching catalogue](catalogue.json). The role and size below demonstrate the method. They are provisional. The heavy return is a diagnostic comparison and cannot serve as a weight reference.

**Draw reroute** for the editing toolbar. Inherit the editing role and the 16 px outline master from the first teaching revision. Compare Undo and Redo. Keep the familiar arrowhead and a single fork that distinguishes changing a route from reversing an edit.

Start with the 256-unit square and 16-unit round stroke. At 16 CSS px, that paints one CSS pixel. Keep the fork open after the caps are painted. Compare beside the real toolbar label before choosing the sidebearings. Keep the drawing static. The owning control needs the accessible name “Reroute”. Confirm the actual target dimensions and direction policy in the host.

Reject the trial if the fork closes at 1× or the action reads as Undo. Proof the two neighbours and candidate on both backgrounds, then inspect the junction enlarged. Leave the decision pending until the host checks pass.
