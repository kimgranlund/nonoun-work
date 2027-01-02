# Git versions for SDLC

Use **Git 2.32 or later**. Check with `git --version`. The comparison with a base in
`docs_check.py` and the tests need Git to ignore the user's global settings.
Git 2.31 understands `rev-parse --path-format=absolute` but ignores the override
for those settings. `onboard.py check` and `lanes.py open` stop before any claim
or project change on an older Git.

Use **Git 2.38 or later** for the following lane checks and their selftests.

- On earlier versions, `lanes.py status` shows `?` for whether a lane merges cleanly.
- With `write_areas: on`, `lanes.py finish` must repeat a two-parent merge made by
  hand in the finish tree to check the changes. If Git cannot repeat the merge,
  finish stops and leaves the target branch in place. Upgrade Git and retry.

## Features added after Git 2.31

The paths below are relative to `scripts/`. When adding a use, update its row
and run `python3 scripts/lanes.py selftest --case git_versions` from the plugin root.

| Git feature | Since | Scripts | Behavior on older Git |
| --- | --- | --- | --- |
| `GIT_CONFIG_GLOBAL` | 2.32 | `docs_check.py`, `changelog.py`, `gate_lock.py`, `lanes_tests/__init__.py`, `migrate-worktrees.sh`, `release-fixture-selftest.py`, `settings_check.py`, `tickets_tests/batch.py`, `tickets_tests/installation.py`, `tickets_tests/private_notes.py` | Git can read the user's settings. |
| `GIT_CONFIG_SYSTEM` | 2.32 | `changelog.py` | Git can read system settings in the fixture. |
| `worktree list -z` | 2.36 | None | SDLC uses line-based porcelain output. |
| `merge-tree --write-tree` | 2.38 | `lane_view.py`, `lane_landing.py` | Status reports unknown. Finish stops when it needs the merge. |
| `merge-tree --name-only` | 2.38 | `lane_landing.py` | No substitute for the list of conflicts. |
| `merge-tree -z` | 2.38 | `lane_landing.py` | The parser needs NUL-separated paths. |
| `merge-tree --no-messages` | 2.38 | `lane_landing.py` | The parser needs paths without merge messages. |
| `worktree add --orphan` | 2.42 | `hook-selftest.sh` | Only input to a hook refusal test. Git never runs it. |
