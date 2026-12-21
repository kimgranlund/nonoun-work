# Element Capture • Worked acceptance cases

These observations come from the importer sessions, source, regression fixtures and a previous Desktop comparison. Reproduce on the target build. They are neither Figma defaults nor claims about current store status.

## Desktop caught what the preview missed

- **Stale UI.** The old registered importer was running. Rebuilding the repository had left the development folder unchanged. Check loaded files first.
- **Stuck review.** The local preview replied directly. Desktop put the sandbox between the editor and the plugin UI. The parent-only receiver ignored the editor's valid top-level reply. Reproduce both paths and reject lookalike origins and sibling frames. The starter adds correlated requests as a recommended hardening step. The product used an action and pending-state check.
- **Blank frame.** The 800 × 655 capture contained no artwork or child layers. The source content was inside another document. The fix began in extraction. Warn or offer an intentional pixel fallback when structure cannot be read.
- **Wrapping.** Source widths constrained a substituted font. Load available faces, preserve tracking and apply natural one-line sizing after append. Retain paragraph widths. The revenue amount must clear its chart.

## Measure a bordered control

| Control | Captured CSS size | Earlier Desktop import | Corrected Desktop import |
| --- | --- | --- | --- |
| Cancel | 77.59 × 38 | 80 × 40 | 78 × 38 |
| Save changes | 122.73 × 38 | 125 × 40 | 123 × 38 |
| Date range | 92.23 × 29.39 | 95 × 32 | 93 × 30 |
| Active, no border | 56.03 × 24 | 57 × 24 | 57 × 24 |

The producer included CSS borders in measured padding. The importer counted the 1 px stroke again on both edges. In that model, setting `strokesIncludedInLayout = false` on import and repair kept the border and corrected the insets. The unbordered control stayed stable. The remaining date difference matched the label's measured width and height. Check the source model before choosing this flag.

## Keep a small regression set

1. A legacy revenue card should create five frames, four editable labels and one chart image. Four frames use Auto Layout. Excluding the chart should leave nine layers and no unused chart asset. Check changing the total, narrowing the frame and Undo independently.
2. A storage card should create 14 layers including five text layers and five Auto Layout frames. Check individual corners, clipping, opacity, italic text, names and the bordered actions above.
3. A transparent graphic should remain transparent after toggling checkerboard, light and dark previews. An SVG should occupy one parent slot with editable descendants. A background should stay behind editable content.
4. An invalid capture should leave no new nodes. Changing selection while repair awaits fonts should prevent a write. Hide repair on unrelated selections. The recorded Desktop geometry retest covered fresh imports. The repair regression was exercised in simulation.

The project used a 370 × 438 initial window, a 340 × 400 minimum and a larger resize range. It opened samples in Fit and user files at 100%. These are local interaction choices. The reusable rule is to preserve the user's draft, keep the primary action reachable and separate preview settings from the payload.

For Chrome extraction and static exports consult `dev-tools:chrome-extension`, `references/element-capture.md`. The Figma importer accepted versioned JSON. A PNG pasted on the canvas is a flat image. HTML was a different export destination.
