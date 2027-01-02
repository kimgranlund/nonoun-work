---
name: bench
description: "Benchmark the agent team: run each saved task through /chain in a throwaway worktree, grade it with the real solution's hidden tests, and compare pass rate, cost, and attempts across runs. Use after changing a role, a level table, or a rubric."
argument-hint: "[<task>]"
allowed-tools: Bash, Agent, Read, Write, Grep, Glob
disable-model-invocation: true
user-invocable: true
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

For every role launch, pass `--routing-reason` to `dispatch.py prepare` (Codex: `SDLC_ROUTING_REASON`) as the selected role/level rationale, including the recorded cause of any escalation or replan. Read shared run operations at `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness, attempt records, and safe recovery.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<task>` | The name of one task in `$BENCH/tasks/`; only that task runs | every task | `add-retry` |

Before any `cd`, run `BENCH=$("${CLAUDE_PLUGIN_ROOT}/scripts/bench-dir.sh")` once. Stop if lookup fails. Keep the absolute path (`SDLC_BENCH_DIR`, else the Git root's `bench/` if present, else the plugin's `bench/`).

Select `$BENCH/tasks/<name>.md` by name or take all `$BENCH/tasks/*.md`. Exclude `README.md` (format guide, also in the plugin's `bench/tasks/`). If the named task is missing or no tasks remain, report that and stop before creating a worktree.
Dispatch each /chain role on Claude: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prepare --routing-reason "<reason>" <role> <level> "<handoff.md>"`, an `Agent` call with the printed `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged, then `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" record --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms> "<dispatch_file>"` with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing; `${CLAUDE_PLUGIN_ROOT}/agents/factory.md`, "How you run roles", has the contract; on Codex a role runs through `SDLC_BACKEND=codex "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh" <role> <level> "<handoff.md>"`). Headless (`claude -p`, including `scripts/bench.sh`, which sets `SDLC_HEADLESS=1`): `prepare` prints `run_in_background: false`, so spawn in the foreground, wait for the result in the same turn, and never end your turn while a role is running, because ending the turn ends the session and abandons the run; any other headless launcher (a dogfood script) must set `SDLC_HEADLESS=1` itself, and `hooks/block-background.sh` denies background Bash, Agent, and Monitor calls then. In an interactive session a role, or a bench task's full /chain, can take 15 to 30 minutes: spawn with `run_in_background: true`, end the turn, and the completion notification re-invokes the session. Never poll with `sleep`. Once notified, read the result from `<role>-<level>.md`. Claude: after `record`, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.
Run selected tasks in turn. Substitute values from each task header and quote paths:

1. `worktree=$(mktemp -d) && git -C "<repo>" worktree add --detach "$worktree" "<base>"`. Stop on failure. Run `cd "$worktree"` before `setup`. Builders skip permissions, so never use the user's working tree.
2. Write everything from `## Goal` down to `.sdlc/bench-<name>/handoff.md`. Never show the agents the header fields, the solution, or the hidden tests.
3. Run the /chain flow on that handoff, skipping the file stage. Where /chain would ask the user, write `hidden_check: blocked` in the task's `grade.md` and skip to step 5.
4. Grade: copy each `test_paths` file from `tests_from` (`git -C "<repo>" show "<tests_from>:<path>" > "<path>"`), run `check`, and write `grade.md` in the task dir: `hidden_check: pass|fail`, the exit code, and the last 20 lines of output.
5. Resolve the records path before moving anything. Move `.sdlc/bench-<name>` (the handoff and `grade.md`) to `$BENCH/results/<YYYY-MM-DD>-<name>/` and its records dir (role results, step dirs, `runs.jsonl`; the path `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/order.py" records-dir ".sdlc/bench-<name>"` prints) to `$BENCH/results/runtime/tasks/<YYYY-MM-DD>-<name>/`, where `bench-summary.sh` reads it, then leave the worktree and remove only the one step 1 made: `git -C "<repo>" worktree remove --force "$worktree"`. The same command works when that folder is already gone; if git answers `is not a working tree`, it is already unregistered and nothing is left to do. Never run `git worktree prune`: it also drops the registration of any other session's worktree whose folder is missing.

Then run `"${CLAUDE_PLUGIN_ROOT}/scripts/bench-summary.sh" --bench-dir "$BENCH"` and report its table, plus the change from each task's previous run. The hidden check is the real score; the verifier's verdict is reported next to it, (only a valid pass newer than the newest build counts, and stderr names each stale or invalid one), and any case where the verifier passed but the hidden check failed is flagged 🔴 (the verifier missed a defect).
