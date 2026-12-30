---
id: T-1550
issue: 1103
title: "sdlc: a setting that is newer than the installed plugin says that an update helps"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
Somebody whose installed plugin is older than the project's settings learns that at once, and a release that adds a setting says which version it needs.

## Intent
- Do: Let the message for an unknown setting name the installed version, the version that the project asks for, and the update. Let the release preparation notice that the settings hold a key which `plugin_min:` does not cover.
- Non-goals: Ignoring an unknown key: a misspelled one must still stop. A change of `.sdlc/config` in this ticket: `plugin_min:` is raised at the release.
- Done when: the criteria below hold.

## Context
On 2026-12-30 the root `AGENTS.md` got the key `gate_prompts:`, which no released version knows. The installed plugin then said `gate_prompts:` is no setting that this plugin version knows, and its warning before risky changes stopped for all paths. Nothing said that a newer version knows the key, and `plugin_min: 1.22.0` in `.sdlc/config` was not raised. The message is in `plugins/sdlc/scripts/roots.py`, and `plugin_min.py` compares the versions.

## Acceptance criteria
- [ ] 1. The message for an unknown key names the key, its line, the running version and what to do in both cases: correct the spelling, or update the plugin. When `plugin_min:` is higher than the running version it says that first. One case for each.
- [ ] 2. The warning hook passes the same message on, once per commit as today, and never blocks.
- [ ] 3. An unknown key still ends every command that reads the settings, as today. A case holds a misspelled `write_area:`.
- [ ] 4. `scripts/prepare-release.py` compares the keys in this repository's settings block with those the last released version knows. When a key is new and `plugin_min:` is lower than the version being released, it stops and names the key and the value to set. A case with a new key fails without the rule, and one without a new key passes.
- [ ] 5. The guide for a release names this step in one sentence.

## Constraints
- Files: `plugins/sdlc/scripts/roots.py`, `plugins/sdlc/scripts/plugin_min.py`, `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/hooks/warn-risky-change.sh`, `plugins/sdlc/scripts/hook-selftest.sh`, `scripts/prepare-release.py`, `docs/references/release.md`, `scripts/test_prepare_release.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1550: Read in full and tested in batch 5. A setting newer than the installed plugin says that an update helps. Commit e63e3fc68e667bf4522691093a9f6b332c428016 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
