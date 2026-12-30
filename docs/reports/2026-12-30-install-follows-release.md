---
doc-type: report
---

# Which release does a plugin install?

I recommend offering a Git marketplace on a proposed `stable` branch. Advance it to the exact tagged commit only when publishing a release. Keep `main` as the default for cloud threads. This keeps both catalogs together and lets users refresh without choosing a new tag each time. The [maintainer's choice](https://github.com/kimgranlund/nonoun-work/issues/805) is still open.

[V] The [install instructions](../../README.md#install) register a local directory. The [Claude Code catalog](../../.claude-plugin/marketplace.json) and [Codex catalog](../../.agents/plugins/marketplace.json) point inside that directory for all seven plugins. A checkout of `main` can therefore supply unreleased files under a released version. The local control below reproduced this at base `3d961426e` with a miniature repository.

## What each host selects

| Host | Which ref can an entry select? | How does a user refresh? |
| --- | --- | --- |
| Claude Code | [V] A [relative entry](https://code.claude.com/docs/en/plugins/marketplace-reference#plugin-sources) follows the marketplace tree. A Git source such as `git-subdir` accepts a branch or tag in `ref`. A full `sha` takes precedence. The [marketplace itself](https://code.claude.com/docs/en/plugins/install#add-a-marketplace) accepts a branch or tag after `#`. | [V] Run `claude plugin marketplace update nonoun-work`, then `claude plugin update design@nonoun-work` for design. Repeat the second command for each installed plugin. [Third-party auto-update](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated) defaults to off. [Matching versions](https://code.claude.com/docs/en/plugins/loading#versions-and-updates) can keep cached files unchanged. |
| Codex | [V] A [local entry](https://developers.openai.com/plugins/build/plugins#marketplace-metadata) resolves from the marketplace root. Git sources including `git-subdir` support `ref` or `sha`. The [marketplace CLI](https://developers.openai.com/plugins/build/plugins#add-a-marketplace-from-the-cli) accepts `--ref`. Both levels accepted branch and tag names in the trials below. | [V] Run `codex plugin marketplace upgrade nonoun-work` for a Git registration. [Refresh can update installed files](https://developers.openai.com/plugins/build/plugins#enable-or-disable-a-plugin-for-a-repo). For a directory registration, the CLI rejected that command. Repeating `codex plugin add` with the plugin identifier refreshed the test installation. |

## Options for the maintainer

These costs are estimates based on the commands below.

1. **Register the marketplace at a release branch.** New users would run `claude plugin marketplace add kimgranlund/nonoun-work#stable` or `codex plugin marketplace add kimgranlund/nonoun-work --ref stable`. Existing directory users would switch registration once or keep a dedicated checkout on that branch and pull it themselves. A branch move alone cannot redirect their directory. The publisher must prevent intermediate commits on the branch and check its target at every release.
2. **Register at a fixed tag.** Substitute a release tag for `stable`. Users get a repeatable choice while the tag stays fixed. Each upgrade requires selecting another ref and refreshing installed plugins. [V] In a scratch trial both CLIs refused to add the same marketplace name again with a different ref. Codex required removing the old registration first. Claude Code reported a conflict with `extraKnownMarketplaces`. Plan for a registration change when switching tags.
3. **Select a ref per entry.** Generate both catalogs from one release selection using `git-subdir` with the repository URL, plugin path and `ref`. A branch saves users the repeated tag choice. A pinned tag requires publishing and fetching changed entries each release. Users need Git access even with a local catalog. The publisher also has to change the [relative-source packaging check](../../scripts/check-packaging.py) and guard against catalog changes on `main` exposing plugins absent from the release.

Keep the [release version check](../references/release.md) with every option. For existing users, test a cache containing unreleased files under the released version before promising a seamless switch. Include recovery steps in the release report if refreshing leaves those files behind.

## Disposable trials on 2026-12-30

[V] `claude --version` reported 2.1.358 and `codex --version` reported 0.172.0-alpha.2. Each case used empty home and configuration directories. Git's [insteadOf](https://git-scm.com/docs/git-config#Documentation/git-config.txt-urlltbasegtinsteadOf) mapped a test HTTPS URL to a local repository. No session loaded a plugin. The table records CLI installation results. For a relative entry in a local directory marketplace, [Claude Code loads files in place](https://code.claude.com/docs/en/plugins/loading). The checkout determines what runs after a new session or `/reload-plugins`.

[V] To repeat, put a plugin named `sample` in both catalogs of marketplace `probe`. Commit marker A with version `1.0.0` in both manifests. Point `stable` there. Commit marker B on `main` without changing the version. Register the source shown below. Run `claude plugin install sample@probe` and `codex plugin add sample@probe`. Read the marker in both plugin caches. Commit C with version `2.0.0`, advance `stable`, then run the refresh commands above with the test names. Read the markers again before any reinstall.

| Registration | Fresh install on both hosts | Claude Code after refresh | Codex after refresh |
| --- | --- | --- | --- |
| [V] Git marketplace at `stable`, relative entries | A | C | C |
| [V] Same trial with C still at `1.0.0` | A | A, reported latest despite C in the marketplace | C |
| [V] Local catalog with `git-subdir` entries at `stable` | A | C | A after rejected upgrade, C after repeating add |
| [V] Local checkout of `main`, relative entries | B | C | B after rejected upgrade, C after repeating add |

[V] I also registered the existing [v1.0.99 tag](https://github.com/kimgranlund/nonoun-work/tree/v1.0.99/plugins/code-projects) at each level separately. I used the tagged catalogs for marketplace registration and local test catalogs for `git-subdir` registration. Both hosts installed `code-projects` version `0.5.1` in both cases. I extracted `git archive v1.0.99 plugins/code-projects` and ran `diff -qr` against each cache. Codex matched exactly. Claude Code matched every archived file and added `.in_use`. Count that extra file explicitly in any future equality test.

[U] These trials did not test automatic updates, desktop or cloud sessions, migration of existing registrations, or all seven plugins across releases. [Criteria 3 and 4](https://github.com/kimgranlund/nonoun-work/issues/805) await the maintainer's choice and implementation.
