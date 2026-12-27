# NOISE Markings · optical sizing

NOISE puts small select cues, transport masks, module drawings and edit controls next to type. All could share an apparent rhythm while needing different source widths. The instrument’s decisions below belong to this family. Derive another family’s numbers from its own controls.

## Read the decision against its baseline

The guide has 33 IDs. Prompt stays definition-only. Rotor belongs to the identity system. The two reviews answer different questions.

**Native slots.** The first v2 review changed 24 drawings and kept eight relative to the previous guide. Seven retained outlines were already guide masters. Stop kept its native mask. History entered separately. The table records this first review only.

| Surface | Updated | Retained |
|---|---|---|
| Editing and navigation | previous, next, undo, redo | close, visualizer |
| Rail and About | sounds, loop, midi, about, tracks, modules, keys, commands, input, beat | patch, look |
| Composer | prompt | send |
| Fields and Select | email, lock, caret | search, phone |
| Transport | start, back, play, pause, forward | stop |
| Rack labels | rack-lock | |

## Choose the drawing before scaling

**32 px masters.** All 33 have construction data. The second review redrew 15 at 32 CSS px, retained 17 contours and corrected History at every size. For example, Send and Look stayed the same in the native review and changed at 32 px.

- Redrawn at 32 px — send, sounds, loop, midi, about, tracks, modules, keys, commands, input, look, search, beat, caret and rack-lock.
- Retained at 32 px — previous, next, undo, redo, close, visualizer, patch, prompt, email, lock, phone, start, back, play, pause, stop and forward.

In the extended v2 registry, read `master.change`, `master.status` and `master.construction` alongside the native record. Select the master at exactly `optical.size` (32 CSS px) or when `master.allSizes` is true. Otherwise use the native drawing. Resolve the 24 px comparison separately. A 16 px slot at 2× is still a 16 px slot. Freeze the chosen contour, stroke, pins and guides for enlargement. Older v2 files without masters contain only the native review.

## History at every size

The shaft must leave the circle along a tangent **and** bisect the arrowhead. A tangent alone can aim the shaft closer to one arm. For a right angle with vertical and horizontal arms, use a 45° return.

1. On the 32-unit square, take the clock centre (15, 15) and radius 12. The upper-left contact is (t, t), where `t = 15 − 12/√2`.
2. Follow the tangent down and left to (3, 2t − 3). The radius and this straight run have zero dot product. Extend equal arms six units up and right from that corner. Preserve the hands. Keep fractional coordinates until export.
3. Check the join enlarged and at 16 CSS px. There should be no exposed cap, notch or heavy elbow. A two-unit stroke paints 1 px at 16, 1.5 px at 24 and 2 px at 32. Only History uses the master at every size. The original native path is retained for provenance.

## Compare the same family three ways

