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
the old one is not offered. Each variant has a revision: its
`data-revision` when it sets one, otherwise a hash of its name and markup as the page loads (set `data-revision` on a
variant whose stage is drawn differently on every load, such as from the clock). A saved answer whose revision no
longer matches, because the variant was rebuilt under the same id, is held and never applied: the variant shows what
it said with **Apply it here** and **Discard it**, and the JSON carries the empty answer until the reader picks one.
A draft saved before this rule (kept under the title and round only, and possibly another page's) is held the same
way and left in place. The JSON carries `explorationId` and each variant's `revision`.
