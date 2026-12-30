# Recipe: a UI layout or interaction

Read before step 3 of the procedure when the question is how something on screen is laid out or operated.

| | |
|---|---|
| Specimen | A live mock, rendered from the fixture by script and operable where the idea depends on operation (choose a day, open a column). A static picture of an interactive idea hides its cost. |
| Fixture | Real content, the same in every variant: the ordinary items most screens hold, and the cases that make the problem hard (the long title, the overlap, the very short item, the empty day). Never lorem ipsum. |
| Stress | A slider or toggle on what makes the problem hard (width, count, length, time), applied to every variant at once. A second control only when a later round needs it (a "now" scrubber for time-dependent states). |

## Choosing variants

The usual axes: what carries the text, what carries the quantity, whether the frame is kept or dropped,
orientation, all at once or one in focus, where detail lives. Besides the tests in step 3: no two variants share a
silhouette at thumbnail size.

## The fixture when a variant stands for a kind of product

The fixture is that product in use (the player playing, the article being read, the game being played), with no
navigation or headline about it. A landing page is a fixture only when the subject is a landing page.

## Rules for the mocks

- Use the product's own tokens and components in the mocks, and follow its standing rules there (for example no
  borders, neutral selected states), or the reader judges the wrong thing. What a mock needs beyond them is marked, by
  `limits.md`.
- State by shape as well as colour (hollow and filled, size, weight), so a variant is judged without colour.
- A specimen that stands for a system takes that system's own values (its label on a solid, its ramp steps, its
  lengths), in both schemes. Where a value is the page's own stand-in, the page says so.
- A page built from values derived at build time (a size system's rows, a palette) keeps each round's derived
  values with that round's file. Rebuilding an earlier round must not redraw it with today's values.
- Prototype CSS for a variant is scoped to that variant (`[data-variant="x"] .icon`, or wrapped in `:where()` so the
  system's real classes win). Never write a bare class selector in the system's own layer: a later helper there beats
  the system's class on every specimen that uses it.
- Write that scope as the bare attribute. Compare moves the live `.stage` into a card, inside a wrapper that carries the
  same `data-variant` and the custom properties, text colour and type the section inherits at that moment, so
  `[data-variant="x"] .icon` and `var(--token)` give the same result there. A selector that names the `section`, its id
  or class, or a class on an ancestor (`.dark .icon`) stops matching in Compare: have the theme or size control set a
  token, or a class on the stage itself.
- Keep the system's bundle in its own `<style>` or `<link>` marked `data-fb-system`, apart from the page's own CSS, and
  mark each as-built specimen (one drawn only by the system's classes) with `data-fb-built` on its wrapper. After load
  the feedback module measures each element inside it with every other stylesheet disabled; a size that changes is
  named in a note under the variant, and a page with no marked bundle says the specimen was not checked. An element
  sized by a font or width the page sets above the wrapper also reads as changed.
- When a round switches a variant to the real implementation, remove that variant's helpers, copy the system's
  bundle again from its current build, and record its source and the time it was copied under Technical details.
- When a round fixes something the user pointed at, say whether the fix was looked at in a render, and in which
  schemes and states it was not.

## A size stress

- When the stress is the system's base size, drive it through the system's own mechanism: the root font size, or
  the token the system documents for it. Never set `font-size` on a wrapper around the specimens unless the system
  says a wrapper is its scope. A system that sizes text from the root (`rem`) ignores a wrapper, so lengths follow
  the stress and text does not.
- Measure every dimension the question is about. With a size stress, measure the rendered text size as well as
  the box (height, padding, glyph), at each stress value, and show a mismatch on the page as a failure, not as
  correct.
- If the system has a fluid scale that would shift the result (text that grows with the viewport), the page turns
  it off and says so beside the stress control.

## Calendar event layouts

The UI recipe, on the calendar event problem this skill was written from: a week scheduler whose event titles
wrapped inside narrow day columns. Round 1: five variants on five axes (a rail with a floating label; dots with one day
listed below; an agenda list with no grid; a sideways timeline; one day wide with the rest as slivers), nine
shared events including an overlap and a quarter-hour meeting, a width slider, a ladder as the reading. The user
picked dots and agenda with a toggle and asked three questions (emphasise the current or next meeting, a
current-time line, past versus upcoming). Round 2 answered each on the page: the current event's dot grows to
a bar with its title, the next gets a halo and the time to go, a dashed now line, past events hollow and quiet,
and a "now" scrubber as the second control so every state could be seen.
