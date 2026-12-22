# Local-first verification

The one home of the sdlc posture on CI for review and verification (T-1177). The solo, builder, verifier, planner, factory and hybrid agents point here; a change to the posture is made here first.

Prove a criterion with the narrowest local command that can show it, on the machine that holds the change. CI is a release backstop, not a verifier: it costs paid minutes, runs the whole suite to answer one question, and its result arrives late and outside the role's evidence.

## Builders, solos and verifiers

- Run the check a criterion names, locally and scoped to the change, before any wider tier: one test file, one selftest, or the repo's changed-files tier (`check.sh --changed <base>` in the sdlc repository). The full suite belongs to the land gate and a release.
- A full check that ran green counts once (T-1269). The solo or builder runs it with `gate_lock.py run --receipt -- <cmd>`; the verifier and the merge step ask `gate_receipt.py covers -- <cmd>` and reuse a receipt for the same tree, command, folder and host, at most 24 hours old. It is evidence from the builder's side and not protected against a forged file, so the verifier still runs the narrow checks, every `(red)` check and its own controls. A release reads no receipt: `check.sh` runs everything.
- A reviewer may read a finished CI result in place of a local full run when the tree has no uncommitted change and it is for the exact head commit and green (`gh api repos/{owner}/{repo}/commits/<head sha>/check-runs`, every run completed). A result that is missing, still running or for another commit counts as none: run the check locally.
- Never push to trigger CI, dispatch a workflow (`gh workflow run`), rerun a job (`gh run rerun`), wait on a run (`gh run watch`), or push or move a tag to verify a step or ticket.
- A criterion that can only be proven by a CI run is a plan defect: report it as one in the role's own report form, naming the criterion and the CI run it needs, not as a pass or a fail.

## Planners

- Write each acceptance criterion as a local command a builder and a verifier can run on their own machine.
- A ticket about CI itself (a workflow, a job matrix, a release pipeline) is checked by reading the workflow file and with local workflow checks (a YAML parse, a linter such as `actionlint` when the repo has one, a script the workflow calls run locally), never by running the workflow.
- `steps.py lint` warns on a criterion command that runs CI (`gh workflow run`, `gh run rerun`, `gh run watch`, a tag push).

## Factory and hybrid sessions

- CI runs once per release, as its backstop. A lane lands on local checks and the land gate (or the receipt that covers it), not on a CI result.
- Ask the user before any extra CI run (a rerun, a dispatch, a retag), with its reason and its cost, and start none to verify a ticket.
