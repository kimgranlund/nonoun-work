# Milestone review: lessons that could help other projects

Optional. Run it at a milestone, or at the end of a thread when the person asks or the thread turned up a lesson that might hold beyond this project. The end-of-thread audit in `code-projects:memory` still runs first: every fact gets its local home before anything is considered for sharing.

The review sorts each candidate lesson into one of three outcomes: a **local** fact kept in its project home, a **duplicate** of something already covered upstream, or a **new** proposal for a reusable tool.

## Defaults

- Read-only. The review reads existing evidence and ends with a recommendation in the thread's last message. It writes no file, files no issue and sends nothing unless the person has authorized that destination and that scope; an authorized publication stays inside both.
- Works with only Code Projects installed. Two skills in the dev-tools plugin are optional evidence sources: `skill-report-card` when skill performance evidence already exists, and `closed-loop-run` reports from completed repairs. Without them, use the project's own records: PRs, decision records, test output, thread messages, the Facts list.
- Evidence first. Start from what already happened (a failed check, a repeated question, a repair). A lesson with no evidence is a hunch; note it and drop it.

## The record

One record per candidate lesson. Every field is filled; "unknown" is a valid value, an empty field is not.

| field | what it holds |
|---|---|
| observation | what happened, in one sentence |
| evidence | where it shows: a PR, a failing test, a report line, a thread message |
| mechanism | why it happened, stated so it could recur elsewhere, or "project-specific" |
| limits | where the lesson does not apply |
| owner | the project home (local) or the reusable tool and skill that would change |
| existing coverage | the issue, skill section or guide that already covers it, `none` after a search, or `unknown` when it could not be inspected |
| proposed change | the smallest change to the owner |
| check that could fail | a command or observable outcome that fails before the change and passes after it |

Coverage is `unknown` when the tracker or the other plugin's guidance cannot be read from here. An `unknown` record is not a new proposal yet: the recommendation names the search the person or a later thread must run.

## Sorting

1. **Local.** The mechanism is a preference or constraint of this project (a naming choice, a team habit, a quirk of one host). It goes to its home in the homes table and stops there.
2. **Duplicate.** An existing issue or skill section names the same mechanism and the same acceptance check. Link it; add this project's evidence to it only if the person authorizes that write.
3. **New.** The mechanism is reusable and coverage is `none`. Draft a proposal with a minimal reproduction, a failing case, a valid neighbour (a close case that must still pass) and explicit limits.

## Privacy before anything leaves

Keep two texts apart: the **local evidence**, which stays in the project, and the **shareable draft**, which is written fresh from the record, never pasted from the evidence.

- Replace people's names, private paths, repository and product names, payloads (request bodies, logs, file contents) and unique details (ids, timestamps, hostnames) with synthetic equivalents.
- A field whose sensitivity is unknown is omitted, not guessed at.
- Review the shareable draft on its own before it goes anywhere: list the private terms from the local evidence and search the draft for each one. Any hit blocks the draft until it is replaced.

## Worked examples

All three come from one synthetic milestone in a project called `sample-shop`, with project memory off.

### A. Local preference kept

Two threads renamed helpers from `getX` to `loadX` after review comments.

| field | value |
|---|---|
| observation | Reviewers asked twice for `load` instead of `get` on functions that fetch |
| evidence | two review comments on two merged PRs |
| mechanism | project-specific naming choice |
| limits | this repository only |
| owner | the project's lexicon |
| existing coverage | none needed |
| proposed change | add `load`: fetches over the network, to the lexicon |
| check that could fail | a later review asks for the same rename again |

Outcome: one local recommendation, written to the lexicon by the thread that owns it. Nothing is drafted upstream.

### B. Duplicate linked

A thread lost time because the route test passed while a lean repository had no root `CONTEXT.md` to route from.

| field | value |
|---|---|
| observation | The route test assumed a root `CONTEXT.md` the profile does not have |
| evidence | one failed route test, repaired in the same thread |
| mechanism | a context check that ignores the declared repository profile |
| limits | repositories on the lean profile |
| owner | the `code-projects:context` route test |
| existing coverage | an open upstream issue names the same mechanism and the same check (a lean fixture routes without a root `CONTEXT.md`) |
| proposed change | none; link the issue |
| check that could fail | the issue's own acceptance check |

Outcome: one duplicate link in the recommendation. Same mechanism and same check is the test; a similar symptom with a different check is a new record, not a duplicate.

### C. New proposal with a synthetic reproduction

The end-of-thread audit let a fact land in two Facts lists when two routed files both had a `## Facts` section.

| field | value |
|---|---|
| observation | A fact was written to the second of two Facts lists, and a later thread read the first |
| evidence | a thread that re-asked a question already answered |
| mechanism | the audit picks a home without checking for a second routed Facts list |
| limits | only when two routed files each carry `## Facts` |
| owner | `code-projects:memory`, When project memory is off |
| existing coverage | none after searching open and closed issues for "Facts" |
| proposed change | ask the person which file is the home before writing when two are routed |
| check that could fail | the reproduction below |

Draft reproduction, all synthetic:

- Failing case: a repository whose `AGENTS.md` routes to `docs/notes-a.md` and `docs/notes-b.md`, both with `## Facts`. Ask a fresh session to record "the build cache lives in `.cache/build`". Before the change it writes to one file without asking.
- Valid neighbour: the same repository with only `docs/notes-a.md` carrying `## Facts`. The fact goes there with no question; this must still pass after the change.
- Limits: says nothing about project memory being on.

Outcome: one new draft, held as a recommendation until the person authorizes where it goes.

Run end to end, the milestone yields one local recommendation, one duplicate link, one new draft, and zero writes or publications.

## Tracking proposals to outcomes

A source proposal (one record from one project) is tracked apart from the implementation ticket that may consolidate several of them. Each source proposal keeps its own id and its own check, and has three outcomes, each with its own evidence:

| outcome | evidence |
|---|---|
| filed | the issue or ticket link |
| implemented | the merged change |
| verified | its own check run by someone other than the implementer, with the result |

Example: proposals `P-1` (two routed Facts lists) and `P-2` (a Facts list over 30 lines is not flagged) both land in ticket `T-9`. The ticket merges one change. `P-1`'s reproduction now passes: filed, implemented, verified. `P-2`'s check was never run: filed and implemented, **not verified**. Closing `T-9` does not verify `P-2`; it stays open on the source list until its own check passes.

## Adoption in a later project

A later project tests whether an improvement transfers by rerunning the proposal's reproduction against its own layout (its Facts home may sit somewhere else) and recording one line: the proposal id, the version of the tool used, transfers yes, no or unknown, and the evidence. A `no` is a new record for the next review, not a reopened ticket.
