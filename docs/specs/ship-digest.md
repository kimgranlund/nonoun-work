---
status: built
owner: maintainer
---
# Ship digest: a page for what shipped and what we learned

A skill that turns a period of releases (a day or a week) into one long visual page: what shipped, when, at what cost, and what we learned, with every claim linked to its evidence. Built by T-1169 to T-1173 (2026-12-19): sdlc's `plugins/sdlc/scripts/digest.py` collects, design's `ship-digest` skill renders; the plan as proposed is in [the archive](../archive/ship-digest.md). The layout was chosen in a two-round `explore-variants` study on 2026-12-19, drawn from the real releases 1.0.59 to 1.0.63 (5 releases, 68 tickets, 5 green CI runs).

## Decisions

1. Layout: the round 2 "work first" order (version 1), sections top to bottom:
   1. Today in numbers: releases, tickets landed, CI runs green, agent cost (estimated), CI wall time, open learnings.
   2. The day on a clock: one time axis; per release a build bar, the tag, the CI bar; learnings as numbered pins at their time.
   3. Compared across releases: tickets by plugin (stacked bars, a hatched break past 12 tickets) and CI time by job.
   4. Where the work went: a flow diagram from plugins to releases, band width = tickets.
   5. Every release, newest first: plugins as chips, the top 3 changes, the rest opening in place, each ticket linked to its issue.
   6. What we learned: the learnings table (below), plus a grid of learnings by kind and state.
   7. Reports, runs and issues: one row per release with its report, CI run and issues.
2. Rule from the review: link the day's artifacts. Each release links its report and CI run, each ticket its issue, each learning its evidence pointer.
3. Learnings appear once, numbered; the clock pins and the grid reuse the numbers of the learnings shown as cards, and the grid counts every learning (see Learnings on a real day).
4. Every state reads without colour: a text mark (`checked`, `unverified`) and a status word beside any colour.
5. On a phone the two wide diagrams scroll sideways at a 640 px minimum instead of shrinking.

Not chosen: learnings right after the numbers (round 2 version 2), and the section order as a setting. Neither is planned.

The reviewer's round 1 notes, verbatim, all five kept in part:

| Layout | Note |
|---|---|
| Day on a clock | "this is probably the easiset to read. link any artifacts from the day or related as well." |
| Scoreboard | "I like the idea of a dashboard format with charts and graphs" |
| Release stream | "I like the list format here. It is very easy to read and scan top to bottom" |
| Flow diagram | "I love the diagram as one of many." |
| Learnings first | "love the learnings content" |
| Overall | "combine into a single longer, larger format" |

## Boundaries

| Neighbour | It answers | The digest answers |
|---|---|---|
| `/report` | This thread's state now (`report.py`, one session) | A period of releases across sessions |
| `/board` | The live task table | Finished, released work only |
| `fleet-retro` | Waste and stalls across repos, ranked by cost, filed as tickets | One repo's shipped work and its learnings, for reading |

Host (maintainer, 2026-12-19): the collector is an sdlc script, because the data is sdlc's (tickets, `runs.jsonl`, release reports, lanes); the page is a design skill, because it shares the page kit with `explore-variants` and `fill-worksheet`. The JSON below is the only seam: the design skill never reads `.sdlc/`.

## The JSON contract

`digest.py collect --since <date> [--until <date>]` prints one object. Every field names its source. A field the collector cannot read goes in `unknown` as a dotted path, as in `report.py`'s record; nothing is guessed.

| Field | Holds | Source |
|---|---|---|
| `schema`, `period` | `1`; `{kind: day or week, start, end, tz}` | arguments |
| `repo` | `{name, url}` | `git remote` |
| `releases[]` | `version`, `tag`, `tagged_at`, `commit`, `report_url`, `plugins[]` (name and version), `tickets[]` (ids) | `git for-each-ref refs/tags`, the release report's `Marketplace release:` line and Contents table |
| `releases[].ci` | `run_id`, `url`, `conclusion`, `started_at`, `finished_at` (both `conclusion` and `finished_at` null while the run is going), `jobs[]` (`name`, `seconds`, `conclusion`) | `gh run view --json` on the tag's run |
| `releases[].local_checks[]` | `name`, `result`, `seconds`, `sha` | the report's Verification table |
| `tickets[]` | `id`, `title`, `plugin`, `issues[]` (urls), `merge_sha`, `lane.opened_at`, `lane.landed_at` | the handoff's front matter and title; `lane.opened_at` is the time of the `T-<n>: record lane` commit, `lane.landed_at` and `merge_sha` the lane's merge commit |
| `tickets[].cost` | `usd`, `estimated` (bool), `runs` | `runs.jsonl` `cost_usd` and `cost_estimated`, summed per ticket |
| `learnings[]` | the record below | the sources below |
| `links[]` | `{label, url, kind}` for anything else of the period: a planning doc, a report, a published page the maintainer adds | release reports, `--link` arguments |
| `unknown[]` | dotted paths not read | collector |

Three gaps the study's hand-built data had, closed by the contract:

1. Plugin per ticket was a keyword guess. It comes from the ticket title's second segment (`feature: sdlc: ...`), then its first segment when that names a plugin, then the plugin whose `skills/` holds a skill the first segment names (T-1173), then the release Contents row's leading plugin, else `repo` (as built in T-1170).
2. The clock's build bar started at an invented time. It starts at the first `lane.opened_at` of the release's tickets.
3. Links were rebuilt from `#NNN` by a regular expression. The collector carries each URL.

## Learnings

The study's nine learnings were written by hand from a chat log, with time, kind and status chosen ad hoc. A digest needs a source and a rule for each.

