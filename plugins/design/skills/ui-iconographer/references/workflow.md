# Draw and review a UI glyph

## Read the room

1. Find the consuming controls, typography, token definitions, existing SVGs, sprites, masks and icon fonts. Trace any generators. Record each slot's rendered dimensions, alignment, colour inheritance, accessible name and relevant states. Respect existing licences and attribution.
2. Write a one-line brief per missing meaning. Name the action, the object or gesture that suggests it, and its nearest likely confusion. Check the user's terminology and the actual domain object. Distinguish a verb such as rewind from a destination such as previous track. Keep familiar conventions where they improve recognition.
3. Take the project's viewBox, cap, join, stroke, corner character, filled exceptions, keylines, sizes and direction rules from accepted examples. Separate measured facts from choices. When starting fresh, use the [32 × 32 grid](grid-and-size.md#default-grid), propose a reference row and state the intended display sizes. Never import a case study's numbers by default.

## Decide what to change

Do this before you draw. Look at the current drawing in its real slot, at its real size, beside its label and an accepted neighbour. Find the row that explains the problem. A new meaning has no current drawing, so its answer is a new drawing. The questions about fill and state still apply.

| What could change | Look at | Choose it when |
|---|---|---|
| The drawing | The mark alone in the reference row: outline, openings, joins | It reads badly or looks uneven in every slot of that size |
| A filled version | Whether the subject is an object with a clear outline, and which openings identify it | The family gives solid drawings a job, and the object is still known by its outline |
| The state of the control | The button at rest and selected, with the same drawing | The reader has to see what is on, and the meaning is the same |
| The slot or the spacing | The same drawing in another slot, and the space on each side of it | The drawing looks right in one slot and cramped or off centre in the other |
| The type beside it | The label's size, weight and baseline against its own neighbours | The icon matches the other icons, and the label is too small, too light or out of line |

Three cases come up often. A family that has another rule keeps it.

- **An object with a clear outline**, such as a speech bubble or a device, can be filled. Keep the openings that identify it.
- **An open sign**, such as a cross, a menu or a plus, stays as it is. Keep its paths, size and line weight. It needs no filled version.
- **A state** is shown by the control first, with the same drawing. Try the selected surface and ink of the control. Check their contrast and the state that assistive technology hears separately.

A thicker line alone is not a filled version. A disc behind the sign or a sign cut out of a disc is a choice for the family, so record it there.

**Keep the original** is a full answer. Give it a line in the record like any other result: the drawing, the size, what you compared it with and why it stays. Write one line per drawing and per size, because the same drawing can stay at one size and change at another. The [brief](brief.template.md) and the [family record](family.md#4--turn-the-decisions-into-an-authoring-brief) have a place for it. Only a change to the drawing, or a filled version, goes on to the next step. For a change of state, slot, spacing or type, change that and go to [the proof](#prove-the-change). If nothing changes at any size, stop here.

## Draw and fit

Read [Drawing and spacing](drawing.md) for construction, optical corrections and pixel calculations.

1. Begin with the skeleton and largest counter. Remove details until one more removal would change the meaning. Test the silhouette without its label. For alternatives vary a specific idea, such as an open return versus a closed loop.
2. Set the straight stems and reference curves together. Construct paired icons from shared geometry. Match negative space, terminals, tangents and apparent weight. Keep deliberate irregularities that clarify the subject.
3. Fit long runs at the critical output size. Preserve axes, curve tension and working gaps. Compare sidebearings against real type and the adjacent control. Keep hit area, layout box and painted bounds distinct.
4. Separate the family reference from each optical size. Compare the same drawing at a common height, in its smallest real slot and wherever another control reuses it. Record which paths change weight, which keep the original and how the renderer selects them. See [sizing a master](drawing.md#size-a-master-for-a-real-slot).
5. If a symbol fails small, simplify a size-specific drawing before thickening the entire family. Record where the alternate takes over.

## Prove the change

Ask what the symbol means before anyone sees its name. The [proof sheet](proof.md) prints the ID, so show the bare drawing at its real size first.

- Compare current, trial and an accepted neighbour at actual CSS size on identical surfaces. For a new family, say which are missing and compare the proposed row in one [catalogue](proof.md#catalogue-format-and-construction-guides). Use the [type specimen](proof.md#put-icons-beside-real-type) with your font, or plain labelled specimens for a static check. Test interaction only in real project controls. Never simulate a functioning control with a lookalike.
- Follow with enlarged views on the same scale. Show construction lines, endpoints, handles, radii and the ink without guides. If two versions seem identical, verify the source and rendered crops, register them on the same origin and show a difference overlay. Drop duplicates. State the exact edit and the tradeoff it buys.
- Check the smallest and typical sizes at 100% zoom, light and dark, and the project's relevant pixel densities. Inspect selection, hover, focus, disabled and directional variants in the app. Verify names and keyboard access on the owning control. Report which checks actually ran.
- Look twice and keep two separate notes. One reviewer can do both passes, one after the other. A second agent is optional.
  1. **The drawing.** Ask two separate questions. What does the symbol mean, and which other action could it be taken for? Where do the curve, the spacing or the weight look uneven? Then check the outline, the inner spaces, the joins and the nearest other meaning.
  2. **The type.** Read the icon with its label. Check cap height, weight, alignment and spacing, from the distance at which people use the product.
- Write recognition down as open until people who had not seen the name have answered. Your own guess, or an agent's, is not such an answer. A geometry test never counts as recognition.
- Bring both notes to one decision. Choose **adopt**, **keep** or **revise** for each trial. Record [the verdict for each size and the whole drawing](family.md#review-by-size). Prefer the existing drawing when the change loses clarity or produces no visible improvement. Separate your recommendation from the user's approval.
