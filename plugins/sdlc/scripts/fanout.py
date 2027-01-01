#!/usr/bin/env python3
"""Run ticket lanes in parallel: one git worktree and one headless factory per lane, each lane
merged into an integration branch under a lock, gated, and closed there. Main is never touched, except
by `roll`, which lands one rolling lane on main and moves main only by fast-forward.
An external lane merges a registered branch an outside agent owns, with no worktree and no driver.

Usage: fanout.py run <spec>... [--root .sdlc] [--base REF] [--integration BRANCH]
                     [--lanes-dir DIR] [--gate CMD]... [--driver CMD] [--rewrite-refs] [--dry-run]
                     [--lane auto|solo|full] [--max-lanes N] [--yes-many] [--stagger SECS] [--allow-overlap] [--allow-empty-gate]
                     [--no-gate-lock] [--gate-need [PREFIX::]RES=N]... [--light-gate CMD]...
       fanout.py prep <spec>... [the run flags but --driver and --dry-run] [--force]
       fanout.py land <branch> [--ticket T-NNNN] [--root .sdlc] [--base REF] [--integration BRANCH] [--lanes-dir DIR]
                      [--gate CMD]... [--light-gate CMD]... [--rewrite-refs] [--lane auto|solo|full] [--allow-empty-gate]
                      [--no-gate-lock] [--gate-need [PREFIX::]RES=N]...
       fanout.py roll <branch> [--ticket T-NNNN] [--root .sdlc] [--main BRANCH] [--lanes-dir DIR] [--gate CMD]...
                      [--rewrite-refs] [--lane auto|solo|full] [--allow-empty-gate] [--no-gate-lock]
                      [--gate-need [PREFIX::]RES=N]...
       fanout.py settle <integration> [--root .sdlc] [--require-covered] [--forward --gate CMD... [--force]] [--catch-up]
       fanout.py cover <integration> [--root .sdlc] [--lanes-dir DIR] --gate CMD... [--gate-need [PREFIX::]RES=N]...
                       [--no-gate-lock] [--allow-empty-gate]
       fanout.py sync <lane branch or tree> [--integration BRANCH] [--root .sdlc] [--lanes-dir DIR] [--gate CMD]...
                      [--regen CMD] [--paths P,...]
       fanout.py queue [--lanes-dir DIR] [--integration BRANCH]
       fanout.py selftest
  where each <spec> is <lane>=<id>[,<id>...] or <lane>@<branch>=<id>[,<id>...]

Sub-agent lanes (T-0285): `run` starts one process per lane. On the Claude host the parent factory can instead
dispatch each lane as a background sub-agent in an isolated worktree and keep only the deterministic work here:
`prep` is preflight, the overlap check and the lane choice, and prints what to spawn; `land` is the locked merge, the
gates, the vacuous-gate refusal, the close and the report for one finished branch. `run --driver` stays (the selftest
and the headless default, which on Claude needs SDLC_CLAUDE_EXEC=1, T-0288).

prep
  The preflight of `run` (the same refusals, the same messages, exit 2, nothing created: an unknown, done or twice-
  listed id, an uncommitted handoff, more lanes than --max-lanes, a planned-scope overlap unless --allow-overlap, a
  lanes dir inside the tree that is not gitignored) plus one more: the host-owned `.claude/worktrees/` must be gitignored, because the
  host puts each sub-agent worktree there (add it to .gitignore and exclude it from watchers). Every lane SDLC opens
  lives in the sibling root outside the repo, <main checkout parent>/<name>.wt (T-0563, wtroot.py).
  After the refusals it sweeps landed lanes as `run` does (lanes.sweep --apply, unless `lane_sweep: off`).
  Load (T-0700): it prints the live gate-lock holders from other repos, and when the load is over the gate lock's
  effective max_load it opens only the first regular lane (`prep: load <x> over <max>: opening 1 of <n> lanes`);
  --force opens them all. Each ticket the cap leaves out is named on a last line `no lane: <ticket> (load cap: ...)` (T-0741).
  Worker cap (T-0699): per --gate (or --light-gate) that runs `node --test`, `vitest`, `playwright` or `jest` without its
  worker flag (`--test-concurrency`, `--maxWorkers` or VITEST_MAX_WORKERS, `--workers`, `--maxWorkers`) it prints
  `warning: gate runs <runner> with no worker cap; add <flag>=$SDLC_GATE_WORKERS`; the exit code is unchanged.
  Per ticket it prints the lane from `steps.py lane` (read only: prep writes no skips.md, runs.jsonl or branch), then
  for a solo ticket the dispatch JSON: `subagent_type` sdlc:solo-<L1|L2|L3>, `name` <id>-solo, `model`, `effort`,
  `isolation` worktree, `run_in_background` (false when SDLC_HEADLESS=1), the `branch` the host will make
  (worktree-<id>-solo, known before the spawn) and its `worktree` (host-owned .claude/worktrees/<id>-solo), and a `prompt` brief
  that tells the solo to leave its change uncommitted and write its report at the worktree copy of the Report file,
  named by that one worktree-relative path in the Report file line, the end line and the write instruction (T-0759; the dispatch `result` stays the primary path), because the host worktree sandbox refuses its git and any write outside the worktree (SOLO_SUBAGENT_PROMPT, T-0740; the brief also tells it to report a criterion needing git or a quoted Bash argument as `not run (host sandbox)`, T-0779;
  the headless SOLO_PROMPT says never commit); `land` commits a dirty host lane as `<id>: <title>`. For solo level L2 and L3 it also prints the verifier command, prepared against the sub-agent worktree after the
  solo reports (`dispatch.py prepare verifier L2`, or L3 for the tickets steps.py verifier-level names; SOLO_VERIFIER, T-0356); its result is committed on the
  branch. Every ticket gets its `land` command, pinning the integration branch, the base sha, the lanes dir and the
  gates. Per solo ticket prep also writes the host lane record through lanes.host_record (<lanes root>/host/<id>-solo.lane.json,
  kind host, into the integration branch, base the start sha) and prints `    host record: <path>`.
  Host base (T-0756): the host cuts each sub-agent worktree from the remote default branch (origin/HEAD, else origin/main
  or origin/master) and its sandbox refuses every git command, so the brief asks for no git; when a ticket runs solo and
  that branch exists, prep exits 2 unless the base sha is reachable from it, naming the push of HEAD to that branch.
  A ticket at its budget gate prints `blocked: budget gate: budget.py ack` instead of a dispatch and prep exits 4.
  A `full` ticket gets no dispatch: the parent factory drives the chain, each role a sub-agent against the lane tree
  (`<lanes-dir>/<lane>` on branch <integration>-<lane>, made with the printed `tree: python3 <scripts>/lanes.py open
  <lane> --kind fanout --ticket <id>... --base <start> --into <integration> --path <tree> --branch <integration>-<lane>
  --no-claim` line, which writes the lane's .lane.json, each brief carrying a
  `Tree: <path>` line), commits `<id>: <title>` there, and lands that branch. Lane tickets run one after another: the
  next is spawned after the previous one landed. The first land creates the integration branch and worktree (under
  --lanes-dir) and each later land reuses them.

land
  `land <branch>` takes the ticket from `--ticket` or from a worktree-<id>-solo branch name, resolves it from git
  objects on the branch (so the branch needs no `external_branch:` registration), and refuses (exit 2, nothing
  created) a branch that is not a local branch (a printed worktree-<id>-solo name that is no branch resolves to the host
  branch worktree-agent-<agent_id> its host lane record names (dispatch.py record/advance --agent-id rebinds it); with no
  record naming one, or two, the land is refused naming the worktree-agent-* candidates, T-0758), the integration branch, a ticket that is done or absent on the branch,
  or an integration worktree path that is something else. It then follows the external-lane path of `run` unchanged:
  the overlap wait, the integration-dirty refusal, `git merge --no-ff` as `Merge <branch>: <id>` (merge_generated:
  a conflict only in the generated roadmap, router and mailbox files (and in a typed repo the root AGENTS.md routes block: the text outside it is merged, a conflict there is a `merge conflict`, T-1001) or notes.md is resolved and `tickets.py roadmap`
  regenerates them inside the merge commit, T-0565; one in a `merge_union:` path of <root>/config is union-merged,
  printed as `union-merged: <paths>`, checked by its `merge_union_gate:` before the merge commit (`union gate red: <cmd>`
  resets the merge) and forces the full gate class, T-0683; any other conflict is aborted as `merge conflict`: the parent asks the sub-agent, by name, to merge the integration branch on its side,
  then lands again), each --gate through gate_lock.py (a vacuous gate is `gate vacuous`, a red one resets the merge:
  `red: <gate> rc=<n> (log <path>)[: <last failing line>]`), `tickets.py close` (a solo lane closes with --reason after `steps.record_lane` writes the lane
  record and the skipped planner and filer into skips.md), whose warnings and source issues still open are printed as events (T-1330), and
  the `close <id>` commit. Two outcomes come first and merge
  nothing: `no changes` when the branch holds no commit the integration branch lacks (a stub that never committed),
  unless an earlier land's merge carried the branch tip and the ticket is still open on the integration branch (a
  second ticket of one lane, T-0721): that land closes it with no gate, its reason and Commit cell naming the merge,
  and, after copying the sub-agent worktree's records dir (order.records_dir) into the integration worktree's runtime
  records dir (copy_lane_records; no commit on the branch) and into the main checkout's, keeping a file there at least
  as new (lanes.carry_records prints `records: <path>`, T-0566) except runs.jsonl, whose rows merge by attempt_id, else
  by whole line (T-0775), for a solo level L2 or L3, `no verifier result` or
  `verifier <verdict>` read from that copy, else from the verifier results committed on the branch that the
  integration branch does not hold (git objects, newest by order.py: a branch with no worktree commits its verifier
  result into the ticket folder with `git add -f`, and the close commit untracks it), else from the main checkout's
  records dir, where `dispatch.py prepare --tree <lane>` records a verifier of a primary-checkout handoff (T-0720).
  Exit 0 only for `merged`.
  Each land appends one line to <lanes-dir>/logs/land.jsonl and rewrites report.md from it: every ticket landed so far
  (the latest outcome each), with the `- Lane for <id>` line and the level model line, as for `run`. A landed branch
  is a regular lane there, `- Lane <name>: <worktree> (branch <branch>)`, or `- Lane <name>: branch <branch>` when it
  was checked out in no worktree, never an external lane line (T-0730).
  Lanes (T-0452), after the merge lock is released: a `merged` branch checked out under host-owned .claude/worktrees/<leaf> whose
  leaf is not <id>-solo (the host names it agent-<agent_id>) gets its host record rebound, host_record(<leaf>) written
  and the provisional <id>-solo record removed; that host lane stays open (dispatch.py prune --done closes it). A
  branch whose tree holds a .lane.json of kind fanout is closed with lanes.close_lane(<tree>, into=<integration>) when
  this ticket is the record's last: it prints the close message (the archive ref is written first), or
  `lane still open: <path> (<outcome>)` when the land did not merge or the close refuses.

roll (T-0374)
  Every lane has a merge class (steps.merge_class, defined in docs/references/sdlc-internals.md under
  scripts/fanout.py): `rolling` when its newest verifier verdict is pass (every level), its recorded base
  is an ancestor of main, and it touches no path a `hash_bound: <glob>` line in <root>/config declares;
  else `integration (<reason>)`. `roll <branch>` resolves the ticket as land does, then under the merge
  lock: `no changes`, the class from git objects on the branch (a lane that is not rolling is that
  outcome and nothing merges), then merge_gate_close in the scratch worktree <lanes-dir>/rolling,
  detached at main's tip, and only after `merged` main fast-forwards to it (`merge --ff-only` where main
  is checked out, else update-ref); a refused fast-forward is `main not advanced: <reason>`. At the end of every
  roll, whatever the outcome, the scratch tree is removed (`git worktree remove --force <lanes-dir>/rolling`,
  with no global prune, T-1262; it is detached and holds no branch), and the next roll makes it again.

settle (T-0438, T-0452)
  `settle <integration>` fast-forwards the current branch to the integration branch (nothing to do when it is already
  merged, as after a hand merge; a diverged branch exits 2 and is left whole), then closes the integration branch's
  worktree with lanes.close_lane(<worktree path>, into=<current branch>): the archive ref
  refs/archive/<UTC date>/<integration> is written before the tree is removed (`--force`, so an untracked copied
  .sdlc/config does not stop it) and the branch deleted, and the close message prints. A close that refuses (not a
  plugin lane, lanes still open into the branch, no worktree) prints `lane still open: <path or branch> (<outcome>)`,
  keeps the branch and exits 1. Exception (T-0770, GitHub #78): when this settle fast-forwarded the current branch and
  the close refuses only because lanes are still open into the integration branch, it prints `settled: <current
  branch> advanced; integration kept (lanes open: <names>)` and exits 0, so exit 1 stays "nothing merged" or a real failure.
  When this settle moved the current branch and host lanes (worktree-agent-* records into the integration branch) were
  involved (T-0778), it ends with `next: git push origin <branch>` when the branch is now ahead of its remote default
  (prep refuses an unpushed base, T-0756) and one `git branch -d worktree-agent-<id>` per such branch still present that
  the current branch holds; it pushes and deletes nothing.
  Plain settle moves the current branch (main) whenever the integration branch fast-forwards, with no --forward and no
  --gate (T-0761, pinned by selftest); --forward only adds the diverged case (merge main in, run the gates) and its
  refusals.
  --forward (T-0489) refuses (exit 2, nothing merged) while a role is running against the integration branch (T-0656):
  a `<role>-<level>.running` marker under `<root>/runtime/tasks/` in the integration worktree or in a worktree whose lane
  record has `into` equal to the branch prints `settle: running in <tree>: <role>-<level> (<task>)` per marker; check
  `dispatch.py status`, and `dispatch.py recover` clears a stale one. --force skips the check.
  --forward with the current branch already in the integration branch (T-0701) has nothing to merge: it runs --gate at
  the integration tip under merge.lock and commits the ledger entry (red exits 1, main unmoved), or prints `settle: gates
  already passed at <sha7>` and skips them when the ledger holds a pass for the tip (the --require-covered rule).
  --records PATHSPEC (T-1303, for lanes.py finish, so not in the usage above; it passes the ticket's record folder and the lane_generated: globs) skips them too
  when `land --receipt` ran the same --gate green on the newest merge the current branch lacks and only plain files under those
  pathspecs changed since: no ledger entry, one `gate not run again: ...` line per gate with the receipt and log of that run.
  --notes-of <id> also allows the one section close appends for that ticket to the notes file (roots.py says where it is).
  Another file, any other edit of the notes file, a file mode, a symlink, a merge of the current branch, another command, a run that was red, empty, stopped or
  green only through a flaky rerun, or `gate_receipts: off` runs them.
  --require-covered (T-0481; --root, default .sdlc, names the project whose gate-ledger.jsonl is read, roots.py ledgers) runs before the
  fast-forward: it reads the ledger with `git show <integration>:<ledger>` and refuses (exit 2, branch
  kept, nothing merged, the uncovered range `<from-or-to>..<tip>` printed) unless the newest entry has rc 0 and either
  its `to` is the integration tip or `git diff --name-only <to> <integration>` lists only the ledger path.
  --catch-up (T-0681) is the --forward merge alone: it merges the current branch into the integration branch in its
  worktree under <lanes dir>/merge.lock, regenerates the generated files, commits `catch-up: <head> <sha7> into
  <integration>` and stops (no cover, no fast-forward, worktree and branch kept); the same refusals, exit 2.

Gate class (T-0481; docs/references/sdlc-internals.md, fanout gate class)
  In merge_gate_close, before the merge, gate_class(ctx, ref) is `light` only when the run is not a roll, <root>/config
  of the tree that owns the config (owner_root: the integration worktree when it exists, else the primary checkout,
  wtroot.owner_rule('config'), T-0751) has an uncommented `merge_gate: light` line and `light_scope: <glob>...` lines (tickets.merge_gate_declared,
  tickets.light_scope_globs), --light-gate was given, and every path `git diff --name-only HEAD...<ref>` lists outside
  the ticket root matches a light_scope glob (steps.declared_hits, the :(top,glob) matcher); else `full (<reason>)`.
  A light merge runs the --light-gate set, a full one the --gate set; the vacuous-gate refusal and the reset are the
  same. The class prints as `gate: light` or `gate: full (<reason>)`, is the `gate` key of the land.jsonl line, and a
  solo close reason ends `; gate: <class>`. --light-gate with no `merge_gate: light` line refuses (exit 2, nothing
  created) in run, prep and land; land_command passes each --light-gate on; roll has no flag and is always full.
  Before each gate the merge and `cover` ask gate_receipt.reuse for a green receipt of the same command on the merged
  tree (T-1269). A gate is skipped only when every later gate is covered too. A later gate that runs may need what
  this gate installs or builds (T-1312). Reuse prints `gate reused: <gate> (receipt <path>, log <path>)` in place of the run, and a merge whose
  tree differs from the tested one runs the gate. `gate_receipts: off` in .sdlc/config turns that off.
  A light merge into an integration tree with a package.json and no node_modules first runs the full set's install-only
  gates (`npm ci`, `pnpm install` and the like) unless a light gate installs itself (T-0742, issue #70); prep and the
  dry run note a light gate that runs an npm script when no gate installs.
  land reads that config from the integration worktree it merges into when one exists (T-0722), else from <root>.

cover (T-0481)
  `cover <integration> --gate CMD...` finds the integration worktree in `git worktree list --porcelain` (none, or no
  --gate, refuses with exit 2), then under <lanes-dir>/merge.lock (default the worktree's parent) runs each --gate at the
  tip through gate_argv and run_logged (logs <lanes-dir>/logs/cover-<run_id>-<k>.log; the first red one stops; a
  vacuous gate is red unless --allow-empty-gate), appends one line to gate-ledger.jsonl there with at, run_id,
  integration, from (the previous entry's `to`, else `git merge-base <integration> HEAD`), to (the tip), gates, rc,
  log (gates and log with no absolute path: tickets.relative_paths, the log as `logs:cover-<run_id>-<k>.log` under
  the lanes dir, T-0662) and merges ([{sha, ticket}] from the first-parent `Merge <branch>: <id>` commits in
  from..to) and, only when a receipt stood in for a gate, reused ([{gate: its number, receipt: its id, and flaky: the tests that passed only alone}]), and commits it there (`git add -f`, message `cover <to7>: rc=<rc>`); the primary checkout is never written. Red prints
  `git bisect start <to> <from> --first-parent` and exits 1; green exits 0.

queue (T-0687)
  `queue` prints the land order of one lanes dir: the `landing` line from <lanes-dir>/merge.lock.holder (MergeLock
  writes it on acquire and removes it on release; a dead pid reads `stale holder` and never blocks a land), then one
  `waiting` line per other live `fanout.py land` process for that lanes dir, oldest first, or `queue: empty`.
  --integration keeps only the waiters for that integration branch. Read only.
sync (T-0654)
  `sync <lane>` brings a running lane level with its integration branch. The lane is a branch or a worktree path from
  `git worktree list --porcelain`; the integration branch is --integration or the `into` of the lane's record
  (lanes.discover: its .lane.json or host record; none refuses with exit 2). Under <lanes-dir>/merge.lock (default the
  integration worktree's parent) merge_generated merges the integration tip into the lane tree: the generated files
  as for land, and a conflict in a path a `hash_bound:` glob matches takes the integration side; when the merge
  touched a hash-bound path, --regen CMD runs in the lane tree and its output under those globs is staged. The merge
  commits as `sync: <integration> <sha7> into <lane branch>`; any other conflict aborts the merge, prints
  `sync conflict: <paths>` (the factory hands them to an L2 builder) and exits 2 with the lane tip and tree as they
  were. Each --gate then runs in the lane tree through gate_argv; red prints `red: <gate> rc=<n>` and exits 1 with the
  merge kept. --paths .agents/,AGENTS.md,.claude/ is the guidance-only form: `git checkout <integration> -- <paths>`
  (a path the integration branch lacks is skipped) and one `sync guidance: <integration> <sha7>` commit, no merge; any
  uncommitted change under those paths refuses (exit 2). A dirty lane, a missing branch or worktree is exit 2. Local
  only: never a push, never main.

Solo first (the default driver). For each ticket, after the lane syncs, `steps.py lane <task dir>` decides
  the lane and appends its record to the task's skips.md (committed with the lane, kept tracked by the close commit): `solo` (ticket level L1 and
  L2 by default) starts the solo agent (agents/solo.md) from a typed brief at the level's model and effort (Claude:
  `SDLC_ROLE=solo claude -p --agent sdlc:solo` at L1 Sonnet high, L2 Opus medium; Codex: `codex_exec.py solo
  L1|L2|L3`, honoring SDLC_BACKEND), both started through `solo_run.py` so each lane's solo session cost lands in
  the ticket's runs.jsonl and the budget and board meter it (T-0226); anything else (`full`, or `lean` after a plan) keeps the headless factory
  running /sdlc:chain. A solo ticket of level L2 or L3 then needs one independent batched verifier: a new
  task-dir verifier result with Verdict pass, from the solo itself or else one fanout runs once
  (`run.sh verifier L2 <task dir>/handoff.md`, or L3 where steps.py verifier-level says so); a missing or non-pass verdict is
  the outcome `verifier fail` or `no verifier result`, with no merge. --lane solo or full forces the choice for
  every ticket (no lane call, no record); --driver CMD overrides everything and skips the lane call. The run
  report lists each ticket's lane. Safety: --max-lanes N (default 4) is the most regular lanes one run may
  hold, and above 16 it also needs --yes-many (a run over the cap refuses with exit 2); --stagger SECS (default
  20, 0 for none) waits between lane starts so a plan limit is not hit by 16 sessions at once; two tickets in
  different lanes whose planned scope overlaps refuse in preflight unless --allow-overlap (the merge-time wait
  below still serializes real overlap). --dry-run prints the cap, the stagger, and each ticket's lane.

run
  Lane specs: <lane>=<id>[,<id>...] is a regular lane (a worktree and a driver per ticket).
  <lane>@<branch>=<id>[,<id>...] is an external lane: <branch> is a local branch an outside agent
  (Codex, say) owns and commits to, registered by an `external_branch: <branch>` line in
  <root>/config (the line tickets.py reads to mint ids above the ones committed there, so a
  branch never joins a run while its ids are unguarded). A spec is split at its last `=` for the
  ids, then at the first `@` for the branch; an empty branch (`alpha@=T-0001`) or no `=`
  (`alpha@x`) refuses with the usage text.
  Preflight (every refusal prints on stderr, exits 2, and creates nothing): the cwd is in a git
  work tree with a commit; --root (default .sdlc, relative to the cwd) lies inside the toplevel,
  and its path relative to the toplevel (rel) is the ticket root in every worktree (handoff, step,
  and filer paths in each worktree use tickets.ticket_dir(root): <root>/tickets under
  `ticket_root: tickets`, else <root>); lane names
  match ^[a-z0-9]+(-[a-z0-9]+)*$ (not `integration`, `logs` or `rolling`, which name the lanes dir's
  own entries); each id is T-NNNN, resolves through tickets.load(tickets.ticket_dir(root)) to exactly one folder whose
  status is not done or dropped, has its handoff committed at the start commit (T-0477: `run`, not
  `prep`, also accepts one that is uncommitted and gitignored, and copies the whole ticket folder into the integration
  and each lane worktree beside .sdlc/config), and appears once across all lanes. An external lane's branch must be registered in <root>/config (else the
  refusal names the `external_branch: <branch>` line and that file), refs/heads/<branch> must
  resolve to a commit, the branch must not be the integration branch or any <integration>-<lane>
  of this run, and no two lanes may name one branch; its ids resolve through
  tickets.branch_tickets(root, <branch>) (read from git objects, so a ticket may exist only on
  that branch; a missing one refuses with `<id>: no ticket on branch <branch> has this id`) with
  the same one-folder, not-done-or-dropped and once-across-all-lanes checks. The lane-branch and
  lane-dir checks, the branch-name format check, and the handoff-at-start check below are for
  regular lanes only (an external ticket's handoff was read from its branch).
  The integration branch is --integration or fanout/<YYYY-MM-DD>; lane branches
  are <integration>-<lane> (a slash form would collide with the integration ref). --lanes-dir
  (relative to the cwd) defaults to <worktree root>/fanout, the root from wtroot.py: the sibling <main checkout
  parent>/<name>.wt (T-0563; from the main checkout, not a lane, so a fanout started in a lane never nests),
  outside the toplevel, so it needs no ignore check. The lanes dir is never the toplevel itself; inside the toplevel
  (a worktree_root: line or an explicit --lanes-dir there) it must be gitignored: `git check-ignore -q
  <its path relative to the toplevel>/x` run from the main checkout must pass, else it refuses naming that path to add
  to .gitignore. A lanes dir outside the toplevel needs no ignore check. It refuses when a lane branch,
  <lanes-dir>/<lane> or <lanes-dir>/integration exists, or when the integration branch is
  checked out in some worktree.
  --dry-run prints the plan (base sha, integration branch, per lane its branch, worktree and
  tickets, the gates, the driver, the close command) and exits 0, creating nothing; an external
  lane prints `lane <name>: external branch <branch> (registered; no worktree, no driver)`.
  After the lanes it prints the planned-scope overlap: the allow-list paths of each ticket's
  step-<n>/handoff.md scope criteria (the grep -vxF/-vxE/-vE forms `steps.py widen` reads), one
  `overlap (planned scope): <laneA> <idA> and <laneB> <idB>: <paths>` line per intersecting pair
  of tickets in different lanes, else `overlap (planned scope): none`, and one
  `overlap (planned scope): not planned, checked at merge time: <ids>` line for tickets with no
  such scope (unplanned, or in an external lane).
  Setup, sequential: create the integration branch at --base (default HEAD) unless it exists
  (then reuse it; --base is ignored); touch <lanes-dir>/merge.lock; `git worktree add
  <lanes-dir>/integration <integration>`; per regular lane lanes.open_lane (kind fanout, the
  lane's ticket ids with the claim check off, base and into <integration>, path <lanes-dir>/<lane>,
  branch <lane branch>), which writes the lane's .lane.json and picks its port (an
  external lane gets no worktree and no branch); make <lanes-dir>/logs/. A ticket handoff missing
  in a regular lane worktree removes what this run created and exits 2 (the .sdlc/ trail must be
  committed).
  Then one thread per lane. A lane walks its tickets in order and stops at its first outcome
  other than `merged`; every later ticket is `skipped`. Per ticket of a regular lane:
    1. sync, under the lock: `git merge --ff --no-edit <integration>` in the lane worktree;
       a conflict is aborted (`sync conflict`). Under the lock so a lane never picks up a merge
       whose gates are still running.
    2. driver, outside the lock: `bash -c <driver>`, cwd the lane worktree, stdin /dev/null,
       output to <lanes-dir>/logs/<lane>-<id>.log, env FANOUT_LANE, FANOUT_TICKET, FANOUT_SLUG,
       FANOUT_HANDOFF (absolute, in the ticket folder), FANOUT_ROOT (absolute lane root), FANOUT_INTEGRATION,
       FANOUT_PLUGIN_ROOT, SDLC_HEADLESS=1 (hooks/block-background.sh denies Bash and Agent run_in_background),
       SDLC_ROLE=factory (hooks/block-publish.sh blocks git push, gh writes, and package publishing
       in the Claude sessions the driver launches),
       and BASH_DEFAULT_TIMEOUT_MS=BASH_MAX_TIMEOUT_MS=3600000 as bench.sh sets them. Default: a headless factory (on Claude needs SDLC_CLAUDE_EXEC=1; claude -p --agent sdlc:factory, Opus
       medium) told to run /sdlc:chain on the handoff unattended, skip the file stage (no
       filer, no ticket close), and never commit, push, or publish. --driver replaces it (stubs,
       tests). After the driver returns, whatever its rc and before step 3 or any lane commit,
       `bash reap-tmp-worktrees.sh` runs on the main checkout and on the lane worktree (exit code ignored): it removes
       each <worktree root>/tmp/<role>-<pid> prefix (and a legacy .claude/worktrees/tmp or <lane>/.worktrees/tmp one) whose owner pid is dead, which the lane's last
       role run leaves when SIGKILLed, since no later run.sh in the lane would reap it; one that holds a foreign, locked, used or unsaved checkout stays (T-1283). Non-zero exit: the lane's step dirs are checked for an inherited-red step as in
       step 3, giving `inherited red: step-<n>: <tests> (driver rc=<n>)`; with none, the outcome
       stays `driver failed rc=<n>`. On step 2 (driver non-zero exit) and on any outcome
       other than `merged`, a dirty lane tree is committed as `wip(<id>): <outcome>` on the
       lane branch only. It is never merged, and the report's Commit cell shows `wip <sha>`.
       A lane tree already dirty before a ticket's sync is committed as
       `wip(<id>): dirty before sync` on the lane branch, and that ticket stops with the outcome
       `dirty before sync`: no sync, driver, lane commit, or merge.
    3. inherited red: each <rel>/<slug>/step-<n>/ dir in the lane worktree (numeric order; a
       step-<n>.superseded-<k> dir never counts) goes through steps.next_action; at the first
       whose action is `inherited` (a builder Status or newer verifier Verdict
       `inherited red: <tests>`, a gate already red at the pre-build HEAD) the outcome is
       `inherited red: step-<n>: <tests>`, the tests read from the verifier's Verdict line when
       the verifier reported the inherited red, else from the builder result's Status line. No lane commit, merge, or close; as for any stop,
       the lane tree is WIP-committed on the lane branch and kept there for inspection. A step printing `lane red`
       (an earlier step of the lane committed the red, T-0766) is not this outcome: the lane's /chain replans, and a
       gate still red stops the lane at the merge gate.
    4. commit in the lane: `git add -A` minus run artifacts (*.log, .run.lock, *.running; LANE_ADD), `git commit -m "<id>: <title>"`; nothing staged:
       `no changes` (no merge, no close).
    5. first, outside the lock, the overlap wait: lanes rank by their position in the spec list,
       and the ticket's paths (`git diff --name-only <integration>...<ref>`, ref the lane branch,
       or refs/heads/<branch> for an external lane) are compared with the pending paths of each
       earlier lane that has not finished: a regular lane's working tree against its merge base
       with the integration branch plus its untracked files, an external lane's
       `<integration>...refs/heads/<branch>` (every such read passes --no-optional-locks, so it
       never takes that lane's index.lock; a failed read counts as no paths). While any overlap
       remains the ticket waits, rechecking on each ticket outcome, each lane finishing, or every
       2 s, and prints `waiting for lane <other> (overlap: <paths, sorted>)` each time the lane or
       path set changes. A lane waits only for an earlier lane, so no wait cycle can form, and an
       overlapping lane merges after the lane it overlaps. Limit: an overlap first visible after
       the later lane has started its merge is not reordered. Then
       under an exclusive fcntl.flock on <lanes-dir>/merge.lock, in the integration worktree:
       uncommitted tracked changes there refuse the ticket first (`integration dirty: <first path>`;
       no merge, reset, or gate runs, so the edit survives), except that when every one is a file
       `tickets.py roadmap` regenerates or notes.md (as `tickets.py new` or `roadmap` leave them),
       they are committed as one `bookkeeping: <paths>` commit and the land goes on (#80); then the paths of
       `git diff --name-only HEAD...<ref>` join the lane's merged paths (the report's Overlap
       lines), then
       `git merge --no-ff -m "Merge <lane branch>: <id>" <lane branch>` through merge_generated (a
       conflict only in the generated roadmap, router and mailbox files (a typed repo's root AGENTS.md routes block too, the text outside it is merged) or notes.md is resolved, and
       `tickets.py roadmap` regenerates them in the merge commit; any other conflict is aborted:
       `merge conflict`); each --gate in order via bash -c, run through
       `gate_lock.py run --name <lane>/<id> --` (T-0303, T-0409: the machine-wide weighted
       FIFO admission, built-in capacity 3 browser jobs and max(6, min(CPUs // 2, RAM GB // 4)) compute units
       (T-0880), with one default need kept for gates that declare a short `--expect` (T-0881);
       `SDLC_GATE_SLOTS=0` or --no-gate-lock runs the gate
       bare; T-0456: a cheap gate (a command with `check.py` or `check-packaging.py` as a word, or
       `claude_roles.py`/`codex_roles.py generate --check`) asks for `--need compute_units=1` and `--expect 2m`
       (T-0881: a short job may take the lock's room kept for short jobs), so it is admitted
       next to heavy browser jobs, and `--gate-need [PREFIX::]RES=N[,RES=N...]` (repeatable; the first spec
       whose PREFIX starts the gate wins, no PREFIX matches every gate) sets any gate's need; `SDLC_GATE_TIMEOUT=SECS`
       passes `--timeout SECS` to the lock. A wait past the lock's timeout is gate rc 3 with the `gate_lock: timeout`
       line in the log: the command never ran, so it is never `red`; the gate is run once more, and a second
       timeout resets the merge and ends the ticket as `gate waited <N> s for a slot, not run: <gate>`; a command
       that itself exits 3 stays `red: <gate> rc=3`), output to
       logs/gate-<lane>-<id>-<k>-a<n>.log (<k> numbers the gates, a<n> the attempts: n is 1 plus
       the highest attempt already logged for that gate, so it grows on each rerun); the first red one runs `git reset --hard <pre-merge HEAD>`
       (`red: <gate> rc=<n> (log <path>)`, then `: <last failure line>` when the log has one; T-0768). All green: copy the lane's <rel>/<slug>/ in when the integration
       tree tracks nothing there (a gitignored trail), copy the lane's records dir into the
       integration runtime records dir (copy_lane_records), run `tickets.py --root <rel> close <slug>` there (with
       --rewrite-refs when given: in numbered mode, files outside the ticket folder that cite
       <rel>/NNNN-<slug> are rewritten to <rel>/.NNNN-<slug>), and commit `close <id>`
       (`merged`), staging <rel> plus every path outside it that the close changed (a
       `git status --porcelain` snapshot before and after; never the whole worktree); the closed
       folder's files other than handoff.md, what it tracked before the merge, and a skips.md the merge tracked are copied into
       its runtime records dir and untracked by that commit, then mirrored into the main checkout; a close
       refusal gives `merged, close refused: <first line>` (without --rewrite-refs, a refusal
       naming that flag adds `; fanout.py run --rewrite-refs rewrites them`) and the merge stands.
  Per ticket of an external lane: no pre-sync wip, no sync, no driver (so no driver log), and no
  lane commit; straight to step 5, sharing its code: the overlap wait, then under the lock the
  integration-dirty refusal and the merged-paths record, then
  `git merge --no-ff -m "Merge <branch>: <id>" refs/heads/<branch>` through merge_generated (a
  conflict outside the generated files is aborted: `merge conflict`, and the outside agent merges the integration branch on
  their side before a rerun). When HEAD is unchanged after the merge (the branch was already
  merged, as for the second ticket on one branch or a resume) the gates are skipped; else they run
  as above, the first red one resetting to the pre-merge commit. There is no lane dir, so nothing
  is copied in: the ticket folder came in with the merge. Then the same close and `close <id>`
  commit. The outside branch is never written (no sync merge onto it, no ref update, no wip
  commit), and a stopped external lane leaves nothing to inspect but the report.
  Run id: each non-dry run mints ctx run_id `fanout-<12 hex>` (uuid4), never read from
  SDLC_ATTEMPT_ID: run_lifecycle.py sets that only for a run.sh role process, a fanout run is not a
  role attempt (the roles its driver launches record their own attempt_id), and a fanout run inside
  a role would inherit the role's id, so two runs, or a run and its resume, would share it.
  Prints `[<run_id>] [<lane>] <id> <event>` lines as they happen and appends each, under the
  print lock, to <lanes-dir>/logs/fanout.log (append-only: earlier runs' lines survive a resume).
  Driver logs are overwritten; gate logs are never overwritten, one file per attempt. Each output line is written as
  `[<run_id>] <line>` (a last line without a newline too); driver and gate env carry
  FANOUT_RUN_ID=<run_id>. Writes <lanes-dir>/report.md
  (| Lane | Ticket | Outcome | Commit |, a `- Run: <run_id>` line, the integration branch and its tip, the worktree paths,
  an external lane's `- Lane <name>: external branch <branch> at <sha>` line (each value in
  backticks, the full sha of the branch tip), the gates or that none were given, the `- Logs:`
  line, then one ``- Overlap: `<a>` and `<b>`: `<f1>`, `<f2>` `` line per lane pair a before b in
  spec order whose merged paths (step 5) intersect, the shared paths sorted, or the single line
  `- Overlap: none`) and prints it.
  A landed lane (`land`) lists every ticket landed so far in the lanes dir except one whose recorded worktree is gone and whose branch
  is an ancestor of the integration branch, or whose branch was deleted and whose journal merge commit is (`lanes.landed_and_gone`,
  T-0777, T-0784): it is closed, so it is no row and no overlap.
  An external lane's Commit cell is the merge commit when the merge made one, the integration HEAD (the previous `close` commit) when it merged nothing new, else the branch tip's sha7.
  Exit 0 only when every ticket is `merged`, else 1; 2 for a refusal. checkout, switch, reset and
  commit run only inside the lanes dir; nothing is pushed.
  Lane lifecycle (T-0452, through lanes.py; docs/specs/sdlc/lane-lifecycle.md). Sweep at start: after preflight
  and the overlap refusal, before setup, `lanes.sweep(apply=True)` from the toplevel removes every retired lane's tree
  and prints each result line as `lanes sweep: <line>`; `lane_sweep: off` in .sdlc/config skips it, and a sweep error
  prints and never blocks the run (a refusal, exit 2, still creates and removes nothing). Open: each regular lane is
  opened through lanes.open_lane as in setup above; the integration tree is a plain worktree beside merge.lock and
  logs/, which lanes.py reads as a fanout integration lane. Port: when `lane_ports:` gives the lane a port, the driver
  and each gate of that lane's tickets get SDLC_LANE_PORT=<port>; otherwise an inherited SDLC_LANE_PORT is removed.
  Close: after every lane thread has joined (never inside a lane thread), a lane whose every ticket is `merged` is
  closed with lanes.close_lane, which writes refs/archive/<UTC date>/<lane branch> before it removes the tree and the
  branch; report.md gets `- <close message first line>` (as `- closed alpha (ancestor)`). A stopped lane, or a close
  that refuses, stays (tree and WIP commit kept) with `- lane still open: <path> (<outcome>)`, the lane's first
  non-`merged` outcome or the close outcome. The integration tree stays: `- lane still open: <integ dir>
  (integration: stays until main contains <integration>)`. These lines follow the Overlap lines and print with the
  report. lanes.open_lane takes its flock at <lanes root>/lanes.lock (default the sibling <main checkout>.wt, outside
  the repo; a lanes root inside the repo must be gitignored even with an outside --lanes-dir).

selftest
  A throwaway repo in a temp dir, a stub driver, two lanes: proves three merges, a red gate's
  merge reset, main untouched, closes on the integration branch, the pre-ticket sync, a lane
  stopping at its first failure, board.py --lanes listing both lanes, and that --dry-run and
  the refusals create nothing. A numbered-mode repo with docs/spec.md citing the ticket folder
  proves that without --rewrite-refs the close is refused (naming the flag) and the ticket stays
  open, that with it the ticket closes to .0001-x and the `close <id>` commit carries the
  rewritten docs/spec.md, the integration worktree stays clean either way, and the dry-run
  close: line matches each mode. An inherited-red repo (case 5) proves that a step-1 builder
  Status `inherited red: test_a` gives the outcome `inherited red: step-1: test_a`, no merge on
  the integration branch, the ticket still ready, the next ticket skipped, and the step file
  kept in the lane's `wip(T-0001): inherited red: ...` commit, not merged; its negative control,
  a builder Status `done`, gives `merged`. A variant with builder Status `done` and a newer
  verifier Verdict `inherited red: test_v` proves the outcome names the verifier's tests,
  `inherited red: step-1: test_v`, not `done`.
  A full stub-driver run in the default lanes dir under the sibling <name>.wt/fanout (case 6) proves lane
  commits `<id>: <title>`, merges and closes, with `git status` in the main tree left clean and nothing ignored there.
  A one-lane case (case 7) with a driver that writes a file and exits 3
  proves the stopped lane is WIP-committed: a clean lane tree, a `wip(T-0001): driver failed
  rc=3` tip holding the file, not merged into the integration branch, integration and main at
  the fixture commit, and a `wip <sha7>` Commit cell in the report.
  A dirty-sync case (case 8), one lane `alpha=T-0001,T-0002` with the stub driver and a gate that
  writes dirty.txt into the lane tree, proves that T-0001 merges, T-0002 stops with the outcome
  `dirty before sync` and a `wip <sha7>` Commit cell, the lane tip is
  `wip(T-0002): dirty before sync` and not an ancestor of the integration branch, the integration
  branch holds T-0001.txt but not dirty.txt, T-0002 stays ready there, and main is untouched; its
  negative control, the same run with no gate, merges both tickets with no `wip(` lane tip.
  A resume case (case 9), one lane `alpha=T-0001` with a driver that exits 3 on the first run,
  then its worktrees and lane branch removed and a rerun on the reused integration branch where
  the driver succeeds, proves logs/fanout.log keeps the first run's `driver failed rc=3` line and
  holds the second run's `merged` line under two distinct `fanout-<12 hex>` ids, that every line
  of the second run's lane and gate logs starts with its id, that the driver saw FANOUT_RUN_ID,
  and that report.md names the id.
  A gate retry case (case 10), one lane `alpha=T-0001` with a gate red until a marker exists, a red
  first run, then worktrees and lane branch removed and a green rerun, proves the first attempt's
  output survives in gate-alpha-T-0001-1-a1.log and the second lands in gate-alpha-T-0001-1-a2.log.
  An external lane case (case 12), a repo whose .sdlc/config registers `external_branch: ext`
  (committed on main) and a branch `ext` made by `checkout -b` holding .sdlc/b (T-0002) and
  .sdlc/c (T-0003), each with a handoff and a filer-L1.md, plus a file: a mixed run
  `alpha@ext=T-0002,T-0003 beta=T-0001` with the stub driver and `--gate true` exits 0, merges
  both lanes (two merge commits on the integration branch), closes a, b and c there, leaves the
  ext tip and main unchanged, creates no <integration>-alpha ref and no <lanes-dir>/alpha dir,
  writes no alpha-T-0002.log driver log, one gate-alpha-T-0002-1-a1.log and no gate log for
  T-0003, and report.md holds the external lane line and every row; `--dry-run` prints the plan
  line and creates nothing. Negative control: the same lane with the config line absent exits 2
  naming `external_branch: ext` and .sdlc/config, with no fanout/* branch and no lanes dir.
  Refusals, each exit 2 creating nothing: `alpha@=T-0002`, `alpha@ext`, a registered name with
  no local ref, one branch in two lanes, an id absent on the branch, and the branch as the
  integration branch. A `--gate false` run reports `red: false rc=1` and leaves the integration
  branch at its base and ext unchanged.
  An overlap case (case 13), a repo with a root shared.txt (`top`, 20 `mid <n>` lines, `bottom`)
  and a stub driver per ticket: alpha (T-0001) rewrites line 1 to `top alpha` and holds until
  fanout.log shows `[beta] T-0002 waiting for lane alpha (overlap: shared.txt)`; beta (T-0002)
  holds until alpha's shared.txt starts with `top alpha`, then rewrites the last line to
  `bottom beta`. The run `alpha=T-0001 beta=T-0002` exits 0 with both merged, alpha's merge
  before beta's on the integration branch, the waiting line in fanout.log, the report line
  ``- Overlap: `alpha` and `beta`: `shared.txt` ``, and both edits in the merged shared.txt.
  Without the wait alpha's driver times out and the case is red. Negative control: the same
  shape with the stub driver (disjoint lanes) merges both, reports `- Overlap: none`, and logs
  no `waiting for lane` line.
  A planned-scope case (case 14): tickets a T-0001 (step-1 scope `grep -vxF -e shared.txt -e a.txt`),
  b T-0002 (`grep -vxE "shared\\.txt|b\\.txt"`), c T-0003 (no step dir) and d T-0004
  (`grep -vxF -e b.txt`). `--dry-run alpha=T-0001 beta=T-0002,T-0003` prints the alpha/beta
  shared.txt pair line and the not-planned line for T-0003; negative control
  `--dry-run alpha=T-0001 beta=T-0004` prints `overlap (planned scope): none` and no pair line.
  Neither creates a branch, worktree or lanes dir.
  A gate lock case (case 21, T-0303): every selftest run gets a private TMPDIR and SDLC_GATE_DIR (so a
  private state root) and no other SDLC_GATE_* variables, so all cases run their gates through gate_lock.py. The probe gate
  prints SDLC_GATE_WORKERS and SDLC_GATE_LOCK_HELD and the output of `gate_lock.py context --json`. The gate log of a
  default run shows 3 workers, the marker set and `alpha/T-0001` as the grant's name; SDLC_GATE_SLOTS=3 gives 2
  workers (6 // 3); the same run with --no-gate-lock, and with SDLC_GATE_SLOTS=0, shows neither and no holder.
  A gate weight and timeout case (case 21b, T-0456): the probe gate of a cheap command (`check.py`) sees 1 worker, a gate
  that is not cheap 3, `--gate-need compute_units=2` gives 2 to every gate (cheap or not), `--gate-need 'sh -c::compute_units=4'`
  gives 4 to a gate starting `sh -c` and `zzz::compute_units=4` leaves 3 to a gate it does not match, and a bad spec is refused
  with exit 2. With a peer holding 5 of the 6 compute units, a cheap gate merges at once while a default gate with
  SDLC_GATE_TIMEOUT=1 runs twice (logs a1 and a2) and ends as `gate waited 1 s for a slot, not run: ...` (exit 1, no `red:`,
  the integration tip back at its pre-merge commit); a peer that lets go after the first timeout lets the retry run and merge.
  Negative control: a gate command that exits 3 itself is `red: exit 3 rc=3`. Each rule was also observed red in a mutant copy
  (cheap need empty, timeout never detected, no retry, prefix ignored).
  A prep case (case 22, T-0285): three tickets (sizes L1, L2, and the alias of L1) in two lanes print one lane line each, the T-0001 dispatch JSON
  (name T-0001-solo, sdlc:solo-L1, sonnet, isolation worktree, branch worktree-T-0001-solo, the brief carrying
  `T-0001: Ticket t1` and no "Never commit"), a level L2 verifier command against the worktree and none for level L1, a land
  command per ticket with the base sha and the gate, and create no branch, worktree, lanes dir or file; SDLC_HEADLESS=1
  gives run_in_background false; `--lane full` prints the tree and sync commands, a `Tree:` line and no JSON; a ticket at
  80 percent of its budget prints `budget gate: budget.py ack`, no dispatch, and exits 4 while the other ticket still
  dispatches. Parity: for a planned-scope overlap, an uncommitted handoff, `--max-lanes 1` with two lanes, one id in two
  lanes and an unknown id, `run` and `prep` both exit 2 with the same stderr and create nothing; `--allow-overlap`
  lets prep print the plan; host-owned `.claude/worktrees/` not gitignored exits 2 naming it. A land case (case 23, T-0285):
  branches worktree-T-0001-solo and worktree-T-0003-solo, each with one commit, land through a green gate to `merged`
  on a reused integration worktree (two merge commits, `close <id>` commits, status done, a solo lane in skips.md,
  main untouched and clean, the report listing both tickets with `Lane for` and the level line); a red gate resets the
  merge (`red: false rc=1`, tip unchanged, ticket still ready); `Ran 0 tests` is `gate vacuous` and --allow-empty-gate
  merges it; a branch with no commits is `no changes`; a size L2 ticket with no verifier result, then a failing one, is
  refused and with a passing one merges; a missing branch, a branch naming no ticket and the integration branch refuse
  with exit 2. Case 24 (T-0285): a `--driver true` stub that commits nothing gives `no changes`.
  Reuse (T-0689): `prep` and `land` take an integration branch already checked out in a worktree other than the main
  checkout (as `lanes.py open --kind integration` leaves it) as the integration worktree: prep prints `integration worktree:
  <path> (reused)`, land merges there, merge.lock stays under the lanes dir; a branch checked out in the main checkout, and
  `run`, still refuse. Case 23 reuse proves it (red with the change reverted) and the main-checkout refusal.
  A lane lifecycle case (case 29, T-0452): a fixture whose .sdlc/config has `lane_ports: 47400-47499` and
  `lane_min_age_hours: 0`, holding a plugin lane T-0003-pre made with `lanes.py open` and merged into main, runs
  `alpha=T-0001 beta=T-0002` with a driver that writes $SDLC_LANE_PORT to a file and exits 3 for T-0002, and a gate
  that logs it. It proves alpha's tree and branch are gone with a refs/archive/<UTC date>/<integration>-alpha ref at
  its tip and `- closed alpha (ancestor)` in the report; beta's tree and branch remain with `lane still open: <beta
  path> (driver failed rc=3)`; the driver and gate saw the lane record's port, inside the range; the run start closed
  the pre lane (its ticket is done), its branch kept, logged as `lanes sweep: closed`. Control: the same fixture with `lane_sweep: off` leaves the pre lane
  open and prints no `lanes sweep:` line. Cases that read a merged lane's tree or branch after a run (1, 6, 8, 12,
  15) read it on the integration branch or at its archive ref, since the run closed the lane.
  Case 28 (settle archive): integration trees at <lanes dir>/<n>/integration beside merge.lock and logs/, as fanout
  makes them; after settle the trees and branches are gone and refs/archive/<UTC date>/fanout/ff and .../fanout/hand
  exist; a diverged branch exits 2 and is kept; a tree outside a lanes dir is kept with `lane still open` and exit 1.
  Case 30 (host record): prep writes <lanes root>/host/T-0001-solo.lane.json (kind host, ticket T-0001); a land from
  a host-owned worktree under .claude/worktrees/agent-x rebinds it to agent-x.lane.json. Case 30b (T-0740): a host
  worktree solo that left its change uncommitted and its report at the worktree copy: the brief asks for no commit,
  `dispatch.py record --agent-id` copies the report, and land commits `<id>: <title>`, merges, and carries the report.
  Case 23 (T-0758): the printed `land worktree-<id>-solo --ticket <id>` lands the host branch worktree-agent-<agent_id> (via its
  rebound host lane record); with no record naming it, or two, the land is refused naming the worktree-agent-* branches
  and the dispatch.py record --agent-id step, and a sibling's branch (cut from main, so holding every open ticket) is never landed.
  Case 31 (roll scratch): after a merged
  roll and after a refused one, <lanes-dir>/rolling is absent and `git worktree list` names no rolling tree. Case 32
  (full lane close): a tree made with prep's printed `lanes.py open` line for two tickets stays after the first land
  and, after the land of its last ticket, is gone with an archive ref and its branch deleted. Case 32b (T-0721): both
  tickets commit before the first land, so the second land closes T-0002 (`commits carried by merge <sha>`) and the lane.
  Case 32c (T-0737): only T-0001 commits; after its land the T-0002 land stays `no changes` and T-0002 stays open,
  because no commit the carried merge brought names T-0002.
  Case 34 (T-0481, light gate class): config `merge_gate: light` and `light_scope: src/components/** src/registry.ts`, a
  solo lane touching only src/components/x/a.txt and src/registry.ts landed with `--gate false --light-gate true` merges
  with `"gate": "light"` in land.jsonl and `gate: light` in the ticket's ## Outcome; the same lane also touching README.md is
  `red: false rc=1`; land_command emits --light-gate; settle --require-covered exits 2 before cover and 0 after it,
  cover writing one committed ledger entry naming T-0001; without the declaration a land with no --light-gate is
  `red: false rc=1` and one with it exits 2; a red cover prints the bisect line.
"""
import argparse, contextlib, datetime, fcntl, json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, threading, time, types, uuid

