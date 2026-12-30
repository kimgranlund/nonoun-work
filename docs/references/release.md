# Cut a release

The steps this repository uses to cut a marketplace release `v1.0.N`. They come from the release commits of 1.0.28 to 1.0.31 and [the 1.0.31 report](../reports/2026-12-10-release-1-0-31.md). Tagging and pushing happen only when the maintainer asks for them; everything before the tag is local and safe to prepare.

## Before the commit

1. Pick N: one above the newest `git tag --sort=-v:refname | head -1`.
2. Bump the version in both manifests of every plugin that changed: `plugins/<name>/.claude-plugin/plugin.json` and `plugins/<name>/.codex-plugin/plugin.json`. The two stay equal. A plugin with no change keeps its version.
3. Put the heading `## [1.0.N] - <date>` straight under `## [Unreleased]` in the root `CHANGELOG.md`, so entries written there fall into the release. Above its groups write a `Report:` link and one `Marketplace release:` line naming each changed plugin and version (and the unchanged ones). Do the same with the plugin's own version in the `CHANGELOG.md` of each changed plugin that has one; a `context` section ends with `Released in marketplace 1.0.N.`
4. Join the pending `changelog.d/` entries, naming every changelog that has some: `python3 plugins/sdlc/scripts/changelog.py join CHANGELOG.md=1.0.N plugins/<name>/CHANGELOG.md=<version>`. It prints each entry it joined and removes the files; read that list against the tickets of the release. Then `python3 plugins/sdlc/scripts/changelog.py check` must exit 0 with `0 pending entries`; it fails on a file left over from the release.
5. Copy the previous report in `docs/reports/` to `docs/reports/<date>-release-1-0-N.md`. Replace its header, the Contents table (ticket, source, change, verifier), the upgrade notes and the Still UNVERIFIED list. Set every row of the Verification table to `PENDING`, and keep a `design browser suite (local)` row in it (T-1175): earlier reports carry the browser result inside their `Release CI on the tag` row, which no longer includes it.
6. Add a line for the report to `docs/README.md`, above the previous release line.
7. When `sdlc` changed, run `python3 plugins/sdlc/scripts/codex_roles.py generate`, then `python3 plugins/sdlc/scripts/codex_roles.py generate --check`. The generated Codex agent files carry the plugin version, so a bump rewrites them.
8. Run `python3 scripts/check-packaging.py` and `python3 plugins/sdlc/scripts/docs_check.py`. Run `claude plugin validate .` when a manifest or skill frontmatter changed.
9. Commit as `release 1.0.N: <summary>`. This is the release sha.

## Check on the release sha

A landing runs only the fast jobs known to read what it changed ([what it leaves out](maintainer-guide.md#what-a-landing-leaves-to-the-release)), so steps 10 and 11 are the first run of everything else on this tree. Run both whole, never with `--changed`.

10. Run the full check and then the design gate, both whole, through the machine-wide queue: `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- python3 scripts/release-check-local.py --node <folder>`, where `<folder>` holds the `node` of the version in `release-check.yml`. The script (T-1352) refuses another Node, gives both checks a `python3` that writes `__pycache__` beside the scripts as Linux does, and names each CI step it does not run as `only in CI`. It stops at the first red check and ends each with a line `release check: ...` with the jobs, the time and the commit, which must be the release sha without `-dirty`; `check.sh` alone runs no design check. The full check writes `.sdlc/runtime/check-last.json`. Read it: `tier` is `full`, `sha` is the release sha, and every job has `rc` 0. A different sha or tier means the run does not count, and neither does a gate receipt from an earlier run: a release runs everything (T-1269). Both settings come from a red release CI after a green local run: Node 24 on the Mac (1.0.83, T-1275) and Apple's python3, which keeps `__pycache__` elsewhere (1.0.90).
11. Run the design browser suite locally on the release sha. Release CI does not run it (T-1175). Make a scratch Playwright project outside the checkout (`mkdir <scratch> && cd <scratch> && npm init -y && npm i playwright && npx playwright install chromium firefox webkit`). Start with a new results directory outside the checkout for each release.
    - **Every fifth release** (1.0.100, 1.0.105 and so on), and whenever there is no trusted previous run, repeat `bash scripts/check-design-browser.sh <scratch> --results <dir> --fresh --only pending --window <secs>`. This runs the whole inventory, even if earlier results are available.
    - Otherwise replace `--fresh` with `--reuse <previous-dir>` to carry forward individual passes from the last release. Keep the previous directory unchanged. Use the host's foreground limit for `<secs>`.
    - Repeat on exit 3. Fix any failure before tagging. Run `bash scripts/check-design-browser.sh <scratch> --results <dir> --summary` and require exit 0. Keep the summary with the counts and original commits. See the design plugin's [Checks](../../plugins/design/AGENTS.md#checks).
12. Fill the Verification table in the report: `PASS` for the packaging check, `Codex agent definitions verified` for the `--check` run, `<n> jobs ok, tier full, on <release sha>` for `check.sh`, `<n> checks, 0 failed` for the design gate, and `<n> checks, <ran> ran, <reused> reused, 0 failed, <s> s on <release sha>` for the design browser suite (local). Record in Still UNVERIFIED what no check covered.
13. Commit as `release 1.0.N: check results`. This commit touches only the report, so the check result still holds for it.

## Tag and push (maintainer's request only)

14. `git tag -a v1.0.N -m "release 1.0.N: <summary>"` on the check-results commit.
15. `git push origin main` and `git push origin v1.0.N`, then the backup `git push origin main:wip/main --force-with-lease`.
16. `gh run watch` the `release-check` run that the tag started (`.github/workflows/release-check.yml`: package check, the fast tier and the design gate `scripts/check-design.sh` on a clean machine; the two ui-showcase-bento checks run in the runner's own `/usr/bin/google-chrome` with `--no-sandbox`, and the Playwright checks are skips there; the design browser suite is not in CI, step 11 ran it locally). It runs on `v*` tags and manual dispatch only, never on a push to a branch. Report its result; a red run is a finding, not a reason to move the tag.
17. Attach the worksheet builder (T-1380): `node scripts/worksheet-bundle.mjs attach v1.0.N`. It makes `fill-worksheet.mjs` and its SHA-256 from the tagged commit and opens the GitHub release of the pushed tag when there is none. It uploads the two files, downloads them again and compares them with what it made. It must exit 0 and print `the downloaded copy matches <sum>`. A file already on the release is compared, never replaced, because a project may hold its sum, so a run that stopped halfway can be repeated. When the comparison fails, the release holds a file nobody should fetch: tell the maintainer. The selftest of the script runs this step with a stand-in for `gh`; `make <commit> <folder>` writes the two files without GitHub.

## Notes

- Never tag, push or open a release on an agent's own initiative. A standing request covers one release, not the next.
- Keep the tickets of a release in the report's Contents table with their verifier verdicts; the root changelog entry names the ticket ids.
- A release that changes no skill, agent, script or hook says so in the upgrade notes ("nothing in skills, agents, scripts or hooks changed").
