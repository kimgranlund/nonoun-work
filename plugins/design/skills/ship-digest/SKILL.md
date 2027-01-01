---
name: ship-digest
description: Render a period of releases (a day or a week) as one page that opens with the newest release (checks, what to do, what is not tested yet) and the open learnings, then cost, CI and older releases, from the digest JSON sdlc's collector prints, with an answer form per open learning. NOT this session's state (sdlc report), the live task table (sdlc board) or a cross-repo waste retro (sdlc fleet-retro).
---

# Ship digest

One self-contained page for a period of releases. It answers first what a reader does next: is the newest release good,
what must I do, and which learnings wait for my answer. The trend, the last ten releases and the rest follow. Every
claim links to its evidence, and every link that leaves the page is one the input JSON carries.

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
`assets/feedback.css` and `assets/feedback.js` (the page and its answers), `assets/page.js` (opens an address),
`assets/sample.digest.json` (three real releases with four
made-up learnings in the record shape), `assets/one-release.digest.json` (one release, no learnings),
`scripts/schema-copy.mjs` (writes and checks sdlc's copy of the schema) and `scripts/check.mjs` (the skill's own
check; run it before and after any change to the scripts or assets). The build and the check validate with
`scripts/schema.mjs`, a generated copy (`scripts/generated.json` names its source).

## The input

sdlc owns the data; this skill never reads `.sdlc/`. From the repository whose releases you show:

```
python3 <sdlc plugin>/scripts/digest.py collect --since <YYYY-MM-DD> [--until <YYYY-MM-DD>] [--link LABEL=URL]... > digest.json
```

If the builder reports an unknown key, your `design` plugin may be older than the file, so use your plugin manager to update it to at least the version `digest.py collect` prints on stderr and rebuild.

Without sdlc, write the JSON yourself from the release tags and notes, in the shape of `assets/sample.digest.json`: a value you
cannot read is null and named in `unknown[]`. The page then lacks the costs, lane times and mined learnings.

The page shows every open learning in the JSON, whatever its date, but the collector gathers only those of its window.
The stderr count covers older open bullets marked `learning:` or `open learning:` (optionally after `note:`) in dated
NOTES.md sections. It gives the dates to include them. It skips ordinary follow-ups and does not search old releases,
CI or issues. The JSON stays within the requested dates.

`references/digest.schema.json` is the contract, and its one home. sdlc keeps a byte-for-byte copy for its
collector's selftest at `plugins/sdlc/scripts/fixtures/digest.schema.json` (its selftest validates the collector's output and the committed real day against it); edit the home, run `node scripts/schema-copy.mjs`, and the design
gate fails while the copy differs. In short: `period` (day or week, with its zone), `repo`, `releases[]` (tag, time,
report, plugins, tickets, CI run and jobs, local checks), `tickets[]` (title, plugin, issues, lane times, cost),
`learnings[]` (below), `links[]` and `unknown[]`. Null is a field the collector could not read, named in `unknown[]`;
the page prints "unknown" and never guesses, except a CI run in progress: its `conclusion` is null (`finished_at` may be
null or already set), the page says "still running" and leaves it out of the average. An empty list named there
was not read either: with
`releases[<tag>].tickets` or `tickets[<id>].issues` in `unknown[]` the page says tickets or issues are unknown where it
would count them and marks the totals partial; an empty list not named there is a known zero. The build refuses a
release that lists one ticket twice.

A learning is the `milestone-review` record with the fleet retro's marks: `n`, `at` (the time of the evidence),
`observation`, `evidence` (a pointer a reader can open or run), `mark` (`checked` or `unverified`), `mechanism` (or
`not diagnosed`), `kind` (`plugin`, `repo`, `host`, `process`), `status` (`open`, `mitigated`, `fixed`, `accepted`)
and `change` (or `none`), and optionally `next` (the next step, one sentence) and `public`: `false` when the evidence is a path git ignores
(`.sdlc/runtime/...`), which no reader of the repository can open; the page marks it "not public".

A release may also carry four keys from its report: `upgrade_notes`, `not_tested` and `known_limits` (lists of lines),
and `changes` (`{tickets, text, check}`, `check` being the Verifier or Checked by cell of its Contents row, or `this row of the report has too few or too many cells` when the row does not fit). All five new keys are
optional, so an older JSON still builds. A missing key or null reads "Not recorded for this release."; an empty list
says that the report lists none. The contract grows by addition only: never rename, remove or require a key.

## Build and publish

Use Node.js 22 or newer for the bundled scripts.

```
node <skill>/scripts/build.mjs <digest.json> <page.html>
```

It validates the JSON, then writes one HTML file with everything inlined (it loads nothing), or lists every problem
and writes nothing. Publish it as an Artifact or hand over the file. In the reply say the headline of the newest
release, how many learnings are open, and how many fields are unknown.

The page, top to bottom (decided in `docs/specs/ship-digest.md`):

1. The newest release. The headline names failed checks and any Contents or Verification rows it could not read,
   with ticket numbers when present. Only when there are none does it say what passed. Then the checks, what to do, what is
   not tested yet, known limits, what changed (with who checked it), and one line each for the two releases before.
2. Open learnings, newest first, each with its cause, next step, age, evidence and three answers. Ten are in view, the
   older ones open on a click. The button that copies the answers comes after the last one.
