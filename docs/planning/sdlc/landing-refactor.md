---
status: accepted
owner: maintainer
---
# Landing refactor: smaller scripts, faster tests, one landing path

Plan of 2026-12-23. The rules that open, check and land a ticket stay as they are. This changes where they live, how long their tests take, and how many times a landing rule has to be written.

Contents: [Why](#why) · [What the replay shows](#what-the-replay-shows) · [Steps](#steps) · [Proof that nothing changed](#proof-that-nothing-changed) · [Order](#order) · [Out of scope](#out-of-scope)

## Why

- `lanes.py` has 9,950 lines; its tests start at line 4,873. It changed in 32 of the last 120 merges.
- One of its two test jobs took 2,538 s in the full check of 2026-12-23, which is as long as the whole check took.
- A landing ran its gate twice, about 7.5 min together, although often only the ticket's record files changed in between. T-1303 has since removed that repeat.
- `finish` and `finish --no-ticket` are two code paths, so a new landing rule is written twice or missing from one.

## What the replay shows

Twelve landed tickets that changed `lanes.py` (T-1254 to T-1288, lane merges only, merges of main left out), each changed line mapped to the part of the file it is in:

| Question | Answer |
|---|---|
| Tickets that also edited the shared test list or the usage text at the top | 11 of 12 |
| Pairs that would not meet if working code, tests and usage text were split by area | 24 of 66 |
| Pairs that would still meet in landing code | 21 of 66 |

So a split of the working code alone gains almost nothing, a split of all three lets about a third of such pairs run side by side, and the faster tests help every ticket. The other 42 pairs would still queue.

## Steps

1. T-1302: spread the `lanes.py` tests over more jobs of even length. No test changes.
2. T-1303: skip the second gate run when only the ticket's own records changed since the first (maintainer decision, 2026-12-23).
3. T-1304: move the tests out of `lanes.py` into one file per area, each with its own cases and planted faults.
4. T-1305: move the working code and its usage text into one module per area. `lanes.py` stays the command and keeps every name other scripts import.
5. T-1306: one landing path for `finish` with and without a ticket (maintainer decision, 2026-12-23).

## Proof that nothing changed

Steps 3 and 4 only move code. Each proves it with the version of the base commit beside it:

- every moved function has the same syntax tree, and none is missing or there twice;
- the list of test cases is the same, and so is the number of planted faults, each still seen red;
- the help text of the command is the same byte for byte;
- the full tests of `lanes.py` and of the scripts that import it pass, since the land gate leaves the large suites out.

## Order

One at a time, because all five change `lanes.py`. T-1299 to T-1301 change other files and may be built beside them. Steps 3 and 4 land while no other role is running, because roles run these scripts from the main checkout.

Moving the tests out makes `lanes.py` hold fewer test cases, which is one of the signs of T-1297. That landing therefore stops for a person's approval, as it should.

## Out of scope

- `fanout.py land`, `settle` and `roll`: shipped skills call them. `finish` keeps using them.
- The tests of `fanout.py` and `dispatch.py`: they are closures inside one function, so moving them is not a plain move.
- One record per ticket, and removing older modes and settings. The second needs a count of what is used first.
