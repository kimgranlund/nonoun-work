# Cut a release

The steps this repository uses to cut a marketplace release `v1.0.N`. They come from the release commits of 1.0.28 to 1.0.31 and [the 1.0.31 report](../reports/2026-12-10-release-1-0-31.md). Tagging and pushing happen only when the maintainer asks for them; everything before the tag is local and safe to prepare.

## Before the commit

1. Pick N: one above the newest `git tag --sort=-v:refname | head -1`.
2. Bump the version in both manifests of every plugin that changed: `plugins/<name>/.claude-plugin/plugin.json` and `plugins/<name>/.codex-plugin/plugin.json`. The two stay equal. A plugin with no change keeps its version.
3. Write the root `CHANGELOG.md` section `## [1.0.N] - <date>` above the previous one: a `Report:` link, one `Marketplace release:` line naming each changed plugin and version (and the unchanged ones), then `### Added`, `### Changed` or `### Fixed` entries ending in the ticket id. Move entries out of `## [Unreleased]`.
4. When `context` changed, add the same entry to `plugins/context/CHANGELOG.md` under its own version heading, ending with `Released in marketplace 1.0.N.`
5. Copy the previous report in `docs/reports/` to `docs/reports/<date>-release-1-0-N.md`. Replace its header, the Contents table (ticket, source, change, verifier), the upgrade notes and the Still UNVERIFIED list. Set every row of the Verification table to `PENDING`.
6. Add a line for the report to `docs/README.md`, above the previous release line.
7. When `sdlc` changed, run `python3 plugins/sdlc/scripts/codex_roles.py generate`, then `python3 plugins/sdlc/scripts/codex_roles.py generate --check`. The generated Codex agent files carry the plugin version, so a bump rewrites them.
8. Run `python3 scripts/check-packaging.py` and `python3 plugins/sdlc/scripts/docs_check.py`. Run `claude plugin validate .` when a manifest or skill frontmatter changed.
9. Commit as `release 1.0.N: <summary>`. This is the release sha.

## Check on the release sha

10. Run the full check through the machine-wide queue: `python3 plugins/sdlc/scripts/gate_lock.py run --need compute_units=6 --nice -- bash plugins/sdlc/scripts/check.sh`. It writes `.sdlc/runtime/check-last.json`. Read it: `tier` is `full`, `sha` is the release sha, and every job has `rc` 0. A different sha or tier means the run does not count. Beside it, run the design gate whole: `bash scripts/check-design.sh`, which must end `0 failed` and exit 0 (`check.sh` runs no design check).
11. Fill the Verification table in the report: `PASS` for the packaging check, `Codex agent definitions verified` for the `--check` run, `<n> jobs ok, tier full, on <release sha>` for `check.sh`, and `<n> checks, 0 failed` for the design gate. Record in Still UNVERIFIED what no check covered.
12. Commit as `release 1.0.N: check results`. This commit touches only the report, so the check result still holds for it.

## Tag and push (maintainer's request only)

13. `git tag -a v1.0.N -m "release 1.0.N: <summary>"` on the check-results commit.
14. `git push origin main` and `git push origin v1.0.N`, then the backup `git push origin main:wip/main --force-with-lease`.
15. `gh run watch` the `release-check` run that the tag started (`.github/workflows/release-check.yml`: package check, the fast tier and the design gate `scripts/check-design.sh` on a clean machine; the two ui-showcase-bento checks run in the runner's own `/usr/bin/google-chrome` with `--no-sandbox`, and the Playwright checks are skips there; its `design-browser` job makes a scratch Playwright project under `$RUNNER_TEMP` and runs `scripts/check-design-browser.sh`: the explore-variants and fill-worksheet checks, the review-pattern render in Chromium, Firefox and WebKit, the ui-kit-inspector inspector-panel test and jig check, and the wireframe-review Playwright checks in its `WR_RUN` list; the ones in `WR_LEFT_OUT` print a reason). It runs on `v*` tags and manual dispatch only, never on a push to a branch. Report its result; a red run is a finding, not a reason to move the tag.

## Notes

- Never tag, push or open a release on an agent's own initiative. A standing request covers one release, not the next.
- Keep the tickets of a release in the report's Contents table with their verifier verdicts; the root changelog entry names the ticket ids.
- A release that changes no skill, agent, script or hook says so in the upgrade notes ("nothing in skills, agents, scripts or hooks changed").
