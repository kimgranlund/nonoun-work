# Components, interaction, content and motion

## Inventory by purpose

Use the families as prompts. Only implement what the product needs. Record whether an item is a primitive, composed control, pattern, workflow or screen. An unfamiliar widget needs a task definition before it needs a name.

| Family | Consider | Key distinction |
|---|---|---|
| Actions and navigation | Buttons, split actions, icon buttons, links, toolbar, menus, breadcrumbs, tabs, pagination, command palette | Navigating, executing an action and choosing a value have different semantics |
| Input and selection | Text fields, textarea, search, number and date inputs, validation, radios, checkbox, switch, select, combobox, listbox, pickers, range and custom controls | Text entry, selection, filtering and immediate changes need distinct keyboard and commit contracts |
| Labels and feedback | Chip, tag, badge, status, alert, toast, progress, skeleton, empty state | A passive count, a removable label and a filter toggle can share a shape. Only actions get focus |
| Structure, overlays and disclosure | Panels, cards, accordions, drawers, popovers, tooltip, dialog, alert dialog | Specify modality, opening focus, dismissal, stacking, scroll and focus return |
| Collections and widgets | Lists, trees, tables, grids, charts, inspectors, media and domain-specific widgets | Reading a table differs from navigating and editing a grid. Include a non-drag route |
| Compositions | Forms, settings, toolbars, navigation shells, search results, chat composer, agent tool calls and review | Specify ownership of pending work, approval, partial results, interruption, cancellation, rollback and recovery |

## Component sheet

Give each item a stable ID, purpose, alternatives, anatomy, slots, variants, size rules, permitted children, forbidden combinations, API, events and defaults. Add realistic content, overflow, localisation, keyboard model, accessible name and value, implementation links, host limits, adoption and a testable example. Prefer semantic HTML. Use the [ARIA Authoring Practices Guide](https://www.w3.org/WAI/ARIA/apg/patterns/) to review applicable widget behaviour and [WCAG 2.2](https://www.w3.org/TR/WCAG22/) for accessibility evaluation. Inspect the installed library’s real behaviour. [Radix Primitives](https://www.radix-ui.com/primitives) is a useful reference for parts and composition. [Design System Gallery](https://designsystem.gallery/components) can reveal inventory gaps.

## Interaction design

Separate input states (rest, hover, focus-visible, press, drag), persistent state (checked, selected, expanded), availability (disabled, read-only, busy), validation and workflow states. Record applicable combinations and precedence by affected part. Focus-visible remains discernible over selection. Disabled controls reject actions. A busy control may still allow cancellation. Test that double activation cannot repeat a destructive action.

For each action record precondition → trigger → state change → visible response → keyboard focus and announcement → failure and recovery. Example — a repair action requires an editable selection. Without one, give a route to select an item. With one, describe the change and preserve a way to undo it. Cover denied permission, stale selection and interrupted work. Check what happens after Escape, outside release, switching windows and touch cancellation.

Compare a live control with frozen states generated from its parts. Specify foreground, background, border, shadow, outline and offset, cursor, shape, geometry and timing. A frozen specimen cannot prove operability. Keep component-specific exceptions discoverable.

## Content system

Set voice, vocabulary, sentence case, numerals, units, dates, pluralisation, punctuation, keyboard hints and localisation ownership. Specify action verbs, instructions, confirmation, empty, waiting, error and recovery language. Give paired examples with a reason.

Define the allowed semantic blocks and inline marks for rich text. Include heading order, paragraphs, emphasis, quotes and citations, code and preformatted text, links and visited states, ordered, unordered and nested lists, definitions, figures, captions, alternative text, tables, callouts and embeds. Set vertical rhythm at block boundaries. Test keyboard navigation, long URLs, wide code, translated text and table headers. For authored content specify paste handling, permitted URLs and markup, sanitisation, plain text fallback and round-trip export. Check screen reader reading order.

## Motion

For each transition record purpose, trigger, affected parts, start and end, duration, delay, easing, interruption and reversal, completion event, reduced alternative and static fallback. Tie progress to real work. Specify re-entry, simultaneous triggers and priority. Preserve meaning if animation is cancelled, disabled or never starts. Test that reduced motion removes nonessential movement while feedback remains clear. Treat decorative logo motion separately from control feedback.