import tickets  # same scripts/ dir: the only front matter parser
import steps  # same scripts/ dir: next_action and section read step results
import order  # same scripts/ dir: newest result file of a role
import roots  # same scripts/ dir: the file with the project settings (T-1336)
import results  # same scripts/ dir: checked_verdict, the verdict a land acts on (T-1187)
import wtroot  # same scripts/ dir: the worktree root under the main checkout (T-0550)
import lanes  # same scripts/ dir: the lane lifecycle (open, close, sweep)
from lane_shared import ticket_notes
import plugin_min  # same scripts/ dir: the stale-install warning (T-0679) and refusal (T-0808)
import shards  # same scripts/ dir: the selftest cases as check.sh shard jobs (T-0860)
import gate_receipt  # same scripts/ dir: a green run that covers the merged tree (T-1269)
from gate_receipt import INSTALL_WORDS, VACUOUS_GATE

SCRIPTS = pathlib.Path(__file__).resolve().parent
PLUGIN = SCRIPTS.parent
LANE_RE = re.compile(r'[a-z0-9]+(-[a-z0-9]+)*')
RESERVED = ('integration', 'logs', 'rolling')  # the lanes dir's own entries
ENV = {k: v for k, v in os.environ.items() if k not in tickets.GIT_ENV_DROP}
# No auto gc or maintenance while lanes write refs and objects concurrently.
GIT_CFG = ('-c', 'gc.auto=0', '-c', 'maintenance.auto=false')
TIMEOUT_MS = '3600000'
PROMPT = ('Run /sdlc:chain {handoff} unattended. No person is present: never ask the user and '
          'never use AskUserQuestion; where a step would ask, take its recommended option and go on. '
          'Skip the file stage: run no filer and no tickets.py close, because /fanout closes the ticket on the '
          'integration branch after the merge. '
          'Never commit, push, or publish: fanout.py commits this lane when you finish.')


# Solo levels (agents/solo.md): ticket level -> (Claude model, Claude effort, Codex level). The Codex agents are
# sdlc-solo-l1..l3 from adapters/codex/models.json. check.py guards that solo.md and these agree.
SOLO_TIERS = {'L1': ('sonnet', 'high', 'L1'), 'L2': ('opus', 'medium', 'L2'), 'L3': ('opus', 'high', 'L3')}
SOLO_VERIFIED = ('L2', 'L3')  # the solo levels that need one independent batched verifier before the merge
SOLO_VERIFIER = 'L2'  # the default level of a solo ticket's batched verifier (T-0356); solo_verifier raises it to L3


def solo_verifier(handoff):
    """The level of a solo ticket's one batched verifier, read from its handoff.md (steps.ticket_verifier): L2 by
    default, L3 only for a ticket of size L4 or L5, a merge or security ticket, or one whose criteria pin an exact
    label or string. Off the Claude host it stays L3: the replay behind T-0356 measured the Claude levels only.
    The independence rule is the dispatch family rule (a Sonnet solo gets an Opus L2 verifier), not the level."""
    if os.environ.get('SDLC_BACKEND', 'claude') != 'claude':
        return 'L3'
    try:
        return steps.ticket_verifier(pathlib.Path(handoff).read_text(encoding='utf-8'))[0]
    except OSError:
        return SOLO_VERIFIER
MAX_LANES_DEFAULT, MAX_LANES_HARD, STAGGER_DEFAULT = 4, 16, 20
# A test gate that ran nothing: unittest "Ran 0 tests", pytest "no tests ran" or exit code 5 (nothing collected).
SOLO_PROMPT = ('Brief: deliver ticket {handoff} end to end in this session as the solo agent. Read the ticket and the '
               'files it names, make the smallest change that meets its done criterion, run every check command it '
               'names and after a fix rerun the checks that fix can affect (every check when unsure), keeping any `(red)` control, and report files changed, each check with its outcome, and '
               'anything still open. For a ticket of level L2 or L3 write the handoff\'s ## Acceptance criteria if it has '
               'none, then run the one batched independent verifier agents/solo.md names. No person is present: '
               'never ask the user and never use AskUserQuestion. Never commit, push, open a PR, or publish: '
               'fanout.py commits this lane when you finish and closes the ticket after the merge.')

# Sub-agent lanes (T-0285): the parent factory spawns each solo ticket as a named background sub-agent with
# isolation worktree. The host cuts <name> a host-owned worktree under .claude/worktrees/<name> on branch worktree-<name>.
HOST_WORKTREES = '.claude/worktrees'  # host-owned, not a lanes root
SUBAGENT_BRANCH = re.compile(r'worktree-(T-\d{4})-solo', re.I)
HOST_BRANCH = re.compile(r'worktree-agent-([A-Za-z0-9_-]+)')  # the host's own name for a sub-agent worktree branch
SOLO_SUBAGENT_PROMPT = ('{head}\nHandoff: {handoff}\nArtifacts dir: {artifacts}\n{report}\n{sync}Brief: deliver ticket {handoff} end to end in this session as the solo agent. Read the ticket '
                        'and the files it names, make the smallest change that meets its done criterion, run every '
                        'check command it names and after a fix rerun the checks that fix can affect (every check when unsure), keeping any `(red)` control, and report files changed, each check '
                        'with its outcome, and anything still open. For a ticket of level L2 or L3 write the handoff\'s '
                        '## Acceptance criteria if it has none, end with your report, and say `verify: needed`: the '
                        'parent runs the one batched independent verifier. No person is present: never ask the user '
                        'and never use AskUserQuestion. You work in a host worktree whose sandbox may refuse git and any '
                        'write outside it (T-0740): leave your changes uncommitted (never run git add or git commit), '
                        'fanout.py land commits them as `{id}: {title}` on your branch; write the report to {host_report} '
                        'under your worktree root (the directory you start in), where dispatch.py record and fanout.py '
                        'land read it. The sandbox also refuses a Bash command with a quoted argument: report a criterion that needs that or git as '
                        '`<exact command> not run (host sandbox)`, never rewrite it: a verifier runs it, at any level. '
                        'Never push, open a PR, or publish: fanout.py land merges your branch, runs '
                        'the gates, and closes the ticket.')


class Refuse(Exception):
    """A preflight or setup refusal: the message goes to stderr and run exits 2."""


def git(cwd, *args):
    return subprocess.run(['git', *GIT_CFG, '-C', str(cwd), *args], env=ENV, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True)


def git_out(cwd, *args):
    p = git(cwd, *args)
    if p.returncode:
        raise Refuse(f'git {" ".join(args)} failed: {p.stderr.strip() or p.returncode}')
    return p.stdout.strip()


def git_names(cwd, command, *args, paths=None):
    """Read Git's NUL records without quoting, whitespace stripping or newline translation."""
    data = os.fsencode('\0'.join(paths) + '\0') if paths else None
    p = subprocess.run(['git', *GIT_CFG, '-C', str(cwd), command, '-z', *args], env=ENV,
                       input=data, stdin=None if data else subprocess.DEVNULL, capture_output=True)
    if p.returncode:
        if command == 'check-ignore' and p.returncode == 1:
            return []
        raise Refuse(f'git {command} {" ".join(args)} failed: {os.fsdecode(p.stderr).strip() or p.returncode}')
    return [os.fsdecode(name) for name in p.stdout.split(b'\0') if name]


def first_line(text, default=''):
    lines = [ln.strip() for ln in (text or '').splitlines() if ln.strip()]
    return lines[0] if lines else default


FAIL_LINE = re.compile(r'\bFAIL\b|\bError\b|\berror:|\bnot ok\b|\bexit(?:ed)?(?: code| status| with)?[ =:]+[1-9]|\brc=[1-9]')


def gate_fail_line(text, limit=200):
    """Prefer each failed check_pool job's own output. Other logs keep the last failure line."""
    failed, active, last = {}, None, ''
    for raw in (text or '').splitlines():
        line = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', raw).strip()
        if FAIL_LINE.search(line):
            last = line
        # Both run_logged and lanes finish prefix each line with a bracketed run id.
        body = re.sub(r'^\[[^]]+\] ', '', line).strip()
        header = re.fullmatch(r'== (\S+): (ok|FAIL|not run)', body)
        if header:
            active = header[1] if header[2] == 'FAIL' else None
            if active:
                failed.setdefault(active, '')
        elif re.match(r'check: [0-9]+ of [0-9]+ jobs failed ', body):
            active = None
        elif active and body and (not failed[active] or FAIL_LINE.search(body)):
            failed[active] = body

    def short(line):
        return line if len(line) <= limit else line[:limit - 3] + '...'

    if failed:
        return '; '.join(name + (': ' + short(detail) if detail else '') for name, detail in failed.items())
    return short(last)


LOG_TAIL = 256 * 1024  # T-0966: the bytes of a gate log the verdict checks read, from the end


def log_tail(path, limit=LOG_TAIL):
    """The last `limit` bytes of the file at path as text (errors replaced), so a verdict check on a large gate log never
    holds the whole log in memory. Raises OSError as read_text does."""
    with open(path, 'rb') as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - limit))
        return f.read().decode('utf-8', errors='replace')


def cell(text):
    return ' '.join(str(text).split()).replace('|', '\\|')


def solo_tier(size):
    """The solo level for a ticket size: L1, L2, or L3, a deprecated alias read as its level (tickets.size_level);
    L4, L5, or an unknown size has no solo level: None."""
    level = tickets.size_level(size)
    return level if level in SOLO_TIERS else None


def solo_model_label(tier, backend=None):
    """`<model> <effort>` the solo agent runs at for a level on the backend: the Claude row from SOLO_TIERS, or the
    Codex model and effort of sdlc-solo-l1..l3 read from adapters/codex/models.json (never a hardcoded guess)."""
    backend = backend or os.environ.get('SDLC_BACKEND', 'claude')
    model, effort, level = SOLO_TIERS[solo_tier(tier)]
    if backend == 'codex':
        try:
            model, effort = json.loads((PLUGIN / 'adapters' / 'codex' / 'models.json').read_text())['solo'][level]
        except (OSError, ValueError, KeyError):
            return f'codex {level} (model unreadable)'
    return f'{model} {effort}'


def gate_slots_off():
    """True when SDLC_GATE_SLOTS says no gate lock (0 or below): gates then run bare, as gate_lock.py itself would."""
    try:
        return int(ENV.get('SDLC_GATE_SLOTS') or 1) < 1
    except ValueError:
        return False


# T-0456: a cheap gate (a check script, a generator's --check) asks the gate lock for one compute unit, not the
# default three, so it is admitted next to heavy browser jobs. An explicit --gate-need always wins.
CHEAP_GATE = re.compile(r'(?:^|[\s/;&|(])(?:check|check-packaging)\.py(?:\s|$)|(?:claude|codex)_roles\.py\s+generate\s+--check')
CHEAP_NEED = 'compute_units=1'
CHEAP_EXPECT = '2m'  # a cheap gate declares a short run, so the lock lets it into the room kept for short jobs (T-0881)
LOCK_TIMEOUT = re.compile(r'gate_lock: timeout after (\S+?)s\b')


def split_gate_need(spec):
    """(prefix, need) of one --gate-need `[PREFIX::]RES=N[,RES=N...]`; the prefix '' matches every gate. Raises Refuse."""
    prefix, sep, need = spec.rpartition('::')
    if not re.fullmatch(r'[A-Za-z_]\w*=\d+(?:,[A-Za-z_]\w*=\d+)*', need) or any(
            int(x.split('=')[1]) < 1 for x in need.split(',')):
        raise Refuse(f'--gate-need {spec!r}: want [PREFIX::]RES=N[,RES=N...] with N 1 or more, for example compute_units=1')
    return prefix, need


def gate_need(ctx, gate):
    """The --need text for one gate, or '' for the lock's default: the first --gate-need whose prefix starts the
    gate command, else CHEAP_NEED for a cheap gate, else none."""
    for spec in ctx.get('gate_needs') or []:
        prefix, need = split_gate_need(spec)
        if gate.startswith(prefix):
            return need
    return CHEAP_NEED if CHEAP_GATE.search(gate) else ''


