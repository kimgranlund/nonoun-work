# Multi-target release handoff (conditional example)

Use this only when the project has tracked generated files, more than one build target, or a
separate installer. It adds no file or section to the handoff format: the target map sits in the
existing `## Context`, and each command is a pointer to the project's own release document, which
owns it. How to verify the shipped artifact is
`${CLAUDE_PLUGIN_ROOT}/skills/checking-rules/references/release-artifact.md`; this page links its
sections and does not restate them.

The failure it prevents: a handoff says "build passed", and the next maintainer changes the
source, installs a stale generated bundle, and cannot tell which manifest or archive to refresh.

## Multi-target handoff (synthetic `demo-tool`)

```
## Goal
Ship demo-tool 1.2.0: a CLI archive and a separately installed web bundle.

## Context
Release procedure: `docs/release.md` (owns every command below). Fixture to rehearse it:
`release-fixture.py` beside this page.

| Target | Source of truth | Generated outputs | Freshness check (before any build) | Package | Install entry and visible action |
| --- | --- | --- | --- | --- | --- |
| cli | `src/cli.py`, `VERSION`, `release.json` | none tracked; `build/cli/`, `dist/demo-cli-<v>.zip` | `python3 tool.py check-generated` | `python3 tool.py pack cli` | `demo_cli.py` in the unpacked archive; `--version` prints `demo-cli <v>` and its loaded path |
| web | `src/ui.src.js`, `src/index.html`, `VERSION`, `release.json` | tracked `web/ui.js` (`python3 tool.py gen`); `dist/demo-web-<v>.zip` | `python3 tool.py check-generated` | `python3 tool.py pack web` | `index.html` in the unpacked archive; loads `ui.js`, whose `DEMO_BUILD` is `<v>+<src hash>` |

Archive checks: `python3 tool.py verify <target> <zip>` (release-artifact sections 2.2 to 2.5).
Native or manual, still open: opening `index.html` in each browser it supports; the CLI on each OS it ships to.

## Constraints
Run the freshness check before `gen` or `pack`: a build that rewrites `web/ui.js` hides a stale
commit (release-artifact section 1). Install into an empty directory outside the tree.
```

## Single-target counterpart

A project with one target and no tracked generated files needs one pointer and no table:

```
## Context
Build, package and install: `README.md#release`.
```

## Fixture and walkthrough

[release-fixture.py](release-fixture.py) builds the synthetic project in an empty directory, with
two commits (1.1.0, then 1.2.0) and itself copied in as `tool.py`. Commit dates are fixed, so the
revision and the archive hashes below reproduce on any host with git and python3.

```
python3 ${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/references/release-fixture.py init "$WORK/demo-tool" && cd "$WORK/demo-tool"
```

| Case | Commands, in order | Expected and observed |
| --- | --- | --- |
| Clean, revision `f0ca276` | `check-generated`; `pack cli`; `pack web`; `git status --porcelain`; `verify cli dist/demo-cli-1.2.0.zip`; `verify web dist/demo-web-1.2.0.zip`; `install cli <zip> "$WORK/dest-cli"`; `install web <zip> "$WORK/dest-web"` | check ok; cli sha256 `ad9a80fb...2009`, web sha256 `d929a183...b0f6`; tree clean; both verify ok (2 files, manifest 1.2.0); cli prints `demo-cli 1.2.0 loaded from $DEST/demo_cli.py`; web loads `$DEST/ui.js` with `DEMO_BUILD 1.2.0+3d177b16` |
| Stale bundle | `git checkout HEAD~1 -- web/ui.js && git commit -qm "stale bundle"`; `check-generated` | exits 1: `web/ui.js is stale`. Delivery stops here. Skipping it shows why: `pack web`, `verify web` pass and the install loads `DEMO_BUILD 1.1.0+057f2a92`, the old bundle |
| Restore | `git reset --hard HEAD~1`; the clean sequence again | same hashes, both installs as in the clean case |
| Missing install entry | remove `index.html` from `release.json` web files, commit; `check-generated`; `pack web`; `verify web <zip>` | check ok, then verify exits 1: `manifest: entry index.html is not in the archive` (release-artifact 2.5); membership passes because the expected set comes from the same edited `release.json`. Reset, repack: verify ok |

`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/release-fixture-selftest.py archive` repeats the clean case, compares it with
the row above and rejects duplicate, missing, extra, stale and wrong-version archives. `browser` in place of `archive`
opens the installed `index.html` in a local offline Chromium and needs Playwright: no page error, and `window.DEMO_BUILD`
and `document.body.dataset.build` both `1.2.0+3d177b16`. `install web` only reads `ui.js` as text, so it passed on a
page whose script ran before `<body>` existed and threw; that page is the browser check's control.

The installs are simulated: an unpacked archive in a temp directory, run by the same python3. The page load is observed
only in the Chromium the browser check prints.
Per release-artifact section 5 and
`${CLAUDE_PLUGIN_ROOT}/skills/checks-that-bite/references/simulated-vs-native.md`, the native
claims (the page in any other browser, the CLI on another OS) stay unverified until run on that host.
