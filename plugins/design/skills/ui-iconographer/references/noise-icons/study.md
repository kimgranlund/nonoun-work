# NOISE Markings · optical sizing

NOISE puts small select cues, transport masks, module drawings and edit controls next to type. All could share an apparent rhythm while needing different source widths. The instrument’s decisions below belong to this family. Derive another family’s numbers from its own controls.

## Read the decision against its baseline

The v2 size review covered 32 drawings. **24 changed and eight retained their previous guide geometry.** Seven retained outlines were already guide masters. A consumer still drawing an older version may need to adopt them. Stop kept its native mask. History entered separately and kept the app’s heavier clock. This gives 33 catalogue IDs, with construction data on 31. Prompt stays definition-only. Rotor belongs to the identity system.

| Surface | Updated | Retained |
|---|---|---|
| Editing and navigation | previous, next, undo, redo | close, visualizer |
| Rail and About | sounds, loop, midi, about, tracks, modules, keys, commands, input, beat | patch, look |
| Composer | prompt | send |
| Fields and Select | email, lock, caret | search, phone |
| Transport | start, back, play, pause, forward | stop |
| Rack labels | rack-lock | |

## Compare the same family three ways

Compare outlines at 24 CSS px on a 256-unit square. A 16-unit base stroke gives 1.5 px. Round caps and joins are part of the drawing. The step is 16 units. Centred keylines in source units are 160 × 160 for actions, 192 × 192 for squares, diameter 216 for rings, 224 × 160 for wide forms, 160 × 224 for tall forms and 192 × 160 for transport. Inspect overshoots against neighbours.

For a [32 × 32 construction overlay](../grid-and-size.md#default-grid), divide the 256-unit measurements by eight. The centred guides become action 20 × 20, square 24 × 24, circle Ø27, wide 28 × 20, tall 20 × 28 and transport 24 × 20. The base stroke spans two cells. Keep the original artwork, 24 px comparison and slot overrides when proofing the registry.

| Real use | Weight or edge decision | What to look for |
|---|---|---|
| Caret at 11 px | 23.2727 units give about 1 px. The base stroke gave 0.6875 px. | Centre the drawing in the 20 px slot. Let the native Select own the open-state turn. |
| Rack lock at 12 px | Square drawing with a filled body and a 21.3333-unit shackle | Keep the aperture open. Compare with the distinct password outline. |
| Outlined actions at 16 px | 16 units give 1 px | Fit long runs at 8 + 16n when the origin is integral at 1×. History keeps 24 units. |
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
node scripts/proof.mjs /path/to/markings.json caret rack-lock lock beat patch look > /tmp/sizes.html
node scripts/proof.mjs --size 16 /path/to/markings.json modules midi loop > /tmp/fields.html
```

The [reader](../../scripts/markings.mjs) accepts the v2 registry named `NOISE Markings`. It preserves source grids, pin radii, subpath order, fills and shackle strokes. Use the actual guide for exports. Compare tile, download, reference and reuse at 1× and 2× on the same pixel origin. Then exercise real app controls and record their revision separately. A guide approval says nothing about the installed app version.

## Brief for a new addition

Read the [example family record](family.example.json) alongside the [teaching catalogue](catalogue.json). The role and size below demonstrate the method. They are provisional. The heavy return is a diagnostic comparison and cannot serve as a weight reference.

**Draw reroute** for the editing toolbar. Inherit the editing role and the 16 px outline master from teaching revision 2. Compare Undo and Redo. Keep the familiar arrowhead and a single fork that distinguishes changing a route from reversing an edit.

Start with the 256-unit square and 16-unit round stroke. At 16 CSS px, that paints one CSS pixel. Keep the fork open after the caps are painted. Compare beside the real toolbar label before choosing the sidebearings. Keep the drawing static. The owning control needs the accessible name “Reroute”. Confirm the actual target dimensions and direction policy in the host.

Reject the trial if the fork closes at 1× or the action reads as Undo. Proof the two neighbours and candidate on both backgrounds, then inspect the junction enlarged. Leave the decision pending until the host checks pass.