def gate_argv(ctx, lane, t, gate):
    """The argv that runs one --gate command: bash -c, through gate_lock.py run unless the lock is off, with its
    --need (gate_need) and the wait limit SDLC_GATE_TIMEOUT seconds when that is set. With ctx['receipt'] (land --receipt,
    T-1303) the run writes a receipt, with the lock off too."""
    argv = ['bash', '-c', gate]
    keep = ['--receipt'] if ctx.get('receipt') else []  # LAND-RECEIPT
    if keep and not ctx.get('gate_lock'):
        return [sys.executable, str(SCRIPTS / 'gate_lock.py'), 'run', '--slots', '0', *keep, '--', *argv]  # LAND-BARE
    if ctx.get('gate_lock'):
        pre = [sys.executable, str(SCRIPTS / 'gate_lock.py'), 'run', *keep, '--name', f'{lane.name}/{t.id}', '--priority', '1']
        need = gate_need(ctx, gate)
        if need:
            pre += ['--need', need]
        if CHEAP_GATE.search(gate):
            pre += ['--expect', CHEAP_EXPECT]
        try:
            wait = float(ENV.get('SDLC_GATE_TIMEOUT') or 0)
        except ValueError:
            wait = 0
        if wait > 0:
            pre += ['--timeout', f'{wait:g}']
        argv = [*pre, '--', *argv]
    return argv


def receipt_line(gate, got):
    """The line the merge step prints for a gate a receipt stands in for (gate_receipt.reuse, T-1269)."""
    return f"gate reused: {' '.join(gate.split())} (receipt {got['receipt']}, log {got['log']}){flaky_text(got)}"


def flaky_text(got):
    """`: passed with 1 flaky test: <name>` for a receipt that is green only through a rerun (T-1270), else ''."""
    note = gate_receipt.flaky_note(got)
    return f': {note}' if note else ''


def gate_timeout(rc, text):
    """The wait in seconds (text) when a gate run is rc 3 with the lock's `gate_lock: timeout after Ns` line: the
    command never ran, so it is not red. None for any other result, including a command that itself exits 3."""
    m = LOCK_TIMEOUT.search(text) if rc == 3 else None
    return m.group(1) if m else None


def gate_needs_of(a):
    """The validated --gate-need specs of a parsed command line (Refuse on a bad one)."""
    specs = list(getattr(a, 'gate_need', None) or [])
    for spec in specs:
        split_gate_need(spec)
    return specs


def gate_vacuous(rc, text, gate=''):
    """True when a gate's output shows it ran no tests (rc 0 or 5 only: any other failure is plain red)."""
    return rc in (0, 5) and bool(VACUOUS_GATE.search(text) or (rc == 5 and 'pytest' in gate))


def gate_decision(rc, text, gate='', allow=False):
    """(vacuous, effective rc) of one finished gate (T-1195, #520): the one rule landing, cover and settle --forward apply.
    A recognized empty gate (gate_vacuous) counts as 0 when allow (--allow-empty-gate) and as `rc or 1` when not; any
    other code, a genuine failure included, comes back unchanged."""
    if not gate_vacuous(rc, text, gate):
        return False, rc
    return True, 0 if allow else (rc or 1)


def solo_command(handoff_rel, size, backend=None):
    """The shell command that starts the solo agent for one ticket at its size's level, or raises Refuse.

    It starts through scripts/solo_run.py (T-0226), which runs `SDLC_ROLE=solo claude -p --agent sdlc:solo`
    at the level's model and effort (or codex_exec.py solo L1..L3) and appends one `role solo` record with the
    session's cost to the ticket's runs.jsonl, so budget.py and the board meter the lane. SDLC_SELFTEST_RAW_SOLO
    restores the raw unmetered command, which the selftest uses as its negative control."""
    backend = backend or os.environ.get('SDLC_BACKEND', 'claude')
    tier = solo_tier(size)
    if tier is None:
        raise Refuse(f'no solo level for size {size!r}: want L1, L2, or L3')
    model, effort, level = SOLO_TIERS[tier]
    prompt = SOLO_PROMPT.format(handoff=handoff_rel)
    if backend not in ('claude', 'codex'):
        raise Refuse('unknown SDLC_BACKEND: ' + backend)
    if os.environ.get('SDLC_SELFTEST_RAW_SOLO'):
        if backend == 'codex':
            return ' '.join(shlex.quote(x) for x in (sys.executable, str(SCRIPTS / 'codex_exec.py'), 'solo', level, prompt))
        return 'SDLC_ROLE=solo ' + ' '.join(shlex.quote(x) for x in (
            'claude', '-p', '--plugin-dir', str(PLUGIN), '--agent', 'sdlc:solo', '--model', model,
            '--effort', effort, '--dangerously-skip-permissions', '--', prompt))
    task_dir = pathlib.PurePosixPath(handoff_rel).parent.as_posix()
    return ' '.join(shlex.quote(x) for x in (
        sys.executable, str(SCRIPTS / 'solo_run.py'), 'run', '--task-dir', task_dir, '--tier', tier,
        '--backend', backend, '--exec', '--brief', prompt))  # --exec: the headless start of a `run` lane; sub-agent lanes use prep and land (T-0285), the Claude start refuses without SDLC_CLAUDE_EXEC=1 (T-0288, T-0361)


def default_driver(handoff_rel, kind='full', size=None):
    backend = os.environ.get('SDLC_BACKEND', 'claude')
    if kind == 'solo':
        if backend == 'claude' and os.environ.get('SDLC_CLAUDE_EXEC') != '1' and not os.environ.get('SDLC_SELFTEST_RAW_SOLO'):
            raise Refuse('no default claude -p driver: use fanout.py prep and land (sub-agent lanes), --driver CMD, or SDLC_CLAUDE_EXEC=1')
        return solo_command(handoff_rel, size)
    if backend == 'codex':
        return ' '.join(shlex.quote(x) for x in (
            sys.executable, str(SCRIPTS / 'codex_exec.py'), 'factory', 'L1',
            PROMPT.format(handoff=handoff_rel)))
    if backend != 'claude':
        raise Refuse('unknown SDLC_BACKEND: ' + backend)
    if os.environ.get('SDLC_CLAUDE_EXEC') != '1':
        raise Refuse('no default claude -p driver: use fanout.py prep and land (sub-agent lanes), --driver CMD, or SDLC_CLAUDE_EXEC=1')
    return ' '.join(shlex.quote(x) for x in (
        'claude', '-p', '--plugin-dir', str(PLUGIN), '--agent', 'sdlc:factory', '--model', 'opus',
        '--effort', 'medium', '--dangerously-skip-permissions', PROMPT.format(handoff=handoff_rel)))


class Ticket:
    def __init__(self, tid, slug, title, size=''):
        self.id, self.slug, self.title, self.size = tid, slug, title, size


SPEC_FORMS = '<lane>=<id>[,<id>...] or <lane>@<branch>=<id>[,<id>...]'


class Lane:
    def __init__(self, name, tids, external=None):
        self.name, self.tids, self.tickets = name, tids, []
        # external: the registered branch an outside agent owns (<lane>@<branch>=...), else None;
        # an external lane's branch is that branch and its dir stays None (no worktree, no driver)
        self.external, self.tip = external, None  # tip: the external branch's commit at preflight
        self.branch = self.dir = self.port = None  # port: the lane record's port (lane_ports:), else None
        self.results = []  # (ticket id, outcome, commit)
        self.files = set()  # every path this lane brought to a merge (report.md's Overlap lines)
        self.done = False  # set when run_lane returns, under ctx['cond']; a later lane stops waiting on it
        self.gate = None  # the gate class of the last merge_gate_close (T-0481): 'light' or 'full'
        self.wt = None  # land only: the worktree the landed branch was checked out in, for report.md


def branch_clash(name, refs):
    """An existing ref that blocks creating refs/heads/<name>: the same ref, or a directory/file clash."""
    full = 'refs/heads/' + name
    for r in refs:
        if r == full or full.startswith(r + '/') or r.startswith(full + '/'):
            return r
    return None


def norm_tid(x):
    """T-0123, 0123, and 123 are one id: return T-NNNN; anything else comes back unchanged."""
    m = re.fullmatch(r'(?:T-)?(\d{1,4})', x)
    return f'T-{int(m.group(1)):04d}' if m else x


def resolve_lanes_dir(a, cwd, top):
    """The lanes dir (--lanes-dir, else <worktree root>/fanout, the root from wtroot.py: the sibling <main checkout
    parent>/<name>.wt, T-0563, or a worktree_root: line or a bare clone's <bare parent>/lanes, T-0561); inside the
    work tree it must be gitignored."""
    if not a.lanes_dir:
        top = pathlib.Path(wtroot.main_top(top) or top).resolve()
        wt_root = pathlib.Path(wtroot.root(top) or wtroot.default_root(top)).resolve()
    lanes_dir = (cwd / a.lanes_dir).resolve() if a.lanes_dir else wt_root / 'fanout'
    if lanes_dir == top:
        raise Refuse(f'--lanes-dir {lanes_dir} is the work tree toplevel; lanes need their own dir')
    if top in lanes_dir.parents:
        # lanes inside the work tree must be gitignored, or every lane shows up as untracked files
        inner = (wt_root if not a.lanes_dir and top in wt_root.parents else lanes_dir).relative_to(top).as_posix()
        probe, want = f'{inner}/x', f'{inner}/'
        p = git(top, 'check-ignore', '-q', probe)
        if p.returncode == 1:
            what = 'the default lanes dir' if not a.lanes_dir else '--lanes-dir'
            raise Refuse(f'{what} {lanes_dir} is inside the work tree {top} but {want} is not gitignored; '
                         f'add {want} to .gitignore, or pass --lanes-dir outside the repo')
        if p.returncode:
            raise Refuse(f'git check-ignore {probe} failed: {p.stderr.strip() or p.returncode}')
    return lanes_dir


def preflight(a, copy_ignored=False, reuse_integ=False):
    """Every check before any write. Returns the run context; raises Refuse. copy_ignored (run only, T-0477):
    an uncommitted ticket folder that git ignores is not refused; ctx['copy_dirs'] names the ones to copy.
    reuse_integ (prep only, T-0689): an integration branch checked out in a worktree other than the main checkout
    is reused as integ_dir (ctx['integ_reused']) instead of refused."""
    cwd = pathlib.Path.cwd()
    p = git(cwd, 'rev-parse', '--is-inside-work-tree')
    if p.returncode or p.stdout.strip() != 'true':
        raise Refuse('not a git repo: run fanout.py inside a git work tree with a commit')
    if git(cwd, 'rev-parse', '--verify', '-q', 'HEAD').returncode:
        raise Refuse('git repo has no commit: commit first')
    top = pathlib.Path(git_out(cwd, 'rev-parse', '--show-toplevel')).resolve()
    root = (cwd / a.root).resolve()
    try:
        rel = root.relative_to(top)
    except ValueError:
        raise Refuse(f'--root {a.root} is {root}, outside the git toplevel {top}')
    if not roots.in_use(root):
        raise Refuse(f'--root {a.root}: {root} is not a dir')

    try:
        tdir = tickets.ticket_dir(root)
        ts = tickets.load(tdir)
    except tickets.Fail as e:
        raise Refuse(str(e))
    except (OSError, UnicodeDecodeError) as e:
        raise Refuse(f'{root}: cannot read tickets: {e}')
    trel = tdir.relative_to(top)
    registered = tickets.external_branches(root)
    lanes, seen, errs = [], {}, []
    for spec in a.lanes:
        left, eq, ids = spec.rpartition('=')
        name, at, ext = left.partition('@')
        tids = [norm_tid(x.strip()) for x in ids.split(',') if x.strip()]
        if not eq or not tids or (at and not ext):
            errs.append(f'{spec!r}: want {SPEC_FORMS}')
            continue
        if not LANE_RE.fullmatch(name):
            errs.append(f'lane {name!r} must match ^[a-z0-9]+(-[a-z0-9]+)*$')
        elif name in RESERVED:
            errs.append(f'lane {name!r} is reserved (the lanes dir holds {", ".join(RESERVED)})')
        elif any(x.name == name for x in lanes):
            errs.append(f'lane {name!r} is given twice')
        lane = Lane(name, tids, ext or None)
        lanes.append(lane)
        pool = ts
        if lane.external:
            # an external lane's tickets may exist only on its branch: read them from git objects there
            pool = None
            other = next((x.name for x in lanes[:-1] if x.external == ext), None)
            if other:
                errs.append(f'branch {ext} is named by lane {other} and lane {name}; a branch runs in one lane only')
            p = git(cwd, 'rev-parse', '-q', '--verify', f'refs/heads/{ext}^{{commit}}')
            if ext not in registered:
                errs.append(f'lane {name}: branch {ext} is not registered; an external lane needs the line '
                            f'`external_branch: {ext}` in {roots.settings_path(root)}')
            elif p.returncode:
                errs.append(f'lane {name}: external branch {ext} is registered but refs/heads/{ext} is not a '
                            f'local branch with a commit')
            else:
                lane.tip = p.stdout.strip()
                pool = tickets.branch_tickets(root, ext)
        for tid in tids:
            if not tickets.ID_RE.fullmatch(tid):
                errs.append(f'{name}: {tid!r} is not a ticket id like T-0001')
                continue
            if tid in seen:
                errs.append(f'{tid} appears in lane {seen[tid]} and lane {name}; a ticket runs in one lane only')
                continue
            seen[tid] = name
            if pool is None:  # the branch itself was refused above
                continue
            hits = [(s, m) for s, m in pool if m.get('id') == tid]
            if not hits:
                errs.append(f'{tid}: no ticket on branch {ext} has this id' if lane.external
                            else f'{tid}: no ticket under {tdir} has this id')
            elif len(hits) > 1:
                errs.append(f'{tid}: {len(hits)} folders share this id ({", ".join(s for s, _ in hits)})')
            elif hits[0][1].get('status') in ('done', 'dropped'):
                errs.append(f'{tid} ({hits[0][0]}): status is {hits[0][1]["status"]}, nothing to run')
            else:
                s, m = hits[0]
                lane.tickets.append(Ticket(tid, s, str(m.get('title', '')), str(m.get('size', ''))))
    if not lanes and not errs:
        errs.append(f'no lanes given: want {SPEC_FORMS}')
    if errs:
        raise Refuse('\n'.join(errs))

    integration = a.integration or f'fanout/{datetime.date.today().isoformat()}'
    names = [integration] + [f'{integration}-{x.name}' for x in lanes if not x.external]
    for n in names:
        if git(cwd, 'check-ref-format', '--branch', n).returncode:
            raise Refuse(f'{n!r} is not a valid branch name')
    ours = {integration} | {f'{integration}-{x.name}' for x in lanes}
    for lane in lanes:
        if lane.external in ours:
            raise Refuse(f'lane {lane.name}: external branch {lane.external} is the integration branch or an '
                         f'<integration>-<lane> branch of this run; name the outside agent\'s own branch')
    refs = git_out(cwd, 'for-each-ref', '--format=%(refname)', 'refs/heads/').splitlines()
    reuse = ('refs/heads/' + integration) in refs
    if reuse:
        start = git_out(cwd, 'rev-parse', '--verify', f'refs/heads/{integration}^{{commit}}')
    else:
        clash = branch_clash(integration, refs)
        if clash:
            raise Refuse(f'integration branch {integration} clashes with the existing ref {clash}')
        base = a.base or 'HEAD'
        p = git(cwd, 'rev-parse', '--verify', '-q', f'{base}^{{commit}}')
        if p.returncode:
            raise Refuse(f'--base {base} is not a commit')
        start = p.stdout.strip()

    lanes_dir = resolve_lanes_dir(a, cwd, top)
    if lanes_dir.exists() and not lanes_dir.is_dir():
        raise Refuse(f'--lanes-dir {lanes_dir} exists and is not a dir')
    wts = git_out(cwd, 'worktree', 'list', '--porcelain').splitlines()
    wt_path, main_wt, integ_reused = None, None, False
    integ_dir = lanes_dir / 'integration'
    for line in wts:
        if line.startswith('worktree '):
            wt_path = line[len("worktree "):]
            main_wt = main_wt or pathlib.Path(wt_path).resolve()  # git lists the main checkout first
        elif line == f'branch refs/heads/{integration}':
            if not reuse_integ or pathlib.Path(wt_path).resolve() == main_wt:
                raise Refuse(f'integration branch {integration} is checked out in {wt_path}; '
                             f'git worktree add cannot check it out twice')
            integ_dir, integ_reused = pathlib.Path(wt_path).resolve(), True
    if integ_dir.exists() and not integ_reused:
        raise Refuse(f'{integ_dir} exists (an earlier run?); remove it with git worktree remove, '
                     f'or pass another --lanes-dir')
    cfg_root = owner_root({'cwd': cwd, 'top': top, 'root': root, 'integ_dir': integ_dir if integ_reused else None},
                          'config')
    light_refusal(a, cfg_root)
    for lane in lanes:
        if lane.external:  # no lane branch or worktree to create; the dir stays None
            lane.branch = lane.external
            continue
        lane.branch, lane.dir = f'{integration}-{lane.name}', lanes_dir / lane.name
        clash = branch_clash(lane.branch, refs)
        if clash:
            raise Refuse(f'lane branch {lane.branch} already exists or clashes with {clash}')
        if lane.dir.exists():
            raise Refuse(f'{lane.dir} already exists')

    relp = trel.as_posix()
    missing, copy_dirs = [], []
    for lane in lanes:
        if lane.external:  # its handoffs were read from the branch itself
            continue
        for t in lane.tickets:
            path = f'{t.slug}/handoff.md' if relp == '.' else f'{relp}/{t.slug}/handoff.md'
            if git(cwd, 'cat-file', '-e', f'{start}:{path}').returncode:
                # T-0477: a gitignored handoff is copied into the fanout-owned worktrees (run only; prep's host
                # lanes branch from a commit and cannot be given the folder)
                if copy_ignored and (top / path).is_file() and git(top, 'check-ignore', '-q', path).returncode == 0:
                    copy_dirs.append(t.slug)
                else:
                    missing.append(path)
    if missing:
        raise Refuse(f'not committed at {start[:12]}: {", ".join(missing)}; lanes see only committed '
                     f'files, so commit the .sdlc/ trail first (`git add -f <path>` then commit; run copies a gitignored trail itself, prep does not)')

    max_lanes = getattr(a, 'max_lanes', MAX_LANES_DEFAULT)
    if max_lanes < 1:
        raise Refuse('--max-lanes must be at least 1')
    if max_lanes > MAX_LANES_HARD and not getattr(a, 'yes_many', False):
        raise Refuse(f'--max-lanes {max_lanes} is above {MAX_LANES_HARD}: add --yes-many to confirm, and expect '
                     f'your plan limit and merge conflicts to be the limit, not this machine')
    n_regular = sum(1 for x in lanes if not x.external)
    if n_regular > max_lanes:
        raise Refuse(f'{n_regular} lanes exceed --max-lanes {max_lanes}: fewer lanes, or raise --max-lanes N '
                     f'(above {MAX_LANES_HARD} also needs --yes-many)')
    if getattr(a, 'stagger', STAGGER_DEFAULT) < 0:
        raise Refuse('--stagger must be 0 or more seconds')
    return {'cwd': cwd, 'top': top, 'root': root, 'cfg_root': cfg_root, 'rel': rel, 'trel': trel, 'lanes': lanes, 'integration': integration,
            'copy_dirs': copy_dirs, 'reuse': reuse, 'start': start, 'base': a.base or 'HEAD', 'lanes_dir': lanes_dir,
            'integ_dir': integ_dir, 'integ_reused': integ_reused, 'logs': lanes_dir / 'logs', 'gates': list(a.gate or []),
            'light_gates': list(getattr(a, 'light_gate', None) or []), 'gate_needs': gate_needs_of(a),
            'driver': a.driver, 'rewrite_refs': bool(getattr(a, 'rewrite_refs', False)),
            'numbered': tickets.config_numbered(root), 'lane_mode': getattr(a, 'lane', 'auto') or 'auto',
            'max_lanes': getattr(a, 'max_lanes', MAX_LANES_DEFAULT), 'stagger': getattr(a, 'stagger', STAGGER_DEFAULT),
            'allow_overlap': bool(getattr(a, 'allow_overlap', False)), 'kinds': {},
            'allow_empty_gate': bool(getattr(a, 'allow_empty_gate', False)),
            'gate_lock': not getattr(a, 'no_gate_lock', False) and not gate_slots_off()}


def lane_decision(ctx, taskdir=None):
    """(kind, why) for a ticket: kind is solo or full. --lane solo or full forces it; with --driver the
    driver decides (kind driver); else `steps.py lane` decides (read only when taskdir is given for a dry
    run, a recorded subprocess call otherwise is lane_run). lean after a plan runs as the chain."""
    mode = ctx['lane_mode']
    if ctx['driver']:
        return 'driver', '--driver given'
    if mode in ('solo', 'full'):
        return mode, f'--lane {mode}'
    try:
        lane, _point, reasons, _read = steps.lane_action(taskdir)
    except steps.Fail as e:
        return 'full', f'lane failed ({first_line(str(e))}): taking the full chain'
    return ('solo' if lane == 'solo' else 'full'), (reasons[0] if reasons else lane)


