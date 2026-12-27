# Run readiness and recovery

Resolve the installed plugin root from the invoking skill. Run readiness before starting a workflow:

```sh
python3 "<plugin-root>/scripts/readiness.py" --backend claude --project "<project-root>"
python3 "<plugin-root>/scripts/readiness.py" --backend codex --transport subagent --project "<project-root>"
```

Use `--transport exec` for standalone Codex execution. These read-only checks inspect tools, Git baseline, plugin configuration, and Codex generated/project agents as applicable. They do not authenticate, spend a model call, or establish that an existing Codex chat loaded new agents. For native dispatch, confirm the exact named agent is available and that the host has delegation capacity. Fix reported setup issues before dispatch; do not widen permissions to pass a check. The shared role runner also performs local readiness checks.

Pass `dispatch.py prepare --routing-reason` (Codex `run.sh`: `SDLC_ROUTING_REASON`) per invocation to the reason for the selected role and level: user selection, task scope, or recorded escalation evidence. Keep the current model/effort mappings. Without a reason, the runner explicitly records that the caller supplied no task-specific rationale.

Every actual runner invocation reserves a unique `<role>-<level>[-N].attempt.json` in the task's records dir (`.sdlc/runtime/tasks/<folder>/`; `order.py records-dir <task dir>` prints it) before launching the backend. It captures the attempt ID, selected role/level/model/effort, backend/transport, reason, timestamps, and terminal exit status. Normal `runs.jsonl` rows carry the same ID and reason. A `completed` attempt means the runner accepted the report format and exited successfully; inspect the role's Status/Verdict for the actual work outcome. A failed or blocked verification is not task completion.

A handoff directory permits only one active pipeline run. Put roles that must run in parallel in separate handoff directories. A duplicate launch fails instead of overlapping a build and verification against the same handoff. Failed attempts and logs are never overwritten by retries.

```sh
python3 "<plugin-root>/scripts/run_lifecycle.py" status "<handoff-directory>"
python3 "<plugin-root>/scripts/run_lifecycle.py" recover "<handoff-directory>"
```

Status reads attempt records; `running` may be stale after a forced process kill. Recovery acquires the directory lock and refuses while a local runner still owns it. Once unlocked, it marks unfinished attempts interrupted and clears their stale display markers, preserving logs and reports. The Claude exec runner performs this recovery automatically after acquiring the lock only when every stale record explicitly says `backend: claude` and `transport: exec`, then starts a fresh attempt. Codex, mixed-host, and records with missing or unknown backend or transport still require explicit recovery. Recovery never reruns work, publishes a result, rolls back edits, or interprets an old report as new evidence.

Before manually retrying, inspect the actual working tree, logs, and prior report. A headless Claude factory can continue after automatic recovery; it should use the preserved attempt record to recognize the interruption. For Codex native transport, the parent must also stop or await the previously dispatched native agent using the host tools: cancelling a shell waiter cannot cancel a separately hosted subagent. Then rerun the original command as a fresh attempt. Do not replay a late report; native responses are bound to a unique request and its live owner. Recovery does not resume an LLM conversation or guarantee host-managed children have stopped.

## Scoped temporary access for a standalone Codex builder

An operator can authorize one directory for one standalone builder invocation with `SDLC_CODEX_ADD_DIR`. Pass it directly to the official runner, from the ordinary checkout or one of its linked worktrees:

```sh
SDLC_BACKEND=codex SDLC_CODEX_TRANSPORT=exec \
  SDLC_CODEX_ADD_DIR="/canonical/parent/project.wt/tmp" \
  "<plugin-root>/scripts/run.sh" builder L3 /absolute/path/to/handoff.md
```

Replace the example with the exact canonical absolute default `<primary checkout parent>/<primary checkout name>.wt/tmp`. It must already exist as a directory. The primary checkout must be an ordinary non-bare repository with a real `.git` directory. A linked worktree uses that same primary checkout's sibling root. Non-default `worktree_root` settings in either checkout are unsupported, even when the requested path is the default root.

