# Draw and review a UI glyph

## Read the room

1. Find the consuming controls, typography, token definitions, existing SVGs, sprites, masks and icon fonts. Trace any generators. Record each slot's rendered dimensions, alignment, colour inheritance, accessible name and relevant states. Respect existing licences and attribution.
2. Write a one-line brief per missing meaning. Name the action, the object or gesture that suggests it, and its nearest likely confusion. Check the user's terminology and the actual domain object. Distinguish a verb such as rewind from a destination such as previous track. Keep familiar conventions where they improve recognition.
3. Take the project's viewBox, cap, join, stroke, corner character, filled exceptions, keylines, sizes and direction rules from accepted examples. Separate measured facts from choices. When starting fresh, use the [32 × 32 grid](grid-and-size.md#default-grid), propose a reference row and state the intended display sizes. Never import a case study's numbers by default.

## Draw and fit

Read [Drawing and spacing](drawing.md) for construction, optical corrections and pixel calculations.

1. Begin with the skeleton and largest counter. Remove details until one more removal would change the meaning. Test the silhouette without its label. For alternatives vary a specific idea, such as an open return versus a closed loop.
2. Set the straight stems and reference curves together. Construct paired icons from shared geometry. Match negative space, terminals, tangents and apparent weight. Keep deliberate irregularities that clarify the subject.
3. Fit long runs at the critical output size. Preserve axes, curve tension and working gaps. Compare sidebearings against real type and the adjacent control. Keep hit area, layout box and painted bounds distinct.
4. Separate the family reference from each optical size. Compare the same drawing at a common height, in its smallest real slot and wherever another control reuses it. Record which paths change weight, which keep the original and how the renderer selects them. See [sizing a master](drawing.md#size-a-master-for-a-real-slot).
5. If a symbol fails small, simplify a size-specific drawing before thickening the entire family. Record where the alternate takes over.

## Prove the change

- Present current, trial and an accepted neighbour at actual CSS size first, side by side on identical surfaces. If no current exists, say so. Use real project controls for interaction. For static inspection use plain specimens. Never simulate a functioning control with a lookalike.
- Follow with enlarged views on the same scale. Show construction lines, endpoints, handles, radii and the ink without guides. If two versions seem identical, verify the source and rendered crops, register them on the same origin and show a difference overlay. Drop duplicates. State the exact edit and the tradeoff it buys.
- Check the smallest and typical sizes at 100% zoom, light and dark, and the project's relevant pixel densities. Inspect selection, hover, focus, disabled and directional variants in the app. Verify names and keyboard access on the owning control. Report which checks actually ran.
- Choose **adopt**, **keep** or **revise** for each trial. Prefer the existing drawing when the change loses clarity or produces no visible improvement. Separate your recommendation from the user's approval.
