---
name: board
description: "Render the status table for this repo's sdlc tasks from .sdlc/ with scripts/board.py. Use for \"status?\", \"where are we\", \"show the board\", and at pauses in /chain."
argument-hint: "[<task>] [--root DIR] [--sort recent|id|name] [--lanes]"
allowed-tools: Read, Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/board.py:*)
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<task>` | Exact folder name including any number | every live task | `0003-mail` |
| `--root DIR` | The dir holding the task dirs | `.sdlc` in the cwd | `--root bench/results` |
| `--sort recent\|id\|name` | The row order: `recent` (mtime), `id` (ticket id as in the roadmap), or `name` (folder name) | by ticket id when any rendered task has a ticket, else by recency | `--sort name` |
| `--lanes` | A per-worktree lane table instead of the task board | off | `--lanes` |

1. At the project root, check the selected tickets' `handoff.md` files and latest results in `.sdlc/runtime/tasks/<folder>/` (older projects keep results beside the handoff). Put stops and recorded reasons first in one waiting line, e.g. `Waiting on: T-0003 stopped, missing approval`. Use `reason unknown` if absent. Otherwise name a recorded wait, `Waiting on: nothing` if clear or `Waiting on: unknown` if unsure.
2. Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/board.py --waiting "<line>"`. Pass the line as one safely quoted argument, never shell code. Add `--task 0003-mail` for that folder, and pass through any `--root` and `--sort`. For worktrees use `--lanes` instead of `--task` and `--sort`.
3. Print stdout verbatim as the whole reply. No text before or after it.
4. Exit 1 means nothing to render: report stderr in one sentence.

Rules:
- Render, never compose. Never hand-write or edit a board table.
- Read Ticket before Status. A blocked or paused ticket is stopped even when its step says `not planned`. A yellow row can mean awaiting verification. A running marker alone cannot prove a live process.
- Keep the script's percentages. A task without a plan can show a running role at 0%.
- ID and Ticket appear when any shown handoff has ticket front matter. Others have blank cells. With none the table has four columns.
- The board lists the live set only: a ticketed task is left off entirely when it is `dropped`, or `done` with no recorded step work (no planner file, step dir, or running marker); proposed, ready, and blocked tickets stay visible even without steps.
- If the render ends with a legacy `.board-state.json` hint line, print it verbatim like the rest. The file is safe to delete; board.py never touches it.
- `--lanes` lists every `git worktree list` entry with its branch and that worktree's `--summary` line (`no tasks` when it has none), one row per lane, plus Base, Stale (base not an ancestor of main), Verifier, Merge (the lane's merge class: `rolling` when verified, on a base main contains, and touching no `hash_bound:` path in the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`), else `integration (<reason>)`) and Owner (claude or codex) columns when lane worktrees exist; it leaves the default board unchanged and exits 1 outside a git work tree.
- Decisions never go in the board; they go through AskUserQuestion.