Before scoped startup inspection, `run.sh` calls the Python acquisition helper with the same generated role sandbox and environment validation as launch. The helper opens every component of the canonical absolute root with `O_DIRECTORY|O_NOFOLLOW`, using directory descriptors; platforms without these operations fail closed. The directory must be the exact parent of this run's `builder-<run pid>` prefix. One atomic descriptor-relative `mkdir` acquires that basename under the existing root, including an empty root. A missing parent or occupied prefix fails closed; a collision is never adopted or deleted. The helper records device/inode identities for the root, its parent and the created prefix in an internal ownership token. Early signal guards defer exit until acquisition returns; early failure and ordinary exit use the same ownership-checked Python cleanup.

Scoped startup is inspect-only: it never invokes the path-following reaper. Through the verified root descriptor, the helper lists names matching `^[a-z]+-[0-9]+$` and inspects entries without following symlinks. It allows unchanged directories with live PIDs, its own identity-bound prefix, and nonmatching neighbors. A proven-dead PID, ambiguous owner (including a failed liveness query), non-directory matching entry, or changed/unavailable entry refuses child launch with its identifier and `cleanup required`. Inspection removes nothing; retained stale entries need operator maintenance before retrying. The helper rechecks the scope identities after inspection and immediately before the Codex child starts. A detected replacement refuses launch and retains the objects. The launcher consumes both the operator value and the internal token before starting the child.

This opt-in supports red-checkpoint temporary data, not general throwaway-worktree cleanup. Scoped teardown uses directory-FD-relative operations on the acquired objects, including removal of an unchanged root only when empty. It never invokes path-based Git worktree removal. If an identity changes or Git still registers any worktree under this prefix, cleanup retains it, prints the exact path and recorded identities with `cleanup required`, and makes an otherwise successful run fail. Preserve the retained objects and registrations for operator inspection; resolve the reported ownership or worktree state before retrying cleanup. Scoped teardown does not run a further path-based reaper after releasing its root. Default cleanup and reaping without the opt-in remain unchanged.

The launcher rejects empty, relative, missing, non-directory, symlinked, aliased or noncanonical paths (including traversal and trailing slashes), unrelated paths, ancestors or descendants of the allowed root, and duplicate or compound values. It also rejects overlap with the primary or current checkout, separate Git directories, bare repositories and their linked worktrees, and non-repository execution. Only the Codex `builder` role with `workspace-write` sandbox and `exec` transport supports the opt-in. Other roles and native `subagent` transport cannot use it; a native exchange cannot change the host-managed agent's permissions.

`run.sh` carries the operator value through its normal lifecycle to the Codex launcher. The launcher consumes it, adds exactly one `--add-dir` argument and removes the variable from the child environment. No handoff text or repository setting authorizes access. Keep this authorization per invocation; do not persist it in project settings or a shell profile. With no opt-in, the command is unchanged. Sandbox mode stays `workspace-write`, approval policy stays `never`, and no network access or gate bypass is added.

This forwards the bounded request to Codex; the host still decides actual authorization. Stub fixtures establish argument forwarding and refusal behavior, without a model call or proof of host enforcement. If a live check is unavailable or blocked, record it as unverified and retain the failure evidence.

## Run a role from a temporary worktree

Use this when the project's checkout must not be touched, for example a bare-clone layout (`<repo>.git` plus worktrees) whose primary worktree has uncommitted work. `run.sh` runs the role in the current directory and exits 2 outside a git work tree, so give it a clean worktree of its own.

This is for interactive or headless factories outside fanout. A fanout lane factory already runs in a clean lane worktree and has `SDLC_ROLE=factory`, so `hooks/block-stray-worktree.sh` denies this worktree add there.