Draw on a [32 × 32 grid](../grid-and-size.md#default-grid), step 1, centred at (16, 16). Use a two-unit outline. The centred keylines are action 20 × 20, square 24 × 24, circle Ø27, wide 28 × 20, tall 20 × 28 and transport 24 × 20. At 32 px, check the five MIDI pins, the Look hatches against the rim, both Tracks reels and the rack shackle against its body.

In the native 256-unit field, step 8 gives the same 32 cells. A 16-unit base stroke gives 1.5 px at the 24 px comparison. Keep round caps and joins. The following measurements describe native use.

| Real use | Weight or edge decision | What to look for |
|---|---|---|
| Caret at 11 px | 23.2727 units give about 1 px. The base stroke gave 0.6875 px. | Centre the drawing in the 20 px slot. Let the native Select own the open-state turn. |
| Rack lock at 12 px | Square drawing with a filled body and a 21.3333-unit shackle | Keep the aperture open. Compare with the distinct password outline. |
| Outlined actions at 16 px | 16 units give 1 px | Fit long runs at 8 + 16n when the origin is integral at 1×. History uses its 32-unit master. |
| Rail at 18 px | Fitted outlines use 14.2222 units. Patch and Look keep 16 units, or 1.125 px. | Compare gaps before equalising widths. Loop and Modules have three dots each, MIDI five. The fitted radius is 11.3778 units or 0.8 px. |
| Rail artwork reused in a 16 px field | Return to the 16-unit base stroke. Use each entry’s dot radius with a 12-unit fallback. | Carry the approved contour and pins into the field. Check that the rail override did not follow them. |
| Solid transport at 16 px | Use the shared grid for five drawings. Scale Stop from its 16-unit square once. | Judge the white channels. Pause has two 2 px bars and a 2 px gap. |

Enlarge the target drawing without resolving the weight again. Check these relationships before adjusting a point.

- Reflect both anchors and handles in Undo and Redo. The horizontal runs sit at y = 88 and 200. The turn at (216, 144) has matching vertical handles. Keep the horizontal tangent at the bottom of Patch.
- Tracks touches both reels at y = 9.5 px in the 18 px slot. Draw the Modules ring before the pointer. Reversing their order changed a pixel at the join in a browser comparison. Keep Input centred on the plug axis.
- Use 45° for arrow gestures. Start and Play use 30° slopes. Keep about 2.34 px clear beside Start’s 1 px bar. Back and Forward use 45° slopes with a 2 px channel. The cassette notch uses 60°. Leave organic curves free.
- Compare the MIDI key and five pins with the narrowest crescent of Look. Keep their approved ring sizes independent. Look retains a radius of 101 units. MIDI uses a 7 px radius at 18 px. A shared keyline still leaves room for optical adjustment.

## Proof the registry

The [teaching catalogue](catalogue.json) contains independent exercises. Compare Caret Base and Caret in the [offline tool](../proof.md). Their 24 px reference drawings coincide. Only the first row shows why the fitted version was useful at 11 px. Compare Connector and Patch at 18 px and again at 16 px. Clasp isolates the filled body and outlined arch. These exercises demonstrate the method and have their own geometry.

With access to a NOISE checkout, build the guide using `node design-system/build.mjs <out>` there. From the skill directory, point the following commands at the resulting file.

```sh
node scripts/proof.mjs /path/to/markings.json history caret rack-lock lock beat patch look > /tmp/sizes.html
node scripts/proof.mjs --size 32 /path/to/markings.json history midi look tracks rack-lock stop > /tmp/masters.html
node scripts/proof.mjs --size 16 /path/to/markings.json modules midi loop > /tmp/fields.html
```

The [reader](../../scripts/markings.mjs) accepts the v2 registry named `NOISE Markings`. It preserves source grids, pin radii, subpath order, fills and shackle strokes. Use the actual guide for exports. Compare tile, download, reference and reuse at 1× and 2× on the same pixel origin. Then exercise real app controls and record their revision separately. A guide approval says nothing about the installed app version.

## Brief for a new addition

Read the [example family record](family.example.json) alongside the [teaching catalogue](catalogue.json). The role and size below demonstrate the method. They are provisional. The heavy return is a diagnostic comparison and cannot serve as a weight reference.

**Draw reroute** for the editing toolbar. Inherit the editing role and the 16 px outline master from teaching revision 2. Compare Undo and Redo. Keep the familiar arrowhead and a single fork that distinguishes changing a route from reversing an edit.

There is no current drawing, so [the decision](../workflow.md#decide-what-to-change) is a new one at 16 px. The fork is an open sign and needs no filled version.

Start on 32 × 32 with a two-unit round stroke. For the teaching set, multiply the coordinates and stroke by eight. At 16 CSS px, that paints one CSS pixel. Keep the fork open after the caps are painted. Compare beside the real toolbar label before choosing the sidebearings. Keep the drawing static. The owning control needs the accessible name “Reroute”. Confirm the actual target dimensions and direction policy in the host.

Reject the trial if the fork closes at 1× or the action reads as Undo. Proof the two neighbours and candidate on both backgrounds, then inspect the junction enlarged. Leave the decision pending until the host checks pass.
