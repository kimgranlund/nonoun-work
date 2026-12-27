---
status: accepted
owner: maintainer
---
# ui-iconographer: one plan for issues #718 to #721

Four issues of 2026-12-26 ask for changes to the same skill ([#718](https://github.com/kimgranlund/nonoun-work/issues/718), [#719](https://github.com/kimgranlund/nonoun-work/issues/719), [#720](https://github.com/kimgranlund/nonoun-work/issues/720), [#721](https://github.com/kimgranlund/nonoun-work/issues/721)). Each comes from a review in a real product. They overlap, and they disagree in a few places. This note joins them into three tickets. The maintainer accepted the split and the offline proof on 2026-12-26.

Contents: [What the skill has](#what-the-skill-has) · [Who asks for what](#who-asks-for-what) · [Where they disagree](#where-they-disagree) · [Tickets](#tickets) · [Left out](#left-out) · [Not known](#not-known)

## What the skill has

Checked in the skill at design 0.25.0.

| Topic | Today | Missing |
|---|---|---|
| Real type beside the icon | `drawing.md` asks for a label, H, O, x and digits in the product font | the proof tool prints icons without any type |
| Adopt, keep or revise | `workflow.md`, "Prove the change" | a decision, before drawing, about what should change at all |
| Filled drawings | `family.md` has fill as an axis; `drawing.md` compares mass | when a sign should stay open; state shown by the control instead of the drawing |
| Drawing for a size | `grid-and-size.md` says to test both sides of a boundary; the proof tool takes one other drawing at one exact size, only from a NOISE Markings file | size limits in the general catalogue, and a check on both sides of each |
| Checks in the product | `registry.md`, "Production checks" 3 to 5: names, focus, target, 1x and 2x | every density, and the rendered text size beside the icon size |
| Curves | `drawing.md`: tangents, and shorten a handle when a return looks lumpy | the opposite case, a weak return; letters drawn inside an icon |

## Who asks for what

| Request | #718 | #719 | #720 | #721 |
|---|---|---|---|---|
| Decide what to change first: drawing, fill, state, slot, spacing or type | yes | yes | yes | partly: which part stays fixed |
| Allow "keep the original" as a result | yes | | yes | |
| Type row in the proof, at real size, before any enlargement | yes | yes | yes, reuses #719 | |
| Same drawing on a selected surface | yes | | yes | |
| Same drawing in two slots, same slot with two drawings | | yes | | |
| Two reviews, drawing and type, then one decision | | partly: the typographer's note | yes | |
| Ask what the symbol means before showing its name | | | partly: nearest competing meaning | yes |
| Drawing chosen by size, tested on both sides | | | yes | |
| Checks in the product after adoption | pending checks in the record | left to the product | yes | |
| Letters inside icons | | | | yes |

## Where they disagree

1. **Static or interactive proof.** #719 wants it offline and static, #720 suggests an interactive one with control states and density switching. `workflow.md` forbids lookalike controls. Decided: one offline file without live controls. A selected surface is a plain sample with the label "sample, not a control". Guides switch with a checkbox and CSS. One small inline script waits for the font, shows a warning if it did not load, and places the guide lines from the measured letters. States and densities are checked in the product.
2. **Handles.** #721 lengthens them for a weak return, `drawing.md` shortens the long one for a lumpy return. Both are right for their symptom. Decided: both rows in the same table.
3. **Size boundaries.** #720 uses 20 px in one product, the skill's own family uses exact sizes. Decided: the record allows both, and 20 px is only an example.
4. **Who reviews.** #720 names an iconographer and a typographer. The skill also runs where no second agent exists. Decided: two passes with separate notes; two agents are optional.

## Tickets

In this order, because all three change `proof.md` or `workflow.md`.

| | Ticket | Takes | Closes |
|---|---|---|---|
| 1, T-1343 | **Decide what to change, and review twice** (guidance, L2): a decision step before a new drawing; two passes and one decision; the meaning question before the name; how to judge letters inside icons; matching fields in the brief and the family record; the product list gets every density and the rendered icon and text size | #718 parts 1, 2 and the record; #719 the brief; #720 parts 1, 2 and 4; #721 the two texts | none yet |
| 2, T-1344 | **Type row in the proof** (tool, L2): label, H, O, x and digits in a font file you name; a warning when the font did not load; guides on and off; one slot with two drawings and one drawing in two slots; a selected sample surface; light and dark. Examples: an open sign, a filled object with openings, a fitted small drawing against a scaled one, and the two letter cases of #721 | #718 part 3 and the examples; #719 the rest; #721 the proof | #718, #719, #721 |
| 3, T-1345 | **Drawing by size** (small tool change, L1): a catalogue entry names its drawings with size limits, the proof takes the right one, and a test checks both sides of each limit and fails for a wrong one | #720 part 3 | #720 |

An existing catalogue without the new settings gives the same proof, byte for byte.

## Left out

- An interactive proof with live control states (#720). The product shows that better.
- The recognition test of the two drawings in #721 against Text and About. It belongs to the project that owns the drawings and needs people. The skill says only that such a result stays open until someone ran it.
- The seven drawings of #720 as teaching material. Only artwork that is published as paths with a licence becomes an example, and it is labelled as a trial when it is one. That holds for the two cases of #721 (MIT, in the issue). #720 shows pictures only, so its findings go in as text.

## Not known

- Whether the decision step stops needless filled drawings. All four issues come from one maintainer's products.
- Nothing here has been tried by an agent that had only the skill.
