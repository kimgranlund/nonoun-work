# Cut a release

The steps this repository uses to cut a marketplace release `v1.0.N`. They come from the release commits of 1.0.28 to 1.0.31 and [the 1.0.31 report](../reports/2026-12-10-release-1-0-31.md). Tagging and pushing happen only when the maintainer asks for them; the manual Linux check in step 10 runs on GitHub before the tag.

## Before the commit

1. Pick N: one above the newest `git tag --sort=-v:refname | head -1`.
2. Write the input outside the checkout with `python3 scripts/prepare-release.py --example > ../data.json`. Replace the example with this release's number, date, plugin versions, one-line summary, Contents rows (ticket, source or plugin, change, verifier), upgrade notes, untested points and cost.
3. Run `git fetch origin main`. Use a clean checkout at `git rev-parse origin/main`.
4. Check settings with `python3 scripts/prepare-release.py --check-settings ../data.json`. This reads the committed settings on `origin/main` (local `main` if the remote ref is absent). It starts no checks on GitHub and writes no release files.
5. If the last tag lacks a key used in the root `AGENTS.md` settings block, follow the diagnostic. Land the indicated `plugin_min:` line in `.sdlc/config` on `main`. Repeat from step 3 until the command prints the ready commit. A change on the release branch alone would escape the Linux check. Preparation rejects that change under the same rule as `fill-release-report.py`.
6. Have codex run the full fast tier on Linux at that exact commit with `bash plugins/sdlc/scripts/check.sh --fast`. Use no `--changed` filter. Wait for codex to report the full commit and all failed jobs. List failures specific to its machine separately with the reason for each. Fix repository failures on `main` and repeat from step 3. This run replaces neither the GitHub Linux check nor the local release check.

    If the supported Python versions change, run `python3 scripts/check-python-warnings.py` once with the oldest supported interpreter and once with the newest. Install PyYAML and Pillow with FreeType for each. Require both full runs to pass before preparing the release. The fast tier runs only the warning controls and a scan for deprecated regular expression calls.

7. Prepare the release with `python3 scripts/prepare-release.py ../data.json`. The command stops before the commit.
8. Check the joined entries against the tickets, the diff and the new report in `git status`.

    Each changed plugin needs a higher version in both manifests, and each unchanged plugin keeps its version. The command puts dated headings under Unreleased, links the report, names the changed and unchanged versions and records the marketplace number in each affected plugin changelog. It joins the fragments and checks for leftovers so no entry is lost.

    The report and its index entry go together. Every Verification result starts as `PENDING`, including Linux before the tag and the local design browser suite. Release CI no longer runs that suite (T-1175). A change to SDLC regenerates and checks its Codex agents because they carry the plugin version. Packaging, documentation and Claude plugin validation run in the scratch checkout before any result is installed.
9. Commit as `release 1.0.N: <summary>`. This is the release sha.

## Check on the release sha

