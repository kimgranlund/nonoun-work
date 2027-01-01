---
name: council-convene
description: >-
  Convenes a full blind-relay council on a Problem end to end: frames a Brief with one
  stance-diverse team, gets the principal's approval, then solves it with a FRESH team through
  debate rounds to a computed consensus or a Minority Report. Use when the user asks to convene a
  council, run a debate, get several independent takes, red-team a decision, or stress-test a
  design from a raw Problem all the way to a Report. NOT for framing only (council-frame), for
  solving an already-approved Brief (council-solve), or for auditing a finished run
  (council-review).
species: procedure
tier: routed
cadence: on-ratified-design-amendment
disable-model-invocation: true
user-invocable: true
argument-hint: "{problem}"
---
# council-convene

Use the installed RSI plugin with Python 3. From each skill's own folder, replace angle
brackets with quoted absolute paths or the indicated values. Keep private run data outside
the project. The conductor sequences two teams and never writes Brief or Report prose.

## Pick the entry point

For a new Problem start `council-frame` at Step 0. Only for an existing run, use its exact
`run` path from `init`:

```
python3 ../../scripts/conductor.py resume --run <run-dir>
```

Stop and report `terminal`. Otherwise follow the returned phase and action in the named
procedure below. A frozen Brief belongs to Solving even if Team 2 has yet to be composed.
Never select an unrelated run by recency.

## Framing and handoff

Follow `council-frame` through Brief review. Show the resolved Brief and get the principal's
explicit approval (AskUserQuestion on Claude Code, direct question and wait otherwise).
Silence, automatic approval and answers to individual questions do not authorize freezing.

Continue only after `brief-freeze` reports the hash and archive path. Keep the same run and
pass `<run-dir>/brief/approved.json` to `council-solve`. Leave Team 1's archive alone.

## Solving

Follow the existing-run path in `council-solve`, including `stances` for `compose_team`.
The new roster starts after Team 1's last id. Never reuse its contexts or skip a round.
After Closing return the Report path, final Verdict status and Minority Report presence
exactly as specified there, including any dissent.
