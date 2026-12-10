# Notes

`tickets.py close` appends follow-ups that did not become tickets.
Standing maintainer rulings are in [DECISIONS.md](DECISIONS.md). Triaged against main on 2026-12-10 (T-0957): it keeps the items confirmed live, plus behaviour claims not yet re-checked, kept verbatim (their `plugins/sdlc-lite/` paths are now `plugins/sdlc/`, line numbers drifted).

## T-0675: close drops follow-ups whose leading file path matches a filed ticket's slug (2026-10-20)

- decide: plugins/sdlc-lite/scripts/tickets.py:3777 the path-skip regex also strips a leading word like `Node.js`, and the shorter key (e.g. `src/x.py: fix bug` -> `fix-bug`) can now match an unrelated ticket folder slugged `fix-bug`; narrow, but a new false-duplicate path.

## T-0680: lanes.py open --into an integration branch writes the claim and lane record there, not on main (2026-10-20)

- note: the builder's Open item stands. `lanes.py close` removes `branch:` lines only from the main checkout's root, so a record written in an integration tree is not removed by close (possible follow-up ticket).

## T-0692: lane_setup config commands run by lanes.py open (2026-10-20)

- note: docs/specs/sdlc/lane-lifecycle.md:220 says a failed setup records `setup: failed rc=<n>`; plugins/sdlc/scripts/lanes.py:328 records `setup: failed rc=<n> (<cmd>)`.

## T-0697: gate_lock admits by load from a CPU-count default when policy sets no max_load (2026-10-21)

- fix-now: docs/specs/sdlc/gate-lock-admission.md:208 still says "the cap is off unless the operator sets it"; an absent max_load is the CPU-count default (plugins/sdlc/scripts/gate_lock.py:357).

## T-0714: Review-fix resume refreshes the recorded end tree and keeps the report header (2026-10-22)

- decide: plugins/sdlc-lite/scripts/dispatch.py:1868: decide: `record --update` accepts any completed attempt of any role, not only a resumed builder or ui-designer, and checks only report format; a hand-edited verifier fail rewritten to pass would be accepted and get a fresh `result_sha256` in the attempt (runs.jsonl keeps the original sha, and nothing compares the sha to the file today, so this adds no new capability over editing the file). Consider restricting `--update` to builder and solo, or leaving the old sha in the attempt.

## T-0715: Plan review lines in a tracked handoff use repo-relative paths (2026-10-22)

- note: plugins/sdlc-lite/scripts/steps.py:3279 an `invalid result: <path>` line from print_action is not passed through repo_relative; only the reason and read: lines are.

## T-0719: dispatch.py record --no-result closes a stalled solo as failed (2026-10-22)

- decide: plugins/sdlc-lite/scripts/dispatch.py:972 (conductor check): the closed solo attempt does not show `failed` in `dispatch.py status`. `status` lists only `*.attempt.json` files, and a solo dispatch has none (T-0350). So the live probe printed `no attempts in <dir>` before and after, on both the base and built trees. The solo's runs.jsonl row also still reads `exit_code: 0` and `cost_usd: null` after the `--no-result` close. The only record of "failed" is exit 1 plus the stdout and stderr text. The ticket's criteria do not require a durable failed state, so this is a follow-up, not a fail.

## T-0720: fanout.py land finds a verifier result recorded by prepare --tree (2026-10-22)

- decide: plugins/sdlc-lite/scripts/fanout.py:2550: decide: the new main-checkout fallback in branch_verdict is bound to the ticket slug but not to the current build (no sha or timestamp check). A pass left in main's records dir by an earlier attempt (for example a land that carried a pass into main and then failed its gate) is accepted when a fresh lane for the same ticket holds no verifier and none is committed on the branch. A newer lane-copy or branch result outranks it, a different ticket cannot collide, and the other fallbacks have the same property inside one lane, so it matches the criteria but is the stale-result window the conductor asked about.

## T-0723: land drops a lane's stale open folder of a ticket closed on integration (2026-10-22)

- decide: plugins/sdlc/scripts/fanout.py:1807 the `ls-files` pathspec `{trel}/*/handoff.md` matches across slashes and the code keys on `parent.name` only, so a nested closed folder (for example under `archive/`) can make an unrelated open folder read as stale.

