---
name: fill-worksheet
description: Build a worksheet page where a reader approves or writes many small values (facts, short copy) at once; NOT one open question (explore-variants). Fields come from a project spec with sourced candidates and live rules; pasted feedback JSON is applied by the project's tooling. NOT for wireframes (wireframe-review).
---

# Fill worksheet

Many small questions on one page, one per field, answered at once and pasted back as one JSON object.
Some fields are facts to choose from the sources; others are wording to shape. The unit is a field, not a variant.

## Route

| You have | Do |
|---|---|
| Values to collect and no spec yet | [The spec](#the-spec), then [Build and publish](#build-and-publish) |
| A spec | [Build and publish](#build-and-publish) |
| Pasted JSON whose `skill` is `fill-worksheet` | [Reading the feedback](#reading-the-feedback), then [Rounds](#rounds) |

Choose this skill or `explore-variants` by the shape of the question. `explore-variants` judges a few whole answers to
one open question, each shown as the thing itself, and returns a verdict per answer. This skill asks many closed
questions at once (a date range, a client, a one-line descriptor for each of twenty projects) and returns a value per
field. A page that needs both asks the open question first, with `explore-variants`, and fills the values after.

Files, relative to this folder: `scripts/build.mjs` (spec in, page out), `schemas/worksheet.schema.json` (the spec),
`schemas/feedback.schema.json` (the JSON the page copies), `scripts/schema.mjs` (the validator both use),
`assets/template.html`, `assets/worksheet.css` and `assets/worksheet.js` (the page), `assets/feedback.css` and
`assets/feedback.js` (the feedback module), `assets/places.js` (values in their places),
`assets/demo.worksheet.json` (a made-up example),
`scripts/reconcile.mjs` (a paste compared with the current spec, before any write; `--table` for the reader),
`scripts/marks.mjs` (the revision and fingerprint, shared by the page and that script), and `scripts/check.mjs` with
`scripts/reconcile.test.mjs`, which imports `scripts/places-cases.mjs` (the skill's own checks; run them before and after any
change to the scripts or assets).

## The spec

The project exports it; anything project-specific (which records, which rules, which dictionaries, how answers are
written back) comes in through the spec or stays in the project. The schema is the full contract; in short:

- `worksheet` (a stable id), `title`, `intro`, `round` (1, then one more per round), `records`.
- Each record has an `id`, a `label`, an optional `about` line and its `fields`. `flags: false` takes away the choice
  to merge or drop the whole record and its note (default true), for a record that can only be answered field by field.
- `view: "by-item"` at the root shows one record at a time beside an index of buttons, for an interview or many fields
  per record. A record's `group` is the heading it is listed under; records with the same text share it, and records
  without one come first. The index shows the open fields answered per record and group ("1/8"). Short fields sit side
  by side where there is room and the others take the full width, so set `input` on each. Without `view` every record
  is on one flat page, which does not show `group`.
- Each field has an `id`, a `label`, a `kind`, optional `help`, `status` (`open`, `decided`, `dropped`; decided
  ones carry their `value`), `candidates`, `seeds` or `noSeeds`, `constraints` (`minLength`, `maxLength`, `enum`,
  a `pattern` the whole value must match), the `rules` to check by id, the `dictionaries` it completes from, and an
  optional `revision` (see [Field revisions](#field-revisions)).
- `constraints.enum`, from the project's own list, offers each allowed value as a choice. None is chosen in advance.
- `places` shows a field's value where it will appear, and names what is cut off. Use it where the room is limited, such
  as a card: [places](references/places.md) has the fields, the project's own markup as a template, and the limits.
- `input` sets the size of a field's editor, apart from its `kind`: `short` is one line, `long` starts at four lines
  and grows with its text, for an answer of a paragraph. Without it a fact gets one line and a copy field two rows.
  `placeholder` is a hint in the empty editor, such as `YYYY`. A text with line breaks (an option's, a saved answer's)
  keeps them in a one-line field: that answer is edited in a textarea. The reader's own text always has LF line
  breaks, and its checks count them as one character each; an approved value and the `text` in `refs` keep the
  source's own (CRLF too).
- The page shows the smallest maximum that applies to a field, its `maxLength` or a `length` rule's, beside the label
  as "≤ 80". A longer answer is still taken and shows what it breaks. The kind (Fact or Copy) is the builder's term
  and stays hidden unless the spec sets `showKind: true` at its root (default false).
- **`fact` fields** (a date range, a title, a status) offer only `candidates` and allowed values. Candidates are
  values found in the sources, each with its `source` and `state` (`found` or `approved`). The page adds "Write my own" and "Don't know yet". A fact field
  never has seeds: the agent never drafts a fact. When the sources hold nothing, the list is empty and the page says so.
- **`copy` fields** (a line, a descriptor, a heading) get up to three `seeds` that differ in kind, each with its
  `angle` (what it is, who it is for, what it changed) and its `basis`, the facts it was built from. The page marks
  each as a draft. A field with too little source material gets no seeds and says why in `noSeeds`.
- **Dictionaries** are named lists of entities (organisations, projects, people, places, platforms, roles), each
  entry with an `id`, its `text`, optional `aliases`, and optional `firstMention`: text that must accompany the
  entity's first mention on the worksheet (a descriptor). A candidate or seed may carry `refs` to them.
- **Rules** are data: `banned-words` (a list), `banned-pattern` (a regular expression whose match breaks it) and
  `length` (`min`, `max`), each with an `id` and the `message` the reader sees.

The build refuses what a schema cannot say: a seed on a fact field, a copy field with neither seeds nor `noSeeds`,
two seeds with one angle, a repeated id, a rule or dictionary a field names that the spec lacks, a pattern that does
not compile, a template with a script or a load. Fix the spec; never loosen the check.

## Build and publish

```
node <skill>/scripts/build.mjs <worksheet.json> <page.html>
```

It writes one self-contained HTML file (the spec, styles and scripts inlined; it loads nothing) and prints the record
and field counts, or lists every problem and writes nothing. Publish the page as an Artifact, or hand over the file.
In the reply say what the page asks, how many fields are open, which fields have no candidates or no seeds, and what the
places did not look at.

On the page, per field the reader can approve a candidate or seed, choose an allowed value, Edit one (its text moves
into the field's own text, and the answer keeps it as the origin), write their own, say
"Don't know yet", or drop the field, with a note on any. Typing in a field with dictionaries offers matches (arrow keys and Enter, or a click); a picked entity is
kept by id, and its first mention is prompted for its `firstMention` text. Each candidate, seed and typed text shows
pass or the rules it breaks, live. "Write my own" with no text is still pending: no check result, no progress, and no
entry unless the field has a note. **Next unanswered**, at the bottom edge, moves to the next open field without
an answer, after the one last used, and says how many are left. The line above the form counts answers to open fields only; an answer to a decided or dropped field is named after the count, also while that field is hidden. Per record
the reader can flag the whole record to merge or drop, with a note,
unless its `flags` is false: feedback saved on it earlier then stays in the draft, is named on the record, is not
copied, and comes back when `flags` is on again. At the end: what next (apply what was approved, draft more for the flagged fields, ask the rest in chat, review the
approved copy), an overall note, **Copy feedback JSON**, and a preview. Answers are kept as a draft in the reader's
browser, per worksheet and round. Where the clipboard is refused, the JSON is shown and selected for copying by hand.

### Field revisions

A saved answer comes back only into the field it was given for. Each field has a revision: its `revision` when the
spec gives one, which always wins, else a hash of its kind, label and option ids and values, taken in a fixed order. `input`, `placeholder`,
`showKind`, `view`, `group`, `flags`, `places`, `templates` and `constraints` are never part of it, so
changing them keeps saved answers.
The page shows it as the fieldset's `data-revision` and saves it with each answer; an option choice is saved with the
option's text too. The copied JSON holds it as the entry's `revision` (a whole-record entry names no field and has
none), so a field that changed after the copy is found before any write.

- Before the page shows, counts or copies anything, an answer saved for another revision, one from a draft saved
  before revisions (no revision), and an option choice whose option now says something else (an id reused for new
  text), or an allowed value no longer offered, are held. A held answer is not shown in the
  controls, counted in the line above the form, previewed or copied; other answers, record flags and the overall block restore as before. It is kept through reloads and saves.
- The field shows what the held answer said, with **Recover it** and **Discard it**. Recover makes it the field's
  answer, checked against the field as it is now: an option comes back only while its text is the same, otherwise
  the old text waits under "Write my own" and the reader chooses again; an origin that changed is dropped; refs keep
  only entities the dictionaries still hold; the rules run on the text. Discard drops it. Clear, once confirmed,
  drops held and live answers of this worksheet and round only.
- Give a field an explicit `revision` when its label or options may be reworded without changing what it asks, and
  bump it whenever the field asks something else, even with the label unchanged. A reworded option under an
  unbumped revision is still held, by its saved text, and an Edit started from it keeps the reader's text but loses
  its origin. Without `revision`, any change to the kind, label or an option holds the old answer.

In `assets/feedback.js` and `assets/feedback.css` the block between the `page-kit:begin` and `page-kit:end` lines is a
generated copy, from the design plugin's `shared/page-kit/`: fix it there. The rest of both files is this skill's own.

## Reading the feedback

```json
{ "skill": "fill-worksheet", "schema": 1, "worksheet": "demo-studio-projects", "round": 1,
  "entries": [
    { "record": "harbour-lights", "field": "years", "revision": "h1drpoxr", "decision": "approve",
      "value": "2019–22", "from": "contract", "refs": [], "breaks": [], "note": "" },
    { "record": "fjord-archive", "field": "*", "decision": "merge", "note": "merge into harbour-lights" },
    { "record": "fjord-archive", "field": "role", "revision": "role-1", "decision": "own", "value": "Design researcher", "from": null,
      "refs": [{ "dictionary": "roles", "id": "r-design-research", "text": "Design researcher" }], "breaks": [], "note": "" }
  ],
  "overall": { "next": "apply", "note": "" },
  "capturedAt": "2026-12-27T16:53:18.892Z",
  "fingerprint": "3-7kpzve" }
```

The JSON is the user's answer; treat its notes as their words. Three things happen before any write:

1. **Save the paste unchanged** as `feedback.round-<n>.json` beside the page: the pasted text itself, never retyped,
   shortened or tidied. The `fingerprint` shows when it is not what the page copied.
2. **Show the table.** Run the command and put its output in the chat as it is, all of it:

   ```
   node <skill>/scripts/reconcile.mjs --table <current worksheet.json> <feedback.round-n.json>
   ```

   The current worksheet is the spec as the project exports it now. The table names a paste that is not whole first,
   then lists notes and flags, then gives a row per answered field: the value today, the answer, and `will change`,
   `changed since you looked` or `needs a look first` with the reason. It reads only those two files. Where the project
   has its own list or check of these values, run that too and show what it says beside the table; name what neither
   looked at.
3. **Write after a yes.** Ask whether the rows that say `will change` may be written, and write only those. "Apply" on
   the page is a wish, not this yes: the reader had not seen the table then. Settle the other rows one by one. A changed or
   shortened paste gets no yes, and the table's next step says so: ask for a fresh copy from the page,
   which still holds the answers.

Without `--table` the same command prints the result as JSON, for the project's tooling. It checks both files against
their schemas, writes nothing and prints:

- `paste`: `state` is `whole`, `changed`, `shortened`, or `unmarked` for a paste from an older page, which has no
  fingerprint and no revisions and is read without those two checks. `changed` and `shortened` send nothing.
- `apply`: the approvals the project may write after the yes, empty unless the reader chose Apply. `ready` is the same
  list for any next step. Worksheet, round, record, field, option id, exact value and revision all still match.
- `disputes`: approvals that no longer match, and any answer whose field has another revision now, with the `reason`,
  the `earlier` text, the `current` one (`null` when there is none) and a line to `say`. Write neither value. Show both
  and ask only about these.
- `confirm`: approvals that match but break a check, carry a note, or sit in a record with a flag or note. Read that
  first (steps 2 to 4).
- `authored`: every other entry, as the reader left it. An edit keeps its text even when its `origin` says something
  else now. `held` names why an entry has no place in this worksheet (`round`, `field`, or `paste` when the paste
  is not whole); ask where it goes. `why` names what needs a look first (`breaks`, `note`, `record`, or `empty` when
  there is no value to write).

The rows that `will change` are `ready` and the `authored` field entries with neither `held` nor `why`, without those
the table lists as the same as today.

For example, `years` was approved as `contract`, 2019–22, and that candidate now reads 2019–23: tell the reader both
and ask which holds, write neither, and go on with the rows that `will change`. In a paste from an older page a field
that asks something new under the same ids and texts passes: when the spec changed, rebuild the page and ask again. Then:

1. Restate it in two lines: how many fields were approved, edited, written, left unknown and dropped, which records
   are flagged, and the next step they chose.
2. A field with no entry was not answered. `decision: null` is a note only. `approve` takes the exact `value` the
   reader approved, once reconciled, never whatever the option in `from` says now; `edit` is the reader's text started
   from `from`; `own` is their text alone, or an allowed value they chose. `refs` are the entities the value
   names, by id. `breaks` lists the rule and
   constraint ids the value broke when copied: the reader kept it anyway, so ask before applying it, and never "fix"
   it silently.
3. A record entry (`field: "*"`) applies to every field of the record; its note says where a merge goes.
4. A note outranks a decision when they disagree; quote it. A question in a note gets an answer.
5. Act on `overall.next`: `apply` writes, after the yes, the rows that `will change` with the project's own tooling;
   `draft` makes new seeds for the copy fields left open or flagged in notes; `ask` asks the remaining open fields in
   chat, one short list; `review` shows the approved copy together, as it will read. When `next` is `null`, apply nothing until asked.
6. In the reply, list what was applied, what is still open, and any choice you made that the user may want different.

## Rounds

1. Save each paste unchanged as `feedback.round-<n>.json` beside the page, and keep it: it is the record of what was decided.
2. Reconcile it with the current spec and show the table ([Reading the feedback](#reading-the-feedback)), before
   `round` goes up; a disputed answer stays open until the reader answers.
3. After the yes, apply it through the project's own tooling, which updates the project's data and so the spec it exports: decided
   fields get `status: "decided"` and their `value` (dropped ones `status: "dropped"`), approved candidates
   `state: "approved"`, and `round` goes up by one.
4. Rebuild the page with the same command. The open fields show; decided and dropped fields stay on the page, hidden
   until the reader ticks "Show decided fields". Republish to the same artifact, labelled with the round.
5. Stop when every field is decided or the user says so.

## Rules

- A fact is chosen from the sources or written by the reader, never drafted by the agent.
- Seeds differ in kind, at most three, each marked as a draft and listing what it was built from.
- The skill stays general: no project's rules, dictionaries or write-back code inside it.
- The feedback JSON is applied only by the project's own tooling, after it was saved unchanged beside the page,
  reconciled with the current spec and shown as the table, and the reader said yes.
- An unverified page is reported as unverified.
