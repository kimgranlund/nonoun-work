---
name: port-zombie-sweep
description: "Find dev servers (vite, next, node, workerd) that outlived their session on a port; only suggests kills. Use for \"port already in use\", \"what is on port 5173\". NOT for CPU-hogging orphans with no port (flaky-gates)."
user-invocable: true
---

# port-zombie-sweep

A dev server can outlive its session and keep a port busy after its worktree disappears.
**Report candidates only. Never signal a process.** Neither a missing directory nor a
parent of PID 1 proves that nobody uses a server.

## 1. Sweep

From this skill's folder on Linux or macOS with Python 3, `ps` and `lsof`:

```sh
scripts/sweep.py            # grouped by project + binary
scripts/sweep.py --each     # one row per process
scripts/sweep.py --all      # include non-dev listeners
scripts/sweep.py --kill-list  # suggested PIDs only: for reading, never input to kill
scripts/sweep.py --snapshot   # every row with its identity, as JSON (sections 3 and 4)
```

The default scan keeps dev-like commands on visible TCP listeners at ports 1024 and up.
Limited permissions or missing tools can hide listeners. An empty result cannot prove a port free.

| Tag | Meaning |
|---|---|
| `cwd-gone` | The working directory path looks missing here, possibly a deleted worktree. |
| `orphan` | Parent PID 1, also common for managed services. |
| `Nd-old` | Approximate age in days. Age alone never qualifies. |
| `review-only` | An orphan with root or unknown cwd. Never eligible. |
| `live` | Group label without orphan or missing cwd. Untagged rows show `-` in `--each` and `[]` in JSON. |

## 2. Check before suggesting

Use the section 3 snapshot’s `args` locally (`--each` clips at 140 characters). Keep arguments and
paths private. Exclude system apps, services and non-project commands even if eligible.
Check session or runner ownership and ask who still uses the server. A deleted cwd can
qualify even with a live parent. Leave active or uncertain servers alone.

## 3. Suggest, then ask

In the same shell, save one private snapshot for both selection and recheck:

```sh
snap=$(mktemp) && scripts/sweep.py --snapshot > "$snap" && echo "$snap"
```

On failure, remove any temporary snapshot and stop. Read the JSON `processes` array. Count dev rows and rows with `eligible`
true, then group by cwd and executable. Give ports, tags and PIDs for confirmed unused
candidates, largest group first. Ask which confirmed candidates to recheck, including none.
Never use `--kill-list` as the selection.

## 4. Recheck, then stop

Replace the example numbers with exactly the selected PIDs, one `--pid` per choice:

```sh
scripts/sweep.py --recheck "$snap" --pid 91001 --pid 91007
```

Only still eligible matches on start time, uid, parent, command, cwd, cwd status and ports
print on stdout. Exit 1 can include matches and skips. Report each stderr skip reason.
If anything changed, take a fresh snapshot and ask again before reconsidering that PID.

Report matches for the user to review with the owning runner. Identity can change again.
Never pipe the output to a command. Remove only your temporary snapshot when done:

```sh
rm -f -- "$snap"
```

## Root cause note

Repeated abandoned `workerd` listeners suggest checking whether the runner stops its own
server before removing a worktree.

For servers a run starts for itself, prevention beats the sweep: see
[owned-lifecycle.md](references/owned-lifecycle.md) (loopback on port 0, readiness by run
marker, one awaited teardown, an unrelated-listener control) and its runnable
`scripts/owned_servers.py`.