## T-0726: steps.py split sets SDLC_TMP_WORKTREES for guard and red spans (2026-10-22)

- note: plugins/sdlc/scripts/steps.py:4108, :4620, :4712, :4873, :5131, plugins/sdlc/scripts/redck.py:209, plugins/sdlc/scripts/specgate.py:163 and plugins/sdlc/scripts/traces/rerun.py:115 still call `run_guard`/`red_first` without `tmp`, so those spans run without a fresh SDLC_TMP_WORKTREES.

## T-0758: The land command prep prints names the branch the host actually made (2026-10-24)

- note: plugins/sdlc/scripts/fanout.py:2669 `branch_repo` prints `landing the host branch <b>` for `roll` too (roll_preflight calls it at :3052), where the action is a roll onto main.

## T-0760: dispatch.py advance does not route a blocked solo as done (2026-10-24)

- note: plugins/sdlc-lite/scripts/dispatch.py:2304 the match is case-insensitive and needs no colon, so a first line such as `Blocked on nothing; unblocked` also reads as blocked (probe returned that line); the contract shape is `blocked: <question>`, so anchoring on `blocked:` or the `solo blocked` pointer would be tighter.

## T-0764: prep and record print no sweep lines for other repos (2026-10-24)

- decide: plugins/sdlc/scripts/dispatch.py:1626 `record` still prints one `unmarked:` line per own-repo folder, with no summary line; the T-0764 Goal asked for at most one summary line for this repo.

## T-0765: steps.py amend and swap can retag a red-at-base criterion to guard (2026-10-24)

- decide: plugins/sdlc-lite/scripts/steps.py:1106 (base_sha) with :4512 (red_green_at_base): decide: the base the proof runs at is still builder-writable. Observed: a step handoff `base:` line naming an older ancestor (or a rewritten `base-sha` file) is accepted by base_sha when it is an ancestor of HEAD, and no hook protects either file (warn-handoff-edit.sh only warns; block-role-write.sh exempts the builder). In a scratch repo where `flag.txt` exists at ancestor A, is deleted at the real base B and restored by the build, `test -f flag.txt` is red at B (an honest run refuses: "not green at base ... (exit 1)"), but with `base: A` added to the step handoff `steps.py amend` retagged it to `(guard)` and exited 0. What stops it: only that the retagged span must also be green now (a forged base with a span red now is refused as "(guard) red now"), so the forgery needs a span that is red at the real base, green at an older commit and green after the build, and the `base:` line already governs every span's SDLC_BASE_SHA at the same trust level. A cheap hardening, if wanted: take the retag base only from the dispatch-recorded base-sha, or require the named base to equal it.

## T-0768: fanout.py land names the gate log and failing line on red (2026-10-24)

- fix-now: plugins/sdlc/scripts/fanout.py:1986 and :2008 `glog.read_text(...)` read the whole gate log into memory before scanning it; a bounded tail read would find the same last failing line.

## T-0770: settle --forward exits 0 after advancing main with lanes still open (2026-10-24)

- note: plugins/sdlc/skills/run-plan/references/run-rules.md:37 says settle always removes the integration worktree and deletes the branch; with lanes still open it exits 0 and keeps the integration tree (T-0770).

## T-0780: Give the fanout skill room under its size limit (2026-10-24)

- note: plugins/sdlc/skills/fanout/references/lane-lifecycle.md:9 says an integration tree with uncommitted tracked changes is refused as `integration dirty`, without the T-0772 exception for generated bookkeeping files.

## T-0786: The solo dispatch record lives in the tree that owns the solo's records (2026-10-25)

- note: plugins/sdlc/scripts/dispatch.py:1775 `prune_solo_name` picks the newest solo `*.dispatch.json` by `st_mtime`, against plugins/sdlc/AGENTS.md:26 (order.py owns newest-result ordering, never mtime).

## T-0787: steps.py lane writes skips.md in the tree that owns the ticket (2026-10-25)

