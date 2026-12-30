# Comparing layouts of a control panel

Use this before a control panel, an instrument or an operator dialog is built: draw layouts that really differ, with measures, and see which one fits the way it is operated. The result is drawings and one recommendation. It changes no product file.

A control panel here is a whole arrangement of controls and readouts. Unless the project says otherwise, its frame is this skill's panel of controls, a card at d = 2I (axiom 4 in [the skill](../SKILL.md#axioms)). The `instrument` archetype ([equations](equations.md) › 20) is a look, and it chooses no layout.

[Worked example](examples/panel-layouts.html): one microphone panel as a ledger and as a display between two strips. It shows two of the three alternatives asked for below, and no narrow form. Open it in a browser.

## 1. What is operated

1. Write the main action as verb, object and feedback: "Set the gain of two microphones and read their levels while the hand is on the slider."
2. Say what must stay in view during the action, and what needs a deliberate confirmation.
3. List every function once:

| Field | What to write |
|---|---|
| Value | a real one, with its unit |
| Limits | lowest, highest, step, and the point it is measured from |
| State | also disabled, held, empty and failed, where they occur |
| Action | reads or sets, and how it is undone |
| Priority | 1 for what the main action needs |
| Smallest usable area | the control or readout, its longest label, its widest number with the unit, and its touch area |

4. Note which functions act on each other. Two controls that are not linked must not look linked: no shared scale, no common reset.
5. Fix the preset, n and density, the pointer or touch, and the narrowest window. They are the same for every drawing.

## 2. Alternatives

Draw three unless the person names a number. Each gets the same list, values and situation. They must differ in the main axis, the reading order or the way of the hand. New colours or swapped labels make no new layout.

| Principle | Fits |
|---|---|
| A display above repeated channels | reading one common measure |
| A ledger with fixed columns | comparing the same value across rows |
| A display between mirrored strips | two hands at work while the eye stays in the middle |
| Source to destination | routing, with the direction drawn |
| One main dial with smaller controls | one value that moves several others: show which, and what a reset covers |
| An equal grid | peers. For steps in an order, use a row |

## 3. Drawings

Draw all layouts at one scale, in px, as static SVG or HTML, with the product's typeface and real labels and values. Mark made-up values as made up.

Work in this order:

1. The outer edge, the inset, the main axes and the distances that repeat. Every division has a reason in use. Room left over goes to the travel of a slider or to the display.
2. The touch areas, before any visible mark. Leave room for the hand, an open menu, the longest label and the widest number.
3. The visible marks. Line up equal controls by their centres and equal values by their unit or decimal point. Keep a reset beside what it resets.
4. The measures, outside the edge, in another ink than the controls. Dash the axes and the touch areas, so that nothing depends on colour alone.

Places may be mirrored. The direction of "more", the reading direction and the text are not. Mark a wanted asymmetry with its reason, and show the zero on a scale that has one.

Every length has one of three kinds, and the drawing says which:

| Kind | Meaning | Write |
|---|---|---|
| source | a row of `derive.mjs` for the preset, n and density | the row's id |
| computed | follows from other lengths in the drawing | the sum |
| proposed | a choice of this drawing | the reason, and what would test it |

Take the lengths from this skill:

| For | Read |
|---|---|
| heights, insets, slider and meter tracks | [equations](equations.md) › 3 and 4b |
| the frame and its corner | [equations](equations.md) › 5 and 6 |
| gaps between controls, rows and groups | [equations](equations.md) › 7 |
| columns of equal width | [equations](equations.md) › 8 |
| room for the focus ring | [equations](equations.md) › 10 |
| touch areas, T_hit | [equations](equations.md) › 11 |
| whole pixels, rounded last | [equations](equations.md) › 12 |
| a narrow window, long labels, messages that must not move a control | [equations](equations.md) › 14 |

A gap for the eye can be too small for touch areas. In the example h is 30 and T_hit is 44 (both source), so a touch area stands 7px out above and below (computed). Two rows at the `grouped` gap of 10 (source) would overlap by 4px (computed). The rows take the gap between form fields, 15 (source), which leaves 1px (computed).

Draw the narrow window too, with the same functions. Write down what moves, what is left out, the narrowest width and any new gesture.

## 4. Checks

- **Sums.** Along each axis the parts and gaps add up to the outer edge. Draw the measures in order, starting at the first edge and ending at the opposite one. Each starts where the last ended. On a zero mark, point `data-len` to its row in the table of lengths.
- **Overlaps.** No touch area meets another, and each control lies inside its own.
- **Text.** The longest label and the widest number fit, measured in the product's typeface.
- **Reach.** Follow the main action: choose, adjust, watch, hold, recover. Note where the hand covers what the eye needs.
- **Keyboard.** Name the order of focus. It follows the reading order, and the ring has room.
- **Touch and narrow window.** The same task can be done there.
- **Without labels.** The groups can still be told apart.

`node scripts/panel-layout.mjs <page.html>`, run from the skill's folder, checks the first two on a page marked up like the example. It also checks that every part is measured, that each layout shows the listed functions and values once, that touch areas reach T_hit for touch, and that source and computed lengths are right. It reads presets by their shipped name and coordinates without `transform`. It does not see text widths, or how large a mark such as a slider's handle is drawn.

Compare all layouts by the same questions, and give the evidence for each answer. A main action that is unsafe or cannot be reached rules a layout out, whatever else it does well. This page gives no weights for a score: none have been tested.

## 5. Recommendation

Recommend one layout for one named use. Say what it costs, when another one wins, and what is still open.

A recommendation is no approval. The person chooses, and building starts after that.

A drawing shows sizes, order and room. It cannot show:

- how a control feels, or how exactly it can be set
- whether people find, understand or remember it
- delay, movement, or a value that changes while it is read
- what a real hand covers, on a real device, in real light
- whether keyboard and screen reader work

Write each of these that matters as an open question, with the test that would answer it. Working versions answer some of them. If they are installed, `component-variants` compares working versions of one component on a page, and `explore-variants` compares small live answers to a question that is still open. Both are optional.
