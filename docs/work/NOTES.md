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
- note: plugins/sdlc/skills/agent/SKILL.md:31 and plugins/sdlc/scripts/tickets.py:2933 still name `messages/AGENTS.md`; in a declared repo that path is the forwarder, so both resolve (tickets.py belongs to T-0930).
- note: plugins/sdlc/scripts/supervisor.py:384 a legacy `.sdlc/supervisor/` pair in a repo that becomes declared is kept and no longer refreshed, with no forwarder (the design names a forwarder for the mailbox only), so the old `AGENTS.md` goes stale beside `CONTEXT.md`.
- note: .sdlc/runtime/tasks/0926-icm-t10-move-the-mailbox-protocol-and-the-superv/0926-solo-L3.dispatch.json:1 the artifacts dir held no builder or solo result file, so this verdict rests on the diff against base 249242a1 and the runs above; `redck.py deviations` printed nothing.

## T-0921: ICM T5: onboard.py migrate-context (copy, verify, remove) (2026-12-02)

- decide: plugins/sdlc/scripts/onboard.py:1962 with a hand-edited root block, `migrate-context --apply` exits 0, declares the layout and removes `docs/AGENTS.md`, but leaves the v1 root block (stderr `edited AGENTS.md: the managed block was edited by hand; left unchanged`). `check` then exits 1 with `edited AGENTS.md` and `broken-link AGENTS.md: docs/AGENTS.md`. It already exited 1 (`edited AGENTS.md`) before the run. Decide whether apply should refuse up front or exit 1 here.
- decide: plugins/sdlc/scripts/onboard.py:1825 a `CLAUDE.md` that is a symbolic link to `AGENTS.md` is left dangling after the move, with no line in the plan or on stderr, and `check` stops reporting it (observed: apply rc 0, link target gone, check rc 0).
- fix-now: plugins/sdlc/scripts/onboard.py:3389 the gate asserts the kept text of `docs/guides/CLAUDE.md` but not the stderr line `kept docs/guides/CLAUDE.md: it holds other text; removed only its @AGENTS.md import` (design step 4, Remove: "and is reported"); the CLI run printed it, so one assertion closes this.
- note: plugins/sdlc/scripts/onboard.py:1687 `_verify` accepts a link to another folder's `CONTEXT.md` in place of any old link into that folder, which is looser than the design's "every link target in the old file is linked in the new one". Hand-written links stay covered by the hash check, so only old block links take this path.
- note: plugins/sdlc/scripts/onboard.py:1213 a v1 repo whose `docs/layout.md` was deleted still gets the hint, but the named command exits 1 with `docs/layout.md is missing; run onboard.py setup --init first` (check already exits 1 there).
- note: plugins/sdlc/scripts/onboard.py:1895 the dry run prints the carried text as a byte count and a hash, not the text; design step 3 says "the hand-written bytes to carry".
- decide: plugins/sdlc/scripts/onboard.py:1518 `DUAL_READ_AFTER = '1.2.0'` is hard-coded; confirm the minimum-version wording at release (the builder's open item).
- decide: plugins/sdlc/scripts/onboard.py:1953 on this repo the dry run lists 14 Markdown referrers that `--rewrite-refs` would rewrite; the builder reports they include CHANGELOG.md release entries and spec prose that describes v1 paths. T8 should review that diff.

## T-0923: ICM T7: Standing authorization and onboard skill text (2026-12-02)

- note: plugins/sdlc/skills/onboard/SKILL.md:27 adds a bullet that describes `--init` writing the v2 folder-contract set. This is in T7's file scope (the design row cites the SKILL.md description and rule), but it describes T4-era writer behavior. Confirm that behavior has landed before this release ships.
- note: when the build is committed, `check.sh --changed` with no base checks nothing. To make that criterion meaningful, name the base sha in it.

## T-0930: Declared repos: carry .sdlc router hand text, fix stale router mentions (2026-12-02)

- note: the handoff-format `roadmap.md` and `notes.md` lines lost "never hand-edited" and "never a ticket" to make room under the 18000-character cap (plugins/sdlc/skills/handoff-format/SKILL.md:40-41); an accepted trade the ticket allowed.

## T-0931: migrate-context: edited root block, symlinked CLAUDE.md, kept-stub report (2026-12-02)

- note: the case 3 gate asserts the exact `kept docs/guides/CLAUDE.md: ...` stderr line, as the handoff's Expected asks.
- note: the `legacy-bytes` and undeclared-repo gates still pass in the selftest, so undeclared repos keep their 1.0.21 bytes.

## T-0932: onboard.py reads the folder-contracts declaration through roots.py (2026-12-02)

- note: plugins/sdlc/scripts/onboard.py:391 `declared(layout)` still tests `CONTRACT in layout.contracts`; the declaration comes from roots via `_parse_layout_text`, so it is one reader, but the criterion wording "onboard.declared calls it" holds only indirectly.

## T-0933: migrate-context minimum names the writer release, not 1.2.0 (2026-12-02)

- note: plugins/sdlc/scripts/onboard.py:1522 MIN_VERSION_LINE still says "whose readers accept CONTEXT.md", which undersells the router and mailbox reason now in the comment.

## T-0934: brand-design: a stamp records the corpus stage it was taken at (2026-12-03)

- fix-now: `.claude/agents/brand-liaison.md`, `.claude/scripts/`, `.claude/skills/`, `.mcp.json` (lane root): stray untracked project-stamp output from a builder run; delete them before the lane is committed or landed so they do not ship.
- note: `bash plugins/sdlc/scripts/check.sh --changed` selects no jobs for plugins/brand-design paths, so criterion 3's check.sh clause cannot go red here; the selftest and packaging check carry the real coverage.

## T-0937: brand-design: a corpus records its layout and kit version (2026-12-03)

- note: `plugins/brand-design/skills/brand-corpus/references/corpus-architecture.md:196` adds a `00-meta` layer name next to the existing `00-sources` layer, but the "The layers, in full" section still lists only `00-sources`. The maintainer decision named `00-meta`, so this is not a defect.
- note: `redck.py deviations` printed no process deviations; the criteria carry no `(red)` marker.

## T-0935: brand-design: name the layers that never leave the maintainer face (2026-12-03)

- note: `check.sh --changed` selected no jobs, so exit 0 there is vacuous for this diff; the real evidence is the selftest and packaging check.

## T-0939: brand-design: the corpus MCP never serves the private layers (2026-12-03)

- note: brand_corpus_mcp.py `_is_private` now lowercases the name, so brand_stamp.py also skips `.NAME-MAP.md` style names (stricter than before, consistent with the intent).

## T-0938: lanes.py finish: refuse to land files outside the ticket's scope at the repo root (2026-12-03)

- decide: plugins/sdlc/scripts/lanes.py:1504-1512: the `--no-ticket` (ticketless) finish path returns before the new guard, so a live lane can still land stray host-loaded root files; the ticket scope (handoff scope lines) does not cover it.
- decide: plugins/sdlc/scripts/lanes.py:1370: a path counts as named when the handoff mentions it anywhere, including a Repro or Context line, so a handoff that merely quotes `.mcp.json` as an example would permit it; matches the stated "unless the handoff lists it" rule.

## T-0936: brand-design: an upgrade command for a corpus on an older layout (2026-12-03)

- decide: plugins/brand-design/scripts/corpus_upgrade.py:436 the real run needs `--apply`, and a run with no flag is a dry run, as in `corpus_migrate.py`. The handoff names only `--dry-run`; the builder flagged this, and the maintainer may want the real run as the default.
- decide: plugins/brand-design/scripts/corpus_upgrade.py:228 an `os.remove` failure in the removal phase is not caught. The run ends in a traceback with some originals removed and the manifest still on the old layout, and a re-run refuses (`the upgrade would write 09-review/audit-q2.md, which already exists or is planned twice`), so recovery is by hand. No bytes are lost, and no shipped step moves files yet.
- note: plugins/brand-design/scripts/corpus_upgrade.py:223 the cleanup after a failed verify also removes an empty target directory that existed before the run (`09-review/` in the probe), so the corpus is not exactly as it was in that case.
- note: plugins/brand-design/scripts/corpus_upgrade.py:377 the selftest cannot tell "manifest last" from "manifest written between verify and removal": that mutation stays green. The built order was confirmed by the trace only.
- note: plugins/brand-design/scripts/corpus_upgrade.py:110 for a folder corpus with no manifest, `corpus_migrate.detect` counts `08-evaluation/.name-map.md` as a layer asset when it works out the convention, and stats it (name and stat, never opened), which is slightly short of the docstring's "never listed".
- note: plugins/sdlc/scripts/check.sh:14 `--changed` selects no job for brand-design paths, so that gate cannot go red for this diff.

## T-0940: corpus_upgrade.py: a failed removal stops cleanly and a rerun resumes (2026-12-03)

- note: plugins/brand-design/scripts/corpus_upgrade.py:154 the resume rule now accepts a destination that is byte-identical to its source, which relaxes the T-0936 "planned path exists" refusal for that case.

## T-0924: ICM T8: Migrate this repo's docs/ (2026-12-03)

- decide: docs/goals/CONTEXT.md:10 the v2 Contents block repeats the hand list at lines 7 to 9, and docs/kpi/CONTEXT.md:12 does the same; in docs/other/CONTEXT.md:12 it repeats the legacy `sdlc-lite:managed` block at lines 5 to 11. Replan 1 left these out. Trim them?
- decide: docs/work/CONTEXT.md:1 a legacy `sdlc-lite:managed` block (lines 1 to 7) still stands above the generated one, with stale stage counts (`done 777` at line 6, `done 902` at line 13). It is the same kind of block replan 1 removed from `.sdlc/by-hand.md`. Remove it?
- note: docs/specs/doc-standards/CONTEXT.md:6 the hand line for `plugins.md` now sits above the block, after an extra blank line at 5, and the v2 block lists `plugins.md` too, so the hand line repeats it.
- note: docs/work/0924-icm-t8-migrate-this-repo-s-docs/handoff.md:44 in the Claude Code shell `grep` is a function that runs ugrep 7.8.4, and `grep -v -E ... >/dev/null` returned 1 on input with selected lines, so the negated span with grep's stdout discarded exited 0 on a tree that printed `missing`. As written, and under `command grep`, the span exits 1 there. Run it as written.
- note: docs/work/0924-icm-t8-migrate-this-repo-s-docs/handoff.md:1 `tickets.py check` warns that T-0924 is open while commit 492639fd on origin/main starts with `T-0924:` and suggests closing it as delivered. That commit is `T-0924: record the post-T-0931 dry run`, a handoff edit, not this build.
- decide: .sdlc/CONTEXT.md:74 the hand line names `plugins/sdlc-lite/scripts/run.sh` and `plugins/sdlc-lite/adapters/codex/models.json`, and no `plugins/sdlc-lite` folder exists (the plugin is `plugins/sdlc`). The path predates this build, which changed only the evals link on that line. Fix the path?

## T-0943: docs: drop hand lists the generated Contents now repeat (2026-12-04)

- note: docs/other/CONTEXT.md:5 the removed block was a legacy `sdlc-lite:managed` v1 block, not hand text; removing it is in the spirit of the Goal and the v2 managed block is untouched.

## T-0946: Rename the marketplace and repo to nonoun-work (2026-12-04)

- note: this build has no builder report (solo lane), so I took no claims from one and checked the diff and criteria directly.
- note: the diff has one added line containing an em dash (the mermaid paragraph in a README or doc, old and new line identical apart from the rename). It is a pre-existing em dash, so the rename did not introduce it.

## T-0948: brand-corpus MCP finds the corpus from the project (#107) (2026-12-06)

- note: No builder-*.md report exists in the artifacts dir, so the handoff's request to state what Claude Code passes to a plugin MCP server was not met in a report. I observed it: three running brand-corpus MCP processes from other sessions (`ps eww`, `lsof -d cwd`) each have cwd and `CLAUDE_PROJECT_DIR` equal to their project directory, and `BRAND_CORPUS_DIR=` empty when `corpus_dir` is unset. This supports the claims in mcp-wiring.md:21 and the selftest assumptions.
- note: Stamped `--linked` plugins ship this same server (copied verbatim) with `BRAND_CORPUS_DIR=${user_config.corpus_dir}`, so when unset they now also discover from the project. That follows from the server copy, not from a brand_stamp.py change, and is consistent with the non-goal.
- note: plugins/brand-design/README.md:34 still says "~160-line" for a script now about 460 lines (stale before this change too).

## T-0951: explore-variants Compare redraw, Close icon, Notes field (#110) (2026-12-06)

- note: `plugins/design/skills/explore-variants/scripts/check.mjs` new checks fail on the base module as "holds" BAD (the harness reports a failing run as BAD), which is the expected red; I did not print the individual page error text per check.

## T-0950: brand_stamp includes project-authored skills and agents (#109) (2026-12-06)

- note: the Do asks that the skill form "say in the output report" that agents are not part of a skill bundle. The build writes that note to stderr (brand_stamp.py `emit_skill`), which the selftest asserts. This matches how the stamp already reports skipped private files.

## T-0952: explore-variants: Compare re-reads a copied button group's pressed state after the page's click settles (2026-12-10)

- note: plugins/design/skills/explore-variants/assets/feedback.js:280 the extended comment line runs well past the surrounding line width.

## T-0955: Repo and plugins say how to file an Issue or open a PR (2026-12-10)

- note: plugins/brand-design/README.md: claude plugin validate advises adding a marketplace install line (pre-existing, advisory only).

## T-0959: Link checks cover live docs only and block; .sdlc leftovers cleared (2026-12-10)

- note: `.sdlc/.codex-scout-luna` in the main checkout was kept although the ticket lists `codex-*`; it is unreferenced in plugins/ and scripts/ and is dot-prefixed, so the maintainer may want it removed too (`.onboard-digest-gate` is likewise unreferenced and kept).
- note: item 3 (refresh_profile check) was not added; the builder reported no context-plugin job exists in check.sh and named the placement beside the `docs-repo` job at plugins/sdlc/scripts/check.sh:117. The ticket allows that outcome and no criterion covers it.

## T-0957: Split docs/work/NOTES.md: rulings to DECISIONS.md, triage verifier notes (2026-12-10)

- note: docs/work/NOTES.md keeps 20 behaviour items it did not re-check, with stale `plugins/sdlc-lite/` paths and drifted line numbers (T-0675:7, T-0714:23, T-0715:27 and others); the header line says so. The report names them by ticket id, not file:line, so the "each kept item with file:line" half of criterion 2 is met through NOTES.md itself.
- note: docs/work/DECISIONS.md raises docs_check warning B-2a (loose file outside the record types), as the report states; D-10 on NOTES.md `guides/README.md` is a warning, not an error.
- note: the live item 4 and 17-20 line numbers were not spot-checked.

## T-0956: Work routers drop the stale sdlc-lite managed block and keep one home (2026-12-10)

- note: `.sdlc/CONTEXT.md` and `.sdlc/AGENTS.md` hand text `## Other records` still names `plugins/sdlc-lite/...` paths (builder reported it, out of scope per ticket); candidate new ticket.
- note: criterion 1's `grep -c` span exits 1 on a correct tree; a future criterion could use `! grep -q`.
- note: intent item 3 holds: `router_files` still writes `.sdlc/AGENTS.md` (forward) and `.sdlc/CLAUDE.md` (claude), so both stay.

## T-0962: Root README stops calling the brand-corpus MCP Claude Code only (2026-12-10)

- note: README.md:11 says "Codex needs `BRAND_CORPUS_DIR`" where the handoff said `corpus_dir`; `BRAND_CORPUS_DIR` is the correct Codex-side name per plugins/brand-design/AGENTS.md:41.

## T-0964: Every run_guard and red_first caller passes a tmp dir (2026-12-10)

- note: redck.py deviations printed no process deviation lines; no (red) criteria in this handoff.

## T-0969: explore-variants: a base-size stress drives the system root, and text size is measured (2026-12-10)

- note: `plugins/design/AGENTS.md` "differs from source" should gain that `references/ui.md` has a size-stress section from issue #114 (drive the base size through the root or the system's token, measure text size with the box, turn off a fluid scale). The conductor records this after the wave lands.
- note: criterion #3's check cannot go red from this change, since only a reference doc changed and no check case covers it. That matches the handoff's "item 4 not applied" branch.

## T-0967: explore-variants: the template page is wide enough for specimens (2026-12-10)

- note: no SKILL.md or reference line states 780px (grep for 780 under explore-variants finds only the check control), so Do item 4 needed no edit.

## T-0968: explore-variants: every variant reads the shared stress controls (2026-12-10)

- note: the new `--page` mode skips text inputs and a number input without min and max, and has been run only on the fixture, as the builder reported (check.mjs `unstepped` branch).
- note: the conductor should add to plugins/design/AGENTS.md's differs-from-source line: the shared-controls rule and check of issue #113 (`data-fb-ignores`, `check.mjs --page`, T-0968).

## T-0963: fanout.py handoff pathspec matches only direct task folders (2026-12-10)

- note: the solo report says the build is uncommitted, but git status is clean and the diff sits in a commit on the lane; neither affects the verdict.
