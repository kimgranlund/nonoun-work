---
name: port-zombie-sweep
description: "Find dev servers (vite, next, node, workerd) that outlived their session and hold a port; suggests kills, never kills unasked. Use for \"port already in use\", \"what is on port 5173\". NOT for CPU-hogging orphans with no port (flaky-gates)."
user-invocable: true
---

# port-zombie-sweep

A dev server whose owner is gone keeps its port forever. Agent worktrees make this worse:
every `vite dev` or `wrangler dev` started inside a worktree that has since been removed
leaves a listener behind with nobody left to stop it.

Invariant: **MUST NOT kill anything the user has not picked.** The script is read-only.

## 1. Sweep

Run from this skill's folder (the one holding this file):

```sh
scripts/sweep.py            # grouped by project + binary
scripts/sweep.py --each     # one row per process
scripts/sweep.py --all      # include non-dev listeners
scripts/sweep.py --kill-list  # suggested PIDs only: for reading, never input to kill
scripts/sweep.py --snapshot   # every row with its identity, as JSON (sections 3 and 4)
```

It reads every TCP LISTEN socket on ports 1024 and up, keeps the dev-like processes, and
tags each one:

| Tag | Meaning | Weight |
|---|---|---|
| `cwd-gone` | its working directory was deleted (removed worktree, cleaned tmp dir) | strongest |
| `orphan` | parent is launchd (ppid 1): the terminal or runner that started it is gone | strong |
| `Nd-old` | running for N days | tiebreak only |
| `review-only` | an `orphan` whose cwd is `/` or unreadable: possibly a service | never suggested |
| `live` | none of the above: a parent still owns it | never suggested |

`cwd-gone` plus `orphan` is a zombie beyond doubt. `orphan` alone is usually one too, with the
exceptions below.

## 2. Check before suggesting

- **ppid 1 can be a real service.** A LaunchAgent, a Homebrew service, or an app helper also
  has ppid 1. With cwd `/` or an unreadable cwd the script tags the row `review-only` and never
  suggests it or passes it in a recheck; show its full `args` (`--each`) and let the user stop
  it through whatever manages it. Leave out any other row whose command is not a project's dev
  server too: the script cannot tell.
- **`live` rows are not zombies**, however old. A 19-day-old vite server with a live parent
  is probably in a tmux pane. Mention it at most.
- **Don't touch listeners under 1024 or system apps** (ControlCenter on 5000/7000, AirPlay,
  and so on). `--all` exists only for looking.

## 3. Suggest, then ask

Save one snapshot and build the question from it, so the user chooses among the same
processes you check later:

```sh
snap=$(mktemp) && scripts/sweep.py --snapshot > "$snap" && echo "$snap"
```

Each entry has the PID, start time, owner (`uid`), parent, command, cwd, ports, tags and
`eligible`. Report the counts first: how many dev processes, how many eligible. Then give the
groups, biggest win first, each with its PIDs. Put the kill choice to the user with
`AskUserQuestion` (multiSelect). A good default set of options:

1. The `cwd-gone` PIDs (recommended: their code no longer exists)
2. The `orphan` PIDs in real project paths
3. Specific eligible PIDs the user names
4. Nothing

## 4. Recheck, then act on the selection only

A PID list goes stale: a process can exit and its PID can be reused, and a new scan can hold
processes nobody reviewed. So never feed `--kill-list`, a new scan or an old PID list to
`kill`. Run the recheck with exactly the PIDs the user picked, immediately before the signal:

```sh
scripts/sweep.py --recheck <snapshot file> --pid 91001 --pid 91007
```

It prints a PID only when it was selected, is still eligible, and has the same start time,
owner, parent, command, cwd and ports as in the snapshot. Every other one gets a
`skip <pid>: <reason>` line on stderr and exit 1. To act, run that same command with
`| xargs kill` (SIGTERM) after it, so the signal follows the check at once and reaches only the
printed PIDs. Never `kill $pids`: zsh does not word-split, so the whole list becomes one illegal
pid. A skipped PID stays alone: report it with its reason, and take a new snapshot and ask again
if the user still wants it.

After a few seconds run the same recheck again. A PID it still prints survived. Report the
survivor and stop; `kill -9` needs a new answer from the user for that PID and one more recheck
right before it. Report what was freed:
🟢 N processes killed, M ports freed; 🟡 any survivors and skips.

## Root cause note

Hundreds of orphaned `workerd` processes under `.worktrees/*/apps/playground` mean something
starts `wrangler dev` / vite with the Cloudflare plugin in agent worktrees and never stops it.
Killing them treats the symptom. Say so, and suggest that the worktree teardown step (or the
test harness) kill its dev server before removing the tree.

For servers a run starts for itself, prevention beats the sweep: see
[owned-lifecycle.md](references/owned-lifecycle.md) (loopback on port 0, readiness by run
marker, one awaited teardown, an unrelated-listener control) and its runnable
`scripts/owned_servers.py`.
