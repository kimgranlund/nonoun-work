# Cut a release

The steps this repository uses to cut a marketplace release `v1.0.N`. They come from the release commits of 1.0.28 to 1.0.31 and [the 1.0.31 report](../reports/2026-12-10-release-1-0-31.md). Tagging and pushing happen only when the maintainer asks for them; the manual Linux check in step 10 runs on GitHub before the tag.

## Before the commit

1. Pick N: one above the newest `git tag --sort=-v:refname | head -1`.
2. Write the input outside the checkout with `python3 scripts/prepare-release.py --example > ../data.json`. Replace the example with this release's number, date, plugin versions, one-line summary, Contents rows (ticket, source or plugin, change, verifier), upgrade notes, untested points and cost.
3. Run `git fetch origin main`. Use a clean checkout at `git rev-parse origin/main`.
4. Check settings with `python3 scripts/prepare-release.py --check-settings ../data.json`. This reads the committed settings on `origin/main` (local `main` if the remote ref is absent). It starts no checks on GitHub and writes no release files.
5. If the last tag lacks a key used in the root `AGENTS.md` settings block, follow the diagnostic. Land the indicated `plugin_min:` line in `.sdlc/config` on `main`. Repeat from step 3 until the command prints the ready commit. A change on the release branch alone would escape the Linux check. Preparation rejects that change under the same rule as `fill-release-report.py`.
6. Have codex run the full fast tier on Linux at that exact commit with `bash plugins/sdlc/scripts/check.sh --fast`. Use no `--changed` filter. Wait for codex to report the full commit and all failed jobs. List failures specific to its machine separately with the reason for each. Fix repository failures on `main` and repeat from step 3. This run replaces neither the GitHub Linux check nor the local release check.
7. Prepare the release with `python3 scripts/prepare-release.py ../data.json`. The command stops before the commit.
8. Check the joined entries against the tickets, the diff and the new report in `git status`.

    Each changed plugin needs a higher version in both manifests, and each unchanged plugin keeps its version. The command puts dated headings under Unreleased, links the report, names the changed and unchanged versions and records the marketplace number in each affected plugin changelog. It joins the fragments and checks for leftovers so no entry is lost.

    The report and its index entry go together. Every Verification result starts as `PENDING`, including Linux before the tag and the local design browser suite. Release CI no longer runs that suite (T-1175). A change to SDLC regenerates and checks its Codex agents because they carry the plugin version. Packaging, documentation and Claude plugin validation run in the scratch checkout before any result is installed.
9. Commit as `release 1.0.N: <summary>`. This is the release sha.

## Check on the release sha