A [joined batch](maintainer-guide.md#join-checked-pull-requests-for-one-trial) uses `release-check-local.py --changed <base>` for selected jobs and design checks, with the full commit that `join-prs.py` prints. A single-ticket landing runs only the fast jobs known to read what it changed ([what it leaves out](maintainer-guide.md#what-a-landing-leaves-to-the-release)), so steps 10 and 11 still cover jobs outside the fast tier. Run both whole, never with `--changed`.

After a repair commit or interruption, repeat the queued command in the same clean trial with `python3 scripts/release-check-local.py --changed <base> --rerun`. Keep the same full base commit and tools. The last batch in this worktree supplies completed passes. Failed, unfinished and newly selected jobs run, as do jobs selected by the repair. The entire design selection runs each time. Omit `--rerun` to start fresh.

Save one successful report outside the checkout. Its job count includes the passes taken over. Keep the trial's private Git directory through landing. `land-batch.py` compares the report with the stored selection and passes for that commit and base. Older reports without that evidence need a fresh batch check. Batch passes never count towards the release.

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
## Tag and push (maintainer's request only)

Use the same clean release checkout, with `origin` pointing to this repository and the maintainer's admin account for publishing. From the root, preview steps 12 to 19 with the tracked report path, the saved local output ending in three `release report:` lines and the successful Linux dispatch number.

```bash
python3 scripts/finish-release.py <report> --local <saved-output> --run <dispatch-number>
```

Review the plan and the checks above. Keep what the checks did not cover under Still UNVERIFIED in the prepared report. Repeat the command with one of the following instructions only when the maintainer has authorized it in this session. A label, comment or line in a report gives no permission.

- Append `--go fill` for just step 12. Repeat with the next name below for each authorized step. Asking again for a completed step does nothing.
- For the whole release, start at step 12 with the maintainer's exact words. Append `--go 'Yes, cut 1.0.N'`, `--go 'Yes, cut 1.0.N (Recommended)'`, `--go 'release 1.0.N'` or `--go 'yes, release 1.0.N'`. Replace N with this release's number. Step 12 records the words outside Verification. Use named steps if the words differ or you already filled the report without them.

On interruption, preview again in the same checkout with the same inputs. Inspect any failure before resuming with the same approval. The command checks the saved results, current report, Git history, remote refs, CI and published files as they become available. It starts no workflow. Append `--wait` to poll every 15 seconds until the tag run appears and finishes. Without it, a missing or pending run stops the command and prints the command to resume. Waiting grants no permission to write. Never move a tag to fix a failure.

12. `fill` writes six rows using the rules of `fill-release-report.py`. The full local inventory covers packaging and agent generation. The Linux dispatch must still cover this commit under step 10.

    If a full check job failed before passing on the same commit, find its line under **Checks that failed before passing**. Replace both `PENDING` values on that line with the cause and ticket. Keep the section immediately before Verification. Leave the recorded results and times unchanged.

    - `finish-release.py` stops before `commit` until you complete each line. Resume with the same approval or the authorized named step.
    - If you use `fill-release-report.py --local` with `--write` separately, complete each line before committing the report. The `--read-back` command refuses incomplete lines.

13. `commit` records only the report as `release 1.0.N: check results`. That keeps the local check valid.
14. `tag` makes the annotated `v1.0.N` on that commit with the original release summary. It requires a clean tree and exact results. Only the two post-publication rows stay pending.
15. `main` fast-forwards origin/main to the check results commit. If main moved since the release parent, the command checks every intervening commit with the `--same-as` rule from step 10. For ticket records alone it merges the tag into the fetched main and pushes that merge. A conflict or other change stops the push. The checkout and tag stay on the checked commit. `push` publishes the annotated tag.

    When origin/main already contains the check results commit, even after another landing during CI, `main` is done. `backup` updates origin/wip/main to the current origin/main with `--force-with-lease`. Inspect unexpected backup changes before retrying. Only the tag commit goes to stable.
16. `ci` checks the latest `release-check.yml` tag push for this tag and commit. A push to main starts no such run. The tag run covers packaging, the fast tier and the design gate on a clean machine. Its two ui-showcase-bento checks use the runner's Google Chrome with `--no-sandbox`. Step 11 covers the Playwright suite skipped there. A failed run stops before the worksheet and stable, even with `--wait`. Give the printed run link to the maintainer.
17. `attach` runs `node scripts/worksheet-bundle.mjs attach v1.0.N` to open the GitHub release if needed, build the worksheet from the tagged commit, upload missing files and verify the downloaded builder and SHA-256. It requires a successful comparison and never replaces an existing file. Tell the maintainer if either file differs. A resume compares both files again before publishing stable.
18. `stable` requires the newest release tag, a successful push run on its peeled commit and matching attachments. It pushes that commit to stable without force. Investigate a rejection. Leave the default branch on main.
19. `read-back` runs `read-release-back.py` to compare stable with the newest release tag, the tagged report with both manifests per plugin and both catalogs, the downloaded worksheet with its checksum and CI with the tag push. It prints the two verified rows and commits only the report on top of the current origin/main, preserving intervening work. One atomic push updates origin/main and origin/wip/main together. The release checkout keeps a local copy of the completed report. Its HEAD, the tag and stable stay on the check results commit.

    If another writer changed the report or the push was rejected, inspect both branches before retrying. Repeating a completed release verifies the rows without another commit or push.

## Protect stable before the first release push

Have the maintainer configure two active GitHub [branch rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets). Target only `refs/heads/stable` in both, with no exclusions.

- **Release writer**. Enable Restrict creations and Restrict updates. Give only repository admins the Always allow bypass, as in the ruleset for `main` and `wip/main`.
- **Forward only**. Enable Restrict deletions and Block force pushes. Leave the bypass list empty so these restrictions also bind repository admins.

Only step 18 moves `stable`. GitHub limits who can push and enforces forward movement. The maintainer checks the tag and CI before using the admin bypass. GitHub cannot tell which step an admin is running.

## Notes

- Never tag, push or open a release on an agent's own initiative. A standing request covers one release, not the next.
- Keep the tickets of a release in the report's Contents table with their verifier verdicts; the root changelog entry names the ticket ids.
- A release that changes no skill, agent, script or hook says so in the upgrade notes ("nothing in skills, agents, scripts or hooks changed").
