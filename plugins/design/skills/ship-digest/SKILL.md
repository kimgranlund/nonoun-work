---
name: ship-digest
description: Render a period of releases (a day or a week) as one long page of what shipped, when, at what cost and what we learned, from the digest JSON sdlc's collector prints, with a Ticket it or Not needed form per learning. NOT this session's state (sdlc report), the live task table (sdlc board) or a cross-repo waste retro (sdlc fleet-retro).
---

# Ship digest

One self-contained page for a period of releases: the numbers, a clock of the day, the releases compared, where the
work went, every release with its tickets, what we learned, and the reports, runs and issues behind it. Every claim
links to its evidence, and every link is one the input JSON carries.

## Route

| You have | Do |
|---|---|
| A period to show and no JSON yet | Run sdlc's collector (below), then [Build and publish](#build-and-publish) |
| A digest JSON | [Build and publish](#build-and-publish) |
| Pasted JSON whose `skill` is `ship-digest` | [Reading the answers](#reading-the-answers) |

Boundaries: sdlc `/report` answers this thread's state now, one session; sdlc `/board` the live task table;
`sdlc:fleet-retro` waste and stalls across repos, ranked by cost and filed as tickets. The digest answers one repo's
finished, released work over a period and its learnings, for reading. It files nothing.

Files, relative to this folder: `scripts/build.mjs` (JSON in, page out), `references/digest.schema.json` (the input
contract), `references/feedback.schema.json` (the JSON the page copies), `assets/template.html`, `assets/digest.css`,
`assets/feedback.css` and `assets/feedback.js` (the page), `assets/sample.digest.json` (three real releases with four
made-up learnings in the record shape), `assets/one-release.digest.json` (one release, no learnings),
`scripts/schema-copy.mjs` (writes and checks sdlc's copy of the schema) and `scripts/check.mjs` (the skill's own
check; run it before and after any change to the scripts or assets). The build and the check validate with
`scripts/schema.mjs`, a generated copy (`scripts/generated.json` names its source).

## The input

sdlc owns the data; this skill never reads `.sdlc/`. From the repository whose releases you show:

```
python3 <sdlc plugin>/scripts/digest.py collect --since <YYYY-MM-DD> [--until <YYYY-MM-DD>] [--link LABEL=URL]... > digest.json
```

Without sdlc, write the JSON yourself from the release tags and notes, in the shape of `assets/sample.digest.json`: a value you
cannot read is null and named in `unknown[]`. The page then lacks the costs, lane times and mined learnings.

`references/digest.schema.json` is the contract, and its one home. sdlc keeps a byte-for-byte copy for its
collector's selftest at `plugins/sdlc/scripts/fixtures/digest.schema.json` (its selftest validates the collector's output and the committed real day against it); edit the home, run `node scripts/schema-copy.mjs`, and the design
gate fails while the copy differs. In short: `period` (day or week, with its zone), `repo`, `releases[]` (tag, time,
report, plugins, tickets, CI run and jobs, local checks), `tickets[]` (title, plugin, issues, lane times, cost),
`learnings[]` (below), `links[]` and `unknown[]`. Null is a field the collector could not read, named in `unknown[]`;
the page prints "unknown" and never guesses, except a CI run in progress: its `conclusion` is null (`finished_at` may be
null or already set), the page says "still running" and leaves it out of the CI wall time. An empty list named there
was not read either: with
`releases[<tag>].tickets` or `tickets[<id>].issues` in `unknown[]` the page says tickets or issues are unknown where it
would count them and marks the totals partial; an empty list not named there is a known zero. The build refuses a
release that lists one ticket twice.

A learning is the `milestone-review` record with the fleet retro's marks: `n`, `at` (the time of the evidence),
`observation`, `evidence` (a pointer a reader can open or run), `mark` (`checked` or `unverified`), `mechanism` (or
`not diagnosed`), `kind` (`plugin`, `repo`, `host`, `process`), `status` (`open`, `mitigated`, `fixed`, `accepted`)
and `change` (or `none`), and optionally `public`: `false` when the evidence is a path git ignores
(`.sdlc/runtime/...`), which no reader of the repository can open; the page marks it "not public".

## Build and publish

```
node <skill>/scripts/build.mjs <digest.json> <page.html>
```

It validates the JSON, then writes one HTML file with everything inlined (it loads nothing), or lists every problem
and writes nothing. Publish it as an Artifact or hand over the file. In the reply say the period, the counts, which
sections collapsed and why, and how many fields are unknown.

The page, top to bottom (the version 1 "work first" order of `docs/specs/ship-digest.md`):

1. Today in numbers: releases, tickets landed, CI runs green, agent cost ("estimated" while any ticket's cost is),
   CI wall time, open learnings.
2. The day on a clock: one time axis in the period's zone; per release a build bar from its first ticket lane to its
   tag, the tag, the CI bar with its result; the learnings shown as cards as numbered pins at their time. A bar that starts before the
   period is cut at its start and says when it began. A week uses the same axis with its dates on it, headings that
   say "The week", and a date beside every release's time, all in the period's zone.
3. Compared across releases: tickets by plugin (stacked, to scale up to 12, then a hatched break and the count), with
   the counts as text, and CI time by job.
4. Where the work went: plugins on the left, releases on the right, band width = tickets.
5. Every release, newest first: changed plugins as chips, the first three tickets in the report's Contents order (the
   JSON has no rank), the rest opening in place, each ticket with its issue links and cost.
6. What we learned: grouped by status (open, mitigated, fixed, accepted), then kind (plugin, process, host, repo);
   each group shows its first 3 by number as cards, with the form and a clock pin. The line under the heading says
   how many are left out; they are listed one line each in a closed list, without a form. Then a grid by kind and
   status with each count and the numbers shown as cards. A real day proposes over 100 candidates (129 on
   2026-12-19, most of them NOTES.md lines), so a card per learning would bury the few that matter.
7. Reports, runs and issues: per release its report, CI run (with its result) and issues; the period's other links;
   the fields the collector could not read.

Rules the build keeps:

- A link is a URL from the JSON, never one built from parts (a sha or a `#NNN` gets no link). An `evidence` or
  `change` that is not a URL shows as text.
- Every state in colour also reads as its word: `checked`, `unverified`, the status, the CI result.
- On a phone the wide diagrams scroll sideways at a 640 px minimum instead of shrinking; the page never does, and a
  long unbroken token (a path, a URL) breaks anywhere (`overflow-wrap: anywhere` on the page).
- A section with nothing to show collapses to one line naming where the collector looked: no learnings, one release
  (nothing to compare), no release at all.

## The form

Per learning the reader picks **Ticket it** or **Not needed** and writes a note; **Copy JSON** copies every answered
learning, and **Clear** (two presses) empties the draft. Answers are kept in the reader's browser under the page id
(`<repo>/<start>..<end>`), each with the learning's revision, a hash of its observation, evidence, time, kind and
status. An answer saved for another revision is held: its decision and note are shown under the learning with **Recover
it** and **Discard it**, and it is not counted or copied until the reader recovers it or answers again. Any change of
`status` (`open`, `mitigated`, `fixed`, `accepted`, in either direction) holds the answer, since a ticket may no longer
be needed; a change of `mechanism`, `change`, `mark` or `public` alone does not. When a rebuild returns to the revision
an answer was saved for, that answer is active again; if a newer answer was saved in between, both are offered and the
reader picks. Recovering over an active answer sets that one aside. Drafts saved before the status was part of the
revision are held once, at the first rebuild. The form styles, the copy with a clipboard fallback and the two-press
Clear come from the design plugin's `shared/page-kit/`, generated between the `page-kit:begin` and `page-kit:end` lines
of `assets/feedback.css` and `assets/feedback.js` by `shared/page-kit/sync.mjs`; fix them there. The draft store, the
held answers and the payload are this skill's own.

## Reading the answers

```json
{ "skill": "ship-digest", "schema": 1, "page": "nonoun-work/2026-12-19..2026-12-19",
  "period": { "start": "2026-12-19", "end": "2026-12-19" },
  "entries": [ { "n": 1, "revision": "1x2k9q", "decision": "ticket", "note": "time each engine" },
               { "n": 3, "revision": "0f7c3a", "decision": "not-needed", "note": "" } ],
  "capturedAt": "2026-12-19T18:02:11.000Z" }
```

The JSON is the user's answer; treat its notes as their words. Check it against `references/feedback.schema.json`,
then restate it in one line (how many to ticket, how many not needed). A learning with no entry was not answered;
`decision: null` is a note only. The digest files nothing: hand the `ticket` entries, with their learning's evidence
and the note, to `sdlc:fleet-retro` or `sdlc:review-traces`, which file on approval.

## Rules

- The page shows only what the JSON holds; a missing value is "unknown", never a guess.
- The skill reads only the JSON; collecting stays with sdlc's `digest.py`.
- Answers are filed by `sdlc:fleet-retro` or `sdlc:review-traces`, never from this skill.
- An unverified page is reported as unverified.
