---
name: stance-catalog
description: >-
  The eight Council postures (skeptic, builder, empiricist, theorist, operator, adversary,
  steward, economist) with each one's evidence standard and declared blind spot, the team
  diversity constraint stances.py enforces, and the phase-1 framing bias. Read by the conductor
  when sampling a team; never handed to a participant and never user-invoked. NOT the participant
  round contract (council-protocol) and NOT the sampler itself (stances.py).
species: facts
tier: paged
cadence: on-ratified-design-amendment
disable-model-invocation: true
user-invocable: true
---
# stance-catalog

Use as conductor only. Never give a participant this catalog or the team list.
Run Python 3 from this skill's folder in the full plugin. Keep its scripts, schemas and hooks together.

## Stance record

`../../scripts/schema/stance.json`: `id` (`S1..Sn`), `posture`, `evidence_standard`
(<=2 sentences), `priority_order` (a permutation of correctness, safety, simplicity, cost,
speed, reversibility), `risk_appetite` (`low|medium|high`), `default_move` and
`declared_blind_spot` (<=1 sentence each), `model` (`deep|fast`). Keep ids and tiers
out of returns. A stance sets a standard of proof, never a conclusion.

The sampler shuffles priorities and draws risk and blind spot from the posture's options.
`../../scripts/data/postures.json` supplies these and the exact evidence standard and
default move for skeptic, builder, empiricist, theorist, operator, adversary, steward
and economist. Never write per-run stance text.

## Sampling and re-checking

For a standalone draw set `OUT` to a new empty directory outside the project.

```sh
python3 ../../scripts/stances.py sample --n 3 --seed 7:solving --out "$OUT"
python3 ../../scripts/stances.py check "$OUT"
```

Require `valid: true` and the requested count. Check reads all `S*.json` files or a JSON
list (also wrapped in `{"stances": [...]}`). Repeat any custom `--diversity-min` on check.

## Two-round offline rehearsal

For a real run use the phase skill's loop. For a rehearsal play seats serially with
only their packets and `council-protocol`. Export `CLAUDE_PLUGIN_DATA` to a private temporary directory and
use a disposable project. Use `python3 ../../scripts/conductor.py` with these arguments:

1. Save a mock approved `../../scripts/schema/brief.json` object (omit the hash for freeze) and its exact
   `problem_statement` separately. Use `init --problem <text-file> --n 3 --seed 7 --config <file>`
   with JSON file `{"r_max":{"solving":1}}`. Append `--run <returned-run>` from now on.
   Run `brief-freeze --approved <brief-file>`, then `stances --phase solving`. This
   persists its own draw in `stances/solving`. Use keys from `phase2/participants.json` under the run (e.g. `P1`), never stance ids like `S1`.
2. For each simulated spawn, including Closing, append one JSON line to the run’s `spawns.log`, e.g. `{"phase":"solving","round":0,"agent":"P1"}`. Run `packet` then `ingest --return <json-file>`, both with
   `--recipient <id>`. After all pass (`ok: true`) run `relay` (require empty `failures`),
   `verdict`, then `route`. Add `--phase solving --round <r>` to every command here.
   Start at 0. On `advance` repeat at `next_round`. Stop on unexpected results.
3. On route `closing`, repeat only packet and ingest with round `closing` for Ledgers.
   Run `closing --repo-root <project>`. Read `report` and check each final thesis.
   Only `budget_exhausted` with unresolved high-severity objections produces a
   Minority Report. Check `findings.minority_report_present` and the objections there.

## Diversity constraint (FR-STG-2, stated once)

Postures pairwise distinct; top-2 `priority_order` pairwise distinct; the set's diversity score
(mean pairwise categorical distance over `{posture, risk_appetite, model, priority_order}`,
FR-STG-4) >= `CFG.diversity_min` (CFG-9, default 0.60); at least two model tiers present; exactly
one `adversary`. A sample that cannot satisfy this after `CFG.stance_attempts` (CFG-10, default
5) attempts fails loud, naming the failing constraint (FR-STG-5); `stances.py` never returns a
degraded set.

## Phase bias (FR-STG-3)

`--phase framing` weights `steward`, `skeptic`, `economist` (plus the always-guaranteed
`adversary`) at least 2x the remaining postures when filling a Team's non-adversary slots: framing
is about what is actually wanted and what is being smuggled in, so the postures most useful for
that question are sampled more often. `--phase solving` (default) draws the full spread evenly.
