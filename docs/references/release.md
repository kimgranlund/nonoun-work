# Cut a release

The steps this repository uses to cut a marketplace release `v1.0.N`. They come from the release commits of 1.0.28 to 1.0.31 and [the 1.0.31 report](../reports/2026-12-10-release-1-0-31.md). Tagging and pushing happen only when the maintainer asks for them; the manual Linux check in step 10 runs on GitHub before the tag.

## Before the commit

1. Pick N: one above the newest `git tag --sort=-v:refname | head -1`.
2. Prepare steps 2 through 8 in a clean checkout. Write the input outside the checkout with `python3 scripts/prepare-release.py --example > ../data.json`. Replace the example with this release's number, date, plugin versions, one-line summary, Contents rows (ticket, source or plugin, change, verifier), upgrade notes, untested points and cost. Run `python3 scripts/prepare-release.py ../data.json`. The command stops before the commit. Check the joined entries against the tickets, the diff and the new report in `git status`.

    The command compares the plugins with the last release tag. Each changed plugin needs a higher version in both manifests, and each unchanged plugin keeps its version. The command puts dated headings under Unreleased, links the report, names the changed and unchanged versions and records the marketplace number in each affected plugin changelog. It joins the fragments and checks for leftovers so no entry is lost.

    The report and its index entry go together. Every Verification result starts as `PENDING`, including Linux before the tag and the local design browser suite. Release CI no longer runs that suite (T-1175). A change to SDLC regenerates and checks its Codex agents because they carry the plugin version. Packaging, documentation and Claude plugin validation run in the scratch checkout before any result is installed.
9. Commit as `release 1.0.N: <summary>`. This is the release sha.

## Check on the release sha