def lane_run(ctx, wt, t):
    """The lane for a ticket in its lane worktree, recorded in its skips.md by `steps.py lane`."""
    if ctx['driver'] or ctx['lane_mode'] in ('solo', 'full'):
        return lane_decision(ctx)
    taskdir = wt / ctx['trel'] / t.slug
    p = subprocess.run([sys.executable, str(SCRIPTS / 'steps.py'), 'lane', str(taskdir)], cwd=str(wt), env=ENV,
                       stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if p.returncode:
        return 'full', f'steps.py lane failed ({first_line(p.stderr, f"rc={p.returncode}")}): taking the full chain'
    out = [ln for ln in p.stdout.splitlines() if ln.strip()]
    lane = out[0].strip() if out else 'full'
    why = next((ln[len('reason: '):] for ln in out if ln.startswith('reason: ')), lane)
    return ('solo' if lane == 'solo' else 'full'), why


def driver_for(ctx, t, kind='full'):
    if ctx['driver']:
        return ctx['driver']
    return default_driver((ctx['trel'] / t.slug / 'handoff.md').as_posix(), kind, t.size)


def close_reason(ctx, t, gate=None, has_filer=True, folder=None):
    """The `tickets.py close --reason` text for a ticket a solo agent delivered, or for any other lane with has_filer
    False (the full chain lane runs no filer by default, lean records); else None, and land closes a lane with a filer
    result through `close --filer`. Land checks the lane's verdict before it merges (branch_verdict), so the close
    by reason carries the merge's gate class (T-0481) into the Outcome verdict: gate adds `; gate: <class>`. The
    verifier's `## Notes` lines stay out of the reason: close --reason files them to notes.md (T-0651).
    folder: the ticket's folder; a solo lane recorded in its skips.md wins over ctx['kinds'] (T-0670), so the reason
    never contradicts the Outcome header's lane, which close reads from the same record."""
    kind, tier = ctx['kinds'].get(t.id, ('', None))
    if folder is not None and kind != 'solo':
        sk = tickets.skips_path(pathlib.Path(folder))
        text = sk.read_text(encoding='utf-8') if sk.is_file() else ''
        if tickets.last_lane(text) == 'solo':
            lv = re.search(r'level (L\d)', text)
            kind, tier = 'solo', tier or (lv.group(1) if lv else None)
    if kind != 'solo':
        if has_filer:
            return None
        why = 'delivered by the full chain lane; no filer by default (lean records)'
    else:
        why = (f'delivered by the solo agent (level {tier}); one independent batched verifier passed before the merge'
               if tier in SOLO_VERIFIED or ctx.get('roll') else f'delivered by the solo agent (level {tier}); the ticket\'s own checks and the fanout gates passed')
    why += f'; gate: {gate}' if gate else ''
    # T-0721: no `landed` here, close would then demand a sha on main, and the carrying merge is on the integration branch
    why += f"; commits carried by merge {ctx['carried'][:7]}" if ctx.get('carried') else ''
    return why


def light_refusal(a, root):
    """Refuse --light-gate when <root>/config does not declare `merge_gate: light` (T-0481): the owner opts in there."""
    if getattr(a, 'light_gate', None) and not tickets.merge_gate_declared(root):
        raise Refuse(f'--light-gate needs a `merge_gate: light` line in {roots.settings_path(root)}: the repo owner declares the '
                     f'light gate class there, with its `light_scope: <glob>...` lines')


def owner_dirs(ctx, kind, ticket=None, lane=None):
    """The existing trees of kind's owner row for ticket, owner first (T-0751): wtroot.owner_rule(kind)['trees'] named
    by wtroot.owner_trees, with this run's own integration worktree (ctx['integ_dir'] once it exists) and lane worktree
    (lane, else ctx['lane_wt']) filling a tree the helper cannot see, a landed branch with no lane record."""
    trees = wtroot.owner_trees(ticket, ctx['cwd'])
    integ = ctx.get('integ_dir')
    if trees['integration'] is None and integ is not None and pathlib.Path(integ).is_dir():
        trees['integration'] = pathlib.Path(integ)
    lane = lane or ctx.get('lane_wt')
    if trees['lane'] is None and lane is not None and pathlib.Path(lane).is_dir():
        trees['lane'] = pathlib.Path(lane)
    out = []
    for name in wtroot.owner_rule(kind)['trees']:
        d = trees[name] and pathlib.Path(trees[name]).resolve()
        if d is not None and d not in out:
            out.append(d)
    return out


def owner_root(ctx, kind, ticket=None):
    """ctx['root'] mapped into the tree that owns kind (owner_dirs), so a writer and its reader pick one checkout: the
    config (merge_gate, light_scope) of the integration tree land merges into counts before main has it (T-0722, #58)."""
    for d in owner_dirs(ctx, kind, ticket):
        r = d / ctx['root'].relative_to(ctx['top'])
        if roots.in_use(r):
            return r
    return ctx['root']


def gate_class(ctx, ref):
    """The gate class of merging ref into the integration worktree (T-0481): ('light', '') when the repo declares
    `merge_gate: light` and `light_scope:` globs, --light-gate was given, and every path ref brings outside the ticket
    root matches a light_scope glob (the :(top,glob) matcher of steps.declared_hits); else ('full', reason). roll
    is always full. Called before the merge, so HEAD is the pre-merge commit."""
    if ctx.get('roll'):
        return 'full', 'roll'
    root, integ = ctx['cfg_root'], ctx['integ_dir']
    if not tickets.merge_gate_declared(root):
        return 'full', 'no merge_gate: light'
    globs = tickets.light_scope_globs(root)
    if not globs:
        return 'full', 'no light_scope'
    p = git(integ, 'diff', '--name-only', f'HEAD...{ref}')
    if p.returncode:
        return 'full', f'diff failed: {first_line(p.stderr, f"rc={p.returncode}")}'
    relp = ctx['rel'].as_posix()
    paths = [x for x in p.stdout.splitlines()
             if x and not (relp != '.' and (x == relp or x.startswith(relp + '/')))]
    if not paths:
        return 'full', 'no path outside the ticket root'
    try:
        hits = set(steps.declared_hits(integ, globs, f'HEAD...{ref}'))
    except ValueError as e:
        return 'full', f'light_scope match failed: {first_line(str(e))}'
    out = [x for x in paths if x not in hits]
    if out:
        return 'full', f'outside light_scope: {out[0]}' + (f' and {len(out) - 1} more' if len(out) > 1 else '')
    if not ctx.get('light_gates'):
        return 'full', 'no --light-gate'
    return 'light', ''


def write_solo_skips(taskdir, tier):
    """The solo lane's skipped planner and filer under ## Skipped, written by steps.write_solo_skips (the one
    writer, shared with `steps.py lane` itself); called again here for the level-sized reason and for an
    already-recorded lane. True when it wrote."""
    return steps.write_solo_skips(taskdir, tier)


def verifier_files(taskdir):
    """The task's verifier result file names now, in its records dir (order.records_dir; the batched-verification
    baseline)."""
    try:
        return {f.name for f in order.records_dir(taskdir).iterdir() if re.fullmatch(r'verifier-L\d+(-\d+)?\.md', f.name)}
    except OSError:
        return set()


def newest_verifier(d, names):
    """Path of the newest verifier result in `d` among the file `names`, or None (T-0398). order.py ranks a file with no
    runs.jsonl record below every recorded one, but a result a lane just produced is the one still unrecorded (the parent
    records it after the solo reports), so an older recorded result of a prior attempt must not outrank it: the unrecorded
    ones win when there are any, else the recorded order decides."""
    got = [p for p in order.ordered(d, 'verifier') if pathlib.Path(p).name in names]
    recorded = order._ranks(d)
    fresh = [p for p in got if pathlib.Path(p).name not in recorded]
    pick = fresh or got
    return pick[-1] if pick else None


def solo_verdict(taskdir, before):
    """'pass', 'fail', 'invalid' or None for the newest task-dir verifier result that is not in `before`
    (results.checked_verdict, T-1187: a pass its own Criteria contradict reads 'invalid', which blocks the land and is not
    the None that runs a fresh verifier)."""
    new = {f for f in verifier_files(taskdir) if f not in before}
    newest = newest_verifier(taskdir, new)
    return results.checked_verdict(newest) if newest else None


def planned_scope(root, slug):
    """The paths allow-listed by the scope criteria of the step-<n>/handoff.md files of <ticket dir>/<slug>, where the
    ticket dir is tickets.ticket_dir(root) and the step dirs sit in its records dir (order.records_dir) or beside the
    ticket handoff (steps.step_dirs), or None when no step handoff yields an entry (the ticket is not planned)."""
    found, any_entry = set(), False
    tdir = tickets.ticket_dir(pathlib.Path(root)) / slug
    for _, d in sorted(steps.step_dirs(tdir).items()):
        h = steps.step_handoff(d)
        if not h.is_file():
            continue
        for _, line in steps.criteria_indexed(h.read_text(encoding='utf-8').splitlines()):
            if not steps.list_item(line):
                continue
            for span in steps.line_spans(line):
                if 'git diff --name-only' not in span or not steps.INVERT_GREP_RE.search(span):
                    continue
                for form, m in steps.widen_forms(span):
                    for e in steps.widen_listed(form, m):
                        if form != 'F':
                            e = re.sub(r'\\(.)', r'\1', e)
                        found.add(e)
                        any_entry = True
    return found if any_entry else None


def overlap_pairs(ctx):
    """([(lane a, ticket a, lane b, ticket b, shared paths)], [unplanned ticket ids]) by planned scope."""
    scoped, unplanned = [], []
    for lane in ctx['lanes']:
        for t in lane.tickets:
            sc = None if lane.external else planned_scope(ctx['root'], t.slug)
            if sc is None:
                unplanned.append(t.id)
            else:
                scoped.append((lane, t, sc))
    pairs = []
    for i, (la, ta, sa) in enumerate(scoped):
        for lb, tb, sb in scoped[i + 1:]:
            if la is not lb and sa & sb:
                pairs.append((la, ta, lb, tb, sorted(sa & sb)))
    return pairs, unplanned


def plan_overlap(ctx):
    """The dry run's planned-scope overlap lines."""
    pairs, unplanned = overlap_pairs(ctx)
    out = [f"overlap (planned scope): {la.name} {ta.id} and {lb.name} {tb.id}: {', '.join(paths)}"
           for la, ta, lb, tb, paths in pairs]
    if pairs:
        out.append('overlap (planned scope): run refuses unless --allow-overlap')
    if not out:
        out.append('overlap (planned scope): none')
    if unplanned:
        out.append(f"overlap (planned scope): not planned, checked at merge time: {', '.join(unplanned)}")
    return out


INSTALL_ONLY = re.compile(r'\s*(npm (ci|install|i)|pnpm (i|install)|yarn( install)?|bun install)(\s+-\S+)*\s*')
SCRIPT_WORDS = re.compile(r'\b(npm (run|test|t|start)|npx|pnpm (run|test|exec)|yarn (run|test)|bun (run|test))\b')


def deps_note(ctx):
    """A preflight note when the gates run in a fresh worktree that will lack node_modules: package.json is
    tracked at the start commit and no gate installs. A node_modules symlink is no fix (drift checks fail).
    A light gate that runs an npm script while no gate installs gets its own line (T-0742)."""
    if git(ctx['top'], 'cat-file', '-e', f"{ctx['start']}:package.json").returncode:
        return ''
    gates, light = ctx['gates'], ctx.get('light_gates') or []
    out = []
    if gates and not any(INSTALL_WORDS.search(g) for g in gates):
        out.append('note: gates run in a fresh worktree with no node_modules; start the gate with `npm ci && ...` '
                   '(a node_modules symlink makes drift checks such as build-editor-demo --check fail)')
    if (any(SCRIPT_WORDS.search(g) for g in light) and not any(INSTALL_WORDS.search(g) for g in light)
            and not any(INSTALL_ONLY.fullmatch(g) for g in gates)):  # an install folded into a combined full gate is not run first
        out.append('note: a light gate runs an npm script and no install-only gate runs first; the light set runs in the same fresh '
                   'worktree with no node_modules, so add an install gate (`--gate "npm ci"`, run before the light set '
                   'when node_modules is missing)')
    return '\n'.join(out)


def light_installs(ctx):
    """The install-only gates of the full set that run before the light set (T-0742): the light set runs in the
    same fresh integration worktree, so a Node repo's light gates need the install the full set starts with. None
    when a light gate installs itself."""
    if any(INSTALL_WORDS.search(g) for g in ctx.get('light_gates') or []):
        return []
    return [g for g in ctx['gates'] if INSTALL_ONLY.fullmatch(g)]


def print_plan(ctx):
    out = ['fanout plan (dry run: nothing created)']
    if ctx['reuse']:
        out.append(f"integration branch {ctx['integration']} exists at {ctx['start']}: reuse it (--base ignored)")
    else:
        out.append(f"base: {ctx['start']} ({ctx['base']})")
        out.append(f"integration branch: {ctx['integration']} (new, at the base)")
    out.append(f"integration worktree: {ctx['integ_dir']}")
    out.append(f"ticket root in each worktree: {ctx['rel'].as_posix()}")
    if ctx['trel'] != ctx['rel']:
        out.append(f"ticket folders in each worktree: {ctx['trel'].as_posix()}")
    n_reg = sum(1 for x in ctx['lanes'] if not x.external)
    out.append(f"lane cap: {n_reg} regular lane(s) of at most {ctx['max_lanes']} (--max-lanes; above "
               f"{MAX_LANES_HARD} also needs --yes-many); stagger: {ctx['stagger']} s between lane starts (--stagger)")
    for lane in ctx['lanes']:
        if lane.external:
            out.append(f'lane {lane.name}: external branch {lane.branch} (registered; no worktree, no driver)')
        else:
            out.append(f'lane {lane.name}: branch {lane.branch}, worktree {lane.dir}')
        for t in lane.tickets:
            out.append(f'  {t.id} {t.slug}: {t.title}')
            if not lane.external:
                kind, why = lane_decision(ctx, tickets.ticket_dir(ctx['root']) / t.slug)
                tier = solo_tier(t.size) if kind == 'solo' else None
                shown = f'solo, level {tier}: {solo_model_label(tier)}' if tier else kind
                out.append(f'    lane: {shown} ({why})')
    out += plan_overlap(ctx)
    if ctx['gates']:
        out += [f'gate {k}: {g}' for k, g in enumerate(ctx['gates'], 1)]
    else:
        out.append('gates: none given (merges will not be gated)')
    out += [f'light gate {k}: {g} (a merge inside light_scope; else the gates above)'
            for k, g in enumerate(ctx.get('light_gates') or [], 1)]
    if deps_note(ctx):
        out.append(deps_note(ctx))
    if ctx['driver']:
        out.append(f"driver: {ctx['driver']}")
    else:
        out.append(f"driver: solo first (--lane {ctx['lane_mode']}): steps.py lane picks solo or the full chain per ticket")
        out.append(f"  solo (ticket level L1 and L2): {solo_command('<handoff>', 'L2')}")
        try:
            out.append(f"  full: {default_driver('<handoff>')}")
        except Refuse as e:
            out.append(f"  full: {e}")
        out.append("  (<handoff> is each ticket's handoff path relative to the lane worktree)")
    if ctx['rewrite_refs']:
        out.append('close: tickets.py close <slug> --rewrite-refs '
                   '(files citing a ticket folder are rewritten to its .NNNN-<slug> path)')
    elif ctx['numbered']:
        out.append('close: tickets.py close <slug> (numbered folders: a file citing a ticket folder '
                   'refuses the close; --rewrite-refs rewrites them)')
    else:
        out.append('close: tickets.py close <slug>')
    out.append(f"logs: {ctx['logs']}")
    print('\n'.join(out))


def drop_trees(cwd, trees, folder=None):
    """Remove the worktrees this run made, then folder. The second pass drops the entry of a tree whose folder went without
    git; no global prune, which would drop every missing tree's (T-1262)."""
    for w in trees:
        git(cwd, 'worktree', 'remove', '--force', str(w))
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
    for w in trees:
        if not os.path.lexists(str(w)):
            git(cwd, 'worktree', 'remove', '--force', '--force', str(w))


def setup(ctx):
    """Branches and worktrees, sequentially. On any failure, remove what this run created and raise."""
    made_dir, worktrees, branches = False, [], []
    cwd, lanes_dir, integration = ctx['cwd'], ctx['lanes_dir'], ctx['integration']

    def rollback():
        drop_trees(cwd, worktrees[::-1], lanes_dir if made_dir else None)
        for b in reversed(branches):
            git(cwd, 'branch', '-D', b)

    try:
        if not lanes_dir.exists():
            lanes_dir.mkdir(parents=True)
            made_dir = True
        if ctx['reuse']:
            print(f"reusing integration branch {integration} at {ctx['start'][:12]}", flush=True)
        else:
            git_out(cwd, 'branch', integration, ctx['start'])
            branches.append(integration)
            print(f"created integration branch {integration} at {ctx['start'][:12]} ({ctx['base']})", flush=True)
        # merge.lock beside logs/ marks the lanes dir, so lanes.py reads the integration tree as a fanout integration lane
        (lanes_dir / 'merge.lock').touch()
        # the integration tree stays a plain worktree add: its branch may be reused, and open_lane makes a new one
        git_out(cwd, 'worktree', 'add', '-q', str(ctx['integ_dir']), integration)
        worktrees.append(ctx['integ_dir'])
        print(f"worktree integration: {ctx['integ_dir']}", flush=True)
        regular = [lane for lane in ctx['lanes'] if not lane.external]
        for lane in regular:
            r = lanes.open_lane(lane.name, kind='fanout', tickets=[t.id for t in lane.tickets], base=integration,
                                into=integration, root=str(ctx['root']), path=lane.dir, branch=lane.branch,
                                check_claim=False, cwd=ctx['cwd'])
            if r['rc']:
                raise Refuse(f"lanes.py open {lane.name}: {r['message']}; removed what this run created")
            worktrees.append(lane.dir)
            branches.append(lane.branch)
            lane.port = r.get('port')
            port = f', port {lane.port}' if lane.port else ''
            print(f'worktree {lane.name}: {lane.dir} (branch {lane.branch}{port})', flush=True)
        for lane in ctx['lanes']:
            if lane.external:
                print(f'external {lane.name}: branch {lane.branch} (no worktree, no driver)', flush=True)
        # T-0477: an uncommitted, gitignored ticket folder (handoff, plan, steps) is copied first, so the config copy below finds its folder
        for slug in ctx['copy_dirs']:
            src_dir = ctx['top'] / ctx['trel'] / slug
            for wt in [ctx['integ_dir']] + [lane.dir for lane in regular]:
                dst_dir = wt / ctx['trel'] / slug
                if not dst_dir.exists():
                    dst_dir.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(str(src_dir), str(dst_dir),
                                    ignore=shutil.ignore_patterns('*.log', '.run.lock', '*.running'))
        # lean records: each ticket's runtime records dir (never committed) is copied in too, so a role in a lane
        # finds its earlier results; an existing destination is left alone
        for lane in regular:
            for t in lane.tickets:
                src_rec = runtime_records(ctx['top'] / ctx['trel'] / t.slug)
                if not src_rec.is_dir():
                    continue
                for wt in [ctx['integ_dir']] + [ln.dir for ln in regular]:
                    dst_rec = runtime_records(wt / ctx['trel'] / t.slug)
                    if not dst_rec.exists():
                        shutil.copytree(str(src_rec), str(dst_rec), ignore=RECORDS_IGNORE)
                        order.records_dir(dst_rec, create=True)
        # .sdlc/config is often untracked (the trail is gitignored): without it a fresh worktree reads the
        # default ticket root and numbering, so tickets.py close would look for <root>/<slug>, not <root>/tickets/<slug>
        for wt in [ctx['integ_dir']] + [lane.dir for lane in regular]:
            roots.copy_config(ctx['root'], wt / ctx['rel'])
        missing = [str(lane.dir / ctx['trel'] / t.slug / 'handoff.md')
                   for lane in regular for t in lane.tickets
                   if not (lane.dir / ctx['trel'] / t.slug / 'handoff.md').is_file()]
        if missing:
            raise Refuse(f'missing in the lane worktrees: {", ".join(missing)}; the .sdlc/ trail must be '
                         f'committed; removed what this run created')
        ctx['logs'].mkdir(parents=True, exist_ok=True)
    except BaseException:
        rollback()
        raise


class MergeLock:
    """Exclusive fcntl.flock on <lanes-dir>/merge.lock (macOS has no flock binary), plus a thread lock
    so lane threads in this process serialize whatever the platform's flock semantics. The holder writes
    <lanes-dir>/merge.lock.holder while it holds the lock, which `fanout.py queue` reads (T-0687)."""

    def __init__(self, path, **holder):
        self.path, self.local, self.f, self.holder = path, threading.Lock(), None, holder

    def holder_path(self):
        return pathlib.Path(str(self.path) + '.holder')

    def __enter__(self):
        self.local.acquire()
        try:
            self.f = open(self.path, 'a')
            fcntl.flock(self.f, fcntl.LOCK_EX)
        except BaseException:
            if self.f:
                self.f.close()
            self.local.release()
            raise
        fields = {'pid': os.getpid(), 'cmd': (sys.argv[1:2] or ['-'])[0], **self.holder,
                  'start': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
        with contextlib.suppress(OSError):
            self.holder_path().write_text(' '.join(f'{k}={v or "-"}' for k, v in fields.items()) + '\n', encoding='utf-8')
        return self

    def __exit__(self, *exc):
        try:
            with contextlib.suppress(OSError):
                self.holder_path().unlink()
            fcntl.flock(self.f, fcntl.LOCK_UN)
            self.f.close()
        finally:
            self.f = None
            self.local.release()


PRINT = threading.Lock()


def say(ctx, lane, tid, event):
    """Print `[<run_id>] [<lane>] <id> <event>` and append the same line to logs/fanout.log."""
    line = f"[{ctx['run_id']}] [{lane.name}] {tid} {event}"
    with PRINT:
        print(line, flush=True)
        with open(ctx['logs'] / 'fanout.log', 'a', encoding='utf-8') as f:
            f.write(line + '\n')


def run_gate(argv, cwd, env, log, run_id):
    """run_logged for a gate: the ignored files it builds in the tree are recorded as the tooling's, so they do not stop
    the close of that tree (lanes.tool_files, T-1262)."""
    with lanes.tool_files(cwd):
        return run_logged(argv, cwd, env, log, run_id)


def run_logged(argv, cwd, env, log, run_id):
    """Run argv with stdin /dev/null, writing each output line to a fresh log file (the caller picks a unique name) as
    `[<run_id>] <line>`; a final line without a newline still gets the prefix. Returns the exit code."""
    prefix = f'[{run_id}] '.encode()
    with open(log, 'wb') as f:
        p = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, env=env)
        for line in p.stdout:
            f.write(prefix + line)
        p.stdout.close()
        return p.wait()


def in_merge(wt):
    return git(wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode == 0


# Run artifacts a lane commit never stages: they fail consumer repo gates (T-0339).
LANE_ADD = ('add', '-A', '--', '.', ':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock',
            ':(exclude,glob)**/*.running')
LANE_ADD_SH = 'git ' + ' '.join(shlex.quote(a) for a in LANE_ADD)  # the same add as a printed shell command (T-0341)


def wip_commit(wt, tid, outcome, message=None):
    """Commit whatever a stopped ticket left in the lane worktree wt as `wip(<id>): <outcome>` (or message).
    Runs git only in wt (never the integration worktree, main, or the stash). Returns the new
    short sha, or '' when the tree is clean or the add or commit fails; never raises."""
    try:
        dirty = git(wt, 'diff', '--quiet', 'HEAD').returncode != 0
        untracked = git(wt, 'ls-files', '--others', '--exclude-standard')
        if not dirty and not (untracked.returncode == 0 and untracked.stdout.strip()):
            return ''
        if git(wt, *LANE_ADD).returncode:
            return ''
        if git(wt, 'commit', '-q', '-m', message or f'wip({tid}): {outcome}').returncode:
            return ''
        p = git(wt, 'rev-parse', 'HEAD')
        return p.stdout.strip()[:7] if p.returncode == 0 else ''
    except Exception:
        return ''


def porcelain(wt):
    """The set of (status, path) entries in `git status --porcelain`, as paths tagged by status,
    so a before/after diff names every path whose state changed."""
    p = git(wt, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    if p.returncode:
        raise Refuse(f'git status failed: {p.stderr.strip() or p.returncode}')
    items, parts, k = set(), p.stdout.split('\0'), 0
    while k < len(parts):
        e = parts[k]
        k += 1
        if len(e) < 4:
            continue
        items.add((e[:2], e[3:]))
        if e[0] in 'RC' and k < len(parts):
            items.add((e[:2], parts[k]))
            k += 1
    return items


STEP_DIR_RE = re.compile(r'step-(\d+)')


def inherited_red(ticket_dir):
    """`inherited red: step-<n>: <tests>` for the first step-<n> dir (numeric order; never a
    step-<n>.superseded-<k> dir) whose steps.next_action is `inherited`, the tests taken after the
    `inherited red:` prefix from the newest verifier result's ## Verdict line when the verifier
    reported it, else from the newest builder result's ## Status line; else None."""
    base = pathlib.Path(ticket_dir)
    if not base.is_dir():
        return None
    dirs = sorted((int(m.group(1)), d) for d in base.iterdir()
                  if d.is_dir() and (m := STEP_DIR_RE.fullmatch(d.name)))
    for n, d in dirs:
        try:
            action, _, _, read = steps.next_action(d)
            if action != 'inherited':
                continue
            if len(read) == 2:  # verifier-inherited: its Verdict names the tests
                body = steps.section(read[1], 'Verdict') or []
            else:  # builder-inherited
                body = steps.section(read[0], 'Status') or []
            first = next((ln.strip() for ln in body if ln.strip()), '')
            tests = re.sub(r'(?i)^inherited red:', '', first).strip()
        except Exception:  # steps.Fail included: this dir is not inherited
            continue
        return f'inherited red: step-{n}: {tests}'
    return None


def lane_port_env(env, lane):
    """Set SDLC_LANE_PORT in env to the lane record's port, or drop an inherited value when the lane has none."""
    if lane.port:
        env['SDLC_LANE_PORT'] = str(lane.port)
    else:
        env.pop('SDLC_LANE_PORT', None)
    return env


def run_ticket(ctx, lane, t, lock):
    """One ticket through sync, driver, lane commit, and the locked merge. Returns (outcome, commit).
    An external lane (no dir) goes straight to the locked merge of its branch: no pre-sync wip, sync,
    driver, or lane commit, and the outside branch is never written."""
    if lane.dir is None:
        tip = git_out(ctx['cwd'], 'rev-parse', '--verify', f'refs/heads/{lane.branch}^{{commit}}')
        return merge_gate_close(ctx, lane, t, lock, f'refs/heads/{lane.branch}', tip[:7])
    wt, rel, integration = lane.dir, ctx['rel'], ctx['integration']
    with lock:
        # a lane tree already dirty before the sync: set its work aside on the lane branch and stop
        # the ticket (no sync, driver, lane commit, or merge), so that wip commit is never merged
        sha = wip_commit(wt, t.id, 'dirty before sync')
        if sha:
            say(ctx, lane, t.id, f'wip {sha} on {lane.branch}')
            return 'dirty before sync', f'wip {sha}'
        p = git(wt, 'merge', '--ff', '--no-edit', integration)
        if p.returncode:
            if in_merge(wt):
                git(wt, 'merge', '--abort')
                return 'sync conflict', ''
            return f'sync failed: {first_line(p.stderr or p.stdout, f"rc={p.returncode}")}', ''

    env = dict(ENV, FANOUT_LANE=lane.name, FANOUT_TICKET=t.id, FANOUT_SLUG=t.slug,
               FANOUT_HANDOFF=str(wt / ctx['trel'] / t.slug / 'handoff.md'), FANOUT_ROOT=str(wt / rel),
               FANOUT_INTEGRATION=integration, FANOUT_PLUGIN_ROOT=str(PLUGIN), SDLC_HEADLESS='1', SDLC_ROLE='factory',
               BASH_DEFAULT_TIMEOUT_MS=TIMEOUT_MS, BASH_MAX_TIMEOUT_MS=TIMEOUT_MS, FANOUT_RUN_ID=ctx['run_id'])
    lane_port_env(env, lane)
    log = ctx['logs'] / f'{lane.name}-{t.id}.log'
    kind, why = lane_run(ctx, wt, t)
    tier = solo_tier(t.size) if kind == 'solo' else None
    if kind == 'solo' and tier is None:  # an L4, L5, or unsized ticket has no solo level: the chain takes it
        kind, why = 'full', f'size {t.size or "unset"} has no solo level'
    ctx['kinds'][t.id] = (kind, tier)
    env['FANOUT_LANE_KIND'] = kind
    if kind in ('full', 'driver') and (ctx['driver'] or ctx['lane_mode'] == 'full') and not env.get('SDLC_LANE_OVERRIDE'):
        env['SDLC_LANE_OVERRIDE'] = 'fanout forced the full chain (--lane full or --driver)'  # run.sh lane gate
    say(ctx, lane, t.id, f'lane {kind}' + (f' level {tier}' if tier else '') + f' ({why})')
    taskdir = wt / ctx['trel'] / t.slug
    if kind == 'solo' and tier:
        write_solo_skips(taskdir, tier)
    before = verifier_files(taskdir)
    say(ctx, lane, t.id, f'driver started (log {log})')
    rc = run_logged(['bash', '-c', driver_for(ctx, t, kind)], str(wt), env, log, ctx['run_id'])
    # The lane's last role run has no successor run.sh to reap a SIGKILLed run's prefix; reap it here,
    # before any lane commit. Only dead-owner prefixes go; the exit code is ignored.
    for reap_top in dict.fromkeys([wtroot.main_top(wt) or str(wt), str(wt)]):  # the main checkout's prefixes (its root's and legacy), then a legacy lane one
        subprocess.run(['bash', str(SCRIPTS / 'reap-tmp-worktrees.sh'), reap_top], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV)
    inherited = inherited_red(wt / ctx['trel'] / t.slug)
    if rc:  # a non-zero exit still reports an inherited-red cause, with the driver rc kept visible
        if not inherited and rc == 4:  # solo_run.py's budget gate (T-0229): the ticket is at 80 percent with no ack
            return 'driver failed rc=4 (budget gate: budget.py ack)', ''
        return (f'{inherited} (driver rc={rc})' if inherited else f'driver failed rc={rc}'), ''
    if inherited:  # main was already red: no lane commit, merge, or close; run_lane WIP-commits the tree
        return inherited, ''
    if kind == 'solo' and tier in SOLO_VERIFIED:  # one independent batched verifier decides before any merge
        verdict = solo_verdict(taskdir, before)
        if verdict is None:  # the solo did not run it (Codex solo, say): fanout runs it once
            vlevel = solo_verifier(taskdir / 'handoff.md')
            say(ctx, lane, t.id, f'verifier {vlevel} started (the solo left no new verifier result)')
            vrc = run_logged(['bash', str(SCRIPTS / 'run.sh'), 'verifier', vlevel,
                              str(taskdir / 'handoff.md')], str(wt), env,
                             ctx['logs'] / f'{lane.name}-{t.id}-verifier.log', ctx['run_id'])
            verdict = solo_verdict(taskdir, before) if not vrc else None
            if verdict is None:
                return (f'no verifier result (run.sh rc={vrc})' if vrc else 'no verifier result'), ''
        if verdict != 'pass':
            return f'verifier {verdict}', ''

    p = git(wt, *LANE_ADD)
    if p.returncode:
        return f'lane add failed: {first_line(p.stderr, f"rc={p.returncode}")}', ''
    if git(wt, 'diff', '--cached', '--quiet').returncode == 0:
        return 'no changes', ''
    p = git(wt, 'commit', '-q', '-m', f'{t.id}: {t.title}')
    if p.returncode:
        return f'lane commit failed: {first_line(p.stderr or p.stdout, f"rc={p.returncode}")}', ''
    lane_sha = git_out(wt, 'rev-parse', 'HEAD')
    say(ctx, lane, t.id, f'committed {lane_sha[:7]} on {lane.branch}')
    return merge_gate_close(ctx, lane, t, lock, lane.branch, lane_sha[:7])


def lane_pending(ctx, lane):
    """The set of paths lane may still merge: for a regular lane, its working tree against the merge base
    with the integration branch (committed and uncommitted edits) plus its untracked files; for an external
    lane, `<integration>...refs/heads/<branch>`. Every git call passes --no-optional-locks first, so a read
    never takes index.lock while that lane's driver runs git. Any git failure gives an empty set, so a
    failed read never blocks a waiting lane."""
    def names(cwd, *args):
        p = git(cwd, '--no-optional-locks', *args)
        if p.returncode:
            raise Refuse(p.stderr.strip() or f'rc={p.returncode}')
        return {ln for ln in p.stdout.splitlines() if ln}

    integration = ctx['integration']
    try:
        if lane.dir is None:
            return names(ctx['cwd'], 'diff', '--name-only', f'{integration}...refs/heads/{lane.branch}')
        base = names(lane.dir, 'merge-base', integration, 'HEAD')
        if len(base) != 1:
            return set()
        return (names(lane.dir, 'diff', '--name-only', base.pop())
                | names(lane.dir, 'ls-files', '--others', '--exclude-standard'))
    except Exception:
        return set()


def wait_for_overlap(ctx, lane, t, ref):
    """Before the merge lock: while an earlier lane (spec order) that has not finished may still merge a
    path this ticket brings (`git diff --name-only <integration>...<ref>`), wait for it, so the lane it
    overlaps merges first. A lane waits only for an earlier lane, never a later one, so no wait cycle can
    form. Prints `waiting for lane <other> (overlap: <paths>)` once per distinct lane and path set;
    rechecks on each notify of ctx['cond'] (a ticket outcome or a lane finishing) or every 2 s."""
    p = git(ctx['integ_dir'], '--no-optional-locks', 'diff', '--name-only', f"{ctx['integration']}...{ref}")
    mine = {ln for ln in p.stdout.splitlines() if ln} if p.returncode == 0 else set()
    if not mine:
        return
    lanes, cond, shown = ctx['lanes'], ctx['cond'], None
    earlier = lanes[:next(k for k, x in enumerate(lanes) if x is lane)]
    with cond:
        while True:
            hit = None
            for other in earlier:
                if other.done:
                    continue
                files = mine & lane_pending(ctx, other)
                if files:
                    hit = (other, files)
                    break
            if hit is None:
                return
            other, files = hit
            if (other.name, frozenset(files)) != shown:
                shown = (other.name, frozenset(files))
                say(ctx, lane, t.id, f'waiting for lane {other.name} (overlap: {", ".join(sorted(files))})')
            cond.wait(2)


def closed_folder(tdir, slug):
    """The ticket folder after `tickets.py close`: <tdir>/<slug> or <tdir>/.<slug>, else the one ^\\.?\\d+-<slug>$
    dir holding handoff.md (numbered mode); None when none or several match."""
    for c in (tdir / slug, tdir / f'.{slug}'):
        if c.is_dir():
            return c
    pat = re.compile(r'^\.?\d+-' + re.escape(slug) + r'$')
    hits = [d for d in tdir.iterdir() if pat.match(d.name) and (d / 'handoff.md').is_file()] if tdir.is_dir() else []
    return hits[0] if len(hits) == 1 else None


def move_closed_records(cf, folder, kept):
    """Copy every file under the closed folder cf into its runtime records dir, except handoff.md and the paths in
    kept (tracked before the merge), never overwriting a file already there. A rename that changed the key (numbered
    mode) first merges the records dir of the pre-close folder into the new one."""
    new = runtime_records(cf)
    old = runtime_records(folder)
    if new != old and old.is_dir():
        shutil.copytree(str(old), str(new), dirs_exist_ok=True)
        shutil.rmtree(str(old), ignore_errors=True)
    order.records_dir(new, create=True)
    for f in sorted(cf.rglob('*')):
        r = f.relative_to(cf).as_posix()
        if not f.is_file() or r == 'handoff.md' or r in kept:
            continue
        dst = new / r
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(f), str(dst))


def generated_files(wt, root):
    """{repo-relative path: path} of the files `tickets.py roadmap` regenerates under root (the roadmap, the router
    files and the mailbox entry files, and in a typed repo the root AGENTS.md whose routes block write_roadmap
    rewrites, T-1001) plus notes.md, and notes.md's repo-relative path. Raises tickets.Fail."""
    import messages  # same scripts/ dir: the mailbox entry files roadmap writes
    lp = tickets.layout_paths(root)
    mbox = root / 'messages'
    files = [lp.roadmap, lp.notes] + [p for _label, p, _kind in tickets.router_files(root)]
    files += [mbox / rel for rel, _data in messages.entry_files(str(mbox))]
    if tickets.typed_declared(root):  # T-1001: write_roadmap ends with onboard.refresh_routes on this file
        files.append(tickets.file_base(root) / tickets.onboard.ROUTES_PATH)
    return {p.relative_to(wt).as_posix(): p for p in files}, lp.notes.relative_to(wt).as_posix()


def open_adds(wt, trel, open_name, closed_name):
    """T-0738: the files of the open folder that hold something the closed folder lacks, as sorted names relative to
    the folder: a file the closed copy does not have, a changed file other than handoff.md, or a handoff.md whose body
    (the text after the front matter, which the close rewrites) is not a prefix of the closed body (the close only
    appends its ## Outcome). T-0739: a file whose blob equals a version that path (under either folder name) had in
    HEAD's history is stale, not an add, even when the lane's replan or close moved the closed body past it."""
    def blob(rel):
        p = git(wt, 'show', f':{rel}')
        return p.stdout if p.returncode == 0 else None
    def body(text):
        text = text.replace('\r\n', '\n')
        return re.sub(r'\A---\n.*?^---[ \t]*$\n?', '', text, count=1, flags=re.S | re.M).rstrip()
    past = set()  # (path relative to the folder, blob id) of every version either folder held in HEAD's history
    # Without rename detection each raw record has exactly two fields, metadata and one path.
    history = iter(git_names(wt, 'log', '--format=', '--raw', '--no-abbrev', '--no-renames', 'HEAD', '--',
                             f'{trel}/{open_name}', f'{trel}/{closed_name}'))
    for meta, path in zip(history, history):
        fields = meta.split()
        for name in (open_name, closed_name):
            if len(fields) == 5 and fields[4] != 'D' and path.startswith(f'{trel}/{name}/'):
                past.add((path[len(trel) + len(name) + 2:], fields[3]))
    adds = []
    for f in git_names(wt, 'ls-files', '--', f'{trel}/{open_name}'):
        rel = pathlib.PurePosixPath(f).relative_to(f'{trel}/{open_name}').as_posix()
        mine, theirs = blob(f), blob(f'{trel}/{closed_name}/{rel}')
        if theirs is None or (mine != theirs if rel != 'handoff.md' else not body(theirs).startswith(body(mine))):
            if (rel, git_out(wt, 'rev-parse', f':{f}')) not in past:
                adds.append(rel)
    return sorted(adds)


def drop_stale_open(wt, root):
    """T-0723 (#59): `git rm` each open NNNN-* ticket folder the index holds beside a closed .NNNN-* folder of the same
    number (the id in numbered mode): a lane that kept, or re-added from main, the open copy of a ticket closed on the
    other side. T-0738: only when no open copy adds anything to its closed one (open_adds); otherwise nothing is
    dropped. Returns (the dropped folders, repo-relative; the refusal text naming each folder and its differing files,
    '' when none); ([], '') when the ticket dir cannot be resolved."""
    try:
        tdir = tickets.ticket_dir(root)
    except tickets.Fail:
        return [], ''
    trel = pathlib.PurePosixPath(os.path.relpath(tdir, wt)).as_posix()
    held = {pathlib.PurePosixPath(x).parent.name
            for x in git_names(wt, 'ls-files', '--', f':(glob){trel}/*/handoff.md')}
    closed = {n[1:5]: n for n in sorted(held) if tickets.DOT_RE.fullmatch(n)}
    stale = sorted(n for n in held if tickets.PREFIX_RE.match(n) and n[:4] in closed)
    differing = [f'{trel}/{n} holds what {closed[n[:4]]} lacks: {", ".join(adds)}'
                 for n in stale for adds in [open_adds(wt, trel, n, closed[n[:4]])] if adds]
    if differing:
        return [], '; '.join(differing)
    stale = [f'{trel}/{n}' for n in stale]
    if stale:
        git_out(wt, 'rm', '-r', '-q', '-f', '--', *stale)
    return stale, ''


ROUTES_PLACEHOLDER = 'sdlc-fanout-routes-block-placeholder\n'


def merge_routes_text(wt, path):
    """T-1001: resolve a merge conflict in the root AGENTS.md of a typed repo without losing hand edits. The sdlc:routes
    block is swapped for one placeholder line in the base, ours and theirs stages (so the block keeps its place), the
    three are merged as text (git merge-file), and the placeholder becomes ours' block (theirs' when ours has none;
    `tickets.py roadmap` then regenerates the block for the merged tree). Returns None with the merged text written
    to wt/path, else the reason: 'conflict' when text outside the block conflicts, or the merge-file error."""
    onboard = tickets.onboard
    blocks = {}  # stage number -> that stage's routes block text

    def strip(text, n):
        status, at = onboard._find_routes(text)
        if status != 'block':
            return text
        lines = onboard._split_keep(text)
        blocks[n] = ''.join(lines[at[0]:at[1] + 1])
        return ''.join(lines[:at[0]]) + ROUTES_PLACEHOLDER + ''.join(lines[at[1] + 1:])

    with tempfile.TemporaryDirectory() as td:
        names, stripped = [], {}
        for n in (2, 1, 3):  # git merge-file <current> <base> <other>
            stage = git(wt, 'show', f':{n}:{path}')
            f = pathlib.Path(td) / f'stage{n}'
            stripped[n] = strip(stage.stdout, n) if stage.returncode == 0 else ''
            f.write_text(stripped[n], encoding='utf-8')
            names.append(str(f))
        u = git(wt, 'merge-file', '-p', *names)
    if u.returncode < 0 or u.returncode > 127:
        return f'merge-file: {u.stderr.strip()}'
    if u.returncode:
        return 'conflict'
    block = blocks.get(2) or blocks.get(3) or ''
    (wt / path).write_text(u.stdout.replace(ROUTES_PLACEHOLDER, block, 1), encoding='utf-8')
    return None


def merge_generated(wt, ref, root, theirs=(), union=(), unioned=None, dropped=None):
    """`git merge --no-ff --no-commit <ref>` in wt, resolving conflicts only in the generated files (notes.md by a
    union of its three stages, the roadmap, router and mailbox files by --ours, a typed repo's root AGENTS.md by a text
    merge outside its routes block, merge_routes_text, T-1001), then `tickets.py roadmap` regenerates
    them for the merged tree and they are staged for the caller's commit (T-0489, T-0565). A conflict in a path the
    `theirs` pathspecs match (fanout sync's hash-bound globs, T-0654; empty for every other caller) takes ref's side.
    A conflict in a path a `union` glob matches (the repo's merge_union globs, passed by land, T-0683) is union-merged
    like notes.md and its path appended to the `unioned` list. An open ticket folder the merge leaves beside its closed
    copy is dropped (drop_stale_open, T-0723) and appended to the `dropped` list.
    Returns None with the merge staged; 'up to date' when ref brought nothing (no MERGE_HEAD, nothing staged); else
    (kind, detail) with the merge still in progress for the caller to abort: 'failed' (git merge failed with no
    conflicted path), 'conflict' (the conflicted paths outside the generated files and `theirs`, or the open ticket folders that
    hold edits their closed copy lacks, T-0738), 'merge-file' or
    'roadmap' (the failing command's output)."""
    try:
        gen, notes_rel = generated_files(wt, root)
    except tickets.Fail as e:
        return 'roadmap', str(e)
    p = git(wt, 'merge', '--no-ff', '--no-commit', ref)
    if p.returncode:
        conflicts = ('diff', '--name-only', '--diff-filter=U')
        conflicted = git_names(wt, *conflicts)
        if not conflicted:
            return 'failed', first_line((p.stderr or p.stdout).strip(), str(p.returncode))
        taken = set(git_names(wt, *conflicts, '--', *theirs)) if theirs else set()
        unions = set(git_names(wt, *conflicts, '--', *(f':(top,glob){g}' for g in union))) if union else set()
        outside = [x for x in conflicted if x not in gen and x not in taken and x not in unions]
        if outside:
            return 'conflict', ' '.join(outside)
        routes_p = tickets.file_base(root) / tickets.onboard.ROUTES_PATH
        routes_rel = routes_p.relative_to(wt).as_posix() if tickets.typed_declared(root) else None
        for path in conflicted:
            if path == routes_rel:  # T-1001: a text merge of what is outside the routes block, never --ours
                why = merge_routes_text(wt, path)
                if why:
                    return ('conflict', path) if why == 'conflict' else ('merge-file', f'{path}: {why}')
                git(wt, 'add', '--', path)
                continue
            by_union = path == notes_rel or (path in unions and path not in gen and path not in taken)
            if by_union:
                with tempfile.TemporaryDirectory() as td:
                    names = []
                    for n in (2, 1, 3):  # git merge-file <current> <base> <other>
                        stage = git(wt, 'show', f':{n}:{path}')
                        f = pathlib.Path(td) / f'stage{n}'
                        f.write_text(stage.stdout if stage.returncode == 0 else '', encoding='utf-8')
                        names.append(str(f))
                    u = git(wt, 'merge-file', '-p', '--union', *names)
                if u.returncode < 0 or u.returncode > 127:
                    return 'merge-file', f'{path}: {u.stderr.strip()}'
                gen.get(path, wt / path).write_text(u.stdout, encoding='utf-8')
                if path != notes_rel and unioned is not None:
                    unioned.append(path)
            elif path not in gen:
                if git(wt, 'checkout', '--theirs', '--', path).returncode:
                    git(wt, 'rm', '-q', '-f', '--', path)  # deleted on ref's side
                    continue
            elif git(wt, 'checkout', '--ours', '--', path).returncode:
                git(wt, 'checkout', '--theirs', '--', path)  # deleted on ours: the regeneration rewrites it anyway
            git(wt, 'add', '--', path)
    elif not in_merge(wt):
        return 'up to date'
    stale, why = drop_stale_open(wt, root)  # before the roadmap, which refuses the duplicate id (T-0723)
    if why:
        return 'conflict', f'stale open folder with edits (nothing dropped): {why}'  # T-0738
    if dropped is not None:
        dropped.extend(stale)
    r = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', str(root), 'roadmap'], cwd=str(wt),
                       env=ENV, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode:
        return 'roadmap', (r.stderr or r.stdout).strip() or str(r.returncode)
    present = [x for x, path_ in gen.items() if path_.exists()]
    if present:
        # `git add -- <path>` refuses a path under an ignored directory even when it is tracked (T-0597), so tracked
        # files go through `add -u` and only untracked, non-ignored ones through a plain add
        tracked = set(git_names(wt, 'ls-files', '--', *present))
        rest = [x for x in present if x not in tracked]
        ignored = set(git_names(wt, 'check-ignore', '--stdin', paths=rest)) if rest else set()
        rest = [x for x in rest if x not in ignored]  # a git-ignored untracked mailbox file is not a record
        if tracked:
            git_out(wt, 'add', '-u', '--', *sorted(tracked))
        if rest:
            git_out(wt, 'add', '--', *rest)
    return None


def merge_gate_close(ctx, lane, t, lock, ref, cell):
    """Step 5 for both lane kinds: first, outside the lock, wait_for_overlap; then under the merge lock in
    the integration worktree: refuse a dirty tree, record the paths ref brings in lane.files, merge ref
    --no-ff as `Merge <lane branch>: <id>`, run the gates (skipped when the merge left HEAD
    unchanged: an external branch already merged, as for its second ticket or a resume), close the
    ticket, and commit `close <id>`. cell is the Commit cell for an outcome before the merge stands (the
    lane commit, or an external branch's tip). Returns (outcome, commit)."""
    integ, rel, trel = ctx['integ_dir'], ctx['rel'], ctx['trel']
    wait_for_overlap(ctx, lane, t, ref)
    with lock:
        # uncommitted tracked edits in the integration tree: refuse before the merge, so neither
        # `reset --hard <before>` below can discard them (untracked files survive a reset)
        try:
            entries = git_names(integ, 'status', '--porcelain', '--no-renames', '--untracked-files=no')
        except Refuse as e:
            return f'integration status failed: {first_line(str(e))}', cell
        if entries:
            # only regenerable bookkeeping (roadmap, router, mailbox, notes.md, as `tickets.py new` or `roadmap`
            # leave it) is committed as one bookkeeping commit (#80); any other tracked change still refuses
            dirty = [entry[3:] for entry in entries]
            try:
                gen = generated_files(integ, integ / rel)[0]
            except tickets.Fail:
                gen = {}
            rest = [d for d in dirty if d not in gen]
            if rest:
                return f'integration dirty: {rest[0]}', cell
            if git(integ, 'add', '--', *dirty).returncode or \
                    git(integ, 'commit', '-q', '-m', f'bookkeeping: {", ".join(dirty)}').returncode:
                return f'integration dirty: {dirty[0]}', cell
            say(ctx, lane, t.id, f'bookkeeping: committed {", ".join(dirty)}')
        p = git(integ, 'diff', '--name-only', f'HEAD...{ref}')
        if p.returncode == 0:
            lane.files.update(ln for ln in p.stdout.splitlines() if ln)
        cls, why = gate_class(ctx, ref)
        lane.gate = cls
        say(ctx, lane, t.id, 'gate: light' if cls == 'light' else f'gate: full ({why})')
        before = git_out(integ, 'rev-parse', 'HEAD')
        # a conflict only in the generated roadmap, router and mailbox files or notes.md is resolved and they are
        # regenerated for the merged tree (T-0565); one in a merge_union path is union-merged (T-0683); one anywhere
        # else still stops the merge
        unioned, dropped = [], []
        m = merge_generated(integ, ref, integ / rel, union=tickets.merge_union_globs(integ / rel), unioned=unioned,
                            dropped=dropped)
        if m not in (None, 'up to date'):
            if not in_merge(integ) or git(integ, 'merge', '--abort').returncode:
                git(integ, 'reset', '-q', '--hard', before)
            kind, detail = m
            if kind == 'conflict':
                return f'merge conflict: {detail}', cell
            return f'merge failed: {first_line(detail, kind)}', cell
        for d in dropped:
            say(ctx, lane, t.id, f'dropped stale open folder {d}: its ticket is closed on {ctx["integration"]}')
        if unioned:
            # a union can break syntax: the repo's merge_union_gate checks it before the merge commit, and the full
            # gate set runs after it, whatever the light class said
            say(ctx, lane, t.id, f'union-merged: {" ".join(unioned)}')
            if cls == 'light':
                cls = lane.gate = 'full'
                say(ctx, lane, t.id, 'gate: full (union-merged)')
            ugate = tickets.merge_union_gate(integ / rel)
            if ugate and subprocess.run(['bash', '-c', ugate], cwd=str(integ), env=ENV, stdin=subprocess.DEVNULL,
                                        capture_output=True, text=True).returncode:
                git(integ, 'merge', '--abort')
                git(integ, 'reset', '-q', '--hard', before)
                return f'union gate red: {ugate}', cell
        if m is None:
            c = git(integ, 'commit', '-q', '--no-edit', '-m', f'Merge {lane.branch}: {t.id}')
            if c.returncode:
                git(integ, 'merge', '--abort')
                git(integ, 'reset', '-q', '--hard', before)
                return f'merge failed: {first_line(c.stderr or c.stdout, f"rc={c.returncode}")}', cell
        merge_sha = git_out(integ, 'rev-parse', 'HEAD')
        gates = ctx['light_gates'] if cls == 'light' else ctx['gates']
        if cls == 'light' and (integ / 'package.json').is_file() and not (integ / 'node_modules').exists():
            gates = light_installs(ctx) + gates  # T-0742: the full set's install first; the light set needs it too
        if merge_sha == before:  # nothing new came in, so there is nothing to gate
            say(ctx, lane, t.id, f'{lane.branch} already merged: nothing new, gates skipped')
            gates = []
        for k, gate in enumerate(gates, 1):
            got = gate_receipt.reuse(integ, gates[k - 1:], (integ / rel, ctx['root']))
            if got:  # REUSE-MERGE
                say(ctx, lane, t.id, receipt_line(gate, got))
                continue
            stem = f'gate-{lane.name}-{t.id}-{k}-a'
            pat = re.compile(re.escape(stem) + r'(\d+)\.log$')
            n = 1 + max((int(m.group(1)) for f in ctx['logs'].iterdir() if (m := pat.match(f.name))), default=0)
            genv = lane_port_env(dict(ENV, FANOUT_RUN_ID=ctx['run_id']), lane)
            for attempt in (1, 2):  # a gate that waited out the lock's timeout is retried once (T-0456)
                glog = ctx['logs'] / f'{stem}{n}.log'
                rc = run_gate(gate_argv(ctx, lane, t, gate), str(integ), genv, glog, ctx['run_id'])
                logtext = ''
                if rc in (0, 3, 5):
                    try:
                        logtext = log_tail(glog)
                    except OSError:
                        pass
                waited = gate_timeout(rc, logtext)
                if waited is None:
                    break
                if attempt == 2:
                    git_out(integ, 'reset', '-q', '--hard', before)
                    return f'gate waited {waited} s for a slot, not run: {gate}', cell
                say(ctx, lane, t.id, f'gate waited {waited} s for a slot, not run: {gate} (retrying once)')
                n += 1
            vacuous, eff = gate_decision(rc, logtext, gate, ctx.get('allow_empty_gate'))
            if vacuous:
                if eff:
                    git_out(integ, 'reset', '-q', '--hard', before)
                    return f'gate vacuous: {gate} ran no tests (--allow-empty-gate accepts it)', cell
                say(ctx, lane, t.id, f'gate vacuous accepted (--allow-empty-gate): {gate}')
            elif rc:
                git_out(integ, 'reset', '-q', '--hard', before)
                hint = ''
                if (integ / 'package.json').is_file() and not (integ / 'node_modules').exists():
                    hint = ' (no node_modules in the gate worktree: start the gate with `npm ci && ...`)'
                try:  # T-0768: name the gate log and the line that failed, as the sync path names its log
                    bad = gate_fail_line(log_tail(glog))
                except OSError:
                    bad = ''
                return f'red: {" ".join(gate.split())} rc={rc} (log {glog}){": " + bad if bad else ""}{hint}', cell
        folder = integ / trel / t.slug
        rec_trees = owner_dirs(ctx, 'records', t.id, lane=lane.dir)  # an external lane has no lane dir: ctx['lane_wt']
        if len(rec_trees) > 1:  # the lane owns the records; the primary fallback is read in place, never copied in
            src = rec_trees[0] / trel / t.slug
            # a gitignored trail (T-0477) is not tracked in the integration tree: the lane's folder is copied in
            if src.is_dir() and not git_out(integ, 'ls-files', '--', (trel / t.slug).as_posix()).strip():
                shutil.copytree(str(src), str(folder), dirs_exist_ok=True)
            copy_lane_records(src, folder)
        if ctx.get('land') and ctx['kinds'].get(t.id, ('', None))[0] == 'solo':
            record_solo_lane(folder, ctx['kinds'][t.id][1])
        rec = order.records_dir(folder)
        has_filer = any(rec.glob('filer-L*.md')) or any(folder.glob('filer-L*.md'))
        argv = [sys.executable, str(SCRIPTS / 'tickets.py'), '--root', rel.as_posix(), 'close', t.slug]
        if close_reason(ctx, t, has_filer=has_filer, folder=folder):
            argv += ['--reason', close_reason(ctx, t, cls, has_filer, folder)]
        elif has_filer:
            argv.append('--filer')
        if ctx['rewrite_refs']:
            argv.append('--rewrite-refs')
        pre = porcelain(integ)
        p = subprocess.run(argv, cwd=str(integ), stdin=subprocess.DEVNULL, env=ENV, capture_output=True, text=True)
        if p.returncode:
            # the close wrote nothing; drop any copied files so a later close commit cannot sweep them in
            git(integ, 'clean', '-fdq', '--', (trel / t.slug).as_posix())
            why = f'merged, close refused: {first_line(p.stderr or p.stdout, f"rc={p.returncode}")}'
            if not ctx['rewrite_refs'] and '--rewrite-refs' in (p.stderr or '') + (p.stdout or ''):
                why += '; fanout.py run --rewrite-refs rewrites them'
            return why, merge_sha[:7]
        for line in ticket_notes(p):  # T-1230, T-1330: what a close that succeeded could not do
            say(ctx, lane, t.id, line)
        relp = rel.as_posix()
        changed = {path for _, path in porcelain(integ) - pre}
        extra = sorted(path for path in changed
                       if relp != '.' and path != relp and not path.startswith(relp + '/'))
        # lean records: the closed folder's records move to its runtime records dir; only the handoff, a committed
        # skips.md, and what the folder tracked before the merge (legacy records, no migration) stay in git
        cf = closed_folder(integ / trel, t.slug)
        kept = {pathlib.PurePosixPath(x).relative_to((trel / t.slug).as_posix()).as_posix()
                for x in git_names(integ, 'ls-tree', '-r', '--name-only', before, '--', (trel / t.slug).as_posix())}
        # T-0878 (GitHub #85): a skips.md the merge brought in tracked stays tracked, as tickets.py move_skips (T-0797)
        if git_out(integ, 'ls-tree', '--name-only', 'HEAD', '--', (trel / t.slug / 'skips.md').as_posix()).strip():
            kept.add('skips.md')
        if cf is not None:
            move_closed_records(cf, folder, kept)
        ad = git(integ, 'add', '-A', '--', relp, *extra)
        # T-0477: a gitignored trail (copied into the worktrees, never committed) leaves nothing to stage, and git
        # exits 1 for it after staging the rest
        if ad.returncode and 'ignored by one of your .gitignore' not in ad.stderr:
            raise RuntimeError(f'git add -A -- {relp} failed: {ad.stderr.strip()}')
        if cf is not None:
            crel = cf.relative_to(integ).as_posix()
            drop = [x for x in git_names(integ, 'ls-files', '--', crel)
                    if (r := pathlib.PurePosixPath(x).relative_to(crel).as_posix()) != 'handoff.md' and r not in kept]
            if drop:
                git_out(integ, 'rm', '-q', '-f', '--', *drop)
        if git(integ, 'diff', '--cached', '--quiet').returncode:
            git_out(integ, 'commit', '-q', '-m', f'close {t.id}')
        if cf is not None:  # mirror the closed ticket's records into the main checkout
            src_rec = runtime_records(cf)
            if src_rec.is_dir():
                primary = owner_dirs(ctx, 'records', t.id)[-1]
                dst_rec = order.records_dir(runtime_records(primary / cf.relative_to(integ)), create=True)
                lanes.copy_newer(src_rec, dst_rec)
        return 'merged', (ctx.get('carried') or merge_sha)[:7]


def run_lane(ctx, lane, lock):
    cond = ctx['cond']
    try:
        stopped = False
        for t in lane.tickets:
            if stopped:
                outcome, commit = 'skipped', ''
            else:
                try:
                    outcome, commit = run_ticket(ctx, lane, t, lock)
                except Exception as e:  # a git or IO failure mid-ticket: record it, stop the lane
                    outcome, commit = f'error: {first_line(str(e), type(e).__name__)}', ''
                stopped = outcome != 'merged'
                if stopped and lane.dir is not None:  # an external lane has no tree here and its branch is not ours
                    # a stopped ticket's work stays on the lane branch as a wip commit, never merged
                    sha = wip_commit(lane.dir, t.id, outcome)
                    if sha:
                        say(ctx, lane, t.id, f'wip {sha} on {lane.branch}')
                        commit = commit or f'wip {sha}'
            lane.results.append((t.id, outcome, commit))
            with cond:  # a later lane waiting on this one rechecks its overlap now
                cond.notify_all()
            say(ctx, lane, t.id, outcome)
    finally:
        with cond:
            lane.done = True
            cond.notify_all()


def report(ctx):
    integ = ctx['integ_dir']
    tip = git(integ, 'rev-parse', 'HEAD').stdout.strip()
    out = ['# fanout report', '', f"- Run: `{ctx['run_id']}`",
           f"- Integration branch: `{ctx['integration']}` at `{tip}`"
           + (' (reused)' if ctx['reuse'] else f" (from `{ctx['start'][:12]}`)"),
           f'- Integration worktree: `{integ}`']
    for x in ctx['lanes']:
        if ctx.get('land'):  # a landed branch is an agent's lane, not a registered external one (T-0730)
            out.append(f'- Lane `{x.name}`: `{x.wt}` (branch `{x.branch}`)' if x.wt
                       else f'- Lane `{x.name}`: branch `{x.branch}`')
        elif x.external:  # the branch tip now (fanout never writes it), else the tip preflight saw
            sha = git(ctx['cwd'], 'rev-parse', '-q', '--verify', f'refs/heads/{x.branch}^{{commit}}').stdout.strip()
            out.append(f'- Lane `{x.name}`: external branch `{x.branch}` at `{sha or x.tip}`')
        else:
            out.append(f'- Lane `{x.name}`: `{x.dir}` (branch `{x.branch}`)')
    if ctx['gates']:
        out += [f'- Gate {k}: `{g}`' for k, g in enumerate(ctx['gates'], 1)]
    else:
        out.append('- No gates given: merges were not gated.')
    out.append(f"- Logs: `{ctx['logs']}`")
    lanes = ctx['lanes']
    overlap = [f'- Overlap: `{x.name}` and `{y.name}`: ' + ', '.join(f'`{f}`' for f in sorted(x.files & y.files))
               for k, x in enumerate(lanes) for y in lanes[k + 1:] if x.files & y.files]
    out += overlap or ['- Overlap: none']
    if 'closes' in ctx:  # run only: each closed lane, each lane kept open, and the integration tree
        out += [f'- {line}' for line in ctx['closes']]
        out.append(f"- lane still open: {integ} (integration: stays until main contains {ctx['integration']})")
    for lane in ctx['lanes']:
        for tid, _outcome, _commit in lane.results:
            if tid in ctx['kinds']:
                kind, tier = ctx['kinds'][tid]
                out.append(f'- Lane for `{tid}`: {kind}' + (f' (level {tier}: {solo_model_label(tier)})' if tier else ''))
    out += ['', '| Lane | Ticket | Outcome | Commit |', '|---|---|---|---|']
    for lane in ctx['lanes']:
        for tid, outcome, commit in lane.results:
            out.append(f'| {lane.name} | {tid} | {cell(outcome)} | {commit or "-"} |')
    text = '\n'.join(out) + '\n'
    (ctx['lanes_dir'] / 'report.md').write_text(text, encoding='utf-8')
    return text


def refuse_overlap(ctx):
    """Refuse (run and prep alike) two tickets in different lanes whose planned scope overlaps, unless --allow-overlap."""
    if ctx['allow_overlap']:
        return
    pairs, _ = overlap_pairs(ctx)
    if pairs:
        la, ta, lb, tb, paths = pairs[0]
        raise Refuse(f"{ta.id} (lane {la.name}) and {tb.id} (lane {lb.name}) plan to change the same "
                     f"files ({', '.join(paths)}): run them in one lane, or pass --allow-overlap and let "
                     f"the merge-time wait serialize them")


def sweep_lanes(top):
    """Remove the tree of every retired plugin lane before a run starts (lanes.py sweep --apply), its branch kept, unless `lane_sweep: off` in
    .sdlc/config. Prints each result line as `lanes sweep: <line>`, but not the rows of the primary checkout and of trees
    without a lane record, which no run opened; an error is printed too and never blocks the run."""
    try:
        if lanes.config(top)['lane_sweep'] == 'off':
            return
        res, _ = lanes.sweep(apply=True, cwd=str(top))
    except lanes.LaneError as e:
        print(f'lanes sweep: {e}', flush=True)
        return
    for r in res:
        if r.get('row') in ('primary', 'manual'):
            continue
        for line in (r.get('message') or '').splitlines():
            print(f'lanes sweep: {line}', flush=True)


def close_lanes(ctx):
    """After the run, close each regular lane whose every ticket merged (lanes.py writes the archive ref first); a
    stopped lane, or one whose close refuses, keeps its tree and WIP commit. Sets ctx['closes'] to the report lines."""
    lines = []
    for lane in ctx['lanes']:
        if lane.external:
            continue
        bad = next((o for _, o, _ in lane.results if o != 'merged'), None)
        if bad is None and lane.results:
            try:
                r = lanes.close_lane(str(lane.dir), cwd=str(owner_dirs(ctx, 'lane-close')[0]))  # LANE-CLOSE
            except lanes.LaneError as e:
                r = dict(rc=1, message=str(e))
            msg = first_line(r['message'], f"rc={r['rc']}")
            if not r['rc']:
                lines.append(msg)
                continue
            bad = msg
        lines.append(f'lane still open: {lane.dir} ({bad or "no tickets ran"})')
    ctx['closes'] = lines


def cmd_run(a):
    try:
        ctx = preflight(a, copy_ignored=True)
        if a.dry_run:
            print_plan(ctx)
            return 0
        # fanout mints its own id on every run; an inherited SDLC_ATTEMPT_ID belongs to a role attempt
        ctx['run_id'] = 'fanout-' + uuid.uuid4().hex[:12]
        refuse_overlap(ctx)
        sweep_lanes(ctx['top'])
        setup(ctx)
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    lock = MergeLock(ctx['lanes_dir'] / 'merge.lock')
    ctx['cond'] = threading.Condition()  # wait_for_overlap waits on it; run_lane notifies it
    threads = [threading.Thread(target=run_lane, args=(ctx, lane, lock), name=lane.name, daemon=True)
               for lane in ctx['lanes']]
    for k, th in enumerate(threads):
        if k and ctx['stagger'] > 0:  # a gap between lane starts: 16 sessions at once is how a plan limit is hit
            time.sleep(ctx['stagger'])
        th.start()
    for th in threads:
        th.join()
    close_lanes(ctx)  # after every join, never inside run_lane: no lane thread races a close
    text = report(ctx)
    print()
    print(text, end='')
    results = [r for lane in ctx['lanes'] for r in lane.results]
    ok = bool(results) and all(outcome == 'merged' for _, outcome, _ in results)
    return 0 if ok else 1


# ---------- sub-agent lanes: prep and land (T-0285) ----------

def subagent_name(tid):
    """The sub-agent name of a solo ticket: <ticket>-solo, so the host puts it on branch worktree-<name>."""
    return f'{tid}-solo'


def subagent_head(tid, title, tier, limit=50):
    """The first prompt line, at most 50 characters (T-0363, docs/references/subagent-list-style.md): `T-0153 harness coverage | solo L2`."""
    tail = f' | solo {tier}'
    room = limit - len(tid) - len(tail) - 1
    cut = title[:room] if room > 0 else ''
    if cut and len(title) > room and title[room] != ' ' and ' ' in cut:
        cut = cut.rsplit(' ', 1)[0]
    cut = cut.strip(' ,.;:-')
    return f'{tid} {cut}{tail}' if cut else f'{tid}{tail}'


# T-0756: the host sandbox refuses every git command in its worktree, so the brief asks for none; prep refuses a base the
# host's origin branch lacks (host_base_refusal), so the worktree it cuts already holds the ticket folder
SOLO_SYNC = ('Base sha: {sha}. Run no git command: the host worktree sandbox refuses it. If the handoff is missing from your '
             'worktree, stop with a blocked report. {export}.\n')


def remote_default(top):
    """The remote-tracking branch the host cuts a sub-agent worktree from: origin/HEAD, else origin/main or origin/master;
    None when the repo has none (the host then cuts from the local HEAD)."""
    head = git(top, 'symbolic-ref', '-q', '--short', 'refs/remotes/origin/HEAD').stdout.strip()
    for ref in ([head] if head else []) + ['origin/main', 'origin/master']:
        if git(top, 'rev-parse', '-q', '--verify', f'refs/remotes/{ref}^{{commit}}').returncode == 0:
            return ref
    return None


def host_base_refusal(ctx):
    """T-0756: why prep refuses, or ''. A solo lane runs in a host worktree cut from the remote default branch, where the
    solo can run no git, so the base sha (HEAD, the sha subagent_dispatch writes) must already be reachable from it."""
    if not any(lane_decision(ctx, tickets.ticket_dir(ctx['root']) / t.slug)[0] == 'solo' and solo_tier(t.size)
               for lane in ctx['lanes'] for t in lane.tickets):
        return ''
    ref = remote_default(ctx['top'])
    if not ref or git(ctx['top'], 'merge-base', '--is-ancestor', 'HEAD', f'refs/remotes/{ref}').returncode == 0:
        return ''
    base = git(ctx['top'], 'rev-parse', 'HEAD').stdout.strip()
    return (f'base {base} is not on {ref}, the branch the host cuts each sub-agent worktree from, and the solo there can run '
            f'no git: push it first (git push origin HEAD:{ref.split("/", 1)[1]}; when the remote may already have it, git fetch origin first), then rerun prep')


def subagent_dispatch(ctx, t, tier):
    """The Agent call for one solo ticket: a background sub-agent in its own worktree, told to commit `<id>: <title>`."""
    tier = solo_tier(tier)
    model, effort, _ = SOLO_TIERS[tier]
    name = subagent_name(t.id)
    handoff = (ctx['trel'] / t.slug / 'handoff.md').as_posix()
    import dispatch  # same scripts/ dir: handoff_locator quotes a spaced path for the spawn gate
    # T-0669: the records dir holds the dispatch record; the spawn gate reads it from this prompt line
    artifacts = os.path.relpath(order.records_dir(tickets.ticket_dir(ctx['root']) / t.slug), ctx['top'])
    # T-0682: the report is read from the records dir of this checkout (absolute, outside the host worktree) by the parent
    result = str(pathlib.Path(ctx['top'], artifacts, f'{name}.md').resolve())
    import solo_run  # same scripts/ dir: the shared Report file and pointer lines
    # T-0759: the solo cannot write outside its host worktree, so its brief names this worktree-relative copy in the Report file
    # line, the end line and the write instruction; `result` stays the primary path, where record and advance read the report
    host_report = (pathlib.Path(artifacts) / f'{name}.md').as_posix()
    base_sha = subprocess.run(['git', '-C', str(ctx['top']), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip() or None
    verifier = None
    if tier in SOLO_VERIFIED:  # prepared against the sub-agent worktree once the solo reports; the level is the ticket's at prep
        verifier = ' '.join(shlex.quote(x) for x in (
            sys.executable, str(SCRIPTS / 'dispatch.py'), 'prepare', '--solo-model', model, 'verifier', solo_verifier(ctx['top'] / handoff),
            f'{HOST_WORKTREES}/{name}/{handoff}'))
    return solo_run.solo_spawn({'subagent_type': f'sdlc:solo-{tier}', 'name': name, 'description': ' '.join(([t.id, 'solo', tier] + t.title.split())[:5]),  # 3 to 5 words
            'model': model, 'effort': effort,
            'prompt': SOLO_SUBAGENT_PROMPT.format(head=subagent_head(t.id, t.title, tier), handoff=handoff, id=t.id, title=t.title,
                                                  artifacts=dispatch.handoff_locator(pathlib.Path(artifacts).as_posix()),
                                                  report=solo_run.report_lines(host_report, handoff, base_sha),
                                                  host_report=host_report,
                                                  sync=SOLO_SYNC.format(sha=base_sha, export=dispatch.base_export(base_sha)) if base_sha else ''),
            'run_in_background': os.environ.get('SDLC_HEADLESS') != '1', 'isolation': 'worktree',
            'ticket': t.id, 'tier': tier, 'prune': False, 'branch': f'worktree-{name}', 'worktree': f'{HOST_WORKTREES}/{name}',
            'handoff': handoff, 'verifier': verifier, 'result': result,
            'base_sha': base_sha})


def write_solo_row(taskdir, tier, file=''):
    """Append the unpriced `role solo` row of a sub-agent lane to the ticket's runs.jsonl; returns its attempt_id (T-0331).
    file is the name of the solo's report file in the records dir (T-0682)."""
    import solo_run
    model, effort, _ = solo_run.TIERS[solo_run.tier_of(tier)]
    attempt = uuid.uuid4().hex
    rec = solo_run.build_record(tier, 'claude', model, effort, None, attempt, time.monotonic(), 0)
    rec.update(transport='subagent', cost_reason='subagent usage not priced', duration_ms=None, turns=None, file=file)
    solo_run.append(taskdir, rec)
    return attempt


def solo_record(d, taskdir, tier, top=None):
    """The dispatch file of a sub-agent solo lane: the Agent call plus the keys dispatch.py solo_dispatch reads, an absolute
    handoff and the records dir as artifacts_dir, so `dispatch.py record` and `advance` price its row (T-0744). top, the
    checkout `prep` ran in, adds `tree`, the host worktree the solo builds in, which `advance` prepares the verifier on (T-0747)."""
    import solo_run
    taskdir = pathlib.Path(taskdir).resolve()
    rec = {**d, 'role': 'solo', 'level': solo_run.TIERS[tier][2], 'handoff': str(taskdir / 'handoff.md'),
           'artifacts_dir': str(order.records_dir(taskdir))}
    if top is not None and d.get('worktree'):
        rec['tree'] = str(pathlib.Path(top).resolve() / d['worktree'])
    return rec


def price_solo_row(taskdir, tier, transcript, tokens):
    """Price the lane's unpriced solo row from the sub-agent transcript (or notice tokens); the price, or None."""
    import solo_run
    f = order.records_dir(taskdir) / 'runs.jsonl'
    if not f.is_file() or (not transcript and tokens is None):
        return None
    for line in reversed(f.read_text(encoding='utf-8').splitlines()):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and r.get('role') == 'solo' and r.get('usage') is None and r.get('attempt_id'):
            return solo_run.complete(taskdir, r['attempt_id'], tier, transcript, tokens)
    return None


def land_command(ctx, branch, tid):
    """The `fanout.py land` command for one finished branch, pinning the run's integration branch, base, lanes dir and gates."""
    argv = [sys.executable, str(SCRIPTS / 'fanout.py'), 'land', branch, '--ticket', tid,
            '--integration', ctx['integration'], '--base', ctx['start'], '--lanes-dir', str(ctx['lanes_dir'])]
    if ctx['root'] != ctx['top'] / '.sdlc':
        argv += ['--root', os.path.relpath(ctx['root'], ctx['cwd'])]
    for g in ctx['gates']:
        argv += ['--gate', g]
    for g in ctx.get('light_gates') or []:
        argv += ['--light-gate', g]
    for spec in ctx.get('gate_needs') or []:
        argv += ['--gate-need', spec]
    if ctx['allow_empty_gate']:
        argv.append('--allow-empty-gate')
    if ctx['rewrite_refs']:
        argv.append('--rewrite-refs')
    return ' '.join(shlex.quote(x) for x in argv)


def host_record_path(top, name):
    """<lanes root>/host/<name>.lane.json, the host lane record lanes.host_record writes (lanes root from .sdlc/config)."""
    return lanes.Ctx(str(top)).root / 'host' / f'{name}.lane.json'


def rebind_host_record(top, name, leaf, branch, tid, into=None, start=None):
    """Rebind the provisional host record <name>.lane.json to <leaf>.lane.json on branch (the tree the host made, named
    agent-<agent_id>), keeping its into and base (into and start when it gives none), and remove the provisional one;
    the `host record: ...` line to print. fanout land after a merge (T-0452) and dispatch.py record/advance with
    --agent-id (T-0763) call it. None, writing nothing, when <leaf>.lane.json exists and the provisional one does not:
    record or advance already rebound it, and a second rewrite would move its base to the land start."""
    prov = host_record_path(top, name)
    if not prov.is_file() and host_record_path(top, leaf).is_file():
        return None
    old = lanes.read_json(prov) or {}
    try:
        lanes.host_record(leaf, branch=branch, into=into or old.get('into'), tickets=old.get('tickets') or [tid],
                          base=old.get('base_sha') or old.get('base') or start, cwd=str(top))
    except (lanes.LaneError, OSError) as e:
        return f'host record: not written ({e})'
    with contextlib.suppress(OSError):
        prov.unlink()
    return f'host record: {host_record_path(top, leaf)} (rebound from {prov.name})'


def write_host_record(ctx, name, branch, tid, base=None):
    """Write the host lane record of a sub-agent lane (kind host, into the integration branch); its path, or why not."""
    try:
        lanes.host_record(name, branch=branch, into=ctx['integration'], tickets=[tid], base=base or ctx['start'],
                          cwd=str(ctx['top']))
        return str(host_record_path(ctx['top'], name))
    except (lanes.LaneError, OSError) as e:
        return f'not written ({e})'


def print_prep(ctx):
    """The prep plan: per ticket the lane, then the dispatch JSON of a solo ticket or the tree commands of a full one.
    Returns 4 when a ticket stops at the budget gate, else 0."""
    out = ['fanout prep (sub-agent lanes: creates only each solo ticket\'s <name>.dispatch.json in its records dir, the record the spawn gate checks, '
           'and its host lane record <lanes root>/host/<name>.lane.json)']
    if ctx['reuse']:
        out.append(f"integration branch {ctx['integration']} exists at {ctx['start']}: land reuses it")
    else:
        out.append(f"base: {ctx['start']} ({ctx['base']})")
        out.append(f"integration branch: {ctx['integration']} (the first land creates it at the base)")
    if ctx.get('integ_reused'):
        out.append(f"integration worktree: {ctx['integ_dir']} (reused)")
    else:
        out.append(f"integration worktree: {ctx['integ_dir']} (the first land creates it)")
    out.append(f"ticket root in each worktree: {ctx['rel'].as_posix()}")
    n_reg = sum(1 for x in ctx['lanes'] if not x.external)
    out.append(f"lane cap: {n_reg} lane(s) of at most {ctx['max_lanes']} (--max-lanes); stagger: {ctx['stagger']} s "
               f"between spawns (--stagger): the parent spaces its Agent calls")
    rc = 0
    for lane in ctx['lanes']:
        out.append(f'lane {lane.name}: its tickets run one after another; spawn the next after the previous one lands')
        for k, t in enumerate(lane.tickets):
            out.append(f'  {t.id} {t.slug}: {t.title}')
            taskdir = tickets.ticket_dir(ctx['root']) / t.slug
            kind, why = lane_decision(ctx, taskdir)
            tier = solo_tier(t.size) if kind == 'solo' else None
            if kind == 'solo' and tier is None:
                kind, why = 'full', f'size {t.size or "unset"} has no solo level'
            shown = f'solo, level {tier}: {solo_model_label(tier)}' if tier else kind
            out.append(f'    lane: {shown} ({why})')
            if tier:
                import solo_run  # same scripts/ dir: the budget gate a solo lane starts through
                hold = solo_run.budget_hold(taskdir)
                if hold:
                    out.append(f"    blocked: budget gate: budget.py ack (budget {hold['percent']}%: ask the user); no dispatch")
                    rc = 4
                    continue
                d = subagent_dispatch(ctx, t, tier)
                d['attempt_id'] = write_solo_row(taskdir, tier, pathlib.Path(d['result']).name)  # the unpriced row `land --transcript` prices (T-0331)
                # The spawn gate (hooks/block-role-spawn.sh) finds this record in the prompt's Artifacts dir, the records
                # dir, as solo_run.dispatch_json writes it (T-0669); the task folder keeps only tracked records.
                stem = subagent_name(t.id)
                (order.records_dir(taskdir, create=True) / f"{stem}.dispatch.json").write_text(
                    json.dumps(solo_record(d, taskdir, tier, ctx['top']), indent=2) + '\n', encoding='utf-8')  # T-0744/T-0740: dispatch.py record and advance read it
                out.append(f"    branch: {d['branch']}; worktree: {d['worktree']} (host-made at the spawn)")
                out.append(f"    host record: {write_host_record(ctx, stem, d['branch'], t.id)}")
                out.append(f"    dispatch {t.id}:")
                out.append('\n'.join('    ' + ln for ln in json.dumps(d, indent=2).splitlines()))
                if d['verifier']:
                    out.append(f"    verifier (after the solo reports; commit its result on {d['branch']}): {d['verifier']}")
                out.append(f"    land: {land_command(ctx, d['branch'], t.id)}")
            else:
                tree = ctx['lanes_dir'] / lane.name
                out.append(f'    full: driven by the parent factory, not a lane process (skills/fanout/SKILL.md): '
                           f'roles run as sub-agents against {tree}, each brief carrying `Tree: {tree}`')
                if k == 0:
                    out.append('    tree: ' + ' '.join(['python3', shlex.quote(str(SCRIPTS / 'lanes.py')), 'open', lane.name, '--kind', 'fanout']
                                                   + [x for tt in lane.tickets for x in ('--ticket', tt.id)]
                                                   + ['--base', ctx['start'], '--into', shlex.quote(ctx['integration']),
                                                      '--path', shlex.quote(str(tree)), '--branch', shlex.quote(lane.branch), '--no-claim']))
                else:
                    out.append(f"    sync: git -C {tree} merge --ff --no-edit {ctx['integration']}")
                out.append(f"    commit: git -C {tree} {LANE_ADD_SH[4:]} && git -C {tree} commit -m {shlex.quote(f'{t.id}: {t.title}')}")
                out.append(f"    land: {land_command(ctx, lane.branch, t.id)}")
    out += plan_overlap(ctx)
    if ctx['gates']:
        out += [f'gate {k}: {g}' for k, g in enumerate(ctx['gates'], 1)]
    else:
        out.append('gates: none given (merges will not be gated)')
    out += [f'light gate {k}: {g} (a merge inside light_scope; else the gates above)'
            for k, g in enumerate(ctx.get('light_gates') or [], 1)]
    if deps_note(ctx):
        out.append(deps_note(ctx))
    out.append(f"logs: {ctx['logs']}")
    out += [f'no lane: {tid} ({why})' for tid, why in ctx.get('dropped') or []]  # T-0741: last, so a long plan never buries them
    print('\n'.join(out))
    return rc


def cmd_prep(a):
    try:
        ctx = preflight(a, reuse_integ=True)
        probe = git(ctx['top'], 'check-ignore', '-q', f'{HOST_WORKTREES}/x')
        if probe.returncode == 1:
            raise Refuse(f'{HOST_WORKTREES}/ is not gitignored: the host puts each sub-agent worktree there; add '
                         f'{HOST_WORKTREES}/ to .gitignore (and exclude it from watchers)')
        if probe.returncode:
            raise Refuse(f'git check-ignore {HOST_WORKTREES}/x failed: {probe.stderr.strip() or probe.returncode}')
        refuse_overlap(ctx)
        why = host_base_refusal(ctx)
        if why:
            raise Refuse(why)
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    sweep_lanes(ctx['top'])  # after every refusal, so a refused prep changes nothing
    load_cap(ctx, a)
    warn_uncapped_gates(ctx)
    return print_prep(ctx)


# T-0699: gate runners that ignore SDLC_GATE_WORKERS unless told: (runner, command pattern, cap pattern, flag to add)
UNCAPPED_RUNNERS = (
    ('node --test', re.compile(r'\bnode\s(?:[^|;&]*\s)?--test(?![-\w])'), re.compile(r'--test-concurrency\b'), '--test-concurrency'),
    ('vitest', re.compile(r'\bvitest\b'), re.compile(r'--maxWorkers\b|\bVITEST_MAX_WORKERS='), '--maxWorkers'),
    ('playwright', re.compile(r'\bplaywright\b'), re.compile(r'--workers\b'), '--workers'),
    ('jest', re.compile(r'\bjest\b'), re.compile(r'--maxWorkers\b'), '--maxWorkers'),
)


def warn_uncapped_gates(ctx):
    """T-0699: one `warning:` line per gate that runs a test runner with no worker cap; never changes the exit code."""
    for gate in list(ctx.get('gates') or []) + list(ctx.get('light_gates') or []):
        for name, runs, capped, flag in UNCAPPED_RUNNERS:
            if runs.search(gate) and not capped.search(gate):
                print(f'warning: gate runs {name} with no worker cap; add {flag}=$SDLC_GATE_WORKERS')
                break


def load_cap(ctx, a):
    """T-0700: read the gate-lock ledger and the load; over the effective max_load (T-0697's CPU default applies) keep
    the first regular lane only, unless --force. Prints the live holders from other repos. A ledger that cannot be read
    changes nothing."""
    import gate_lock  # same scripts/ dir: the machine-wide ledger, the policy and the load
    try:
        d = gate_lock.status_data(gate_lock.state_root())
    except (gate_lock.GateError, OSError) as e:
        print(f'prep: gate-lock ledger unreadable ({e}): lanes not capped by load')
        return
    me = gate_lock.repo_identity(str(ctx['top']))
    others = sum(1 for g in d['grants'] if g['state'] != 'dead' and g['repo'] != me)
    print(f'prep: {others} live gate-lock holder(s) from other repos')
    load, regular = d.get('load'), [x for x in ctx['lanes'] if not x.external]
    if not load or load['value'] is None or load['value'] <= load['max_load'] or len(regular) < 2:
        return
    if getattr(a, 'force', False):
        print(f"prep: load {load['value']:.1f} over {load['max_load']}: --force opens all {len(regular)} lanes")
        return
    print(f"prep: load {load['value']:.1f} over {load['max_load']}: opening 1 of {len(regular)} lanes")
    why = f"load cap: load {load['value']:.1f} over {load['max_load']}; --force opens all {len(regular)} lanes"
    ctx['dropped'] = [(t.id, why) for x in regular[1:] for t in x.tickets]  # T-0741: print_prep names each one
    ctx['lanes'] = [x for x in ctx['lanes'] if x.external or x is regular[0]]


def branch_names(cwd, ref, prefix):
    """The file names directly under <prefix>/ at ref (git objects, no checkout); empty when ref or dir is missing."""
    try:
        names = git_names(cwd, 'ls-tree', '--name-only', ref, prefix + '/' if prefix != '.' else '')
    except Refuse:
        return set()
    return {pathlib.PurePosixPath(x).name for x in names}


def branch_born(cwd, ref, integration=None):
    """Epoch seconds of the oldest reflog entry of ref (the lane branch's creation); when it keeps no reflog, the
    committer time of the oldest commit on ref that integration does not hold (T-0989); None when neither exists."""
    p = git(cwd, 'reflog', 'show', '--format=%ct', ref)
    out = p.stdout.split() if p.returncode == 0 else []
    if out and out[-1].isdigit():
        return int(out[-1])
    if not integration:
        return None
    p = git(cwd, 'log', '--format=%ct', f'{integration}..{ref}')
    times = [int(x) for x in p.stdout.split() if x.isdigit()] if p.returncode == 0 else []
    return min(times) if times else None


def branch_verdict(ctx, ref, t, with_held=False, primary=None):
    """'pass', 'fail', ... or None: the newest verifier result in the integration worktree's runtime records dir for
    the ticket (runtime_records, the copy land_ticket made from the lane worktree's records dir); when it holds none,
    the newest task-dir verifier result committed on ref that the integration branch does not hold yet (read from git
    objects into a temp dir, never from a tree); when that finds none either, the newest one in records dir primary,
    the main checkout's, where `dispatch.py prepare --tree <lane>` records a verifier of a primary-checkout handoff
    (T-0720). With with_held, the pair (verdict, held): held is the subjects or owners of a `fail` result's `deferred:`
    or `unmet-dependency:` note (steps.held_note, T-0408), else ''. A held-only `deferred:` fail whose every hold its
    owner settled (steps.owner_settled_hold, T-0684) reads as 'pass'. The primary fallback skips a result older than
    the branch (branch_born: the first reflog entry of ref, else the oldest commit the integration branch lacks), so a
    pass an earlier attempt left in the main checkout never lands a fresh lane (T-0974); with no bound at all the
    fallback is ignored (T-0989). The verdict is results.checked_verdict (T-1187): a newest pass its own Criteria
    contradict reads 'invalid', which is not None, so no source falls back to an older pass."""
    def in_dir(rd, born=None):
        try:
            local = {f.name for f in rd.iterdir() if re.fullmatch(r'verifier-L\d+(-\d+)?\.md', f.name)
                     and (born is None or int((rd / f.name).stat().st_mtime) >= born)}
        except OSError:
            return None
        if not local:
            return None
        newest = newest_verifier(rd, local)
        v = results.checked_verdict(newest) if newest else None  # T-1187: 'invalid', never None, stops the fallback
        v = 'pass' if v == 'fail' and steps.owner_settled_hold(newest) else v  # T-0684: the owner settled every hold
        return (v, steps.held_note(newest) if newest and v == 'fail' else '') if with_held else v
    got = in_dir(runtime_records(ctx['integ_dir'] / ctx['trel'] / t.slug))
    if got is not None:
        return got
    prefix = (ctx['trel'] / t.slug).as_posix()
    on_ref = branch_names(ctx['cwd'], ref, prefix)
    new = sorted(n for n in on_ref - branch_names(ctx['cwd'], ctx['integration'], prefix)
                 if re.fullmatch(r'verifier-L\d+(-\d+)?\.md', n))
    if not new:
        born = branch_born(ctx['cwd'], ref, ctx['integration']) if primary else None
        got = in_dir(pathlib.Path(primary), born) if born is not None else None
        return got if got is not None else ((None, '') if with_held else None)
    with tempfile.TemporaryDirectory() as td:
        for n in new + (['runs.jsonl'] if 'runs.jsonl' in on_ref else []):
            blob = git(ctx['cwd'], 'show', f'{ref}:{prefix}/{n}' if prefix != '.' else f'{ref}:{n}')
            if blob.returncode == 0:
                (pathlib.Path(td) / n).write_text(blob.stdout, encoding='utf-8')
        newest = newest_verifier(td, set(new))
        v = results.checked_verdict(newest) if newest else None  # T-1187: 'invalid', never None, stops the fallback
        v = 'pass' if v == 'fail' and steps.owner_settled_hold(newest) else v  # T-0684: the owner settled every hold
        return (v, steps.held_note(newest) if newest and v == 'fail' else '') if with_held else v


def record_solo_lane(taskdir, tier):
    """A solo delivery's lane record in its skips.md (with the skipped planner and filer), when none is recorded yet."""
    skips = pathlib.Path(taskdir) / 'skips.md'
    if skips.is_file() and re.search(r'(?m)^- lane: ', skips.read_text(encoding='utf-8')):
        return
    steps.record_lane(taskdir, 'solo', 'fanout land', [f'sub-agent lane: level {tier} ran as one solo sub-agent'])
    steps.write_solo_skips(taskdir, tier)


def host_branch_ticket(root, branch, m):
    """(ticket id, role) of the lane a host branch `worktree-agent-<agent_id>` belongs to, found through the agent_id
    in a runs.jsonl line of the ticket's records dir in this tree, in the branch's own worktree, or of a ticket folder
    on the branch (git objects); ('', '') when no record names that agent."""
    aid = m.group(1)
    rel = git_out(root, 'rev-parse', '--show-prefix').strip()
    wt, cur = None, None
    for line in git_out(root, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            cur = pathlib.Path(line[len('worktree '):])
        elif line == f'branch refs/heads/{branch}':
            wt = cur
    for slug, meta in tickets.branch_tickets(root, branch):
        texts = []
        paths = [order.records_dir(root / slug) / 'runs.jsonl']
        if wt is not None and wt.is_dir():
            paths.append(order.records_dir(wt / f'{rel}{slug}') / 'runs.jsonl')
        for p in paths:
            if p.is_file():
                texts.append(p.read_text(encoding='utf-8', errors='replace'))
        q = git(root, 'show', f'refs/heads/{branch}:{rel}{slug}/runs.jsonl')
        if q.returncode == 0:
            texts.append(q.stdout)
        for text in texts:
            for ln in text.splitlines():
                try:
                    rec = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(rec, dict) and rec.get('agent_id') == aid:
                    return str(meta.get('id', '')), str(rec.get('role', ''))
    return '', ''


def land_lane_name(branch, tid):
    name = re.sub(r'[^a-z0-9]+', '-', re.sub(r'^worktree-', '', branch).lower()).strip('-')
    return name if name and LANE_RE.fullmatch(name) and name not in RESERVED else f'{tid.lower()}-land'


def branch_repo(a, verb='landing'):
    """(cwd, top, root, rel, ticket dir, branch tip) for a land or roll of a.branch: the git work tree and --root
    checks and the branch's tip. Raises Refuse."""
    cwd = pathlib.Path.cwd()
    p = git(cwd, 'rev-parse', '--is-inside-work-tree')
    if p.returncode or p.stdout.strip() != 'true':
        raise Refuse('not a git repo: run fanout.py inside a git work tree with a commit')
    if git(cwd, 'rev-parse', '--verify', '-q', 'HEAD').returncode:
        raise Refuse('git repo has no commit: commit first')
    top = pathlib.Path(git_out(cwd, 'rev-parse', '--show-toplevel')).resolve()
    root = (cwd / a.root).resolve()
    try:
        rel = root.relative_to(top)
    except ValueError:
        raise Refuse(f'--root {a.root} is {root}, outside the git toplevel {top}')
    if not roots.in_use(root):
        raise Refuse(f'--root {a.root}: {root} is not a dir')
    try:
        tdir = tickets.ticket_dir(root)
    except tickets.Fail as e:
        raise Refuse(str(e))
    tip = git(cwd, 'rev-parse', '-q', '--verify', f'refs/heads/{a.branch}^{{commit}}')
    if tip.returncode:
        found = host_branch_of(cwd, top, root, a)
        if found:
            print(f'fanout: {a.branch} is not a local branch; {verb} the host branch {found}', file=sys.stderr)
            a.branch = found
            tip = git(cwd, 'rev-parse', '-q', '--verify', f'refs/heads/{a.branch}^{{commit}}')
    if tip.returncode:
        raise Refuse(f'{a.branch} is not a local branch with a commit')
    return cwd, top, root, rel, tdir, tip.stdout.strip()


def host_branch_of(cwd, top, root, a):
    """The host branch `worktree-agent-<agent_id>` behind a printed `worktree-<id>-solo` name that is no local branch
    (T-0758: the host, not fanout, names a sub-agent's branch), or '' when a.branch is not that name or none is found.
    Only a host lane record naming the ticket decides (dispatch.py record/advance --agent-id rebinds it, T-0763): a branch
    cut from main holds every open ticket, so a scan of the branches would land a sibling's work. With no such record
    and worktree-agent-* branches present, or two records, Refuse names them."""
    m = SUBAGENT_BRANCH.fullmatch(a.branch)
    if not m:
        return ''
    tid = norm_tid(a.ticket) if a.ticket else norm_tid(m.group(1).upper())
    local = [x[len('refs/heads/'):] for x in git_out(cwd, 'for-each-ref', '--format=%(refname)', 'refs/heads/').splitlines()]
    recs = {}  # host branch -> the tickets its host lane record names
    for rp in sorted(host_record_path(top, 'x').parent.glob('*.lane.json')):
        try:
            rec = json.loads(rp.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and HOST_BRANCH.fullmatch(str(rec.get('branch'))) and rec['branch'] in local:
            recs.setdefault(rec['branch'], set()).update(rec.get('tickets') or [])
    found = sorted(b for b, ids in recs.items() if tid in ids)
    if len(found) > 1:
        raise Refuse(f'{a.branch} is not a local branch and {tid} has {len(found)} host branches ({", ".join(found)}); '
                     f'land the right one by name with --ticket {tid}')
    cands = [b for b in local if HOST_BRANCH.fullmatch(b)]
    if not found and cands:
        raise Refuse(f'{a.branch} is not a local branch and no host lane record names a worktree-agent-* branch for {tid} '
                     f'(candidates: {", ".join(cands)}); run dispatch.py record --agent-id <id> or advance --agent-id <id> '
                     f'first, or land the branch by name with --ticket {tid}')
    return found[0] if found else ''


def branch_ticket(a, root, branch):
    """(Ticket, lane kind, solo tier) for the ticket a finished branch delivers, read from git objects on the branch:
    from --ticket, a worktree-<id>-solo name, or a host worktree-agent-<id> branch's run record. Raises Refuse."""
    m = SUBAGENT_BRANCH.fullmatch(branch)
    hm = HOST_BRANCH.fullmatch(branch)
    host_tid, host_role = host_branch_ticket(root, branch, hm) if hm else ('', '')
    tid = norm_tid(a.ticket) if a.ticket else (norm_tid(m.group(1).upper()) if m else host_tid)
    if not tickets.ID_RE.fullmatch(tid):
        raise Refuse(f'cannot tell which ticket {branch} delivers: pass --ticket T-NNNN (a branch named '
                     f'worktree-<id>-solo carries it)')
    hits = [(s, mt) for s, mt in tickets.branch_tickets(root, branch) if mt.get('id') == tid]
    if not hits:
        raise Refuse(f'{tid}: no ticket on branch {branch} has this id')
    if len(hits) > 1:
        raise Refuse(f'{tid}: {len(hits)} folders share this id ({", ".join(s for s, _ in hits)})')
    slug, meta = hits[0]
    if meta.get('status') in ('done', 'dropped'):
        raise Refuse(f'{tid} ({slug}): status is {meta["status"]} on {branch}, nothing to land')
    t = Ticket(tid, slug, str(meta.get('title', '')), str(meta.get('size', '')))
    kind = a.lane
    if kind == 'auto':
        # fanout spawns only solo lanes as sub-agents, so a host branch worktree-agent-<id> is a solo lane unless a
        # record on it says another role: a solo sub-agent writes no runs.jsonl line, so no record is the usual case
        kind = 'solo' if m or (hm and (not host_role or (host_role == 'solo' and host_tid == tid))) else 'full'
    tier = solo_tier(t.size) if kind == 'solo' else None
    if kind == 'solo' and tier is None:
        kind = 'full'
    return t, kind, tier


def land_preflight(a):
    """Every check before any write for one `land <branch>`. Returns the run context; raises Refuse."""
    cwd, top, root, rel, tdir, tip = branch_repo(a)
    branch = a.branch
    integration = a.integration or f'fanout/{datetime.date.today().isoformat()}'
    if git(cwd, 'check-ref-format', '--branch', integration).returncode:
        raise Refuse(f'{integration!r} is not a valid branch name')
    if branch == integration:
        raise Refuse(f'{branch} is the integration branch; land a branch an agent worked on')
    t, kind, tier = branch_ticket(a, root, branch)
    tid = t.id

    refs = git_out(cwd, 'for-each-ref', '--format=%(refname)', 'refs/heads/').splitlines()
    reuse = ('refs/heads/' + integration) in refs
    if reuse:
        start = git_out(cwd, 'rev-parse', '--verify', f'refs/heads/{integration}^{{commit}}')
    else:
        clash = branch_clash(integration, refs)
        if clash:
            raise Refuse(f'integration branch {integration} clashes with the existing ref {clash}')
        base = a.base or 'HEAD'
        p = git(cwd, 'rev-parse', '--verify', '-q', f'{base}^{{commit}}')
        if p.returncode:
            raise Refuse(f'--base {base} is not a commit')
        start = p.stdout.strip()
    lanes_dir = resolve_lanes_dir(a, cwd, top)
    if lanes_dir.exists() and not lanes_dir.is_dir():
        raise Refuse(f'--lanes-dir {lanes_dir} exists and is not a dir')
    integ_dir = lanes_dir / 'integration'
    checked_out, wt_path, main = {}, None, None
    for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            wt_path = pathlib.Path(line[len('worktree '):]).resolve()
            main = main or wt_path  # git lists the main checkout first
        elif line.startswith('branch refs/heads/'):
            checked_out[line[len('branch refs/heads/'):]] = wt_path
    where = checked_out.get(integration)
    if where is not None and where == (main or top):
        raise Refuse(f'integration branch {integration} is checked out in the main checkout {where}; '
                     f'land works in a worktree, not there')
    if where is not None and where != integ_dir.resolve():
        integ_dir = where  # T-0689: an integration worktree opened by lanes.py; merge.lock stays under lanes_dir
    elif integ_dir.exists() and where is None:
        raise Refuse(f'{integ_dir} exists but is not a worktree on {integration}; remove it with git worktree remove, '
                     f'or pass another --lanes-dir')
    cfg_root = owner_root({'cwd': cwd, 'top': top, 'root': root, 'integ_dir': integ_dir if where is not None else None},
                          'config', tid)
    light_refusal(a, cfg_root)
    lane = Lane(land_lane_name(branch, tid), [tid], branch)
    lane.branch, lane.tip, lane.tickets = branch, tip, [t]
    lane.wt = checked_out.get(branch)
    return {'lane_wt': checked_out.get(branch), 'main': main or top, 'cwd': cwd, 'top': top, 'root': root, 'cfg_root': cfg_root, 'rel': rel, 'trel': tdir.relative_to(top), 'lanes': [lane],
            'lane': lane, 'ticket': t, 'integration': integration, 'reuse': reuse, 'start': start, 'base': a.base or 'HEAD',
            'lanes_dir': lanes_dir, 'integ_dir': integ_dir, 'integ_exists': where is not None, 'logs': lanes_dir / 'logs',
            'gates': list(a.gate or []), 'light_gates': list(a.light_gate or []), 'gate_needs': gate_needs_of(a),
            'driver': None, 'rewrite_refs': bool(a.rewrite_refs),
            'numbered': tickets.config_numbered(root), 'kinds': {tid: (kind, tier)}, 'land': True, 'receipt': a.receipt,
            'allow_empty_gate': bool(a.allow_empty_gate), 'gate_lock': not a.no_gate_lock and not gate_slots_off()}


def land_setup(ctx):
    """The integration branch and worktree for a land, created on the first land of a fanout and reused after."""
    cwd, integration, integ = ctx['cwd'], ctx['integration'], ctx['integ_dir']
    made_dir = not ctx['lanes_dir'].exists()
    made_branch = False
    try:
        ctx['lanes_dir'].mkdir(parents=True, exist_ok=True)
        if not ctx['reuse']:
            git_out(cwd, 'branch', integration, ctx['start'])
            made_branch = True
        if not ctx['integ_exists']:
            git_out(cwd, 'worktree', 'add', '-q', str(integ), integration)
        roots.copy_config(ctx['root'], integ / ctx['rel'])  # .sdlc/config is often untracked: a fresh worktree would read the defaults
        ctx['logs'].mkdir(parents=True, exist_ok=True)
    except BaseException:
        drop_trees(cwd, [] if ctx['integ_exists'] else [integ], ctx['lanes_dir'] if made_dir else None)
        if made_branch:
            git(cwd, 'branch', '-D', integration)
        raise


RECORDS_IGNORE = shutil.ignore_patterns('*.log', '.run.lock', '*.running')


runtime_records = lanes.runtime_records


def copy_lane_records(src_folder, dst_folder):
    """Copy a ticket's records dir (order.records_dir) from src_folder's tree into dst_folder's runtime records dir,
    without logs or lock files, merging runs.jsonl rows (lanes.copy_record, T-0775); no git command, no commit. False
    when nothing was copied: no records dir, a legacy
    ticket whose records travel in the folder itself, or SDLC_SELFTEST_NO_RECORDS_COPY=1 (the negative-control knob)."""
    if os.environ.get('SDLC_SELFTEST_NO_RECORDS_COPY') == '1':
        return False
    src = order.records_dir(src_folder)
    if not src.is_dir() or src.resolve() == pathlib.Path(src_folder).resolve():
        return False
    dst = order.records_dir(runtime_records(dst_folder), create=True)
    shutil.copytree(str(src), str(dst), dirs_exist_ok=True, ignore=RECORDS_IGNORE, copy_function=lanes.copy_record)
    return True


def carrying_merge(cwd, tip, ref):
    """The merge on ref that brought tip in (tip reachable from its second parent, not its first), else ''. A stub
    branch that never committed has none: its tip is the fork point, under every merge's first parent."""
    for m in git_out(cwd, 'rev-list', '--merges', '--reverse', '--ancestry-path', f'{tip}..{ref}').splitlines():
        if git(cwd, 'merge-base', '--is-ancestor', tip, f'{m}^1').returncode and \
                not git(cwd, 'merge-base', '--is-ancestor', tip, f'{m}^2').returncode:
            return m
    return ''


def merge_names_ticket(cwd, merge, tid):
    """True when a commit the merge brought in (its second-parent range) has a subject naming tid (T-0737)."""
    subjects = git_out(cwd, 'log', '--format=%s', f'{merge}^1..{merge}^2').splitlines()
    return any(re.search(rf'\b{re.escape(tid)}(?!\d)', sj) for sj in subjects)


def land_ticket(ctx, lock):
    """One finished branch through the external-lane merge: `no changes` when it adds nothing, the verifier verdict
    for a solo level L2 or L3, then the locked merge, gates, and close. Returns (outcome, commit)."""
    lane, t = ctx['lane'], ctx['ticket']
    ref = f'refs/heads/{lane.branch}'
    wt = ctx.get('lane_wt')
    if (ctx['kinds'][t.id][0] == 'solo' and wt and pathlib.Path(wt).is_dir()
            and (SUBAGENT_BRANCH.fullmatch(lane.branch) or HOST_BRANCH.fullmatch(lane.branch))):
        # T-0740: the host worktree sandbox refuses the solo's git, so it leaves its change uncommitted; land commits it
        lanes.add_exclude(lanes.Ctx(str(ctx['cwd'])).common, lanes.NODE_MODULES)  # T-0773: no lane open ran for a host lane
        new = git_out(wt, 'ls-files', '--others', '--exclude-standard').splitlines()
        if new:  # T-0773: land commits every untracked file, so a stray scratch file is visible before it merges
            say(ctx, lane, t.id, 'land: committing untracked: ' + ', '.join(new[:10]) + (f' (+{len(new) - 10} more)' if len(new) > 10 else ''))
        sha = wip_commit(wt, t.id, '', message=f'{t.id}: {t.title}')
        if sha:
            say(ctx, lane, t.id, f'committed the host lane: {sha}')
    tip = git_out(ctx['cwd'], 'rev-parse', '--verify', f'{ref}^{{commit}}')
    p = git(ctx['cwd'], 'rev-list', '--count', f"{ctx['integration']}..{ref}")
    if p.returncode == 0 and p.stdout.strip() == '0':
        # T-0721: a second ticket of one lane whose commits an earlier land's merge carried closes, naming that merge
        ctx['carried'] = carrying_merge(ctx['cwd'], tip, ctx['integration'])
        open_ = any(mt.get('id') == t.id and mt.get('status') not in ('done', 'dropped')
                    for _, mt in tickets.branch_tickets(ctx['root'], ctx['integration']))
        if not ctx['carried'] or not open_ or not merge_names_ticket(ctx['cwd'], ctx['carried'], t.id):
            return 'no changes', tip[:7]
        say(ctx, lane, t.id, f"commits carried by merge {ctx['carried'][:7]}")
    rec_trees = owner_dirs(ctx, 'records', t.id)  # (lane, primary), or (primary,) with no lane worktree
    if len(rec_trees) > 1:
        src = rec_trees[0] / ctx['trel'] / t.slug
        copy_lane_records(src, ctx['integ_dir'] / ctx['trel'] / t.slug)
        dst = (None if os.environ.get('SDLC_SELFTEST_NO_RECORDS_COPY') == '1'  # the knob keeps the lane's records out of main too
               else lanes.carry_records(src, rec_trees[-1] / ctx['trel'] / t.slug))  # T-0566: a close in main finds the verdict
        if dst is not None:
            say(ctx, lane, t.id, f'records: {dst}')
    kind, tier = ctx['kinds'][t.id]
    if kind == 'solo' and tier in SOLO_VERIFIED:  # one independent batched verifier decides before any merge
        verdict, held = branch_verdict(ctx, ref, t, with_held=True,
                                       primary=order.records_dir(rec_trees[-1] / ctx['trel'] / t.slug))
        if verdict is None:
            return ('no verifier result (the lane worktree\'s records dir holds none; a branch with no worktree commits it '
                    'into the ticket folder with git add -f, then lands again)'), tip[:7]
        if verdict != 'pass':
            return f'verifier {verdict}' + (f' (held {held}: not a defect, settle it in the owner stage)' if held else ''), tip[:7]
    return merge_gate_close(ctx, lane, t, lock, ref, tip[:7])


def read_journal(path):
    out = {}
    try:
        for ln in path.read_text(encoding='utf-8').splitlines():
            try:
                rec = json.loads(ln)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get('ticket'):
                out[rec['ticket']] = rec  # a later land of the same ticket replaces the earlier one
    except OSError:
        pass
    return out


def queue_prune(ctx, lane, t, tier):
    """T-0368: a merged solo's work has landed, so it is no longer resumable: queue it for pruning under the name it was
    spawned with, read from its dispatch record in the lane tree, then the main checkout (T-0601)."""
    try:
        import dispatch  # same scripts/ dir
        dirs = [pathlib.Path(w) / ctx['trel'] / t.slug for w in (ctx.get('lane_wt'), ctx['top']) if w]
        name = dispatch.prune_solo_name(dirs, subagent_name(t.id))
        if not name:
            say(ctx, lane, t.id, 'prune skipped: no solo agent id recorded')
            return
        dispatch.prune_add(str(ctx['top']), name, 'solo', tier or '')
        say(ctx, lane, t.id, f'prune: {name}')
    except OSError as e:
        say(ctx, lane, t.id, f'prune queue not written: {e}')


def land_lanes(ctx, t, outcome):
    """After a land, outside the merge lock (T-0452). A merged branch checked out under host-owned .claude/worktrees/<leaf> whose leaf
    is not <id>-solo (the host names it agent-<agent_id>) gets its host record rebound to <leaf>, and the provisional
    <id>-solo record goes; that host lane stays open (dispatch.py prune --done closes it). A tree whose .lane.json is
    kind fanout is closed through lanes.close_lane after the record's last ticket merged. Returns the lines to print."""
    wt = ctx.get('lane_wt')
    if not wt or not pathlib.Path(wt).is_dir():
        return []
    top, wt = ctx['top'], pathlib.Path(wt)
    hosts = top / HOST_WORKTREES
    rec = lanes.read_json(wt / lanes.RECORD) or {}
    if not rec and lanes.under(wt, hosts) and not lanes.samepath(wt, hosts):  # T-0550: plugin lanes live there too
        name = subagent_name(t.id)
        if outcome != 'merged' or wt.name == name:
            return []
        got = rebind_host_record(top, name, wt.name, ctx['lane'].branch, t.id, into=ctx['integration'], start=ctx['start'])
        return [got] if got else []
    tids = rec.get('tickets') or []
    if rec.get('kind') != 'fanout' or not tids or tids[-1] != t.id:
        return []
    if outcome != 'merged':
        return [f'lane still open: {wt} ({outcome})']
    try:
        r = lanes.close_lane(str(wt), into=ctx['integration'], cwd=str(owner_dirs(ctx, 'lane-close', t.id)[0]))
    except lanes.LaneError as e:
        r = dict(rc=1, message=str(e))
    if r['rc']:
        return [f"lane still open: {wt} ({first_line(r['message'], 'rc=%s' % r['rc'])})"]
    return r['message'].splitlines()


def cmd_land(a):
    try:
        ctx = land_preflight(a)
        land_setup(ctx)
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    ctx['run_id'] = 'fanout-' + uuid.uuid4().hex[:12]
    ctx['cond'] = threading.Condition()
    lane, t = ctx['lane'], ctx['ticket']
    kind, tier = ctx['kinds'][t.id]
    say(ctx, lane, t.id, f'land {lane.branch} (lane {kind}' + (f' level {tier}' if tier else '') + ')')
    if kind == 'solo' and tier and (a.transcript or a.tokens is not None):
        cost = price_solo_row(ctx['root'] / t.slug, tier, a.transcript, a.tokens)
        say(ctx, lane, t.id, 'solo row priced $%.4f (estimate)' % cost if cost is not None else 'solo row not priced (no unpriced row or no usage)')
    try:
        outcome, commit = land_ticket(ctx, MergeLock(ctx['lanes_dir'] / 'merge.lock', branch=lane.branch, ticket=t.id,
                                                     integration=ctx['integration']))
    except Exception as e:  # a git or IO failure mid-land: record it
        outcome, commit = f'error: {first_line(str(e), type(e).__name__)}', ''
    lane.results.append((t.id, outcome, commit))
    say(ctx, lane, t.id, outcome)
    if kind == 'solo' and outcome == 'merged':
        queue_prune(ctx, lane, t, tier)
    try:
        closes = land_lanes(ctx, t, outcome)  # the merge lock is released here
    except Exception as e:  # a lane record or close failure never changes the land outcome
        closes = [f'lane still open: {ctx.get("lane_wt")} (error: {first_line(str(e), type(e).__name__)})']
    journal = ctx['logs'] / 'land.jsonl'
    with open(journal, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'run_id': ctx['run_id'], 'lane': lane.name, 'branch': lane.branch, 'ticket': t.id,
                            'outcome': outcome, 'commit': commit, 'kind': kind, 'tier': tier,
                            'gate': lane.gate or 'full', 'files': sorted(lane.files),
                            'worktree': str(lane.wt) if lane.wt else None}) + '\n')
    prior = read_journal(journal)  # report every ticket landed so far in this lanes dir, the latest outcome each
    listed, kinds = [], {}  # not `lanes`: the module is used in this function
    for tid, rec in prior.items():
        if tid != t.id and rec.get('worktree') and lanes.landed_and_gone(
                ctx['top'], rec['worktree'], rec['branch'], ctx['integration'],
                rec['commit'] if rec['outcome'] == 'merged' else None):
            continue  # T-0777: landed and its worktree removed, so the lane is closed: not listed, no overlap
        ln = lane if tid == t.id else Lane(rec['lane'], [tid], rec['branch'])
        ln.branch, ln.results, ln.files = rec['branch'], [(tid, rec['outcome'], rec['commit'])], set(rec.get('files') or [])
        ln.wt = ln.wt if ln is lane else rec.get('worktree')
        listed.append(ln)
        kinds[tid] = (rec['kind'], solo_tier(rec['tier']) if rec.get('tier') else None)  # a 0.21.x journal holds S, M, L
    ctx['lanes'], ctx['kinds'] = listed, kinds
    text = report(ctx)
    print()
    print(text, end='')
    for ln in closes:
        print(ln)
    return 0 if outcome == 'merged' else 1


# ---------- roll (T-0374): a rolling lane lands on main at once ----------

def branch_base(ctx, ref, t):
    """The lane's recorded base sha, read from git objects on ref in the order the ledger reads a lane tree: the task
    dir's base-sha, else a solo *.dispatch.json base_sha; '' when neither is committed (the lane is then based at its
    fork point from main, an ancestor by construction). prep writes the dispatch record to the git-ignored records
    dir (T-0669), so the dispatch branch only reads a record a pre-T-0669 lane committed; the fallback is the norm."""
    prefix = (ctx['trel'] / t.slug).as_posix()

    def show(name):
        q = git(ctx['cwd'], 'show', f'{ref}:{prefix}/{name}' if prefix != '.' else f'{ref}:{name}')
        return q.stdout if q.returncode == 0 else ''

    words = show('base-sha').split()
    if words:
        return words[0]
    for name in sorted(n for n in branch_names(ctx['cwd'], ref, prefix) if n.endswith('.dispatch.json')):
        try:
            rec = json.loads(show(name))
            sha = str(rec.get('base_sha') or '').strip() if rec.get('role') == 'solo' else ''
        except (ValueError, AttributeError):
            sha = ''
        if sha:
            return sha
    return ''


def roll_preflight(a):
    """Every check before any write for one `roll <branch>`. Returns the run context; raises Refuse."""
    cwd, top, root, rel, tdir, tip = branch_repo(a, 'rolling')
    wts, wt_path = [], None  # (path, branch or None) per `git worktree list` entry, the main worktree first
    for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            wt_path = pathlib.Path(line[len('worktree '):]).resolve()
            wts.append([wt_path, None])
        elif line.startswith('branch refs/heads/') and wts:
            wts[-1][1] = line[len('branch refs/heads/'):]
    main = a.main or (wts[0][1] if wts else None)
    if not main:
        raise Refuse('the main worktree is on no branch: pass --main BRANCH')
    if git(cwd, 'rev-parse', '-q', '--verify', f'refs/heads/{main}^{{commit}}').returncode:
        raise Refuse(f'main branch {main} is not a local branch with a commit')
    if a.branch == main:
        raise Refuse(f'{a.branch} is main; roll a branch an agent worked on')
    t, kind, tier = branch_ticket(a, root, a.branch)
    lanes_dir = resolve_lanes_dir(a, cwd, top)
    if lanes_dir.exists() and not lanes_dir.is_dir():
        raise Refuse(f'--lanes-dir {lanes_dir} exists and is not a dir')
    roll_dir = lanes_dir / 'rolling'
    registered = any(w == roll_dir.resolve() for w, _ in wts)
    if roll_dir.exists() and not registered:
        raise Refuse(f'{roll_dir} exists but is not a worktree; remove it with git worktree remove, or pass another '
                     f'--lanes-dir')
    lane = Lane(land_lane_name(a.branch, t.id), [t.id], a.branch)
    lane.branch, lane.tip, lane.tickets = a.branch, tip, [t]
    return {'cwd': cwd, 'top': top, 'root': root, 'rel': rel, 'trel': tdir.relative_to(top), 'lanes': [lane],
            'lane': lane, 'ticket': t, 'integration': main, 'main': main,
            'main_wt': next((w for w, b in wts if b == main), None), 'lanes_dir': lanes_dir, 'integ_dir': roll_dir,
            'roll_exists': registered, 'logs': lanes_dir / 'logs', 'gates': list(a.gate or []), 'light_gates': [],
            'gate_needs': gate_needs_of(a),
            'driver': None, 'rewrite_refs': bool(a.rewrite_refs), 'numbered': tickets.config_numbered(root), 'kinds': {t.id: (kind, tier)},
            'land': True, 'roll': True, 'globs': tickets.hash_bound_globs(root),
            'allow_empty_gate': bool(a.allow_empty_gate), 'gate_lock': not a.no_gate_lock and not gate_slots_off()}


def roll_setup(ctx):
    """The scratch worktree <lanes-dir>/rolling, detached at main's tip: made on the first roll and reused after."""
    cwd, roll = ctx['cwd'], ctx['integ_dir']
    made_dir = not ctx['lanes_dir'].exists()
    try:
        ctx['lanes_dir'].mkdir(parents=True, exist_ok=True)
        if not ctx['roll_exists']:
            git_out(cwd, 'worktree', 'add', '-q', '--detach', str(roll), f"refs/heads/{ctx['main']}")
        roots.copy_config(ctx['root'], roll / ctx['rel'])  # as land_setup: an untracked .sdlc/config would read as the defaults
        ctx['logs'].mkdir(parents=True, exist_ok=True)
    except BaseException:
        drop_trees(cwd, [] if ctx['roll_exists'] else [roll], ctx['lanes_dir'] if made_dir else None)
        raise


def roll_ticket(ctx, lock):
    """One finished branch onto main, all under the merge lock: `no changes`, then the merge class from git objects
    on the branch (steps.merge_class), and for a rolling lane the merge, gates and close in the scratch worktree at
    main's tip (merge_gate_close), then main fast-forwards to it. Returns (outcome, commit)."""
    lane, t, cwd, roll, main = ctx['lane'], ctx['ticket'], ctx['cwd'], ctx['integ_dir'], ctx['main']
    ref = f'refs/heads/{lane.branch}'
    with lock:
        tip = git_out(cwd, 'rev-parse', '--verify', f'{ref}^{{commit}}')
        old = git_out(cwd, 'rev-parse', '--verify', f'refs/heads/{main}^{{commit}}')
        p = git(cwd, 'rev-list', '--count', f'{old}..{ref}')
        if p.returncode == 0 and p.stdout.strip() == '0':
            return 'no changes', tip[:7]
        base = branch_base(ctx, ref, t)
        stale = base if base and git(cwd, 'merge-base', '--is-ancestor', base, old).returncode else ''
        hits = steps.declared_hits(ctx['top'], ctx['globs'], f'{old}...{ref}')
        verdict, held = branch_verdict(ctx, ref, t, with_held=True)  # the verdict: results main lacks
        cls, why = steps.merge_class(verdict, stale, hits, held)
        say(ctx, lane, t.id, f'merge class: {cls}' + (f' ({why})' if why else ''))
        if cls != 'rolling':
            return f'integration ({why}): land it through the integration branch (fanout.py land)', tip[:7]
        p = git(roll, 'status', '--porcelain', '--untracked-files=no')
        if p.returncode or p.stdout.strip():
            return f'rolling dirty: {(p.stdout.splitlines() or [first_line(p.stderr, "status failed")])[0][3:]}', tip[:7]
        git_out(roll, 'checkout', '-q', '--detach', old)
        outcome, commit = merge_gate_close(ctx, lane, t, contextlib.nullcontext(), ref, tip[:7])
        if outcome != 'merged':
            return outcome, commit
        new = git_out(roll, 'rev-parse', 'HEAD')
        if ctx['main_wt'] is not None:  # git refuses itself when a local change or untracked file would be overwritten
            p = git(ctx['main_wt'], 'merge', '--ff-only', '-q', new)
        else:
            p = git(cwd, 'update-ref', f'refs/heads/{main}', new, old)
        if p.returncode:
            return f'main not advanced: {first_line(p.stderr or p.stdout, f"rc={p.returncode}")}', new[:7]
        return 'merged', commit


def etime_secs(text):
    """ps etime ([[dd-]hh:]mm:ss) in seconds."""
    days, _, rest = text.rpartition('-')
    secs = 0
    for part in rest.split(':'):
        secs = secs * 60 + int(part)
    return secs + int(days or 0) * 86400


def cmd_queue(a):
    """The land order of one lanes dir (T-0687): the merge.lock holder, then each other live `fanout.py land`."""
    cwd = pathlib.Path.cwd()
    try:
        if a.lanes_dir:
            lanes_dir = (cwd / a.lanes_dir).resolve()
        else:
            lanes_dir = resolve_lanes_dir(a, cwd, pathlib.Path(git_out(cwd, 'rev-parse', '--show-toplevel').strip()))
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    default = a.lanes_dir is None or lanes_dir == resolve_default_or_none(cwd)
    holder, hpid, out = lanes_dir / 'merge.lock.holder', None, []
    with contextlib.suppress(OSError, ValueError):
        line = holder.read_text(encoding='utf-8').strip()
        hpid = int(dict(f.split('=', 1) for f in line.split() if '=' in f).get('pid', ''))
        out.append(('landing: ' if wtroot.pid_alive(hpid) else 'stale holder: ') + line)
    ps = subprocess.run(['ps', '-axww', '-o', 'pid=,etime=,command='], capture_output=True, text=True)
    waiting = []
    for row in ps.stdout.splitlines():
        parts = row.split()
        if len(parts) < 4 or not parts[0].isdigit():
            continue
        pid, argv = int(parts[0]), parts[2:]
        i = next((k for k, w in enumerate(argv) if w.endswith('fanout.py')), None)
        if pid in (os.getpid(), hpid) or i is None or argv[i + 1:i + 2] != ['land']:
            continue
        opts = dict(zip(argv, argv[1:]))
        theirs = opts.get('--lanes-dir')
        if (theirs and (cwd / theirs).resolve() != lanes_dir) or (not theirs and not default):
            continue
        if a.integration and opts.get('--integration', f'fanout/{datetime.date.today().isoformat()}') != a.integration:
            continue
        with contextlib.suppress(ValueError):
            waiting.append((-etime_secs(parts[1]), pid, ' '.join(argv[i + 2:])))
    out += [f'waiting: pid={pid} {rest}' for _, pid, rest in sorted(waiting)]
    print('\n'.join(out) if out else 'queue: empty')
    return 0


def resolve_default_or_none(cwd):
    """The default lanes dir of the repo at cwd, else None (outside a repo)."""
    try:
        top = pathlib.Path(git_out(cwd, 'rev-parse', '--show-toplevel').strip())
        return resolve_lanes_dir(types.SimpleNamespace(lanes_dir=None), cwd, top)
    except Refuse:
        return None


def cmd_settle(a):
    """Bring a landed integration branch back into the checkout it was cut from and retire it (T-0438, T-0452): fast-forward
    the current branch to it (nothing to do when it is already merged, as after a hand merge), then close its worktree
    through lanes.close_lane, which writes refs/archive/<UTC date>/<branch> before it removes the tree and deletes the
    branch. A branch that is neither merged nor a fast-forward is refused (exit 2) and left whole; a close that refuses
    (not a plugin lane, lanes still open into it, no worktree) prints `lane still open: <path or branch> (<outcome>)`,
    keeps the branch and exits 1, except that a close refused only because lanes are still open into it, after this
    settle fast-forwarded the current branch (T-0770, GitHub #78), prints `settled: <branch> advanced; integration kept
    (lanes open: <names>)` and exits 0: the branch moved, only the retirement waits. Local only, never a push.
    --require-covered (T-0481) first reads the newest
    gate-ledger.jsonl entry on the branch (require_covered) and refuses (exit 2, nothing merged) an uncovered tip.
    --forward (T-0489, needs --gate) first brings a diverged branch level with the current branch through settle_forward
    (merge, regenerate, cover under the merge lock; T-0701: an integration branch that already holds the current
    branch gets cover at its tip, or a skip when the ledger covers it); green continues into the fast-forward above, red exits 1. Before
    that merge it refuses (exit 2, nothing merged) while a role is running against the branch (running_roles, T-0656)
    unless --force. --catch-up (T-0681) runs only that merge (settle_catch_up) and stops: no cover, no fast-forward, the
    worktree and branch kept."""
    cwd = pathlib.Path.cwd()
    advanced = False
    try:
        if a.forward and a.catch_up:
            raise Refuse('settle: --catch-up and --forward exclude each other; nothing merged')
        if a.forward and not a.gate:
            raise Refuse('settle --forward needs at least one --gate CMD: the gate set cover runs at the new integration '
                         'tip before the fast-forward; nothing merged')
        if git(cwd, 'rev-parse', '--verify', '-q', f'refs/heads/{a.integration}').returncode:
            print(f'settle: no branch {a.integration}: nothing to settle')
            return 0
        head = git_out(cwd, 'symbolic-ref', '--short', '-q', 'HEAD')
        if a.catch_up:
            busy = [] if a.force else running_roles(a, cwd)
            if busy:
                raise Refuse('settle --catch-up: a role is running against ' + a.integration + '; nothing merged; '
                             '--force merges anyway:\n' + '\n'.join(busy))
            return settle_catch_up(a, cwd, head)
        if a.forward and git(cwd, 'merge-base', '--is-ancestor', a.integration, 'HEAD').returncode:
            if not a.force:
                busy = running_roles(a, cwd)
                if busy:
                    raise Refuse('settle --forward: a role is running against ' + a.integration + '; nothing merged; '
                                 'dispatch.py status lists the attempts, dispatch.py recover clears a stale marker, '
                                 '--force settles anyway:\n' + '\n'.join(busy))
            rc = settle_forward(a, cwd, head)
            if rc:
                return rc
        if a.require_covered:
            require_covered(cwd, a)
        if git(cwd, 'merge-base', '--is-ancestor', a.integration, 'HEAD').returncode:
            p = git(cwd, 'merge', '--ff-only', a.integration)
            if p.returncode:
                raise Refuse(f'{a.integration} is not a fast-forward of {head}: {(p.stderr or p.stdout).strip().splitlines()[0] if (p.stderr or p.stdout).strip() else p.returncode}; '
                             f'stop with state written, the branch is kept')
            advanced = True
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    nxt = settle_next_steps(a, cwd, head) if advanced else []
    wt, cur = None, None
    for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            cur = line[len('worktree '):]
        elif line == f'branch refs/heads/{a.integration}':
            wt = cur
    if wt is None:
        print(f'lane still open: {a.integration} (no worktree)')
        return 1
    try:
        r = lanes.close_lane(wt, into=head or 'HEAD', cwd=str(owner_dirs({'cwd': cwd}, 'lane-close')[0]),
                             force='in use' if a.force else False)  # --force is about running roles, never files (T-1262)
    except lanes.LaneError as e:
        r = dict(rc=1, message=str(e))
    if r['rc'] and advanced and r.get('row') == '4':  # T-0770, GitHub #78: main moved, only the close waits on open lanes
        print(f"settled: {head or 'HEAD'} advanced; integration kept (lanes open: {r['message'].partition(': ')[2]})")
        print(*nxt, sep='\n') if nxt else None
        return 0
    if r['rc']:
        print(f"lane still open: {wt} ({first_line(r['message'], 'rc=%s' % r['rc'])})")
        return 1
    print(r['message'])
    print(f'settled: {a.integration} is in {head or "HEAD"}; its worktree and branch are removed (archive {r.get("archive")})')
    print(*nxt, sep='\n') if nxt else None
    return 0


def settle_next_steps(a, cwd, head):
    """T-0778: the lines settle prints after it moved the current branch, for a run that had host lanes
    (`worktree-agent-*` records whose `into` is the integration branch): `next: git push origin <branch>` when the branch is
    now ahead of its remote default (prep refuses an unpushed base, T-0756), then `git branch -d <branch>` for each such
    branch still present that the current branch now holds. Printed only; settle never pushes or deletes."""
    if not head:
        return []
    recs = [d['branch'] for d in lanes.discover(lanes.Ctx(str(cwd)))
            if d.get('kind') == 'host' and HOST_BRANCH.fullmatch(d.get('branch') or '')
            and (d.get('into') or '').removeprefix('refs/heads/') == a.integration]
    if not recs:
        return []
    out = []
    ref = remote_default(cwd)
    if ref == f'origin/{head}' and git(cwd, 'merge-base', '--is-ancestor', 'HEAD', f'refs/remotes/{ref}').returncode:
        out.append(f'next: git push origin {head}')
    for b in dict.fromkeys(recs):
        if git(cwd, 'rev-parse', '-q', '--verify', f'refs/heads/{b}').returncode == 0 \
                and git(cwd, 'merge-base', '--is-ancestor', f'refs/heads/{b}', 'HEAD').returncode == 0:
            out.append(f'git branch -d {b}')
    return out


def running_roles(a, cwd):
    """One `settle: running in <tree>: <role>-<level> (<task>)` line per `<role>-<level>.running` marker (T-0656) under
    <root>/runtime/tasks/<task>/ in the worktree that has the integration branch checked out and in every worktree whose
    lane record has `into` equal to it (lanes.discover)."""
    _lpath, rel = ledger_rel(cwd, a.root)
    trees = []
    for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            cur = line[len('worktree '):]
        elif line == f'branch refs/heads/{a.integration}':
            trees.append(cur)
    trees += [d['path'] for d in lanes.discover(lanes.Ctx(str(cwd))) if d.get('into') == a.integration]
    found = []
    for tree in dict.fromkeys(os.path.realpath(t) for t in trees):
        for m in sorted(pathlib.Path(tree, *rel.parts, 'runtime', 'tasks').glob('*/*.running')):
            found.append(f'settle: running in {tree}: {m.stem} ({m.parent.name})')
    return found


def settle_forward(a, cwd, head):
    """settle --forward (T-0489): merge the current branch into the diverged integration branch (merge_into_integration)
    and run cover_at at the new tip in the same merge lock. Returns 0 green (the caller fast-forwards) or 1 red (cover's
    lines printed, the current branch unmoved, the merge and the red ledger entry kept on the integration branch).
    Raises Refuse (exit 2) as merge_into_integration does. When the current branch is already in the integration
    branch (T-0701, GitHub #44: nothing to merge, so no merge-time cover) the gates still run at its tip under the
    merge lock, unless the ledger already holds a pass for that tip (require_covered), which prints
    `settle: gates already passed at <sha7>`; red exits 1 and the current branch stays unmoved. With --records (T-1303) they
    do not run either when only those paths changed since the merge they ran green on (gate_receipt.still_green)."""
    lpath, rel = ledger_rel(cwd, a.root)

    def cover(wt, lanes_dir):
        ctx = {'gate_needs': gate_needs_of(a), 'gate_lock': not a.no_gate_lock and not gate_slots_off(),
               'run_id': 'fanout-' + uuid.uuid4().hex[:12]}
        logs = lanes_dir / 'logs'
        logs.mkdir(parents=True, exist_ok=True)
        return cover_at(a, cwd, wt, lpath, logs, ctx)

    if git(cwd, 'merge-base', '--is-ancestor', 'HEAD', a.integration).returncode == 0:
        try:
            require_covered(cwd, a)
        except Refuse:
            pass
        else:
            print(f'settle: gates already passed at {git_out(cwd, "rev-parse", "--short", a.integration)}')
            return 0
        wt, cur = None, None
        for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
            if line.startswith('worktree '):
                cur = line[len('worktree '):]
            elif line == f'branch refs/heads/{a.integration}':
                wt = pathlib.Path(cur)
        if wt is None:
            raise Refuse(f'settle --forward: no worktree has {a.integration} checked out: the gates run there; '
                         f'nothing moved')
        if git_out(wt, 'status', '--porcelain', '--untracked-files=no'):
            raise Refuse(f'settle --forward: {wt} has uncommitted tracked changes: commit or discard them first; '
                         f'nothing moved')
        root = wt / rel
        got = a.records and gate_receipt.still_green(wt, a.gate, a.records, git_out(cwd, 'rev-parse', 'HEAD'), (root,), notes=(
            tickets.layout_paths(root).notes.relative_to(wt).as_posix(), a.notes_of) if a.notes_of else (None, ''))  # SETTLE-NOTES
        if got:  # SETTLE-RECORDS
            for gate, r in zip(a.gate, got[1]):
                print(f"gate not run again: only the ticket's records changed since its green run at {got[0][:7]}: "
                      f"{' '.join(gate.split())} (receipt {r['receipt']}, log {r['log']})")
            return 0
        lanes_dir = (cwd / a.lanes_dir).resolve() if a.lanes_dir else wt.parent
        lanes_dir.mkdir(parents=True, exist_ok=True)
        with MergeLock(lanes_dir / 'merge.lock'):
            rc, to, frm, merges, ledger = cover(wt, lanes_dir)
        return cover_report(a, rc, to, frm, merges, ledger)

    rc, to, frm, merges, ledger = merge_into_integration(a, cwd, head, 'settle --forward', 'settle --forward', cover)
    return cover_report(a, rc, to, frm, merges, ledger)


def settle_catch_up(a, cwd, head):
    """settle --catch-up (T-0681): merge the current branch into the integration branch (merge_into_integration, commit
    `catch-up: <head> <sha7> into <integration>`) and stop: no cover, the current branch unmoved, the worktree kept.
    Nothing to merge prints and exits 0. Raises Refuse (exit 2) as merge_into_integration does."""
    src = head or 'HEAD'
    if git(cwd, 'merge-base', '--is-ancestor', 'HEAD', a.integration).returncode == 0:
        print(f'settle --catch-up: {src} is already in {a.integration}: nothing to merge')
        return 0
    sha = merge_into_integration(a, cwd, head, 'settle --catch-up', 'catch-up')
    print(f'caught up: {src} {sha[:7]} into {a.integration} ({git_out(cwd, "rev-parse", "--short", a.integration)}); '
          f'{src} is unmoved')
    return 0


def merge_into_integration(a, cwd, head, label, subject, then=None):
    """The merge half of settle --forward and settle --catch-up: merge the current branch into the integration branch
    in its worktree under <lanes dir>/merge.lock, resolve conflicts only in the generated files (notes.md by a union of
    its three stages, the roadmap, router and mailbox files by --ours, then `tickets.py roadmap` regenerates them;
    merge_generated) and commit `<subject>: <head> <sha7> into <integration>`. Returns then(wt, lanes_dir), run in the
    same lock, or the merged sha without it. Raises Refuse (exit 2, messages prefixed `<label>:`): no or dirty
    integration worktree, a conflict outside the generated files, or a failed regeneration, each with the merge
    aborted."""
    _lpath, rel = ledger_rel(cwd, a.root)
    wt, cur = None, None
    for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
        if line.startswith('worktree '):
            cur = line[len('worktree '):]
        elif line == f'branch refs/heads/{a.integration}':
            wt = pathlib.Path(cur)
    if wt is None:
        raise Refuse(f'{label}: no worktree has {a.integration} checked out: the forward merge runs there; '
                     f'nothing merged')
    if git_out(wt, 'status', '--porcelain', '--untracked-files=no'):
        raise Refuse(f'{label}: {wt} has uncommitted tracked changes: commit or discard them first; nothing merged')
    root = wt / rel
    lanes_dir = (cwd / a.lanes_dir).resolve() if a.lanes_dir else wt.parent
    src = head or 'HEAD'

    def abort(why):
        if git(wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode == 0:
            git(wt, 'merge', '--abort')
        if git(wt, 'rev-parse', '-q', '--verify', 'MERGE_HEAD').returncode == 0:
            why += f'; git merge --abort left MERGE_HEAD in {wt}: run it there by hand'
        raise Refuse(why)

    lanes_dir.mkdir(parents=True, exist_ok=True)
    with MergeLock(lanes_dir / 'merge.lock'):
        sha = git_out(cwd, 'rev-parse', f'refs/heads/{head}' if head else 'HEAD')
        m = merge_generated(wt, sha, root)
        if m == 'up to date':
            abort(f'{label}: {src} {sha[:7]} is already in {a.integration}: nothing to merge')
        if m:
            kind, detail = m
            abort({'failed': f'{label}: git merge {sha[:7]} failed in {wt}: {detail}; {src}, {a.integration} '
                             f'and the tree are unchanged',
                   'conflict': f'{label}: conflict outside the generated files: {detail}; {src}, '
                               f'{a.integration} and the tree are unchanged',
                   'merge-file': f'{label}: git merge-file --union {detail}',
                   'roadmap': f'{label}: tickets.py roadmap failed in {wt}, the merge is aborted: {detail}'}[kind])
        c = git(wt, 'commit', '-q', '-m', f'{subject}: {src} {sha[:7]} into {a.integration}')
        if c.returncode:
            abort(f'{label}: the merge commit failed in {wt}: {(c.stderr or c.stdout).strip() or c.returncode}')
        return then(wt, lanes_dir) if then else sha


MERGE_SUBJECT = re.compile(r'Merge (\S+): (T-\d+)')  # the subject merge_gate_close writes


def ledger_rel(cwd, root_arg):
    """The ledger to write (roots.ledgers, one line per `cover` run, T-0481) and the state root, both relative to the toplevel. Raises Refuse."""
    top = pathlib.Path(git_out(cwd, 'rev-parse', '--show-toplevel')).resolve()
    root = (cwd / root_arg).resolve()
    try:
        rel = root.relative_to(top)
    except ValueError:
        raise Refuse(f'--root {root_arg} is {root}, outside the git toplevel {top}')
    try:
        return roots.ledgers(root)[0].relative_to(top).as_posix(), rel
    except tickets.Fail as e:
        raise Refuse(str(e))


def integration_ledger(cwd, tip, lpath):
    """A lane can move state before the caller's checkout sees the move (T-1589).
    Use the same committed settings to record and check coverage, even without a checkout."""
    if lpath != roots.OLD_LEDGER:
        return lpath

    def read(path):
        p = git(cwd, 'show', f'{tip}:{path}')
        return p.stdout if p.returncode == 0 else None

    try:
        return roots.ledger_at(read)
    except roots.Fail as e:
        raise Refuse(str(e))


def read_ledger(text):
    out = []
    for line in text.splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def require_covered(cwd, a):
    """settle --require-covered (T-0481): the newest gate-ledger.jsonl entry on the integration branch has rc 0 and
    either `to` is the branch tip or the only path changed since `to` is the ledger. Raises Refuse naming the
    uncovered range."""
    lpath, _rel = ledger_rel(cwd, a.root)
    tip = git_out(cwd, 'rev-parse', f'refs/heads/{a.integration}')
    lpath = integration_ledger(cwd, tip, lpath)
    p = git(cwd, 'show', f'{tip}:{lpath}')
    if p.returncode and lpath != roots.OLD_LEDGER:  # T-1338: no ledger in the ticket folder yet
        lpath = roots.OLD_LEDGER
        p = git(cwd, 'show', f'{tip}:{lpath}')
    entries = read_ledger(p.stdout) if p.returncode == 0 else []
    last = entries[-1] if entries else None
    if last and last.get('rc') == 0 and last.get('to'):
        if last['to'] == tip:
            return
        d = git(cwd, 'diff', '--name-only', '-z', last['to'], tip)
        if d.returncode == 0 and d.stdout == lpath + '\0':
            return
        start, what = last['to'], 'the newest cover entry is green but older than the tip'
    elif last:
        start, what = last.get('from') or last.get('to') or '?', f"the newest cover entry is red (rc={last.get('rc')})"
    else:
        start = git(cwd, 'merge-base', a.integration, 'HEAD').stdout.strip() or '?'
        what = f'no {lpath} entry on the branch'
    raise Refuse(f'{a.integration} is uncovered: {what}; uncovered range {start[:7]}..{tip[:7]}. Run fanout.py cover '
                 f'{a.integration} --gate CMD... first; the branch is kept and nothing is merged')


def cmd_cover(a):
    """Run the full gate set at the integration tip under the merge lock and append one gate-ledger.jsonl entry,
    committed in the integration worktree (T-0481). Exit 0 green, 1 red (with the bisect line), 2 refused."""
    cwd = pathlib.Path.cwd()
    try:
        if git(cwd, 'rev-parse', '--is-inside-work-tree').returncode:
            raise Refuse('not a git repo: run fanout.py inside a git work tree with a commit')
        if not a.gate:
            raise Refuse('cover needs at least one --gate CMD: the full gate set to run at the integration tip')
        lpath, _rel = ledger_rel(cwd, a.root)
        wt, cur = None, None
        for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
            if line.startswith('worktree '):
                cur = line[len('worktree '):]
            elif line == f'branch refs/heads/{a.integration}':
                wt = pathlib.Path(cur)
        if wt is None:
            raise Refuse(f'no worktree has {a.integration} checked out: cover runs the gates in the integration worktree')
        lanes_dir = (cwd / a.lanes_dir).resolve() if a.lanes_dir else wt.parent
        ctx = {'gate_needs': gate_needs_of(a), 'gate_lock': not a.no_gate_lock and not gate_slots_off(),
               'run_id': 'fanout-' + uuid.uuid4().hex[:12]}
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    logs = lanes_dir / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    try:
        with MergeLock(lanes_dir / 'merge.lock'):
            rc, to, frm, merges, ledger = cover_at(a, cwd, wt, lpath, logs, ctx)
    except Refuse as e:  # a git failure after the gates: the ledger entry may be uncommitted in the tree
        print(f'fanout: cover: {e}', file=sys.stderr)
        return 2
    return cover_report(a, rc, to, frm, merges, ledger)


def cover_at(a, cwd, wt, lpath, logs, ctx):
    """The body of cover (T-0481), lock-free so settle --forward (T-0489) can run it inside the merge lock it already
    holds: run a.gate in the integration worktree wt at its tip, append one <lpath> entry and commit it there.
    The caller holds MergeLock(<lanes dir>/merge.lock). Returns (rc, to, frm, merges, ledger). Raises Refuse."""
    to = git_out(wt, 'rev-parse', 'HEAD')
    lpath = integration_ledger(wt, to, lpath)
    ledger = wt / lpath
    last = ledger if ledger.is_file() else wt / roots.OLD_LEDGER
    prior = read_ledger(last.read_text(encoding='utf-8')) if last.is_file() else []
    frm = (prior[-1].get('to') if prior else None) or git(cwd, 'merge-base', a.integration, 'HEAD').stdout.strip()
    rc, log = 0, ''
    who = types.SimpleNamespace(name='cover')
    reused = []
    for k, gate in enumerate(a.gate, 1):
        got = gate_receipt.reuse(wt, a.gate[k - 1:], (ledger.parent,))
        if got:  # REUSE-COVER
            print(receipt_line(gate, got))
            reused.append({'gate': k, 'receipt': pathlib.Path(got['receipt']).stem,  # no machine path in the ledger
                           **({'flaky': gate_receipt.flaky(got)} if gate_receipt.flaky(got) else {})})  # FLAKY-LEDGER
            continue
        glog = logs / f"cover-{ctx['run_id']}-{k}.log"
        log = str(glog)
        rc = run_gate(gate_argv(ctx, who, types.SimpleNamespace(id=to[:7]), gate), str(wt),
                        dict(ENV, FANOUT_RUN_ID=ctx['run_id']), glog, ctx['run_id'])
        text = log_tail(glog) if rc in (0, 5) else ''
        vacuous, rc = gate_decision(rc, text, gate, a.allow_empty_gate)
        if vacuous and rc:
            print(f'gate vacuous: {gate} ran no tests (--allow-empty-gate accepts it)')
        if rc:
            print(f'red: {gate} rc={rc}')
            break
    merges = []
    if frm:
        for line in git_out(wt, 'log', '--first-parent', '--format=%H%x09%s', f'{frm}..{to}').splitlines():
            sha, _, subj = line.partition('\t')
            m = MERGE_SUBJECT.fullmatch(subj.strip())
            if m:
                merges.append({'sha': sha, 'ticket': m.group(2)})
    merges.reverse()  # oldest first
    bases = tickets.path_bases(wt)  # T-0662: the tracked ledger holds no machine path; the log is `<lanes dir>:<rest>`
    rel = lambda x: tickets.relative_paths(x, bases=bases, extra_lanes=[logs.parent])
    entry = {'at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), 'run_id': ctx['run_id'],
             'integration': a.integration, 'from': frm, 'to': to, 'gates': [rel(g) for g in a.gate], 'rc': rc,
             'log': rel(log), 'merges': merges, **({'reused': reused} if reused else {})}
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, 'a', encoding='utf-8') as f:
        f.write(json.dumps(entry) + '\n')
    git_out(wt, 'add', '-f', '--', lpath)
    git_out(wt, 'commit', '-q', '-m', f'cover {to[:7]}: rc={rc}', '--', lpath)
    return rc, to, frm, merges, ledger


def cover_report(a, rc, to, frm, merges, ledger):
    """Print cover's summary line (and on red the git bisect line); return its exit code, 0 green or 1 red."""
    print(f"cover {a.integration} at {to[:7]}: rc={rc}, {len(merges)} merge(s) since {frm[:7] if frm else '?'}; "
          f"ledger {ledger} (committed)")
    if rc:
        print(f'git bisect start {to} {frm} --first-parent')
        return 1
    return 0


def cmd_sync(a):
    """Bring a running lane level with its integration branch (T-0654). The lane is a branch or a tree path, found in
    `git worktree list --porcelain`; the integration branch is --integration or the lane record's `into`
    (lanes.discover). --paths P,... is the guidance-only form: `git checkout <integration> -- <paths>` in the lane tree
    and one `sync guidance: <integration> <sha7>` commit, refused (exit 2) while a tracked or untracked change sits under
    those paths. Otherwise, under <lanes dir>/merge.lock, merge_generated merges the integration tip into the lane with
    the hash-bound globs taking the integration side, --regen runs when the merge touched a hash-bound path and its
    output there is staged, and the merge commits as `sync: <integration> <sha7> into <lane branch>`; any other conflict
    is aborted, prints `sync conflict: <paths>` and exits 2. Each --gate then runs in the lane tree; red exits 1 with
    the merge kept. Local only: never a push, never main."""
    cwd = pathlib.Path.cwd()
    try:
        trees, cur = {}, None  # {branch: worktree path}
        for line in git_out(cwd, 'worktree', 'list', '--porcelain').splitlines():
            if line.startswith('worktree '):
                cur = line[len('worktree '):]
            elif line.startswith('branch refs/heads/'):
                trees[line[len('branch refs/heads/'):]] = pathlib.Path(cur)
        want = os.path.realpath(a.lane)
        branch = next((b for b, t in trees.items() if b == a.lane or os.path.realpath(t) == want), None)
        wt = trees.get(branch)
        if wt is None:
            raise Refuse(f'sync: no worktree has {a.lane} checked out on a branch; nothing synced')
        integ = a.integration
        if not integ:
            try:
                rec = next((d for d in lanes.discover(lanes.Ctx(str(cwd)))
                            if os.path.realpath(d['path']) == os.path.realpath(wt) and d.get('owner') in ('record', 'host')), None)
            except lanes.LaneError as e:
                raise Refuse(f'sync: lanes.py could not read the lanes: {e}')
            integ = rec and rec.get('into')
            if not integ:
                raise Refuse(f'sync: {wt} has no lane record naming its integration branch: pass --integration')
        if integ == branch:
            raise Refuse(f'sync: {branch} is the integration branch itself')
        sha = git(cwd, 'rev-parse', '--verify', '-q', f'refs/heads/{integ}^{{commit}}').stdout.strip()
        if not sha:
            raise Refuse(f'sync: no branch {integ}; nothing synced')
        if a.paths:
            specs = [x for x in a.paths.split(',') if x]
            if git_out(wt, 'status', '--porcelain', '--', *specs):
                raise Refuse(f'sync --paths: {wt} has uncommitted changes under {" ".join(specs)}: commit or discard '
                             f'them first; nothing synced')
            present = [x for x in specs if git_out(wt, 'ls-tree', '-r', '--name-only', sha, '--', x)]
            if present:
                c = git(wt, 'checkout', sha, '--', *present)
                if c.returncode:
                    raise Refuse(f'sync --paths: git checkout failed in {wt}: {(c.stderr or c.stdout).strip()}')
            if git(wt, 'diff', '--cached', '--quiet').returncode == 0:
                print(f'sync guidance: {branch} already has {" ".join(specs)} from {integ} {sha[:7]}')
                return 0
            git_out(wt, 'commit', '-q', '-m', f'sync guidance: {integ} {sha[:7]}')
            print(f'sync guidance: {integ} {sha[:7]} into {branch}')
            return 0
        if git_out(wt, 'status', '--porcelain', '--untracked-files=no'):
            raise Refuse(f'sync: {wt} has uncommitted tracked changes: commit or discard them first; nothing synced')
        root = wt / ledger_rel(cwd, a.root)[1]
        specs = [':(top,glob)' + g for g in tickets.hash_bound_globs(root)]
        lanes_dir = (cwd / a.lanes_dir).resolve() if a.lanes_dir else (trees.get(integ) or wt).parent
        logs = lanes_dir / 'logs'
        logs.mkdir(parents=True, exist_ok=True)

        def abort(why):
            if in_merge(wt):
                git(wt, 'merge', '--abort')
            if in_merge(wt):
                why += f'; git merge --abort left MERGE_HEAD in {wt}: run it there by hand'
            raise Refuse(why)

        with MergeLock(lanes_dir / 'merge.lock'):
            m = merge_generated(wt, sha, root, theirs=specs)
            if m == 'up to date':
                print(f'sync: {branch} already has {integ} {sha[:7]}')
                return 0
            if m:
                kind, detail = m
                if kind == 'conflict':
                    if in_merge(wt):
                        git(wt, 'merge', '--abort')
                    print(f'sync conflict: {detail}')
                    return 2
                abort({'failed': f'sync: git merge {sha[:7]} failed in {wt}: {detail}',
                       'merge-file': f'sync: git merge-file --union {detail}',
                       'roadmap': f'sync: tickets.py roadmap failed in {wt}, the merge is aborted: {detail}'}[kind])
            if a.regen and specs and git_out(wt, 'diff', '--cached', '--name-only', 'HEAD', '--', *specs):
                r = subprocess.run(['bash', '-c', a.regen], cwd=str(wt), env=ENV, stdin=subprocess.DEVNULL,
                                   capture_output=True, text=True)
                if r.returncode:
                    abort(f'sync: --regen {a.regen} failed rc={r.returncode} in {wt}, the merge is aborted: '
                          f'{first_line((r.stderr or r.stdout).strip())}')
                git(wt, 'add', '-A', '--', *specs)
            c = git(wt, 'commit', '-q', '-m', f'sync: {integ} {sha[:7]} into {branch}')
            if c.returncode:
                abort(f'sync: the merge commit failed in {wt}: {(c.stderr or c.stdout).strip() or c.returncode}')
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    ctx = {'gate_needs': gate_needs_of(a), 'gate_lock': not a.no_gate_lock and not gate_slots_off(),
           'run_id': 'fanout-' + uuid.uuid4().hex[:12]}
    who = types.SimpleNamespace(name='sync')
    for k, gate in enumerate(a.gate or [], 1):
        glog = logs / f"sync-{ctx['run_id']}-{k}.log"
        rc = run_gate(gate_argv(ctx, who, types.SimpleNamespace(id=branch), gate), str(wt),
                        dict(ENV, FANOUT_RUN_ID=ctx['run_id']), glog, ctx['run_id'])
        if rc:
            print(f'red: {gate} rc={rc} (log {glog}); the sync merge is kept on {branch}')
            return 1
    print(f'synced: {integ} {sha[:7]} into {branch}')
    return 0


def cmd_roll(a):
    try:
        ctx = roll_preflight(a)
        roll_setup(ctx)
    except Refuse as e:
        print(f'fanout: {e}', file=sys.stderr)
        return 2
    try:
        ctx['run_id'] = 'fanout-' + uuid.uuid4().hex[:12]
        ctx['cond'] = threading.Condition()
        lane, t = ctx['lane'], ctx['ticket']
        kind, tier = ctx['kinds'][t.id]
        say(ctx, lane, t.id, f"roll {lane.branch} onto {ctx['main']} (lane {kind}" + (f' level {tier}' if tier else '') + ')')
        try:
            outcome, commit = roll_ticket(ctx, MergeLock(ctx['lanes_dir'] / 'merge.lock'))
        except Exception as e:  # a git or IO failure mid-roll: report it
            outcome, commit = f'error: {first_line(str(e), type(e).__name__)}', ''
        say(ctx, lane, t.id, outcome)
        if outcome == 'merged':
            say(ctx, lane, t.id, f"{ctx['main']} at {git(ctx['cwd'], 'rev-parse', '--short', 'refs/heads/' + ctx['main']).stdout.strip()} "
                                 f'(merge {commit})')
            if kind == 'solo':
                queue_prune(ctx, lane, t, tier)
        return 0 if outcome == 'merged' else 1
    finally:  # T-0452: the detached scratch holds no branch; roll_setup makes it again on the next roll
        drop_trees(ctx['cwd'], [ctx['integ_dir']])


def selftest(spec=None, listing=False):
    from fanout_tests import selftest as run_tests
    return run_tests(spec, listing)


REUSE_HELP = (' A gate is skipped only when every later gate is covered too. '
              'An uncovered gate may need what this gate installs or builds.')

USAGE = ('usage: fanout.py run <spec>... [--root .sdlc] [--base REF] [--integration BRANCH] '
         '[--lanes-dir DIR] [--gate CMD]... [--driver CMD] [--rewrite-refs] [--dry-run] '
         '[--lane auto|solo|full] [--max-lanes N] [--yes-many] [--stagger SECS] [--allow-overlap] [--allow-empty-gate] '
         '[--no-gate-lock] [--gate-need [PREFIX::]RES=N]... [--light-gate CMD]... | '
         'fanout.py prep <spec>... [the run flags but --driver and --dry-run] | '
         'fanout.py land <branch> [--ticket T-NNNN] [--root .sdlc] [--base REF] [--integration BRANCH] [--lanes-dir DIR] '
         '[--gate CMD]... [--light-gate CMD]... [--rewrite-refs] [--lane auto|solo|full] [--allow-empty-gate] [--no-gate-lock] '
         '[--gate-need [PREFIX::]RES=N]... | '
         'fanout.py roll <branch> [--ticket T-NNNN] [--root .sdlc] [--main BRANCH] [--lanes-dir DIR] [--gate CMD]... '
         '[--rewrite-refs] [--lane auto|solo|full] [--allow-empty-gate] [--no-gate-lock] [--gate-need [PREFIX::]RES=N]... | '
         'fanout.py settle <integration> [--root .sdlc] [--require-covered] [--forward --gate CMD... [--force] [--lanes-dir DIR] '
         '[--gate-need ...] [--no-gate-lock] [--allow-empty-gate]] [--catch-up [--force] [--lanes-dir DIR]] | '
         'fanout.py cover <integration> [--root .sdlc] [--lanes-dir DIR] --gate CMD... [--gate-need [PREFIX::]RES=N]... '
         '[--no-gate-lock] [--allow-empty-gate] | '
         'fanout.py sync <lane> [--integration BRANCH] [--root .sdlc] [--lanes-dir DIR] [--gate CMD]... [--regen CMD] '
         '[--paths P,...] | '
         'fanout.py queue [--lanes-dir DIR] [--integration BRANCH] | '
         'fanout.py selftest [--shard i/n | --case NAME ...] [--list]\n'
         '  each <spec> is <lane>=<id>[,<id>...] (a worktree and a driver per ticket) or '
         '<lane>@<branch>=<id>[,<id>...] (an external branch registered by an `external_branch: <branch>` '
         'line in the project settings: no worktree, no driver)')


def main(argv):
    if argv[:1] == ['selftest']:
        try:
            spec, listing = shards.selftest_args(argv[1:])
        except ValueError as e:
            print(f'fanout.py: {e}', file=sys.stderr)
            return 2
        return selftest(spec, listing)
    if argv[:1] not in (['run'], ['prep'], ['land'], ['roll'], ['settle'], ['cover'], ['sync'], ['queue']):
        print(USAGE, file=sys.stderr)
        return 2
    if plugin_min.check_stale():  # T-0679 warning; T-0808: exit 2 from an older install folder beside a newer one
        return 2
    if argv[0] == 'queue':
        qp = argparse.ArgumentParser(prog='fanout.py queue', description='Print the land order of one lanes dir '
                                     '(T-0687): the merge.lock holder, then each other live `fanout.py land`.')
        qp.add_argument('--lanes-dir', help='where merge.lock is (default <worktree root>/fanout)')
        qp.add_argument('--integration', metavar='BRANCH', help='only the lands into this integration branch')
        return cmd_queue(qp.parse_args(argv[1:]))
    if argv[0] == 'settle':
        sp = argparse.ArgumentParser(prog='fanout.py settle', description='Fast-forward the current branch to a landed '
                                     'integration branch, then close its worktree through lanes.py: the archive ref '
                                     'first, then the tree and the branch (local only).')
        sp.add_argument('integration', help='the integration branch `prep` printed, for example fanout/2026-10-11')
        sp.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc): the ledger is '
                        f'{roots.LEDGER} on the integration branch')
        sp.add_argument('--require-covered', action='store_true', help='refuse (exit 2, nothing merged) unless the newest '
                        f'{roots.LEDGER} entry is green and covers the integration tip (fanout.py cover, T-0481)')
        sp.add_argument('--forward', action='store_true', help='a diverged integration branch (T-0489): merge the current '
                        'branch into it under the merge lock, regenerate the roadmap and router files, union notes.md, '
                        'run cover with --gate at the new tip, and fast-forward only when it is green (needs --gate)')
        sp.add_argument('--catch-up', action='store_true', help='bring the current branch into the integration branch '
                        '(T-0681): the --forward merge under the merge lock, with the generated files regenerated, and '
                        'stop: no cover, no fast-forward, the worktree and branch kept')
        sp.add_argument('--notes-of', metavar='T-NNNN', help='with --records: the section `tickets.py close` adds for this ticket to the '
                        'notes file may have changed too, and nothing else in that file (T-1303)')
        sp.add_argument('--force', action='store_true', help='with --forward or --catch-up: skip the running-role check (T-0656), which '
                        'otherwise refuses (exit 2, nothing merged) while a `<role>-<level>.running` marker is under the '
                        'integration worktree or a lane into it')
        sp.add_argument('--gate', action='append', metavar='CMD', help='with --forward: the full gate set cover runs '
                        'in the integration worktree (repeatable, in order; the first red one stops)')
        sp.add_argument('--records', action='append', metavar='PATHSPEC', help='with --forward: do not run --gate when `land --receipt` '
                        'ran it green on the last merge and only plain files under PATHSPEC changed since (repeatable, T-1303)')
        sp.add_argument('--lanes-dir', help='with --forward or --catch-up: where merge.lock and logs/ are (default: the integration '
                        'worktree\'s parent)')
        sp.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N', help='as for run')
        sp.add_argument('--no-gate-lock', action='store_true', help='as for run')
        sp.add_argument('--allow-empty-gate', action='store_true', help='as for run')
        return cmd_settle(sp.parse_args(argv[1:]))
    if argv[0] == 'sync':
        yp = argparse.ArgumentParser(prog='fanout.py sync', description='Bring a running lane level with its integration '
                                     'branch (T-0654): merge it in under the merge lock, resolve the generated and '
                                     'hash-bound files, run the light gates; or, with --paths, copy guidance files only.')
        yp.add_argument('lane', help='the lane branch or its worktree path')
        yp.add_argument('--integration', metavar='BRANCH', help='the branch to sync from (default: the lane record\'s `into`)')
        yp.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc): its settings '
                        'declare the hash_bound globs and `tickets.py roadmap` regenerates its generated files')
        yp.add_argument('--lanes-dir', help='where merge.lock and logs/ are (default: the integration worktree\'s parent, '
                        'else the lane tree\'s)')
        yp.add_argument('--gate', action='append', metavar='CMD', help='a light gate run in the lane tree after the merge '
                        'commit; red exits 1 and keeps the merge (repeatable, in order)')
        yp.add_argument('--regen', metavar='CMD', help='run in the lane tree when the merge touched a hash_bound path, '
                        'after those conflicts took the integration side; its output under those globs is staged')
        yp.add_argument('--paths', metavar='P,...', help='guidance-only sync, for example .agents/,AGENTS.md,.claude/: '
                        'check those paths out from the integration branch and commit them, no merge')
        yp.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N', help='as for run')
        yp.add_argument('--no-gate-lock', action='store_true', help='as for run')
        return cmd_sync(yp.parse_args(argv[1:]))
    if argv[0] == 'cover':
        cp = argparse.ArgumentParser(prog='fanout.py cover', description='Run the full gate set at the integration tip '
                                     f'under the merge lock and append one {roots.LEDGER} entry, committed on the '
                                     'integration branch (T-0481). Red prints the git bisect line and exits 1.')
        cp.add_argument('integration', help='the integration branch, checked out in its worktree')
        cp.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc)')
        cp.add_argument('--lanes-dir', help='where merge.lock and logs/ are (default: the integration worktree\'s parent)')
        cp.add_argument('--gate', action='append', metavar='CMD', help='the full gate set, run in the integration '
                        'worktree at its tip (repeatable, in order; the first red one stops)' + REUSE_HELP)
        cp.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N', help='as for run')
        cp.add_argument('--no-gate-lock', action='store_true', help='as for run')
        cp.add_argument('--allow-empty-gate', action='store_true', help='as for run')
        return cmd_cover(cp.parse_args(argv[1:]))
    if argv[0] == 'roll':
        rp = argparse.ArgumentParser(prog='fanout.py roll', description='Land one rolling lane on main at once (T-0374): '
                                     'verified, based on an ancestor of main, touching no hash_bound path in '
                                     'the project settings. Main only fast-forwards; any other lane is `integration`.')
        rp.add_argument('branch', help='the finished branch, for example worktree-T-0001-solo')
        rp.add_argument('--ticket', metavar='T-NNNN', help='as for land')
        rp.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc)')
        rp.add_argument('--main', metavar='BRANCH', help='the branch to land on (default: the main worktree\'s branch)')
        rp.add_argument('--lanes-dir', help='where the rolling scratch worktree and the logs go '
                        '(default <worktree root>/fanout: the sibling <main checkout>.wt/fanout)')
        rp.add_argument('--gate', action='append', metavar='CMD', help='run in the scratch worktree after the merge; '
                        'red resets the merge and main stays (repeatable, in order)')
        rp.add_argument('--rewrite-refs', action='store_true', help='as for run')
        rp.add_argument('--lane', choices=('auto', 'solo', 'full'), default='auto', help='as for land')
        rp.add_argument('--allow-empty-gate', action='store_true', help='as for run')
        rp.add_argument('--no-gate-lock', action='store_true', help='as for run')
        rp.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N', help='as for run')
        return cmd_roll(rp.parse_args(argv[1:]))
    if argv[0] == 'land':
        lp = argparse.ArgumentParser(prog='fanout.py land', description='Merge one finished sub-agent branch behind the '
                                     'locked merge and the gates, then close its ticket on the integration branch.')
        lp.add_argument('branch', help='the branch a sub-agent (or the parent, for a full ticket) committed on, '
                        'for example worktree-T-0001-solo')
        lp.add_argument('--ticket', metavar='T-NNNN', help='the ticket the branch delivers (else read from a '
                        'worktree-<id>-solo branch name)')
        lp.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc)')
        lp.add_argument('--transcript', help='the solo sub-agent transcript (jsonl): prices the ticket\'s solo runs.jsonl row (T-0331)')
        lp.add_argument('--tokens', type=int, help='subagent_tokens from the notice, when there is no transcript')
        lp.add_argument('--base', help='commit for a new integration branch (default HEAD)')
        lp.add_argument('--integration', help='integration branch (default fanout/<YYYY-MM-DD>)')
        lp.add_argument('--lanes-dir', help='where the integration worktree, logs and report go '
                        '(default <worktree root>/fanout: the sibling <main checkout>.wt/fanout)')
        lp.add_argument('--gate', action='append', metavar='CMD', help='run in the integration worktree after the '
                        'merge; red resets the merge (repeatable, in order)' + REUSE_HELP)
        lp.add_argument('--receipt', action='store_true', help='keep a receipt of each gate run, which `settle --records` reads (T-1303)')
        lp.add_argument('--light-gate', action='append', metavar='CMD', help='the light set, run instead of --gate when '
                        'every merged path outside the ticket root matches a light_scope glob and the project settings declare '
                        '`merge_gate: light` (else exit 2; repeatable, T-0481)')
        lp.add_argument('--rewrite-refs', action='store_true', help='as for run')
        lp.add_argument('--lane', choices=('auto', 'solo', 'full'), default='auto',
                        help='auto (default): a worktree-<id>-solo branch is a solo delivery, any other a full one')
        lp.add_argument('--allow-empty-gate', action='store_true', help='as for run')
        lp.add_argument('--no-gate-lock', action='store_true', help='as for run')
        lp.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N', help='as for run')
        return cmd_land(lp.parse_args(argv[1:]))
    ap = argparse.ArgumentParser(prog=f'fanout.py {argv[0]}', description=__doc__.split('\n')[0])
    ap.add_argument('lanes', nargs='+', metavar='<lane>[@<branch>]=<id>[,<id>...]',
                    help='a lane spec: <lane>=<id>[,<id>...] runs a worktree and a driver per ticket; '
                    '<lane>@<branch>=<id>[,<id>...] merges an outside agent\'s branch, registered by an '
                    '`external_branch: <branch>` line in the project settings (else run refuses with exit 2), with no '
                    'worktree and no driver, and never writes that branch')
    ap.add_argument('--root', default='.sdlc', help='ticket root, relative to the cwd (default .sdlc)')
    ap.add_argument('--base', help='commit for a new integration branch (default HEAD)')
    ap.add_argument('--integration', help='integration branch (default fanout/<YYYY-MM-DD>)')
    ap.add_argument('--lanes-dir', help='where the worktrees, logs and report go '
                    '(default <worktree root>/fanout: the sibling <main checkout>.wt/fanout, outside the repo); '
                    'inside the repo it must be gitignored (add the dir to .gitignore) or run refuses with exit 2')
    ap.add_argument('--gate', action='append', metavar='CMD', help='run in the integration worktree after each merge; '
                    'red resets the merge (repeatable, in order)' + REUSE_HELP)
    ap.add_argument('--light-gate', action='append', metavar='CMD', help='the light set, run instead of --gate for a '
                    'merge whose paths outside the ticket root all match a light_scope glob; needs `merge_gate: light` '
                    'in the project settings (else exit 2; repeatable, T-0481)')
    if argv[0] == 'run':
        ap.add_argument('--driver', metavar='CMD', help='run per ticket in the lane worktree via bash -c '
                        '(default: a headless sdlc factory running /sdlc:chain; on Claude it needs SDLC_CLAUDE_EXEC=1)')
    ap.add_argument('--rewrite-refs', action='store_true', help='opt-in, numbered mode only: when a ticket '
                    'closes, rewrite files outside the ticket folder that cite <rel>/NNNN-<slug> to '
                    '<rel>/.NNNN-<slug> (passed to tickets.py close). Without it such a close is refused')
    ap.add_argument('--lane', choices=('auto', 'solo', 'full'), default='auto',
                    help='auto (default): steps.py lane picks solo (ticket level L1 and L2) or the full chain per ticket; '
                    'solo or full forces it for every ticket')
    ap.add_argument('--max-lanes', type=int, default=MAX_LANES_DEFAULT, metavar='N',
                    help=f'most regular lanes in one run (default {MAX_LANES_DEFAULT}); above {MAX_LANES_HARD} needs --yes-many')
    ap.add_argument('--yes-many', action='store_true', help=f'confirm a --max-lanes above {MAX_LANES_HARD}')
    ap.add_argument('--stagger', type=float, default=STAGGER_DEFAULT, metavar='SECS',
                    help=f'seconds between lane starts (default {STAGGER_DEFAULT}; 0 for none)')
    ap.add_argument('--allow-overlap', action='store_true',
                    help='run tickets in different lanes whose planned scope overlaps (the merge-time wait serializes them)')
    ap.add_argument('--allow-empty-gate', action='store_true',
                    help='merge although a gate ran no tests (unittest "Ran 0 tests", pytest "no tests ran" or rc 5)')
    ap.add_argument('--no-gate-lock', action='store_true',
                    help='run each gate bare, not through gate_lock.py (as does SDLC_GATE_SLOTS=0)')
    ap.add_argument('--gate-need', action='append', metavar='[PREFIX::]RES=N',
                    help='the gate lock need of the gates whose command starts with PREFIX (every gate when omitted), '
                    'for example compute_units=1; a cheap gate (check.py, generate --check) defaults to compute_units=1 '
                    '(repeatable)')
    if argv[0] == 'prep':  # prep never runs a driver and never creates anything, so it has neither flag
        ap.add_argument('--force', action='store_true',
                        help='open every lane although the load is over the gate lock max_load (else prep opens 1)')
        ap.set_defaults(driver=None, dry_run=True)
        return cmd_prep(ap.parse_intermixed_args(argv[1:]))
    ap.add_argument('--dry-run', action='store_true', help='print the plan and create nothing')
    return cmd_run(ap.parse_intermixed_args(argv[1:]))


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
