---
name: council-review
description: >-
  Running a council is /council-convene (user-invoked), not this skill. Audits a FINISHED council
  run: unlinked concessions, unverified claims, premature consensus, role-play flags, a missing
  Minority Report. Use to review, audit, or grade a run, or ask why it converged. NOT for running
  a council (council-convene/-frame/-solve) and NOT for editing a committed Report (read-only).
species: procedure
tier: routed
cadence: on-ratified-design-amendment
disable-model-invocation: false
user-invocable: true
---
# council-review

Audit only a finished run. Do not start a council, change run data, regenerate files
on disk or edit the Report. Use Python 3 from this installed skill's directory with
the plugin's scripts and hooks present. Substitute quoted absolute paths:

- `<run-dir>` is the private `run` directory returned by `init`, containing `run.json`.
  Check that its `status` is `DONE` or `ABORTED`. Without a finished run and its
  solving records, report the missing evidence and stop.
- `<report-file>` is the project copy at `docs/council/<run-id>.md` under the
  repository root used at Closing. Use `closing.report`, never the private `report.md`.
  Confirm the path and run id first. A missing project copy also fails the comparison.

```
python3 ../../scripts/ledger.py audit --run <run-dir> --report <report-file>
```

The command reassembles the Report in memory and compares the file as text. Present
the JSON findings table, including empty fields. Never add participant identity,
stance or tier beyond the Report's own metadata.

- `report_matches_run_directory` is false for missing or different text. Verify the
  paths before reporting a stale Report. Other fields describe the reconstruction,
  so a hand edit can fail this check alone.
- `unlinked_concessions` and `untested_survivals` identify Ledger entries without a
  valid link to a change or test. Include the participant id and reason.
- `unverified_load_bearing_in_solution` checks only claims labeled consensus in the
  reconstructed Solution. An empty list does not certify every claim or assumption.
- `premature_consensus_rounds` lists premature Solving rounds. `role_play_flags`
  lists participants flagged across the Solving Verdict history.
- `minority_report_warranted` means `budget_exhausted` with open high objections.
  If true, `minority_report_present` must also be true. A missing section in the
  project copy can instead appear as a text mismatch.

Exit 0 means the machine checks passed. Exit 1 with JSON means findings. If assembly
is refused or no JSON arrives, report the diagnostic verbatim and mark the audit
incomplete. Never turn a failed command into a clean result.