A landing runs only the fast jobs known to read what it changed ([what it leaves out](maintainer-guide.md#what-a-landing-leaves-to-the-release)), so steps 10 and 11 are the first run of everything else on this tree. Run both whole, never with `--changed`.

10. After the last merge, start the Linux check on GitHub alongside the local check. Start no other heavy work on the local machine until the release check finishes. Wait for both checks before tagging.

    **Linux before the tag.** Fetch with `git fetch origin main`. Confirm that `git rev-parse origin/main` is the last merged commit intended for release. Run `gh workflow run release-check.yml --ref main` once per release. Start the local check immediately. Find the dispatch with `gh run list --workflow release-check.yml --branch main --event workflow_dispatch --json databaseId,headSha,status,conclusion,url`. Match the full `headSha`, watch that run with `gh run watch <id> --exit-status` and require success. A missing or cancelled run gives no proof.

    Before tagging, check `git merge-base --is-ancestor <headSha> HEAD`, then inspect `git diff --name-status <headSha> HEAD` and `git diff <headSha> HEAD`. A green run still counts only for that ancestor with no changes except version bumps, changelogs, generated agent files, reports (including their index entries) and ticket records. Check the content even in manifests. For any other change, wait for the updated code on main and repeat the Linux check there.

    A red run stops the release until the fault is repaired and Linux passes again. If the same test fails and passes on the same commit, record it as flaky in the Verification row with the test name, both run links and outcomes, and the repair ticket. A green retry alone does not clear the failure.

    **Local.** Run the full check and then the design gate, both whole, through the machine-wide queue: `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --node <folder>`, where `<folder>` holds the `node` of the version in `release-check.yml`. The script (T-1352) refuses another Node, gives both checks a `python3` that writes `__pycache__` beside the scripts as Linux does, and names each CI step it does not run as `only in CI`. It stops at the first red check and ends each with a line `release check: ...` with the jobs, the time and the commit, which must be the release sha without `-dirty`; `check.sh` alone runs no design check. The full check writes `.sdlc/runtime/check-last.json`. Read it: `tier` is `full`, `sha` is the release sha, and every job has `rc` 0. A different sha or tier means the run does not count, and neither does a gate receipt from an earlier run: a release runs everything (T-1269). Both settings come from a red release CI after a green local run: Node 24 on the Mac (1.0.83, T-1275) and Apple's python3, which keeps `__pycache__` elsewhere (1.0.90).

    **After a repair.** Commit the repair and keep the full run record. With the Playwright project and results directories from step 11, run `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --node <folder> --resume <scratch> --results <new-dir> --reuse <previous-dir>`. Use `--fresh` in place of `--reuse <previous-dir>` every fifth release or without a trusted previous run. This replaces the separate local rerun, design gate and step 11. It runs `check.sh --rerun` for failed and affected jobs, requires a full record covering every job on the current commit and tree, then runs the whole design gate, browser suite and browser summary. Keep the summary and the final three lines for step 12. Stop on failure. If the full record is missing or cannot prove coverage, start again with the whole local check.

11. Run the design browser suite locally on the release sha. Release CI does not run it (T-1175). Make a scratch Playwright project outside the checkout (`mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit`). Start with a new results directory outside the checkout for each release.
    - **Every fifth release** (1.0.100, 1.0.105 and so on), and whenever there is no trusted previous run, repeat `bash scripts/check-design-browser.sh <scratch> --results <dir> --fresh --only pending --window <secs>`. This runs the whole inventory, even if earlier results are available.
    - Otherwise replace `--fresh` with `--reuse <previous-dir>` to carry forward individual passes from the last release. Keep the previous directory unchanged. Use the host's foreground limit for `<secs>`.
    - Repeat on exit 3. Fix any failure before tagging. Run `bash scripts/check-design-browser.sh <scratch> --results <dir> --summary` and require exit 0. Keep the summary with the counts and original commits. See the design plugin's [Checks](../../plugins/design/AGENTS.md#checks).
12. For the saved output of step 10's `--resume` command, preview the six local and Linux rows with `python3 scripts/fill-release-report.py <report> --local <saved-output> --run <dispatch-number>` from the clean release checkout. Keep the logs outside it. The successful full inventory covers packaging and agent generation. Check the diff and repeat with `--write` to fill only pending rows. The script makes no commit. For separate checks fill the Verification table in the report by hand: `PASS` for the packaging check, `Codex agent definitions verified` for the `--check` run, `<n> jobs ok, tier full, on <release sha>` for `check.sh`, `<n> checks, 0 failed` for the design gate, and `<n> checks, <ran> ran, <reused> reused, 0 failed, <s> s on <release sha>` for the design browser suite (local). Record in Still UNVERIFIED what no check covered.

    Add this row when copying an older report. Replace `PENDING` with the verdict, the checked commit in backticks and the run link. Keep the separate result for CI on the tag.

    | Check | Result |
    |---|---|
    | Linux before the tag | PENDING |

13. Commit as `release 1.0.N: check results`. This commit touches only the report, so the check result still holds for it.

## Tag and push (maintainer's request only)

14. `git tag -a v1.0.N -m "release 1.0.N: <summary>"` on the check-results commit.
15. `git push origin main` and `git push origin v1.0.N`, then the backup `git push origin main:wip/main --force-with-lease`.
16. Check the `release-check` run that the tag started (`.github/workflows/release-check.yml`: package check, the fast tier and the design gate `scripts/check-design.sh` on a clean machine; the two ui-showcase-bento checks run in the runner's own `/usr/bin/google-chrome` with `--no-sandbox`, and the Playwright checks are skips there; the design browser suite is not in CI, step 11 ran it locally). It runs on `v*` tags and manual dispatch only, never on a push to a branch. Report its result; a red run is a finding, not a reason to move the tag.
17. Attach the worksheet builder (T-1380): `node scripts/worksheet-bundle.mjs attach v1.0.N`. It makes `fill-worksheet.mjs` and its SHA-256 from the tagged commit and opens the GitHub release of the pushed tag when there is none. It uploads the two files, downloads them again and compares them with what it made. It must exit 0 and print `the downloaded copy matches <sum>`. A file already on the release is compared, never replaced, because a project may hold its sum, so a run that stopped halfway can be repeated. When the comparison fails, the release holds a file nobody should fetch: tell the maintainer. The selftest of the script runs this step with a stand-in for `gh`; `make <commit> <folder>` writes the two files without GitHub.
18. Run `python3 scripts/read-release-back.py v1.0.N` after the two attachments are present and CI has finished. It only reads GitHub. It compares the report at the tag with both manifests per plugin and both catalogs, checks the downloaded worksheet against its attached checksum and selects the tag push on the same commit. On success save its output outside the checkout. Preview both rows with `python3 scripts/fill-release-report.py <report> --read-back <saved-output>` and repeat with `--write` after review. It exits nonzero on a mismatch, a missing run, a run still in progress or a failed run. Retry later for a pending run. Investigate failures without moving the tag.

## Notes

- Never tag, push or open a release on an agent's own initiative. A standing request covers one release, not the next.
- Keep the tickets of a release in the report's Contents table with their verifier verdicts; the root changelog entry names the ticket ids.
- A release that changes no skill, agent, script or hook says so in the upgrade notes ("nothing in skills, agents, scripts or hooks changed").