1. Create a detached worktree outside every existing worktree, so nothing is written into the dirty checkout. `--detach` creates no branch.
2. Run the role from it, passing the absolute path of the step handoff in the task's records dir under the home `.sdlc/` (the `.sdlc/` the factory already uses for `/board` and `steps.py`).
3. Run the verifier for the same step in the same `$wt` before removal.
4. To keep a builder's edits, commit them on a named branch. Otherwise they are discarded with the worktree.
5. Remove only this recipe's worktree, without `--force`, then its `mktemp` parent.

```sh
wt="$(mktemp -d)/wt"
git -C <any worktree or the bare repo> worktree add --detach "$wt" <commit>
cd "$wt"
run.sh builder <level> /abs/path/.sdlc/runtime/tasks/<task>/step-N/handoff.md
run.sh verifier <level> /abs/path/.sdlc/runtime/tasks/<task>/step-N/handoff.md
git -C "$wt" switch -c <branch>          # only to keep the work
git -C "$wt" add -A -- . ':(exclude,glob)**/*.log' ':(exclude,glob)**/.run.lock' ':(exclude,glob)**/*.running' && git -C "$wt" commit -m "<message>"
cd /
git -C <repo> worktree remove "$wt"      # no --force
rmdir "$(dirname "$wt")"
```

The result and `runs.jsonl` land in the records dir of the absolute handoff path under the home `.sdlc/`, with nothing to copy back: `run.sh` writes `<role>-<level>.md`, `.log`, `runs.jsonl`, `*.attempt.json`, and, for builder and verifier, `base-sha` there. `.sdlc/runtime/` ignores itself (`runtime/.gitignore` holds `*`), so the run leaves the checkout clean.

A builder's edits exist only in `$wt`. They must be committed on a named branch (`git -C "$wt" switch -c <branch>`, then commit) before removal, or they are lost.

Removal uses no `--force`, so a dirty worktree is refused instead of silently discarded. Only the recipe's own worktree is removed. Never prune or remove other worktrees, branches, or stashes.

The recipe does not reuse `SDLC_TMP_WORKTREES`. `run.sh` sets that prefix only inside one role run, under `<worktree root>/tmp/<role>-<pid>` (`wtroot.py root`), and deletes it when that run exits. It cannot hold a worktree that must outlive a builder run for the verifier. The run's own stray report does not flag `$wt`, because `$wt` exists before the run's snapshot.

## Merge ops

The factory runs merge operations through scripts, so no lane or tree waits for a later hand sweep. Run each command from the primary checkout.

1. Enqueue: in an interactive session, start `python3 <plugin-root>/scripts/fanout.py land <branch> --ticket <id> --gate "<cmd>"...` as a background Bash call (`run_in_background: true`) for each finished branch. The merge lock orders the lands; read the result at the completion notice and in `<lanes-dir>/logs/land.jsonl`, never by polling. A `merge conflict` goes back to the sub-agent by name once.
2. Dequeue: after the user picks it through AskUserQuestion, run `python3 <plugin-root>/scripts/fanout.py settle <integration> --forward --gate "<cmd>"...`, then `python3 <plugin-root>/scripts/lanes.py sweep --apply`. A `lane still open` line or an exit 2 goes to the user with its path.
3. Status: `python3 <plugin-root>/scripts/board.py --lanes` and `python3 <plugin-root>/scripts/lanes.py list --stale`. A `closable` row is a missed settle or sweep: run step 2's sweep. `lanes.py list --all` also shows hand-made worktrees; a row whose branch matches a ticket's `branch:` front matter line names that ticket and its newest verifier verdict, so verified, unmerged work stays visible.
   `lanes.py open --ticket <id>` writes `branch: <lane branch>` and `worktree: <path>` after the ticket's `claimed_by:` and `lanes.py close` removes both; for a worktree made by hand, run `tickets.py branch <id> <branch> --worktree <path>`.
