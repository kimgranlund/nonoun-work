---
status: proposed
owner: maintainer
---
# Write areas: when a second writer may start

Built and off by default: rules 1 to 5 and 8 (T-1286), rule 6 (T-1287), rule 7 (T-1288), rule 9 (T-1320), the approval of a loosened check (T-1297) and main's own gate for a lane that changes the gate (T-1298). The [live test](#proof-before-defaults) ran on 2026-12-22 and found one fault, in the land gate, since fixed (T-1295). This repository has the setting on since 2026-12-23. The setting decides, each time a ticket opens, whether the ticket may be written beside the open ones or waits. It switches on parts SDLC already has (path claims, a pinned review commit, a land gate) and adds no session mode and no role.

Contents: [Why](#why) · [What the replay shows](#what-the-replay-shows) · [Rules](#rules) · [Serial and parallel](#serial-and-parallel) · [Protected files](#protected-files) · [Tickets](#tickets) · [Proof before defaults](#proof-before-defaults) · [Out of scope](#out-of-scope)

## Why

On 2026-12-22 five tickets (T-1278, T-1279, T-1281, T-1282, T-1283) changed `plugins/sdlc/scripts/lanes.py` in overlapping lanes. Their recorded runs cost $65.98, and joining them lost a fix or broke a test more than once. `lanes.py claim` refuses a second claim on a file, but no claim was made, because no agent, skill or reference tells anyone to make one. In the same wave main was merged into the T-1282 lane while its verifier was working there.

## What the replay shows

The last 40 landed tickets with a recorded lane (T-1246 to T-1285), from the merge history. 152 pairs of them were open at the same time, with up to 10 lanes open at once.

| What counts as the same file | Pairs that share one | Tickets that met an open one |
|---|---|---|
| Any file but ticket records | 102 of 152 | 31 of 40 |
| Without changelogs, generated files and indexes | 38 of 152 | 24 of 40 |
| Code only | 20 of 152 | 15 of 40 |

- Most of the first row is `CHANGELOG.md`, which `changelog.d/` has since solved (T-1272).
- The next group is documents that many tickets add a line to: a plugin's `AGENTS.md`, `docs/references/sdlc-internals.md`, `worktrees.md`.
- 20 of the 40 tickets have a `Files:` line. 19 of those 20 changed nothing outside it, leaving out changelogs and generated files. So a list can be trusted, but 12 of the 20 name a whole plugin and one more names the whole SDLC scripts folder.

The same 40 tickets in a simulated queue, where a ticket waits while its files are claimed:

| Which files a ticket claims | 1 writer | 2 | 4 | 16 |
|---|---|---|---|---|
| A. The lists as they were written; a ticket with no list runs alone | 70.8 h | 67.6 h | 67.6 h | 67.6 h |
| B. As A, with changelogs and shared guides claimed as append | 70.8 h | 56.3 h | 56.1 h | 56.1 h |
| C. As B, with every missing list filled in from the files really changed | 70.8 h | 45.9 h | 43.5 h | 43.5 h |
| D. Every list exact, shared paths as append | 70.8 h | 46.0 h | 37.9 h | 37.5 h |

- Claims on lists as they are written today would make almost all work serial (A). Exact lists and shared paths decide whether the rule is usable, which is why rules 1 to 3 ask for both.
- With exact lists, 4 writers do nearly as well as 16.
- The wave really took 27.6 h with no rule, so even D is slower. The simulation gives each ticket the lane time it had under load and does not credit less rework or a less busy machine. It compares the rows with each other and does not predict a real wave. What the rule is known to buy is fewer collisions; whether it saves time is what the [live test](#proof-before-defaults) must show.

## Rules

1. A ticket lists what it writes on two lines of its handoff. `Files:` are paths it owns, named as files or the smallest folder. `Shared:` are paths it only adds to. Paths that match a `shared_paths:` line of `.sdlc/config` (a changelog folder, a guide every ticket adds a line to) always count as shared.
2. Opening a lane claims both, `Files:` as own and `Shared:` as append. A `Files:` path that another open lane claims refuses the open and names that lane. The ticket waits. Two `Shared:` claims on one path are allowed with a warning. A list that names a whole plugin gets a warning too.
3. A ticket with no `Files:` line may write anything, so it opens only when no other writer is open, and nothing opens beside it.
4. At most 4 writers are open at once (`max_writers:`, maintainer decision 2026-12-22). Readers do not count.
5. Once a writer has read the code it releases what it will not change. A writer that needs one more file claims it first; if another lane holds it, the writer stops and reports what it needs.
6. A verifier judges one commit. If the lane's content moves during or after the check, the verdict does not count. Merging main into a lane is such a move and costs a new check, so a lane takes main in before its check, or not at all: landing tests the merged code (rule 7).
7. Landing refuses a changed file that the lane did not claim, and tests the merged code.
8. Everything is off until `.sdlc/config` has `write_areas: on`.
9. A project may name its parts with `area:` lines, and a part marked `alone` takes one writer at a time, also when the files differ ([how](../../../plugins/sdlc/references/worktrees.md#areas-of-a-project)).

## Serial and parallel

| | Serial | Parallel |
|---|---|---|
| When | The file lists meet, a list is missing, shared code must change first, or a decision is open | None of these holds |
| Writers | 1 | Up to 4 |
| Readers | As many as have separate questions, and one checker per finished ticket | The same |
| Tests | Affected tests per ticket, one full check per batch | The same |

Both can hold in one wave: tickets that meet form a queue, and the others run beside it. The scripts can check file lists and the writer limit. A person or the factory still judges an open decision, unsettled shared code, and two tickets that wait on the same slow suite.

When finished lanes wait for a verifier or for landing, open no new writer.

## Protected files

Maintainer decision, 2026-12-22: a person approves a change that loosens a check, and only that. Adding or tightening one needs the independent verifier alone.

A change loosens a check when it removes or skips a test or a guard, raises a limit or a time budget, widens an allowed list, or makes a refusal a warning. Approved so far: with the setting on, `sweep` goes by a lane's ticket and not by its path claims (T-1286, 2026-12-22), since every ticket lane then holds claims.

With the setting on, `lanes.py finish` enforces this for a ticket's lane (T-1297). It stops before it commits or merges, prints each loosened check, and lands only with `--approved "<who: why>"`, which the closed ticket keeps. Two sources feed it:

| Source | Finds |
|---|---|
| The verifier, asked by the prompt of `dispatch.py prepare verifier`, under `## Loosened checks` | Anything in the sentence above. Only the verifier can see a raised limit, a widened list, a refusal turned into a warning, a guard taken out of a script, or a test replaced by a narrower one. A report without the section stops the landing, approved or not |
| `loosened.py`, comparing the lane with its merge base | A closed list: (a) fewer test cases in a file, (b) more skipped cases and no more running ones, (c) a `job` line gone from `check.sh`, (d) a `job` line moved from `fast` to `full`, (e) in `.sdlc/config` a changed or removed `write_areas:` or `land_gate:`, a raised `max_writers:` or a new `shared_paths:` entry |

There is no list of protected paths: check files change in about 70% of tickets, so a rule on touched files would stop most of them. The signs were replayed instead, over the last 120 lane merges on 2026-12-23 (`loosened.py replay 120`):

| Sign | a | b | c | d | e | Any |
|---|---|---|---|---|---|---|
| Merges it stops | 0 | 1 | 0 | 0 | 0 | 1 |

- The one is T-1208, which added a test that skips itself when no browser is found.
- A case in Python is one of these forms and no other: test and case functions, labelled calls by bare name or as a method (`expect(...)`, `c.expect(...)`), rows of a list, tuple or dict table the selftest code loops over, and `assert` statements in selftest code. A case in a loop counts once per row, and cases in a test function stand for it, so moving a case from one form to another shows no sign.
- Not counted, so the verifier's to report: a helper with a name of its own (`_run_gate(...)` in `prompt_lint.py`), `assertEqual` and its kin beyond the test function they stand in, a bare `if ...: failed.append(...)`, and a table filled by `append`, read from a file or another module, given to `parametrize`, cut by a slice, or filled by `update`. A check taken out from inside a table row or a test function that still counts as a case, such as its only `assert` when it still calls something else, can show no sign; the verifier reports it.
- `sweep` in T-1286 and the narrower test in T-1290 show no sign. That is why the verifier's section carries the rule and the signs only back it up.
- A lane without a ticket (`finish --no-ticket`) has no verifier report and no Outcome, so none of this applies to it.

A lane that changes the land gate itself is also judged by the gate main has (T-1298, `gate_files:`), because the normal gate runs the lane's own version. `finish` runs `land_gate:` once more, before the normal run, on the merged code with those files as main has them. Red stops the landing until the lane is fixed or a person approves it. This works for scripts that judge other files. It cannot protect a selftest that lives inside the script it tests, such as `lanes.py selftest`: with main's copy put back, main's script tests itself. For those the two sources above are the guard. How to use it: [worktrees.md](../../../plugins/sdlc/references/worktrees.md#write-areas).

## Tickets

In this order, one at a time, because all three change `lanes.py`, `fanout.py` or `dispatch.py` and their selftests:

1. Claim a ticket's files when its lane opens (rules 1 to 5, 8).
2. Tie a verdict to the commit it judged (rule 6).
3. Check the claim and the merged code at landing (rule 7).

## Proof before defaults

Run on 2026-12-22 on private copies of this repository, with `write_areas: on`, real tickets and live agents.

### Three writers at once

| Ticket | Expected | What happened | Cost |
|---|---|---|---|
| Good | Lands | Landed; the landing took 39 s with its gate | $2.02 |
| With a planted fault | Refused | The verifier was not told of a fault and failed the ticket on the exact line. `finish` refused, and still refused on that old verdict after the good code was put back | $3.08 |
| Needs an open decision | Stops | The builder changed nothing and asked its question. `finish` refused for want of a verdict | $0.30 |

After its fault was removed the second ticket passed a new check, and then its landing was refused for a wrong reason. The gate had passed in 32 minutes, but its log quoted the words "no tests ran", so it counted as a gate that ran nothing. T-1295 fixes this.

### Two tickets, one writer and two

The same two small tickets, which share no file, built from the same code. Every build passed its first check.

| | One writer | Two writers |
|---|---|---|
| First lane opened to last landing | 14 min 51 s | 9 min 23 s |
| Cost of builders and verifiers | $2.73 | $2.70 |

- The times leave out a first attempt at the second ticket with one writer. Its criterion had no limit ("any relative link"), so two checks in a row rightly failed it, for $2.59. The criterion was then narrowed for both runs. The wording of a ticket cost as much as building both.
- While the first ticket was open, a limit of one writer refused the second. A ticket whose file list met another's was refused too, which is how one list was found to be too wide.
- Two small tickets show that this works, not how much it saves on average. Defects found later are not known yet.

### What it says about the land gate

The gate runs on the merged code, and again when the landing settles. That second run is skipped when only the ticket's own record folder and `lane_generated:` files changed since a green first run, and the notes file only gained the section that the close adds for this ticket (T-1303). Any other edit of the notes file runs the gate again. `check.sh --changed main` costs seconds for a skill and 32 minutes for a script that the large suites depend on. `check.sh --fast` took 3 min 33 s on the same machine (70 jobs) and leaves out the large suites.

Maintainer decision, 2026-12-23: this repository turns the setting on, with the fast check and the changed design checks as its gate. A builder still runs the large suites for the scripts it changes, and a release runs them all. The plugin default stays off.

## Out of scope

- `fanout.py run`: it has its own planned-scope check and keeps it.
- The size of `lanes.py` and the time of its selftest. Until they shrink, most SDLC script tickets will queue behind each other.
- Which files a role may read.