3. The trend. Every release is a column on one scale: cost per ticket, release CI from start to end, tickets by plugin.
   A release without a cost is a gap: it is named and left out of the average.
4. The last ten releases, one row each on one time axis in the period's zone. A row opens its release.
5. More, all closed: older releases, the other learnings by status, the flow from plugins to releases, other links and
   the fields the collector could not read.

Rules the build keeps:

- A link is a URL from the JSON, never one built from parts (a sha or a `#NNN` gets no link). An `evidence` or
  `change` that is not a URL shows as text.
- Each release and learning has an address of letters, digits and hyphens: `#release-1-0-64`, `#learning-<id>`. Opening
  it opens the closed part around it, shows the entry and moves the focus there. The `<id>` comes from the learning's
  evidence and text, never from its number, so it holds when the period changes. Two kinds have evidence that moves with
  the first day of the period, so their `<id>` leaves the place out: a line that later release reports repeat goes by its
  text, a CI job that takes over half of its runs by its name. Two learnings with the same words in one
  file share a name and the later one gets `-2`, so its `<id>` changes when the older one is outside the period.
- A local result is prose, so it counts as passed only when it says nothing else. One that also tells of a failure is a
  "mixed result", one that says neither is "as reported", and the headline counts neither
  as passed. Without a failure it gives each result by its word ("5 local checks passed, 1 more as reported").
- Every state in colour also reads as its word.
- On a phone the page never scrolls sideways; only the opened flow does, in its own box at a 640 px minimum. A long
  unbroken token (a path, a URL) breaks anywhere.
- A part with nothing to show says so in one line.

## The words

One word per state, on the page and in your reply. The JSON keeps its own values.

| Say | When | Not |
|---|---|---|
| not tested yet | nobody has tried it | unverified |
| no independent check | nobody but its author checked the change | unverified |
| independent check not recorded | a readable row does not say who checked the change | no independent check, passed |
| not confirmed | a learning's evidence was not opened (`mark: unverified`) | unverified |
| partly fixed | a workaround without a check (`status: mitigated`) | mitigated |
| no action needed | it works as intended (`status: accepted`) | accepted |
| cost not recorded | no cost is known for the ticket | $0, free |
| mixed result | a check's result tells of a pass and of a failure | passed, failed |
| as reported | a check's result says neither passed nor failed; its own words follow | passed, failed |
| not run | the report says that the check did not run | passed, failed |

"CI passed" says that the tests passed. Never write it as "it worked": that needs somebody who used the release.

## The form

Per open learning the reader picks **Ask for a ticket**, **No action needed** or **No answer yet**, which takes an
answer back, and may write a note. **Copy the answers** copies every answered learning and then says that nothing is
filed yet; without an answer it says that there is nothing to copy. A note without an answer stays on the page and is
not copied. **Clear** (two presses) empties the answers to the open learnings on this page.

Answers are kept in the reader's browser under the repository's name (`ship-digest:answers:<repo>`) and the learning's
`<id>`, so a page of another period finds them again. Each holds the learning's revision, a hash of its observation
(for a run or an issue without its counts), kind and status. An answer is held, not counted or copied, and offered
with **Recover it** and **Discard it** when:

- the learning's revision changed, or its text did while its evidence and time stayed;
- it was saved by a page from before this form (under `ship-digest:<repo>/<start>..<end>`), which is only read;
- another answer was recovered over it.

A held answer becomes active by itself only when a rebuild returns to the wording it was saved for. An answer whose
learning is settled or not on the page is listed in a closed line after the open learnings, with its words. A browser
that keeps nothing still copies, and the page says so.

The form styles, the copy with a clipboard fallback and the two-press Clear come from the design plugin's `shared/page-kit/`, generated between the `page-kit:begin` and `page-kit:end` lines
of `assets/feedback.css` and `assets/feedback.js` by `shared/page-kit/sync.mjs`; fix them there. The saved answers
and the payload are this skill's own.

## Reading the answers

```json
{ "skill": "ship-digest", "schema": 1, "page": "nonoun-work/2026-12-19..2026-12-19",
  "period": { "start": "2026-12-19", "end": "2026-12-19" },
  "entries": [ { "n": 1, "id": "1394uoj13my1hh", "revision": "11k7ne5", "decision": "ticket", "note": "time each engine" } ],
  "capturedAt": "2026-12-19T18:02:11.000Z" }
```

The JSON is the user's answer; treat its notes as their words. Check it against `references/feedback.schema.json`,
then restate it in one line (how many to ticket, how many need no action). A learning with no entry was not answered.
`id` names the learning on every page of the repository, `n` only on the page it was copied from. JSON copied from an
older page has no `id`, and `decision: null` there is a note only. The digest files nothing: hand
the `ticket` entries, with their learning's evidence and the note, to `sdlc:fleet-retro` or `sdlc:review-traces`, which file on approval.

## Rules

- The page shows only what the JSON holds; a missing value is named as missing, never guessed.
- The skill reads only the JSON; collecting stays with sdlc's `digest.py`.
- Answers are filed by `sdlc:fleet-retro` or `sdlc:review-traces`, never from this skill.
- Say when you did not look at the built page yourself.