4. Priority: a gate that blocks an integration runs at `gate_lock.py run --priority 1`. A gate that is known to finish in a few minutes declares it with `--expect 3m`, which lets it take the compute room kept for short jobs; an undeclared gate counts as long.
   Catch-up: to bring main into an integration branch, run `python3 <plugin-root>/scripts/fanout.py settle <integration> --catch-up` (merge and stop), never a hand `git merge`; it regenerates the roadmap, router and notes files (T-0681).
5. PR merge: the plugin ships no PR merge script; a project's own must keep two invariants, and `settle --forward` keeps both for the local path. (a) The branch head contains the base tip before the merge (`git merge-base --is-ancestor origin/main HEAD`, by rebase or merge commit; never a squash of a branch cut before the last merge). (b) The gates ran at that head sha and none is pending (`gh pr checks <n> --watch --fail-fast` is the GitHub form; read-only. In a Claude Code cloud thread, whose proxy refuses `gh pr` and GraphQL, poll the REST form `gh api repos/{owner}/{repo}/commits/<head sha>/check-runs` until no run is queued or in progress and none failed).
6. Release: the maintainer cuts the version, notes and tag, through AskUserQuestion.
7. Never push, tag, publish, delete an unmerged branch, or move main except by fast-forward.

## Long gates

A gate that can outlast the foreground tool timeout (a full test suite, a browser shard run) runs in the background and leaves a receipt, which also spares the verifier and the merge step the same run:

```sh
python3 <plugin-root>/scripts/gate_lock.py run --receipt /abs/path/gate.receipt.json --timeout <wait-seconds> -- <cmd> > /abs/path/gate.log 2>&1
```

Start it with `run_in_background: true`. Interactive roles may (`hooks/block-background.sh` allows it for them). Then wait for the completion notice. Never poll with `sleep`. When it arrives, read the receipt (`outcome`, `rc`, `wait_ms`, `run_ms`, `tree`, `command`, `folder`, `host`, `finished_at`, `log`) and the log; the receipt is written last, so a missing receipt means the gate has not finished or died.

`python3 <plugin-root>/scripts/gate_receipt.py covers -- <cmd>`, run in the same folder, exits 0 with `covered: <receipt>` and `log: <log>` when a green receipt covers the current tree and that command, and exits 1 with `run it: <reason>` when none does. `fanout.py land`, `cover` and `lanes.py finish` ask the same before each gate and print `gate reused: ...`. Give `<cmd>` as the land gate has it, and keep FILE outside the tree (or leave it out: `--receipt` alone stores one), since a new file in the tree changes what the receipt covers. `gate_receipts: off` in the project settings (the block in the root `AGENTS.md`, else `.sdlc/config`) turns reuse off. A receipt does not see ignored files or the environment, is not protected against a forged file, and is never read by `check.sh` or a release. A receipt with one or two failed tests can turn green through `gate_receipt.py flaky`, and then every line about it says `passed with 1 flaky test: <name>`: the rule is "One failed test in a full run" in `<plugin-root>/references/local-first.md`.

`--timeout` bounds only the wait in the admission queue (exit 3, `gate_lock: timeout ...; command not run`), not the command's run time.

A queue that waits on capacity while the load is quiet says so once: the first waiting line, and the last row of `gate_lock.py status`, end with `hint: capacity compute_units=<C> (<how>) is full while load <x> is under <max_load>; an operator can raise it: gate_lock.py policy set compute_units=<N>`. `policy set` is an operator command.

To run many named gates from a shell loop, call a function with explicit arguments, never a command held in one variable (`set -- $c` does not split it in zsh):

```sh
gated() { local name=$1; shift; python3 <plugin-root>/scripts/gate_lock.py run --name "$name" -- "$@"; }
gated keys-app-shell node scripts/keys.mjs app-shell
```

To run the gate in the foreground instead, a consumer sets `env.BASH_MAX_TIMEOUT_MS` in its `.claude/settings.json` (for a 90 minute gate, `5400000`). `dispatch.py` sets no environment, so without it a sub-agent keeps the 600000 ms default.