- decide: plugins/sdlc-lite/scripts/steps.py:1110-1120: decide: readers do not find skips.md lines written in the old location. `skips_path` returns the lane twin whenever its folder exists, not when the file exists. A probe (main checkout plus a lane listing T-0004, main's `skips.md` holding `- lane: full ...`, `step cap approved: plan.md: me: why`, `lane override: solo`, uncommitted, none in the lane) printed `step_cap_approved ... False`, and `steps.py lane` ignored the old override and wrote only to the lane's `skips.md`. This affects only in-flight tickets whose old lines are uncommitted in main (committed ones are in the lane's copy too); the effect is a re-decided lane or a re-asked approval, not data loss. A fallback to the main file when the lane twin lacks it, for reads, would close it.

## T-0796: interrupted and stale-running attempts go unnoticed until a person looks (2026-10-28)

- decide: plugins/sdlc-lite/scripts/dispatch.py:1099 and :1167: `wait` and the agent-name state lookup still use `attempt_state`, so a closed-ticket running attempt reads running there. note: outside the ticket's stated scope (`status`, `recover`, over-budget lines).

## T-0797: tickets.py close deletes skips.md and other ticket-folder files (#83) (2026-10-28)

- fix-now: plugins/sdlc/scripts/tickets.py:3779 the close docstring says "move_skips moves a task-folder skips.md into the records dir" without the untracked-only qualifier that move_skips has (tickets.py:2360).
- note: docs/specs/sdlc/design.md:5 "plus `skips.md` until a fanout close moves it" is true only for an untracked skips.md.

## T-0853: Import six ui-* skills into design (2026-11-15)

- decide: plugins/design/skills/ui-interaction-dev/SKILL.md and ui-showcase-bento/SKILL.md: note: say `node --test scripts/`, which exits 1 on Node 24; plain `node --test` is green; imported text left as authored, the builder named the working form in AGENTS.md.

## T-0857: New repos keep tickets in docs/tickets (2026-11-19)

- decide: plugins/sdlc/scripts/onboard.py (`ticket_root_change`): a repo that already has docs/layout.md with the default `work/` home but no `.sdlc/config` gets `work_root: docs/tickets`; observed in scratch repo r2, `docs_check.py` then reports `D-1 docs/tickets/` and `D-12 docs/tickets/ROADMAP.md` errors after the first ticket. The builder flagged this as an untested edge; no criterion covers it.

## T-0870: Live mode's documented lane flow works without a ticket: open a registered lane, see it in overlap and list, m (2026-11-20)

- note: docs/references/sdlc-internals.md:145 lists lanes.py as serving "fanout, integration and solo worktree lanes"; kind live exists (plugins/sdlc/scripts/lanes.py:85).

## T-0902: Design one council engine from council-rules and rsi Council (2026-12-02)

- fix-now: docs/specs/council/engine.md:140 cites plugins/rsi/skills/council-review/SKILL.md:14 (`disable-model-invocation: false`) and plugins/brand-design/skills/check-brand-council/SKILL.md:13 (an argument-hint) for "the two model-only rsi skills"; neither line supports the claim.

## T-0903: brand-design: brand-corpus MCP does not start under Codex (2026-12-02)

- fix-now: README.md:11 still says "the `brand-corpus` MCP (Claude Code only)"; .claude-plugin/marketplace.json no longer says so.

## T-0904: rsi: Codex loads hooks/hooks.json that the docs and check-packaging call Claude-only (2026-12-02)

- note: plugins/rsi/README.md:121 still names `hooks/hooks.json`; the Claude hooks are in plugins/rsi/adapters/claude/hooks.json.

## T-0912: context: council-system skill for authoring council systems (roles, rules, protocols, workflows, rosters) (2026-12-02)

- fix-now: plugins/context/skills/council-system/SKILL.md:132 requires a dissent record when a run closes "at a cap"; references/protocol.md:90 says `capped` or `split`. The two should agree.
- fix-now: plugins/context/skills/council-system/references/enforcement.md:7 says "no check in the last column", but the table's last column is "Typical home" (the check is column 3).
- note: plugins/context/skills/council-system/SKILL.md:32 calls templates/roster.json "A blank roster"; the file is a filled API design review example.

## T-0920: ICM T4: onboard writes CONTEXT.md in a declared repo; v2 folder-contract template set (2026-12-02)

- decide: `plugins/sdlc/scripts/onboard.py:810` in a declared repo `docs/CONTEXT.md` links a home that has a `README.md` to that README (observed `- [guides/](guides/README.md)`), so `docs/guides/CONTEXT.md` has no link from the top hub. `docs/references/layered-context-pattern.md:55` now states this, but `docs/specs/repo-onboarding/design.md:84` still lists "each hub's Contents linking its children" as a way in. Raised at attempt 1; T-0921 does not cover it.

## T-0921: ICM T5: onboard.py migrate-context (copy, verify, remove) (2026-12-02)

- decide: plugins/sdlc/scripts/onboard.py:1962 with a hand-edited root block, `migrate-context --apply` exits 0, declares the layout and removes `docs/AGENTS.md`, but leaves the v1 root block (stderr `edited AGENTS.md: the managed block was edited by hand; left unchanged`). `check` then exits 1 with `edited AGENTS.md` and `broken-link AGENTS.md: docs/AGENTS.md`. It already exited 1 (`edited AGENTS.md`) before the run. Decide whether apply should refuse up front or exit 1 here.

## T-0924: ICM T8: Migrate this repo's docs/ (2026-12-03)

- decide: docs/work/CONTEXT.md:1 a legacy `sdlc-lite:managed` v1 block (lines 1 to 7) with stale stage counts still stands above the generated block. -> T-0956
- decide: .sdlc/CONTEXT.md:74 the hand line names `plugins/sdlc-lite/scripts/run.sh` and `plugins/sdlc-lite/adapters/codex/models.json`; no `plugins/sdlc-lite` folder exists.

## T-0925: ICM T9: Rename the .sdlc router to .sdlc/CONTEXT.md with a forwarding AGENTS.md (2026-12-02)

- decide: plugins/sdlc/scripts/onboard.py:445 the shipped root block says "The `.sdlc/AGENTS.md` Folder layout lists what may sit at the top"; in a declared repo that file is the forwarder and the Folder layout section is in `.sdlc/CONTEXT.md`. It still resolves through the forwarder link; changing it bumps a template set.
- decide: plugins/sdlc/scripts/tickets.py:7075 on the switch to declared, hand-written text in `.sdlc/AGENTS.md` stays in the forwarder and is not carried into `.sdlc/CONTEXT.md` (observed). This repo's `.sdlc/AGENTS.md` has hand text that T8 lists as a referrer, so T8 or the maintainer decides whether it moves.
- note: plugins/sdlc/scripts/tickets.py:3269 declaring folder contracts makes `tickets.py check` exit 1 (`CONTEXT.md: router block missing`, `AGENTS.md: forwarder block stale`, `by-hand.md: router block stale`) until one `tickets.py roadmap` or another writer command runs; observed in all four declared fixtures. T8's `tickets.py check` clean needs that run after the migration writes the layout line.
- decide: plugins/sdlc/scripts/tickets.py:3086 under `layout: topics` in a declared repo the legacy `.sdlc/work/` and `.sdlc/notes/` `AGENTS.md` and `CLAUDE.md` pairs stay on disk with their old managed blocks and are no longer checked (observed: both forms present, `check` rc 0). Nothing removes them, since `migrate-context` covers `docs/`.

## T-0926: ICM T10: Move the mailbox protocol and the supervisor pair to CONTEXT.md with a forwarder (2026-12-02)

- decide: plugins/sdlc/scripts/messages.py:876 `protocol_of` follows the declaration, not the files on disk. In a repo declared after its mailbox exists, an `expire` no-reply notice (`messages.py:1366`) is stamped `.sdlc/messages/CONTEXT.md` before any send, reply or roadmap has written that file. Observed: the notice in `new/alice/` held `protocol: .sdlc/messages/CONTEXT.md` while `ls .sdlc/messages/CONTEXT.md` said no such file. By code, not by a watcher run, the wake prompt at `plugins/sdlc/scripts/supervisor.py:1110` names the same missing file in that window. The next send or reply closes it.
- decide: plugins/sdlc/scripts/messages.py:621 a reader one release back refuses a `CONTEXT.md`-stamped message, and its `list` then fails for the whole mailbox (observed: pre-build `messages.py list` on the declared mailbox printed `protocol is not .sdlc/messages/AGENTS.md`). The design's skew rule (docs/specs/repo-onboarding/icm-layout.md:173) asks only for the dual-read release (T1 to T3), which does not read the new value, so a shared mailbox needs every host on this release before the repo is declared.
