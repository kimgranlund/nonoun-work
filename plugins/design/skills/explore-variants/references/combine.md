# Worked example: a combine request

Read at step 4 of [Reading the feedback](../SKILL.md#reading-the-feedback) when `overall.next` is `combine`: the
picks are joined into one workflow, not stacked as one screen each. Turning every pursued study into its own screen
repeats the actions and can lose the selection when the reader switches views.

## Round one feedback

A reviewer pursues five studies of one export flow and asks to combine them: one previews the result, one shows its
structure, one lists warnings, one selects a subset and one finishes quickly. Two other variants were not judged
(`null`). Stop and ask, "What should happen with the other two?" The reviewer replies, "Leave those two open.
Combine just the five I marked." Record that answer before starting round two. Keep the two on the page,
hidden until asked for.

## Map each pursued study to a task

| Study | User task | Kind |
|---|---|---|
| Preview | See what will come out | View |
| Structure | Understand how the parts relate | View |
| Warnings | Find what will go wrong | View |
| Subset | Choose what to include | Shared state |
| Quick finish | Be done without visiting the rest | Primary action |

Studies that serve different tasks are complementary views of one workflow. Studies that answer the same task in
two ways are alternatives, and only those still need a verdict.

## Shared state, kept once

- One selection: deselecting an item in any view removes it from every view.
- One warning set, computed from the selection: a warning for a deselected item disappears everywhere.
- One primary action, with the same label and the same count in every view.
- Quick completion from the first view: the reader can finish from preview without opening another view.

## The Direction for round two

The Direction states the task mapping and the shared state above, then holds two judgeable sub-variants, each its
own `section[data-variant]` with the same `data-moment`, over identical data and tasks, so the only open decision
is navigation:

- Labeled tabs: Preview, Structure, Warnings, Select, with the primary action outside the tab panel.
- An icon rail: one button per view, each with an accessible name (`aria-label` or visible text on focus), the
  same primary action beside it.

Both read every shared control. In each, deselect an item, inspect a warning and return to preview: the selection,
the warnings that apply and the primary action's count agree across views, and every fixture control works.
Round one's feedback, this mapping and the Direction stay on the same artifact.

## When alternatives still need separate evaluation

A conflicting pair is not combined. If the reviewer also pursued "finish without confirming" and "confirm every
warning before finishing", the two cannot share one primary action: the Direction shows them as two sub-variants
with `data-pick="one"` on their moment, and the reader chooses. Never blur a conflict into one mock.

## Stop on build

When the reader confirms the navigation choice and asks to build, stop exploring. Hand over
as [handover.md](handover.md) says: the spec holds the chosen navigation, the shared state and the conflicting pair's
outcome, and the fixture steps above become cases, with what is there after the export as the ending. The two variants
that were not judged in round one are listed as not judged, never as rejected.