### Where a learning comes from

The collector proposes candidates from records only; each candidate keeps its pointer.

| Source | Candidate |
|---|---|
| A verifier `fail` followed by a `pass` on the same ticket | what the first attempt missed (its `## For the next attempt`) |
| `report.py` health signals over threshold in the window (`rework`, `retries`, `stall`) | the signal, its value and threshold |
| Issues opened in the window that name a shipped ticket or release | a follow-up the release drew |
| A release report's `Still UNVERIFIED` lines | a claim that shipped unchecked |
| CI jobs: a failed or re-run job, or one job over half the run's time | a slow or flaky gate |
| `docs/work/NOTES.md` lines dated in the window | anything a session wrote down |

A lesson that exists only in a chat log is not a source: a session writes it to `NOTES.md` first, then it counts.

### The record

The `milestone-review` record from code-projects, with the fleet retro's marks, so the repository keeps one learning format:

| Field | Holds |
|---|---|
| `n` | its number on the page |
| `at` | the time of the evidence (commit, run, issue), not when it was written |
| `observation` | what happened, one sentence |
| `evidence` | a pointer a reader can open or run: `file:line`, a command, a run URL, an issue URL |
| `mark` | `checked` when the pointer was opened or run by the collector and shows the claim; else `unverified` |
| `mechanism` | why, or `not diagnosed` |
| `kind` | `plugin` (names a plugin file or rule), `repo` (repository tooling), `host`, or `process` (how the factory worked) |
| `status` | one of `open`, `mitigated` (a manual workaround, no check), `fixed` (a commit or ticket with a check that fails without it), `accepted` (working as intended) |
| `change` | the commit, ticket or rule that answered it, or `none` |
| `public` | optional; `false` when `evidence` is a path git ignores (`.sdlc/runtime/...`), so no reader can open it (T-1173) |

Rules:

1. A row with no evidence pointer is deleted, not repaired by guessing (the retro's G1 gate).
2. `fixed` names a commit or ticket; without one the status is `mitigated` or `open`.
3. A cost or count in a learning comes from a record (the retro's G3 gate); an estimate says so.
4. The digest files nothing. Its per-learning form records "Ticket it" or "Not needed" and a note as JSON; filing from it stays with `fleet-retro` and `review-traces`.

## The shared page kit

`fill-worksheet`'s `feedback.js` (97 lines) is adapted from `explore-variants`' (462 lines), and its SKILL.md says fixes are ported by hand. A third skill would make three copies. Plan:

1. One home, `plugins/design/shared/page-kit/`: the theme tokens (`--fb-*` and their fallbacks), the draft store keyed by page id and round, the revision hold and apply, the overall block, copy with the clipboard fallback, clear and preview.
2. Each skill keeps its own part: `explore-variants` the verdicts, aspects and Compare dialog; `fill-worksheet` its field widgets; the digest one form per learning: "Ticket it" or "Not needed" plus a note, copied as JSON (maintainer, 2026-12-19). Filing from that JSON stays with `fleet-retro` and `review-traces`.
3. A sync script writes generated copies into each skill's `assets/` with a generated-file header, so each skill still ships alone. A check in `check-design.sh` byte-compares each copy with the home and fails on drift, with a negative control.

Measured in T-1169 (2026-12-19): all 24 of the worksheet's CSS rules are common, but the JS shares no whole function, only the copy with clipboard fallback (5 lines) and the two-press Clear (2 lines). The draft store, revision hold, overall block and payload stay per skill, so `ship-digest` writes its own per-learning draft code and takes only the CSS and those two pieces from the kit.

## Learnings on a real day

The real 2026-12-19 run proposed 129 candidates where the hand-made page had 16; 83 were NOTES.md lines. The page groups them by status, then kind, shows the first 3 of each group as cards (with the form and a clock pin) and says how many it left out, listing those one line each in a closed list (T-1173). A learning whose evidence is a path git ignores carries `public: false` from the collector and reads "not public" on the page. The comparison with the hand-made page is [the 2026-12-19 report](../reports/2026-12-19-ship-digest-comparison.md).

## Open points

| Point | Default until decided |
|---|---|
| A week period: round 1 said the clock needs a day-by-day zoom; no week layout was tried | one axis with its dates, and a date beside each release's time (T-1196); a row per day stays untried |
| A day with one small release, or with no learnings | sections with nothing to show collapse to one line naming where the collector looked; unconfirmed |
| Cost figures | shown with "estimated" while `cost_estimated` is true |

## Tickets

Built. Filed 2026-12-19 as T-1169 to T-1173, built in three waves (one release each): T-1169 and T-1170; then T-1171 and T-1172; then T-1173, the end-to-end run of 2026-12-19 compared with the hand-made page. Schema home (maintainer, 2026-12-19): the JSON Schema lives in the `ship-digest` skill as the page's input contract; sdlc's selftest uses a generated copy checked byte for byte, and validates the collector's output and the committed real fixture against it (T-1173).

The original proposal, kept for reference:

1. design, L2: measure the common part of the two feedback modules, move it to `shared/page-kit/`, generate the copies, add the drift check with a negative control.
2. sdlc, L2: `digest.py collect` prints the contract above for a window, with a selftest on a fixture repo and `unknown` for every unread field.
3. sdlc, L2: the learning candidates from the six sources, with the record and its rules, in the same script.
4. design, L2: a `ship-digest` skill that renders the version 1 page from the JSON with the page kit and the per-learning form, and a check (no script errors, no sideways overflow at 390 px, every link present in the JSON).