A [joined batch](maintainer-guide.md#join-checked-pull-requests-for-one-trial) uses `release-check-local.py --changed <base>` for selected jobs and design checks, with the full commit that `join-prs.py` prints. A single-ticket landing runs only the fast jobs known to read what it changed ([what it leaves out](maintainer-guide.md#what-a-landing-leaves-to-the-release)), so steps 10 and 11 still cover jobs outside the fast tier. Run both whole, never with `--changed`.

10. After the codex run, start the Linux check on GitHub alongside the local check. Start no other heavy work on the local machine until the release check finishes. Wait for both checks before tagging.

    **Linux before the tag.** Fetch with `git fetch origin main`. Run `python3 scripts/prepare-release.py --same-as <commit>` with the full commit codex reported. It prints that commit and the fetched `origin/main`. On refusal, repeat from step 3 in a clean checkout. If only ticket handoffs, the roadmap or notes changed, keep the codex result. If the tip moved, replay the release commit on the printed tip in a clean checkout, review the diff again and use the new release SHA. If the replay conflicts, restart from step 3.

    Run `gh workflow run release-check.yml --ref main` once per release. Start the local check immediately. Find the dispatch with `gh run list --workflow release-check.yml --branch main --event workflow_dispatch --json databaseId,headSha,status,conclusion,url`. Match the full `headSha` to the printed `origin/main` commit, watch that run with `gh run watch <id> --exit-status` and require success. A missing or cancelled run gives no proof.

    Before tagging, check `git merge-base --is-ancestor <headSha> HEAD`, then inspect `git diff --name-status <headSha> HEAD` and `git diff <headSha> HEAD`. A green run still counts only for that ancestor with no changes except version bumps, changelogs, generated agent files, reports (including their index entries) and ticket records. Check the content even in manifests. For any other change, land the updated code on main and repeat from step 3.

    A red run stops the release until the fault is repaired and Linux passes again. If the same test fails and passes on the same commit, record it as flaky in the Verification row with the test name, both run links and outcomes, and the repair ticket. A green retry alone does not clear the failure.

    **Local.** Set up the Playwright project and results folders in step 11 first. Use the folder holding the Node version in `release-check.yml`. Keep the saved output outside the checkout and use a separate file for each attempt.

    To run the picture tests with each chosen Python in order and list the Python and Pillow versions in Verification, export `PICTURE_PYTHONS` before the first run with full executable paths separated as in `PATH` (for example, `export PICTURE_PYTHONS="$HOME/pictures-a/bin/python:$HOME/pictures-b/bin/python"`), each with Pillow 10.1 or newer and FreeType. A missing or unsuitable interpreter fails the check. With the variable unset, the job uses `python3` and may report `not run`. A resume can reuse a passing job without repeating its versions. Start a new full run with `--project` to change interpreters or capture those versions again.

    - First run `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --node <folder> --project <scratch> --results <new-dir> --reuse <previous-dir> > <saved-output>`.
    - After a repair, commit it and keep the full run record. Run `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --node <folder> --resume <scratch> --results <results-dir> --reuse <previous-dir> > <saved-output>`. Use the same results folder for matching inputs and a new one after a repair commit, changed inputs or an interrupted browser suite.

    The local check reports all three parts even after a failure. After a repair commit, `--resume` runs design and browsers again but uses `check.sh --rerun` for failed and affected jobs if the full record, Node and `PICTURE_PYTHONS` still match. On unchanged inputs it keeps completed passes through an interrupt and verifies a passing browser suite by summary alone. Both commands require a clean tracked tree, the CI Node version and a Python that writes `__pycache__` beside the scripts. Both verify that `.sdlc/runtime/check-last.json` covers every job with exit 0 at tier `full` for the release SHA and tree. A gate receipt cannot replace that record. If it is missing or cannot prove coverage, start again with the first command. The browser suite runs three checks at once: 1,165 s for 59 checks on a Mac with 20 cores, against 1,657 s with two (T-1459). Keep the output, including the steps marked `only in CI`, and require all three parts to pass before tagging.

11. For either local command, make a scratch Playwright project outside the checkout (`mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit`). Run the release command from the checkout. Start each release with a new results folder outside it. Release CI does not run the browser suite (T-1175).
    - **Every fifth release** (1.0.100, 1.0.105 and so on), and whenever there is no trusted previous run, replace `--reuse <previous-dir>` with `--fresh` to run the whole inventory.
    - Otherwise keep the previous results directory unchanged for reuse. Keep the final browser summary with the counts and original commits. See the design plugin's [Checks](../../plugins/design/AGENTS.md#checks).
12. On success, use the saved output ending with the three `release report:` lines. Preview the six local and Linux rows with `python3 scripts/fill-release-report.py <report> --local <saved-output> --run <dispatch-number>` from the clean release checkout. The verified full inventory covers packaging and agent generation. Review the diff and repeat with `--write` to fill pending rows. The script makes no commit. Record in Still UNVERIFIED what no check covered.

13. Commit as `release 1.0.N: check results`. This commit touches only the report, so the check result still holds for it.

## Tag and push (maintainer's request only)

14. `git tag -a v1.0.N -m "release 1.0.N: <summary>"` on the check-results commit.
15. `git push origin main` and `git push origin v1.0.N`, then the backup `git push origin main:wip/main --force-with-lease`.
16. Check the `release-check` run that the tag started (`.github/workflows/release-check.yml`: package check, the fast tier and the design gate `scripts/check-design.sh` on a clean machine; the two ui-showcase-bento checks run in the runner's own `/usr/bin/google-chrome` with `--no-sandbox`, and the Playwright checks are skips there; the design browser suite is not in CI, step 11 ran it locally). It runs on `v*` tags and manual dispatch only, never on a push to a branch. Report its result; a red run is a finding, not a reason to move the tag.
17. Attach the worksheet builder (T-1380): `node scripts/worksheet-bundle.mjs attach v1.0.N`. It makes `fill-worksheet.mjs` and its SHA-256 from the tagged commit and opens the GitHub release of the pushed tag when there is none. It uploads the two files, downloads them again and compares them with what it made. It must exit 0 and print `the downloaded copy matches <sum>`. A file already on the release is compared, never replaced, because a project may hold its sum, so a run that stopped halfway can be repeated. When the comparison fails, the release holds a file nobody should fetch: tell the maintainer. The selftest of the script runs this step with a stand-in for `gh`; `make <commit> <folder>` writes the two files without GitHub.
18. Advance `stable` only after the tag push run in step 16 succeeds and step 17 passes. Confirm the tag is still the newest release and its commit matches the green run. With the maintainer's repository admin account, substitute the release number and run `git push origin 'refs/tags/v1.0.N^{commit}:refs/heads/stable'`. This publishes the peeled tag commit. Git refuses a non-fast-forward update. Stop on rejection and investigate the history. Never force the push. Leave the default branch on `main`.
19. Run `python3 scripts/read-release-back.py v1.0.N` after the two attachments are present and CI has finished. It only reads GitHub. It compares `stable` with the highest numbered `v1.0.N` tag even when checking an older report. A mismatch reports both commits. A repository without `stable` gets a note on standard error. After rollout, investigate that note before declaring success. It compares the report at the tag with both manifests per plugin and both catalogs, checks the downloaded worksheet against its attached checksum and selects the tag push on the same commit. On success save its output outside the checkout. Preview both rows with `python3 scripts/fill-release-report.py <report> --read-back <saved-output>` and repeat with `--write` after review. It exits nonzero on a mismatch, a missing run, a run still in progress or a failed run. Retry later for a pending run. Investigate failures without moving the tag.

## Protect stable before the first release push

Have the maintainer configure two active GitHub [branch rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets). Target only `refs/heads/stable` in both, with no exclusions.

- **Release writer**. Enable Restrict creations and Restrict updates. Give only repository admins the Always allow bypass, as in the ruleset for `main` and `wip/main`.
- **Forward only**. Enable Restrict deletions and Block force pushes. Leave the bypass list empty so these restrictions also bind repository admins.

Only step 18 moves `stable`. GitHub limits who can push and enforces forward movement. The maintainer checks the tag and CI before using the admin bypass. GitHub cannot tell which step an admin is running.

## Notes

- Never tag, push or open a release on an agent's own initiative. A standing request covers one release, not the next.
- Keep the tickets of a release in the report's Contents table with their verifier verdicts; the root changelog entry names the ticket ids.
- A release that changes no skill, agent, script or hook says so in the upgrade notes ("nothing in skills, agents, scripts or hooks changed").
