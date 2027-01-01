# Growth

Load this before changing a question set's stage or role, adding contrast, tuning a band or margin, or when an anti-pattern is suspected. It ends with a walkthrough from "should we ask a model this?" through Stage 1. Field names are in [model.md](model.md).

## Stages

Each stage has an entry criterion, the artifacts it allows, and a promotion gate. Never skip a stage; a role never rises without a passed gate.

| Stage | Entry criterion | Allowed artifacts | Promotion gate |
|---|---|---|---|
| 0 One question | A bounded decision exists, and deterministic rules and observed data do not already answer it | One question set with one question, role `checker`; options scoped to the domain; 10 to 20 seed cases including ambiguous ones; answers run by hand and logged, never acted on | Stage 0 answers look useful on inspection |
| 1 Measure | Stage 0 answers look useful | An `evaluation-system` suite from `make_eval_cases.py`: `basis` on every case, invariance cases, balanced both-direction cases for propositions; bands or margins tuned on `dev`; `model` pinned; contrast added as KOS `excludes` | A per-question gate passes on a `--split all` run, and owner-tier holdout alone clears its threshold (see [Which split decides a gate](#which-split-decides-a-gate)) |
| 2 Suggest | That question's gate passes as above, with owner-tier holdout clearing it at the band used for preselection | That question alone moves to role `suggester`, in its own question set, with its gate in `gate_ids` | Evidence that it beats or complements existing judges on hard cases |
| 3 Vote | That evidence exists, as a passed gate on owner-tier hard cases | That question alone moves to role `voter` | None: this is the top of the ladder |

Many questions never reach Stage 3, and that is the expected outcome, not a failure: in the evidence base the model judged hard cases no better than the agents it would have joined.

## Roles

| Role | Its output may | Promotion requires |
|---|---|---|
| `checker` | Raise a flag for a human second look; it never changes data | Default |
| `suggester` | Preselect an answer in a review UI; it never approves | A passed per-question gate on owner-tier cases, at the band used for preselection |
| `voter` | Count as one vote among judges in a merge or tie-break | A passed gate showing it beats or adds information to the existing judges on hard cases |

- **Per question.** A role belongs to a question set, so promote one question by moving it into its own set. `validate_questions.py` requires a qualifying gate for every question a decision reads (`ungated-role`), rivals included; a set above `checker` whose decisions read nothing fails too.
- **Autonomy is not granted here.** Acting without a person (`auto` in `classify-and-resolve`'s autonomy matrix) is granted by that matrix, on top of a role.
- **Untrusted state caps the role.** A decision driven by state that may be adversarial never goes past `suggester` for an irreversible action.
- **Demote without a gate.** When a gate fails, goes `stale` after a model change, or a review finds harm, drop the role to `checker` in the same change.

## Gates

Gates live in `evaluation-system`'s `gates.yaml`. A question set names them in `gate_ids`, records what they showed in `role_evidence`, and never computes a metric.

```yaml
gates:
  - {id: support-team-suggest, suite_id: support-team-cases, suite_version: 3, question_id: team,
     metric: pass_rate, slice: team, basis: [owner], threshold: 0.93, min_n: 200, min_coverage: 0.4,
     pinned_target_version: example-model-2026-11-01, action: preselect the team in the triage UI,
     owner: support-ops, status: passed}
```

`min_coverage` makes the gate read the band: a question right 93% of the time on the 40% of messages above `act` passes; one that only gets there by abstaining on almost everything does not.

### Which split decides a gate

Calibration needs dev answers. A holdout-only gate with `min_coverage` cannot pass. Run holdout first so `validate_suite.py --runs` sees the calibrated run last. These commands need the version 3 suite and gate registry above. Set `EVAL` to the absolute path of the `evaluation-system` folder and `TARGET` to your pinned adapter command at the preselection band (`--abstain-below act` for the fixture).

```bash
python3 "$EVAL"/scripts/run_suite.py evals/support-team.suite.yaml --gates evals/gates.yaml --split holdout --target "$TARGET" --target-version example-model-2026-11-01 --out eval-runs/v3-holdout
python3 "$EVAL"/scripts/run_suite.py evals/support-team.suite.yaml --gates evals/gates.yaml --split all --target "$TARGET" --target-version example-model-2026-11-01 --out eval-runs/v3
```

- The `all` run gives the gate its calibration, from the dev cases, and its status is the one to record.
- The holdout run decides whether to trust that status: its gate shows `failed` for the missing calibration, so read `value`, `n` and `coverage` from its `run.json` and require `value` at the threshold and `n` at `min_n` too. These cases were never tuned on.
- `preselection.ref` in `role_evidence` names the holdout run, which is what `split: holdout` says.

A passed gate that names the question is a reference, not yet a qualification. It qualifies a role when it is pinned to the set's `model`, reads owner-tier cases only (`basis: [owner]`), and has the role's entry in `role_evidence`, keyed by gate id:

```yaml
role: suggester
gate_ids: [support-team-suggest]
role_evidence:
  support-team-suggest:
    preselection: {ref: eval-runs/v3-holdout/run.json, split: holdout, act: 0.85}   # the decision's act band
```

A vote needs a different proof, a comparison with the judges it would join:

```yaml
role: voter
gate_ids: [support-team-vote]
role_evidence:
  support-team-vote:
    comparison: {ref: eval-runs/hard-v1/comparison.md, cases: hard, basis: [owner],
                 judges: [agent-majority], result: improves}
```

| Recorded | `suggester` | `voter` |
|---|---|---|
| A passed gate with `basis: [convention]` | incompatible | incompatible |
| An owner-only gate with no `role_evidence` | unverified | unverified |
| That gate with the `preselection` entry above, decision at `act: 0.85` | qualified | unverified: preselecting well says nothing about hard cases |
| The same entry after the band moved to 0.7 | incompatible: re-measure at the new band | unverified |
| An owner-only gate with the `comparison` entry above | unverified | qualified |
| That comparison with `result: neither` | unverified | incompatible |

Both words block the promotion. `incompatible` means the evidence says no; `unverified` means nobody recorded it. A gate's free-text `action` is never read as proof. Field rules are in [model.md](model.md).

## Model changes

A new model version is a new target. Re-ask every seed, re-run every gate on the new version, and re-pin `model` and each gate's `pinned_target_version` in one change. Until then the gates are `stale` and the role falls back to `checker`.

## Anti-patterns

| Anti-pattern | How it shows | Fix |
|---|---|---|
| Decomposing a joint label into independent questions and trusting the combination | A decision with several inputs and no `assemble` (`missing-assemble`); joint accuracy far below each part's | Name an `assemble` validator that enforces the label grammar; score the joint label separately |
| Thresholding raw proposition values | A threshold decision on a proposition (`threshold-on-proposition`) | Compare against a rival with a margin |
| Generated contrast text | Option descriptions with "not X" lines nobody wrote by hand | Delete them; author `excludes` in KOS after an observed confusion |
| Full-vocabulary option sets | Options no item in the domain ever uses; picks that make no sense | Select the concepts the domain uses (`--concepts`), or use `retrieve-then-choose` |
| Conventions passed as notes | Instructions that say "by convention, X means Y" | Turn the convention into a deterministic rule upstream; ask the model only what remains |
| Using the model as a tie-breaker without evidence | Role `voter` with no gate on hard cases | Keep it at `checker` or `suggester` until a hard-case gate passes |
| Judgment benchmarks built from rule-derived gold | `convention` cases read by a judgment gate | Set the gate's `basis` without `convention`; report owner-tier apart |
| Promoting a whole model instead of one question | A set with several questions moved to `suggester` at once | Promote each question in its own set, behind its own gate |

## Disagreement routing

When the model disagrees with a deterministic rule, send the disagreement to a rule-repair queue first and the item queue second. In the evidence base, 23 such conflicts all traced to one misfiring rule.

## Walkthrough: from a question to Stage 1

A support team routes customer messages to teams. Keyword rules already route messages that name an invoice number; the rest go to a shared inbox.

**Should we ask a model this?** The decision is bounded: one team out of three, or none. Rules cover the invoice-number messages, and no observed data (such as the product area of a linked error) exists for the rest. The decision qualifies for Stage 0.

**Stage 0.** Work in a fresh writable copy of this skill, from its root. Replay the supplied examples as a rehearsal only. For your own messages copy both templates, pin the adapter version and use your own target. The fixture looks up state ids, so reusing an id with new text can replay an unrelated answer.

```bash
python3 scripts/validate_questions.py templates/question-set.yaml
# Without context-system expect one peer-absent warning. Check phrasing by eye.
```

For each seed send the adapter one JSON object on stdin with `question_id` from `question` and the seed's `state`. Log the answer for review. The 13 example answers are already recorded. With no evaluator, stop here at checker.

**Stage 1, measure.** Set `EVAL` to the absolute path of the installed `evaluation-system` folder. The example uses the default split (about 30% holdout per answer, rounded down). For a disposable exercise on every seed, use `--holdout-percent 0` with no explicit holdout seeds. Keep real holdout cases out of tuning.

```bash
python3 scripts/make_eval_cases.py templates/question-set.yaml --seeds templates/seed-cases.yaml --out support-team.suite.yaml
python3 "$EVAL"/scripts/validate_suite.py support-team.suite.yaml
python3 "$EVAL"/scripts/run_suite.py support-team.suite.yaml \
  --target "python3 adapters/fixture.py --recordings fixtures/recorded-answers.yaml --question-set templates/question-set.yaml" \
  --target-version example-model-2026-11-01 --out eval-runs/v1
```

Read `eval-runs/v1/report.md` even on exit 0. Twelve dev seeds with two permutations each give 36 rows. Of 33 answered, 29 pass (coverage 0.92). Group failures by `variant_of` in the suite. Check each seed against its evidence independently before blaming the classifier.

Before correcting a key, copy each original case's `split` from the generated suite to its seed by id. Otherwise changing `expected` can move holdout cases into dev. Correct the seed with its basis and evidence, bump the question set version (copied into the suite) and regenerate. Verify the same ids remain in each split, including variants. Rerun the unchanged target on the original split to a fresh folder.

Here the key holds. All three orders miss `t13` (locked for payment), but only the reversed order misses `t02`.

**Move the options to KOS.** The shipped vocabulary already includes the repair below. Compile it against the original run:

```bash
python3 scripts/compile_questions.py fixtures/support.vocabulary.yaml --template templates/question-set.yaml \
  --shape single-choice --allow-none --run eval-runs/v1/run.json --out compiled.yaml
# Only the order-sensitive confusion remains.
# WARNING unaddressed-confusion support-team options.billing:
#   the last evaluation run confused 'billing' and 'none', ...
```

Record the order effect and watch it across runs. Contrast does not fix it.

**Author the contrast.** For the repeated confusion, the team added this entry by hand with the run as evidence:

```diff
   - id: account-access
     prefLabel: account access
     definition: The team that handles failed sign-ins to a customer account.
+    excludes:
+      - neighbor: billing
+        statement: A sign-in blocked by an unpaid invoice belongs to billing; account access covers credentials, resets and lockouts.
     scheme: support
-    evidence: [questions/triage.md:11]
+    evidence: [questions/triage.md:11, "eval run support-team-cases v1: t13, a locked-for-payment message, picked account-access in all three option orders"]
```

If installed, use `context-system` to validate the vocabulary. Otherwise check the definition and neighbor by eye. The compiler copies the entry verbatim:

```diff
     account-access:
       concept_id: account-access
       definition: The team that handles failed sign-ins to a customer account.
+      excludes:
+      - neighbor: billing
+        statement: A sign-in blocked by an unpaid invoice belongs to billing; account access covers credentials,
+          resets and lockouts.
```

`fixtures/support.vocabulary.yaml` is the vocabulary after this change.

**Re-run and compare.** With a live adapter, bump the compiled set version and ask again. Replay cannot measure changed wording. Compare both sets on the same frozen suite, model and split. This sample is too small for promotion. Tune bands on dev only.
