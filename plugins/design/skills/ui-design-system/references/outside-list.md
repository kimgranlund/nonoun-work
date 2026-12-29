# Ask what is missing

Compare the project's parts with a list from outside, when a system is created or audited. A project's own checks see only what the project already has. The result is one table and one question to the user. A missing part is a question, not a task.

**Create nothing without a yes**: no part, token, stub, ticket or file, and not the table as a file either. The table goes into your answer. What the user has already asked for by name has its yes.

Contents: [Ask once](#ask-once-which-list-to-use) · [Small project](#small-project) · [Fill the table](#fill-the-table) · [Ask about the open rows](#ask-about-the-open-rows) · [The list](#the-list) · [Order of work](#order-of-work-when-you-create)

## Ask once which list to use

1. Look for the project's own list first: a manifest, an inventory, a coverage list, a page that names all parts, an earlier table like this one, or a check that compares them. If there is such a check, run it first and use this for what it leaves out.
2. Find out whether the [project is small](#small-project).
3. Ask one question, and give your recommendation with it. Say what you found:

> Does the project have a list of its own of the parts and colours it should have? I found `<file, or none>`. If there is none, I can compare with the parts of the Radix primitives and the twelve colour steps of Radix.

For a small project add: "That list is probably too much for a project of this size. I recommend to stop at the parts the product uses."

The project's own list wins over the one from outside. Do not ask if the user or an earlier table has already answered. If nobody can answer, take your recommendation, write above the table that the choice is not confirmed, and go on.

## Small project

As a rule of thumb, a project is small if it is one product with about five pages or screens or fewer, and no other product takes its parts. Then say that the outside list is probably too much, and let the rows be only the parts and colours that the product uses. Write below the table how many names of the list you did not compare. Take the whole list only if the user asks for it.

## Fill the table

Keep two things apart. **The system** is what is offered for reuse: a component, a documented class, a library part that the project has adopted, or a native element that the shared styles cover. Without a guide or package, it is the folder or style sheet that several pages load. **The product** is the pages that use it.

Give each name of the list a row. Then add a row for each part that the product uses and the list lacks. Fill exactly one of the three columns after the name:

| Column | Fill it if | Write |
|---|---|---|
| Present | The system has it | The project's name for it, and the file |
| Missing on purpose, and why | The user or a file of the project gives a reason | The reason, and who or which file gives it. Never supply a reason yourself |
| Open | Everything else | What you saw, and the question. Say if a page has built it by hand, or if you found no use |

- Compare the purpose, not the name. A `Modal` is a Dialog, and a styled `<select>` is a Select.
- "No page uses it" is no reason. The row stays open.
- Present says that the part exists, not that it works.
- For a new system with nothing built, the product is the tasks it is for. Name in each open row the task that needs the part.

Do the same for colour in a second table with the same columns, one row for each job. Compare jobs, not the number of steps: a palette of five colours can do all twelve, and one colour can do several. Go through the jobs once for the whole palette, not once for each hue. A job is present if a named value does it. A colour written straight into a part or a page is open, also inside the system. If only half of a job is there, such as the border without the focus ring, split the row.

An excerpt:

| Part | Present | Missing on purpose, and why | Open |
|---|---|---|---|
| Tabs | | | Built by hand in `pages/orders.html`. Take it into the system? |
| Slider | | | No use found in `pages/`. Needed? |
| Tooltip | | "Hints stay visible, because most readers use touch" (`GUIDE.md`) | |
| Dialog | `modal`, `parts/modal.css` | | |
| Date field (not on the list) | `date-field`, `parts/date-field.css` | | |

| Colour job | Present | Missing on purpose, and why | Open |
|---|---|---|---|
| Hovered solid backgrounds | | | `pages/orders.html` writes `#1a45bd` for it. Give it a role? |
| Solid backgrounds | `--semantic-color-action-solid`, `roles.css` | | |

Put the open rows first. Above the tables name the list, its address and its date. Below them say what you did not look at: pages you did not open, states, themes, other products, and whether the parts work.

## Ask about the open rows

End with one question for all open rows, not one for each. Recommend an answer per group:

- **Used, but built by hand**: take it into the system.
- **No use found**: leave it out until a task needs it. With a yes, "no task needs it yet", the user's name or role and the date become the reason, and the row moves to missing on purpose.

Then stop. After a yes, build only what the yes names. Offer to keep the table beside the project's own list, so that the next audit reads it and does not ask again.

## The list

Names only, read on 2026-12-29. If you can open the addresses, compare the names first and give your own date. If not, use these with this date.

**Parts**, from the section "Components" of the [Radix primitives](https://www.radix-ui.com/primitives/docs/overview/introduction): Accordion, Alert Dialog, Aspect Ratio, Avatar, Checkbox, Collapsible, Context Menu, Dialog, Dropdown Menu, Form, Hover Card, Label, Menubar, Navigation Menu, One-Time Password Field, Password Toggle Field, Popover, Progress, Radio Group, Scroll Area, Select, Separator, Slider, Switch, Tabs, Toast, Toggle, Toggle Group, Toolbar, Tooltip.

Form, One-Time Password Field and Password Toggle Field were marked "Preview" there. The six names under "Utilities" are aids for building and are left out here.

The list holds behaviour that is hard to build. It has no plain button, link, text field, table, card or badge. Those come in through the rows for what the product uses.

**Jobs of a palette**, from the [twelve steps of Radix Colors](https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale):

1. App background
2. Subtle background
3. UI element background
4. Hovered UI element background
5. Active / Selected UI element background
6. Subtle borders and separators
7. UI element border and focus rings
8. Hovered UI element border
9. Solid backgrounds
10. Hovered solid backgrounds
11. Low-contrast text
12. High-contrast text

It has no jobs for status colours, charts or shadows. Add a row for each one that the product uses.

## Order of work when you create

Put the scales in order before any component. Each layer reads only the one below it:

1. **Raw values**, the sizes first: type, space, control heights, corners and strokes. Then the colours. Choose one base and one rule that gives every step, and write the rule beside the values. To calculate them use `ui-geometry` if it is installed, and `ui-colors` for the colours. Without them, [build the ladders by hand](tokens.md#build-ladders-by-purpose), and say that no tool calculated or checked them.
2. **Roles** name a purpose and point to a raw value: the inset of a control, the text on a solid colour.
3. **Parts** read roles, never a raw value. A token of a single component belongs to this layer and points to a role.

```css
/* 1. raw values */
:root {
  --ref-space-300: 12px;
  --ref-color-blue-900: #1d4ed8;
}
/* 2. roles */
:root {
  --semantic-space-control-inset: var(--ref-space-300);
  --semantic-color-action-solid: var(--ref-color-blue-900);
}
/* 3. parts */
.button {
  padding-inline: var(--semantic-space-control-inset);
  background: var(--semantic-color-action-solid);
}
```

If a part needs a value that no role gives, add the role first. If no raw value fits the role, go back to the rule of the scale. Never write the value into the part. Begin with the steps and roles that the first parts need, and build only parts that got a yes.

If the project already has scales or names of its own, keep them and check only this order. A project with its own check for it uses that. Otherwise, search `parts.css` for raw names starting with `--ref-`, common units, hex colours in declarations and a few colour functions. This line search can mistake an ID for a colour when the opening brace is on the next line. It can miss values split across lines, hex colours just inside functions other than gradients and colours written as words, such as `red`.

```sh
grep -nE -- '--ref-|:([^;{}]*([[:space:],]|gradient\())?#([[:xdigit:]]{3,4}|[[:xdigit:]]{6}|[[:xdigit:]]{8})([[:space:],)!][^;{}]*)?([;}]|$)|[0-9](px|rem|em|vh|vw|dvh|ch|%)([^[:alnum:]_-]|$)|(rgb|hsl|oklch)\(' parts.css
```

It also prints the width in a media query, which cannot read a variable.
