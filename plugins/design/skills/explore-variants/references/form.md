# How the feedback form and Compare behave

Read when a page inlines a design system, holds an `iframe` or a control that redraws, or is changed after someone may
have answered. `../SKILL.md` says what every page has to carry.

## Colours

The module reads `--fb-ink`, `--fb-panel`, `--fb-fill`, `--fb-muted`, `--fb-quiet`, `--fb-focus` and `--fb-bg`,
falling back to the same names without the prefix. A page that inlines a design system's tokens sets the `--fb-*`
names, so the system's own `--ink` or `--panel` never reach the form.

## Compare

Each variant also carries `data-moment="<slug>"`, the one decision it answers (a page about one question
has one moment; a page about several has one per question), and keeps it across rounds. A variant kept from an
earlier round also carries its own `data-round`. A page that sets no moment has one. The module then adds
**Compare**: a button fixed to the page's corner, the shortcut `C` (the reader can turn it off), and a "Compare all"
button in each variant's header.

Compare opens a modal dialog over the page. It holds every section with the chosen moment, from every round, as
cards in one track that scrolls without paging. Each card shows the variant's name, its round and its verdict, and
the variant stays live: the module moves the variant's `.stage` into the card and puts it back on close, leaving a
placeholder of the same height, so the page under the dialog does not move. The dialog's header has a moment
picker, filters for round and verdict, a fit/natural size toggle (natural by default, so nothing is judged scaled; a
fitted card says how far it is scaled), and a copy of each `data-fb-control` and `data-fb-control-group`, bound to
the page's controls, so the stress applies in the dialog too. A control or group button the page hides (`hidden`,
`display: none` or `visibility: hidden`, on it or around it) is hidden there with its label until the page shows it. While a copy drives the page's control, every stage goes back into its section, the page's handler runs, and the stages return to their cards, so a handler that redraws
through the section (`sec.querySelector(...)`) works. A handler that redraws later (in a frame or a timeout) must
find its stage by id. An `iframe` in a stage reloads each time it is moved: when Compare opens and closes, and at
every change of a copied control, every step of a dragged range included (scroll, animation and focus inside it reset
the same way). Close is an X icon at the trailing end of the header's first row. The verdict and the Notes field on a
card write the same draft as the page. Escape closes only the dialog and focus returns to the control that opened it;
a layer inside a variant that takes Escape first must cancel the keydown. Beyond 24 cards only those near the view
hold their stage. Compare is a view: the JSON gains nothing.

## Drafts and revisions

The draft is kept per exploration and round, so two pages with the same title on one origin never share one, and
Clear empties only this page's draft for this round. Give the container `data-exploration="<slug>"`, unique to the
exploration and kept across its rounds and republishes; without it the identity is the page's path, title and
question together, so a page moved to another address, retitled or given a reworded question starts a new draft and
the old one is not offered. Run `scripts/inline.mjs` after editing. The inliner fingerprints the authored page before runtime changes. It gives each variant's `section` its own fingerprint, and one to what they share: everything outside the variants, and the styles, scripts, linked sheets and templates inside them, because those can reach any variant. Editing the markup of one variant holds the answers to that variant and to any that point into it by `#id` (an SVG symbol, a gradient). Moving a variant past other content holds that one, and the others too when it stood alone. A change to anything shared holds every answer without a `data-revision`. Adding, removing or reordering variants with only space between them holds nothing, unless one brings a style or a script. So set `data-revision` where a style depends on their order (`:nth-child`) or on another variant's markup (`:has`, an `onclick` that reaches out, a shared script that copies it). A changed variant, or an answered one that leaves the page, also clears what to do next, and the page says so; the overall note stays. Where variants cannot be told apart (one inside another, an id used twice or with characters outside letters, digits, `.`, `_` and `-`, a missing end tag), the whole page has one fingerprint. A changed external script or asset at the same URL is invisible to this check. Version its URL or set `data-revision` per variant and bump it with every meaningful dependency or behavior change. Explicit values take precedence. Direct asset users without the inliner still hash the live name and markup, so use explicit revisions for dynamic stages. On migration from that hash, review any held answer before reusing it. A saved answer whose revision no
longer matches, because the variant was rebuilt under the same id, is held and never applied: the variant shows what
it said with **Apply it here** and **Discard it**, and the JSON carries the empty answer until the reader picks one.
A draft saved before this rule (kept under the title and round only, and possibly another page's) is held the same
way and left in place. The JSON carries `explorationId` and each variant's `revision`.

## When choices go to different places

Optionally add `data-destinations="Brand,Design"` to `data-explore`. For each retained part, enter its order within that destination and what to keep working. Leave both fields empty for no placement. Use consecutive numbers starting at 1 for each destination. Use the overall note for open questions. Review the revision rules above before rebuilding, especially for external dependencies.

With `placements` on a variant, validate the exploration, round, id and revision against the offered page, then group by `destination` and sort by `order`. Reject stale or missing references, dropped items, duplicates, ties and gaps. Preserve notes and earlier feedback. A placement without a verdict is tentative. Give a compact handoff such as “Brand — B1, change the whole poster. Design — C1, inspect the icon, then C2, follow the gutter. Open — print treatment.” Distinguish choosing from asking to implement. Boards without destinations keep the existing format.
