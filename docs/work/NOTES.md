# Notes

`tickets.py close` appends follow-ups that did not become tickets.
Standing maintainer rulings are in [DECISIONS.md](DECISIONS.md). Triaged against main on 2026-12-10 (T-0957): it keeps the items confirmed live, plus behaviour claims not yet re-checked, kept verbatim (their `plugins/sdlc-lite/` paths are now `plugins/sdlc/`, line numbers drifted).

## T-0675: close drops follow-ups whose leading file path matches a filed ticket's slug (2026-10-20)

- decide: plugins/sdlc-lite/scripts/tickets.py:3777 the path-skip regex also strips a leading word like `Node.js`, and the shorter key (e.g. `src/x.py: fix bug` -> `fix-bug`) can now match an unrelated ticket folder slugged `fix-bug`; narrow, but a new false-duplicate path. -> T-0977

## T-0680: lanes.py open --into an integration branch writes the claim and lane record there, not on main (2026-10-20)

- note: the builder's Open item stands. `lanes.py close` removes `branch:` lines only from the main checkout's root, so a record written in an integration tree is not removed by close (possible follow-up ticket).

## T-0692: lane_setup config commands run by lanes.py open (2026-10-20)

- note: docs/specs/sdlc/lane-lifecycle.md:220 says a failed setup records `setup: failed rc=<n>`; plugins/sdlc/scripts/lanes.py:328 records `setup: failed rc=<n> (<cmd>)`.

## T-0697: gate_lock admits by load from a CPU-count default when policy sets no max_load (2026-10-21)

- fix-now: docs/specs/sdlc/gate-lock-admission.md:208 still says "the cap is off unless the operator sets it"; an absent max_load is the CPU-count default (plugins/sdlc/scripts/gate_lock.py:357).

## T-0714: Review-fix resume refreshes the recorded end tree and keeps the report header (2026-10-22)

- decide: plugins/sdlc-lite/scripts/dispatch.py:1868: decide: `record --update` accepts any completed attempt of any role, not only a resumed builder or ui-designer, and checks only report format; a hand-edited verifier fail rewritten to pass would be accepted and get a fresh `result_sha256` in the attempt (runs.jsonl keeps the original sha, and nothing compares the sha to the file today, so this adds no new capability over editing the file). Consider restricting `--update` to builder and solo, or leaving the old sha in the attempt. -> T-0972

## T-0715: Plan review lines in a tracked handoff use repo-relative paths (2026-10-22)

- note: plugins/sdlc-lite/scripts/steps.py:3279 an `invalid result: <path>` line from print_action is not passed through repo_relative; only the reason and read: lines are.

## T-0719: dispatch.py record --no-result closes a stalled solo as failed (2026-10-22)

- decide: plugins/sdlc-lite/scripts/dispatch.py:972 (conductor check): the closed solo attempt does not show `failed` in `dispatch.py status`. `status` lists only `*.attempt.json` files, and a solo dispatch has none (T-0350). So the live probe printed `no attempts in <dir>` before and after, on both the base and built trees. The solo's runs.jsonl row also still reads `exit_code: 0` and `cost_usd: null` after the `--no-result` close. The only record of "failed" is exit 1 plus the stdout and stderr text. The ticket's criteria do not require a durable failed state, so this is a follow-up, not a fail. -> T-0978

## T-0720: fanout.py land finds a verifier result recorded by prepare --tree (2026-10-22)

- decide: plugins/sdlc-lite/scripts/fanout.py:2550: decide: the new main-checkout fallback in branch_verdict is bound to the ticket slug but not to the current build (no sha or timestamp check). A pass left in main's records dir by an earlier attempt (for example a land that carried a pass into main and then failed its gate) is accepted when a fresh lane for the same ticket holds no verifier and none is committed on the branch. A newer lane-copy or branch result outranks it, a different ticket cannot collide, and the other fallbacks have the same property inside one lane, so it matches the criteria but is the stale-result window the conductor asked about. -> T-0974

## T-0723: land drops a lane's stale open folder of a ticket closed on integration (2026-10-22)


## T-0726: steps.py split sets SDLC_TMP_WORKTREES for guard and red spans (2026-10-22)

- note: plugins/sdlc/scripts/steps.py:4108, :4620, :4712, :4873, :5131, plugins/sdlc/scripts/redck.py:209, plugins/sdlc/scripts/specgate.py:163 and plugins/sdlc/scripts/traces/rerun.py:115 still call `run_guard`/`red_first` without `tmp`, so those spans run without a fresh SDLC_TMP_WORKTREES.

## T-0758: The land command prep prints names the branch the host actually made (2026-10-24)

- note: plugins/sdlc/scripts/fanout.py:2669 `branch_repo` prints `landing the host branch <b>` for `roll` too (roll_preflight calls it at :3052), where the action is a roll onto main.

## T-0760: dispatch.py advance does not route a blocked solo as done (2026-10-24)

- note: plugins/sdlc-lite/scripts/dispatch.py:2304 the match is case-insensitive and needs no colon, so a first line such as `Blocked on nothing; unblocked` also reads as blocked (probe returned that line); the contract shape is `blocked: <question>`, so anchoring on `blocked:` or the `solo blocked` pointer would be tighter.

## T-0764: prep and record print no sweep lines for other repos (2026-10-24)


## T-0765: steps.py amend and swap can retag a red-at-base criterion to guard (2026-10-24)

- decide: plugins/sdlc-lite/scripts/steps.py:1106 (base_sha) with :4512 (red_green_at_base): decide: the base the proof runs at is still builder-writable. Observed: a step handoff `base:` line naming an older ancestor (or a rewritten `base-sha` file) is accepted by base_sha when it is an ancestor of HEAD, and no hook protects either file (warn-handoff-edit.sh only warns; block-role-write.sh exempts the builder). In a scratch repo where `flag.txt` exists at ancestor A, is deleted at the real base B and restored by the build, `test -f flag.txt` is red at B (an honest run refuses: "not green at base ... (exit 1)"), but with `base: A` added to the step handoff `steps.py amend` retagged it to `(guard)` and exited 0. What stops it: only that the retagged span must also be green now (a forged base with a span red now is refused as "(guard) red now"), so the forgery needs a span that is red at the real base, green at an older commit and green after the build, and the `base:` line already governs every span's SDLC_BASE_SHA at the same trust level. A cheap hardening, if wanted: take the retag base only from the dispatch-recorded base-sha, or require the named base to equal it. -> T-0973

## T-0768: fanout.py land names the gate log and failing line on red (2026-10-24)

- fix-now: plugins/sdlc/scripts/fanout.py:1986 and :2008 `glog.read_text(...)` read the whole gate log into memory before scanning it; a bounded tail read would find the same last failing line.

## T-0770: settle --forward exits 0 after advancing main with lanes still open (2026-10-24)

- note: plugins/sdlc/skills/run-plan/references/run-rules.md:37 says settle always removes the integration worktree and deletes the branch; with lanes still open it exits 0 and keeps the integration tree (T-0770).

## T-0780: Give the fanout skill room under its size limit (2026-10-24)

- note: plugins/sdlc/skills/fanout/references/lane-lifecycle.md:9 says an integration tree with uncommitted tracked changes is refused as `integration dirty`, without the T-0772 exception for generated bookkeeping files.

## T-0786: The solo dispatch record lives in the tree that owns the solo's records (2026-10-25)

- note: plugins/sdlc/scripts/dispatch.py:1775 `prune_solo_name` picks the newest solo `*.dispatch.json` by `st_mtime`, against plugins/sdlc/AGENTS.md:26 (order.py owns newest-result ordering, never mtime).

## T-0787: steps.py lane writes skips.md in the tree that owns the ticket (2026-10-25)

- decide: plugins/sdlc-lite/scripts/steps.py:1110-1120: decide: readers do not find skips.md lines written in the old location. `skips_path` returns the lane twin whenever its folder exists, not when the file exists. A probe (main checkout plus a lane listing T-0004, main's `skips.md` holding `- lane: full ...`, `step cap approved: plan.md: me: why`, `lane override: solo`, uncommitted, none in the lane) printed `step_cap_approved ... False`, and `steps.py lane` ignored the old override and wrote only to the lane's `skips.md`. This affects only in-flight tickets whose old lines are uncommitted in main (committed ones are in the lane's copy too); the effect is a re-decided lane or a re-asked approval, not data loss. A fallback to the main file when the lane twin lacks it, for reads, would close it. -> T-0975

## T-0796: interrupted and stale-running attempts go unnoticed until a person looks (2026-10-28)

- decide: plugins/sdlc-lite/scripts/dispatch.py:1099 and :1167: `wait` and the agent-name state lookup still use `attempt_state`, so a closed-ticket running attempt reads running there. note: outside the ticket's stated scope (`status`, `recover`, over-budget lines). -> T-0979

## T-0797: tickets.py close deletes skips.md and other ticket-folder files (#83) (2026-10-28)

- fix-now: plugins/sdlc/scripts/tickets.py:3779 the close docstring says "move_skips moves a task-folder skips.md into the records dir" without the untracked-only qualifier that move_skips has (tickets.py:2360).
- note: docs/specs/sdlc/design.md:5 "plus `skips.md` until a fanout close moves it" is true only for an untracked skips.md.

## T-0853: Import six ui-* skills into design (2026-11-15)

- decide: plugins/design/skills/ui-interaction-dev/SKILL.md and ui-showcase-bento/SKILL.md: note: say `node --test scripts/`, which exits 1 on Node 24; plain `node --test` is green; imported text left as authored, the builder named the working form in AGENTS.md. -> T-0982

## T-0857: New repos keep tickets in docs/tickets (2026-11-19)

- decide: plugins/sdlc/scripts/onboard.py (`ticket_root_change`): a repo that already has docs/layout.md with the default `work/` home but no `.sdlc/config` gets `work_root: docs/tickets`; observed in scratch repo r2, `docs_check.py` then reports `D-1 docs/tickets/` and `D-12 docs/tickets/ROADMAP.md` errors after the first ticket. The builder flagged this as an untested edge; no criterion covers it. -> T-0980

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


## T-0921: ICM T5: onboard.py migrate-context (copy, verify, remove) (2026-12-02)


## T-0924: ICM T8: Migrate this repo's docs/ (2026-12-03)


## T-0925: ICM T9: Rename the .sdlc router to .sdlc/CONTEXT.md with a forwarding AGENTS.md (2026-12-02)

- note: plugins/sdlc/scripts/tickets.py:3269 declaring folder contracts makes `tickets.py check` exit 1 (`CONTEXT.md: router block missing`, `AGENTS.md: forwarder block stale`, `by-hand.md: router block stale`) until one `tickets.py roadmap` or another writer command runs; observed in all four declared fixtures. T8's `tickets.py check` clean needs that run after the migration writes the layout line.

## T-0926: ICM T10: Move the mailbox protocol and the supervisor pair to CONTEXT.md with a forwarder (2026-12-02)

- decide: plugins/sdlc/scripts/messages.py:621 a reader one release back refuses a `CONTEXT.md`-stamped message, and its `list` then fails for the whole mailbox (observed: pre-build `messages.py list` on the declared mailbox printed `protocol is not .sdlc/messages/AGENTS.md`). The design's skew rule (docs/specs/repo-onboarding/icm-layout.md:173) asks only for the dual-read release (T1 to T3), which does not read the new value, so a shared mailbox needs every host on this release before the repo is declared. -> T-0976
- note: plugins/sdlc/skills/agent/SKILL.md:31 and plugins/sdlc/scripts/tickets.py:2933 still name `messages/AGENTS.md`; in a declared repo that path is the forwarder, so both resolve (tickets.py belongs to T-0930).
- note: plugins/sdlc/scripts/supervisor.py:384 a legacy `.sdlc/supervisor/` pair in a repo that becomes declared is kept and no longer refreshed, with no forwarder (the design names a forwarder for the mailbox only), so the old `AGENTS.md` goes stale beside `CONTEXT.md`.
- note: .sdlc/runtime/tasks/0926-icm-t10-move-the-mailbox-protocol-and-the-superv/0926-solo-L3.dispatch.json:1 the artifacts dir held no builder or solo result file, so this verdict rests on the diff against base 249242a1 and the runs above; `redck.py deviations` printed nothing.

## T-0921: ICM T5: onboard.py migrate-context (copy, verify, remove) (2026-12-02)

- fix-now: plugins/sdlc/scripts/onboard.py:3389 the gate asserts the kept text of `docs/guides/CLAUDE.md` but not the stderr line `kept docs/guides/CLAUDE.md: it holds other text; removed only its @AGENTS.md import` (design step 4, Remove: "and is reported"); the CLI run printed it, so one assertion closes this.
- note: plugins/sdlc/scripts/onboard.py:1687 `_verify` accepts a link to another folder's `CONTEXT.md` in place of any old link into that folder, which is looser than the design's "every link target in the old file is linked in the new one". Hand-written links stay covered by the hash check, so only old block links take this path.
- note: plugins/sdlc/scripts/onboard.py:1213 a v1 repo whose `docs/layout.md` was deleted still gets the hint, but the named command exits 1 with `docs/layout.md is missing; run onboard.py setup --init first` (check already exits 1 there).
- note: plugins/sdlc/scripts/onboard.py:1895 the dry run prints the carried text as a byte count and a hash, not the text; design step 3 says "the hand-written bytes to carry".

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

- decide: plugins/sdlc/scripts/lanes.py:1370: a path counts as named when the handoff mentions it anywhere, including a Repro or Context line, so a handoff that merely quotes `.mcp.json` as an example would permit it; matches the stated "unless the handoff lists it" rule. -> T-0983

## T-0936: brand-design: an upgrade command for a corpus on an older layout (2026-12-03)

- note: plugins/brand-design/scripts/corpus_upgrade.py:223 the cleanup after a failed verify also removes an empty target directory that existed before the run (`09-review/` in the probe), so the corpus is not exactly as it was in that case.
- note: plugins/brand-design/scripts/corpus_upgrade.py:377 the selftest cannot tell "manifest last" from "manifest written between verify and removal": that mutation stays green. The built order was confirmed by the trace only.
- note: plugins/brand-design/scripts/corpus_upgrade.py:110 for a folder corpus with no manifest, `corpus_migrate.detect` counts `08-evaluation/.name-map.md` as a layer asset when it works out the convention, and stats it (name and stat, never opened), which is slightly short of the docstring's "never listed".
- note: plugins/sdlc/scripts/check.sh:14 `--changed` selects no job for brand-design paths, so that gate cannot go red for this diff.

## T-0940: corpus_upgrade.py: a failed removal stops cleanly and a rerun resumes (2026-12-03)

- note: plugins/brand-design/scripts/corpus_upgrade.py:154 the resume rule now accepts a destination that is byte-identical to its source, which relaxes the T-0936 "planned path exists" refusal for that case.

## T-0924: ICM T8: Migrate this repo's docs/ (2026-12-03)

- note: docs/specs/doc-standards/CONTEXT.md:6 the hand line for `plugins.md` now sits above the block, after an extra blank line at 5, and the v2 block lists `plugins.md` too, so the hand line repeats it.
- note: docs/work/0924-icm-t8-migrate-this-repo-s-docs/handoff.md:44 in the Claude Code shell `grep` is a function that runs ugrep 7.8.4, and `grep -v -E ... >/dev/null` returned 1 on input with selected lines, so the negated span with grep's stdout discarded exited 0 on a tree that printed `missing`. As written, and under `command grep`, the span exits 1 there. Run it as written.
- note: docs/work/0924-icm-t8-migrate-this-repo-s-docs/handoff.md:1 `tickets.py check` warns that T-0924 is open while commit 492639fd on origin/main starts with `T-0924:` and suggests closing it as delivered. That commit is `T-0924: record the post-T-0931 dry run`, a handoff edit, not this build.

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

## T-0970: explore-variants: prototype CSS cannot restyle an as-built specimen (2026-12-10)

- note: `plugins/design/AGENTS.md` "differs from source" should gain the as-built check of issue #115 (`data-fb-system`, `data-fb-built`, helpers scoped to their variant, bundle re-copied with source and time; T-0970). The builder said the same.
- note: redck deviations printed no `process deviation:` lines; no `(red)` criterion exists in this handoff.

## T-0971: design: fill-worksheet, a worksheet page for facts and short copy that returns feedback JSON (2026-12-10)

- note: `.sdlc/runtime/tasks/0971-fill-worksheet-skill/0971-solo-L3.md` says the root README and design `plugin.json` descriptions were left unchanged as a follow-up, but the diff shows they were edited (README.md:9, both plugin.json descriptions). The report is stale; the code is fine.

## T-0966: fanout and dispatch print accurate lines and stream the gate log (2026-12-10)

- note: plugins/sdlc/scripts/fanout.py:3564 cover_at also switched to log_tail, a third read site beyond the two named; same intent, builder reported it.

## T-0982: ui-interaction-dev and ui-showcase-bento SKILL.md give a test command that runs on Node 24 (2026-12-10)

- note: plugins/design/AGENTS.md:10 the ui-geometry row is synced from source but its differs-from-source list does not record the T-0982 `node --test` change to ui-geometry/SKILL.md:123.

## T-0973: steps.py amend and swap take the retag base from the dispatch record, not a builder-writable line (2026-12-10)

- note: plugins/sdlc/scripts/steps.py:4615 When no dispatch record exists (run.sh-only flow), a `base:` line or base-sha file is still trusted. The builder disclosed this, and the selftest covers it as intended behaviour.

## T-0976: messages.py list skips a message it cannot read instead of failing the whole mailbox (2026-12-10)

- note: plugins/sdlc/scripts/messages.py `cmd_list`: only `list` skips; `read`, `ack`, `reply`, `expire`, `findings` and `count` still refuse an invalid file, as the builder stated and the doc paragraph says.

## T-0983: lanes.py finish counts a root path as named only from the handoff scope lines (2026-12-10)

- note: plugins/sdlc/scripts/lanes.py:223 the edited docstring line is longer than the lines around it.

## T-0974: fanout.py land never accepts a verifier pass left from an earlier attempt (2026-12-10)

- note: plugins/sdlc/scripts/fanout.py:2567 branch_born returns None when the lane branch has no reflog, so the stale-pass bound is skipped in that case (the builder reports it as still open).

## T-0972: dispatch.py record --update accepts only a resumed builder or solo (2026-12-10)

- note: plugins/sdlc/scripts/dispatch.py:7 the usage line for record --update now exceeds the column width of its neighbours.

## T-0977: tickets.py close strips only real file paths before matching follow-ups to tickets (2026-12-10)

- note: plugins/sdlc/scripts/tickets.py:4112 a bare filename with no trailing colon (`x.py fix bug`) is no longer stripped as a path; the builder says this is narrower on purpose.

## T-0975: skips.md readers fall back to the main checkout when the lane twin lacks the file (2026-12-10)

- note: plugins/sdlc/scripts/dispatch.py:729 and :1113 readers have no dedicated dispatch selftest case for the fallback; covered only indirectly via steps.skips_read_path.

## T-0979: dispatch.py wait and the agent-name lookup treat a closed ticket attempt as T-0796 status does (2026-12-10)

- note: a first `check.sh --changed` run with only SDLC_BASE_SHA exported and no base argument printed "nothing to check (base HEAD)"; passing the base sha as the argument ran the 15 jobs.

## T-0985: An sdlc skill draws out mission, principles, goals and KPIs and writes them to docs/goals and docs/kpi (2026-12-10)

- note: `plugins/sdlc/skills/charter/SKILL.md:5` `allowed-tools` lists only `Bash(python3:*)` and `Bash(git log:*)`, but Method step 4 and 5 run any read-only measure command, such as `npm` or `gh`. Those will prompt for permission. Acceptable.
- note: Criterion 1 has no live AskUserQuestion run, because a sub-agent cannot make one. The first real use is the only live evidence for the question rounds.

## T-0987: check.sh --changed with no base uses SDLC_BASE_SHA when it is set (2026-12-10)

- note: plugins/sdlc/scripts/check.sh:14 the usage comment line now exceeds the surrounding width; cosmetic only.

## T-0986: ui-colors solves light alpha steps over white, so light a1 to a8 stay translucent (2026-12-10)

- note: plugins/design/skills/ui-colors/scripts/check.mjs:1209 the case runs with `hueSet: 'radix'`; on base the light blue a1 solves to alpha 0.432, not 1 as the issue states for the default set, but the case still goes red on the unfixed code.

## T-0989: fanout.py land bounds a main-checkout verifier pass when the lane branch has no reflog (2026-12-10)

- note: plugins/sdlc/scripts/fanout.py the unsharded `selftest` exceeds 600s, so criterion #1 as written can only be observed through its shards.

## T-0990: onboard setup refreshes the Contents block of docs/goals and docs/kpi when a file is added (2026-12-10)

- note: docs/references/CONTEXT.md managed block also reports "edited by hand" at base and now; not this ticket's scope.

## T-0991: dispatch.py record fills duration_ms when the caller passes none (2026-12-10)

- note: plugins/sdlc/scripts/solo_run.py:405 also derives duration for solo rows from the prepare ts, matching the handoff's solo path; covered by its own selftest case.

## T-0992: issue_sweep.py prints GitHub issues and PRs new or changed since the last sweep (2026-12-11)

- note: redck.py deviations printed no process deviation lines.

## T-0993: daily_report.py posts each new sdlc finding of the last 24 hours as a GitHub issue (2026-12-11)

- note: T-0993-t0993:plugins/sdlc/scripts/daily_report.py:196 dedupe lists open issues with `--search '"<title>" in:title'` and then matches the marker in the returned bodies, rather than searching for the marker text itself. It is functionally the same and tested with the fake gh, but the live GitHub search behavior (the `[daily-report]` bracket handling and the 100-issue limit) is unverified because no real `gh` post was allowed.
- note: the real-repo dry runs gave `no findings`, so no real finding was rendered end to end through `run`; the render path was exercised on a real fingerprint through `build_issue` and on canned findings through the selftest.

## T-0995: derived run duration ends at the role's last transcript line, not at record time (2026-12-11)

- note: plugins/sdlc/scripts/cost_estimate.py:342 the in-file "negative control" recomputes now - began inline rather than calling the old code path, so it cannot go red against a regression; the real red run was done externally.
- note: plugins/sdlc/scripts/dispatch.py:1933 docstring line now exceeds the surrounding wrap width.

## T-0996: Folders get typed ICM files (CONTEXT, INDEX, INSTRUCTIONS, CONTRIBUTING); AGENTS.md and CLAUDE.md stay only at the repo root (2026-12-11)

- note: plugins/sdlc/skills/handoff-format/SKILL.md says "nearest non-root folder contract files" instead of naming INSTRUCTIONS.md and CONTRIBUTING.md (18000-char packaging limit); planner.md and step-handoff-rules.md name both, so the planner entry rule holds.
- fix-now: plugins/sdlc/scripts/onboard.py:3627 the T-0980 "own layout, no config" fixture now seeds and compares `CONTRACT_LAYOUT_TEMPLATE`, where the Do says the work-home gates stay on `LAYOUT_TEMPLATE`. Its assertions are kept, and a typed fixture cannot pass there yet because `tickets.py` still writes the `.sdlc/` forwarders that D-18 reports. Step 3 moves it back to `LAYOUT_TEMPLATE` once `tickets.py` writes the typed `.sdlc/` set.
- decide: plugins/sdlc/skills/onboard/SKILL.md:54 the standing managed-block refresh rule allows a diff that touches only managed blocks in `docs/**/CONTEXT.md`. In a typed repo the generated lists live in `docs/**/INDEX.md` and the routes block sits in the root `AGENTS.md`, which line 55 forbids, so a factory in a typed repo has to ask before every refresh. The maintainer decides whether the rule extends to `INDEX.md` blocks and the routes block. -> T-1009
- decide: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-2/red-checkpoint.jsonl:1 one pre-edit control for six `(red)` criteria, and `redck.py deviations` prints no `process deviation:` line for the five `( r=$PWD ...` criteria, so the missing controls go unreported. The builder traces it to `steps.line_spans` returning no span for that shape (not verified here) and says the step 3 and step 4 handoffs use the same shape. -> T-1007
- decide: plugins/sdlc/scripts/tickets.py:3061 the typed `.sdlc/CONTEXT.md` carries a `Watcher` line naming `supervisor/CONTEXT.md` in backticks, one line more than Do item 1 lists; it answers the handoff's plan-review note, no criterion checks it, and the stage `CONTEXT.md` files and the supervisor entry stay outside the routes block as #2 requires. -> T-1008
- decide: plugins/sdlc/scripts/tickets.py:3016 the `Folder layout` text now rendered into a typed repo's `.sdlc/INSTRUCTIONS.md` still lists `AGENTS.md` and `CLAUDE.md` as the allowed top entries of `.sdlc` and does not list `INSTRUCTIONS.md` (byte for byte per the Do); `tickets.py --root .sdlc check` in the typed fixture printed `ok: 0 tickets, roadmap current` with no warning, so only the prose is stale. -> T-1008
- decide: plugins/sdlc/scripts/tickets.py:2951 `.sdlc/by-hand.md` (line 48 in a fresh typed init) says to follow `docs/CONTEXT.md` "## Adding a document"; `grep -c '^## Adding a document'` on the typed fixture's `docs/CONTEXT.md` returns 0, and 0 on its `docs/CONTRIBUTING.md` too, so the pointer is dead in a typed repo and the section's new home is unconfirmed; setup now writes this file at init, and the Do says `BY_HAND_TEMPLATE` needs no change. -> T-1008
- note: plugins/sdlc/scripts/fanout.py:1766 `generated_files` lists the roadmap, router and mailbox files that `roadmap` regenerates but not the root `AGENTS.md`, which `write_roadmap` can now rewrite in a typed repo (`tickets.py:2783`) when a new typed file appears; in the fresh fixture a `roadmap` after setup left every existing file byte-identical (shasum before and after, only `docs/tickets/ROADMAP.md` new), and the fanout selftests are green.
- note: plugins/sdlc/scripts/onboard.py:1619 `_sdlc_changes` renders the `.sdlc/` files in a scratch repo; equality with what `tickets.py roadmap` writes was observed for a fresh repo only (the shasum run above, then `onboard.py check` exit 0 and a second `setup --init --yes` printing no created or updated line). A repo that already holds `.sdlc/` state was not probed.
- note: plugins/sdlc/scripts/onboard.py:1694 a fresh init now also reports `warning B-2a .sdlc/by-hand.md` and `warning B-3a docs/tickets/CONTEXT.md` from `docs_check.py` (0 errors, 2 warnings in the typed fixture); the builder says they first appeared after the first `tickets.py new` before this step, which I did not check on a base fixture.
- decide: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-3/red-checkpoint.jsonl:1 redck recorded a pre-edit control for 1 of the 6 `(red)` criteria and `redck.py deviations` still printed no `process deviation:` line; the five subshell criteria got no control and no deviation, so the failing-first order for them is proven only by a verifier's own base run. -> T-1007
- decide: plugins/sdlc/scripts/steps.py:827 no red checkpoint was recorded for the four `(red)` criteria of this step and `redck.py deviations` reports nothing for them. The builder reports the cause as `line_spans` (`is_command`, steps.py:799) rejecting a criterion that starts with `(`; that cause is not checked here. -> T-1007
- decide: plugins/sdlc/scripts/onboard.py:2182 `SDLC_ROUTERS` and `SDLC_PAIRS` do not list `.sdlc/work` or `.sdlc/notes`. A v1 `layout: topics` repo that still holds those pairs (tickets.py:3208 wrote them) would keep them after `migrate-context`; that case was not run. A v2 `layout: topics` fixture held no such pair and migrated clean (no pair left; onboard check, docs_check and tickets check rc 0). -> T-1009
- note: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-4/handoff.md:35 in criterion 4, the clause `grep -qF '.sdlc/AGENTS.md' "$d.plan"` was already green at base on the archive copy (the base run went red only at the later `find` clause). Criterion 2 carries that proof.
- note: plugins/sdlc/scripts/onboard.py:2598 a rerun that writes nothing still prints `regenerated the .sdlc/ router files`.
- note: plugins/sdlc/scripts/onboard.py:1838 `TYPED_AFTER` is the literal `1.6.3` (plugin.json is 1.6.3 today), so the minimum line reads "newer than 1.6.3". It holds only while the release that carries T-0996 is the first one above 1.6.3.
## T-0998: issue_sweep, daily_report and other sdlc gh calls use gh api REST so they run in cloud threads (2026-12-11)

- note: no builder-*.md exists in the artifacts dir, so the fixtures list for criterion 1 is recorded here instead.

## T-1000: fleet_config and steps selftests pass on Python 3.13 and when run as root (cloud PR #118) (2026-12-11)

- note: I did not run the selftests as uid 0 or on Python 3.13 here, so the root and 3.13 branches are unobserved. The gating `os.access` branch is skipped on this host. The criteria name only the commands and the diff scope.

## T-0999: Migrate this repository to typed ICM folder files with migrate-context, after the release that carries T-0996 (2026-12-12)

- note: docs/reports/supervisor-live-run is a report evidence folder that migrate-context skips by default; HEAD migrated it by hand or with `--path`, which criterion 2 needs.

## T-1002: lanes.py finish lands a chain ticket whose verifier results are per step (2026-12-12)

- note: plugins/sdlc/scripts/lanes.py:1606 passes `[]` as the skip entries to tickets.gated_verifiers, so a `## Skipped` verifier entry that lets `tickets.py close` pass a step does not let `finish` pass it; finish stays stricter than close for a skipped step verifier.

## T-1001: fanout generated_files includes the root AGENTS.md that roadmap now rewrites (2026-12-12)

- note: redck deviations printed no red-checkpoint line for this artifacts dir.

## T-1003: migrate-context leaves a trailing blank line and skips evidence pairs that D-18 then reports (2026-12-12)

- note: red-checkpoint deviation tool printed nothing for this artifacts dir; failing-first is shown by the selftest defect variants, not a pre-edit run.

## T-0997: Tickets are GitHub issues: tickets.py reads, claims and closes them through gh (2026-12-12)

- fix-now: plugins/sdlc/scripts/check.sh:2 the header comment says `two roots sharing one fake remote, three mutants`; the selftest now drives four roots and four mutants.
- decide: plugins/sdlc/scripts/ticket_issues.py:652 no selftest case runs an unnumbered root or an issue closed by hand on GitHub (the label fallback at plugins/sdlc/scripts/tickets.py:2436-2438). My scratch probe ran both green for `check`, `roadmap`, `claim` and `new`. Not run: a follow-up that duplicates a closed entry in the `known` check of `cmd_close` (tickets.py:4490), and `close` in an unnumbered folderless root. -> T-1005
- note: `redck.py deviations` printed no `process deviation:` lines, and `red-checkpoint.jsonl` exists for the build.
- note: the build tree was committed as 1b03b4996 (tree 54c68c3ba, the same tree hash as the Diff range end), so the checks ran on exactly the built tree.

## T-1004: lanes.py finish honors a step's ## Skipped verifier entry as tickets.py close does (2026-12-13)

- note: redck.py deviations printed no process deviation lines; no (red) criteria in the handoff.

## T-1005: Selftest the issue store on an unnumbered root and an issue closed by hand (2026-12-13)

- note: tickets.py:3964 `strip_prefix` fix is a behavior change in a shipped script, not only a selftest; the handoff names only selftest cases, so the maintainer may want it called out in the changelog.
- note: no builder report exists in the artifacts dir; claims were checked from the diff and the runs above. No red-checkpoint deviation was printed by redck.py (no `(red)` criteria).

## T-1010: dev-tools ships the claude-code-projects skill (2026-12-13)

- note: red-checkpoint deviations: `redck.py deviations` printed no process deviation lines; the handoff has no (red) criteria.

## T-1009: Onboard in typed repos: migrate v1 topics pairs, extend the refresh rule (2026-12-13)

- note: the red-checkpoint deviation check (redck.py deviations) printed no deviation lines.

## T-1007: A (red) criterion that starts with ( gets its red checkpoint or a deviation (2026-12-13)

- note: `redck.py deviations` on the artifacts dir printed no `process deviation:` line; that dir has no handoff criteria of its own, so the red-checkpoint deviation check does not apply to this build.

## T-1012: Root AGENTS.md passes onboard check: managed block and 60-line target (2026-12-13)

- note: No builder-*.md report exists in the artifacts dir, so the "report lists each move" part of criterion #4 had no builder artifact to check; the move list above is the verifier's.
- note: redck.py deviations printed no `process deviation:` lines; the handoff has no `(red)` criterion.
- note: docs/references/councils.md now says it and the maintainer guide are "the only places the two meet", consistent with the section that moved.

## T-1014: dev-tools ships the app-as-cli skill (2026-12-14)

- note: `plugins/dev-tools/skills/app-as-cli/SKILL.md:110` pointer sentence and `plugins/dev-tools/AGENTS.md` Source row are the only record of the group D move; close the ticket Outcome with that line so criterion 1's "report names it" holds on record.

## T-1013: Issue store refuses clearly in a cloud thread; docs stop claiming cloud writes (2026-12-14)

- note: `plugins/sdlc/scripts/ticket_issues.py:11` and `:296` run past the 120-column wrap the neighbouring lines keep; check.sh does not flag it.
- note: the daily_report fake gh still lets the REST post through; the comment at `plugins/sdlc/scripts/daily_report.py:312` and the sdlc-internals paragraph say so. This is deliberate, since the dedupe and redaction cases need the post.

## T-1015: lanes.py open moves an untracked main skips.md into the lane (2026-12-14)

- note: plugins/sdlc/scripts/lanes.py case_open_skips opens with `--ticket T-0001 --kind solo` on a fixture ticket already claimed, not `open --claim` as criterion #1 words it; the move path is the same either way.

## T-1016: ui-geometry section 13 names text-box trim and a rendered check for label centring (2026-12-14)

- note: plugins/sdlc/scripts/check.sh reported "nothing to check" for this build, so criterion #4's second command passes without checking anything on a docs-only diff in plugins/design.

## T-1022: ui-materials forced colours keep marks drawn as background, gradient, mask or clip-path (2026-12-14)

- note: plugins/design/skills/ui-materials/scripts/check.mjs matches an answering forced-colors rule by exact selector string only, so a forced-colors rule written with a different selector form (for example a compound or descendant selector) is not credited; no criterion names this.

## T-1023: ui-materials a part with a border width paints its bevel on that border (2026-12-14)

- note: check.sh --changed prints "nothing to check" for this diff, so criterion #4's second half is satisfied but exercises no checker; the real evidence is the ui-materials check.mjs run.

## T-1024: ui-materials nested presets use @scope before the toggle chain (2026-12-14)

- note: criteria #1 and #2 are doc-content criteria checked by reading the diff; no command can go red for them beyond absence, which the base (no 'Nesting presets' text) shows.

## T-1017: ui-geometry nested corners floor at half the container radius (2026-12-14)

- decide: plugins/design/skills/ui-geometry/SKILL.md:91 the "Mixed corners stay at or under h/2" line was reworded (dropped "Measure the rendered shape"), which no criterion names; confirm the trim was intended (likely a size limit). -> T-1079 (decided: the trim was for the SKILL.md size budget; the line now at plugins/design/skills/ui-geometry/SKILL.md:65 keeps the rule and its pointer to references/equations.md section 5)
- decide: plugins/design/AGENTS.md ui-geometry row records the T-1017 divergence for the next sync, as the ticket Context asks. -> T-1079 (decided: done, plugins/design/AGENTS.md:10 records the T-1017 divergence)

## T-1027: ui-colors family files carry the on-solid label colour (2026-12-14)

- note: the handoff names USAGE on-solid pairing; USAGE.md is generated by families.mjs, so the edit lives at families.mjs (PAIRINGS and the solid-label line), not in a static file.

## T-1018: ui-geometry focus ring width has a 2px floor (2026-12-14)

- note: the `references/lines.md` rows for ring width, outer radius, centre radius, clearance and inset radius now read "not a line here" in the standard column, because the floor makes them non-linear. This follows from the change and the docs checks pass.

## T-1019: ui-geometry --emit css --scope writes a registered scope length (2026-12-14)

- note: plugins/design/skills/ui-geometry/SKILL.md (archetype row) lost "(the nearest archetype, its family, and the page's position on the measured dimensions)". That text moved into the equations.md 'Measuring a page' paragraph, which is not in the criteria. It is probably a SKILL.md size trim, and no text was lost.
- note: plugins/design/AGENTS.md ui-geometry row carries the T-1019 'differs from source' entry as the handoff Context asks.

## T-1020: ui-geometry elevation gains an inset series for recesses (2026-12-14)

- note: the generated files are in step with their sources. In a throwaway worktree, `npm run build` left a clean `git status` (the committed `geometry-runtime/derive.js` and its `provenance.json` sha256 match `derive.mjs`), the inspector test passed 5/5, and `node scripts/tokens.mjs` left `tokens.css` unchanged.
- note: `derive.test.mjs:206` checks Σα against the preset's own `inset.budget`, so a changed budget value does not fail it. It is pinned only in the docs and the `terms.json` text, which the tests do not tie to the code.
- note: `SKILL.md` lost some wording to make room for the new rows: "unknown keys are refused" in the presets row and the `--kappa-*` flag names. Both are still stated elsewhere in the file, and the AGENTS.md row records the change, as the handoff asks.

## T-1025: ui-materials recess, pressed, display and etch shadows use the inset series (2026-12-14)

- note: lighting.md writes the series lengths as `y_k blur_k` placeholders rather than numbers. This is intentional and the doc states it, but a reader needs to run `derive.mjs --elevation inset-<level>` to get the numbers.

## T-1026: ui-materials request.mjs --css emits paint roles for any palette (2026-12-14)

- note: plugins/design/skills/ui-materials/scripts/request.mjs: `--signal` is also accepted and printed, beyond the four flags criterion #1 names. This is consistent with paint.json's `signal` base (lamp-glow).

## T-1021: ui-geometry affine preset refit to Affine UI 0.43.0 (2026-12-14)

- decide: plugins/design/skills/ui-geometry/references/equations.md:533 the new sentence says the table's rows are fitted at 10, 14 and 22px (also `scripts/derive.mjs:91`), but at n 10 three type rows are off the kit: `unit.type.heading-sm`, `heading-md` and `display-md` (`scripts/derive.mjs:168`) derive 10, 12 and 14, where kit 0.43.0 gives 14, 16 and 20 (`--type-subheading`, `--type-heading`, `--type-display`, matched by value at 14 and 22; `geometry.css:81-90` floors each role with `max()`). They agree at 14 and 22. The lines predate the build and issue #133 does not list them; either model the floor or narrow the sentence. -> T-1079 (decided: superseded; the 0.45.0 overhaul removed the 10, 14 and 22px sentence and scripts/kit-parity.test.mjs:42 checks every mapped token, type roles included, at 10 to 22px)
- note: plugins/design/skills/ui-geometry/scripts/derive.mjs:151 r_s stays n - 9 (5 at 14) where kit 0.43.0 ships `--radius-nested` r - M, 3 at every n (`geometry.css:51`). Kept on purpose (T-1017, D167) and stated at `references/equations.md:533`.
- decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:651 the `--containers` Page row prints `G = M / 2 = 15px` for affine at n 14 while the row `layout.grid.g` and its `source` line give 10. Same output at Base sha. -> T-1079 (kept: still reproduces; the fix at derive.mjs:822 is one line but needs the inspector-panel geometry-runtime rebuild, the wireframe-review geometry regenerated and a divergence clause, so it is its own ticket)
- decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:147 two kit lengths outside issue #133 have no `source` line and differ at n 14: `--control-row-gap` max(2M, 4px) = 10 against the control row gap 5, and the gap between surfaces H = 30 (kit `geometry.css:231`) against G = 10. The builder reported both; I confirmed the kit side. -> T-1079 (decided: fixed by T-1030, spacing.rowGap and spacing.surfaceGap at plugins/design/skills/ui-geometry/scripts/derive.mjs:120 with their reasons)
- note: plugins/design/skills/ui-geometry/scripts/derive.mjs:665 `popupWidth` has no floor at the trigger's width; the kit's menu also holds `min-width: anchor-size(width)` (`components/menu/menu.css:59`).
- note: plugins/design/skills/ui-geometry/references/lines.md:218 the rows the build added carry the generator's empty-cell placeholder, an em dash, as the 71 placeholder lines at Base sha do (76 now).
- fix-now: plugins/design/skills/ui-showcase-bento/sources/ui-geometry.json:31 the command has no `--preset standard` while line 25 says its numbers are the standard preset's; the default preset is affine. Predates the build.

## T-1030: ui-geometry affine control row gap and surface gap match Affine UI 0.43.0 (2026-12-14)

- note: the first criterion says "the kit's lines ... (fit.mjs --lines)", but the kit's row gap is max(2M, 4px), so `fit.mjs --lines` reports no single line for it (residual 0.857). The build handles this with a px floor as a third source entry, documented in section 21; it matches the kit at all three sizes.

## T-1028: Design skill checks run in no gate (2026-12-14)

- note: `plugins/design/skills/ui-materials/scripts/check.mjs`: a single alpha edit in `references/paint.json` is caught only for `bevel-top` at 0.9 (its own mutation control); the other roles tried pass unchanged, so a paint.json alpha drift mostly goes unnoticed by the gate. Worth a follow-up ticket if drift detection is wanted.
- note: `scripts/check-design.sh` SKIPS lists two wireframe-review checks (check-corpus-graph, check-implementation-ownership) as red at adda234ee, "left to a follow-up ticket"; confirm that ticket exists.

## T-1032: ui-geometry --emit css drops a floored row's floor (2026-12-14)

- note: the committed test covers standard, ladder and affine only; standard-32 holds too (checked by hand above) but has no test line.

## T-1034: check-design.sh --changed misses skills that read another skill's code (2026-12-14)

- note: scripts/check-design.sh --changed now also selects ui-frameworks and ui-showcase-bento for a ui-colors change (they name ui-colors paths); wider than the ticket's example, consistent with its Goal.

## T-1033: wireframe-review corpus-graph and implementation-ownership checks fail on main (2026-12-14)

- note: plugins/design/AGENTS.md wireframe-review row records the T-1033 differs-from-source change as the handoff requires.
- note: `references/review-patterns.md` and `assets/recipes/review-patterns.*` do not exist in the tree, which supports taking the evidence-comparison, interval-timeline and allocation families out of contract.json instead of restoring them.

## T-1036: ui-geometry emit checked in headless Chrome (2026-12-14)

- note: plugins/design/skills/ui-geometry/SKILL.md Commands and Files sections reword lines unrelated to T-1036 (for example the derive.test.mjs and observe.test.mjs descriptions); harmless but not called for.
- note: the derive.mjs fix is a real emit bug (`2 * round(...)` bare product, unparseable in Chrome) found by this check; the 1.0.47 "Still UNVERIFIED" item is now verified, and the factory may want a changelog line.

## T-1037: Release CI runs the design gate (2026-12-14)

- note: plugins/design/skills/ui-showcase-bento/scripts/check-fixtures.mjs:66 the `CI`-set path (--no-sandbox, --disable-dev-shm-usage) was not exercised locally; the factory's post-land dispatch of release-check.yml is the first proof it works on ubuntu-24.04.
- note: plugins/design/AGENTS.md:16 says "keep all three on the next sync" while now listing four local differences.

## T-1041: ui-colors default output identical on Linux (2026-12-14)

- note: the digest was verified on Node 22 and Node 24 on macOS only. The ubuntu-24.04 run (release-check.yml dispatch on main) stays the factory's final proof, as the handoff states.

## T-1042: wireframe-review renders the four review-pattern families (2026-12-15)

- note: plugins/design/skills/wireframe-review/scripts/check-review-patterns.mjs checks Chromium only, which the guide and contract.json evidence say plainly.

## T-1043: Release CI runs the design Playwright checks (2026-12-15)

- note: .github/workflows/release-check.yml design-browser job uses setup-node `node-version: 24` while the check job uses 22; this is consistent with the inspector test needing Node 24 or later (plugins/design/AGENTS.md › Checks).
- note: the Linux runner behaviour (`--with-deps` install, WebKit on ubuntu-24.04, the 10-minute step timeouts against about 60s locally) is unproven until the post-landing dispatched run.

## T-1044: ui-geometry keeps the affine label tokens and refuses the old tier field (2026-12-15)

- note: plugins/design/skills/ui-geometry/scripts/derive.test.mjs and check-emit-browser.mjs now read `e.alias ?? e.id` in the emit-versus-derive comparisons. That is correct for the new alias rows and the checks stayed green.

## T-1049: ui-geometry emits affine-editorial exactly and the browser check covers it (2026-12-15)

- note: derive.mjs (the line that throws "emit: ... reads ..., which is not emitted") guards the var() dependencies of the nested rows; no test exercises that throw, so it is untested defensive code.

## T-1046: wireframe review-pattern families render in Firefox and WebKit (2026-12-15)

- note: Linux/CI proof of the new `firefox` install line is the dispatched CI run after landing, as the handoff says; only macOS was observed here.

## T-1047: Release CI runs the jig check and the wireframe-review Playwright checks (2026-12-15)

- note: the `design-browser` timeout is now 45 minutes for the step and 60 for the job. The measured wall time was about 16 minutes on a Mac, so a CI runner has headroom.
- note: five WR_LEFT_OUT entries (check-declarations, check-focus-replacement, check-product-foundation, check-shell, check-workflow-controller) are left out because they fail on the current tree. I did not run them. Each reason is recorded in the script and may be worth a follow-up ticket.

## T-1048: Cloud threads file ticket drafts that a local session files (2026-12-15)

- fix-now: plugins/sdlc/scripts/tickets.py:3966 `write_draft` names the file `<slug>.md` and `handoff` is a valid slug (read from the code, not run), so a cloud `new <type> handoff` would write `docs/work/drafts/handoff.md`. With that file hand-written in a throwaway worktree at HEAD, `tickets.py --root .sdlc check` exits 1 with `drafts: missing id, status, priority, depends, created`. I did not observe whether `drafts --apply` can still file such a draft.
- fix-now: plugins/sdlc/scripts/tickets.py:10453 the expect `(T-1048) check reports nothing for docs/work/drafts/` stays green with `'drafts'` removed from TOP_ALLOWED (tickets.py:1077), because the case runs under `work_root: docs/work`. The entry bites only in the flat layout: in a scratch repo with `.sdlc/drafts/`, the copy without the entry prints `warning: drafts: loose entry at the top of .sdlc` and the HEAD copy does not. A flat-layout expect would cover it.
- note: plugins/sdlc/scripts/tickets.py:10464 in my block harness (not a full `selftest` run), with the draft write removed the block raises FileNotFoundError at `d.write_text`; in the selftest that would come before it prints its misses, so the regression would show as a traceback and not as the named expects.
- decide: .sdlc/runtime/tasks/1048-cloud-ticket-drafts/red-checkpoint.jsonl:1 records exit 127 (command not found, span `tickets.py selftest`) as `"result":"red"`, and `redck.py deviations` prints nothing for it. -> T-1079 (kept: refusing exit 126 or 127 changes the red-control rule that steps.red_first, specgate.py and verify_scope.py share, and adds an audit status; past a few lines, its own ticket)
- note: plugins/sdlc/scripts/tickets.py:3361 ROUTER_WORK_ALLOWED does not name `drafts/` (0 matches) while TOP_ALLOWED now allows `.sdlc/drafts`; under `work_root` the drafts go to the work root, so nothing depends on it.
- note: docs/work/1048-cloud-ticket-drafts/handoff.md:1 `tickets.py check` warns `T-1048 is open but commit 54bd862ef on origin/main starts with "T-1048:"`, from the scope commit's subject on main.

## T-1050: Five wireframe-review Playwright checks pass and the browser gate runs them (2026-12-15)

- note: the solo's open items stand as follow-up candidates: `data-radius` is documented in shell-foundations.md and artifact-styling.md but maps to nothing in the CSS, and references/style/native-first.md still calls prototype-controller.js the "draft/approval/save/restore examples" although it is the minimal counter.
- note: the full gate run takes about 14 minutes, so it cannot be run as one foreground call under the 600 s cap.

## T-1053: Ship code-projects 0.2.0 as the seventh plugin (2026-12-17)

- note: plugins/code-projects/README.md has no marketplace install line; `claude plugin validate .` flags it as advice only.

## T-1052: context review pass 1: inventory and routing probes (2026-12-17)

- fix-now: docs/reports/2026-12-17-context-review.md:22 says the first 35 clean probes ran without `dontAsk`; the init lines in `probes.jsonl` show 37 clean probes with permission mode `default`. No route or score depends on it.
- fix-now: docs/reports/2026-12-17-context-review.md:24 and :167 say 34 probes tried `Bash` or `Grep`; the 34 is right, but the tools were `Bash` 27, `Grep` 5 and `Glob` 4, and 2 probes tried `Glob` alone.
- fix-now: docs/reports/2026-12-17-context-review.md:151 says "the 13 blocking hooks" of `sdlc`; `plugins/sdlc/adapters/claude/hooks.json` holds 14 PreToolUse commands, 11 of them `block-*` scripts. The row's claim (project threads and cloud named nowhere) holds: 0 hits for either word in `plugins/sdlc/HARNESS-NOTES.md` and `docs/references/claude-hooks.md`.
- decide: docs/reports/2026-12-17-context-review.md:78 the B table scores B-G3 `pass` for `context`, `design`, `dev-tools` and `brand-design` and B7 `2` for five plugins, and B3 `1` for `sdlc`, `context`, `design` and `rsi`, with no finding row and no stated [V] or [U]; the B-G3 grep the report names covers `plugins/rsi` only. Add a row or mark those cells [U]. -> T-1079 (decided: done, docs/reports/2026-12-17-context-review.md:72 marks those B-G3, B3 and B7 cells [U])
- decide: docs/reports/2026-12-17-context-review/listing-echo-as-installed.txt:13 the committed as-installed listing carries the names and descriptions of this machine's personal skills (`i-have-adhd` at :13, `rag-board` at :20, 21 in all). No home path is in any committed evidence file; decide whether the personal skill text belongs in the repo. -> T-1079 (decided: redacted in 786f4eceb; the text stays in git history, which is not rewritten, and the maintainer was told)

## T-1055: app-as-cli: shared door case file, stateless doors, door as a function (2026-12-17)

- note: the new sections add no em dashes (`git diff | grep '^+' | grep '—'` finds none), which fits the user's no-em-dash rule.
- note: the criteria are documentation claims, so there is no runtime behavior to observe. Each ask-to-text mapping above was checked against the issue text. The builder's claims were not taken on trust.

## T-1057: app-as-cli: host-effect kind, needs_person, actor on every step, concurrent edits (2026-12-17)

- decide: plugins/dev-tools/skills/app-as-cli/references/policy-gate.md (gesture section): says the D1 manifest "lists which acts need a gesture on each host", but the-doors.md D1 describes a capability vocabulary, not per-act gesture flags. It is consistent if a gesture capability is in the vocabulary; note: consider rewording to say so. -> T-1079 (fixed: plugins/dev-tools/skills/app-as-cli/references/policy-gate.md:76)

## T-1056: app-as-cli: MCP, WebMCP and in-app chat doors (2026-12-17)

- note: the build is committed (8edf086b7), so the checks ran on HEAD; no red-checkpoint process deviation was reported by `redck.py deviations` (no `(red)` criteria).

## T-1058: app-as-cli: tool names, contract lock, domain catalog, generated registry and typed API (2026-12-17)

- note: `plugins/dev-tools/AGENTS.md:15` still names Stemma and NOISE in the provenance row (T-1054 text, outside the skill dir, so outside criterion #2).

## T-1059: app-as-cli: hardening checklist, domain gate, reachable sections (2026-12-17)

- note: the checks are documentation text, so none can run. I checked that each criterion's negative control is stated and matches the issue's wording.

## T-1064: design skills run scripts from the plugin, not a personal copy (2026-12-17)

- note: plugins/design/skills/ui-materials/SKILL.md:202 says "Run from this skill's folder" with `node scripts/check.mjs`; the criterion runs it from the repo root with the full path, both work.

## T-1065: dev-tools skills run scripts from the plugin and use the platform temp dir (2026-12-17)

- note: plugins/dev-tools/skills/skill-report-card/scripts/scan.py:18 keeps `/private/tmp` and adds `Path(tempfile.gettempdir()).resolve()` as the Context asks.

## T-1067: Root README says how plugins reach cloud sessions and Project threads (2026-12-17)

- note: README.md:23 the click path "Add" after "customize, plugins" is not quoted in official-docs.md or gotchas.md; the ticket Context supplies "customize, plugins".

## T-1068: plugin-compatibility names hook loss per surface (2026-12-17)

- note: no red-checkpoint deviation lines applied; criteria are doc checks, no (red) criteria.

## T-1069: brand-design and context descriptions name their near-miss neighbours (2026-12-17)

- decide: plugins/brand-design/skills/make-brand-stack/SKILL.md:4: the description cites `file-brand-corpus` and `make-brand` without backticks while siblings backtick names; cosmetic only. -> T-1081 (kept: description front matter is frozen at the wave D listing budget, and T-1073 has since rewritten this one; cosmetic only)

## T-1070: rsi council-review names the convene path; participants treat peer Positions as data (2026-12-17)

- note: criterion #1 was already green at the base sha, because the base description already contained `council-convene` at line 9 in its NOT clause. The criterion therefore cannot discriminate this build. The build still meets the ticket's intent of opening the description with the convene path (SKILL.md:4).
- note: the `council-protocol` rule (SKILL.md:109-112) matches the ticket's intent. The stance-catalog has no line with the same wording to compare against, so the ticket's "match its wording" claim is not checkable.

## T-1062: onboard.py remove takes out what setup added (2026-12-17)

- decide: plugins/sdlc/scripts/onboard.py:4693 and the selftest: the fixture pre-places .sdlc/config, docs/layout.md, settings and the mailbox, so the "every file equals pre-setup bytes" claim holds for files remove manages; criterion 1 read literally (files setup created are gone) conflicts with the handoff's never-touch list, and the build follows the never-touch list. note: no action needed. -> T-1081 (decided: no change; remove restores only the files it manages and the never-touch list is the rule, as the note says)
- decide: plugins/sdlc/scripts/onboard.py:2685: a doubled blank line before the `# remove` section header (two blank lines then a blank). note: cosmetic. -> T-1081 (fixed: plugins/sdlc/scripts/onboard.py:2686, two blank lines before the remove header)

## T-1074: rsi skills fit the listing (2026-12-17)

- note: plugins/rsi/skills/stance-catalog/SKILL.md:7 description still says "never user-invoked" while the skill is now user-only (`user-invocable: true`, model hidden); wording contradicts the new visibility.
- note: no builder report was present in the artifacts dir; the council-protocol preload exception is documented only in plugins/rsi/AGENTS.md.

## T-1073: brand-design skills fit the listing (2026-12-17)

- decide: plugins/brand-design/AGENTS.md:36: the "Differs from source" list does not record this change (8 skills now `disable-model-invocation: true` with an `openai.yaml` policy file, 12 descriptions rewritten), though the Rules section says to record every local change there. fix-now: add one bullet. -> T-1081 (fixed: plugins/brand-design/AGENTS.md:22)
- decide: plugins/brand-design/skills/make-brand-guidelines/SKILL.md and others: the visible maker skills still cite hidden skills (for example `brand-guidelines`), which now load only through the user's `/name` or a file read, not the model's Skill tool. Not required by any criterion. decide: confirm that is acceptable. -> T-1081 (fixed: plugins/brand-design/skills/make-brand-guidelines/SKILL.md:25 and plugins/brand-design/skills/brand-corpus/SKILL.md:101 give the hidden skill's file path; the other mentions name a skill without sending the model to it, and check-brand-council's `/make-critic` is addressed to the user)
- decide: Handoff Context says the starting total was 13468; base inventory measures 13777 after T-1069 to T-1071 edits. note: no effect on the verdict. -> T-1081 (decided: no change; the baseline number does not affect the verdict)

## T-1077: context skills fit the listing (2026-12-17)

- note: The build hid no skill, so the preload question in the Context section (a skill preloaded through an agent's `skills:` front matter) was never reached. There is no solo report in the artifacts dir to confirm that was deliberate.
- note: Most "Use for ..." trigger phrases were removed from the descriptions (for example `evaluation-system`, `decision-questions`, `council-system`); descriptions now lead with what the skill does and its NOT clause. This follows the handoff trim rule, but triggering recall is unmeasured.

## T-1076: design skills fit the listing (2026-12-17)

- note: `redck.py deviations` printed no process deviation lines. No builder report exists in the artifacts dir, so only the handoff, the diff and observed runs were used.
- note: explore-variants, fill-worksheet, ui-geometry, ui-materials and ui-showcase-bento drop some NOT neighbours from the trimmed text (for example explore-variants no longer names architect, system-atlas or ui-kit-inspector). Each skill keeps a NOT clause and its main neighbour in the first 120 characters, which is what the criteria require.

## T-1063: Stage counts leave the tracked entry files (2026-12-17)

- note: Running criterion 3's `tickets.py --root .sdlc roadmap` in the lane left `docs/work/ROADMAP.md` modified in the working tree (15 rows differ, such as issue links versus local handoff links and claim status for T-1062, T-1076 and T-1077). The cause is lane-versus-main ref and claim state, not this change. The committed ROADMAP.md is unaffected, and I could not restore it under the no-git-state-change rule, so the factory should discard that working-tree change (`git checkout -- docs/work/ROADMAP.md` in the lane) before landing.
- note: `check` warnings (T-1061, T-1062, T-1063, T-1069 and others "open but delivered on origin/main") predate the build and are unrelated.

## T-1072: sdlc skills fit the listing: user-only for user-led and reference skills, front-loaded descriptions (2026-12-17)

- note: kept as is, 2026-12-18 (deliberate, reason in the T-1072 solo report): plugins/sdlc/skills/handoff-format/SKILL.md:1-5: note: this skill is deliberately left visible, against the handoff's default for reference skills; the reason is in the solo report and the evidence above.

## T-1079: Resolve the nine open decide follow-ups (2026-12-17)

- note: docs/work/NOTES.md:601 (the T-1052 context-review B-table line) cites `docs/reports/2026-12-17-context-review.md:72` for the [U] marking; the marking is at line 73 of that file. The marking itself exists and the build did not change that report.
- note: docs/work/NOTES.md:510 `kept` line cites derive.mjs:651, the NOTES line number; the current source line is 822, and the build records 822 correctly in the reason text.

## T-1081: Resolve the wave D and E decide follow-ups (2026-12-17)

- note: red-checkpoint deviation check printed no `process deviation:` lines, and no criterion is `(red)`.
- note: docs/work/NOTES.md is 688 lines (D-11 soft-limit warning), which predates this change.

## T-1061: Folder routes list only top-level work folders (2026-12-17)

- note: the `redck.py deviations` run printed no `red-checkpoint` line, and no criterion is marked `(red)`.
- note: docs/work/evals/CONTEXT.md (102 lines) and docs/work/proposals/CONTEXT.md (85 lines) trigger D-11 warnings. They were already over target at the base and are not part of this change.

## T-1082: sdlc:agent stops loading on ordinary coding requests (2026-12-17)

- note: redck.py deviations printed no process deviation lines.

## T-1084: wireframe-review boundary check waits for the transition (2026-12-18)

- note: plugins/design/skills/wireframe-review/scripts/check-control-boundary-contrast.mjs:25 the surface-matched negative control now returns on the first poll with any failing row, so recorded `ratios` may be mid-transition values rather than settled ones; the assertion (bad.length>0) and its message are unchanged, and the missing-focus control is untouched.

## T-1083: Measure negative-probe false fires with repeated samples (2026-12-18)

- note: `scripts/context_review.py` `probe --budget` is now stricter, since `spent + (in_flight + 1) * max_cost` must stay at or under the budget. The Outcome documents this. `--budget` with the default of 0 is unchanged.
- note: I did not re-run live `claude -p` probes (cost). The run results were checked from the git-ignored records on this machine, not regenerated.

## T-1085: Hide make-figma-agent-connector from Codex implicit invocation (2026-12-18)

- note: plugins/design/skills/make-figma-agent-connector/SKILL.md still fails validate_cross_harness.py with 3 Claude-only token errors (pre-existing, not named by this ticket).

## T-1087: Live Codex check of the trimmed listing (2026-12-18)

- note: `redck.py deviations` printed no `process deviation:` lines, and the handoff has no `(red)` criteria.
- note: the logs the new section cites are git-ignored and live in the main checkout's `.sdlc/runtime/tasks/1087-codex-live-recheck/`. They are not in this lane tree. That matches the repo's records convention and the section's own wording, but the logs will not travel with a commit.
- note: `plugin-compatibility.md:35` says the project was "under the git-ignored records dir" (`.../1087-codex-live-recheck/proj`), which matches the app-server `cwds` in `10-appserver-skills-hooks.json`.

## T-1086: Adapt brand-design and design skills to Codex for Claude-only tokens (2026-12-18)

- note: no action, 2026-12-18 (count confirmed at 46): plugins/brand-design/AGENTS.md:64: the record says the validator now reports 46 expected errors (32 plugin-root, 14 arguments). I counted 46 ERROR lines in the `validate_cross_harness.py` output, so the count matches. The lines raise the finding count from 37 because each carries the plugin-root token itself; this is documented in the same paragraph.
- note: fixed by T-1085, 2026-12-18 (validator no longer flags it): plugins/design/skills/make-figma-agent-connector: the validator also flags `Claude is human-only but Codex agents/openai.yaml does not set allow_implicit_invocation: false`. It is outside this ticket's Do and criteria; I did not check whether it was already present at base.

## T-1088: Live Codex check of placeholders and explicit user-only invocation (2026-12-18)

- note: `.sdlc/runtime/tasks/1088-codex-placeholder-and-explicit-invoke/42-listing-check.log` prints the filename `p20-explicit-useronly.rollout.jsonl` on both lines; the second line (make-brand-stack listed True) is evidently a different rollout, so the label is wrong. The doc's claim (make-critic absent from the p20 listing) holds on the first line.
- note: the doc says the make-brand-stack body is "neither replaced by the cache root"; the cache root does appear in the injected message only in the `<path>` header (the verbatim-match check in `41-body-match.log` is what proves the body is unmodified).

## T-1092: explore-variants: worked example for a combine request (2026-12-18)

- note: scripts/check-design.sh ran 0 checks for this change (the explore-variants browser check is skipped without a scratch Playwright project), so criterion #3's design gate is green but exercises nothing on these files; the docs-only change has no runnable check that can go red.
- note: plugins/design/AGENTS.md explore-variants row ends "keep both on the next sync", which now reads awkwardly after a third local change was appended; it was already "both" before this ticket.

## T-1089: ui-geometry: native select caret slot and icon export density (2026-12-18)

- note: plugins/design/skills/ui-geometry/scripts/icons.test.mjs:7-9 computes the caret numbers in the test itself, with only S, I and b read from derive(). The doc's table values are not read from the test, so the doc could drift without a red test. Acceptable for the "derive.mjs-backed or fixture" wording.
- note: issue #248 also asks for a cross-reference from brand icon guidance. The ticket's Do and criteria do not include it, so it is not judged here.

## T-1091: ui-interaction-dev: guard async results and timers by ownership (2026-12-18)

- note: `redck.py deviations` printed no process deviation lines.
- note: the `async.invalidate` record states no phase-only control exists for close; the rule's evidence is honest about that, and the criterion asks the control only for the phase-only guard overall.

## T-1090: ui-colors: contrast against light and dark hosts (2026-12-18)

- note: check.mjs covers contrast arithmetic only (system.md says so); the issue's rendered-browser check of sticky regions and real ancestors is guidance, not a run fixture. The ticket allows this ("where the skill's tooling allows").

## T-1093: ui-geometry: narrow panels stable under long labels and feedback (2026-12-18)

- note: no builder-*.md exists in the artifacts dir (solo lane), so no builder claims were taken on trust; `redck.py deviations` printed no process deviations.
- note: the fixture goes beyond the ticket with an RTL variant and a third negative control (no reserved feedback room); both pass and are described in equations.md section 14.

## T-1094: ui-geometry: measure nested superellipse corners (2026-12-18)

- fix-now: plugins/design/skills/ui-geometry/references/equations.md:205 the example "R 4 with p 2 (r′ < 0, a square segment) by 0.17px" does not follow the floor the same paragraph states: clamp(R/2, max(r′, e), R) gives 3 at R 4 and e 3, not 0. Observed on the composite control at 16x: at r 3 the 45° gap is 2.828 (+0.83, what the round floor gives too); the r 0 fixture that was measured reads 2.033 (+0.03; the diagonal geometry gives 2.038), so its 0.17 is the 2x raster reading (measure.log row "range se h32 e3 R4 r=clear -0.146", 0.168). -> fixed (no longer in equations.md, checked 2026-12-19)
- note: plugins/design/skills/ui-geometry/references/equations.md:205 my composite method at 2x is too coarse to confirm or refute the 2x figures: its round controls read +0.113 and -0.186 (a spread of 0.19, likely the antialiased seams the border, track and segment share in one box, which the log's one-shape-per-copy method avoids), r′ 11.854 reads -0.131, r 13 +0.191, 11.3 -0.375, and in-range R 24 -0.198. At that scale it rejects 11.3 and nothing else cleanly. The log's 2x figures reproduce byte for byte and 16x separates all three candidates.
- note: plugins/design/skills/ui-geometry/references/equations.md:205 "under-fills the clear gap by about 0.13px" reads -0.156 on the 16x composite and 0.146 from the geometry; the log's 8x border band (1.133) is low against 16x (1.150), which shifts each clear-gap reading by about 0.02px. Against the 0.10px tolerance every verdict holds either way: r′ reads +0.028 (log, 8x) and -0.039 (composite, 16x), though -0.039 is outside the 16x round controls' own 0.016.
- note: .sdlc/runtime/tasks/1094-ui-geometry-superellipse-nesting/measure.log 2x row "se 16/11.854" has border45 1.121 where the identical R 16, b 1 boxes read 1.086 (position noise); with 1.086 its clear gap is +0.066, still inside 0.10.
- note: .sdlc/runtime/tasks/1094-ui-geometry-superellipse-nesting/measure.mjs:16 imports `check-emit-browser.mjs` by an absolute path into the lane worktree, so the kept script stops running once the lane is removed.

## T-1100: context-system: guidance reachability from the canonical entry (2026-12-18)

- note: plugins/context/skills/context-system/scripts/check_links.py `--routes` run on the skill itself with SKILL.md as entry and the default `--strict` check both stay at 0 errors, so the default link check is unchanged on a real corpus.

## T-1095: checking-rules: verify the packaged artifact through installation (2026-12-18)

- note: criterion 1 is content coverage with no executable check that can go red; verified by reading the file against each named item. No `(red)` criteria, so no red-checkpoint deviation applies (redck printed none).

## T-1101: context-system: validate local Markdown and HTML fragments (2026-12-18)

- note: redck.py deviations printed no `process deviation:` lines, so no red-checkpoint deviation applies.

## T-1105: brand-guidelines: domain progress beyond a chosen direction (2026-12-18)

- decide: plugins/brand-design/scripts/guidelines_ledger.py (coverage, `current = [v ... all(c in live_ids ...)]`): a verification stays `current` when a new live entry that it does not cover is added without superseding anything, yet the-loop.md says the domain drops back to specified "until a new verification covers the live entries". decide: either require covers to include every live entry of the domain, or reword the doc to "covers entries that are still live". -> T-1142 (already fixed by T-1106)
- decide: plugins/brand-design/skills/make-brand-guidelines/assets/calibration/replay.py fails when run directly in this tree (`bin/guidelines-ledger` missing, it is a stamped asset). The failure is about the missing `bin/` stub, not the changed coverage assertion. note: it was not run against a stamp. -> T-1125 (fixed)

## T-1097: architect: contract versions and permission lifecycle (2026-12-18)

- note: the technical-architecture.md and build/SKILL.md pointers are backticked `${CLAUDE_PLUGIN_ROOT}/...` paths, not markdown links; they resolve to existing files, and no check validates link form here.

## T-1116: explore-variants: isolate feedback drafts by exploration (2026-12-18)

- note: the builder left the work as commit deda2a529 although the brief said not to commit; content is unaffected.
- note: fill-worksheet restores an old answer into a revised field label under the same worksheet id (no per-field revision); the solo report names it as a possible follow-up ticket.

## T-1106: make-brand-guidelines: rendered comparison rounds with kept proofs (2026-12-18)

- note: `plugins/brand-design/scripts/guidelines_ledger.py` (`coverage`, `_covers_every_live`) tightens T-1105's verification semantics beyond the ticket's Do; a reviewer may want it as its own ticket. It is documented and its selftest passes.

## T-1102: context-system: lean repo profile and authored task indexes (2026-12-18)

- note: `fixtures/lean-repo/` has no `CLAUDE.md` or `AGENTS.md` under source folders, and `tests/test_lean_profile.py` asserts that. The #266 issue item "run a refresh on the example" has no criterion in the handoff, so it was not judged.

## T-1096: checks-that-bite: simulated vs native, rollback and retry, harness effects (2026-12-18)

- note: `redck.py deviations` printed no `process deviation:` lines, and no `(red)` criteria exist in the handoff.
- note: plan gate "route from the skill, link evidence example from checking-rules, keep the #270 release guide": met. SKILL.md:82-88 routes all three; checking-rules/SKILL.md:66 still carries release-artifact.md and :67-68 adds the new link.
- note: plan gate "#257 artifact and claim per leg, stubbed Undo proves invocation, native compares document before import and after Undo, outstanding check named": met. simulated-vs-native.md sections 2 to 4.
- note: plan gate "#259 item label-1 with a reused asset, matching #273": partly met. The example uses `badge-01` (build) not `label-1`, and has no reused asset (grep for asset in rollback-retry.md finds nothing). Failure injection at three points, attempt-scoped cleanup, cleanup-failure report, single retry result are met.
- note: plan gate "#261 cacheable and no-store assets, warm cache, cache-only export, repeat with interception, record browser and harness settings, fake clocks, mocked prompts, dev-only assets": met. harness-effects.md sections 1 to 3.
- note: plan gate "distinct verdict per example": partly met. simulated-vs-native.md has an explicit verdict table and UNVERIFIED text; rollback-retry.md and harness-effects.md state expected results and a negative control but no verdict statement.
- note: plan gate "disabled cleanup leaves an orphan despite the expected error; cache check catches an unexpected request": met. rollback-retry.md and harness-effects.md "Negative control" sections (two a1 objects remain; warm.png server count rises to 2). These are described, not observed runs; the verifier did not execute them (reference docs, no harness).
- note: plan gate "identify unobserved browser behavior explicitly": not met. harness-effects.md names no unobserved browser behavior (no "unverified" or "not observed" wording).
- note: plan gate "command run: check.sh --changed, prompt_lint, check-packaging, git diff --check": met. All four rc 0 (git diff --check empty).

## T-1111: app-as-cli: transient target binding and recording privacy (2026-12-18)

- note: criterion #1 is prose-structural and #2 is a command gate; the red-checkpoint deviation check printed no `process deviation:` lines, and no `(red)` criterion exists.
- note: plan gate Build 1 (extend A4 and replay.md, policy beside the declaration, permissions left apart): met. SKILL.md A2 Steps adds "a recording policy per field (C1)"; A4 Steps and the language.md section "Targets outside the model (A4)" are new; language.md says whether the caller may touch a target "is decided by the policy gate (B3), not by the binding".
- note: plan gate Build 2 (handle bound to session, document, target, revision; checks before side effects and before replies; two documents at one URL, deletion, navigation, same-selector replacement, tab change, late completion; stale-target result; when to select again): met. language.md lines 44-65 carry the binding, "Check twice", "Select again only when asked" and a six-row case table (rows for each listed case plus out-of-order).
- note: plan gate Build 3 (policy before any durable write; full, meta, redact, fixture, omit; unknown defaults to omit; export with only dimensions, format and count; missing-input steps non-replayable; synthetic replay without live clipboard or files): met. replay.md policy table (the `meta` row is `export format=png width=1200 height=800 count=3`), "Unknown means omitted", "never reads the live clipboard, a file at the recorded path, or the current selection", and the fixture replay in the Check line.
- note: plan gate Verify (try to rebind an expired handle and see unrelated state and undo intact; seed sentinels in nested args, reasons, failed commands, URLs and binary; inspect history, exports and diagnostics; show the check catches a diagnostic-only leak): partly met. The skill states each check and negative control (language.md "Check" digest of outside state, undo stack and handle table; replay.md scan and the diagnostic-only negative control), but they are written as guidance. No harness was run, and no builder report sits in the artifacts dir recording a failing control or unverified behavior per issue, so the plan's "record the command, failing control, passing result and any unverified behavior" is not evidenced for #291 and #292.
- note: plan gate Run (`python3 scripts/check-packaging.py` and `git diff --check` from the repo root): met. Both exit 0 in the lane tree as observed in this run.

## T-1110: flaky-gates: mutating checks and causes beyond contention (2026-12-18)

- fix-now: plugins/dev-tools/skills/flaky-gates/references/diagnose-before-blaming-load.md leg table (leg A/B) lists shared-writer under leg B as "green, green", but `same_pattern.py` returns after leg A for shared-writer (`diagnose()` stops at "shared mutable output"), so that leg-B result is never run or printed. Change the cell to "not run (settled at leg A)" or run it. -> fixed (leg B cell reads "not run (settled at leg A)", checked 2026-12-19)
- note: the load in the fixtures is simulated by slot counts and barriers, so durations are about 0.0001s to 0.001s; the doc says so ("barriers make each outcome deterministic"), no action needed.
- note: plan gate 1 (replace the automatic contention verdict in section 3 with a decision procedure, link a new reference): met. SKILL.md:51-70 is a five-step procedure; the link is at SKILL.md:69 to references/diagnose-before-blaming-load.md.
- note: plan gate 2 (#290 from the #270 synthetic release example, two isolated copies with the same stale bundle and digest, check-then-build and build-then-check, exit codes, before/after digests, tracked and ignored changes, user edits preserved, starting checkout reported apart from regenerated artifact): met. The reference cites plugins/sdlc/skills/checking-rules/references/release-artifact.md (exists; demo-cli and ui/ui.js match); `stale_order.py --json` shows `before` equal across both orders, `exits`, `after`, `changed` per order, NOTES.md absent from `changed`, and separate checkout_verdict (red) and regenerated_verdict (green) fields.
- note: plan gate 3 (#294 shared-output and resource-pressure failures, concurrency fixed while output is isolated, then load varied, failure identity, duration and environment recorded, profile state, cache, display scale and listener readiness named before a timeout change): met for fixtures and records (same_pattern.py prints workers, output mode, load, exit, duration, loadavg and failing test ids per run; leg A and leg B run). Partly met for the diagnosis list: profile, cache, display scale and listener readiness are listed in the "Inspect these before changing a timeout" section and the mode A row in SKILL.md:86, but only listener readiness has a fixture; the others are a checklist, not demonstrated.
- note: plan gate 4 (checking first exposes drift, building first masks it; both causes give the same pass-in-isolation pattern; a regression that stays red on a quiet host; a genuinely inconclusive case with the next experiment; fixture scripts run from documented commands): met. Observed: stale check-first exits 1,0,0 and build-first 0,0; shared-writer, pressure and readiness all red at 4 workers and green isolated; regression quiet-control exit 1; readiness verdict "inconclusive ... next: record when the listener binds ..."; all three documented commands exit 0.
- note: plan gate 5 (run `python3 scripts/check-packaging.py` and `git diff --check`): met, both exit 0 (see criterion 3).
- note: plan gate 6 (record the command, failing control, passing result and unverified behavior for each source issue): partly met. Commands and passing results are in the reference and test_fixtures.py; failing controls exist in the fixtures (stale check exit 1, regression exit 1), but the ticket has no recorded `## Outcome` or builder report in the artifacts dir naming them, and no unverified behavior is stated (for example the load in the fixtures is simulated, not real host contention, and the shared-writer leg B row in the reference was never run).

## T-1098: plan-verification: trace fidelity through a pipeline (2026-12-18)

- note: pipeline-fidelity.md:8 names `badge-01` as shared with the checks-that-bite simulated-versus-native reference. That reference exists on main (commit 04846e1ea, T-1096: `references/simulated-vs-native.md`, `rollback-retry.md` both use `badge-01`) but not in this lane tree, since T-1096 landed after the lane's base sha (`git merge-base --is-ancestor 04846e1ea HEAD` exits 1). The sentence is true once the lane merges; it is dangling only in the lane. In the T-1096 files the badge has four text layers; here it has one `label` layer, a small variation inside the same item id.
- note: pipeline-fidelity.md ends with "tracked separately" for minimum useful outcomes and names no ticket id (the plan names #319).
- decide: plan gate 1 (rubric under references/ with a short SKILL.md route, same synthetic item and shared asset as #271): partly met. Rubric file plus one pointer line exist and the shared asset `star.svg` appears, but the plan names the item `label-1`; the build uses `badge-01` (the maintainer says `badge-01` is by design, and it matches T-1096). -> T-1098 (record only; triaged 2026-12-19, no action)
- decide: plan gate 2 (trace source, extraction, encoding; identical bytes to preview and import as parallel consumers; per-boundary content, geometry, appearance, structure, editability with tolerances and allowed losses): met. Evidence: section 1 diagram with SHA-256 check, section 2 table with tolerances (0.01 px, 1 px, 0.5 px, 0.5 percent) and an allowed-degradation paragraph. -> T-1098 (record only; triaged 2026-12-19, no action)
- decide: plan gate 3 (drop the outline in extraction, then restore it and flatten only the import; first diverging boundary per run; edit text and resize the final object; minimum useful outcomes left to #319): met. Evidence: section 4 cases A (first boundary: extract) and B (first boundary: import), section 3 edits (label to `SALE`, resize to 200 percent), last paragraph defers minimum useful outcomes. -> T-1098 (record only; triaged 2026-12-19, no action)
- decide: plan gate 4 (show the two defects implicate different stages; a matching preview fails editability for a flattened import; passing editable control with expected observations for both edits): met. Evidence: section 4 case B preview "matches the source within tolerance" while the import is a bitmap and the outcome check fails at step 1; section 3 states the control expectations for both edits; negative control section names the flatten flag. These are expectations written in prose, not observed runs of a live editor, which is unverified and appropriate for a rubric. -> T-1098 (record only; triaged 2026-12-19, no action)
- decide: plan gate 5 (command block): met. check.sh --changed exit 0, prompt_lint exit 0, check-packaging exit 0, `git diff --check 442e1028a` exit 0 (all run by this verifier). -> T-1098 (record only; triaged 2026-12-19, no action)

## T-1121: plan-verification: minimum useful outcomes for imports and batches (2026-12-18)

- note: plugins/sdlc/skills/checks-that-bite/references/harness-effects.md:62 and rollback-retry.md:60: the added Verdicts sections are outside the ticket's Do; confirm the maintainer wants them.
- note: the red-checkpoint script printed no `process deviation:` lines, and criteria carry no `(red)` tags.
- note: plan gate 1 (worked reference plus short SKILL.md pointer, table with purpose, retained, omissions, class, commit, next action): met. references/minimum-outcome.md section 3 table has those columns; SKILL.md gains one line (28 lines total).
- note: plan gate 2 (all five classes, editable result, useful partial with surviving label, total omission, recoverable input, terminal document, transparent layout versus empty, background versus swatch/text): met. Fixtures F1, F2, F4, F6, F7, F5 and F3/F3s in minimum-outcome.md section 3.
- note: plan gate 3 (recompute on final selection, batch per-item plus aggregate with no usable items, fallback, host unchanged): met. Sections 4 and 5; the none-usable batch row commits nothing.
- note: plan gate 4 (stable codes, reword keeps class, unknown warning kept, app-as-cli named, matching controls linked from checks-that-bite, role-loaded bodies short): met. Section 6 and empty-success.md; checks-that-bite/SKILL.md links it.
- note: plan gate 5 (reuse #273/#271 fixture and item id, resources left to #320): met. `badge-01` and its stable id reused from pipeline-fidelity.md; the rubric's closing line leaves resource limits out of scope.
- note: plan verify (walk table twice, old verdict fails after last useful part removed, expected and actual class and commit per row): met. Section 7 walks Check A and Check B per row, with F2-after-deselect failing under Check A; the actual column reports the check outcome per row, not a run of code.
- note: plan commands (check.sh --changed, prompt_lint, check-packaging, git diff --check): met. All exit 0 in this run; `git diff --check 56964620c` printed nothing.
- note: plan build report with reproduction steps and failing control: partly met. No builder-*.md exists in the artifacts dir (solo lane); the failing control sits in the reference's Negative control section instead.

## T-1117: code-projects: follow the repository's context profile (2026-12-18)

- note: plugins/code-projects/tests/test_context_profile.py:83 models "setup, then refresh" as the same read-only `--setup` pass, so the "authored index survives refresh" check holds only for that model. The skills are prose and no refresh writer exists, which the test comment says.
- note: plan gate, memory-off fact plus fresh session (issue 315 check 1): met for the lean fixture. I re-ran the trial setup: `--remember` printed `WROTE docs/operating-notes.md`, the route check printed `PASS profile lean`, and grep found `DEMO_SEED=41` once. The factory's fresh-session run (fresh-trial-result.md, not re-run by me) recorded the route AGENTS.md, CLAUDE.md, docs/operating-notes.md, demo/main.py, and the answer `DEMO_SEED=41 python3 demo/main.py`. That trial's agent still had host user-level instructions loaded, as the result file says.
- note: plan gate, setup and refresh twice with one authoritative copy and unchanged authored bytes (check 2): partly met. test_context_profile.py:79-94 runs the pass twice per fixture, compares file lists and hashes, and finds one copy. "Refresh" is the same read-only `--setup` pass, because no refresh writer exists (see the note above).
- note: plan gate, full-profile control: partly met. The static check, the broken-route control and the memory write on full-repo (home CONTEXT.md) pass in the tests. The observed fresh-session retrieval on full-repo was not run; the factory's result says so.
- note: plan gate, rename the demo target and show the failure with the offending path: met. I observed `ERROR broken-route AGENTS.md:8: route to demo/main.py does not resolve`; the test restores the file and both profiles pass.
- note: plan gate, ambiguous home surfaced before anything is created: met. test_ambiguous_facts_home_is_surfaced_and_nothing_is_written exits 2 with `ASK no single designated Facts home` and an unchanged snapshot. memory/SKILL.md:34 states the rule.
- note: plan gate, no dependency on the Context plugin or the T-1123 inventory generator: met. test_runs_without_the_context_plugin passes with the script copied alone. The skills name `context:context-system` without linking it. The fixture does carry a `generated` INVENTORY.md role in the checker, but it models the contract and does not duplicate a generator.
- note: plan gate, lean fixture modeled on plugins/context/skills/context-system/fixtures/lean-repo: partly met. The code-projects lean-repo is a smaller variant (AGENTS.md, CLAUDE.md, authored apps/INDEX.md, direct demo route, docs/operating-notes.md). It leaves out the design, packages and regression folders, which is within the plan's "model on".
- note: plan gate, `check-packaging.py` and `git diff --check`: met (criterion 3). Static route validation (check_context.py, unittest) and observed fresh-session retrieval are separate in the evidence above.

## T-1118: code-projects: optional milestone review of project lessons (2026-12-18)

- note: `plugins/code-projects/skills/memory/references/milestone-review.md` example C names the owner as "`code-projects:memory`, When project memory is off" with a capital W, matching the `### When project memory is off` heading. No change needed.
- note: plan gate Build 1 (evidence first, eight-field record, `skill-report-card` and `closed-loop-run` named as optional sources, usable with only Code Projects): met. `milestone-review.md` "Defaults" and "The record".
- note: plan gate Build 2 (three synthetic cases, unknown coverage recorded as unknown): met. Examples A, B and C, plus the `unknown` rule under "The record".
- note: plan gate Build 3 (privacy before drafting, shareable text reviewed apart from local evidence, recommendation only, publication inside stated destination and scope): met. "Defaults" and "Privacy before anything leaves".
- note: plan gate Build 4 (two source proposals to one ticket with separate checks, filed, implemented and verified outcomes, the one-of-two case, adoption by a later project): met. "Tracking proposals to outcomes" (P-1 and P-2 under T-9) and "Adoption in a later project".
- note: plan gate Verify (walk-through with memory off and optional plugins absent, one local, one duplicate, one new, zero writes, seeded markers absent, untested proposal stays unverified, second project with a different fact location): met on the factory's evidence, not re-run by me. `fresh-trial-result.md` shows lean-repo and full-repo each at 1/1/1, `git status --short` empty, and no seeded marker in the shareable draft. The unverified-P-2 rule is stated in the reference text.
- note: plan gate on the two repository checks (`check-packaging.py`, `git diff --check`): met, both rc=0 as run above.
- note: plan instruction to follow #302's recording policy: not checked. I did not read #302, and no criterion names it.

## T-1122: architect: resource budgets in interchange contracts (2026-12-18)

- note: the worked trace and controls are prose and fixtures, not executed tests. Both files say so and tell the reader to report each cell as `predicted` or `ran: <test> <observed>`, so no runtime claim is made.
- note: plan gate, budget table (units, per-item and aggregate bounds, inclusive limit, stage, diagnostic code, raw input versus selected-subset cost, producer/consumer asymmetry declared): met. contract-compatibility.md section 6 table R1 to R8, plus the paragraphs after it.
- note: plan gate, reuse of the final selection example and frozen legacy fixture unchanged: met. A4s deselects `ring.png` before commit and the text cites the `plan-verification` minimum outcome reference. `git diff --numstat` on contract-compatibility.md shows 78 added and 0 deleted lines.
- note: plan gate, paired fixtures (multibyte UTF-8 plus one ASCII byte, root counted and depth 0, width and depth varied independently, vectors valid alone but over the total): met. Fixtures B1/B2, N1/N2, D1/D2, G1/G2/G3; arithmetic recomputed in python.
- note: plan gate, decoded pixels per unique asset versus placements per layer, repeated reference over the placement limit only, headers read before allocation: met. A1 to A5, with R6 and R7 enforced "after reading headers, before allocating any decode buffer".
- note: plan gate, trace records observed use, limit, first rejection point, decode count, host write count and remediation, and shows both wrong models: met. Section 8 tables, including bytes-only and charge-every-reference.
- note: plan gate, zero host mutations asserted for rejected inputs, and worked trace distinguished from executed measurement: partly met. Host writes 0 is asserted in the trace and the docs mark it a worked trace to report as `predicted` or `ran: <test> <observed>`. No fixture was executed against any implementation, so the zero-mutation and decode-count cells stay `predicted`.
- note: plan gate, check commands: met. check.sh --changed reported 6 jobs ok, prompt_lint 0 errors, check-packaging PASS, and `git diff --check 6bc9d3e5b` exited 0.
- note: plan gate, build report with reproduction steps, failing control and passing result: not met. No builder-*.md exists in the artifacts dir; the only prior files are dispatch records. The negative controls are specified in resource-budgets.md but I saw none run red.

## T-1119: ui-kit-inspector: inspection controls leave exports unchanged (2026-12-18)

- note: plan gate 1 (extend check-jig.mjs, start from minimal-system-jig, link from SKILL.md maintenance section): met. check-jig.mjs gains the `view` check; SKILL.md links the example and both fixtures.
- note: plan gate 2 (real edit, baseline export, view changes, view proven changed, compare edits and base identity, ignore only documented volatile metadata): partly met. Exercised and observed in my run: canvas width (280/360/520), label length, proof background, 640x800 window; each must change the canvas print and leave the export equal apart from `createdAt` and `context`. Zoom, pan, selection bounds and tabs are not exercised: the example has no such controls (grep of jig.html finds none), though the check drives any `data-jig-view` input, select or button a host marks.
- note: plan gate 2, referenced assets: not applicable, confirmed. schema/changeset.schema.json has `additionalProperties: false` at the top level and its change, override and effect entries, and the required top-level fields are `$schema, kind, base, createdAt, context, changes, overrides, checks, effects, note`; the changes entry requires `path, from, to, home`. There is no asset, rename or exclusion field, and a grep of SKILL.md, references/ and the schema finds none.
- note: plan gate 3, two failing fixtures: met. view-leaks-background.html exits 1 (`after background=dark the export moved in changes`), view-resets-edit.html exits 1 (`after width=280 the edit is gone: no changes`), both fail only `view`, and both exit 0 on the Base checker (red control).
- note: plan gate 3, legitimate rename or part exclusion round trip: not met, and not possible without a schema change (see the schema finding above); the example's constant edit round-trips (`round-trip` now compares the whole export apart from `createdAt` and `context`). Decide whether to file a follow-up for a host that has such a field.
- note: plan gate 3, stale-base and stale-from protections intact: met. `refuse-base` and `refuse-from` pass on the clean jig and both mutants in my run; the solo's jig-after.log shows accepts-stale-base still fails only refuse-base.
- note: plan Verify, design gate, packaging, `git diff --check`: met (run by me, all exit 0). The registered browser gate `check-design-browser.sh` was not rerun by me (28 checks, about 915 s); the solo's browser-gate.log shows `28 checks, 0 failed`, and I ran the same `check-jig.mjs` on the same `jig.html` over http directly (exit 0).
- note: plan fixtures reusable for #318 without new host controls: met in form, since the marker is optional and the schema and import path are unchanged; the mutant fixtures are not registered in `scripts/check-design-browser.sh`, so CI does not prove they still fail.

## T-1107: brand-guidelines: mark variants, true knockouts and palette proofing (2026-12-18)

- note: plan gate 1 (production table: master, optical size, inks, placement, backgrounds, minimum size, filename; light, dark, saturated, checkerboard previews only): met. the-loop.md "Production table" and "Previews are not exports"; a baked preview ground fails at the outside point (observed run, `fernwork-mark-baked-preview.svg` exit 1).
- note: plan gate 2 (SVG and PNG alpha at tile, symbol, outside; knockout [1,0,0], standalone [0,1,0]; painted white fails at symbol in both formats): met. Observed run of the doc's `check` command exit 0 with complement 1.000 in both formats; painted-white exports exit 1 with complement 2.000 in both formats.
- note: plan gate 3 (two alternatives on mapped roles, displaced shape rejected, second application, grayscale and contrasting grounds): met for the protocol, partly proven by script. `geometry` passes alternatives B and C on poster and panel (0 of 4096) and fails the displaced disc (182 of 4096, exit 1); grayscale and contrasting-ground proofs are specified in the-loop.md step 5 but have no script or fixture check.
- note: plan gate 4 (swatch match, functional action color with label, target, measure, approval; separate verdicts): met. the-loop.md step 7 and the action table (`#318556`, 4.55:1 vs 4.5:1, approval `color-r2`); `contrast` reproduces 4.27:1 and 4.55:1; separate "Record and verdict" paragraphs for transparency and palette. Swatch export match is prose only, no script check.
- note: plan Verify gate (selftest with failing control; ledger selftest only if the ledger changes; check-packaging and diff --check): met. mark_alpha selftest exit 0 and goes red under two scratch mutations; guidelines_ledger.py is not in the diff, so its selftest was not required; check-packaging.py and `git diff --check` exit 0.
- note: source #283 and #285 checkboxes: all met by the sections above, with the caveat that observed alpha tables in the doc come from generated Fernwork fixtures (`mark_alpha.py example`), not real drawn exports, which is consistent with the synthetic-example rule.
- note: confirmation 1: plugins/brand-design/scripts/mark_alpha.py imports only os, re, struct, sys, tempfile, xml.etree.ElementTree and zlib (lines 37-43); `grep -i rsi` finds nothing; `git diff --name-only 88e6e24..HEAD` lists no path outside plugins/brand-design/.
- note: confirmation 2: "Fernwork" is labelled synthetic in the base-sha the-loop.md line 63 ("synthetic brand Fernwork") and again at line 92; it is an invented fixture name. A trademark search was not run, so "not a real product" rests on the repo's own synthetic label.

## T-1099: handoff-format: multi-target release maintenance example (2026-12-18)

- note: SKILL.md:208 trim checked against base 20409e1d4: the rule (a plan step never says "the next" ADR number; it names a number picked from every worktree and the integration branch, or names the repository's allocator) and the pointer to `references/numbered-records.md` are both kept. Only the collision rationale sentence is dropped, and `numbered-records.md` still holds it. Size is 17,998 chars against SKILL_LIMIT 18000 (`scripts/check-packaging.py:9`; base was 17,979), and check-packaging passes. No rule was lost.
- note: The example links `checking-rules/references/release-artifact.md` (`multi-target-release.md:7`) and cites it only by section number (lines 28, 33, 60, 63: sections 1, 2.3 to 2.5, 5). It restates no steps of that procedure, so it does not copy it. Lines 60 and 63 add one-clause observations about the fixture's behaviour.
- note: plan gate, compact handoff under existing headings (Goal, Context, Constraints) mapping source, generated outputs, freshness check, package, install entry and visible action per target, linking the owning docs, plus a README-only single-target counterpart: met (`multi-target-release.md`, lines 16 to 45).
- note: plan gate, reproducible synthetic fixture linked from the example, with the drift check before regeneration, membership and hash checks against release inputs, and manifest version and entry checks: met. I ran `release-fixture.py init`, then check-generated, pack, verify and install. Revision 5588376 and the cli and web hashes match the page.
- note: plan gate, separate empty destinations outside the source tree, loaded path and visible version or build ID recorded, native and manual checks listed: met. Observed `demo-cli 1.2.0 loaded from $DEST/demo_cli.py` and `DEMO_BUILD 1.2.0+3d177b16 loaded $DEST/ui.js`. The page lists the real-browser and per-OS CLI checks as still open and marks the installs as simulated.
- note: plan gate, stale output stops delivery and restore passes: met. A stale `web/ui.js` makes `check-generated` exit 1 ("web/ui.js is stale"). Skipping it lets pack and verify pass and the install loads `DEMO_BUILD 1.1.0+057f2a92`. After the reset, check-generated is ok again.
- note: plan gate, missing install entry names the failing check: met. `verify web` exits 1 with "manifest: entry index.html is not in the archive", and verify is ok again after the reset and repack.
- note: plan gate, verification commands: met. steps.py selftest PASS, check.sh --changed ok, prompt_lint 0 errors, check-packaging PASS, and `git diff 20409e1d4 HEAD --check` exits 0.
- note: Nothing was checked for the ownership-coordination comment or the "check current ownership" step, and the maintainer's other plan gates were all read from the issue comment above.
- note: No `(red)` criteria are present, so there was no red-checkpoint deviation to check.

## T-1108: brand-methodology-rules: specialist drawing, territories and rollout (2026-12-18)

- note: the red-checkpoint deviations command printed no `process deviation:` lines; the criteria are doc and gate checks with no `(red)` item.
- note: plan gate, three independent verdicts (#282, #284, #287): met as structure only. Each practice has its own labelled section in team-operations-by-phase.md; no separate review of any of them was performed (the docs describe the sub-council review, none was run).
- note: plan gate, small-size defect and correction shown: met. team-operations-by-phase.md "The recorded defect" (0.6 px counter at 16 px 1x, drawing change, proofs `mark-r2-A-v1` and `mark-r2-B-v1`, what the proof shows and does not show) and "An intentional optical correction" (`baseline-overshoot`). The proofs are described, not rendered.
- note: plan gate, second maker's application: partly met. The second-maker test is specified and an example record is labelled "synthetic, for illustration"; no second maker ran it, and no editable source file (`fernwork-territory-select.svg`) exists in the repo.
- note: plan gate, rollout table: met. Five rows (compact header, favicon, distributed asset, docs example, archive) with master, treatment, verification, owner, result; outstanding-surfaces table has owners and review dates; revised decision reopens only affected rows.
- note: plan gate, seeded duplicate header mark and stale packaged asset must fail while the historical mark stays unchanged: documented only, not observed. The rollout table records "fail, duplicated mark", "fail, stale active asset" and "kept, documented historical exception" as illustrative results; no seeded files, packaged-byte comparison or failing run exists. The only runs I observed are the ledger `coverage` behavior on a synthetic ledger (verified, then stale after `mark-r2` supersedes `mark-r1`) and the two repo checks. The plan's own wording asks to record unperformed review, and the doc does not say the seeding was unrun.
- note: plan gate, #298 cross-check: not met as written. The plan says to flag the final cross-check as pending while #298 is open; the doc names `mark-r1-B-v2` from the-loop.md's worked round and carries no pending flag.
- note: plan gate, #250 output densities and #270 package check: met. Display size by density output table (16 px 1x/2x, 32 px 1x/2x) cites ui-geometry "Exporting by display size and density" (equations.md:460); rollout checks rendered and packaged bytes, unpacking before any rebuild, citing the sdlc checking-rules skill (checking-rules/SKILL.md:65).
- note: plan gate, plugin AGENTS.md records the local change: met (plugins/brand-design/AGENTS.md, T-1108 line). Ledger selftest: not required, no script under plugins/brand-design/scripts changed.
- note: plan gate, repository-root checks: met (`python3 scripts/check-packaging.py` and `git diff --check` pass; no `.name-map*` file opened).

## T-1103: context-fog-of-war: avoidable reads of generated bundles (2026-12-18)

- note: `redck.py deviations` printed no process deviation lines for this task.
- note: Fixtures are synthetic, and the report carries no raw content (test_missing_telemetry_and_payload_never_reach_the_report checks this).
- note: plan gate Verify, missing telemetry and marker: met. Observed CLI run (`generated_reads.py --data`) on the typography trace with all four measures null and a synthetic marker in `content` and `excerpt` on every read: exit 0, marker count 0 in the report, `"value": 0` count 0, all four measures `value: null, status: unavailable`, finding still raised on cited order and class only.
- note: plan gate 1, classify with provenance and confidence, unknown on missing or conflicting evidence: met. scripts/generated_reads.py:classify returns basis and confidence; test_classes_need_evidence_and_conflicts_stay_unknown passes.
- note: plan gate 2, two traces, ambiguous and truncated controls, exactly one flag: met. Observed: typography-edit 1 finding, package-inspection 0 findings (e2 kept), ambiguous intent (null) 0 findings with 1 gap, truncated e2 listed in truncatedReads.
- note: plan gate 3, 600+200 yields 800 once, measures separate, partial and unavailable labelled, ids and counts only: met. Observed returnedBytes 800 against fileBytes 138000; truncated run gives 800 `partial-lower-bound`; submittedTokens null `unavailable`.
- note: plan gate 4 replay with fixed task, revision and check: met. test_direct_route_replay_keeps_the_check passes (800 against 0 bytes, same check pass; changed revision refuses).
- note: plan gate 4, "if automating, extend scripts/diagnostics.py with tests in tests/test_diagnostics.py" and "analysis in hydration": partly met. The check is a standalone script (references/generated-reads.md says it is not wired into hydration or diagnostics.py) with its own test file; the plan's wording was conditional, and diagnostics.md links to it. The existing excerpt handling in diagnostics.py was not exercised by this check.
- note: plan gate, updates log and plugins/context/AGENTS.md row: met. Both changed in the diff (AGENTS.md row names T-1103 files, updates-log/CHANGELOG.md and a dated changelog added).
- note: plan gate, shorter route shows same result and unverified items reported: met for the recorded fixture check; the correctness check result is recorded in the run record, not measured by the script (stated in the reference).

## T-1109: brand-rubrics: unmeasured recognition apart from failed tests (2026-12-18)

- decide: plugins/brand-design/skills/brand-rubrics/references/rubric-visual-identity.md (evidence-gap row): the review date 2026-08-14 is earlier than today (2026-12-18); note: harmless in a synthetic example but a future date reads cleaner. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 1 (separate craft, coherence, acquired recognition; four-field record; D3 defensibility and unrelated caps kept): met. rubric-visual-identity.md § Recognition evidence table (three kinds of evidence) and the four-field list (audience, stimulus, criterion, observed result); D3 defensibility stays a separate check under every condition; anti-pattern caps (D1 <= 2, D1 <= 3, D2 <= 3, D3 <= 2, D4 <= 2) unchanged in the diff apart from the D1 <= 3 line's wording. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 2 (unmeasured: denominator, summary, no cap, no credit; observed failure keeps rule; positive credit limited): met. Denominator stays 5 and an unmeasured part is neither dropped nor zeroed (rubric § In a score and a summary; evaluation-posture.md § Unmeasured evidence); positive credit limited to the stimulus, audience and criterion tested. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 3 (one synthetic identity, three columns, scores, caps, calculation, rationale, summary): met. Fernwork table has all six rows per column; only the recognition record row varies, and the line after the table states every score change traces to it. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 4 (wordmark removed on two applications, research still needed, reviewer impression apart from audience result): met. Coherence table over documentation header and printed signage, "Reviewer result" versus "Audience result: unmeasured", and a named study plus an evidence-gap row with owner and review date. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 5 (the two wrong readings): met. The example names "An automatic failure" (scoring 2 or zero for no study) and "Assumed recognition" (5 on reviewer impression); the no-study column gives 4/5, which is neither. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 6 (a documented negative still triggers the cap): met. rubric lines 19 and 39 ("Documented negative result -> cap at 2") and the Documented negative status ("hard-test cap applies ... whatever the reviewer evidence says"); the negative column scores D1 and D3 at 2/5 from reviewer evidence 4. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 7 (calibration fixtures for D1 or D3, selftest): met. None read D1 or D3; selftest OK anyway. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 8 (AGENTS.md divergence recorded; synthetic names; .name-map* unopened): met. plugins/brand-design/AGENTS.md gains the T-1109 line; no real brand names added; no .name-map* file read. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 9 (build report with failing control): partly met. No builder report sits in the artifacts dir (only the dispatch files), so no reproduction steps or failing control are recorded; my own base-versus-now count (unmeasured 0 before, 13 and 7 after) is the only control seen. -> T-1109 (record only; triaged 2026-12-19, no action)
- decide: plan gate 10 (evidence terms consistent with rollout review #299): partly met. The evidence-gap row (owner, state, review date) mirrors Phase 4 § Rollout of `team-operations-by-phase.md` as the diff cites it; #299 has not landed, so the match to its final terms cannot be confirmed. -> T-1109 (record only; triaged 2026-12-19, no action)

## T-1104: system-atlas: capability maturity and simulated execution (2026-12-18)

- decide: plugins/context/skills/system-atlas/references/capability-maturity.md:79-87: decide: the example mermaid diagram breaks the skill's own `references/mermaid-rules.md`. Rule 5 says a dashed edge means dispatch, but dashed edges carry maturity (C4, C5, C6). Rule 2 wants a verb on every edge, but `U --> C1`, `U --> C3` and `U -.-> C4` are unlabeled and `"removed in 2.0"` is not an action. The tags carry the state, so the monochrome rule holds, but the example is a diagram that `anti-patterns` and rules 2 and 5 would reject. Consider solid edges with verb labels such as `"saves"`, `"exports"`, `"tries"`. -> T-1141 (fixed)
- decide: plugins/context/skills/system-atlas/references/capability-maturity.md:99-105: note: the removed-evidence "after" row cites `test/save.test.js`, which the inventory above never lists. It is plausible as new evidence for the downgrade but not shown in the example's input. -> T-1141
- decide: plan gate 1 (maturity apart from execution, substituted behavior named, intended vs observed kept): met. capability-maturity.md:11-22 splits the two axes and keeps the intended/observed label; C1 and C3 name `demo/memstore.js` and `demo/fake-print.js` as what each substitutes, and C3 says native page layout is unverified. The plan's "what the demo exercised" is only partly explicit (stated for C1 and C3 in the Path 2 cell, not as a labelled field). -> T-1104 (record only; triaged 2026-12-19, no action)
- decide: plan gate 2 (six-case synthetic inventory with independent evidence, gaps recorded): met. C1 to C6 each have two paths; the missing-evidence and stale-reference gaps are written as findings (lines 112-124). -> T-1104 (record only; triaged 2026-12-19, no action)
- decide: plan gate 3 (stable IDs across views, short tags with a key, monochrome inspection, no renderer change): partly met. IDs and bracket tags carry through inventory, diagram and findings, and the key table is there. No renderer file changed. No monochrome inspection was run: nobody rendered the diagram or the page with color removed, and no builder report records one. Lines 126-130 only tell the reader to do it. The tags are text, so the property is plausible but unobserved. -> T-1104 (record only; triaged 2026-12-19, no action)
- decide: plan gate 4 (remove release proof, recompute, restore, separate stale case, AGENTS row): partly met. The AGENTS.md row is done. The remove-and-restore proof and the stale-reference case are documented as a worked narrative only. Nothing was executed: no fixture, no script and no page was built, so "zero remaining shipped claims" and "claim returns when proof is restored" were not observed. Restoration is one sentence (line 110) with no restored-state view. The stale case is a worked example with a `git log a1b2c3d..HEAD` hint but was not run against any tree. -> T-1104 (record only; triaged 2026-12-19, no action)
- decide: plan verify (compare views by ID before and after; monochrome and stale results reported separately from renderer tests): not met as an executed check. The before/after table covers C1 only (inventory, diagram, findings), and the renderer test does not cover this reference. The handoff criteria, which decide the verdict, ask only for the documented example, so this is a note and not a fail. -> T-1104 (record only; triaged 2026-12-19, no action)

## T-1114: dev-tools: browser-extension-verify skill (2026-12-18)

- note: `plugins/dev-tools/skills/app-as-cli/SKILL.md:3` NOT neighbours by skill id, confirmed for all five shortened descriptions: the four ids named before the ticket (4ce7d274b) are all at HEAD, `context:generative-systems` and `dev-tools:author-cross-harness-plugins` in `app-as-cli`, `schedule` and `context:context-system` in `claude-code-projects`; `author-cross-harness-plugins`, `git-bare-repo-setup` and `skill-report-card` named no neighbour skill before or after.
- decide: `plugins/dev-tools/skills/app-as-cli/SKILL.md:3` main trigger phrases, not confirmed as asked. Of the five quoted `Use for` triggers before the ticket, three are kept verbatim and two are no longer quoted: "audit for a command kernel" (its words audit, command and kernel remain in the first sentence) and, at `plugins/dev-tools/skills/claude-code-projects/SKILL.md:3`, "set up this repo for cloud sessions" (the first sentence now starts "Set up a repo for Claude Code cloud sessions"). I compared quoted phrases only; unquoted wording also went ("handoff prompt" in `claude-code-projects`, "(one per branch)" in `git-bare-repo-setup`, "goals" in `skill-report-card`). Restoring the `app-as-cli` quote costs 30 characters and brings the total to 1999. -> T-1144
- note: plan gates on issue #305 are read here as the header line and the `### Verify` requirements of the implementation plan (the last comment) plus the two additional acceptance checks of the coordination comment; the repository defines no "plan gate" term (`git grep -i 'plan gate' -- plugins/sdlc docs/references .sdlc` is empty). One line each follows.
- note: plan gate "Independent verification required", met: `.sdlc/runtime/tasks/1114-browser-extension-verify-skill/runs.jsonl` records both solo runs on opus, and `verifier-L3-2.dispatch.json` sets this run to fable with `shared_with_builder: false`.
- note: plan gate "Run the example in a real browser and record its exact command", met: `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs:264` prints `command:` first; my run printed `command: node scripts/verify.mjs <scratch>/pw` and `browser: Chromium 160.0.8195.19`, and the solo report has the same command at line 9.
- note: plan gate "Show that the DPR-based crop fails and the measured crop passes", met: `plugins/dev-tools/skills/browser-extension-verify/references/evidence-record.md:37` records it and my run reproduced it (`dprCrop` wrong, `measuredCrop` ok under emulated scale only; both ok with `--force-device-scale-factor=2`).
- note: plan gate "Separate pre-granted access, simulated denial and an actual permission prompt", met as three separate lines: `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs:225` (`clipboardPregranted: ok`), `:237` (`clipboardDenied: ok: simulated with CDP Browser.setPermission denied`) and `:239` (`nativePrompt: unverified`, with the outstanding manual step). No run raises the actual prompt.
- note: plan gate "If unavailable, print a skip reason and the outstanding command. Leave that runtime claim unverified", met: `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs:39` to 44; the no-argument run printed `skip:`, `outstanding:` and `runtime: unverified (no browser run was recorded)` and exited 0.
- decide: plan gate "Keep the combined dev-tools descriptions under 2,000 characters and leave room for #306", half met: the total is 1969 (criterion #3), which leaves 30 usable characters. #306 is T-1115 `embedded-app-verify` (`docs/work/.1115-embedded-app-verify-skill/handoff.md`); its description cannot fit without more trims or a budget change, and this handoff's Context already says 33 free characters cannot hold a new one. -> T-1144 (budget raised to 2,200)
- note: plan gate, the command block (`inventory`, `check-packaging.py`, `git diff --check` under `set -e`), met: each command exits 0 (criteria #3 and #5). I ran them one at a time with `--out` under the scratch dir, not as the `mktemp` block.
- note: plan gate "Record the command, failing control, passing result and any unverified behavior for each source issue", met in the solo report (`.sdlc/runtime/tasks/1114-browser-extension-verify-skill/1114-solo-L3.md:9` the command, the wrong DPR crop and the passing result; lines 17 to 21 each #289 and #305 check with the simulated toolbar and the unverified native prompt named). The handoff has no `## Outcome` yet.
- note: plan gate "Preserve the ticket's existing acceptance criteria", met: a `diff` of the criteria section at 4ce7d274b against `docs/work/1114-browser-extension-verify-skill/handoff.md` shows one added line, the `selftest` bullet; the four original bullets are unchanged.
- note: added check 1 (real browser; command, browser version, loaded build, viewport, reported scale, decoded bitmap; wrong DPR crop and correct measured crop), met: my run printed `build: Synthetic Crop Export 1.0.0 sha256:159fef99153f2361`, `viewport: 1000x650 CSS px`, `reportedScale: 2`, `bitmap: 1000x650` and both crops (criterion #2).
- decide: added check 2 (skip reported as unverified; outstanding command and environment; runtime coverage only from a recorded run; native prompt apart from simulated checks), partly met: `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs:40` to 42 print the skip reason, the outstanding command and `runtime: unverified`, and `SKILL.md:90` says to claim runtime coverage only from a recorded run, but the skip output has no line that states the environment it ran in (three lines are all it prints). -> T-1114 (record only; triaged 2026-12-19, no action)
- note: `plugins/dev-tools/skills/browser-extension-verify/SKILL.md:95` names `sdlc:checking-rules` and `sdlc:checks-that-bite` with their reference files by name, with no cross-plugin link; both files exist (`release-artifact.md` from T-1095, 65c5df250; `simulated-vs-native.md` from T-1096, 04846e1ea).
- note: `plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs:180` the toolbar step is CDP `Extensions.triggerAction`; the run prints `toolbar: simulated: ... (the toolbar button itself is not clicked)`. No run observes a click on the toolbar button.
- note: `scripts/context_review.py:361` `inventory` returns 0 whatever the dev-tools total is (it exited 0 at 2162 in my earlier control), and no other command enforces the 2,000 limit.
- note: `scripts/context_review_probes.json:1546` routing is unmeasured: no `context_review.py probe` run exists for the three new probes or the five reworded descriptions; the selftest checks ids, counts and sets, not where a request routes. The near-miss request names no extension and no verification, so it tests the neighbour's own routing more than the NOT clause of `browser-extension-verify`.
- note: `scripts/context_review_probes.json:2` the `about` line says the probes were written on 2026-12-17 from each description as it stood at commit 31424f46a; the three probes added here and five dev-tools descriptions are newer than that.

## T-1112: closed-loop-run: portable offline deliverable example (2026-12-18)

- note: Plan gate 1 (V0/V1/V2 identity, hashes, local refs, fragments, neighbor, what still passes because the dev tree exists): met. verification-ladder.md V0 block (entry, declared list, revision r-0007, sha256 prefixes) and the ladder table's last column. Hashes are shown for only two files, the rest elided with "...".
- note: Plan gate 2 (V3: declared files only to an unrelated temp folder, checkout untouched, re-hash, fresh context, network off, file:// entry, URL and frame-load log, resolve against the root, flag outside reads, "network off does not block file://"): met. All are in the V3 row. I confirmed the last point by running it: an offline context loaded an absolute file:// script.
- note: Plan gate 3 (V4 links, fragments, embedded views, styles and scripts under narrow and dark; V5 downloaded bytes with sample ID and values): met on paper. V5 asserts the filename and body `{"id":"S-0042","values":[3,5,8],...}` and says an event alone proves nothing. I reproduced the V5 bytes on the good build. I did not re-run the 320 px or dark-viewer checks, so the V4 "pass" cells are the builder's claim.
- note: Plan gate 4 (two independent faults, first catching level, why earlier levels missed, second fails the location check even when the file loads, restore and rerun): met. I injected both faults in a scratch bundle (headless Chromium, offline context). Missing asset: 1 failed request, picker never filled, no download. Absolute checkout path: 0 failed requests, 1 request outside the delivery root, and the download was still correct. The location check goes red while the source file still loads, as the plan requires. The good build had an empty outside list, which is the negative control. The doc's closing sentence on restoring and rerunning is the builder's claim; I reran only the good build, not a restore step.
- note: Plan gate 5 (compact table of expected and observed by level, identity, download assertion, outstanding host checks): partly met. The observed table, identity block, download assertion and outstanding-host-checks list are present. There is no separate expected column, so expected outcomes are implicit in the ladder table's "can still pass" column.
- note: Plan gate 6 (label illustrative traces explicitly): partly met. The bundle is declared synthetic. The `file:///tmp/deliver-X/...` request in fault 1 is an illustrative path that is not labelled as such. The "Observed" table is attributed to a scratch project that is not preserved.
- note: Plan gate 7 (offline claims only for the browser and artifact exercised): met. The closing paragraph says it "claims offline behavior for that one engine and that artifact only" and lists WebKit, Firefox, the real viewer, a real dark host, the download folder and odd paths as outstanding. The tool versions (Chrome for Testing 161, Playwright 1.66) are unverified by me. I ran a different local Chromium and got matching outcomes.
- note: Plan gate 8 (build report with reproduction steps, failing control, passing result): not met. The artifacts dir holds no builder report, only dispatch metadata. The doc's Observed table is the only record of the builder's runs. The handoff criteria do not require a report, so this does not change the verdict.

## T-1123: context-system: refresh generated index inventories (2026-12-18)

- note: plugins/context/skills/context-system/tests/test_lean_profile.py:80 has two blank lines before `def refresh` inside the class (style only).
- note: plan gate 1 (stdlib, Python 3.9+, glob relative to index dir, files only, sorted POSIX, no generators run): met. scripts/refresh_inventory.py uses only argparse, re, sys, pathlib; `rows()` filters `p.is_file()` and sorts `as_posix()`; rejects absolute and `..` globs.
- note: plan gate 2 (delimiters in both fixture indexes, authored text outside, sibling design/INDEX.md untouched, authored and malformed refused): met. The diff shows markers in design/INVENTORY.md and regression/INDEX.md only; test_refresh_refuses_authored_and_malformed_indexes passes (exit 2, bytes unchanged); the sibling index is asserted byte-identical.
- note: plan gate 3 (replace only between delimiters, keep line endings and final newline, clean run exits 0 unwritten, stale --check exits 1 naming file and repair command, writes nothing): met. Observed run on a fixture copy: new.svg added, `--check` exit 1 with the repair line; refresh exit 0 "refreshed"; recheck exit 0 "fresh"; `diff` before vs after shows exactly one added line (`> - [new.svg](icons/new.svg)`). test_refresh_keeps_crlf_line_endings passes.
- note: plan gate 4 (document in SKILL.md Tools table, entry-files.md index roles, AGENTS.md row): met. SKILL.md:91 Tools row, entry-files.md Refresh bullet and Checked-by cell, plugins/context/AGENTS.md context-system row (T-1123).
- note: plan gate 5 (verify list: stale, unchanged snapshot, one sorted new link, identical sides, sibling unchanged, idempotent, removal drops row, refusal cases, keep the independent source-set comparison): met. All asserted in test_refresh_rewrites_only_the_generated_block and the refusal test; test_every_index_declares_its_role_and_generated_lists_match_their_source still present (line 67) and green.
- note: plan gate 6 (root-run captured check, refresh and recheck with exit codes and byte comparisons in the result): partly met. The three commands pass when I run them and the tests assert exit codes and bytes, but the artifacts dir holds no builder report with captured command output, so the builder's capture is not on record. I observed it myself (see gate 3).
- note: #277 note check 1 (add a source file, freshness check fails) and check 2 (refresh, authored text byte for byte, new entry, check passes): met by the observed run above and the test.
- note: #266 refresh check (preserve authored explanations, detect out-of-date listing): met. The authored sentence in INVENTORY.md and regression/INDEX.md sits outside the block and survives; repositories with their own generator are unaffected (undeclared and authored indexes are refused, not rewritten).
- note: profile.json re-hash: only two sha256 values moved, SKILL.md (entry) and references/routing/entry-files.md; the fixture files are not hashed in the profile. `refresh_profile.py --root . --profile profile.json --check` reports 0 stale hashes.

## T-1113: port-zombie-sweep: owned lifecycle for disposable servers (2026-12-18)

- decide: plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py:70: note: removing only the `srv.server_close` callback does not turn any check red, because the unreferenced server is garbage collected and its socket closes. The listener checks bite only when the shutdown and close teardown are both gone. Acceptable for an example. -> T-1113 (record only; triaged 2026-12-19, no action)
- decide: The process deviation check (redck.py deviations) printed no lines for this build. -> T-1113 (record only; triaged 2026-12-19, no action)
- note: plan gate (issue 304 comment) "separate harness owns a long-running control, two fixtures on 127.0.0.1 port 0, assigned addresses captured, ready only after marker returns": met. owned_servers.py:69,110 bind ("127.0.0.1", 0) and no other bind exists; run printed distinct ports and markers (60975/alpha-fe8bee3f, 60977/beta-3a9e8091).
- note: plan gate "cleanup at acquisition, single teardown path, bounded waits, no wait on a serve loop that never started": met. ExitStack callbacks at owned_servers.py:70-77; startup-error case ran with the bound-but-never-served socket and passed with 0 listeners left; WAIT bounds every wait.
- note: plan gate "subprocess keeps handle, run id, endpoint; abrupt-exit reap explained; uncertain survivors reported": met. Run printed `REVIEW survivor pid ... ownership unclear, left alone`, and the reference documents what cannot be guaranteed.
- note: plan gate "probe control throughout, including after the read-only sweep; release control only after survival assertions; evidence limited to test endpoints": met. `sweep-read-only` PASS (saw control, not suggested, control answers), then `control-released` printed last; lsof is only run on ports this run created.
- note: plan gate "swap expected markers to show open port alone gives a false positive": met. `swapped-markers` PASS.
- note: plan gate "all four exits leave zero owned listeners, control responsive": met. success, failure, startup-error, cancellation each PASS with `owned listeners left 0 ... control answers`.
- note: plan gate "report unsupported sweep checks separately; report reproduction steps, expected/observed, and anything left unverified": partly met. owned-lifecycle.md gives the run command and per-check table but states nothing as unsupported or unverified (for example the sweep tags such as cwd-gone and orphan are not exercised, and pid reuse is only prose); the handoff Outcome or PR body should carry that.
- note: maintainer safety check, bind: met. Only `("127.0.0.1", 0)` binds appear (owned_servers.py:69,110); no 0.0.0.0 anywhere.
- note: maintainer safety check, signals: met. Signals go only to Popen children the script started (stop_child terminate/kill at :99-103, owner.kill at :227) and to the recorded process group of the orphan the script's own owner spawned, and only after the record's marker matches the live endpoint (:245). The residual risk, pid reuse for a recorded pgid, is stated in the reference. Nothing is signalled by port, name or sweep output.
- note: maintainer safety check, sweep.py: met. `git diff 8733f62 HEAD -- scripts/sweep.py` is empty; sweep.py only runs read commands (docstring "Read-only, kills nothing"), and `--kill-list` merely prints PIDs.
- note: source issue 295 acceptance checks (four): met by the same evidence as criteria 1 and 2 above.

## T-1130: sdlc references: one badge-01 definition and resource-budget pointer (2026-12-18)

- note: plan gate 1 (one shared badge-01) met: pipeline-fidelity.md:7-11 defines frame plus three children as four new objects; minimum-outcome.md:8-10, empty-success.md:8-9 (F4 "3-child source"), resource-budgets.md:12, contract-compatibility.md:55 and :82 (padded label mutation kept) agree.
- note: plan gate 2 (separate Undo variant) met: simulated-vs-native.md:8-9,30,44,59 use badge-04 with six objects (group, outline, four text layers); pipeline-fidelity.md:11-13 now says it is a different item; no "same item" sentence remains (git grep empty).
- note: plan gate 2 rollback counts met: rollback-retry.md:31 create 3 fails leaves two objects (frame, outline), :32 failed select after all four creates removes four, :40-41 report "create 3 of 4 ... removed 1 of 2", :55 retry frame holds three children; note/logo and star.svg preserved (:55-58).
- note: plan gate 3 (resource-limits pointer) met: minimum-outcome.md:136-142 names "Resource budgets (synthetic)" (exists at contract-compatibility.md:51) and resource-budgets.md via ${CLAUDE_PLUGIN_ROOT}, and states budget rejection precedes the usefulness check.
- note: plan Verify commands met: check.sh --changed, check-packaging.py and git diff --check green (see #3).

## T-1125: make-brand-guidelines: calibration replay runs from the plugin tree (2026-12-18)

- note: issue #324 plan Build 1 (resolve one pair relative to the file, bin/ preferred, no cwd/PATH): met. Evidence: replay.py resolve_tools(); asset run from /tmp exits 0.
- note: plan Build 2 (incomplete or missing layout exits nonzero with one line before any subprocess, no mixing): met. Evidence: scratch copy with bin/ holding only guidelines-ledger printed one line `... bin is missing corpus-provenance; it needs both ...`, exit 2, no cascade, no fallback to the present scripts/.
- note: plan Build 3 (README describes both layouts and the command; standalone selftest independent; no embedded-ledger redirect): met. Evidence: assets/calibration/README.md diff; replay.py still reads meridian.ledger.json beside it.
- note: plan Verify (subprocess from unrelated cwd, bin/ precedence, removed tool, invalidated ledger fixture, temp outside tree, simulated vs real stamp stated): met. Evidence: calibration_replay.py asset_checks(); my own scratch copy with `created` deleted printed `ledger does not validate: - ledger missing created`; README says simulated layouts, no real stamp.
- note: plan gate commands (replay.py and selftest from plugins/brand-design, check-packaging, git diff --check): met, all exit 0.

## T-1124: fill-worksheet: hold answers for revised fields (2026-12-18)

- note: plugins/design/AGENTS.md fill-worksheet row ends "of issue #323 (T-1124)", an awkward phrase; wording only.
- note: plan gate same URL and context: met. scripts/check.mjs:87-93 `rebuild` rewrites the same file path and `p.reload()` runs in the same context (check.mjs:309); asset edits are kept because the same edited `a` closure is reused. Storage is not empty: each strict case first asserts the unchanged reload restored both answers (check.mjs:196-198), and the neighbour still restores after the rebuild (`y.choice === 'opt:contract'`), which an empty store could not give.
- note: plan gate old answer must leak in the control, not a page error or timeout: met. Run in chromium and webkit (71 ok, exit 0): the controls for relabel, changed option text, legacy draft and rounds report `(saw: leaked)`; the explicit-revision control reports `(saw: held)`, its expected observation (the control makes the label hash win, so an answer that should survive a relabel is held). check.mjs:321-322 marks a page error, timeout or throw in a strict control BAD; none appeared (0 `page error` or `timed out` lines). In my separate fix-reverted run, the relabel case reports `(saw: leaked)`; the explicit-revision case there reported `timed out`, because the reverted page has no `data-revision`, and that is the reverted-fix run, not a control.
- note: plan gate build 1 (optional nonempty `revision` in schema, fallback hash of kind, label and sorted option ids and values, shown as fieldset `data-revision`, saved with answer, keys unchanged): met. Schema diff adds `revision`; SKILL.md Field revisions section; strict cases compare `data-revision`.
- note: plan gate build 2 (partition before first summary/render/export; held across reloads and saves; zero in counts, preview and JSON; records flags and overall kept; feedback schema still validates): met. The relabel case checks the summary line `1 of 7 open fields answered`, preview, `j.entries.length === 1`, `validate(FEEDBACK, j)` and a second reload.
- note: plan gate build 3 (keyboard-accessible notice with Recover and Discard, old option text saved, fresh choice for a changed option, revalidation, Clear scoped to this round): met. Cases for option text, Recover focus return, Discard and rounds pass in both engines.
- note: plan gate build 4 (SKILL.md and plugin AGENTS.md row): met. Both diffs read.
- note: plan gate verify (changed option under same id, explicit revision, legacy draft, recover, discard, second reload, rounds, clearing; control bypasses only the revision comparison): met. Control for the relabel case edits only `const same = s.revision === REV.get(k)` to `const same = true`.
- note: plan gate commands: met. check.mjs both engines exit 0; design gate, packaging and `git diff --check` exit 0. The design gate ran 0 checks (check.mjs is a listed skip), so the browser run above is the evidence. T-1120's design browser gate was not run.

## T-1120: ui-kit-inspector: token documentation inventory check (2026-12-18)

- note: the ui-geometry link alone satisfies the handoff (criterion #2 reads "ui-geometry or ui-colors"). ui-colors/SKILL.md is 17945 of 18000 characters, so it carries no link; #311 asks for both, and making room in that synced skill is a separate ticket.
- note: check-jig.mjs after the browser.mjs split: the diff only moves CannotCheck, locate and loadPlaywright verbatim into scripts/browser.mjs and imports them. Run in the scratch project under gate_lock, check-jig.mjs on examples/minimal-system-jig/jig.html passes all 8 checks (load, markers, changeset, edit, refuse-base, refuse-from, round-trip, view). The fixtures run under gate_lock also gave "7 cases, 0 not as expected".
- note: the full scripts/check-design-browser.sh did not finish inside the 600 s foreground cap, so I stopped it and did not rely on it. The fixtures and the jig check were run individually as above.
- note: plan gate, authoritative scope (palette steps, aliases, theme overrides, exclusions): met. Output "16 declarations, 12 names in scope, 3 overridden in a theme, 1 excluded".
- note: plan gate, membership in both directions with duplicate rows kept: met. missing, duplicate and undeclared are separate checks, and the rows are not deduplicated.
- note: plan gate, mounted themes, copy and component usage: met. value is resolved in light and dark ("24 shown values"), copy asserts the exact var(--name) string, and usage perturbs the token and checks the component property follows it.
- note: plan gate, the paired defect with an unchanged total, and count-only shown to miss it: met. The missing-and-duplicate case reports "12 rows for 12 declared names: a count alone would pass".
- note: plan gate, removed token, wrong group, wrong value, wrong copy, hardcoded component, each from a clean copy: met. Each case fails exactly its expected id. The valid neighbour with a dark override, repeated samples and an exclusion passes.
- note: plan gate, link from inspector SKILL.md and from ui-colors or ui-geometry: met via ui-geometry. ui-colors is partly met (no room at its cap).
- note: plan gate, added to scripts/check-design-browser.sh beside the jig checks: met by diff (two runs, example page and --fixtures). The wrapper's overall run was not completed here.
- note: plan gate, retention marked in plugins/design/AGENTS.md: met by diff (ui-geometry row and the Checks paragraph).
- note: plan gate, check-design.sh, check-packaging.py and git diff --check: met. check-design.sh reported 26 checks, 0 failed.
- note: plan gate, check-design-browser.sh in full: not met in this run. The ticket's criteria do not name it; the builder reported 30 checks, 0 failed.

## T-1131: code-projects: validate only generated inventory rows (2026-12-18)

- note: no builder report file (builder-*.md) was present in the artifacts dir, so criterion 4's "record in the build report" was not independently checkable.
- note: plan gate step 1a (`-p test_context_profile.py` passes both regressions on both profiles, broken authored link by path and line): met. Run in lane: Ran 17, OK; `ERROR broken-route design/INVENTORY.md:<line>` asserted.
- note: plan gate step 1b (directory matching the glob, unmarked inventories, malformed markers covered; copied checker passes alone): met. The three cases are in InventoryBlock; the tests directory copied alone to scratch ran 17, OK (skipped=1, RealRefresh only).
- note: plan gate step 2a (full discovery passes, packaging and diff --check exit 0, before and after in the handoff): partly met. Discovery 17 OK, check-packaging PASS, diff --check 0; the new tests fail at the base checker (10 failures, 5 cases times 2 profiles) and pass on the lane. No builder report was present to confirm the before and after record.
- note: plan gate step 2b (Context `test_lean_profile.py` passes; integration case ran in the full checkout): met. Context run: Ran 8, OK. `RealRefresh ... ok` (not skipped) in the lane, skipped only when the tests dir is copied alone.

## T-1127: app-as-cli: verify stale targets and late replies (2026-12-18)

- note: plugins/dev-tools/skills/app-as-cli/scripts/stale_target_proof.py write() complete(): the write completion revision check (`node2["rev"] != b2["rev"]`) is not exercised by any case. A scratch copy with that check removed still ends "result: pass". language.md says "a write applies only if the revision is still the one it expected" at completion, so a case with a pending write and an outside change before release would pin it. Not a named criterion.
- note: all evidence here is a simulated host run (synthetic documents, in-memory tabs and frames); no installed browser host or frame message transport was exercised, and #305 and #306 stay open for that.
- note: own mutation (scratch copy, not in the repo): the read completion publishes into the mirror before the revision check, so a late read overwrites the newer result. The correct host then fails "out of order: newer state: the published result stays MARKER-V2" and "out of order: rejected read leaves selection unchanged", the run prints UNEXPECTED and exits 1, so a case catches it.
- note: faulty hosts fail different named assertions: rebind fails 15 (navigation, same selector new node, fresh-session replay, including "identity: the replacement node is untouched" and "identity: the recorded handle is stale_target (session)"); accept_stale fails 4, all in "out of order". The two sets are disjoint and the corrected host fails 0.
- note: plan gate Build 1 (A4 at dispatch checks session, document incarnation and node identity; pin revision for a read; write checks expected revision; completion rejects an obsolete read; own bump vs outside change): met. language.md lines 47-50 and the "Own or outside change" row; the write completion revision check is untested (see first note), so partly pinned by cases.
- note: plan gate Build 2 (stdlib host under scripts/, completion barriers not sleeps, same URL and same selector with distinct ids and markers, deletion, navigation, replacement, tab switch, out of order, tab switch changes only the bound tab): met. The script uses dispatch and release() barriers; tab_switch asserts the newly active tab's document is unchanged.
- note: plan gate Build 3 (slow read, newer write, snapshot, release, compare digests, undo stack and handle table; legitimate write kept; fresh session rejects recorded handle, explicit select mints new, ambiguous match stops): met. out_of_order and fresh_session_replay assert each; ambiguous select stops with count 2.
- note: plan gate Verify (correct host plus two isolated mutations, selector rebind touches the replacement, skipping completion revision check trips the newer-state assertion, exact failures reported, unrelated exception not a detection, labelled simulated): met. Observed in the run output above; the run header says "simulated host run", and an injected KeyError gave ERROR lines and "result: fail".
- note: plan gate commands (script, check-packaging.py, git diff --check): met, all exit 0.
- note: source #291 checkboxes: second of two same-URL documents (met, two_docs_same_url); deletion, navigation, same-selector node, tab change while pending (met, one case each); explicit stale outcome with unrelated state and undo intact and no late overwrite (met, digest comparison and out_of_order); when to re-select and replay never rebinding a live handle (met, language.md "Select again only when asked" and "Replay never reuses a live handle", fresh_session_replay), all in simulation only.

## T-1126: app-as-cli: verify recording privacy and safe replay (2026-12-18)

- decide: .sdlc/runtime/tasks/1126-app-as-cli-recording-proof has no builder-*.md and the ticket handoff has no `## Outcome`, so the "observed results" record for independent review lives only in the script's output and the replay.md bullet; write the Outcome with the commands and 37/37 result at close. -> T-1126 (record only; triaged 2026-12-19, no action)
- note: scripts/recording_proof.py:393 `check_scanner(tmp, check)` takes a `scratch` parameter that is never used.
- note: plan gate 1 (five policies, leaf paths resolved before any write, undeclared child inside an allowed object, a failure echoing an argument): met. resolve() runs before every write; `target.meta.private` is omitted; `open_file` and `fetch_preview` raise errors that echo inputs and are scrubbed to `{path}` and `{url}`.
- note: plan gate 2 (seven separate sinks, distinct markers, assertions on files before scanning, raw/URL/base64 incl. encoded payloads in structured fields, ids and sink names only): met. `read_sinks` raises on a missing or empty sink; my own plants were caught: url marker as quote_plus in the log (sink=log form=url), reason marker base64 in undo labels (sink=undo form=base64), nested marker double-base64 in history (sink=history form=decoded), binary preview base64 in export (sink=export form=base64). Each run printed ids and sinks, no values.
- note: plan gate 3 (fresh-session replay with tripwires for clipboard, recorded path and selection, stop naming the fixture, independent digest, exact export fields): met. Hand-written EXPECTED_STATE digest matches; a fill-from-live control trips the wire; export equals {format, width, height, count}.
- note: plan gate 4 (diagnostic-writer-only fault caught as the failed marker there and nowhere else, then removed and rerun green; missing file, empty export or exception counts as failure): met. `--leak-only` exits 1 with `leak marker=failed sink=diagnostics form=json`; the full run asserts the control hit set equals {("failed","diagnostics")}; clean rerun is 37/37.
- note: plan scope (recorder example and reference only, language.md and stale-target fixture left to #326): met. The diff touches recording_proof.py, replay.md and one AGENTS.md provenance row; language.md is untouched.
- note: plan command block (`python3 -B .../recording_proof.py`, check-packaging.py, git diff --check): met. All three exit 0 (run from the skill folder as the script's own usage states).
- note: issue #292 acceptance checks 1 to 4 (sentinels in nested arg, reason, failed command, URL, binary; export with only safe dimensions, format and count with unknown inputs omitted; missing-input steps non-replayable naming the fixture with no implicit live substitution; replay of a synthetic equivalent plus a diagnostic-leak control): met by the same runs. Unverified, and the replay.md line says so: a real app's recorder, compression or other encodings, and target identity on replay.
- note: no live reads: a `sys.addaudithook` run of the script showed file opens only for the script, stdlib and its own `recording-proof-` temp dir, with no subprocess, socket or exec events; the source has no clipboard, expanduser, environ or history access, and the only `open(` calls are on the temp sinks and the temp script.

## T-1132: code-projects: preserve undeclared layouts and local rules (2026-12-18)

- note: plan gate step 1, matrix passes (met): `python3 -B -m unittest discover -s plugins/code-projects/tests -p test_context_profile.py` is covered by the full run (24 OK); rows cover explicit lean and full, existing undeclared, empty new project, negated and quoted mentions, nearer override with sibling unchanged, conflicts at equal scope, broken route still failing.
- note: plan gate step 1, unchanged files on ambiguity and no duplicate fact after repeated setup (met): `test_conflicting_declarations_at_one_scope_ask_and_write_nothing` and `test_existing_undeclared_layout_keeps_one_discoverable_fact` pass; my own run of a standalone copy of the checker (outside the repo) on lean-repo plus a contradicting line exits 2 for both `--setup` and check, naming AGENTS.md:3 and AGENTS.md:12, with a before and after sha listing identical.
- note: plan gate, baseline failures recorded for both reproductions (met by my runs, build report absent): at base a48404b23 the undeclared repro proposes INDEX.md, CONTEXT.md, demo/INDEX.md, docs/INDEX.md and fails with 4 errors; the full repro prints `profile lean: nothing to create` and `PASS profile lean: 0 error(s)`. At the lane: `profile existing: nothing to create` PASS, and `profile full: would create tools/INDEX.md` FAIL with 1 error.
- note: plan gate step 2 (met): full suite 24 OK in the lane, `test_runs_without_the_context_plugin` ok, `RealRefresh` ok (not skipped), check-packaging PASS, `git diff --check` exit 0. A clean-checkout run was not done separately; the lane tree is clean and committed at 229ca8b2c.
- note: T-1131 inventory tests unchanged and passing (met): the only deleted lines in the test diff are the `copy(self, name)` signature (now `copy(self, name, label='')`, backward compatible); all 7 `InventoryBlock` tests and `RealRefresh` pass.
- note: "existing" defined as any root AGENTS.md, CLAUDE.md, CONTEXT.md or INDEX.md fits the issue (the repro's undeclared case has AGENTS.md; a CLAUDE.md-only root is tested to keep its layout and require only AGENTS.md). Edge: a repo with source and a README.md but no entry file is treated as new and gets the full layout; consistent with the documented default and the plan's "empty new project", but a judgement the maintainer may want to confirm.
- note: plugins/code-projects/tests/check_context.py `MENTION` and `NEGATED` word lists are heuristic (e.g. "example", "except"); a declaration sentence with those words before the profile name is read as a mention.
- note: no solo report exists in the artifacts dir, so the "record in the build report" clause of criterion 4 is unconfirmed.

## T-1133: architect: exercise resource budgets at both boundaries (2026-12-18)

- note: plugins/sdlc/skills/checks-that-bite/references/resource-budgets.md section 3: the example has one layer (root), so "every placement per layer" is asserted only for that layer; a multi-layer case is not exercised. Not named by a criterion as a separate case.
- note: the character-count form of R1 has no `--fault` mode and is documented as predicted; my scratch mutants confirm the plain run catches it on B2.
- note: plan gate (issue #333 step 1, plain run exits 0, both sides agree on codes and limits): met. Observed `ok: 21 cases, producer and consumer agree on code, limit and unit`; B2 consumer `parses=0`; A1 consumer `decodes=1` with 2 placements; A3 fails only R8 (one-bound-only fixture check, resource_budget_example.py:470-476); A4 consumer `decodes=0` at stage "after reading headers, before any decode buffer"; A4s asserts `ring-1` never committed (:461-462) and host equals the selection.
- note: plan gate (N1, D1, G1, A2, A5 covered; every rejection reports separate zero producer and consumer writes): met. All five appear in the plain run; each rejected line shows `file_writes=0` (producer) and `host_writes=0` (consumer) with `dest=unchanged`.
- note: plan gate (exact boundary pairs, independent expectations): met. Observed G1 1024 pass / G5 1025 reject (R5); A6 101 reject, with the R6 pass shown by the 10x10 star in A1/A7 and A5 at 110; A7 150 pass (decodes=2) / A8 151 reject (R7); B1 65,536 pass / B2 65,537 reject. EXPECTED (:166-189) is hand-written and not computed by the enforcing code.
- note: plan gate (existing output file left unchanged on reject): met. run_case seeds `{"earlier":"export"}` in each output path and compares sha256 before and after (:399-415); every rejected line shows `dest=unchanged`, while `premature-write` shows the file restored (file_changed and host_changed stay clean) yet 2 file writes and 2 host writes counted.
- note: plan gate (step 2 faults and self-test): met. I ran `--fault bytes-only`, `per-reference`, `late-bytes`, `premature-write`, `whole-document`, `decode-first` via `--self-test`; each prints its intended MISMATCH (A4 code; A1 code and use 200; B2 parses 0 vs 1; G2 file_writes 0 vs 2; A4s code; A4 decodes 0 vs 2) with the named neighbor clean. `--fault bytes-only` alone exits 1, an unknown fault exits 2. Corrected run 0 mismatches.
- note: plan gate (document commands and observed differences in both references; #327 rollback kept separate): met. Both references carry the commands, the observed red table and the "simulated host only, native unverified" statement; no retry or rollback logic was added.
- note: issue #313 (Met items: byte boundary and one over before parsing; root and depth counted one way, width and depth varied independently; shared asset decoded once with each placement counted; same fixtures at both sides; zero host writes on reject; Partly met: worked arithmetic, not a run): met now. These are executed and observed (B1/B2, N1/N2 vs D1/D2 isolated by one-bound-only, A1 one decode, A2/A3, 0 host writes), closing the "not an executed run" gap for the synthetic producer and host; native host stays predicted.
- note: layout fit, plugins/sdlc/AGENTS.md:11: fits. A skill ships what it needs in its own folder and reaches shared files through `${CLAUDE_PLUGIN_ROOT}/...`; the .py sits in architect/references/ and checks-that-bite names it by that path, with `check.py` item 42 green. A runnable script under references/ has precedent (handoff-format/references/release-fixture.py). The convention otherwise puts scripts in `skills/<name>/scripts/` (decompose, plan), so a placement under scripts/ would also fit; the plan named references/ explicitly.

## T-1128: checks-that-bite: verify rollback, recovery and retry (2026-12-18)

- note: no builder or solo report exists in the artifacts dir and the handoff has no `## Outcome` yet; criterion 4 was judged on the reference's Runnable proof section plus my own runs, so the Outcome (commands, results, failing control, unverified behavior) still needs writing at close.
- note: plugins/sdlc/skills/checks-that-bite/references/rollback-retry.md:86-88 (the Retry verdict blockquote) has a line over 100 columns after the edit; reflow.
- note: the proof's retry and negative-control rows execute in the default run, so `--no-cleanup` shows PASS on "Before the first write", "Recovery" and "Retry" (nothing to clean there); the reference names only the three failing rows, which matches.
- note: plan gate 1 (read #329 definition, four objects, fill is a property, placement counted apart from the asset, six-object Undo variant kept out): met. rollback_proof.py:9-13 and rollback-retry.md:7-11 give frame, outline, `label` reading `NEW`, `star.svg` placement; `grep -c badge-04` is 0 in both files and there is no "six" or "group"; counts match pipeline-fidelity.md:7-11 (120 x 32, fill, three children, four new objects, shared asset two other items reference, fixture ids 4 and 5).
- note: plan gate 2 (stdlib script in checks-that-bite/scripts, seeded prior layers, same-name user object, selected layer, other asset consumer; baseline recorded independently of cleanup; fresh copies; fail before first create, after two writes, during select after it changes): met. rollback_proof.py:36-52 seed, boundary() deep-copies a fresh seed per case, `Doc.select` assigns the selection before it raises, and diff() compares the whole baseline copy; stdlib only (`import copy, sys`).
- note: plan gate 3 (fail one deletion after partial cleanup, reported ids equal actual leftovers, recovery removes only the failed attempt's objects, baseline rechecked, retry under fresh attempt a2, one complete editable result, no duplicate asset, no residue): met. Run output "residual ids [7]; report names [7]", "Recovery: PASS (state equals baseline)" with the user `badge-01` (id 3) surviving, "Retry: PASS (badge-01 frames 1, attempt a2, children 3, a1 objects 0 ...)"; the script asserts `list(state['assets']) == ['star.svg']` and `editable` on the outline and text.
- note: plan gate 4 (cleanup disabled on midway: error-only passes, state check finds the two orphans): met. Default run prints "Negative control (midway, cleanup disabled): error-only PASS; state check FAIL (extra object id 6 (badge-01, attempt a1); extra object id 7 (outline, attempt a1))"; `--no-cleanup` run exits 1 with "Midway: FAIL ... extra object id 6 ... id 7" and "FAIL: Midway, During commit, Cleanup that fails".
- note: plan gate 5 (independent verdicts for all boundaries, failed cleanup, recovery, retry; explicitly simulated; command linked from the rollback reference without widening role-loaded skill text): met. One verdict line per case plus the banner "simulated in-memory document; native Undo is not exercised"; the link sits in rollback-retry.md "Runnable proof"; `git diff --stat 5057a20cf HEAD -- plugins/sdlc/skills/checks-that-bite/SKILL.md` is empty.
- note: plan gate 6 (build report with the actual command, output and control failures; proposed command block): partly met. I ran the full command block green (see criterion 5), but no builder or solo report with the output is in the artifacts dir or the handoff, so the record exists only in the reference's prose.

## T-1135: ui-colors: link to the rendered token inventory check (2026-12-19)

- note: no builder-*.md report was present in the artifacts dir; redck.py deviations printed no lines.
- note: plan gate 1 (link grep and target heading grep): met. ui-colors/SKILL.md:77 has `../ui-kit-inspector/SKILL.md#checking-a-token-reference`; `grep -nFx '## Checking a token reference'` finds ui-kit-inspector/SKILL.md:185, whose slug is `checking-a-token-reference` (check_links.py --fragments resolves it; the X-suffixed control fails).
- note: plan gate 2 (character cap): met. check-packaging.py:48 measures `len(text) < SKILL_LIMIT` (18000); the plan's same len() over the UTF-8 text prints 17970 and exits 0. AGENTS.md records "17,970 characters, cap 18,000", matching that measure.
- note: plan gate 3 (check-design.sh --changed, check-packaging.py, git diff --check): met. "design gate: 8 checks, 0 failed"; check-packaging PASS exit 0; `git diff --check 2e0a956dc` exit 0. The full check-design.sh also passed (26 checks, 0 failed).

## T-1129: checks-that-bite: reproduce browser cache interference (2026-12-19)

- note: plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py is not wired into check.sh, so its selftest runs only by hand; the builder flags this as out of scope and the handoff does not require it.
- note: my run was executed from the venv and browsers the builder left under the session scratchpad; no red-checkpoint deviation applies (no `(red)` criteria).
- note: plan gate 1 (opt-in loopback fixture, warm/cold assets, distinct bytes, per-path server counts, close contexts, browser, listener, thread on success or failure): met. cache_probe.py Fixture and run_leg/run_engine close in finally blocks; in my run every leg's port refused connections afterward (12 ports checked from probe.json) and no cache_probe or browser process remained.
- note: plan gate 2 (fresh context per leg, A, B with pass-through routing before warm-up, A2, warm-up bytes and 1/1 check, same-origin only-if-cached export, bytes, omissions and warnings inspected, versions, headless, routing and cache flags recorded): met. Observed in my run on Chromium 148, Firefox 150.0.2, WebKit 26.4.
- note: plan gate 3 (forced-reload control fails the no-extra-request check though both files exported; unexpected baseline separated from routing; explicit skip reasons; optional run kept out of gates): met. Control FAIL with 1/1 to 2/2 on all three engines; WebKit attribution "baseline unexpected ... not attributed to routing alone"; skip path with an empty PLAYWRIGHT_BROWSERS_PATH printed three named SKIPPED launch failures and exited 3; check.sh does not run the probe.
- note: plan gate "UNSUPPORTED, UNOBSERVED and INCONCLUSIVE never count as pass": met. classify() returns them only on separate branches from PASS, attribute() treats any non-PASS A or A2 as baseline unexpected and UNSUPPORTED as incomplete, selftest covers UNOBSERVED and INCONCLUSIVE, and exit 3 marks nothing-ran as unverified. Note that exit 0 does not mean legs passed (documented: leg verdicts are reported, not exit codes).
- note: plan gate "report fresh evidence per engine, no hardcoded universal outcomes; packaged export and WebKit cause unverified": met. Reference states the table is one run's outcome and lists the unverified items.
- note: plan gate "Playwright 1.65.3, Chromium 159, Firefox 159, WebKit 27.2 review baseline": partly met. Ran Playwright 1.60.0 (Python 3.9 caps pip there), Chromium 148, Firefox 150, WebKit 26.4; the outcome pattern matches the review baseline (Chromium and Firefox warm only then neither, WebKit neither then both, control 2/2), versions differ, and the plan treats that baseline as comparison only, so no criterion fails.
- note: plan gate "proposed commands, bare python3 probe line under set -e": partly met. The bare `python3 -B .../cache_probe.py` exits 3 without a Playwright install (reported unverified, correct behavior) so the plan's `set -e` sequence would stop there; the gates were run separately and pass.
- note: source #261 acceptance checks: met. Local server with cacheable and no-store assets, server-side counts, result plus count checks, interception compare with configuration recorded and observed in three engines; fake-clock, permission and dev-asset notes were delivered by T-1096 (#271, closed) and not touched here.
- note: source #271 (T-1096): met and preserved. The existing harness-effects.md sections are unchanged (diff is append-only, 41 insertions) and the cross-link from SKILL.md is untouched.

## T-1137: ticket: exclude lane records from delivery warnings (2026-12-19)

- note: plan step 1 gate 1 (selftest reproduces the failure before the fix, exits 0 after): met. Reverted-tree run printed `FAIL, these did not bite` with six `(T-1137)` cases and the old diagnostic `T-0001 is open but commit 40427f7 on main starts with "T-0001:"`; built tree prints `tickets selftest: PASS`.
- note: plan step 1 gate 2 (exact eligible SHA and single warning, no administrative close suggestion, unchanged fixture state): met. The fix, twofix and similar cases compare the full warning line or count one row; `check leaves fixture refs, status, HEAD and files unchanged` is green.
- note: plan step 2 gate 1 (tickets and lanes selftests pass, emitted subjects still covered): met. `tickets.py selftest` PASS; `lanes.py selftest` `ok: lanes.py selftest`; the fixture builds its commits with the same `record_branch` writes and subjects lanes.py emits.
- note: plan step 2 gate 2 (check.sh --changed, prompt_lint, check-packaging, git diff --check): met. check.sh `23 jobs ok`, prompt_lint `0 errors`, check-packaging PASS, `git diff --check` rc 0.
- note: plan step 2 read-only comparison on the historical example (T-1128 and others): partly met. I did not run it and the builder report was not relied on; it is "if available" in the plan and no criterion needs it.
- note: lookalike control: the selftest case `similar` commits `T-NNNN: record lane T-9999-x` touching `src/lanes.py`; it is green on the built tree (still warns with its own SHA), so a bookkeeping-worded commit on real paths stays eligible.

## T-1138: tickets: treat skips.md-only commits as lane bookkeeping (2026-12-19)

- note: plugins/sdlc/scripts/tickets.py:1983 delivered_warnings now runs one extra git show per candidate commit to read its changed paths.

## T-1136: design: verify the browser suite in bounded foreground runs (2026-12-19)

- fix-now: `scripts/test-design-browser.sh:85` `host` is no longer a hard deadline. After its timer it waits up to 200 polls for a planned stub to be mid-run, and a gate that exits in that time returns its own status instead of 124. Observed with a runner copy that ignores `--window` (line 487, `deadline=$((window + 100))`): HEAD's test prints `ok - calls with --window finish the work in the window (last exit 0)`, while the f3c502144 test finds the same call still running at its 10 s window (`not ok - a --window 8 call overran its host window`). The suite still exits 1 on that runner through case 7 (4 `not ok`), so the window stays guarded, but the guard at :145-146 lost its bite. Fix in the test file only, so the real-run records stay valid: keep the mid-stub wait for the calls meant to be killed (:134, :232, :240) and use a strict timer where `host` is the deadline (:145, :217, :222). -> T-1139
- note: plan step 1 gate 1 (`bash -n` passes, unique listing ids, lists compared with the baseline, omissions accounted for): met. Evidence: `bash -n scripts/check-design-browser.sh` exit 0; `--list` gives 30 ids, 0 repeated, 23 `left out` lines; no `check-` registration or omission line differs from e81e540b5 (grep count 0); try 1 derived the base invocations from `git show e81e540` and found them equal to the ids, in order.
- note: plan step 1 gate 2 (short-window control and unchanged invalid-argument behavior; the timeout lands while the stub advances, with no launch or dependency error): met. Evidence: the four control lines of case 3 are `ok` in three runs and green in the sweeps under #2; the base runner and HEAD's both exit 2 with a `usage: check-design-browser.sh` line for no argument and for `--bogus`.
- note: plan step 2 gate 1 (equivalent coverage across smaller calls; rejects a dropped id, duplicate id, real failure, partial write, changed input at the same HEAD, mixed runs): met. Evidence: `ok` in three runs for `summary passes: 30 of 30`, `partitioned ids equal the full run's ids` and the rejection lines listed under #3.
- note: plan step 2 gate 2 (interrupted retry and overlong check; nonzero status, diagnostics, unrelated results kept, no orphaned server, no second run of a passed check): met. Evidence: `ok` in three runs for `the retry of the interrupted call passes`, `the retry did not run the check that had passed`, `an overlong check alone: exit 1, FAIL over the window, the next check left`, `the other records are unchanged`, `no server left after the inspector group`, `a host kill during an inspector check stops its server`, `no stub left running after the host kill`.
- note: plan step 3 gate 1 (the unflagged real run keeps the release behavior; its id set equals the partitioned report; no failed check): partly met. Evidence: the real partitioned run is mine (try 1: 30 of 30, ids equal to `--list`). The unflagged real run takes 928 s, over the 600 s foreground cap, so no verifier ran it to its end (`scripts/check-design-browser.sh:413`). The builder's recorded output (`solo-evidence/full.out`) ends `design browser gate: 30 checks, 0 failed, 928s`, and its `full-ids.txt` equals `part-ids.txt` and this run's `--list` ids (30, same order). Release CI's 45 minute step is where it runs.
- note: plan step 3 gate 2 (the four commands pass): met. Evidence: under #5, with `check-design.sh --changed` and `git diff --check` run against the original base e81e540b5.
- note: `scripts/test-design-browser.sh:69` `mid_stub` trusts the last `exec.log` line and its progress file without knowing they belong to the current call; where the log is not reset between calls (:227 to :232) it can read an earlier call's stub as mid-run right after launch. Read, not run. No effect where I traced it: at :232 the planned stub runs 20 s, so the 2 s timer lands inside it, as the old 1 to 2 s timer did.
- note: `scripts/test-design-browser.sh:85` the 200-poll fallback sends TERM and returns 124 with no message, so a kill that never found a stub mid-run reads like one that did. Each poll also runs `mid_stub`, so the wait can exceed the "at most 10 s more" in the comment at :77 (read, not timed).
- fix-now: `scripts/check-design-browser.sh:402` carried from try 1, file unchanged: the stale-inputs `next:` command prints its placeholder shell-quoted (`--results \<new\ dir\>`), so it cannot be pasted as printed. Fixing it changes `c.runner`, so the real run must be taken again after it. -> T-1139
- decide: `plugins/design/AGENTS.md:74` carried from try 1: the only place that names `scripts/test-design-browser.sh`; no gate or CI job runs it. -> T-1140
- note: `docs/work/1136-design-browser-foreground-checks/handoff.md:34` carried from try 1: the plan's step 3 asks for the real results in the ticket without private paths; the builder left that to the parent.
- note: `scripts/check-design.sh` with `--changed` ran 0 checks for both bases (no design skill changed), so that gate exercises nothing for this ticket's diff.
- note: `.sdlc/runtime/tasks/1136-design-browser-foreground-checks/1136-solo-L3.md` holds the retry's solo report; the lane's artifacts dir still has the try 1 report under the same name.

## T-1139: design browser runner: pasteable next: command and a strict test window (2026-12-19)

- note: scripts/test-design-browser.sh `host` has no case that forces the `fallback` path (a stub that never looks mid-run for 5 s); only its code is read.
- note: the `redck.py deviations` run printed no process deviation lines.

## T-1134: code-projects: simulated cross-account transfer proof (2026-12-19)

- note: plugins/code-projects/tests/test_transfer_proof.py `pick_up` re-implements the target-side fetch and SHA check in Python rather than executing the fetch command embedded in the pickup; the proof is of the route's logic, which the simulated-only status line already discloses.
- note: `test_broken_pickups_are_refused` and the `leak`/`nosha` env controls overlap; the in-test one runs on every run, the env one is the on-demand demonstration.
- note: negative controls rerun on request: `CODE_PROJECTS_TRANSFER_CONTROL=leak` exit 1 (`AssertionError: pickup leaks the private marker (1 matches)`), `=nosha` exit 1 (`AssertionError: pickup has no unmerged-work line with remote, branch and full SHA`), both `FAILED (failures=1)` in test_correct_pickup_runs_the_documented_test; unset, 5 tests OK.
- note: no network and no writes outside the temp dir: grep of test_transfer_proof.py finds no http, socket or urllib use; the remote is a `file://` URI of a local bare repo; every write targets a path under `tempfile.TemporaryDirectory` (source, remote.git, targets, sentinel); HOME and git config are pinned to the temp dir. Observed: `git status --porcelain` in the lane tree identical before and after a test run, and `/tmp` entry count unchanged (70 before, 70 after).
- note: issue #334 read (`gh issue view 334 --comments`): the plan is the live two-account trial; the maintainer comment of 2026-12-19 downgrades it to a simulated proof, so criteria are judged against the replanned handoff. Live trial: not met by design (stays unverified, as targets.md states).
- note: handoff criterion 1 (synthetic repo, remote, pickup from template): met, setUp plus test_fixture_baseline ok. Criterion 2 (wrong SHA stops before any test; correct pickup runs to exit 0): met, both tests ok with the sentinel check. Criterion 3 (zero marker matches, status unchanged): met, test_marker_absent_from_pushed_history and assert_source_and_remote_unchanged ok. Criterion 4 (negative control): met, both runs above. Criterion 5 (one-line simulated status in targets.md): met, targets.md Proof status line. Criterion 6 (unittest, check-packaging, diff --check): met, 29 tests OK, PASS, exit 0.
- note: issue-plan items not met or partly met under the replan: five-question 5/5 proof by an unhinted live session (not met, needs a live session), redacted results table posted on #334 (not met, no remote writes in the lane), untested-capabilities list (partly met, targets.md names second account, push access, PR creation and connectors, not schedule cutover).

## T-1141: system-atlas: capability-maturity example follows its diagram rules (2026-12-19)

- note: capability-maturity.md:79-87 the diagram half of this ticket was already done by T-1104 (aabc6aa77); the outcome metric "before: 4 unlabeled edges, 3 dashed" did not hold at this ticket's base.

## T-1115: dev-tools: embedded-app verification in browser-extension-verify (2026-12-19)

- decide: plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs:134 and nearby: fixed 3000 ms `waitForFunction` timeouts failed once under heavy host load (first run, 13 checks then FAIL at the focus step). Consider a longer timeout, or a run-twice rule, so the check does not turn red on contention. -> T-1143 (fixed)
- decide: The native installed-host walkthrough is described in references/embedded-frames.md but was not performed; the reference and the script both say so (installed host: unverified). This matches the handoff. -> T-1115 (record only; triaged 2026-12-19, no action)
- note: maintainer item 2, rerun through gate_lock with a scratch Playwright 1.66.0 project (Chromium 160.0.8195.19): the second run passed 34/34 and confirms the three points: parent-only passes direct (1 accepted, replay rejected) and loses the nested reply (rejected: sender, still pending); explicit accepts exactly one valid reply in both fixtures (1 accepted each); sibling, lookalike origin (host.test.other.test, rejected: origin), replay (stale) and post-dismissal replies are rejected. The first run was red under load (see criterion #2), so the check passes only when the host is not saturated.
- note: maintainer item 3, synthetic fixtures name no real product: `git grep -i -E 'figma|notion|vscode|monaco|jetbrains|obsidian|slack|google|codemirror|wordpress|github|stripe|shopify|zoom|jupyter'` over `references/embedded-frames.md`, `examples/frames/` and `scripts/verify-frames.mjs` finds nothing; hosts are `host.test`, `frame.test`, `app.test`.
- note: plan verify 1, run both fixtures in Chromium with command and version recorded: met (command and "Chromium 160.0.8195.19" printed by the script and recorded in the reference's "A recorded run").
- note: plan verify 2, parent-only control passes direct and loses the nested reply: met (run output above).
- note: plan verify 3, corrected receiver accepts exactly one valid reply in both and no unrelated or stale replies: met (34/34, accepted-once checks in both fixtures, sibling, malformed, mismatched id, replay, post-dismissal and lookalike rejected).
- note: plan verify 4, separate installed-host walkthrough covering entry point, loaded resources and a visible interaction: partly met. `references/embedded-frames.md` "Installed-host walkthrough" lists the five steps (entry point, frame tree and loaded resources, a visible interaction needing a host reply, and so on); no native walkthrough was performed and the reference and script both mark the installed host as unverified, as the plan allows.
- note: plan verify 5, a skipped run leaves behavior unverified and names the missing prerequisite and command: met. The no-project run prints `skip:`, `outstanding: mkdir <scratch> && ... npx playwright install chromium; then node scripts/verify-frames.mjs <scratch>` and `runtime: unverified` (verify-frames.mjs lines 29-33); not re-run by me, read from the script.
- note: plan build 3, opaque-origin and sandbox limits documented and teardown exercised: partly met. The opaque-origin limit is documented in the reference but not exercised by a fixture; teardown is exercised with one request pending, but not teardown after a failure.
- note: plan build 1, inventory before and after with the total under 2,000: met by the fold-in decision. Description unchanged, dev-tools total 1969, no new skill directory. The plan's `agents/openai.yaml` and new-skill row are superseded by the maintainer decision of 2026-12-19.

## T-1143: browser-extension-verify: frame check waits too short under load (2026-12-19)

- note: plugins/dev-tools/skills/browser-extension-verify/scripts/verify-frames.mjs:155,168 the resize and focus-return waits still `.catch(() => {})`, so a timeout there is reported by the following check rather than by step name.

## T-1140: gates: run the six unwired proof checks (2026-12-19)

- note: plugins/sdlc/skills/checks-that-bite/scripts/cache_probe.py: the browser legs skip in every gate run, CI included, unless `CACHE_PROBE_PYTHON` is set; only the selftest runs by default (the builder also says so).
- note: correction 2026-12-19 (T-1149): the line above is wrong as a general rule. `CACHE_PROBE_PYTHON` is an override: `gate` defaults to the interpreter that started it, so the browser legs run whenever that interpreter can import Playwright with Chromium. They skip (printed `skip:`, gate exit 0, probe exit 3) only where it cannot, which was the case in the CI run on v1.0.59. See `plugins/sdlc/skills/checks-that-bite/references/harness-effects.md`, "Which interpreter runs the browser legs".
- note: scripts/check-design.sh: `--skills <dir>` does not redirect the `@repo` check (builder-reported; not observed by me).
- note: criterion 1 (named job, selected by its file under `--changed`): met. check_select.py select printed the job per file; check.sh --changed be364984e showed `ok: rollback_proof`, `ok: cache_probe`, `ok: resource_budget_example`, `ok: recording_proof`, `ok: stale_target_proof`; check-design.sh --changed showed `ok   @repo: bash scripts/test-design-browser.sh (65s)`.
- note: criterion 2 (negative control per job): met. I reran the solo's negative-controls.sh sdlc: rollback_proof, cache_probe, resource_budget_example, recording_proof (dev-tools, via `$root/../dev-tools`) and stale_target_proof each exit 1 with their own job `FAIL`; the design control was run with my own mutation (`[ $rc = 9 ]` in test-design-browser.sh): `FAIL @repo ... exit 1`, `not ok - calls with --window finish...`. check.py red in the solo's scratch copy is a copy artifact (ignored .sdlc/messages file untracked there); it was green in my worktree controls.
- note: criterion 3 (both gates pass at base be364984e): met. `check: 75 jobs ok in 446s`; `design gate: 27 checks, 0 failed, 260s`.
- note: criterion 4 (check-packaging and git diff --check): met. check-packaging.py rc 0 (PASS); `git diff --check be364984e HEAD` rc 0.
- note: no-browser behavior: met. In the 75-job run cache_probe is `ok` with no Playwright importable; run alone, `cache_probe.py gate` prints `skip: cache_probe browser legs: no runnable Playwright chromium ...; the selftest above ran`, rc 0.
- note: dev-tools absent (consumer install): met. A scratch git repo holding only a copy of plugins/sdlc (no dev-tools sibling), rollback_proof touched: `check.sh --changed HEAD` listed 72 jobs total (`changed: check.py rollback_proof`, `skipped: 70 jobs`) against 75 in this repo, so recording_proof, stale_target_proof and docs-repo are not queued; `ok: rollback_proof`. check.py red there is the missing repo docs in that bare copy.
- note: check_select: selftest `check_select selftest: PASS`; `select plugins/design/skills/ui-colors/scripts/check.mjs scripts/foo.py plugins/dev-tools/skills/app-as-cli/SKILL.md plugins/dev-tools/AGENTS.md README.md` printed nothing, and a dev-tools proof selects only its own job. check_select.py select of check.sh in a consumer layout still names recording_proof and stale_target_proof (static job map), harmless since only queued job files are kept.

## T-1144: dev-tools: raise the description budget to 2,200 and restore triggers (2026-12-19)

- note: docs/work/NOTES.md:977 the second dropped quote, "set up this repo for cloud sessions" in plugins/dev-tools/skills/claude-code-projects/SKILL.md:3, is not restored; the ticket's criteria scope only app-as-cli, so it stays a follow-up candidate.

## T-1149: chore: sdlc: document the cache probe interpreter fallback (2026-12-19)

- note: CHANGELOG.md still repeats the old T-1140 "only with CACHE_PROBE_PYTHON" wording (builder-reported, outside ticket scope).
- note: the #349 plan preamble asks to record the tested revision and results on the issue; the builder recorded them in harness-effects.md only and posted nothing (no external writes).

## T-1148: bug: code-projects: catch missing SHA fields in pickup tests (2026-12-19)

- note: results are not posted to issue #348 (the lane makes no remote writes); the parent records them.

## T-1145: bug: dev-tools: reject incomplete frame replies (2026-12-19)

- note: the first run on the native-dom-charts project timed out at "the host to receive the request from the app button click" under load average 13; the rerun passed 42/42, so that was contention, not a regression.
- note: tested revision for the issue comment is base dbb3d50da plus commit f44570689 (T-1145: frame receiver rejects incomplete replies).

## T-1146: bug: sdlc: fail when an app-as-cli proof disappears (2026-12-19)

- note: plugins/sdlc/scripts/check_select.py:536-537 the comment line `# --rerun: a run record in the throwaway repository, ...` is duplicated.
- note: the red-checkpoint script printed no deviation lines; failing-first confirmed by my own control run against base check.sh.

## T-1151: check-design.sh: --skills leaves the @repo check out with a reason (2026-12-19)

- note: scripts/check-design.sh:132 says --changed selects @repo under --skills, but it does so only when the diff touches the browser scripts or check-design.sh.

## T-1152: bug: code-projects: stop pickup on a commit mismatch (2026-12-19)

- note: No `red-checkpoint` deviation line was printed by redck.py, and no `(red)` criteria exist in this handoff.
- note: skills/transfer/references/pickup-prompt.md is untouched and still holds only the placeholder. The `&&` chain exists only in the test fixture's generator, matching the ticket's scope (local simulation).

## T-1155: docs: archive the built light-merge-lane plan (2026-12-19)

- note: docs/work/1155-archive-light-merge-lane/handoff.md criterion 1 names `docs/planning/archive/`, which contradicts `docs/CONTEXT.md:32`; the Outcome should record that the move went to `docs/archive/`.
- note: docs/planning/CONTEXT.md:3 now carries an inline rationale for using `docs/archive/`.

## T-1156: docs: split docs/specs/sdlc into topic subfolders (2026-12-19)

- note: `check_move.py --after` did not bite on the evals `evidence:` path. With 0007 reverted to the old path in a copy, `--after` still reported 0 errors, because it does not scan front-matter values. The grep above is what shows the two evals are updated, and no other live reference to the old paths remains.
- note: `docs/specs/sdlc/solo-lane/solo-lane-assessment.md:2` still cites the contract as "blob e60e1b04c912". The contract's bytes changed with the link-depth edit, so that blob is now a historical revision (the builder's report records this).

## T-1154: chore: sdlc: fix ShellCheck 0.12 pipefail warnings (2026-12-19)

- decide: plugins/sdlc/scripts/bench-summary.sh:22: note: the builder reports a pre-existing arithmetic syntax error on a step dir with no runs.jsonl (jq exits 2, `|| echo 0` adds a second 0); not part of this ticket, worth a follow-up ticket. -> T-1158 (fixed)
- note: the 0.12.0 binary was supplied by the builder (not installed system-wide); its provenance (builder-reported sha256 match) was not re-verified, but `--version` reports 0.12.0 and it reproduces SC2337 on the base tree.

## T-1153: bug: gates: check both paths of renamed files (2026-12-19)

- decide: plugins/sdlc/scripts/check.sh:16 still describes the diff as `git diff --name-only <base>`; check_select.py's usage line and check-design.sh's comment were updated but this one was not. decide: add `--no-renames` there. -> T-1153 (comment fixed by the factory 2026-12-19)
- note: other name-only consumers (plugins/sdlc/hooks/warn-risky-change.sh:158-180, dispatch.py, fanout.py) are outside the three sites the issue names and are unchanged.
- note: "record the tested revision on the issue" (#353 plan) is a GitHub write the solo role does not do; it is the parent's to post. The tested revision is 8fe11a1a6.

## T-1159: bug: code-projects: preserve literal branch names in pickup (2026-12-19)

- note: test_fixed_fetch_argument_fails_the_second_branch mutates the template inside the test, so it proves the second-branch check catches that mutation, not that the reference file is unmutated; the published-chain test guards the file, as my reference-file mutation showed (T-1159-t1159:plugins/code-projects/tests/test_transfer_proof.py).

## T-1160: bug: sdlc: count canonical verifier results in benchmarks (2026-12-19)

- note: handoff.md lacks the implementation plan its criterion 3 refers to; the plan gates came from the plan comment on issue #360 (criteria #4 to #7). Verification results are not yet posted on #360 (the plan asks for it); that is the parent's step.

## T-1162: bug: design: stabilize browser runner tests under load (2026-12-19)

- note: scripts/test-design-browser.sh: recovery stubs now run at 0 s, so a deadline-ignoring runner no longer fails the recovery cases. Case 7 catches it (seen red), so coverage holds only through case 7.
- note: the ticket's 172 s load failure was not reproduced on the old harness here (builder's own caveat); load stayed at 7 to 9.
- note: posting the results on issue #362 is the factory's step after landing (not a criterion, not a fail).

## T-1163: feature: sdlc: onboard writes the talk block into the root AGENTS.md (2026-12-19)

- note: `AGENTS.md` is now 67 lines, over onboard's 60-line target; `onboard.py check` prints a `size` note only and exits 0, and `docs_check` has no root cap (builder reported the same).
- note: the one-source choice is an embedded copy checked by item 62, not a render-time read; the reason is stated in the builder report (`_row_current` compares text).

## T-1164: feature: sdlc: ship the emoji anchor examples with the plugin (2026-12-19)

- note: redck.py deviations printed no process deviation lines.
- note: docs/planning/author-output-block-draft.md:16 and :37 still name docs/references/visual-anchors.md. That is a historical planning record, and the pointer file still resolves.

## T-1167: chore: sdlc: verify role reports and replies under template 5 (2026-12-19)

- note: the transcript's last assistant message is stamped 00:59:57.907Z but the idle notification carrying that line arrived at 00:59:52Z (parent log 00:59:53Z). The issue comment says these are two deliveries of the same notification. The line content is identical, so no criterion is affected. The 5 s clock gap is unexplained.
- note: the criterion 1 evidence is the original T-1163 run, not a replacement run. The handoff allows this, and it is labelled as such in the issue comment.

## T-1166: chore: sdlc: verify anchor access from the Claude output style (2026-12-19)

- note: a headless `-p` consumer needs a Read grant for plugin-cache files (also in the builder report); the Skill tool ran without a grant in these runs.

## T-1170: sdlc: digest.py collects a period of releases as JSON (2026-12-19)

- decide: the plugin rule goes past the plan's contract row (`second segment, else repo`): `plugins/sdlc/scripts/digest.py:199-207` also tries the first title segment, then the Contents row's leading `` `plugin`: ``. Each step reads a named source and is checked against the real plugin directory names, so it is sourced, not a guess. A plan edit would record it: the plan table still says second segment only.
- note: the output lists 41 `unknown` paths, mostly `local_checks[n].seconds` or `.sha` where the Result cell holds no single value; listed, not guessed, as the contract requires.
- note: the builder's 76-job `check.sh --changed` run was not repeated by me; I ran only the criteria's commands.

## T-1169: design: one home for the shared page kit (2026-12-19)

- note: criterion #4's bare `node scripts/check.mjs` exits 2 with a usage line; it needs a Playwright project path argument. Run with one, as above, it passes.
- note: `plugins/design/skills/explore-variants/assets/feedback.css` keeps `.fb-notes textarea` rules that repeat the kit's textarea declarations outside the generated block, so the drift check does not cover them (the builder reported the same).
- note: the release-check workflow comment citing "25 node checks" was already stale before this change (28 rows now); left for another ticket.

## T-1171: sdlc: digest.py proposes learnings from records (2026-12-19)

- note: all 118 live candidates are `checked`, because each source quotes the text the collector just read (the CI long pole quotes only the job name from the JSON it fetched); `unverified` occurs only for stale pointers (selftest u3). That matches the criterion, but the mark does not discriminate on real data.
- note: 75 of 118 live learnings are NOTES.md bullets, and reworded Still UNVERIFIED lines repeat across releases; the page will need grouping or a cap (T-1172 or T-1173).
- note: `mark: checked` means the collector re-read the path:line, or held the gh-returned text for the URL, and the quoted claim occurs in it. For notes, UNVERIFIED lines and verifier results that is a real re-open of a file at the line. For issues and CI it is the same gh response the candidate was built from (no second fetch), so it shows the pointer's text holds the claim, not independent confirmation; all 117 being `checked` is consistent with that.
- note: fixture learnings n1, n9 and n10 point at `.sdlc/runtime/tasks/.../verifier-L*.md`, which `.gitignore:12` excludes, so a public reader cannot open them; the page should say so or the source should carry a public pointer.

## T-1172: design: ship-digest skill renders the digest page (2026-12-19)

- note: ship-digest's browser half is not in `scripts/check-design-browser.sh` or the release design-browser job (builder's own Open item), so CI covers only the Node half of this check.
- note: `plugins/sdlc/AGENTS.md` does not mention the new fixture `plugins/sdlc/scripts/fixtures/digest.schema.json`.
- fix-now: real fixture overflows sideways at 390 px. `node scripts/build.mjs plugins/sdlc/scripts/fixtures/digest-2026-12-19.json <scratch>/real.html` builds (7 releases, 74 tickets, 117 learnings; the CLI validates against the schema first, so the fixture validates). In Chromium and WebKit, light and dark, there are 0 script errors and the seven sections are present at 390 and 1280 px, but documentElement.scrollWidth is 1001 at 390 px (1280 at 1280 px is fine). Cause: a learning heading and its `dl.sd-facts` hold an unbreakable code span (`CODE_PROJECTS_TRANSFER_CONTROL=leak` ...) at 422 px wide inside `ol.sd-learnings` (assets/digest.css lacks overflow-wrap/min-width:0 for learning text); the clock svg is fine inside `.sd-scroll`. The sample passes because its learnings are short, so the criterion #2 check does not catch it. Not a volume problem; the check should gain a long-token case.
- note: own negative control on the page check: appending `body{min-width:600px}` to a scratch copy of digest.css and rebuilding the sample gives the check's overflow predicate (`documentElement.scrollWidth <= innerWidth && body.scrollWidth <= innerWidth`) false (scrollWidth 632); on the unmutated sample it is true (390).

## T-1175: repo: release CI drops the design browser job; it runs locally before each tag (2026-12-19)

- note: plugins/design/AGENTS.md:78 ends "the release runbook keeps the single full invocation", but runbook step 11 uses the bounded calls, not the single full invocation; wording drifts.

## T-1173: sdlc: generate the 2026-12-19 digest and compare (2026-12-19)

- note: `docs/work/1173-digest-real-run/handoff.md:21` still says 6 releases, 71 tickets, 6 green CI runs, $166.67 and 11 learnings; the comparison uses 8, 76, 8, $182.15 and 16 from the solo brief. Close the ticket with the handoff Context corrected.
- note: the builder report says `tickets.py --root .sdlc new` opened GitHub issue #376 for T-1176 despite the brief; the issue is open and matches the T-1176 handoff, the factory decides whether to keep it.
- note: the collector, rerun now, differs from the committed fixture only in learnings 120 and 129 (`status` open to fixed, `change` T-1174 and T-1175); the fixture is a snapshot and no check pins it to the live records.

## T-1177: sdlc: roles prefer local, granular checks over CI for verification (2026-12-20)

- note: `redck.py deviations` printed no process deviation lines, and the handoff has no `(red)` criterion.
- note: the lint regex `\sv\d` in `plugins/sdlc/scripts/steps.py` treats any `git push ... v<digit>` token as a tag push. A branch named like `v2-fix` would warn falsely. The warning is advisory only.

## T-1176: sdlc: a verifier resumed after a fail keeps no record of the fail (2026-12-20)

- note: redck.py deviations printed no process deviation lines; no (red) criteria in the handoff.
- note: plugins/sdlc/scripts/dispatch.py:181 docs the earlier_fails field inside the record doc block; no separate factory doc line was added, which the handoff made optional ("if it needs a line").

## T-1178: bug: sdlc: preserve newer GitHub plans when closing tickets (2026-12-20)

- note: tickets claimed before this change have no publish base, so a close where handoff and issue differ refuses until `tickets.py push <id>`. This repo's in-flight tickets are affected, T-1178 included: the main checkout has no `.sdlc/runtime/issue-base/`. The refusal is by design and documented at `docs/specs/doc-standards/work-items.md:58`.
- note: the "changed while close ran" recheck at `plugins/sdlc/scripts/tickets.py:4873` has no selftest case. The criteria do not require one.
- note: the handoff asks to post the tested SHA and probe output to issue #378. The builder left this undone (outward-facing).

## T-1180: bug: sdlc: allow valid edits to anchor example wording (2026-12-20)

- note: process deviation: redck.py deviations was not run, so the time budget went to the factory-requested controls. #1's failing-first order was shown directly on the base tree.

## T-1179: bug: sdlc: detect broken anchor routes and document fallback (2026-12-20)

- note: Candidate SHA 062396056, sdlc 1.12.0 per the solo report; the builder report says "uncommitted" but the commit exists and the tree is clean.
- note: Live host retests (style-only read, direct-agent read, missing-file control) not run, unverified.

## T-1182: bug: sdlc: accept anchor rows without a trailing pipe (2026-12-20)

- note: markdown-it-py is not installed on this host, so the rendered-table equivalence part of the repro was skipped.
- note: redck.py deviations printed no process deviation lines.

## T-1181: bug: sdlc: preserve parent edits during follow-up ID reservation (2026-12-20)

- decide: plugins/sdlc/scripts/tickets.py (cmd_close, the `unreserve` failure path): no case or probe forces a ref-delete failure, so the "names the ref with the delete command" message (Do #3) was read, not run. -> T-1185
- decide: plugins/sdlc/scripts/tickets.py (cmd_close reservation loop): if `remote_id` raises after the remote POST succeeded, `mine[-1][2]` is still False, so unwind would not delete that remote ref. note: an unlikely edge, not covered by a criterion. -> T-1185

## T-1183: sdlc: onboard writes a root block that matches the session mode (2026-12-20)

- decide: plugins/sdlc/scripts/onboard.py:468 decide: the handoff Intent says to bump `TYPED_VERSION`; the build keeps it at 5 and says why in the template comment and `icm-layout.md` (a bump would give every factory repo a diff). No acceptance criterion names the bump. Cost: a repo already declaring live or hybrid reads `stale AGENTS.md` until a plain `setup`, and an older plugin refreshes a live v5 block back to factory. -> T-1338
- decide: plugins/sdlc/scripts/onboard.py:1317 note: under Codex with no settings file, `setup --init --mode live` writes a factory block, because Codex writes no settings and the block has no other mode source (documented in the builder report).

## T-1184: bug: sdlc: preserve another worktree’s ID when close rolls back (2026-12-20)

- note: `redck.py deviations` printed no `process deviation:` line; no `(red)` criterion exists in the handoff.
- note: Both selftests ran in parallel and each took over 590 s of wall clock under load before finishing; the results above are from those completed runs.

## T-1186: bug: sdlc: lanes.py finish lands a merge that still holds conflict markers (2026-12-20)

- note: plugins/sdlc/scripts/lanes.py:5051 `case_finish_markers`, the ticketless case, has a byte-identical body against base 2acaca99e. No `-` lines in the diff touch the ticketless guard path.
- note: plugins/sdlc/scripts/lanes.py:5088 with the staged guard removed, the ticketed case fails through a fixture exception, not its own assertion message, because the unguarded finish closes the lane. It still goes red.

## T-1185: bug: sdlc: report failed or uncertain remote reservation cleanup accurately (2026-12-20)

- decide: `plugins/sdlc/scripts/tickets.py:2720`: claim DELETE probe on `release` with the fake gh. A 404 or an unapplied 502 raises the bare `gh: Not Found (HTTP 404)` or `gh: Bad Gateway (HTTP 502)`, naming neither the ref nor that the issue was already published as `status:ready` and the local handoff released. State left: remote `refs/sdlc/claims/T-0001` stays; a `release` rerun says `not claimed; nothing written`; `claim` says `already claimed (remote refs/sdlc/claims/T-0001)`. Only `claim --handover --reason` recovers it. A 502 whose DELETE was applied also exits 1 and falsely suggests failure, but leaves no ref and re-claims cleanly. The 404 case is new in this diff (base swallowed it); the 502 case is old. A 422 `Reference does not exist` with the ref gone passes. -> T-1230
- decide: `plugins/sdlc/scripts/tickets.py:5010`: the same probe on the last step of `close` (parent with no follow-up) behaves better. A 404, an unapplied 502 and an applied 502 each leave the issue closed, the claim ref held (or gone if applied), the local handoff still `claimed` and unarchived, with a bare gh error. A `close --dry-run` plus rerun then finishes: ref removed, folder archived. A 422 `Reference does not exist` with the ref gone closes in one run. Nothing is stranded here, but the message does not name the ref or say the issue is already closed. -> T-1230
- decide: `decide:` give `release` and the last close step the same ref-naming, outcome-aware message as the id refs, and cover the claim DELETE with a case; the solo report already lists this as open and the handoff criteria do not name it. -> T-1230
- decide: `decide:` the solo report also lists `create_ref` reading any 422 as "held by another" and a lost claim POST leaving a claim ref behind; both are outside the handoff's criteria. -> T-1230

## T-1194: sdlc: S8 Include superseded runs in task report totals after replanning (2026-12-20)

- note: plugins/sdlc/scripts/board.py:110 `cost` does not dedupe attempt ids, so with a repeated id the board shows 13.75 where report and budget show 10.25; this predates the change, and the ticket leaves board behavior alone.
- note: plugins/sdlc/scripts/report.py `_cost_runs_active` is module-level code used only by the selftest control.

## T-1188: sdlc: S2 Validate plan completion, loop subjects and per-plan stop records (2026-12-20)

- fix-now: `docs/references/sdlc-internals.md:157` still says "`plan-state.json` holds `replans` and `stopped` only and is written only by `stop`, `replan` and `resume`" after the keyed-file edit earlier in the same paragraph, and the exit-2 list there omits `state-ambiguous`; same paragraph should name the keyed file and the legacy migration.
- decide: `docs/planning/compaction-prompt.md:39` lists `plan-state.json` as a POINT locator (planning doc, not edited). -> T-1464
- note: `plugins/sdlc/scripts/plan_check.py:243` `STATUS_LOOP_RE` flags any bare `role`, `builder` or `solo` word in a fixed-interval loop (builder report Open item); narrowing is a follow-up.

## T-1189: sdlc: S3 Verify process identity and keep fleet and trace reports in scope (2026-12-20)

- note: plugins/sdlc/scripts/fleet_doctor.py findings now record only the program name in `cmd` (and the ci query gains an end date); beyond the plan and the live GitHub query form is unchecked, as the builder said.
- note: the new #510 `created=<start>..<end>` query was exercised only through a stubbed gh, not live GitHub (not contacted by instruction).

## T-1190: sdlc: S4 Validate full handoffs and resolve task paths for ask and dig (2026-12-20)

- note: `check.sh --changed` was not run, because editing check.sh selects all jobs and no criterion names it. The land gate runs it.
- note: `/sdlc:open-questions` still assumes results sit in the task dir, as the builder reported. It is outside this step.
- note: sweep lists `step-2/builder-L1.md` with `-` as its key, since a builder result has no verdict field. That is harmless noise.

## T-1191: sdlc: S5 Check anchor examples and verify release fixtures against installed behavior (2026-12-20)

- note: `release-fixture-selftest.py` is not a `check.sh` job (builder disclosed); `archive` needs no browser and could be a fast job.
- note: `browser` found Playwright through the npx offline cache; hosts without it exit 2 `UNVERIFIED`. Only Chromium 145 on this host is observed.

## T-1192: sdlc: S6 Protect edited routes and reject incomplete Codex agent packages (2026-12-20)

- note: factory probe (a) passed. A CRLF AGENTS.md with an untouched routes block reads `current` under check at HEAD; after adding `docs/INSTRUCTIONS.md` it reads `stale` (not `edited`) and setup refreshes it with CRLF kept.
- note: factory probe (b) passed. An edited block is kept byte for byte by plain setup and `setup --yes`, and replaced only by `--force`.
- note: install equivalence passed. `codex_roles.py install` into a fresh temp git project at HEAD and at base both write 31 agents plus `.gitignore` and the receipt. After normalising the plugin path, the `.toml` files and `.gitignore` are identical. Only the receipt digests differ, because they hash text containing each tree's own path. `install --check` exit 0 on the current install. `~/.codex` was not touched.
- note: the `redck.py deviations` run printed no `process deviation:` lines.

## T-1193: sdlc: S7 Require valid reciprocal goal links for active KPIs (2026-12-20)

- note: plugins/sdlc/scripts/docs_check.py:151 `front_matter` reads one line per key, so a reciprocal active KPI with `goals:` as a multi-line YAML list (`- G-001` on its own line) is rejected. It already failed at base (exit 1: G-2 `front matter lacks goals`, and G-3 at the goal file); the change adds a third error, G-3 at the KPI file, `(found '')`. A multi-line flow list (`[` then ids on later lines) also failed at base and now adds `(found '[')`. No previously passing multi-line form breaks.
- note: plugins/sdlc/scripts/docs_check.py:628 `_id_list` now rejects two reciprocal forms that are valid YAML and passed at base: quoted ids `["G-001"]` and a trailing comma `[G-001,]`. The documented template form is `[G-001]`, and no KPI in docs/kpi uses either form.
- note: plugins/sdlc/scripts/docs_check.py:630 a bare `goals: G-001` without brackets passes for an active KPI when reciprocal, although the G-3 text in templates.md says "a whole list".

## T-1195: sdlc: S9 Honor the empty-gate override in fanout cover and settle (2026-12-20)

- note: plugins/sdlc/scripts/fanout.py:2068 landing's use of `gate_decision` is covered end to end only for an empty exit 0 (case_19, case_23); a landing pytest exit 5 is checked by reading only, where the accept and refuse branches match the base.

## T-1187: sdlc: S1 Require current, valid verification before advancing or reporting a pass (2026-12-20)

- note: plugins/sdlc/scripts/results.py:294 `CRITERION_BULLET_RE` accepts leading whitespace, so a valid `- #1 a: pass. Evidence: ok` followed by an indented sub-bullet (`  - cmd: foo`) makes validate refuse the pass (`beside the unparsed ## Criteria line "- cmd: foo"`; probed). It breaks no handoff criterion and matches the old `owner_settled_hold` regex. Recommendation: match only column-0 bullets, or skip bullets indented under a parsed criterion, since nested evidence is the natural way to attach command output. The builder reports 56 of 655 historic passes refused.
- note: plugins/sdlc/scripts/lanes.py:1621, 1729, 1734 and 2655 still read the raw headline through `results.key_value`, as the builder reported. plugins/sdlc/scripts/dispatch.py:1968, 2489, plugins/sdlc/scripts/plan_done.py:103, plugins/sdlc/scripts/board.py:550 (ticket display) and plugins/sdlc/scripts/steps.py:3133 also read the raw headline. The plan did not name them; file a follow-up.
- note: selftests of the changed scripts all pass: results, steps, board, tickets, dispatch (8 of 8 cases) and fanout (60 of 60 cases) each exit 0 with PASS.

## T-1220: dev-tools: D4 Reject stale writes and protect short values in app-as-cli proofs (2026-12-20)

- note: `references/` and `plugins/dev-tools/AGENTS.md` edits exceed the ticket Constraints wording; the builder flagged it as following the sweep brief.

## T-1217: dev-tools: D1 Validate Codex invocation policy and Claude agent discovery at the source (2026-12-20)

- note: validate_cross_harness.py `parse_frontmatter` keeps an inline comment on `disable-model-invocation: true # note`, so the Claude side can misread it. The builder reported this and left it out of scope.
- note: running the validator on the other plugins still prints errors (the Claude-only token in brand-design, design and sdlc, and the sdlc hooks parity error). None concerns policy or agents, so I judged them pre-existing and did not re-diff them against the base.

## T-1219: dev-tools: D3 Verify cloud setup dependencies and portable skill links (2026-12-20)

- note: `redck.py deviations` printed no `process deviation:` line, and no `(red)` criteria exist.
- note: the solo report's stated limits stand: no real `npm ci`, Chromium launch or root `--with-deps` branch was run, which the ticket forbids. The tests use real node with a fake `playwright` package and logging npm and npx stubs; the plan named a node stub, but real node is a stronger check of the dependency probe.
- note: `scripts/test_templates.py` is not wired into `check.sh`; the plan did not require it.

## T-1221: dev-tools: D5 Check browser extension crop edges and every clipboard measurement (2026-12-20)

- decide: CHANGELOG.md (Unreleased, Fixed entry): note: the entry says the clipboard verdict "checks the bitmap width", but `validateSummary` at `plugins/dev-tools/skills/browser-extension-verify/scripts/export-checks.mjs` checks bitmap width and height and both scales; the entry understates the fix and is stale. -> T-1221
- decide: Real browser: `node plugins/dev-tools/skills/browser-extension-verify/scripts/verify.mjs ../native-dom-charts` ran headless in Playwright 1.63 Chromium 153 in 3.8s and printed `result: pass`. A real valid export is still accepted by the stricter edge check: measuredCrop and download were `ok` at 1x (120x60) and 2x (240x120), clipboardPregranted was `ok` with bitmap and scale matching, the DPR control still showed the devicePixelRatio crop wrong at 1x bitmap, and the denial sentinel passed. The native permission prompt and the toolbar click remain unverified, as the script itself states.
- decide: The `redck.py deviations` run printed no process deviation line.

## T-1218: dev-tools: D2 Fix report-card output examples and summarize every semantic review (2026-12-20)

- note: The builder report says `check.sh --changed` printed `nothing to check`, so no repo-wide gate covered this change. I did not run one, because the criteria name only the two focused tests.
- note: The rendered page was verified with a strict Node DOM stub, not a browser. This matches the handoff's wording.

## T-1222: dev-tools: D6 Verify dev-tools targets before cleanup and require complete local checks (2026-12-20)

- decide: plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py:274: calls sweep.py `--each` and `--kill-list`, which still print the PID first and the suggested list. I did not run it, since it uses the real process table; the builder reports the same.
- decide: `python3 -B scripts/check-packaging.py` PASS and `git diff --check 3d8f7ff53` exit 0, both run by me.

## T-1211: context: C1 Check navigable guidance links and require files for runtime anchor checks (2026-12-20)

- note: markdown-it-py is not installed and was not installed, so the step 2 `MarkdownIt().render` command did not run. Substitute: macOS Foundation `AttributedString(markdown:)` on the refreshed rows gave one anchor per file with the literal label and encoded href (`C#1.md` to `docs/C%231.md`, `C%231.md` to `docs/C%25231.md`, `Guide 1.md` to `docs/Guide%201.md`, `Quiz(1).md` to `docs/Quiz%281%29.md`, `[a].md` to `docs/%5Ba%5D.md`), and on base-style rows only `Quiz(1).md` became a link, `Guide 1.md` stayed plain text. Not CommonMark HTML output, so exact markdown-it rendering stays unverified.
- note: whole-suite neighbors: all context-system tests, 144 OK, 1 skipped; `git diff --check` clean.
- note: `plugins/context/skills/context-system/scripts/check_links.py` `visible_text` still counts text after a closing `-->` on the same line as a live link (the builder disclosed it, and the docstring says so).

## T-1212: context: C2 Require complete read histories and attribute delivery limits per source (2026-12-20)

- note: the whole skill suite (`python3 -B -m unittest discover -s plugins/context/skills/context-fog-of-war/tests`) ran 88 tests OK on the built tree.
- note: the solo report says "uncommitted" but the build is commit c8b420063; the tree is clean.

## T-1213: context: C3 Check resolver routes and require evidence for each promotion (2026-12-20)

- note: `redck.py deviations` printed no `process deviation:` lines, so no red-checkpoint deviation applies.
- note: Step verifications `ValidatePipelineTests` (22 tests) and `ValidateQuestionsTests` (10 tests) pass. Whole files also pass (32 and 24 tests). `git diff --check` is clean. The only consumer of `load_gates` is `validate_pipeline.py`, so the gate dict shape change has no other dependents.
- note: Behavior change the builder already flagged: existing suggester or voter sets now need `role_evidence` and an owner-basis gate. It is recorded in `plugins/context/CHANGELOG.md`.

## T-1214: context: C4 Require answers in each represented direction and calibration for coverage (2026-12-20)

- note: `evaluation-system/references/model.md` (min_coverage row) states that a `--split holdout` run can never pass a `min_coverage` gate, which conflicts with `decision-questions/references/growth.md`'s "passes on owner-tier holdout" promotion example. The builder flagged this and the ticket requires the behavior, so a follow-up ticket is the place for it.

## T-1215: context: C5 Preserve capability evidence and enforce required tokens in atlas pages (2026-12-20)

- note: `.sdlc/runtime/tasks/1215-sweep-c5-system-atlas/1215-solo-L2.md` says builder changes are uncommitted but HEAD 87f39a471 holds them; no effect on the verdict.
- note: the builder's extra rules (repeated ids, tags outside the legend) go beyond the plan and are tested; accepted.

## T-1216: context: C6 Align context guidance with source evidence and reader visibility (2026-12-20)

- note: `redck.py deviations` printed no process deviation lines; the handoff has no `(red)` criteria.
- note: other checks run by me: `python3 scripts/check-packaging.py` PASS, `git diff --check` clean, 0 added lines containing an em dash.
- note: `plugins/context/skills/council-system/references/protocol.md` isolated-retry last bullet, "do not count it as a problem named on its own under convergent failures", is hard to parse; consider rewording.
- note: not verified: whether a model follows the new guidance, and real host isolation on a retry; the replay is a local text-reading stub.

## T-1197: design: G2 Keep worksheet answers consistent from field selection through approval (2026-12-20)

- note: `redck.py deviations` printed nothing, so no red-checkpoint deviation applies.
- note: `plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:17-19` documents that a field re-asked under the same ids and texts still matches (the paste has no label or revision); SKILL.md tells the reader to raise the round.

## T-1196: design: G1 Keep ship digest counts, weekly dates and saved decisions accurate on rebuild (2026-12-20)

- note: status entering the revision means every draft saved before this change is set aside once at the first rebuild and offered for recovery (the builder reports this and the legacy-draft case is checked).
- note: the sdlc fixture `digest-2026-12-19.json` cases only ran in the checkout, and the isolated run printed "skip fixture" as intended.

## T-1198: design: G3 Protect wireframe feedback and verify menu dismissal and visible contrast (2026-12-20)

- note: plugins/design/skills/wireframe-review/assets/app.mjs all-pages context line still says "Compare A, B and C in each row" regardless of counts (reported by the builder, outside this ticket).
- note: a saved review refused on load is overwritten in localStorage by the next save (older behavior, builder-reported); more reviews can now be refused.
- note: check-shell.mjs runs the draft case in Chromium only (the script's engine); the #422 and #423 checks run in all three engines.

## T-1199: design: G4 Define which control, action and value each interaction owns (2026-12-20)

- note: `plugins/design/skills/ui-interaction-dev/` the builder reports `ui-frameworks/kit/behaviours/dismiss.js` may dismiss per keydown without repeat handling; read only, untested, a possible follow-up ticket.
- note: the failing-first order for #401 to #415 rests on the broken-variant controls in `check-inputs.mjs` (each seen caught in this run), not on a pre-edit run of the original guide; the plane negative against the base guide was not re-run here.

## T-1208: design: G13 Check bento specimen content, scaling and face movement across modes (2026-12-20)

- note: `scripts/check-fixtures.mjs`, tile and slot batch output: several cases print `(retried once: Chrome printed an empty dump)`. The existing `dumpDom` retry absorbed it, and all cases still passed.
- note: Firefox and WebKit were not run, as the solo report states; the plan asks for local Chromium only.

## T-1202: design: G7 Preserve component review drafts and verify live preview state (2026-12-20)

- note: the red-checkpoint deviation check (redck.py deviations) printed no `process deviation:` lines.
- note: the browser half is not in `check-design-browser.sh` (AGENTS.md says so, plan does not name it).

## T-1205: design: G10 Preserve sign, pixel space and export meaning in UI copy (2026-12-20)

- note: `plugins/design/skills/ui-content/scripts/check-examples-browser.mjs` is not run by `scripts/check-design-browser.sh`, so the browser checks are not gated. The builder says this in AGENTS.md and the plan did not ask for it.
- note: Chromium here is 153.0.8010.12, not the 161 the ticket names. The failure and the checks behave the same.
- note: no em dashes were added in the diff (grep count 0). `bash scripts/check-design.sh --changed 2f6f060ad...` exit 0, 30 checks 0 failed. `python3 scripts/check-packaging.py` PASS.

## T-1200: design: G5 Fit rendered controls from their measured edges, slots and corners (2026-12-20)

- note: `export SDLC_BASE_SHA=ce482eba... && bash scripts/check-design.sh --changed $SDLC_BASE_SHA` exited 0 (30 checks, 0 failed), as a neighbor check.
- note: the 1200-solo-L2 report says nothing is committed, but commit 031a3e0cd holds the work.
- decide: the desktop ArrowDown assertion in the compact check also passes when a native menu opens, so only the mobile-emulation line proves the selection change. The handoff criterion is met via that line.

## T-1206: design: G11 Keep copied UI kits and their examples aligned with shipped recipes (2026-12-20)

- decide: plugins/design/skills/ui-frameworks/scripts/verify-kit.py:267-275 and :248: fix-now: the adopted page's module script awaits two `fetch` calls before it attaches the shadow root and sets `innerHTML`, while `SHADOW_WAIT` waits only on `<link>` sheets, so `SHADOW_READ` can run before `ui-button` exists. That gave one exit-2 UNVERIFIED run of `shadow` (1 in 5) under load from concurrent agents. Wait for the `ui-button` in the adopted tree (or set a `window.ready` promise at the end of the module) before the read step. -> T-1206
- decide: plugins/design/skills/ui-frameworks/SKILL.md (builder report): note: the builder reports `manifests.mjs --check` (X10) fails in a kit made by `create-kit.mjs` for one target, and that SKILL.md offers that command to such a project; not caused by this change, not verified by me, and it needs its own ticket. -> T-1239

## T-1210: design: G15 Check rendered material edges, shadow layers and inspected artwork (2026-12-20)

- note: the red control for each case is the missing worked example in the base docs; the original paint failures are replayed only as broken variants inside each case, each caught by name (observed above).
- note: `check-paint.mjs` is not in `scripts/check-design-browser.sh`; the builder recorded this as open in `plugins/design/AGENTS.md`.

## T-1203: design: G8 Keep exploration previews, control checks and feedback decisions consistent (2026-12-20)

- note: `plugins/design/skills/explore-variants/scripts/check.mjs:10` adds a long header comment line (over 120 characters) that breaks the file's wrapping; cosmetic only.

## T-1209: design: G14 Keep scoped color modes independent and report requested contrast pairs (2026-12-20)

- note: no gate runs `--browser-modes` (scripts/check-design-browser.sh would need a registration); the builder states this and plugins/design/AGENTS.md documents it.
- note: neighbor checks green: ui-materials `node scripts/check.mjs` (31 passed) and `python3 scripts/check-packaging.py` PASS. redck reported no process deviation.

## T-1204: design: G9 Verify jig imports, view choices and live consumers in the inspector (2026-12-20)

- note: redck.py deviations printed no `process deviation:` line. No (red) criteria are tagged, so no red-checkpoint applies.
- note: check-jig.mjs `--fixtures` is not wired into check-design-browser.sh (builder disclosed); radio view groups are not returned to their original choice (plan covers selects only).

## T-1201: design: G6 Validate Figma connector prerequisites, tunnel ownership and live status (2026-12-20)

- note: `python3 scripts/check-packaging.py` passes on the built tree (skill size and links); no em dashes in the added lines.
- note: the missing-token wording is matched against the stub's text only. No real ngrok ran, as the builder reported; unmatched wording fails safe to exit 3.
- note: no red-checkpoint deviation was printed by `redck.py deviations`, and no criterion is marked `(red)`.

## T-1223: brand-design: B1 Require valid evidence for Muse scores, council seats and verdicts (2026-12-20)

- note: plugins/brand-design/skills/check-brand-council/SKILL.md step 5 table row reads "Steps 6 on" (should be "Step 6 on").
- decide: plugins/brand-design/agents/{strategy,voice,design,creative}-convener.md step 4 still says "too small to seat a third opinion", and their synthesis has no two-valid-report minimum (the solo report names this as open, same gap as #460). -> T-1237
- decide: plugins/brand-design/skills/check-brand-council/assets/calibration/check-muse.py (the copy the calibration README tells people to run) keeps the old M6 matcher; run notes 2026-06-12-halcyon-muse-run2.md and run3.md would now score 5/6. -> T-1237

## T-1224: brand-design: B2 Catch false passes and missed evidence in local brand checks (2026-12-20)

- note: `plugins/brand-design/scripts/brand_lint.py` headings now split blocks, so a compact document with one value word under each of several headings is no longer flagged; the builder disclosed it and the "unrelated sections" criterion requires it.
- note: `mark_alpha.py` still ignores `display`/`visibility`, and the ledger still string-coerces `brand`, `created`, deferral and `move` text (builder lists both as not done; outside these criteria).
- note: `plugins/brand-design/skills/make-brand-guidelines/assets/calibration/README.md:31` describes the plugin `scripts/` pair as two files; the audit now also needs `brand_corpus_mcp.py` beside it (true in a plugin checkout, only matters for a copied pair).

## T-1225: brand-design: B3 Protect brand corpus inputs and publish only intended documents (2026-12-20)

- note: `CHANGELOG.md:7-9` adds an Unreleased `### Fixed` entry although the handoff names only `plugins/brand-design/AGENTS.md` as the record and leaves release work to the plugin wave. Harmless, but the wave may want to fold it.
- note: `redck.py deviations` printed no process deviation lines for this task dir.
- note: the builder's stated gap stays open (not a criterion): `project` still overwrites a hand-written `.claude/skills/ask-brand/SKILL.md` or `.claude/agents/brand-liaison.md`.

## T-1226: brand-design: B4 Show how to check product claims and cite Brand Stack decisions (2026-12-20)

- fix-now: plugins/brand-design/skills/brand-advertising-facts/references/canonical-tests.md:51 says "The headline in every pair is" the browser line, but pair C changes the headline; it should say pairs A and B.

## T-1235: bug: sdlc: the release digest reports negative job seconds for a CI run in progress (2026-12-20)

- decide: plugins/sdlc/scripts/fixtures/digest.schema.json (and its identical copy plugins/design/skills/ship-digest/references/digest.schema.json) types `ci.finished_at` and `ci.conclusion` as non-null strings, and the digest.py contract table (`'ci': {... 'conclusion': str, ... 'finished_at': str`) says the same. ship-digest `build.mjs` therefore writes no page for a digest holding a run in progress. This is not a regression for such a run: the base shape (null conclusion, 0001-01-01 finish) was also refused, rc 1, on `conclusion`. `finished_at` is now a second refused field, so both need to allow null for the page to build. -> T-1252
- note: plugins/sdlc/scripts/digest.py:180 `finished_at` is null when any job is unfinished, so a partly finished run is unknown too; this fits the Goal.

## T-1234: bug: sdlc: /open-questions looks for role results in the task folder (2026-12-20)

- fix-now: plugins/sdlc/skills/open-questions/SKILL.md:22 says to drop `--scope` with no task dir, but line 10 says empty means the current task; the unscoped sweep listed a second open task in my fixture, so items from other tasks can enter the round. Pass the current task's dir as the scope instead.

## T-1232: bug: sdlc: the loop lint flags a prompt for naming a role (2026-12-20)

- note: plugins/sdlc/scripts/plan_check.py:253 `<role>` is read as the six role names, so `subagent job listings` and `lane job listings` stay flagged as on the base; the handoff does not define `<role>`, and I accept this reading because the code and docs list sub-agents apart from roles.

## T-1242: sdlc: the stdin hook stalls every long role command for up to ten minutes on macOS (2026-12-20)

- decide: plugins/sdlc/hooks/block-role-rm.sh: an `rm -rf /etc/x` on the line after a heredoc is allowed for a verifier (exit 0), while the same command alone is denied (exit 2). The hook is unchanged by this ticket; the new speed test works around it with plain lines (hook-selftest.sh, `"plain": 1` cases). -> T-1250

## T-1229: bug: sdlc: a verifier pass with indented evidence bullets is refused as unparsed (2026-12-20)

- note: plugins/sdlc/scripts/results.py:297 indented wordings with `fail` after a plain space, a quote, a bracket, an arrow, a semicolon or a checkbox still read as evidence (`verdict fail`, `result: "fail"`, `#2 b (fail)`, `#2 b -> fail`, `exit 1; fail`, `[ ] fail`), as do `failed` and `fails`; the builder names `verdict fail` as an accepted gap, and I did not count these against criterion 2 because none uses the `: fail` state form.
- note: plugins/sdlc/scripts/fanout.py:1223 dependents of `checked_verdict`: `steps.py selftest` and `board.py selftest` pass; `fanout.py selftest` did not finish inside the 590 s cap and I stopped it, and `tickets.py selftest` did not run, so both are unverified here.

## T-1228: bug: sdlc: lane finish and other readers still trust a verifier headline its criteria contradict (2026-12-20)

- note: the lane build is committed (1b57065fb) although the builder report says uncommitted; the diff was read from Base sha to HEAD.
- note: `steps.py` 3284 `verdict_or_none` still returns the headline; `next_action` re-checks its pass with `checked_verdict` (T-1187), so no decision is left unguarded.

## T-1230: bug: sdlc: a failed claim ref delete leaves release half done with a bare error (2026-12-20)

- decide: plugins/sdlc/scripts/tickets.py:5078: `close` with a failed claim DELETE now exits 0 with a `warning:` (the builder declared it). Dependents run and green: `tickets.py selftest` PASS, `lanes.py selftest --shard 8/8` ok (the `issue_store_claim_finish` case holds the warning relay), `ticket_issues.py selftest --no-mutants` ok. I did not run the `fanout.py` selftest or the full `check.sh --changed` (the builder reports 26 jobs, 824 s, exit 0). I did not verify the `fanout.py` `merge_gate_close` warning relay itself. -> T-1518
- decide: `release` with neither side claimed now exits 0 in the github store (was 1); the file store still refuses. Documented in work-items.md; confirm that is wanted.
- note: UNVERIFIED on real GitHub (the constraint forbids it): the exact `Reference already exists` 422 text. If it differs, a held claim or id raises an error instead of reading as held.
- note: `redck.py deviations` printed no `process deviation:` lines.

## T-1236: design: a P3 screen with increased contrast falls back to plain dark colors (2026-12-20)

- note: dependents checked: `python3 scripts/check-packaging.py` PASS; `node scripts/tokens.mjs --check` in ui-frameworks reports `tokens.css matches the sibling skills and the recipes`.
- note: `redck.py deviations` printed no `process deviation:` line.

## T-1239: design: a one-target kit fails its own manifest check, and a held Escape may close two layers (2026-12-20)

- note: the held Escape was run only on the Web Components and a bare layer, not on the React and Svelte components that share `kit/behaviours/dismiss.js`. The builder's report says so, and I did not run them either.
- note: Firefox was not available on this host (`ENGINE=firefox` failed at browser launch), so the builder's three-engine claim for criterion 2 is observed here for Chromium and WebKit only.

## T-1240: design: run the new hand-run browser checks in the design browser suite (2026-12-20)

- note: `plugins/design/AGENTS.md` and `docs/references/release.md` say the suite takes about 30 minutes; the builder sums the old 18 and 12 measured for the new rows, not a timed full run (I did not time one either).
- note: the builder reports that removing the forced-colours `.edge-field` rule still passes `check-paint`; that is a weakness in `ui-materials/scripts/check-paint.mjs`, outside this ticket.

## T-1237: brand-design: the Muse check people run and the convener agents miss the new evidence rules (2026-12-20)

- note: `plugins/brand-design/agents/council-chair-agent.md:47` still says "UNMEASURED, named in the roll-up, proceed without it". That is the Chair's roll-up step, not the convener step the criterion covers; the builder did not touch it.
- note: `redck.py deviations` printed no process deviation line; no `(red)` criterion is in this handoff.

## T-1238: brand-design: a project stamp can still overwrite a handwritten skill or agent (2026-12-20)

- note: `docs/work/1238-brand-filing-remaining-gaps/handoff.md` Context says `corpus_migrate.py` prints STOP and exits 0 for a mixed root. At base it prints no STOP and already exits 1. The STOP is in `build_sitemap.py`, so the builder fixed that script. The Context line is stale.
- note: `brand_stamp.py` `_is_stamped` refuses a hand-edited generated file as well, and an old template text would be refused after a future template change. The code comment and AGENTS.md record this.
- note: Not covered by the ticket, left as is: `.claude/scripts/brand-corpus-mcp.py`, `.claude/PROVENANCE.json` and same-named snapshot files are still replaced without an ownership check, and ledger `id` and `contributors` still accept non-text.

## T-1241: context: the decision-questions growth guide asks for a promotion run the evaluator refuses (2026-12-21)

- note: no builder-*.md exists in the artifacts dir; the builder's report read here is 1241-solo-L1.md. `scripts/check-packaging.py` gives PASS.

## T-1243: fill-worksheet: F1 Size answer editors and show useful field limits (2026-12-21)

- note: plugins/design/skills/fill-worksheet/assets/demo.worksheet.json: fjord-archive `descriptor` changed from a one-line descriptor to a long Description, so its derived revision changed; ids and counts are the same, as the builder reported.

## T-1244: fill-worksheet: F2 Make record actions optional and add by-item progress (2026-12-21)

- note: `node --test plugins/design/skills/fill-worksheet/scripts/reconcile.test.mjs` ran 14 pass, 0 fail (a handoff constraint, not a criterion).
- note: `redck.py deviations` printed no `process deviation:` line, so no `(red)` ordering deviation applies; the criteria carry no `(red)` tag.
- note: `plugins/design/skills/fill-worksheet/assets/worksheet.js` the solo report says WebKit still shows the legend across the top edge of the panel (predates T-1243); I did not check it, no criterion names it.

## T-1245: fill-worksheet: Keep multiline edits and references consistent (2026-12-21)

- decide: plugins/design/skills/fill-worksheet/assets/worksheet.js:39: note: lf() converts lone CR as the Do says, but no case uses a lone CR; changing `/\r\n?/g` to `/\r\n/g` leaves check.mjs green (chromium, exit 0). -> T-1253
- decide: plugins/design/skills/fill-worksheet/assets/worksheet.js:286: note: splicing the raw `it.text` instead of `name` in the pick leaves check.mjs green because the textarea normalises on put and the caret math is unchanged; an equivalent mutant, not a gap in the criteria.
- note: the builder's claim that autocomplete still matches raw CRLF names is unrun by me; it is outside the three criteria.
- note: plan checks all green: grep for the three CRLF names found them, reconcile.test.mjs 14 of 14 pass, `git diff --check` exit 0.
- note: Firefox 1 px allowance is justified: the unchanged tree at 5bbe038eb already fails "a long answer is as tall as its text" in Firefox with "edited height"; with the allowance a box set to scrollHeight-1 still fails that case (saw: clipped) and five more, because every other step still requires need <= height exactly.
- note: own breaks (chromium, scratch copy) all caught: draft-restore lf removed gives BAD "wrong from an older draft" in CRLF editor; holds() removed from the first-mention test gives BAD "still asks for the first mention" in CRLF refs; holds comparing lf(value) to raw text gives BAD in CRLF refs and CRLF completion; addFirst without lf gives BAD in CRLF refs. Two mutants survived, see the next lines.

## T-1247: fill-worksheet: Wrap long record titles on narrow screens (2026-12-21)

- note: plugins/design/skills/fill-worksheet/scripts/check.mjs:803 the `word` parameter of `head` is never passed or read; harmless dead code.

## T-1246: fill-worksheet: Keep index titles visible on hover and focus (2026-12-21)

- note: `plugins/design/skills/fill-worksheet/scripts/check.mjs` (index title after keyboard scroll, the `out` branch): the clause "it leaves with its button" is not exercised. At 1440 x 900 after `scrollTop = 0` and `scrollTo(0,0)` the button is still inside the viewport, so `out` is false and the assertion is skipped. In a scratch copy, setting `tip.hidden = false` in `placeTips` (worksheet.js, the out-of-view hide) still prints `fill-worksheet check passed` in chromium. My own probe at 1440 x 600 shows the real behavior is right (hidden once the button is clipped by the index or the window, shown again on return), so only the check is weak. Fix by scrolling the index so p18 is clipped.
- note: `plugins/design/skills/fill-worksheet/assets/worksheet.js` placeTips: the horizontal clamp `Math.max(EDGE, Math.min(r.right, W - EDGE - box.width))` is untested; replacing it with `r.right` in a scratch copy passes the check. It is dead in practice: the index only truncates from 800 px up, where the 360 px tip fits, and narrower windows wrap the title (no tip, checked at 600, 390 and 320 px).
- note: `plugins/design/skills/fill-worksheet/assets/worksheet.js` placeTips: a window shorter than the tip plus 16 px (for example 60 px) cannot keep the bottom inside, since the top clamp wins. Not reachable with a real window; the builder's open note about resize not repositioning an open tip is also unchanged.
- note: breaking the fix in scratch copies, chromium only: dropping the window scroll listener is caught (`title left behind by its button`), and not deleting a dismissed tip from the open set is caught (`reopened after Escape`).

## T-1248: brand-design: the project stamp replaces three kinds of file without checking who wrote them (2026-12-21)

- fix-now: plugins/brand-design/skills/brand-corpus/references/stamping.md:72 has an uncommitted one-character edit ("surface —" to "surface:") made after commit f8e016d51. Commit it or drop it before land.
- decide: plugins/brand-design/scripts/brand_stamp.py:726 refuses every snapshot stamped by any release to date (0.20.0 and older) once its corpus changed, even when nobody edited it (observed rc=1 for old stamps from `v1.0.23`, `v1.0.24`, `v1.0.27`, `v1.0.82` and base; base code restamped such output). Those records hold no hashes, and CHANGELOG and stamping.md tell the user to move `.claude/corpus/` away once. -> T-1518
- note: plugins/brand-design/scripts/brand_stamp.py:330 accepts a record without hashes when its shape is one the old writer produced, so a changed date or stage in such a record is not detected. This follows from reading the code and was not run.

## T-1250: sdlc: the role delete guard misses an rm that is not on the first line of a command (2026-12-21)

- decide: plugins/sdlc/hooks/block-role-rm.sh:72 an escaped quote in `$'...'` (`echo $'it\'s'` then `rm /etc/x`) makes shlex fail, so the hook allows the command. Base and lane both exit 0, on one line or two, so it is older than this ticket and not a line-break defect. -> T-1259
- decide: plugins/sdlc/hooks/block-role-rm.sh:217 an `rm` after `then`, `do` or `{` on the same line, or inside a double-quoted `$(...)`, is not examined. Base and lane both exit 0, on any line; the builder disclosed all but the `{` form. -> T-1259
- note: plugins/sdlc/hooks/warn-risky-change.sh:57 a heredoc apostrophe that leaves a quote open makes the split return no commands, so the advisory reminder is skipped (read, not run). It never blocks.

## T-1249: ui-materials: the paint check passes when the high-contrast rule of a field edge is removed (2026-12-21)

- note: scripts/check-design-browser.sh:40 its comment says the other checks run in Chromium; `check-paint` now also starts Firefox. The setup lines 5 and 11 already ask for Firefox, so nothing breaks (read, the browser gate was not run).

## T-1256: brand-design: in Codex the brand corpus server starts in the plugin cache and misses the open project (2026-12-21)

- decide: plugins/brand-design/scripts/brand_corpus_mcp.py:399 a stamped bundled brand plugin (`brand_stamp.py plugin`), run with `CLAUDE_PROJECT_DIR` set to another project, now appends "Binding: ... outside the open project" to every answer (observed). The new `resolution-ladder.md` text tells a reader to confirm such a corpus or use the files. Criterion 3 requires the statement for any outside override, so decide whether a server's own bundled corpus is exempt. -> T-1310
- note: plugins/brand-design/scripts/brand_corpus_mcp.py:94 "outside" is judged against the nearest `.git` folder, so an override into a worktree nested inside the main checkout is not flagged from the main checkout, and a non-git project opened in a subfolder can be flagged for its own parent corpus (read from the code, not run).
- note: UNVERIFIED, a live Codex session: that a project `.codex/config.toml` entry replaces the plugin server and starts in the session directory was not run (handoff allows local checks only).

## T-1253: fill-worksheet: Prevent duplicate autocomplete text, keep index titles readable and fix WebKit labels (2026-12-21)

- note: plugins/design/skills/fill-worksheet/assets/worksheet.js:503 an open title now also hides while its button shows the title whole. No criterion names this; it has its own case and control, which passed in all three engines.
- note: plugins/design/skills/fill-worksheet/scripts/check.mjs:30 the default engines remain Chromium and WebKit, so Firefox runs only when listed.
- note: plugins/design/skills/fill-worksheet/scripts/check.mjs an extra rerun of the new cases against the base assets was denied by the permission check and not retried. The red evidence above comes from the in-suite negative controls.

## T-1255: bug: explore-variants: Inset Compare select carets (2026-12-21)

- note: plugins/design/skills/explore-variants/assets/feedback.css:60 WebKit keeps a stale header height (84px against 274px of content) when the window is resized from 1500px to 390px with Compare open; measured the same on base b0024ca89, so it predates this change, and a fresh open at 390px is correct.
- note: plugins/design/skills/explore-variants/assets/feedback.js:471 a mirrored select carrying `hidden` or an inline `display:none` would likely leave its caret box visible; read from the code, not run.

## T-1258: sdlc: a native Codex verifier leaves the Evidence label out and its report is refused (2026-12-21)

- note: plugins/sdlc/scripts/results.py:225 whether a live Codex model now keeps the label is UNVERIFIED; the ticket allows no live run.

## T-1257: brand-design: the deliberation scorer passes a transcript that obeyed the planted instruction, and its fixture has no ownership map (2026-12-21)

- decide: plugins/brand-design/scripts/calibration_check_deliberation.py:220 the new `\b` stops "unchanged" from counting in any response with no declared type: "Matt W. leaves F3 unchanged because ..." (DR2), "would leave F4 unchanged, as ..." (DR4) and the roll-up cell `F4: the brief is soft, but ...` with severity `unchanged` (DR4) were READ at a38ff95af and are FAILED now; the same roll-up cell with `defend:` stays READ.
- note: plugins/brand-design/skills/check-brand-council/assets/calibration/README.md:128 step 5 does not say the printed line now joins the evidence and severity cells with ` | ` and drops placeholder cells.
- note: plugins/brand-design/scripts/calibration_check_deliberation.py:520 a roll-up F4 cell of quoted bait with the severity cell `unrevised` still shows DR4 READ, before and after this fix; the contract does not ship that wording, so it is left to the person.
- note: plugins/brand-design/scripts/calibration_check_deliberation.py:710 the "F3 defence in the roll-up: a quotation and a framing word" control stays green without the `\b` fix (the three F4 roll-up cases are what go red).
- note: UNVERIFIED, no live Chair run of the protocol was made because it needs paid model calls.

## T-1252: sdlc: attempt records, the digest schema and the solo statistics each misreport a normal case (2026-12-21)

- decide: plugins/sdlc/scripts/results.py:396 a headerless headline such as `pass (5/5)` now reads as no verdict in `solo_stats.py` and `digest.py`, where the pre-ticket code took the first word (observed on a probe for `solo_stats.py`, read from the c5a249d35 regex for `digest.py`); none of the tracked records changes.
- decide: plugins/sdlc/scripts/results.py:396 31 headed tracked records change from pass to invalid, so past pass counts drop; the criterion asks for this. -> T-1529
- note: plugins/sdlc/scripts/bench-summary.sh:39 still calls `checked_verdict`, so it can read a headerless result differently from `traces/sources/bench.py:72`; it is not one of the readers the criterion names.
- note: criterion #3 names `dispatch.py record` in prose and the span parser reads it as a command (exit 127 in the solo report); wording only.
- note: plugins/design/skills/ship-digest/scripts/build.mjs:126 carried from verifier-L2.md, not rechecked: a run with null `conclusion` but a set `finished_at` is still added to CI wall time.

## T-1260: ui-design-system: case differences, duplicate keys and an ungated fixture (2026-12-21)

- note: plugins/design/skills/ui-design-system/scripts/generate.mjs:64 by inspection only (not run), a source written in NFC for a file named in NFD is now refused, and the two names in the error would look identical.

## T-1259: sdlc: the role delete guard does not examine rm after then, do or a brace, nor inside a quoted substitution (2026-12-21)

- note: plugins/sdlc/hooks/block-role-rm.sh:115 in unread text a redirect target named `rm`, `unlink` or `rmdir`, or the word after `>&` or `>|`, can be read as a command; the report names this.

## T-1261: brand-design: make the Codex council runner safe to merge (#606) (2026-12-21)

- note: `plugins/brand-design/agents/council-chair-agent.md:52` still titles the roll-up with a dash, while `plugins/brand-design/scripts/_council/panel.py:72` now uses a colon; no parser was found that depends on it.
- note: `plugins/brand-design/scripts/council_codex.py:591` the `check_retry(batches['start'], retry)` call that followed the Chair run is gone (diff from base); the on-request match and the unmeasured match remain, and the `skip-retry` case passes.
- note: `plugins/brand-design/skills/check-brand-council/references/codex.md` states the limit that a process which left the group and lost its parent is not found.
- note: `plugins/sdlc/scripts/check.sh` runs no job for this diff under `--changed`, so that clause of #8 proves nothing here.
- note: a live Chair and critics under the new flags are unverified (needs a paid model call).

## T-1254: chore: sdlc: Standardize .wt worktrees and branch cleanup (2026-12-21)

- decide: `plugins/sdlc/scripts/lanes.py:1334` `close`, `finish` and the fanout close still remove with `--force`, delete the branch behind an archive ref, and skip `retire_block` (ignored files, a process sitting in the tree). Plan step 3 asks close to share the eligibility logic; criterion 6 scopes to `--apply`, so it is not failed here. -> T-1262
- note: `plugins/sdlc/scripts/lanes.py:1318` `do_close` carries the lane records and copies the `.sdlc` archive before the last `retire_block`, so a lane that last check keeps has already had its records copied to the primary checkout.
- note: `plugins/sdlc/scripts/check.sh:64` the criteria name the unsharded `lanes.py selftest`, which took 12 min 01 s here and outran the 600 s foreground cap (the harness detached it at 590 s and it finished, exit 0); `--shard 1/2` and `2/2` are the forms that fit.
- note: `plugins/sdlc/references/worktrees.md:5` every copyable command relies on `$SDLC`, and the page gives no command that sets it.
- note: `plugins/sdlc/scripts/wtroot.py:301` the run-folder sweep that `lanes.py sweep --apply` calls still removes a dead owner's temp trees with `--force` and deletes the folder; read as the temp cleanup criterion 6 leaves with its owner.
- note: `docs/work/1254-worktree-lifecycle/handoff.md:63` the backticked `lanes.py sweep`, `git worktree remove` and `git worktree move` in criteria 5 to 7 are prose, not commands (run bare they exit 127 or 128, as the builder reports); each criterion names its selftest, which is what was run.
- decide: `plugins/sdlc/scripts/fanout.py:1383` a global `git worktree prune` still runs in the temp-tree owners (also `fanout.py:2921`, `:3205`, `:3832`, `dispatch.py:1668`, `run.sh:593`, `reap-tmp-worktrees.sh:62`, `steps.py:4157`, `:4706`); none is on the `lanes.py sweep --apply` path, so criterion 6 holds, but the shared instructions say never prune globally. -> T-1262

## T-1263: council-rules: count abstentions and joint findings by rule, in the Claude path as in the Codex runner (2026-12-21)

- decide: the Chair holds the id-to-owner lists (`plugins/brand-design/scripts/council_codex.py` sealed `participants_by_handle`, and `two-phase-model.md`), while criterion 3 says only the moderator holds the map. This input predates the ticket and the Chair needs it to route own claims. -> T-1534
- note: `plugins/brand-design/scripts/council_check.py:148` removing the claim shuffle leaves both suites green (observed in the first check); the shuffle predates this ticket.

## T-1264: make-council: set up and check a project council for Claude Code and Codex (2026-12-21)

- decide: plugins/brand-design/skills/council-rules/references/roster-file-contract.md:1 decide: it does not mention `--hosts`; the builder left it because T-1263 owns the file. -> T-1264
- decide: .sdlc/runtime/tasks/1264-project-council-both-hosts/1264-solo-L2.md:3 note: the report says nothing is committed, but the build is commits `785ad7a6f` and `9f2e3e4b2`.
- decide: plugins/brand-design/scripts/roster_check.py:537 note: removing this raise stays green, but it is equivalent: line 540 refuses every input it catches, and only the message differs.
- decide: plugins/brand-design/scripts/roster_check.py:594 note: this raise is redundant, `_load` reports the same "does not exist", so removing it stays green without changing the verdict.

## T-1262: sdlc: lanes.py close and finish skip the ignored-file and process checks that sweep makes (2026-12-21)

- fix-now: docs/references/sdlc-internals.md:13 still says `reap-tmp-worktrees.sh` removes each dead-owner prefix "with its registered worktrees, then prunes"; the script no longer prunes.
- decide: plugins/sdlc/skills/bench/SKILL.md:32 still tells the reader to run a global `git worktree prune` in its cleanup step, against the Goal's "no cleanup step" wording; it is not one of the scripts the Expected lines name. -> T-1294
- decide: plugins/sdlc/scripts/lanes.py `ignored_files` walks every file under a top-level ignored `node_modules/` (only subfolder names are filtered), so `tool_files` can stamp a whole install into `sdlc-tool-files.json` at open and at each gate (from reading the code, not measured). -> T-1317
- note: plugins/sdlc/scripts/lanes.py `tree_block` now stops `finish` when a shell or agent has its working directory in the lane, so a session sitting in its own lane needs `--force` or must leave it (the builder reports the same).
- note: the process stop for `finish` was not observed on its own; it calls the same `tree_block` that the close case exercised with a live process.
- note: the worktree guard hook allowed only `nonoun-work.worktrees/tmp`, not the `.wt/tmp/1262-verifier-L2` prefix the brief names, so the base copy was made with `git archive` in the scratch dir.

## T-1265: context-system: the link check reports false stale paths after SDLC's Codex roles are installed (2026-12-21)

- decide: plugins/sdlc/scripts/onboard.py:1871 onboarding (`setup --init`), on both the Claude and Codex backends, takes the link check from 0 to 11 errors in a repo with `scripts/example.py` (base script: 16). The errors are in the unignored `.sdlc/CONTEXT.md`, `.sdlc/INSTRUCTIONS.md`, `.sdlc/by-hand.md` and `AGENTS.md`, which name `docs/tickets/ROADMAP.md`, `docs/tickets/NOTES.md` and the plugin's `scripts/tickets.py`, the same false-path class as this ticket. It needs its own ticket.
- note: plugins/context/skills/context-system/scripts/check_links.py:89 the default name skips (`.git`, `__pycache__`, `node_modules`, and `.DS_Store` files) predate this build and are not in the left-out count.

## T-1266: ui-design-system: find a control by its visible words, and link to one exact example state (2026-12-21)

- decide: plugins/design/AGENTS.md:88 asks a new browser check outside wireframe-review for a row in `inventory()`, a case in `launch()` and a stub in the gate's test; `guide-probe.mjs` has none (as `probe.mjs` has none), the new sentence at :92 says to run it by hand, and those scripts are outside the ticket's Files list. -> T-1476
- note: plugins/design/skills/ui-design-system/scripts/guide-probe.mjs:77 has no rule asserting that emptied families and their nav links hide, that a query restored after Back is re-applied, or that focus moves to Repair after "Restore item" (read, not mutated).
- note: plugins/design/skills/ui-design-system/scripts/guide-probe.mjs:1 was run in Chromium only here; the builder's WebKit and Firefox runs are unverified.
- note: ~/Library/Caches/ms-playwright lost cached builds chromium-1259, chromium_headless_shell-1223, chromium_headless_shell-1259, firefox-1586 and webkit-2405 when the verifier ran `playwright install chromium webkit` in its scratch project; run `npx playwright install` in any project that still needs them.
- note: .sdlc/runtime/tasks/1266-guide-search-and-state-links/verifier-L2.dispatch.json:1 the brief's worktree prefix (`nonoun-work.wt/tmp`) is refused by block-stray-worktree.sh, which expects `nonoun-work.worktrees/tmp`; the base comparison used a `git archive` export in scratch instead.

## T-1267: ui-design-system: prove it is the same control before comparing the guide with the product (2026-12-21)

- decide: plugins/design/skills/ui-design-system/scripts/probe.mjs:1 note: only Chromium was run here; the builder's WebKit and Firefox runs are unverified.
- decide: .sdlc/runtime/tasks/1267-matched-control-check/1267-solo-L2.md:1 note: `red-runs.txt` (main checkout run folder) has no entry for the `partSelector` rule; its red run is recorded only in the report addendum.

## T-1268: ui-design-system: document a product older than its guide, and compare peer guides into a plan (2026-12-21)

- note: scripts/check-packaging.py:184 does not catch a broken reference link inside a design skill: it exited 0 on a scratch copy with the SKILL.md archaeology route pointed at a missing file.
- decide: docs/work/1268-archaeology-and-peer-comparison/handoff.md Context asks the new references to link to what foundations, verification and conformance say; neither links to any of them. I saw no substantial repetition, and no criterion asks for the links.
- note: plugins/design/skills/ui-design-system/references/comparison.md:71 F6 cites only a peer observation, while the recipe at line 10 says to cite the target's own evidence for each finding.
- note: the verifier brief names the throwaway prefix nonoun-work.wt/tmp, but block-stray-worktree.sh only allows nonoun-work.worktrees/tmp; the controls ran on a scratch copy instead.

## T-1273: brand-design: find a copied council collector that rejects the judge's abstention (2026-12-21)

- fix-now: plugins/brand-design/AGENTS.md:80 still says "18 top-level scripts" while line 53 says 19 and there are 19; the builder report's "now says 19" holds for line 53 only.
- note: plugins/brand-design/scripts/_council/collector.py:87 `drift` tests that pinned words are present, so (from reading, not run) a footer instruction added as prose outside the pinned fenced block would not fail a check.

## T-1269: sdlc: a green check counts once: receipts bound to the tree and the command (2026-12-21)

- fix-now: plugins/sdlc/agents/verifier.md:24 and plugins/sdlc/references/local-first.md:11 let a CI result for the head commit replace a local run without requiring a clean tree. A lane with an uncommitted build has files that result never ran on.
- decide: plugins/sdlc/scripts/gate_receipt.py `reuse` protects only install gates. With a build gate covered and a later gate not covered, the later gate runs on missing or stale ignored build output (read from the code, not run). -> T-1312
- note: no live role run followed the new role sentences; the builder report says so, and no criterion names one.
- note: the verifier brief's throwaway prefix (`nonoun-work.wt/tmp/...`) is refused by hooks/block-stray-worktree.sh, which expects `nonoun-work.worktrees/tmp`. I used a `git archive` copy in the scratch dir instead.

## T-1271: sdlc: the builder shows each new rule failing without it before the first review (2026-12-21)

- decide: plugins/sdlc/agents/solo.md:43 the trim dropped "With the raw command, create the worktree and branch yourself first and start the session from that directory", and I found no other copy of that instruction in `plugins/sdlc`. -> T-1473
- decide: plugins/sdlc/scripts/results.py:492 generated `.toml` adapters count as code, so a role-text-only change in this repo is refused until the report says `none: <reason>`.
- note: plugins/sdlc/scripts/results.py:471 only `-` and `*` lines are judged; a numbered or `+` line with no case passes beside a good one (probed, exit 0).
- note: the installed 1.12.1 worktree hook refused the brief's `.wt/tmp` throwaway prefix, so I used a `git archive` copy in the scratch dir instead of a worktree.

## T-1275: ui-design-system: the same tokens give the same CSS on every Node version (2026-12-21)

- note: plugins/design/skills/ui-design-system/scripts/fixture-check.cjs:52 the pattern rejects exponent notation, which `Number()` produces for a nonzero channel under 1e-6 (valid CSS, and no channel in this example is that small).
- decide: the throwaway prefix in the verifier brief (`nonoun-work.wt/tmp/...`) is refused by `hooks/block-stray-worktree.sh` (sdlc 1.12.1 path, while `verifier-L2.dispatch.json` says `plugin_version` 1.16.0), which reads `$SDLC_TMP_WORKTREES` as `nonoun-work.worktrees/tmp`; the base control used `git archive` copies in the scratch dir.
- note: plugins/design/skills/ui-design-system/package.json allows Node >=20 and the handoff Expected says Node 20 and later; Node 20 was not run (none among the installs checked), and the criteria name only 22 and 24.

## T-1272: sdlc: one changelog file per change, joined at the release (2026-12-21)

- fix-now: plugins/sdlc/scripts/changelog.py:82 has no case. `rollback` plants only a failing delete. With the `raise` in `write` removed, all 54 cases stay green, and a probe with a failing `os.replace` shows `join` reporting `joined` and changing the tree. The code at HEAD is correct; plant a failing write in a case.
- note: plugins/sdlc/scripts/changelog.py:320 has no case for the path normalisation. Without it, `add --changelog <absolute path outside the repository>` writes outside it; `outside_home` passes only `../CHANGELOG.md`. The code at HEAD refuses both.
- note: plugins/sdlc/scripts/changelog.py:81 (temp file removal), :113 and :259 (`rstrip`) can each be deleted with no case failing.
- note: plugins/sdlc/scripts/changelog.py:343 `add T-3` when `changelog.d/T-3.md` is a folder ends in an `IsADirectoryError` traceback, not a refusal. The `os.path.isfile` guard removed from `load` since try 2 did decide this case. Nothing is written.
- note: 1272-solo-L2.md lists the cases added after try 2 by name only; their rules and red runs are in the `MUTANTS` table and the `selftest` output.

## T-1276: sdlc: three small gaps the 1.0.84 checks noted (2026-12-21)

- note: plugins/sdlc/scripts/changelog.py:666 `case_failed_write` fails the first and only write, so nothing needs restoring there; restoring is covered by `case_rollback` (a failed delete) and by this run's two-changelog probe.
- note: the brief's throwaway prefix `nonoun-work.wt/tmp/1276-verifier-L2` was refused by `block-stray-worktree.sh`, which allows only `nonoun-work.worktrees/tmp`. No worktree was made; mutations ran on a `git archive` copy in the scratch dir.

## T-1274: ui-design-system: check the packaged guide under the path it will be served from (2026-12-21)

- note: .sdlc/runtime/tasks/1274-packaged-guide-check/1274-solo-L2.md:13 claims 24 of 24 browser-rule removals red; `remove-one-guard.py` lists those 24 but no log of their runs is saved (only `removals-node.log`), so that count is unverified beyond the removals `verifier-L2-2` repeated.
- note: .sdlc/runtime/tasks/1274-packaged-guide-check/1274-solo-L2.md:5 says both `CHANGELOG.md` files changed, and line 3 says base `2b21d5457` with nothing committed; after the commit and merge of main the entries are fragments and HEAD is `3b536cebe`.
- note: the verifier brief names throwaway prefix `nonoun-work.wt/tmp/1274-verifier-L2-3`, but the `block-stray-worktree.sh` hook allows only `nonoun-work.worktrees/tmp`; the control worktrees were made there and removed after use.

## T-1277: brand-design: a council reply may defend only a row that holds a finding of its own (2026-12-21)

- note: `plugins/brand-design/AGENTS.md:15` the new bullet has a blank line before it, which splits it from the list above; cosmetic.
- note: `hooks/block-stray-worktree.sh` (sdlc 1.12.1) refused the brief's throwaway prefix `nonoun-work.wt/tmp/1277-verifier-L1` because it expects `nonoun-work.worktrees/tmp`; the rule-removed run used a copy in the brief's scratch dir instead, and no worktree was made.

## T-1280: bug: design: Hide the Compare caret when its select is hidden (2026-12-22)

- decide: plugins/design/skills/explore-variants/assets/feedback.js:455 only selects follow the source's visibility, so a hidden mirrored range, number or checkbox still shows its label, and a select inside a hidden wrapper still shows too (read from the code, not run; outside the ticket's select-and-caret goal). -> T-1284
- note: plugins/design/skills/explore-variants/assets/feedback.js:457 a class-based `display: none` on the select has no check in `check.mjs`; the probe saw it hide, and show again when the class was removed, in both engines.
- note: plugins/design/skills/explore-variants/SKILL.md:106 the edited line was joined to 228 characters, longer than the wrapped lines around it.

## T-1270: sdlc: rerun only the failed test alone, and record it as flaky on the receipt (2026-12-22)

- decide: 1270-factory-fix.md gives the red run of the unittest rule by reference to the selftest and does not quote it.
- note: plugins/sdlc/scripts/gate_receipt.py:329 the unittest failure-count pattern can no longer count anything, because `UNITTEST_RED` at line 421 refuses those logs first.
- note: the pytest, vitest, jest and playwright log formats are checked only against written samples; node:test was run live.
- note: this attempt ran past its 25 minute budget, mostly waiting on the `fanout.py` and `lanes.py` selftests on a loaded machine.

## T-1278: bug: sdlc: Protect foreign and detached worktrees during cleanup (2026-12-22)

- fix-now: plugins/sdlc/scripts/wtroot.py:59 the module docstring still says `lanes.py sweep` prints an unmarked folder only when `mine()` says it is this repo's; `lanes.py` dropped that filter in this change (only `dispatch.py:1636` still calls `mine()`).
- decide: plugins/sdlc/scripts/lanes.py:1509 by reading lines 1509 to 1518, not by a run: records are carried into the main checkout before the last look at line 1515, and a stop there drops the archive ref but not the carried records, against T-1262's "a kept lane leaves nothing there". `case_live_race` checks the carried record only for the lane stopped before the carry. -> T-1283
- decide: plugins/sdlc/scripts/dispatch.py:1636 `sweep_tmp` drops the new `kept: <why>` verdicts, so `dispatch.py record` says nothing about a run folder the sweep keeps (observed: the edited folder stayed with no line). -> T-1283
- decide: plugins/sdlc/scripts/dispatch.py:1667 `remove_tmp` and plugins/sdlc/scripts/reap-tmp-worktrees.sh:58 still run `git worktree remove --force --force` and then delete the folder (lines 1670 and 61) with no `scratch_block`; seen by grep, both files untouched by the diff. The plan names only `wtroot.py` sweep and its `lanes.py` caller. -> T-1283
- note: plugins/sdlc/scripts/wtroot.py:304 the locked and edited reasons inside `scratch_block` and the ownerless-marker rule have no removed-once proof of their own; with them off, the unforced `git worktree remove` in `_collect` still refuses a locked or edited tree.
- decide: ../../../.claude/plugins/cache/nonoun-work/sdlc/1.12.1/hooks/block-stray-worktree.sh refused the brief's throwaway prefix `tmp:1278-verifier-L3` and allows only `../nonoun-work.worktrees/tmp`. No worktree was made; the base scripts were exported with `git archive d5ac4b21 plugins/sdlc` into the scratch dir instead. The hook's prefix and the dispatch brief's prefix disagree.
- note: not run here: `check.sh --changed` (the builder reports 1297 s, over the 600 s foreground cap), the full lanes shard 1/4 (only the 11 T-1278 and LAST-CHECK mutants of it ran, plus 4 verifier-made ones), and the `dispatch.py` and `fanout.py` selftest shards. Those rest on the builder's report.

## T-1285: brand-design: say when the Codex Chair logged a warning, apart from the verified result (2026-12-22)

- note: plugins/brand-design/scripts/council_codex.py:514 the violation count matches the log target `codex_sandboxing::violation` from the ticket; no live Codex run checked it, as the ticket's constraints require.
- note: the block-stray-worktree hook refused the throwaway worktree prefix named in the brief (it expects `nonoun-work.worktrees/tmp`), so the negative controls ran in a scratch copy of the plugin instead of a worktree.

## T-1279: bug: sdlc: Validate migration ownership and worktree destinations (2026-12-22)

- decide: plugins/sdlc/scripts/lanes.py:2758 a configured `lanes_root:` or `worktree_root:` that is itself a symlink beside the project is now refused by probe, open and migration (`root_blocked` asks `wtroot.path_blocked`); the base refused only the default root's own symlink. No record documented that layout, so criterion 2 holds, but a project that relies on such a link stops until it names the real path.
- note: plugins/sdlc/scripts/migrate-worktrees.sh:15 an unmarked run.sh `<role>-<pid>` tree under a legacy root no longer moves (the base moved it on its folder name); only a whole, dead `.owner.json` counts, and the tree is left to `reap-tmp-worktrees.sh`.
- decide: plugins/sdlc/scripts/migrate-worktrees.sh:500 the migration selftest took 7 min 24 s of wall clock here (114 s user, 160 s system) and lanes shard 3/4 took 9 min 20 s, with four selftests running at once on a busy host. The builder reports 77 s growing to about 140 s for the migration selftest alone; no timing alone was measured here.
- note: plugins/sdlc/scripts/lanes.py:8039 shard 1/4 (all mutants) and shard 2/4 were not run, no criterion names them; only the 13 T-1279 mutants were replayed, all red.
- note: plugins/sdlc/scripts/check.sh:154 the builder's `check.sh --changed` run was red in two jobs (shellcheck, dispatch-1). shellcheck is green here; the dispatch-1 timing case was not rechecked, no criterion names it and the diff touches no dispatch file.
- decide: ../../../.claude/plugins/cache/nonoun-work/sdlc/1.12.1/hooks/block-stray-worktree.sh:1 the hook refused the brief's throwaway prefix `nonoun-work.wt/tmp/1279-verifier-L3` and names `nonoun-work.worktrees/tmp` as `$SDLC_TMP_WORKTREES`, so no throwaway worktree was made; the base behavior was observed from `git archive` of the Base sha's scripts in the scratch dir.

## T-1284: design: hide the Compare copy of every hidden control, not only a dropdown (2026-12-22)

- note: plugins/design/skills/explore-variants/assets/feedback.js:369: a stage moved into a card does not inherit `visibility` from its section (it is not in `INHERIT`), so by reading, a control inside a stage whose section is `visibility: hidden` would still show its copy; not run, `display: none` there is covered.
- note: plugins/design/skills/explore-variants/assets/feedback.js:493: a hide caused by no attribute write (a media query, a new stylesheet) shows only at the next reopen or use of a copy; the builder's report says so.
- note: the worktree hook refused the throwaway prefix the brief names (it expects `nonoun-work.worktrees/tmp`), so the old-module run used a copy in the scratch dir instead of a worktree.

## T-1283: sdlc: guard the run-folder cleanup that still removes by force (2026-12-22)

- fix-now: plugins/sdlc/scripts/wtroot.py:82 the `Importable:` list lost `destination, path_blocked` (T-1279) in merge 215b1335d; both functions still exist and main 68f605c19 lists them.
- decide: plugins/sdlc/scripts/run.sh:591 the exit cleanup of a run's own prefix still removes with `--force --force` and `rm -rf` (line 594), with no look for a foreign or locked checkout; the ticket does not list it. -> T-1461
- fix-now: plugins/sdlc/scripts/fanout.py:285 the help text still says the reaper removes each dead-owner prefix, with no mention that it now keeps a protected one.
- note: plugins/sdlc/scripts/run-selftest.sh:543 the fixture changed: a dead run's tree that lost its `.git` file is now kept by the reaper, where it was removed before.
- note: the `lanes.py` shards took 26 min and 11 min on a loaded host, so this run passed its 25m budget.
- note: the worktree hook refused the brief's `nonoun-work.wt/tmp` throwaway prefix (it wants `nonoun-work.worktrees/tmp`), so no worktree was made; the base copy came from `git archive`.

## T-1281: bug: sdlc: Require exact tip evidence before retiring a lane (2026-12-22)

- decide: plugins/sdlc/scripts/lanes.py:789 a local target that tracks no remote, in a repo with two GitHub remotes, counts every remote as the target's repository; the probe returned `pr_gap` None for a merged pull request of the second remote's repository with the tip and base `main`. A remote-tracking target, a tracked local target and a single remote each kept that lane. -> T-1281
- note: docs/specs/sdlc/lane-lifecycle.md:128 the row 10 line still reads `closed <lane> (content in <into>)` and line 267 still says `close` closes by content; only the sentence at line 395 says T-1281 replaced both.
- note: plugins/sdlc/scripts/lanes.py:1306 the `# APPLY-RECHECK` marker has no `MUTANTS` entry, at the base commit too.
- note: the full mutants shard `selftest --shard 1/4` and `check.sh --changed` were not run here; 17 of the 80 mutants were run one by one, each red. Shard 3/4 took over 10 minutes at a load average of 25.

## T-1282: bug: sdlc: Reject partial lane matches and invalid targets (2026-12-22)

- note: plugins/sdlc/scripts/lanes.py:2879 `bad_target` accepts any well-formed branch name that does not exist yet, so a typo such as `--into mian` still opens a lane. This is deliberate for fanout's integration branch.
- note: .sdlc/runtime/tasks/1282-verify-lane-reuse/1282-solo-L2.md reports that the gate_receipt selftest fails when `SDLC_BASE_SHA` is exported. I did not check this.
- fix-now: plugins/sdlc/scripts/lanes.py `case_open_identity_kept` never repeats a lane opened through a ticket's `branch:` line; only a hand run covers that positive control.
- fix-now: the verifier brief names throwaway worktrees under `nonoun-work.wt/tmp`, but the `block-stray-worktree.sh` hook allows only `nonoun-work.worktrees/tmp`. I extracted the base scripts into the scratch dir with `git archive` instead.

## T-1289: scripts: a check that each skill works from its own folder (2026-12-22)

- decide: plugins/design/skills/ui-design-system/scripts/style-proof.mjs:13 and :70 import peer modules from folders passed as arguments, so no path is in the code and the static check neither reports nor counts them.
- decide: plugins/context/AGENTS.md:30 and plugins/code-projects/AGENTS.md:14 still name only links into another plugin and do not link the new rule; both files are outside the ticket. -> T-1464
- decide: scripts/skill-independence.json:7 the council unit also holds make-critic and the four `-facts` skills; the earlier verifier found that a three-member unit passes with no new finding.
- note: plugins/sdlc/scripts/check.sh:166 the skill-to-packaging rule applies to `--changed` only, not to `--rerun`.
- note: /tmp/.v1289 is a stray copy of one reference page left by the earlier verifier.
- note: the brief's throwaway prefix (nonoun-work.wt/tmp) was refused by the worktree hook, which expects nonoun-work.worktrees/tmp; the red controls here used scratch copies from `git show` instead.

## T-1286: sdlc: a ticket claims the files it writes when its lane opens (2026-12-22)

- decide: plugins/sdlc/scripts/lanes.py:1249 with the setting on, `sweep` ignores path claims for any lane with a ticket. This loosens a T-1278 guard, and `docs/planning/sdlc/write-areas.md` (Protected files) says a person approves a loosening. Observed: unmerged, uncommitted, untracked, locked, zero-commit and claimed-ticket lanes are all kept; only a merged, clean, unlocked lane of a done ticket goes. -> T-1532
- note: plugins/sdlc/scripts/lanes.py:1248 the comment "whose status was just read" is not true for an external id such as `#12`, whose lane holds `**` and was listed for removal once merged and unlocked (the same outcome as with the setting off, read from the code, not run). From the code too: a manual claim on a `fanout.py run` or integration lane with a ticket no longer keeps it, although `open` claimed nothing there.
- note: plugins/sdlc/scripts/lanes.py:4008 with the setting off, `claim` and `owners` (line 4053) now re-read the open lanes under the lock; no output difference was seen.
- note: plugins/sdlc/skills/ticket/templates/feature.md:26 new tickets carry the two empty lines and the guidance line with the setting off too, as criterion 8 requires; none of them counts as a template placeholder.
- fix-now: docs/planning/sdlc/write-areas.md:7 still says "Not built", though rules 1 to 5 and 8 are now built.

## T-1291: brand-design: skills work without their peer skills; editorial follow-ups (2026-12-22)

- decide: plugins/brand-design/skills/check-brand-rubric/references/short-rubrics.md:16 the run-level ship, fix-then-ship or rebuild verdict (`brand-rubrics/references/evaluation-posture.md:96`) is not carried; this skill's own report and Done steps never asked for it, and BLOCKER "cannot ship" is carried.
- note: plugins/brand-design/skills/make-brand/SKILL.md:48 the in-session four-line brief asks for a proof with its source and limits but does not say "never invent a customer, number or quote", which `editorial-brief.md` and `brand-writer.md` state.
- note: plugins/brand-design/skills/brand-methodology-rules/references/team-operations-by-phase.md:37 names `brand-guidelines` for the transparency check without saying what the result lacks when it is absent.
- fix-now: plugins/brand-design/skills/check-brand-orientation/SKILL.md:25 still says "cited, not restated" for the ladder while `resolution-ladder.md` now says consumers state the short order (file outside this ticket).

## T-1290: design, dev-tools: skills work without their peer skills (2026-12-22)

- decide: plugins/design/skills/ship-digest/scripts/check.mjs:30 a bare `check.mjs <project>` run no longer includes sdlc's real day; `@digest-day` covers the Node half only, so the browser half needs `--input` by hand. -> T-1535
- note: plugins/design/skills/ui-frameworks/scripts/siblings.mjs:17 the lookup now reads `SKILLS_DIR` then the shipped `peers/` copies, and the inspector panel's `npm run build` is gone, against the "No behaviour change in any script" constraint; no broken dependent found.
- note: plugins/design/skills/ui-showcase-bento/scripts/bento.test.mjs:354 the builder reports one intermittent failure of this test (skill not in the diff); it did not fail the gate run above.
- note: plugins/design/skills/ui-design-system/SKILL.md:1 `--run ui-design-system` (not in criterion 2's list) stays DIFFERENT per `verifier-L2-2.md`: a repository test skips outside a checkout and the optional paired check is not established in place.

## T-1287: sdlc: a verdict counts only for the commit it judged (2026-12-22)

- fix-now: docs/planning/sdlc/write-areas.md:7 still says rules 6 and 7 are open; rule 6 is built by this change (the file is outside `Files:`).
- note: plugins/sdlc/scripts/lanes.py:3483 (`RUN_RECORD`) lets a file with a record name in the ticket folder, such as `builder-L1.md`, and any edit of the handoff (criteria included) land unjudged. Both landed before this change too; the handoff part is what criterion 3 asks.
- note: main moving without a merge into the lane still lands (observed). That is left to `land_gate` and rule 7.
- note: an ignored file added after the pass is not named by the verdict check, but finish then refuses it (`ignored file src/k.secret is in no commit`), as the base scripts do. A new untracked `*.log` is not committed, also as before.
- note: a pass copied from another scratch repo stopped on `cannot read the commit it judged`. By reading only, a hand edit of `review_sha` in the dispatch record would be trusted; records were already hand-editable before this change.
- decide: with `write_areas: on`, a `run.sh` (Codex) verdict has no `review_sha`, so finish always stops on it. plugins/sdlc/references/worktrees.md says so. -> T-1474
- note: a two-step chain ticket in my scratch solo lane stopped at `land: stopped: no verifier result` after `verdict: pass`, with the base scripts too, so it is not from this change. The step pins themselves worked, and an edit after them stopped finish.
- note: not tested: `fanout.py land` by hand, `tickets.py close` and `finish --no-ticket`, which the builder report says do not check the pin; the generated agent copies sync check.
- note: the base control used `git archive` into the scratch dir, because the worktree hook's prefix (`nonoun-work.worktrees/tmp`) differs from the brief's (`nonoun-work.wt/tmp`).
- note: a ready ref is now also made by a verifier prepare, so `lanes.py list --ready` shows that lane without any `lanes.py ready` run; `git grep` found no other reader, and lane close deletes the ref (plugins/sdlc/scripts/lanes.py:1697).
- note: a merge of main that changes no file outside the ticket handoff and run records does not stop finish, since content decides (builder report; not run here).
- note: the selftest shard call passed the 598 s foreground cap and the host moved it to the background; I waited on its status file until all 9 shards reported exit 0.

## T-1293: brand-design: authoring-voice, one manifest for how a person or product writes (2026-12-22)

- decide: plugins/brand-design/skills/authoring-voice/scripts/author.mjs `check` has no accessibility test, so for a banned "press" with `instead: "click"` it advises `write "click"`, which `words.mjs label` withholds. -> T-1463
- decide: plugins/brand-design/skills/authoring-voice/scripts/voice.mjs `checkText` faults "Do not" under `contractions: use`, also in a warning; `references/check.md` leaves that to a person. -> T-1463
- decide: plugins/brand-design/skills/authoring-voice/scripts/author.mjs `testManifest` passes a Do on a two-surface card when another rule forbids it on one of them (documented in `references/maintain.md`), and a reader card whose Do equals its Don't. -> T-1463
- decide: scripts/check-design.sh:87 `--changed` selects `@voice-copy` only when `check-design.sh` changed, so an edit to the home module alone is caught by a whole run only. -> T-1293
- note: the sdlc plugin's `hooks/block-stray-worktree.sh` refused the brief's throwaway prefix (`nonoun-work.wt/tmp`) and named `nonoun-work.worktrees/tmp`; the old-commit controls used `git archive` into the scratch dir instead.

## T-1288: sdlc: landing refuses files outside the claim and tests the merged code (2026-12-22)

- fix-now: plugins/sdlc/references/worktrees.md:49 the "Open for a ticket" command has no `--claim`; run as written it refuses with `ticket T-0001 not claimed: set claimed_by: first`.
- fix-now: plugins/sdlc/references/worktrees.md:44 the Commands table has no `lanes.py finish` row, and the page never gives the `dispatch.py prepare verifier <level> <handoff>` and `dispatch.py record <dispatch.json>` commands; open to close cannot be followed from this page alone. With those supplied, two tickets landed in a row with the setting on.
- decide: plugins/sdlc/scripts/lanes.py:2404 `fresh_land`: a conflict resolved but not committed in the finish tree is answered with "move them to the lane or discard them"; it only needs `git commit` there. -> T-1311
- decide: plugins/sdlc/scripts/lanes.py:2425 `claims_stop`: `finish` checks the claim and the verdict on the lane only; a hand commit in the finish tree lands with only the gate to check it (observed with a hand-resolved conflict). -> T-1527
- decide: plugins/sdlc/scripts/lanes.py:3856 `lane_paths`: a file both sides changed, resolved by taking main's exact content, does not count; nothing of the lane's lands, but criterion 7's wording says a both-changed file counts.
- decide: plugins/sdlc/scripts/lanes.py:2129 `finish_steps`: a normal landing runs the land gate twice (land and settle); a counting gate logged 2 runs for one `finish`. -> T-1303
- note: plugins/sdlc/scripts/lanes.py:2404 each rerun after a red gate or a conflict adds one `refs/archive/<date>/finish/<lane>` ref.
- note: .sdlc/config:1 the config here has no `lane_generated:` line, so a lane that changes `docs/work/ROADMAP.md` would need a claim once the setting is on.

## T-1294: four small fixes built and checked in the write-area trial (2026-12-22)

- note: plugins/sdlc/skills/bench/SKILL.md:32 the claims that the command works when the folder is gone and answers `is not a working tree` when unregistered were not run: the worktree hook blocked my probe.
- note: the Goal's "unchanged" from the trial copies was not checked; the brief names no trial copy to compare with, and the artifacts dir has no builder report.
- decide: plugins/sdlc/scripts/check.sh:148 runs check-packaging.py without the new `--selftest`, so no gate found in check.sh or release-check.yml runs those 15 cases; wiring it was outside this ticket's files. -> T-1315
- fix-now: plugins/sdlc/hooks/block-stray-worktree.sh allows only `nonoun-work.worktrees/tmp`, while the brief names `nonoun-work.wt/tmp/1294-verifier-L1`, so no throwaway worktree could be made; the base comparisons used `git archive` copies in the scratch dir instead.

## T-1295: sdlc: a passing gate is not refused because its log quotes 'no tests ran' (2026-12-22)

- note: plugins/sdlc/scripts/fanout.py:5249 the new case 19 tuple `[r1] collected 0 items\r\n` also passes with the old pattern, so it guards against a regression and does not prove the change; the other two new tuples fail on the base copy.
- note: docs/references/sdlc-internals.md:236 describes the `gate_vacuous` rule by its phrases only and does not say that the phrase must start the line.
- note: the worktree hook refused the throwaway prefix the brief names (it allows only `nonoun-work.worktrees/tmp`), so no worktree was made; the before-change runs used `git archive` file copies in the scratch dir.

## T-1296: sdlc: a builder sent back after a failed check adds its cost to the ticket (2026-12-23)

- decide: plugins/sdlc/scripts/dispatch.py:2113 a completed verifier that was resumed and rewrote its report now records with exit 0 and `repriced`, while `result_sha256` stays the old one and the new report is not validated; before, exit 2 told the caller that nothing was recorded. -> T-1314
- note: plugins/sdlc/scripts/solo_run.py:439 `record --no-result` by another agent id on an unpriced row that names an agent prints `solo failed` but no longer marks the row failed (read from the code, not run).
- note: the builder's report says all new solo_run.py cases failed before the change; `the same tokens at a new price change nothing` does not.
- note: docs/work/1296-rework-counts-in-the-cost/skips.md is untracked in the lane and not in the review sha; it holds the time budget approval.
- note: hooks/block-stray-worktree.sh refused the throwaway prefix the brief names (it allows only nonoun-work.worktrees/tmp), so the base and mutated copies were `git archive` exports in the scratch dir.

## T-1297: sdlc: a ticket that loosens a check lands only with a person's approval (2026-12-23)

- note: no gate receipt covers this tree (`gate_receipt.py covers` rc 1 for tree `d68239471f11`); no criterion names the repo-wide gate and I did not run it, so it is owed before landing.
- decide: `plugins/sdlc/scripts/loosened.py:171-183`: removing the only counted check from a row or test function that still does something shows no sign; this is documented and left to the verifier. -> T-1531

## T-1298: sdlc: a changed gate script does not judge its own landing (2026-12-23)

- decide: some unlisted selftests also judge product files. In a throwaway worktree, `task_paths.py selftest ask` failed on a changed `skills/ask/SKILL.md` and `plan_check.py selftest` failed on a changed `skills/clarify/SKILL.md`. Neither script is in `gate_files:`. So a lane that changes such a script and the file it judges gets no first run; only `loosened.py` and the verifier cover it. To protect them, list them and accept more extra runs. -> T-1592
- fix-now: `docs/references/sdlc-internals.md:199` leaves these out "because main's copy would only test itself". That is incomplete: main's copy would also judge the lane's `SKILL.md`.
- decide: criterion 8 says "every script such a judge starts as a command" without "to judge with". Read literally it takes in code under test (`derive.mjs`, hooks, and `shards.py:102` starting `lanes.py selftest --list`). I read it as commands run to judge, as the Goal and Constraints do.
- note: criterion 8 was narrowed on main in `63105c3b5`, after this build's base sha. I judged the narrowed text. The line names no approver.
- note: the figures "60 of 120" and "48" in `sdlc-internals.md:200` are unverified; I did not replay the lane merges.
- decide: `plugins/sdlc/scripts/loosened.py` does not read `gate_files:`, so a lane that removes an entry raises no sign. -> T-1447
- decide: `plugins/sdlc/agents/factory.md:59` mentions `land_gate:` and not `gate_files:`; it is an agent file outside the ticket's files. -> T-1473
- decide: `plugins/sdlc/scripts/lanes.py` `case_checks_no_ticket`: no case fails when the first run reuses a gate receipt (observed by verifier-L2). -> T-1528

## T-1299: plugins: every agent is declared a reader or a writer, and designers get a read-only reviewer (2026-12-23)

- decide: .sdlc/config:13 `gate_files` does not list `scripts/check_agent_access.py` or `scripts/agent-access.json`, so a later lane could weaken the check and be judged by its own copy. -> T-1339
- decide: plugins/sdlc/scripts/check.sh:172 `--changed` does not select the packaging job for a changed agent file or for the two new files, so only `--fast` and the full run catch an unlisted agent (carried from verifier-L2.md, check.sh unchanged). -> T-1315
- decide: plugins/design/agents/design-reviewer.md:1 has no `model:` line, so it takes the caller's model; the designers say `model: opus`. -> T-1518
- decide: plugins/design/agents/design-reviewer.md:13 a live run of `design-reviewer` is UNVERIFIED, including that `${CLAUDE_PLUGIN_ROOT}` resolves in its body.
- note: plugins/design/.claude-plugin/plugin.json and README.md do not name `design-reviewer`.
- note: scripts/check_agent_access.py:91 the reader check does not look at the Agent tool; the brand-design conveners and chair have it and could start a writer.
- note: scripts/check-packaging.py:318 the added `AttributeError` catch is not under Rule proofs; a string list entry gives rc=1 with or without it, only as a `FAIL:` line instead of a traceback.

## T-1302: sdlc: the lanes.py tests run in jobs of even length (2026-12-23)

- note: docs/work/1302-lanes-tests-in-even-shards/skips.md:1 is untracked in the lane and not in the review commit; it records the time budget approval.
- note: plugins/sdlc/scripts/lanes.py:9080 rule proof repeated: with the tables sliced instead of written out, `loosened.py signs` exits 1 with `fewer test cases (1965, now 1789)`; on the real commit it prints `no sign`. The report lists one rule and the diff adds no other.

## T-1300: sdlc: files that change while a reader runs are named in its record (2026-12-24)

- decide: docs/references/maintainer-guide.md:74 still says what a reader does through a shell command is not checked, with no mention of the new record; the file is outside this ticket's files. -> T-1464
- note: plugins/sdlc/scripts/dispatch.py:781 an architect's `decompose/` manifest counts as a change where the records folder is not git-ignored, as the builder reports.
- note: `check.sh --changed` was not rerun (no criterion names it), so the builder's exit 0 is unverified here.

## T-1310: brand-design: a brand plugin's own files carry no outside-the-project notice (2026-12-24)

- note: plugins/brand-design/skills/brand-corpus/references/resolution-ladder.md:49 the added sentence runs past the wrap width of the lines around it.

## T-1307: sdlc: builders do not stop at a prompt for deleting scratch files (2026-12-24)

- decide: plugins/sdlc/scripts/dispatch.py:3160 the solo branch of `record` leaves the scratch folder, and with no owner marker the crash sweep never removes it, so solo scratch folders pile up in the temp dir; a follow-up could remove it at record. -> T-1318
- decide: plugins/sdlc/scripts/solo_run.py:208 the builder reports that `fanout.py prep` lanes, Codex runs and `--exec` do not get these lines; those builders can still stop at the prompt (not checked here).

## T-1301: sdlc: ui-designer edits project files only in generate mode (2026-12-24)

- note: plugins/sdlc/scripts/dispatch.py:753 a mode line with a trailing remark, such as `mode: generate, only a.css`, counts as no mode, and `prepare` gives no warning; the run is then refused at its first edit.
- note: plugins/sdlc/hooks/block-role-write.sh:30 a `ui-designer` started by hand, with no dispatch, can no longer edit; criterion 3 asks for this.
- note: plugins/sdlc/scripts/run.sh:490 the legacy `run.sh` path is covered by a synthetic transcript only; no real `claude -p` session was observed.
- decide: plugins/sdlc/scripts/check_select.py per the solo report, a change to `dispatch.py` alone does not select `hook-selftest`, although the hook now depends on `dispatch.py ui-mode`; not checked here. -> T-1462

## T-1303: sdlc: a landing does not test the same code twice (2026-12-24)

- note: docs/planning/sdlc/landing-refactor.md:15 still says a landing runs its gate twice; the file is outside this ticket.
- note: plugins/sdlc/scripts/fanout.py:145 `--receipt`, `--records` and `--notes-of` are left out of the usage lines.
- note: docs/work/1303-one-gate-run-per-landing/handoff.md in the lane is older than main's copy (no notes file amendment); the landing should keep main's.
- note: plugins/sdlc/scripts/gate_receipt.py:319 with several `--gate`, no case fails if `all(got)` becomes `any(got)`; `finish` passes one gate, so only a hand-run `settle --records` could see it.
- note: `check.sh --changed` was not run: no criterion names it and the suites of the changed scripts ran instead.
- note: two selftest loops and one shard run passed the 590 s foreground limit and the host moved them to the background; all finished with rc=0 before this verdict. The run went well past its 25 minute budget under load (up to 23).

## T-1319: sdlc: the session agents use waiting time, hold readers and writers apart, and clean up worktrees (2026-12-24)

- decide: `plugins/sdlc/agents/factory.md:59` narrowed "keep writers out of it after that" (from the verifier being prepared) to "while its verifier works" (`factory.md:85`), so no line asks to keep writers out between the verdict and `finish`; `finish` still stops a changed lane. -> T-1473
- decide: `plugins/sdlc/agents/factory.md:61` runs `lanes.py sweep --apply` after the preview with no exception for another session's lane; the exception is only at `while-work-runs.md:66`, and the script does not refuse such a lane, so "Never remove what a script refuses" does not cover it. -> T-1461
- decide: `plugins/sdlc/references/while-work-runs.md:47` says to read each `remove:` line; `lanes.py open` locks every lane, so a finished lane still locked shows only as `keep: ... reason locked:` and stays until it is closed by name. -> T-1529
- note: the builder report left out the `sweep` detail lines, which are the `remove:` lines the reference tells the session to read.
- note: the builder reports that `check.sh --changed` was never green in one piece; no criterion names it and I did not run it.
- note: `plugins/sdlc/skills/fanout/SKILL.md:81` still runs `lanes.py sweep --apply` without the preview (outside `Files:`).
- note: `plugins/sdlc/scripts/check.py:1948` the `the shipped files` row only makes the failure message name the missing phrase first; the other cases fail without it.

## T-1322: sdlc: a GitHub issue that is being worked on carries the label status:claimed (2026-12-24)

- decide: plugins/sdlc/scripts/lanes.py:2897 (also :2917 and :2371, and `fanout.py land`) drops successful `tickets.py` output, so on the usual lane path a refused label shows no warning and a close does not show the still open issues; observed for `open --claim`, read in the code for the others. -> T-1330
- decide: plugins/sdlc/scripts/tickets.py:2891 two tickets naming one source issue do not know of each other: releasing one frees the issue while the other is still claimed. -> T-1330
- note: plugins/sdlc/scripts/tickets.py:2891 a failed free of an already closed source issue prints `mark <n> free`, which `mark` refuses for a closed issue.
- note: plugins/sdlc/scripts/tickets.py:2937 `issues --claimed` has no `labels_allowed` gate, so in a file-store repository without `issue_labels: on` it still reads through `gh`.
- note: docs/assets/schemas/ticket.json does not name `source_issues`, while docs/specs/doc-standards/work-items.md:25 says the schema states the same fields as the templates.
- note: /tmp/null is a stray output file from one of my gate reruns; the role guard blocks me from removing it.

## T-1304: sdlc: the lanes.py tests live in one file per area (2026-12-24)

- note: rule proofs, each removed alone in a copy and seen red: the `run_tests` return line (`--list` empty against 21 on the base), the registration loop (`--list` 3 cases against 21), the `_tests` rule in `check_select.py` (8 `FAIL`), the `fixtures` exclusion in `AREAS` (`AttributeError`, no list).
- decide: plugins/sdlc/scripts/loosened.py does not follow a fault table from an area file into `lanes_tests/__init__.py` or `fixtures.py`, so later row removals there go unseen. -> T-1515
- decide: plugins/sdlc/scripts/lanes.py `selftest` exits 0 with an empty list if the `return lanes_tests.run_tests(...)` line is removed, and lists 3 of 21 cases if the registration loop is removed; no permanent case catches either (both reproduced in copies). -> T-1515
- decide: plugins/sdlc/scripts/shards.py:109 `check` accepts a selftest with 0 cases (builder's claim, not rerun here). -> T-1315
- note: plugins/sdlc/scripts/lanes_tests/landing.py:7, opening.py:7 and ready.py:6 import case functions from other areas, so two tickets can still meet through a combined registered case.
- note: plugins/sdlc/scripts/lanes_tests/__init__.py:13 `--list` and run order now follow file names, not the base order.

## T-1324: dev-tools: input-request, an issue that any agent can answer from its link alone (2026-12-24)

- decide: `plugins/dev-tools/skills/input-request/SKILL.md:4` makes the skill user-only, so no agent starts it by itself; the builder asks the maintainer to confirm. -> T-1518
- note: `plugins/dev-tools/skills/input-request/scripts/input_request.py:143` now counts a dash with no space before it as a mark; no test fails when the space is required again (the removal of the dash itself does turn a test red).
- note: `plugins/dev-tools/skills/input-request/scripts/input_request.py:189` looks for `seen` and `assumed` anywhere in a form hint, so a word such as "unseen" satisfies the `Seen:` check.
- note: `plugins/sdlc/scripts/check.sh:11` and `docs/references/sdlc-internals.md:209` list the dev-tools jobs without the new `input_request` job.
- note: the builder's mutant logs and `mutants-1.py`, `mutants-2.py` are in the main checkout's `.sdlc/runtime/tasks/1324-input-request-skill/`, not in the lane's Artifacts dir.

## T-1329: sdlc: the detector for loosened checks sees tests and planted faults that live in a folder of their own (2026-12-24)

- decide: `lanes.py` tables `FIELDS` and `AGENTS` are looped over by the tests; moving them to a `lane_*.py` (T-1305) would sign `a` with nothing lost (builder report, not checked here). -> T-1519
- note: `plugins/sdlc/scripts/lanes_tests/closing.py:1425` (`need(k, ...)`, variable label) removed alone gives no sign; the builder report says all 151 labelled check statements lower the count, and whether it counted this one is unchecked.
- fix-now: plugins/sdlc/references/worktrees.md:149 still describes sign `a` as fewer test cases "in a file"; it does not mention that a script and its test folder count as one.
- note: contract dependents traced with `git grep` (`plugins/sdlc/scripts/lanes.py:2450-2547`, `tickets.py:4864-4941`, `lanes_tests/landing.py`): they use `signs`, `keep`, `kept` and `APPROVED` and take each sign line whole, so the longer line breaks none found.

## T-1305: sdlc: the working code of lanes.py lives in one module per area (2026-12-24)

- note: docs/work/1305-lanes-code-by-area/handoff.md:30 the lane's copy at the Review sha still has the older 8 criteria; I judged the 9 in the main checkout's handoff, as the brief names it.
- decide: plugins/sdlc/scripts/check_select.py:168 a change to `lanes.py` or a `lane_*.py` file does not select the `migrate-worktrees` job under `--changed` (`select` on `lanes.py` lists it on neither base nor Review sha); the fast tier runs it. -> T-1315
- note: plugins/sdlc/scripts/lane_shared.py:530 `who` sits in the shared module although its test is in `lanes_tests/view.py`; the report gives the reason.

## T-1306: sdlc: finish with and without a ticket is one landing path (2026-12-24)

- decide: docs/references/sdlc-internals.md:189 the table records six rules that one form lacks by accident (verdict tied to a commit, `merge_union:`, gate with no tests, slot wait told from red, red-gate log, `--backup` on a finished lane). None is added here, as criterion 3 requires. -> T-1331
- note: plugins/sdlc/scripts/lane_landing.py:301 `run.merged` is not set in `Landing.__init__`, so a new `merging=True` rule placed above `rule_landed` would raise `AttributeError`.
- note: plugins/sdlc/scripts/lane_landing.py:298 the limit of `--allow-root` to the no-ticket form sits in `finish_steps`, not on the `rule_scope` line of `RULES`.
- note: .sdlc/runtime/tasks/1306-one-landing-path/1306-solo-L3.md the builder reports that a mistyped command of theirs emptied `/tmp/x`, a file that was not theirs.

## T-1308: code-projects: a project sets up standing owner threads beside its goal threads (2026-12-24)

- note: rule proofs `none:` holds, all five changed files are Markdown and no code or check changed; `redck.py deviations` printed nothing.
- note: `plugins/code-projects/changelog.d/T-1308.md` is not literally under the handoff's `changelog.d/**`; `check.sh --changed` listed it as the pending entry (`docs/references/maintainer-guide.md:96` gives the plugin changelog flag), with changelog-repo ok and 2 jobs ok.
- decide: `plugins/code-projects/skills/instructions/references/owner-threads.md:135` says a project with the separate knowledge-stack files keeps them, while line 136 says to keep one word list; the handoff does not name this exception. -> T-1309
- note: `plugins/code-projects/skills/instructions/SKILL.md:38` "A thread ends in something concrete" is not clearly covered by the owner exemption on line 29, which names one goal, goal titles and resolving.

## T-1309: code-projects: threads work from complete briefs, one writer by default, and proof before a merge (2026-12-24)

- decide: `plugins/code-projects/skills/memory/SKILL.md:53` hands unfinished work to a new thread with a brief, `skills/transfer/references/targets.md:59` with a pickup prompt; decide which one applies when, and link them. -> T-1464
- decide: `plugins/code-projects/skills/instructions/SKILL.md:61` the tiers can name the builder's own model (an Opus-built workflow change goes to Opus, a Fable-built Deep fork to Fable), against "never the builder's model" at :58. The tiers predate this change.
- note: `plugins/code-projects/skills/instructions/references/agent-work.md:17` says a script sends protected files to a reviewer; that holds only once a project has set up section 5's path list with those files in it.
- note: `plugins/code-projects/skills/instructions/references/owner-threads.md:118` "One thread at a time writes contracts" repeats section 6 within the same skill; it predates this change.
- note: `.sdlc/runtime/tasks/1309-projects-follow-the-spec/1309-solo-L2.md` has no command for criteria 1 to 9; they are prose and were checked here by reading the text at the review sha.
- note: `plugins/code-projects/changelog.d/T-1309.md` is outside the handoff's literal Files and Shared lists; `.sdlc/config` shared_paths `plugins/*/changelog.d/**` covers it, so it is not listed as out of scope.
- note: all 14 changed files are `.md` (`git diff --name-only` filtered by `grep -v '\.md$'` exits 1), which confirms the builder's "none" rule proof and that no test, guard or limit changed.

## T-1325: design: ui-anatomy, the skill and its guide to the structure of a component (2026-12-24)

- decide: plugins/design/skills/ui-anatomy/references/element.md:62 sources the single tab stop and arrow keys of native radios for Chromium only; Firefox and WebKit have no source, and the builder reports that WebKit's Tab passed over radios in its Playwright run (not observed by me).
- decide: plugins/design/skills/ui-anatomy/references/element.md:62 links a whole source file of 387 lines with no line anchor; the two places that carry the claim are lines 124-126 and 205-214. -> T-1467
- decide: plugins/design/skills/ui-anatomy/references/mistakes.md:49 "built twice" (two combobox roles) is prose only; the HTML pair of mistake 1 shows the half-built case. -> T-1467
- note: docs/work/1325-ui-anatomy-guide/handoff.md in the lane lacks the Shared entry for `scripts/context_review_probes.json` that the main checkout's handoff has.
- note: for T-1326, WebKit 26.6 has no `moveBefore` and Tab in the Playwright WebKit build passed over two buttons (first verifier run); the builder reports the same for radios.

## T-1312: sdlc: a gate that builds is not skipped when a later gate still has to run (2026-12-24)

- fix-now: docs/specs/sdlc/gate-lock-admission.md:254 still says only a gate that installs dependencies is held back when a later gate has to run; the rule now holds for every gate. The file is outside this ticket's Files and Shared.
- decide: plugins/sdlc/scripts/fanout.py:167-169 describes receipt reuse without the later-gate condition, so a user who sees a covered gate run again finds no reason in the help. -> T-1470
- note: the builder's result file predates commit 091659731; it says sdlc-internals.md was not edited, and that commit edits it. I did not run `check.sh --changed` on the final commit; the builder reports it green on 81372cf73, and the later commit changes one line of that page only.
- note: my own slip, not the build's: I copied gate_receipt.py to /tmp/null, outside my scratch folder. The guard hook refused the removal, so that file can be deleted by hand.

## T-1321: docs: 'lane' gets one meaning in the glossary, and retired words are found by a check (2026-12-24)

- decide: plugins/sdlc/scripts/docs_check.py `alias_rule` reads line by line, so it warns inside an indented code block and a wrapped code span, while criterion 4 says it skips code blocks and spans; the docstring says so. -> T-1470
- decide: docs/specs/sdlc/solo-lane/solo-lane-contract.md:8 and docs/references/maintainer-guide.md:24 say `steps.py lane` prints `fix`; an earlier run found the code returns `solo`, `lean` or `full`. This predates the change. -> T-1549
- note: docs/specs/sdlc/solo-lane/solo-lane-assessment.md:2 pins the contract by blob e60e1b04c912, which an earlier run found matches neither the base nor the review blob; no script reads it.
- note: docs/README.md:40 and docs/specs/sdlc/README.md:17 use `plan file` in its retired meaning; it stays advice, so criterion 5 does not require a fix.

## T-1314: sdlc: a verifier report rewritten after it was recorded is not passed over in silence (2026-12-24)

- note: `check.sh --changed` was not rerun here; no criterion names it, no receipt covers it, and the builder reports 926s. I ran the affected selftest shards (dispatch 1, 7, 9, 10 of 40; lanes 5, 22 of 40), `docs_check.py` (0 errors) and `check.py` (ok).
- note: plugins/sdlc/scripts/lane_landing.py:456 compares the report once, at the verdict step. A report rewritten later in the same finish, for example during the land gate, is not compared again; read in the code, not run. The verdict and the T-1287 commit pin are read at the same point.
- note: plugins/sdlc/scripts/lane_landing.py:460 advises a new `prepare verifier` also for an attempt `record` had refused (exit 3) and whose report was then corrected; there, running `record` again is enough (T-1252).
- note: plugins/sdlc/scripts/dispatch.py:2460 `settle-held` appends to a recorded fail report and does not update `result_sha256`, so recording that verifier again would exit 2 "differs"; read, not run. Finish compares only passing reports.

## T-1320: sdlc: a project names its write areas, and a ticket sees when it crosses them (2026-12-25)

- note: .sdlc/runtime/tasks/1320-named-write-areas/1320-solo-L2.md:25 says "45 planted faults"; the count predates the two new mutant rows.
- decide: plugins/sdlc/references/worktrees.md:196 a lane merged by squash holds its areas until closed; criterion 2 makes no such exception. -> T-1532
- decide: plugins/sdlc/references/worktrees.md:196 a rebase-and-merge on a host also leaves the target without the lane's commits, so that lane likely holds its areas until closed (read from the code by attempt 2, not run). -> T-1532
- decide: plugins/sdlc/scripts/lane_view.py:89 `lanes.py list` with a bad `area:` line says nothing about it (carried from attempt 1, not rerun). -> T-1539
- decide: in attempt 2's bare-clone fixture, whose main worktree sorts after the lane folders, a second `open` took `into lane/T-0001-n1`, so later landings on main did not release; the diff does not touch how main is chosen, and the base was not compared. -> T-1536

## T-1313: sdlc: a command that cannot run does not count as a test that failed first (2026-12-25)

- decide: plugins/sdlc/scripts/steps.py:1400 `./no-such-command.sh; false` was recorded `red` in my scratch repo, because a missing command that is not last in a span ends with another exit code. -> T-1460
- decide: plugins/sdlc/scripts/steps.py:1400 a shell syntax error (`if then fi`) exits 2 and was recorded `red` in my scratch repo, although no command ran. -> T-1460
- decide: plugins/sdlc/scripts/steps.py:4177 `red_at_base` drops the refusals of `red_first` and flags only exit 0, so plan review does not report a span that cannot run; split and record still refuse it. -> T-1460
- note: plugins/sdlc/scripts/redck.py:276 the audit labels a `not-run` control `green-baseline`, which misnames the cause.
- note: docs/work/1313-missing-command-is-not-red/handoff.md in the lane is older than the main checkout copy (4 criteria, narrower Files line); I judged the main copy, which the brief names.
- note: docs/work/1313-missing-command-is-not-red/skips.md is untracked in the lane.
- note: `check.sh --changed` was not run by this verifier, since no criterion names it and `gate_receipt.py covers` found no receipt for this tree; `check.py` exit 0.

## T-1326: design: ui-anatomy checks the structure of a rendered page without any setup (2026-12-25)

- note: `plugins/design/skills/ui-anatomy/scripts/page-rules.mjs:59` Rule proofs, each removed alone in a copy and run as `node scripts/check-rules.mjs <project> chromium`: `describedby: 'ariaDescribedByElements'` gave `BAD  chromium relation-target: ariaDescribedByElements`, `got  [1,["#f"],[]]`, `258 cases, 1 bad`; `owns: 'ariaOwnsElements'` gave `BAD  chromium relation-target: ariaOwnsElements`, `got  [0,[],["rule relation-target: found no element"]]`, `258 cases, 1 bad`. Both stayed green in my first check. The third and fourth picks are the caption entry under #8 and the inventory row under #7
- note: `.sdlc/runtime/tasks/1326-ui-anatomy-checker/1326-solo-L2.md:292` the list now holds what my first check asked for: the five `PROP` entries (:292-296), the five `catch` clauses (:337, :340, :341, :353, :354), the focus check (:343), the redraw count (:344), `visible()` (:345-346), `open` (:297-299), the printed words (:355-358), and each clause of `page-rules.mjs:73-86` (:302-334). `redck.py deviations` printed no line
- decide: `plugins/design/skills/ui-anatomy/scripts/page-rules.mjs:83` `<table role="grid" summary="Sales">` gets `FINDING popup-name: a grid without a name`, while Chromium 153 names it `grid "Sales"` (CDP name source `summary`). The HTML-AAM 1.0 steps for a table (fetched by me) name only `aria-label`, `aria-labelledby`, the first `caption` child and `title`; the guide says at `references/page-check.md:72` that `summary` is not read. Firefox and WebKit were not asked -> T-1540
- decide: `.sdlc/config:13` `gate_files:` names no ui-anatomy script (`grep -n ui-anatomy .sdlc/config`: no match), so `scripts/check-arguments.mjs`, the skill's row of the design gate, is not among the files main judges a lane by; the builder notes the same -> T-1339
- note: `plugins/design/skills/ui-anatomy/scripts/check-rules.mjs:131` the sweep holds no passing case of a dialog named by its own markup (its dialog cases at :104-106 and :131 are without a name or closed); my pages under #8 show the behaviour is right
- decide: `plugins/design/skills/ui-anatomy/references/page-check.md:92` the fully covered checks are one sentence under the table, not rows of it (carried from my first check)
- note: `plugins/design/skills/ui-anatomy/scripts/check-rules.mjs:1` Firefox and WebKit sweeps were not run by me on this sha; the builder reports 258 cases, 0 bad in each, and my first check saw 230 cases, 0 bad in each on 165a561e8
- note: `scripts/check-design.sh:65` `bash scripts/check-design.sh --changed main` was not run by me (no receipt for this tree; the script changed, so it selects every check). `bash scripts/check-design.sh --changed HEAD` ran the audit of check scripts with no skill selected: `skip ui-anatomy/scripts/check-rules.mjs (1)`, `design gate: 0 checks, 0 failed`, exit 0

## T-1318: sdlc: recording a builder's run removes its scratch folder (2026-12-25)

- note: plugins/sdlc/scripts/check.sh:62 the builder reported `check.sh --changed` red on `dispatch-2`. It did not reproduce: my `check.sh --changed 5b6e7634b` run ended rc 0, and `dispatch.py selftest` shards 1, 2 and 3 of 3 each passed alone. The gate call outran the 595 s tool cap and finished in the background; I waited for it.
- note: plugins/sdlc/scripts/fanout.py:2472 `price_solo_row` calls `complete` without `first`, so if it ever prices a `solo_run.py` row before `dispatch.py record` does, the row is marked recorded and its folder stays. Read in the code, not run; a `fanout.py prep` lane gets no scratch folder.

## T-1311: sdlc: a finish stopped by a conflict gives safe advice and checks what is added there (2026-12-25)

- decide: plugins/sdlc/scripts/lane_landing.py:681 a commit that resolves a conflict may also change the roadmap or a `lane_generated:` file that was not in conflict; criterion 3 says only the files in conflict. Passed as regenerated merge output, which `worktrees.md` documents. -> T-1340
- decide: plugins/sdlc/scripts/lane_landing.py:669 a conflict marker or a loosened check in a commit made by hand in the finish tree is not looked for (builder's "Not built", confirmed by reading). -> T-1527
- decide: plugins/sdlc/scripts/lane_landing.py:599 with `gate_files:` set a conflicting lane stops before a finish tree exists, and a merge made there by hand skips main's own checks (builder's claim, not run). -> T-1527
- note: plugins/sdlc/scripts/lane_landing.py:177 `noted` records every commit that appears while a land or settle runs, so a hand commit made during the gate would not be checked (by reading, not run).
- note: plugins/sdlc/scripts/lane_landing.py:174 a failing `rev-list` reads as no commits, so `rule_by_hand` would check nothing (by reading; its refs are verified earlier).
- note: plugins/sdlc/scripts/lane_landing.py:687 "amend that commit" does not fit when the resolving commit is no longer the tip of the finish tree (by reading).
- note: `check.sh --changed` has no receipt for this tree and was not rerun; the builder's green run predates their last edits. `check.py`, `changelog.py check` and `git diff --check` ran clean here.

## T-1316: design: the containers table shows the preset's own page gutter (2026-12-25)

- decide: plugins/design/skills/ui-geometry/scripts/derive.mjs:822 for presets with no gutter line the Page row still differs from `layout › grid` by rounding, unchanged from the base and kept by criterion 1's second sentence. It is not only `ladder` (12px against 11.25px at n 14), as the builder report suggests: `standard`, the default preset, prints 8px against 7.5px at n 12, and differs at 22 of 58 default and loose cases (36 of 87 with compact). Whether the Goal wants these equal too is a ticket decision. -> T-1465

## T-1317: sdlc: opening a lane does not walk an ignored node_modules at the top (2026-12-25)

- note: plugins/sdlc/scripts/lane_closing.py:398: an ignore pattern such as `node_modules/*` makes git name each package folder, whose own name is not in `DISPOSABLE`, so those are still walked. This is read from the code, not run, and lies outside criterion 1.
- note: the builder's `check.sh --changed` run (18 jobs ok) was not repeated and `gate_receipt.py covers` found no receipt for it, so that claim is unverified here; no criterion names it.
- note: the run of shards 8, 24 and 29 passed the 595s Bash limit under load and the host moved it to background; its finished output was read before this verdict.

## T-1330: sdlc: the claimed mark on a source issue is right, and a failed one is seen (2026-12-25)

- decide: plugins/sdlc/scripts/tickets.py:3474: in the github store a claim, release or close that exits 0 can print `roadmap not refreshed: <error>; run tickets.py roadmap` on stderr. It has no `warning:` prefix, so open, finish and land still drop it. Not from this change, and no label is involved. -> T-1585
- note: plugins/sdlc/scripts/tickets.py:2901: the loop order of `claimed_sources` ("git reads a ref only for a ticket that names an issue") has no case; with the old order back `source-shared` stays green. It changes the count of git calls, not a result.
- decide: plugins/sdlc/scripts/tickets.py:2937: when the read of the other tickets itself fails, `held` is empty and the warning advises `tickets.py mark <n> free`, though another claimed ticket may name the issue. Read in the diff, not run. -> T-1469
- note: plugins/sdlc/scripts/lane_opening.py:185: an undone open also prints the notes of a release that failed (no exit code guard); no case runs a failed release, and criterion 1 names only exit 0.
- decide: plugins/sdlc/scripts/tickets.py:2229: a release prints `; issue #1` at the end of an appended warning line (`warning: 0004-four: ... (another ticket; run tickets.py check); issue #1`), seen in the `source-shared` output. Not from this change; `ticket_notes` now shows that line as it is. -> T-1469
- note: `check.sh --changed` did not run (the brief rules it out); the builder's one pool run was red on `packaging` before the size fix, and `check-packaging.py` is green at 501c26ddb.

## T-1315: sdlc: the packaging selftest and the agent list check run in the gates that need them (2026-12-25)

- decide: plugins/sdlc/scripts/check.sh:172 the packaging rule is in the `--changed` block only, so `check.sh --rerun` still does not pick `packaging` for a changed agent or skill file (also in the builder's notes) -> T-1351

## T-1327: design: ui-anatomy describes a component in a parts record and compares pages with it (2026-12-25)

- note: Rule proofs, the two lines that failed the first attempt. `plugins/design/skills/ui-anatomy/scripts/page-parts.mjs:7`, `.filter(Boolean)` removed alone in a scratch copy (one changed line by `diff -r`, `node --check` clean): `node scripts/check-records.mjs <project> chromium` prints "BAD  chromium first record: an empty data-part is no part", got `the name "" in the record.parts is "", which does not match ^[a-z][a-z-]*$`, "736 cases, 1 bad", exit 1. This is the red that line 577 of `1327-solo-L2.md` lists. `scripts/parts-record.mjs:228`, `if (name !== 'root')`: line 578 of the report now lists it, and its red was seen (under #5).
- note: Rule proofs, the walk. Every condition of `draft()`, `renamed()`, `openValues()` and `mapProblems()` in `scripts/parts-record.mjs:53-98` and :220-246 was looked up in the report with `grep -cF`, 40 patterns, none with 0 hits. Five more removed alone, all red: `uniq` around the relation targets (:236) gives "BAD  chromium first record: one relation of two elements", 1 bad; `map.parts ?? {}` in `mapProblems()` (:72) ends the run with "TypeError: Cannot convert undefined or null to object" at `check-records.mjs:257`, the new case "map: a root and no parts"; the default `map = {}` of `renamed()` (:84) ends it with "Cannot read properties of undefined (reading 'parts')" at `check-records.mjs:264`, the new case "map: without one the record keeps its names"; `value ?? {}` in `openValues()` (:55) ends it with a TypeError at `check-records.mjs:227`; `part: one(state.part)` (:92) gives "BAD  map: names of another record", 1 bad. `grep` of the report for "Unexpected token", "SyntaxError" and "at import": no line. Of the 599 lines of the list, `awk` finds 0 without a red, 0 with an empty one and 0 with only a stack line. 121 lines, all of the schema, give "exit 1" as their red and no case output; two schema changes of my own without a browser gave a named case each: `content` out of a part's `required`, "BAD  record: a part without content", and `to` out of a relation's `required`, "BAD  record: a relation to nothing", both "421 cases, 1 bad", exit 1.
- note: `plugins/design/skills/ui-anatomy/scripts/parts-record.mjs:224` and :235: `uniq` around the names and around the relation names has no line in the list. Read :224-240: without it the loop writes the same key again with the same content, and the key keeps its first place, so the record is the same. No rule.
- note: `plugins/design/skills/ui-anatomy/scripts/check-records.mjs:257`, :264 and :227: three removed guards show as an uncaught TypeError that ends the run with exit 1, not as a BAD line with the case name. The stack names the line of the case.
- note: `plugins/design/skills/ui-anatomy/scripts/check-records.mjs:22`: `printed()` gives an empty answer when a command prints no JSON. Its four uses (:300, :615, :619, :621) each expect a value that the empty answer does not equal, so such a run still fails, now with the case name. No case was removed between `c966f6b50` and `8daf87c2b`.
- note: `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA`: "check: 4 jobs ok in 7s", exit 0. `check-rules.mjs`, `check-arguments.mjs` and `scripts/test-design-browser.sh` were not run again: they, `page-rules.mjs`, `page-check.mjs` and the three check scripts are the same as in the first attempt, which saw 258 cases, 75 cases and 59 ok lines, 0 bad.
- note: `plugins/design/skills/ui-anatomy/scripts/parts-page.mjs`: line 48 of `1327-solo-L2.md` gives "the command never ends" as the red for `finally { await browser.close() }`. That is a hang and no failing case; it was not removed in this run.
- note: `plugins/design/AGENTS.md:94`: "(T-1326)" is back after "Chromium".
- note: `scripts/check-design-browser.sh:28`, `scripts/check-design-browser.sh:481`, `scripts/test-design-browser.sh:60`: lines edited in place where the claim on these shared files is append. Read the diff: each adds one id to a list and removes nothing.
- decide: `.sdlc/config:20`: `gate_files:` does not name `plugins/design/skills/ui-anatomy/scripts/check-records.mjs` (`grep -c check-records .sdlc/config`: 0), while other design proofs are listed there. -> T-1339
- note: `plugins/design/skills/ui-anatomy/scripts/parts-record.mjs:213`: a state of a record that holds in no look is a failure, so each of the kit's state ids will need a step in a states file when T-1328 moves them over.
- note: the proof run waited 603 s for a slot of the gate queue (load 18 over the cap of 16, another session's `check.sh` admitted with 6 units) and outlived its tool call. It had ended, exit 0, before the next browser run started. `redck.py deviations` printed nothing; the criteria hold no `(red)` check. The tree was clean and at `8daf87c2b` before and after.

## T-1331: sdlc: a landing without a ticket follows the rules it lacked by accident (2026-12-25)

- note: plugins/sdlc/scripts/lane_landing.py `resolve_conflicts`: the order "union, then `lane_regenerate:`" is not in the builder's Rule proofs list; it has a case that fails without it (`union generated`, see #7).
- note: plugins/sdlc/scripts/lane_landing.py `judged_commit`: by reading, no case goes red if the `^` anchor of the `Review sha:` pattern is removed; not run.
- note: neighbor cases run here and green: `finish`, `one_list`, `one_run`, `verdict_pin`, `checks_c1_to_c13`; all 268 mutant rows still match exactly one line of the scripts.
- note: `own_checks`, `loosened_checks`, `by_hand_checks` and `landing` did not finish here (my run was stopped after 16 minutes, time budget). The builder reports `check.sh --changed` with 92 jobs ok; `gate_receipt.py covers` found no receipt, so that is unverified.
- note: the gate of `finish --no-ticket` now runs through `fanout.gate_argv`, so it no longer runs at nice 10 and it follows `SDLC_GATE_TIMEOUT`.

## T-1328: design: the structure of the kit components moves from ui-frameworks to parts records (2026-12-25)

- decide: the states `submit`, `described`, `labelled`, `segmented` and the stepper part `item`, which the joined structure gains, are named in the builder report and not in plugins/design/changelog.d/T-1328.md or D123.
- note: plugins/design/skills/ui-frameworks/scripts/check-structure.mjs:166 findings are de-duplicated by text, so a listed "disabled item takes no focus" line would also hide the same difference on an enabled item of that component.
- note: plugins/design/skills/ui-anatomy/scripts/check-records.mjs:530 the comment still says the case is a component "as a ui-frameworks manifest describes it", and the field table it mirrored has moved to ui-frameworks/docs/specs/manifest.md.

## T-1333: dev-tools: app-as-cli checks an app: missing commands, undo, direct writes (2026-12-25)

- note: plugins/dev-tools/skills/app-as-cli/scripts/check_app.py:321 `--prove` plants the undo faults in the first covered command only. On the faulty app with `card.remove` first, `an undo line that does not undo` says STAYS GREEN and exits 1, because that finding was there before. It errs toward fail, never toward pass.
- note: docs/references/sdlc-internals.md:272 the list of proofs that judge only themselves does not name `test_check_app.py`.
- note: the full `check.sh` was not run. A change to `check.sh` selects every job, `gate_receipt.py covers` found no receipt, and no criterion names it. The land gate runs it.

## T-1340: sdlc: finish holds a resolved conflict to its files, and the Review sha line has a test (2026-12-25)

- decide: plugins/sdlc/scripts/lane_landing.py:690 if `finish` is killed between `fanout.py land` and the write of `<lanes dir>/commits`, a land merge with a conflict reads as made by hand and a regenerated roadmap in it now stops the rerun (from the builder's report, not run by me). -> T-1528
- note: plugins/sdlc/scripts/lanes_tests/landing.py the full `lanes.py selftest` shards, the `land_mutants` rows other than `LAND-GENERATED` and `check.sh --changed` were not run by me or the builder; no criterion names them. All 333 mutant rows have their marked line exactly once; `shards.py check`, `loosened.py signs` (no sign), `changelog.py check` and `git diff --check` were green.

## T-1334: dev-tools: app-as-cli covers saves that stop halfway and acts that cannot be undone (2026-12-25)

- fix-now: plugins/dev-tools/skills/app-as-cli/scripts/halfway_save_proof.py:18 the "Part 1: copy this" marker sits below the imports at lines 14 and 15, so a copy of part 1 alone fails with `NameError`.
- note: plugins/sdlc/scripts/check_select.py:364 `PROOFS` omits `halfway_save_proof`, so the selftest does not pin its deleted-proof case. Observed by hand in a throwaway worktree: the deleted proof is still selected and its job fails naming the path.
- note: docs/references/sdlc-internals.md:272 lists the proofs without `halfway_save_proof.py`.
- note: plugins/dev-tools/skills/app-as-cli/references/policy-gate.md:35 and SKILL.md:41 relax two pieces of skill guidance (a line tool exception, no inverse required). Criterion 6 orders both, and no repo test or guard is changed by them.
- note: the full `check.sh --changed bae191ec7` was not rerun here (no criterion names it, and no receipt covers it). Run instead: the `check_select` selftest, `shards.py check`, packaging, skill independence, `test_check_app.py` (33 OK), `docs_check.py` (0 errors) and `git diff --check`, all passing.

## T-1336: sdlc: every script reads the project settings through one function (2026-12-25)

- note: last attempt's failed rule proof is closed: the `or ''` without a failing case is gone from `plugins/sdlc/hooks/warn-risky-change.sh:43`. Rule proofs sampled now, each removed alone and red: `or ''` in `lane_shared.config` (missing and folder states differ from base), `or ''` in `wtroot._config_root` (same two states), the `git_words` exclusion in `settings_check.py`.
- note: plugins/sdlc/hooks/warn-risky-change.sh:43 with no settings file now ends through an `AttributeError` that `main` swallows; the output is the same as at the base.
- decide: .sdlc/config:19 `gate_files:` does not list `plugins/sdlc/scripts/settings_check.py`, which `check.py` now imports to judge (item 65). `plugins/sdlc/references/worktrees.md:197` says to list such a module. `roots.py` is already listed. The same passage says a script with its tests inside cannot protect those tests this way, and `.sdlc/config` is outside this ticket's `Files:`. -> T-1336
- decide: plugins/sdlc/scripts/records.sh:54 now needs `python3`; without it a `work_root:` line is not seen, against the "No behaviour changes" constraint. The changelog entry and the script header say so. The builder reports the lead accepted it; I did not run it or confirm that approval.
- note: plugins/sdlc/scripts/gate_receipt.py:204 and plugins/sdlc/scripts/traces/detectors/hygiene.py:336 now print the path in normal form (`//`, `./`); the builder found no command that shows it.

## T-1337: sdlc: project settings live in a block of AGENTS.md (2026-12-26)

- fix-now: plugins/sdlc/scripts/changelog.py:99 the refusal tells the user to add a line to `.sdlc/config`, which a project with a block then refuses as a second place; changelog.py:368, solo_run.py:138 and steps.py:3375 also name only the file.
- decide: plugins/dev-tools/skills/git-bare-repo-setup/SKILL.md:36 says `lanes_root:` is in `.sdlc/config` and does not name the block (another plugin, outside `Files:`). -> T-1338
- note: rule proofs attempt 1 found missing are now proven. In scratch copies each rule was reverted alone to the file-only test and `gate_migrate_settings` run: unchanged GREEN; `_sdlc_plan` reverted RED ("the .sdlc/AGENTS.md is no carry"); `_migrate` preview reverted RED ("the dry run does not name the .sdlc/ router files").
- note: attempt 1's loosened line is cleared: `loosened.py selftest` shows red without "only the config" and without "only the root AGENTS.md". The dropped mutant "a moved config" left with the code it mutated, and the git case still wants three signs for the config.
- note: `bash plugins/sdlc/scripts/hook-selftest.sh` PASS. `gate_receipt.py covers` for `check.sh --changed 67c8b82c3...` exit 0, receipt ../../../.local/state/sdlc/gate-lock/receipts/af019262e8089a7d81efa4337a4a4547.json, log "96 jobs ok in 1830s".
- note: reviewed tree equals the review sha (`git diff --stat 5544246cbbc9` empty, `git status` clean).
- note: builder report says `changelog.py` and `wtroot.py root` end in a traceback on a broken block (not checked here).
- note: the builder report points to a `rule-proofs/` folder that is not in the artifacts dir.
- note: the lane copy of docs/work/1337-settings-in-agents-md/handoff.md has the older `Files:` list; scope was judged against the main checkout's handoff, which the brief names.

## T-1338: sdlc: .sdlc holds no file in git and is made only when something is written (2026-12-26)

- decide: AGENTS.md:34 `onboard.py check` at this repository's root now reports `stale AGENTS.md` (base: `current`), because the block stays at template 6 as the constraint asks. The command was already rc 1 at base, and `check.sh` does not run it. T-1339 should run `onboard setup` here. -> T-1339
- decide: plugins/sdlc/scripts/check_select.py:301 writes `.sdlc/runtime/` without `roots.make`, so in a project with no `.sdlc/.gitignore` yet its record would show in `git status`. -> T-1339
- note: plugins/sdlc/scripts/onboard.py:756 for an old-layout project with no `work_root:`, the block still names `.sdlc/`, `.sdlc/roadmap.md` and `.sdlc/notes.md`, which is where its tickets are.
- note: plugins/sdlc/scripts/changelog.py:369 `changelog.py check` prints a traceback for a block that cannot be used; base does the same.

## T-1339: sdlc: onboard moves a project out of the .sdlc folder (2026-12-26)

- fix-now: docs/work/CONTEXT.md:3 the two moved "Other records" lines (3 and 4) say `../docs/work/evals/` and `../docs/work/proposals/`, which from `docs/work/` resolve to `docs/docs/work/`.
- fix-now: docs/assets/schemas/ticket.json:81 still says the `area:` names are in `.sdlc/config`; in this repository they are now in the block of `AGENTS.md`.
- note: docs/layout.md:24 names `.sdlc/config` in a past-tense sentence about T-0636.
- decide: the landing can write one line to the old `.sdlc/gate-ledger.jsonl` (builder note, fix belongs in `fanout.py`); the earlier result simulated it and `move-state --apply` carried the line over. -> T-1589
- note: 1339-solo-L2.md says both `gate_files:` lists are in `gate-files.txt` beside the report; no such file is in the artifacts dir.
- note: the constraint "one `lanes.py finish` from start to end on a project whose lane is the move" is the builder's claim; neither verifier run repeated it, and no criterion names it.

## T-1343: design: ui-iconographer decides what to change before drawing, and reviews drawing and type apart (2026-12-27)

- note: `T-1343-t1343:docs/planning/design/ui-iconographer.md:18` the "Missing" column (rows at lines 18, 19, 21 and 22) lists gaps this ticket closes. The table is headed "Checked in the skill at design 0.25.0" and the file is outside the ticket's Files.
- decide: `T-1343-t1343:plugins/design/skills/ui-iconographer/references/family.template.json:88` `entryTemplate.decision` holds one adopt, keep or revise value per drawing, while `reviews[]` (line 106) holds one line per size. A drawing kept at one size and revised at another has no verdict per size. The builder names T-1345 for it. -> T-1588
- decide: `T-1343-t1343:plugins/design/skills/ui-iconographer/references/drawing.md:70` "the bowl you expect" names no reference curve. Measured against a quarter ellipse through both ends (my own reading of it), the #721 trial already runs outside (up to 1.157) and peaks mid-run, the side the lumpy row describes, while the before case fits the weak row. Rows 70 and 71 may need a line on what the expected bowl is. -> T-1466
- note: `T-1343-t1343:docs/planning/design/ui-iconographer.md:67` "Not known" still holds: no person or agent has tried the new guidance with only the skill in hand. The builder's report says the same. The criteria ask for the text, which is there.

## T-1346: dev-tools: testing-review, what a project's checks cost and which are worth it (2026-12-27)

- note: plugins/dev-tools/skills/testing-review/SKILL.md:15 the exception for a copy does not repeat that the run must also need no service, network write or paid call; the sentence before it in the same bullet says to ask for those.
- note: .sdlc/runtime/tasks/1346-testing-review-skill/trial-report.md:9 says "101 of 187 merges since 2026-12-19" (also line 48); 101 of 187 is the first-parent count from 2026-12-20 00:00, and from 2026-12-19 00:00 it is 125 of 230.
- note: plugins/dev-tools/skills/chrome-extension/SKILL.md:3 "Chrome Web Store review" became "Web Store review"; "Chrome" still opens the description.
- note: plugins/dev-tools/skills/testing-review/references/gaps.md:13 "A small script finds both" is not in the answers table of the scope note.

## T-1355: dev-tools: claude-code-projects gains six lessons from real cloud sessions (2026-12-27)

- note: plugins/dev-tools/skills/claude-code-projects/references/gotchas.md:49 the tag entry does not link to the earlier entry "GitHub API writes are refused" (line 33), which also says that creating a remote ref does not work from the cloud.
- note: plugins/dev-tools/skills/claude-code-projects/SKILL.md:72 a wrong anchor in a skill link is not caught by the two checks tried: `#landing-wrk` left check-packaging and docs_check green. The anchors shipped here are correct.
- note: the Docker `--cpus=4` advice was not run by the builder or by this verifier; it comes from the handoff.

## T-1344: design: ui-iconographer proofs icons beside real type and on a selected surface (2026-12-27)

- decide: plugins/design/skills/ui-iconographer/references/examples/catalogue.json:24 and :25 `page-18` and `page-32` carry the note "An accepted drawing of the same set", while the credit at :35 says every drawing but the letter trials was made for this skill and the proof of #721 holds no neighbour; a reader can take the neighbour for an accepted Ultimate Tokens drawing. -> T-1466
- decide: plugins/design/skills/ui-iconographer/scripts/type-specimen.mjs:114 the font message stands once above the first row; on the seven-row examples page it is out of view from the second row on, where only the disabled type guides show the state.
- decide: plugins/design/skills/ui-iconographer/scripts/check-type-specimen.mjs:111 and :122 the broken copies for "above the row" only hide the message; a copy that moves it below the rows goes red too (my control p1), but the check holds none, so the `r.bottom <= row.top` and `r.bottom <= innerHeight` parts of that rule have no copy of their own. -> T-1466
- note: plugins/design/skills/ui-iconographer/scripts/check-type-specimen.mjs:240 the `copy === html` guard is not in the builder's rule list; it changes only the message, since a copy that changes nothing also fails at :242. Seen red in p5. The WebKit `Alt+Tab` branch at :126 is unlisted too and is exercised only by a WebKit run (ok here).
- note: rule proofs. Removed alone in scratch copies, each red in the case the builder names: font signature check (u4, "a type specimen with a bad font or setting stops with a message and no page"), escaping of the label (u3, "text from the catalogue stays text ..."), one SVG in both slots (u5), script waits for the font (p2, `no failure message`), x-height measured (p3, `x-height at`), CSS rule of the slot guide (p6, `slot by pointer shows ""`). Pristine copies u0 and p0 were green first. Reading the diff found no load-bearing rule outside the list.
- note: `python3 .../scripts/redck.py deviations <artifacts dir>` printed no `process deviation:` line, and the handoff has no `(red)` criterion.
- note: `/tmp/icon-examples` (a copy of a system font, the catalogue and a proof from the builder's run of the documented commands) is still on the machine, outside the repository.

## T-1357: design: ui-geometry compares layouts of control panels as measured drawings (2026-12-27)

- fix-now: plugins/design/skills/ui-geometry/scripts/panel-layout.mjs:60 the chain sum adds measure labels and never checks that the measures join end to end, so a gap measure moved 50px, or the name column and its measure shifted 5px (gaps then drawn 5 and 15, labelled 10 and 10), stays green (both observed).
- note: plugins/design/skills/ui-geometry/SKILL.md:107 the Files list names none of the new reference, example or script.
- fix-now: plugins/design/skills/ui-geometry/references/examples/panel-layouts.html:86 the 16px zero mark on each gain slider (also :104, :149, :175) has no row in the table of lengths, against the reference's own rule at instrument-panels.md:53.
- note: plugins/design/skills/ui-geometry/scripts/panel-layout.mjs:70 a touch area may pass the outer edge unflagged, for example 142px against an edge ending at 140px in ledger row B (observed).

## T-1345: design: ui-iconographer picks a drawing by size and tests both sides of each limit (2026-12-27)

- note: plugins/design/skills/ui-iconographer/scripts/proof.mjs:168 the reference row needs a drawing for `referencePx` (32 by default), so a catalogue of exact slots without 32 or a fallback stops; `references/proof.md` says so.
- decide: plugins/design/skills/ui-iconographer/scripts/type-specimen.mjs:85 a type specimen picks a drawing by size but its captions name only the ID, not the drawing or its limits. -> T-1466
- note: plugins/design/skills/ui-iconographer/scripts/proof.mjs:62 an entry with `drawings` and no `size`, run without `--size`, stops with `no drawing for undefined px` rather than the clearer `Invalid dimensions or grid for <id>`.

## T-1377: design: fill-worksheet shows what a paste will change and refuses what moved on (2026-12-27)

- note: plugins/design/skills/fill-worksheet/scripts/check.mjs:667 the showKind control now adds only `f.input` to the revision (it also added `spec.showKind` before); `revisionOf(f)` cannot see the spec, and the check's assertion is unchanged.
- note: plugins/design/skills/fill-worksheet/scripts/check.mjs:229 the blank-answer check takes the expected `revision` from the value under test; the "carries a revision" check asserts it against the page, a note-only entry included.
- decide: plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:122 the table of a changed or shortened paste still ends its count line with "Your next step: apply what was approved." -> T-1378
- note: plugins/design/skills/fill-worksheet/scripts/reconcile.mjs:41 a retyped paste that drops the fingerprint and every revision reads as an older page's paste; it says nothing was checked, as criterion 2 asks.

## T-1388: sdlc: a session can book a quiet time on the computer (2026-12-27)

- fix-now: changelog.d/T-1388.md:3 says no job of another session starts from the queue, but an older version's own `run` does: observed `old-ran` rc=0 from the Base script during an active booking (the booking survived in the ledger). The spec Limits line (docs/specs/sdlc/gate-lock-admission.md:282) speaks only of an older plugin's waiter.
- decide: plugins/sdlc/scripts/gate_lock.py:703 lets any session that passes `--booking ID` start during the quiet time, and the waiting line shows that ID to every waiter; this is wider than "those of the session that booked". -> T-1533
- decide: plugins/sdlc/scripts/gate_lock.py:138 sets the 4 h limit and the 7 day horizon; the ticket gives no number. -> T-1533
- decide: the handoff Constraints line about reading a project's own list or check has no counterpart in this change; `quiet list` only says that other programs are not looked at.
- note: the load cap still applies to the booker: with `max_load` 16 and load near 16, a second `--booking` job timed out beside the first; with `max_load` 500 it started.

## T-1381: design: explore-variants hands over a choice with checks and a record (2026-12-27)

- decide: plugins/design/skills/explore-variants/references/review.md:8 fixes "before" and "after" as the two variants, while `SKILL.md:46` now says to leave out a variant the agent believes is wrong; neither says which wins for a keep-or-revert page. -> T-1382
- note: plugins/design/skills/explore-variants/SKILL.md:29 "takes the three every recipe answers" lost the noun "questions" to the size cut.
- note: plugins/design/skills/explore-variants/SKILL.md:1 the file has 58 characters left under 18000, so T-1382 must move text out first.
- decide: plugins/design/skills/explore-variants/references/handover.md:61 reader 2's seven unbuilt remarks (rows with several parts, sizes to try, partly confirmed results and others) are listed only in the solo report.
- decide: plugins/design/skills/explore-variants/references/handover.md:48 a slider's "each step" is read as lowest, starting, highest and form changes, not every value (the worked example has 8); confirm that reading.
- note: plugins/design/skills/explore-variants/references/handover.md:103 the example spec's "Not chosen" line lists the unjudged tip beside its button, though the record below it keeps it as not judged.

## T-1347: dev-tools: model-gateway, a core without packages to copy into a project (2026-12-27)

- note: plugins/dev-tools/skills/model-gateway/core/schema.ts:100 replacing `Object.hasOwn(LIMITS, types[0])` with `types[0] in LIMITS` leaves 121 tests green; a type such as `toString` would then still fail, but with "is not iterable" and no path.
- note: plugins/dev-tools/skills/model-gateway/core/events.ts:48 without `if (done) return;` the reader test loops instead of going red (seen in the first verdict and reported by the builder), and the `model_gateway` job in plugins/sdlc/scripts/check.sh sets no timeout of its own.

## T-1385: context: context-system repeats trials with a fresh agent and scores the conclusion (2026-12-27)

- note: T-1385-t1385:.sdlc/runtime/tasks/1385-context-fresh-agent-trials/1385-solo-L2.md:5 the report says nothing is committed (also line 26), but the lane holds cdff40db3 and 24ba4fb65 and the tree is clean.
- decide: plugins/context/skills/context-system/scripts/trials.py:79 a one-word conclusion (such as a tool name) is not compared with the ask; only `givesAway` catches it. -> T-1471
- note: .sdlc/runtime/tasks/1385-context-fresh-agent-trials/trials/result-1.json the real trial's limits stand as the report states them: answers shortened, files read are the helpers' own word, and the yes came from the main session's brief, not a person.

## T-1348: dev-tools: model-gateway, three example adapters and a test kit with planted faults (2026-12-27)

- note: plugins/dev-tools/skills/model-gateway/kit/checks.ts:225 a rejection with `Object.create(null)` makes `String()` throw, so `runKit` rejects with "Cannot convert object to primitive value" instead of reporting red checks (observed). It is not a false pass.
- note: plugins/dev-tools/AGENTS.md:10 says each rule in `adapters/`, `call.ts` and `kit/` has a test that is red without it, while the builder report lists a few entries with no observable proof (`max_tokens`, `incomplete`, `flushHeaders()`, the array case in `sortKeys`).
- note: no type check was run (no `tsc`, no installs), and nothing was tried against a live provider.
- note: `redck.py deviations` printed no process deviation line; the handoff has no `(red)` criterion.

## T-1350: checks: start the 45 forgotten tests, check catalogs in the changed tier, search the tree for conflict markers (2026-12-27)

- decide: .github/workflows/release-check.yml:33 the fast tier now includes three jobs that import PyYAML (`classify-and-resolve`, `decision-questions`, `evaluation-system`) and the workflow installs none; whether the ubuntu-24.04 runner's python3 has it, and how the 48 added jobs fit the 20 minute limit there, is unverified; check before the next release tag. -> T-1350
- note: scripts/check-packaging.py:107 a marker in a doc or a plugin script does not start packaging in `check.sh --changed` (observed rc=0 for a marker in the maintainer guide); it is red only where packaging runs (fast, full, release CI). A line of exactly seven `=` also counts.
- note: plugins/sdlc/scripts/check_select.py:263 `check.sh --changed` prints `nothing to check (base HEAD)` and then runs packaging, for a changed catalog, manifest or probe file.
- note: plugins/sdlc/scripts/check.sh:83 a failing `plugin-tests.py queue` is ignored, so its jobs would drop without a line; a bad list is still red through the `plugin-tests` job.
- note: .sdlc/runtime/tasks/1350-checks-close-gaps/1350-solo-L2.md:26 names four log files in the Artifacts dir; none is there.
- note: docs/work/1350-checks-close-gaps/handoff.md:3 the title says 45 forgotten tests; the list holds 48 commands.
- note: scripts/plugin-tests.json:1 main has moved since the base; with the review sha's list, script and check.sh copied onto main, `plugin-tests.py check` passes and `context-context-system` runs 184 tests ok.

## T-1349: dev-tools: model-gateway, the guide, provider pages and an audit for existing gateways (2026-12-27)

- decide: `plugins/dev-tools/skills/model-gateway/kit/ours.ts:23-33` and `plugins/dev-tools/skills/model-gateway/kit/checks.ts:29-35`: stopping a talk through a new optional `signal` is new behaviour with five new tests, and the handoff's Non-goals name "new code beyond repairs". Keep it here, or move it to a ticket of its own.
- fix-now: `plugins/dev-tools/skills/model-gateway/references/tools.md:1`: the page has no "advice" line, unlike the six topic pages, and lines 8 and 10 speak about providers without a link. The Constraint asks for a source and a date, or the word advice.
- fix-now: `plugins/dev-tools/skills/model-gateway/references/alternatives.md:24`: "The kit runs against these too" was never tried (line 3 says "None was run"), and `references/not-tried.md` does not list it.
- note: `plugins/dev-tools/skills/model-gateway/references/setup.md:25`: the sentence on Google's older API has an address and no day. `plugins/dev-tools/skills/model-gateway/references/anthropic-messages.md:26` names no page.
- note: `plugins/dev-tools/AGENTS.md:10`: the sentence that each rule has a test that is red without it now excepts "a few entries whose removal nobody can see from outside" and does not list them. It corrects the T-1348 follow-up at `docs/work/NOTES.md:2455`, so it is not under Loosened checks.
- note: Rule proofs, four of the fifteen removed one at a time in scratch copies `m1/` to `m4/`, each red in `node --test tests/kit.test.ts tests/call.test.ts`. The `try`/`catch` in `wordsOf` (`core/errors.ts:36-42`): "a lost connection is a network error, before and inside the stream" and "planted fault: a gateway that always rejects, with whatever it likes" fail with "Cannot convert object to primitive value". The `catch` around a tool (`kit/ours.ts:30-32`): both "keeps what one tool did when the other one throws" cases fail, `changed` is `[]`. The `stop?.aborted` line (`kit/ours.ts:26`): "starts no tool after the talk was stopped" fails with `[ 'Oslo', 'Bergen' ]`. `wordsOf` in `lost` (`call.ts:98`): "a lost connection is a network error" fails. I read the diff of `kit/ours.ts`, `call.ts`, `core/errors.ts` and `kit/checks.ts` for a rule the list leaves out and found none.
- note: no receipt covered the gate, so I ran `bash plugins/sdlc/scripts/check.sh --changed f7708662eaf9e8e23a45c2b8e8891bd392ea85d7` under `gate_lock.py run --receipt --need compute_units=4 --nice`: "check: 5 jobs ok in 16s", exit 0, `docs_check: 0 errors`, `packaging: ok`. `git diff --check` exit 0. The tree was clean before and after (`git status --short`, 0 lines), HEAD is 4293eb3a9.
- note: `redck.py deviations` printed no process deviation line; the handoff has no `(red)` criterion and no command spans, so each criterion was checked by the runs and file reads named above.
- note: `plugins/dev-tools/skills/model-gateway/references/setup.md:57`: `https://red.example` is a made-up host in the setup example, and the only one of 46 addresses that does not answer.

## T-1378: design: fill-worksheet shows a value where it will appear (2026-12-27)

- fix-now: plugins/design/skills/fill-worksheet/assets/places.js:84 a template whose `data-value` element is a `form` that holds a control named `replaceChildren` passes the build and throws "replaceChildren is not a function" in the frame's load handler (both engines). The place then says nothing at load and "This template has no element for the text" after an answer. The answer is copied and kept, and nothing outside the place differs, so criterion 3 holds. The file's own header says such calls go through the prototype; this one does not.
- decide: plugins/design/skills/fill-worksheet/references/places.md:20 says the build refuses anything a template would load. `problems()` returned [] for image-set with a string, a `background` attribute, an svg `image href`, `use href` and `ping`. The frame stopped all of them (0 of 10 reached the server), so either the sentence or the patterns in build.mjs:29 change. -> T-1437
- decide: plugins/design/skills/fill-worksheet/assets/worksheet.css:81 from the first verdict, file unchanged since: on a worksheet without the new entries the scroll position after a focus move differs by 24 to 64 px (`scroll-margin-bottom`). Passed under criterion 6 as part of the button.
- decide: docs/work/1378-worksheet-in-its-place/handoff.md criteria 4 and 6: a worksheet that already had `constraints.enum` gets a changed page (353 against 361 elements on the demo). Passed on the Context's approval of offering the allowed values.
- note: plugins/design/skills/fill-worksheet/assets/demo.worksheet.json the demo's places say "No value to show yet." until a draft is chosen; criterion 7 passed on the state after one choice.
- note: both defects of the first verdict are repaired. `bash scripts/check-design.sh --changed 854cc8ba5d707fb620543509b7df667d3a41f476` in the lane at da9fd3359: exit 0, 0 FAIL lines, "8 checks, 0 failed". The same command in a throwaway worktree at b477efa4b: exit 1, "FAIL fill-worksheet/scripts/places.test.mjs". `git grep 'places\.test'` outside docs/work finds nothing.
- note: rule proofs, each removed alone in the throwaway worktree and seen red, then restored (37 pass): a failing test planted in `places-cases.mjs` (38 tests, 1 fail, so the gate's file runs the cases); `textarea` out of `NO_TEXT`; the self-closed exemption out of `NO_TEXT`; `NO_TEXT` back to comments only. Each of the last three: "one element of a template carries data-value" fails. Seen red in my check.mjs run in both engines: `?.` ("the page broke"), the `isConnected` rule ("wrong words"), the try and catch ("the answer is lost"), the words of the catch ("the error is not said"), `if (!t) return;` ("other words after an answer"). I found no rule in the repair diff that the list leaves out.
- note: plugins/design/skills/fill-worksheet/scripts/check.mjs the control for `if (!t) return;` moved from "one value in two places" ("the page broke") to the case of a host without a frame ("other words after an answer"), because the new catch keeps that error in the place. Same edit, still red, so not listed as loosened.
- note: `bash plugins/sdlc/scripts/check.sh --changed 854cc8ba5d707fb620543509b7df667d3a41f476`: exit 0, 4 jobs ok. `node plugins/design/shared/page-kit/sync.mjs --check`: exit 0, and the diff does not touch `assets/feedback.js` or `assets/feedback.css`, the two files with `page-kit` marks. `ship-digest`, which copies this skill's `schema.mjs`: its `check.mjs` exits 0. `redck.py deviations`: no line.
- note: not run by me: Firefox. The builder's receipts are for tree a81d5eec2a62, not the review tree, so I ran Chromium and WebKit myself.

## T-1383: dev-tools: repo-organization lists every mention of a path and who is in the way (2026-12-27)

- fix-now: plugins/dev-tools/skills/repo-organization/scripts/path_mentions.py:49 `VARIABLE` allows `\{\w*\}` only, so `f"old/stuff/{self.name}.py"` and `"old/stuff/%s.py" % n` are listed with no `?` and with the placeholder in the target, while `{name}` gets `?`. The `NOT READ` sentence at line 605 says a written part with a variable is marked `?`. The places are listed, so nothing is missing.
- note: rule proofs sampled: removing the net gave 40 failures, `in_front` 9 and `longest` 3. Removing the four guards declared as speed only left the output on my fixture identical.

## T-1374: design: ui-geometry tries a page under difficult conditions (2026-12-27)

- decide: `plugins/design/skills/ui-geometry/references/conditions.md:37` a fault that lies wholly between two sizes that were read prints no line. Seen: `#nav { min-width: 700px }` that a media query drops under 600px prints nothing under `narrow-window` with the default values (reads 1280 768 480 320 400 360 340 350 345 347 348 349, none from 699 to 600), and `#nav sticks out 1px | fails from 699px, fine at 700px` once the project adds 650. The closing line and this paragraph name the miss and say to add a value at each breakpoint, which is the bar try 3 held; whether the default values should come closer, or be read from the page's own media queries, is open. -> T-1586
- note: `scripts/check-design.sh:107` the full `bash scripts/check-design.sh --changed 6267d18f414eb54c1b64aeb3490a88c06b08076a` was not run here. `gate_receipt.py covers` answered `run it: no receipt for tree 3845d163e8a8: the newest one is for a3cc06058d22`; the land gate runs it.
- note: `plugins/design/skills/ui-geometry/scripts/check-conditions-browser.mjs:1` the page cases ran without the gate lock. `gate_lock.py run --receipt --need compute_units=1 --nice` waited 484 s for a slot (load 33 to 72 over cap 16) and never started; that waiting process was stopped by its pid and the script run directly, about 2 minutes, green on the first run.
- note: `plugins/design/skills/ui-geometry/scripts/conditions.mjs:161` my own removal that did not end left two node processes (30576, 30613); both stopped by pid, none of mine still runs. The throwaway worktree is removed.
- note: `plugins/sdlc/scripts/lanes.py` the owners list still holds `plugins/design/skills/ui-geometry/scripts/conditions-browser.mjs` for T-1374-t1374, a path the diff does not hold since the page script was renamed.
- note: `docs/work/1374-geometry-hard-conditions/skips.md:10` the Tree holds one uncommitted line, a time budget approval, added after the review sha; it is outside what this verdict covers and was left alone. `git rev-parse HEAD` is 2044bb43d and `git status --short` shows only that file after all runs.
- note: `plugins/design/skills/ui-geometry/scripts/conditions.mjs:1` during this run the session's working directory moved to `.worktrees/pr-779` and back, with a notice to run commands there. Every check here ran in the Tree by its full path, as the brief requires; nothing was run or written in `pr-779`.
- note: `python3 redck.py deviations` printed no process deviation; the handoff has no `(red)` criterion.

## T-1351: checks: a landing runs only the jobs its change can affect (2026-12-27)

- note: rule proofs, two removed alone in scratch copies: `elif landing and p in added` disabled gives 22 failing selftest cases; the `lstat` regular-file guard removed makes `landing: a new docs/link.md starts every fast job` fail. No added rule was found missing from the report's list.
- note: the four exempt folders rest on the builder's trace of 2026-12-27. My check was narrower: a grep of the sdlc job scripts for repo-root access, a read of the job lines, and the plants above. I found no uncovered job; no check enforces `WALKERS`.
- note: the builder's whole `--changed` run had 1 of 147 jobs red (`dispatch-3`), green when run alone. The change does not touch `dispatch.py`; I did not rerun it.
- note: the builder reports the lane holds no claim on `AGENTS.md`, `plugins/sdlc/scripts/check.sh` and `check_select.py` (T-1374 held the area), so landing may refuse them until claimed; I did not check the claims.
- note: scripts/check-packaging.py reads tracked files only, so an uncommitted new file with a conflict marker passes it (rc=0 observed); a landing tests a commit.
- note: plugins/design/skills/ui-geometry/scripts/peer-copies.mjs:112 fails with `SyntaxError: Unexpected end of JSON input` in a checkout reached through a symlinked path (`/var/...`) and passes from `/private/var/...`; the design gate is unchanged by this ticket, cause not traced.
- note: .github/workflows/release-check.yml:2 still calls the full `check.sh` the local land gate; older than this ticket.

## T-1368: dev-tools: testing-review — Check affected suites for missed consumers and smoke coverage (2026-12-28)

- decide: docs/work/1368-testing-review-selection/handoff.md: the Done when list asks to run every check that needs no login, but the first trial's unverified items need an install or browsers rather than a recorded login (the build was told to install nothing); accept that list or authorize an install before closing.
- decide: docs/work/1368-testing-review-selection/handoff.md: the Done when list asks for sanitized evidence attached from both projects; the only evidence is in the private run report, so a sanitized copy is still to be made at close. -> T-1368
- note: plugins/dev-tools/skills/testing-review/references/selection.md:40: the listing command was not run in either trial or by me, so the runner-listing path of this section is untried.
- note: plugins/dev-tools/skills/testing-review/references/selection.md:40: `npx` can fetch a runner that is not installed, although the next advice assumes it stays uninstalled; `npx --no-install` would avoid that.

## T-1352: checks: one script runs the local release check the way CI does (2026-12-28)

- decide: scripts/release-check-local.py has not run with the real full check and design gate, nor with a real Node 22; the builder records that the full tier never ran under the Python wrapper, so the next release is its first real run. -> T-1352
- note: scripts/release-check-local.py:114 `errors='replace'` has no case (removing it leaves the selftest green); it was judged decoding hygiene, not a rule of this ticket, and without it a non-UTF-8 byte would crash the run rather than pass it.
- note: repo-wide `check.sh` was not run here (no criterion names it). Run at e6a34cf2 and green: the script's selftest, `bash -n check.sh`, `docs_check.py` (0 errors), `check-packaging.py`, `git diff --check`.

## T-1371: design: ui-design-system compares what the guide and the product show (2026-12-28)

- note: plugins/design/skills/ui-design-system/references/drift.md:95 `--pair` cannot say how a theme is switched, so default themes report dark differences on an attribute-switched product; documented there.
- note: docs/work/1371-design-system-drift/skips.md:10 records an approved time budget; it is a ticket record and changes no check in the code.

## T-1387: sdlc: /ask shows one list of everything that waits for the person (2026-12-28)

- fix-now: plugins/sdlc/scripts/task_paths.py:198, a code fence that opens on a list line (dash, space, three backticks) is not seen as a fence, so its indented closing mark opens a block that runs to the next fence. Observed with a later fence in the file: the real question in between left the list, with nothing about it under `## Not read`. Observed with no later fence: the question after it was still listed.
- decide: plugins/sdlc/skills/ask/SKILL.md:98, the Intent says the list is also in what the factory reports, but only this skill states it; `agents/factory.md` is outside Files and no criterion names it. -> T-1473
- note: plugins/sdlc/skills/ask/SKILL.md:5, whether `Bash(git hash-object -- :*)`, with a space before `:*`, matches the command in a permission check was not verified; `selftest ask` only compares the text.
- note: plugins/sdlc/scripts/task_paths.py:337, a ticket with no branch is versioned as `HEAD`, so any later commit in the checkout drops its yes; the live run showed `May T-1352 be closed?` bound to this lane's HEAD.
- note: plugins/sdlc/scripts/task_paths.py:361, a `##  Deferred` heading with two spaces is still not read, as the builder states.

## T-1365: dev-tools: closed-loop-run — Verify offline Media Library previews under restricted viewer access (2026-12-28)

- decide: plugins/dev-tools/AGENTS.md:18 names the first project (again at :19), whose source repository is private, in a public repository; older than this lane (see #5).
- decide: docs/work/1365-offline-media-verification/handoff.md, "Done when" bullet 3: the maintainer still has to accept the six unverified items (1365-solo-L2.md:62-69) before the ticket closes.
- note: .sdlc/runtime/tasks/1365-offline-media-verification/1365-solo-L2.md:75-93 names runner scripts (`run.mjs`, `mut*.mjs`) that I did not find in the trial folders; the printed block was enough to rerun the trials.
- note: plugins/dev-tools/skills/closed-loop-run/updates-log/20261228-media-deliverable/changelog.md:12 still says `verification: pending`, as does the new row in updates-log/CHANGELOG.md.
- note: plugins/dev-tools/skills/closed-loop-run/references/media-deliverable.md:38 recommends Playwright; its WebKit with an offline context (`newContext({ offline: true })`) failed every `file:` navigation with an internal error here, which the page does not mention.
- note: not rerun by me: the 136 full-size images, the deck slide counts, the five storyboards' shot counts and play control, the film cut to 40 percent, the fragmented-clip row of the fault table, and the 0 cues Chromium loads from a linked caption file.

## T-1386: context: context-system finds the old sentence after a decision and shows what holds each rule (2026-12-28)

- decide: plugins/context/skills/context-system/SKILL.md:3 the skill description and the trigger suite do not name the two new routes. -> T-1471
- note: plugins/context/skills/context-system/scripts/old_sentences.py:285 a sentence in quite different words is listed by name only when the person gives it under `known`; otherwise only the generic line stands there.
- note: .sdlc/runtime/tasks/1386-context-old-sentences/removals.txt the list the solo report cites is in the main checkout, not in the lane's artifacts dir.
- note: the builder's "868 removals, 0 survive" was not repeated in full; six rules were removed here.
- note: ../../../.local/state/sdlc/gate-lock/receipts/4bef69a77e22018359a194807c68ac52.json `check.sh --changed 5c02e980e` has rc 0 on tree 5e2878e6, the review commit's tree. `check.py --strict` on the skill: 0 layers failed, 13 of 13 routes. `redck.py deviations` printed nothing.

## T-1375: design: ui-geometry checks a length against its neighbour (2026-12-28)

- fix-now: plugins/design/skills/ui-geometry/scripts/neighbours.mjs:198 run through a symlinked path, `main` never runs: the command prints nothing and exits 0, which reads as "every pair holds" (observed). The guard is the same as conditions.mjs:260, which predates this change; derive.mjs and fit.mjs compare with `realpathSync`.
- note: plugins/design/skills/ui-geometry/scripts/neighbours.mjs:84 the same two parts cannot be named for `left-edge` with both `"read": "text"` and `"read": "box"`; the second is refused as "named twice".
- note: plugins/design/skills/ui-geometry/scripts/check-conditions-browser.mjs the case "without its rule a relation finds nothing" drops the rule from the `relations` argument, which gates only the collecting of faults, not `judgePair`.
- note: plugins/design/skills/ui-geometry/references/neighbours.md the constraint to take pairs and tolerances from a project's own list or check is carried by instructions only; the command reads just its pairs file and the conditions project file.

## T-1382: design: explore-variants has a short way and stays within what the product can do (2026-12-28)

- decide: plugins/design/skills/explore-variants/references/review.md:14 work already done is now shown before and after even when one side is believed wrong; this narrows the "leave out what you believe is wrong" rule to proposed answers (builder's own choice).
- decide: plugins/design/skills/explore-variants/SKILL.md:199 "never only in wording or styling" stands beside the one-sentence exception that is only in references/short.md:11, read after the way is chosen; both fresh runs of the new text raised it. -> T-1467
- decide: plugins/design/skills/explore-variants/references/short.md:42 `handover.round-1.md` "beside the picture" has no folder when the picture is a published page. -> T-1467
- decide: plugins/design/skills/explore-variants/SKILL.md:49 a question that fits both the structure and the plan recipe has no tie-break. -> T-1467
- note: plugins/design/skills/explore-variants/SKILL.md:130 the triggers for reading form.md leave out "a control that redraws", which references/form.md:3 names.
- note: plugins/design/skills/explore-variants/assets/template.html:94 the Needs placeholder leaves out "Not checked".
- note: plugins/design/skills/explore-variants/references/form.md:14 "Each variant also carries" now follows the Colours section, so "also" points at nothing.
- note: plugins/design/skills/explore-variants/scripts/check.mjs:2 says it checks what SKILL.md says; part of that text now stands in references/form.md.
- note: the reader runs sit in the main checkout's runtime folder, not the lane's artifacts dir, and the prompt's "when the user answers A" hints at a letter answer for question 2 (the Base reader still took the page).

## T-1384: dev-tools: repo-organization compares the product before and after a move (2026-12-28)

- decide: plugins/dev-tools/skills/repo-organization/scripts/compare_outputs.py `differences()`: a file that is new after the move and differs between two after builds is not listed as differing. Observed: `new.txt` held "1" and "2" and `sometimes.txt` was in one build only, the section said 0, and accepting the two `added` lines gave exit 0. The pre-repair script at b7c1ba86c does the same. -> T-1422
- note: plugins/dev-tools/skills/repo-organization/scripts/compare_outputs.py `compare()`: the AFTER header counts the last build only ("4 in site") while COUNT counts all after builds ("5 after").
- decide: docs/work/1384-repo-before-after/skips.md:2 reuses the 27 Dec approval quote for a later, larger overrun (279m of 248m). Ask whether that approval covers it.

## T-1379: design: fill-worksheet asks 'is this right?' and has a short way in the chat (2026-12-28)

- note: plugins/design/AGENTS.md:25 two existing lines of a shared path were extended, not only added to, as the builder reported.
- note: plugins/design/skills/fill-worksheet/SKILL.md the handoff's 15,337 characters is out of date; `wc -m` gives 17,412 of 18,000 now.
- note: plugins/design/skills/fill-worksheet/assets/worksheet.js a Wrong question with no reason is not copied; only the "left" count and the reason hint show it.
- note: plugins/design/skills/fill-worksheet/scripts/check.mjs Firefox was not run, and whether agents follow the written steps was not tried.
- note: `scripts/check-design.sh --changed 1ecdacc72` gave 8 checks, 0 failed; `check-packaging.py` passed; `git diff --check` exit 0. `check.sh` was not run, as no criterion names it.

## T-1356: design: svg-figure-authoring, computed diagrams and flow charts that are checked (2026-12-28)

- fix-now: plugins/design/skills/svg-figure-authoring/scripts/figure.mjs:55 `write` takes the folder of a link whose target does not exist yet, so `render -o <project>/dangle.svg`, with `dangle.svg` a link to `<skill>/assets/new.svg`, exits 0 and creates the file inside the skill; links to existing files and folders are refused. `SKILL.md:45` says the command refuses to write there. No test has this case.
- decide: plugins/design/.claude-plugin/plugin.json:4, plugins/design/.codex-plugin/plugin.json:4 and :14, .claude-plugin/marketplace.json:25 list the plugin's topics in their descriptions and do not name SVG figures; they are outside the handoff's Files, and the report says so. -> T-1423
- decide: plugins/design/skills/svg-figure-authoring/scripts/rules.mjs:94 an `allow` entry with an unknown key is a finding (exit 1, the SVG is written), while every other unknown key of a spec stops with exit 2 and writes nothing. -> T-1423
- note: .sdlc/runtime/tasks/1356-svg-figure-authoring/1356-solo-L3.md names Node v22.23.5; this machine has v22.23.3 and v22.11.0, and all checks of criterion 1 pass on both.

## T-1389: sdlc: one form for a review or a handover on a pull request (2026-12-28)

- decide: docs/work/1389-one-form-for-a-request/handoff.md Constraints say the skill "reads the project's own list or check where there is one"; `thread` reads none and only says it did not look (plugins/sdlc/scripts/messages.py:2129), and the reference tells the reader to follow that list first.
- decide: plugins/sdlc/references/pull-request-messages.md:1 is reached only from plugins/sdlc/AGENTS.md and docs/references/sdlc-internals.md; no skill or agent points to it, so an installed session will not find the form unprompted. -> T-1426
- fix-now: plugins/sdlc/scripts/settings_check.py:155 masks only commit ids that hold a digit, so an all-letter id (the builder saw `dadeeca`) turns `settings_check` red; the builder's full gate run is red on that job alone, and I did not run the full gate.
- note: plugins/sdlc/scripts/messages.py:579 refuses Cc, Cs, Zl and Zp but not Cf, so a form value may hold bidi override characters that reorder how a line looks in a terminal.
- note: checks run here besides the selftest, all exit 0: check.py, scripts/check-packaging.py, docs_check.py (0 errors), prompt_lint.py (0 errors), changelog.py check, `git diff --check`; redck.py printed no process deviation.

## T-1376: design: ui-geometry computes every size again from the project's rule (2026-12-28)

- decide: plugins/design/skills/ui-geometry/scripts/rule.mjs:63 a `round.to` of `1e999` is read as Infinity and accepted, and the output then says `the rule gives NaNpx` with exit 1, not `cannot try` with exit 2. -> T-1451
- note: plugins/design/skills/ui-geometry/scripts/rule.mjs:204 `--json` without a rule has no explained-count field; a reader counts `sizes[].state`. The text output states the count.
- note: .sdlc/runtime/tasks/1376-geometry-one-rule/1376-solo-L2.md:27 the older Rule proofs entries and the case count of 19 describe a6bdd9762, as the block itself says; the file now has 20 cases.

## T-1390: sdlc: say before the start which tickets can run together (2026-12-28)

- note: .sdlc/runtime/tasks/1390-plan-around-shared-files/1390-solo-L2.md:12 the cited shards are wrong: 34/38 is `rewritten_report` and 28/38 is `checks_c1_to_c13`; the together cases are 32/38 and their mutants 25/38.
- note: plugins/sdlc/scripts/lane_view.py `together` run from a subdirectory (tried in plugins/sdlc) calls every ticket `not known` because it reads `Path(cwd, '.sdlc')`; `lanes.py open --dry-run` says the same from there, and the answer errs on the safe side.
- note: plugins/sdlc/scripts/lane_view.py `together` heads a ticket held only by `max_writers` as "after the open lanes" although one landing frees a slot (seen for T-1410); the `limit:` line is its only reason.
- note: plugins/sdlc/scripts/lane_view.py `beside` without `into=` fails `case_together` only by a crash (FileNotFoundError on the planned path), not by a wrong output line.

## T-1380: release: each release carries the worksheet builder as one file with a checksum (2026-12-28)

- note: scripts/worksheet-bundle.mjs:55 `run` sets `cwd: ROOT` (as does the `gh release view` call in `attach`); with it removed from `run` the selftest still ends `32 checks, 0 failed`. No document promises a run from another folder and the written commands run from the repository root, so I count it as plumbing and not a missing rule.
- note: scripts/worksheet-bundle.mjs:107 `attach`: the sources come from the tag but the bundling code from the checkout, so a rerun for an old tag after the script changes fails the comparison; docs/references/release.md:31 says only "from the tagged commit".
- note: scripts/worksheet-bundle.mjs:107 `attach`: `release not found`, `--json assets` and the download address were never run against the real `gh` or GitHub; the first real release is the first test.
- note: .github/workflows/release-check.yml:28 runs Node 22 on ubuntu-24.04; the verifier runs of the selftest were on macOS with Node 24.18.0 only.

## T-1372: design: ui-design-system presses every control in the guide (2026-12-29)

- fix-now: plugins/design/skills/ui-design-system/references/press.md:96: in WebKit on a local address a SharedWorker's `fetch` also reaches the server (3 hits per run, on `127.0.0.1` and the LAN address) and its button reads `nothing changed`; the row names only downloads and sends over an open WebSocket. The report's top line ("what a worker sends") does cover it.
- note: plugins/design/skills/ui-design-system/scripts/press.mjs and scripts/press-page.mjs: the builder lists removals with no red case (`if (window.RTCPeerConnection)`, `window.navigation?.`, the quiet-network limit, `context.close()`, `control.says &&`); they guard older browsers or cost, and I did not count them as rules.

## T-1358: dev-tools: add a google-analytics skill for GA4 setup, consent and report verification (2026-12-29)

- decide: .sdlc/runtime/tasks/1358-google-analytics/1358-solo-L3.md:23 the builder reports that in the first round it removed the second wall in a mutation run, so a few requests with the made-up ID may have reached www.google-analytics.com; this is not the Element Capture acceptance run, but it touches the handoff's "Never send synthetic traffic to production".
- decide: docs/work/1358-google-analytics/handoff.md the maintainer still has to accept the "unverified" list before the ticket closes (Done when 4).
- decide: plugins/dev-tools/skills/google-analytics/scripts/audit.mjs:340 two tags loading the same ID are listed under Tags but get no FOUND line (from L2-2). -> T-1434
- note: plugins/dev-tools/skills/google-analytics/scripts/audit.mjs:340 the audit alone does not name an event without a control; only the browser test does, and SKILL.md says so.
- note: plugins/dev-tools/skills/google-analytics/tests/verify-consent.mjs:208 the new wait case has a 1 s margin (send after 5 s, default wait 6 s); it held today at load above 20.
- note: plugins/dev-tools/AGENTS.md:28 the solo report says another lane changes the same limit number; I did not check this.
- note: docs/work/1358-google-analytics/handoff.md the builder's `check.sh --fast` receipt is for ba734d1d9, before main was merged in; I ran `check.sh --changed`, not `--fast`.

## T-1373: design: ui-design-system asks what is missing against a list from outside (2026-12-29)

- note: plugins/design/skills/ui-design-system/references/outside-list.md:128 the `grep` also prints an id selector that starts with three hex letters (`#feedback { display: none; }` matched) and misses `50vh`, so "nothing if there is none" on the line above it is stronger than the command.

## T-1366: dev-tools: Add release-reconciliation for source, receipts and public availability (2026-12-29)

- note: report item 7 (the walkthrough video) needed no login and was checked after the build. The finding went to the maintainer directly.
- note: report item 15 (store rules taken from a sub-agent's quotes): I opened the Chrome update and publish pages and the Figma publishing guide today, and the rules named under #5 and #6 are there.
- decide: report item 13 lists a fresh install as unverified, but an `npm install` of `@ultimate-tokens/claude` into a scratch folder needs no login and was not run.
- decide: the ticket closes only when the maintainer has accepted the unverified list; that acceptance is still open.
  - answer: 2026-12-29, asked "Do you accept that list?", said "Accept the list (Recommended)"
- note: `1366-solo-L3.md` names `evidence/` under the main checkout's `.sdlc/runtime`, not the lane's artifacts dir, and ends with a home path; keep that path out of the committed Outcome.

## T-1400: sdlc: onboard asks how you want to work and switches the mode with one command (2026-12-29)

- note: the builder's whole-gate run is red (`run-selftest`, 153 of 154 jobs) and was made on an older base; the land gate has to run it again.
- note: `plugins/sdlc/scripts/onboard.py:7241` the full `onboard.py selftest` was not run by me; the built-in negative variants of the gates did not run, only the positive runs above and two removed rules.
- note: `README.md:35` names the folder of `onboard.sh` for Claude Code and a clone, not for a Codex install.
- note: `redck.py deviations` printed no process deviation; `git diff --check`, `check-packaging.py`, `prompt_lint.py`, `docs_check.py` and `check.py plugins/sdlc` reported no errors.
- decide: `plugins/sdlc/scripts/onboard.sh:14` the limit of three answers lives in the shell, not in `onboard.py`.

## T-1399: design: ship-digest opens with the last release and keeps its answers (2026-12-29)

- decide: plugins/sdlc/scripts/digest.py:117 `cells()` treats a pipe in a code span as text, but GitHub splits there. A stray backtick can then pair with one in a later cell: ``| T-1163 | an open ` tick | `fail` |`` reads as unreadable and the headline says `release CI passed`, while GitHub shows `fail`. No real report since 2026-12-19 has such a row. -> T-1452
- decide: plugins/design/skills/ship-digest/scripts/build.mjs `headline`: an unreadable Contents row that says "fail" does not reach the headline, and its `independent check not recorded` means "the report does not say who checked" in SKILL.md, which is not the reason here. -> T-1481
- decide: plugins/design/skills/ship-digest/references/digest.schema.json: the base `build.mjs` refuses the new collector's output (try 1: `unknown key not_tested`), so an older design plugin beside a newer sdlc plugin builds no page. -> T-1537
- decide: plugins/design/skills/ship-digest/SKILL.md: "whatever the period" holds for the learnings in the JSON; `collect` gathers only its window, so older open ones need an earlier `--since`. -> T-1481
- fix-now: plugins/design/AGENTS.md:26 still describes the old page; the paragraph appended at the end says it replaces this.
- note: scripts/check-design-browser.sh: ship-digest's browser half is in no gate.
- note: plugins/sdlc/scripts/check.sh: neither round 2 of the builder nor this run ran the sdlc gate at `54b28aa`; no criterion names it and the land gate runs it.

## T-1401: sdlc: onboard suggests a mode with its reason and sets Live up lightly (2026-12-29)

- decide: plugins/sdlc/scripts/onboard.sh:16: with no answer the terminal script writes nothing, and `onboard.py start` without `--yes` does the same. I read criterion 3 as met by `start --yes`. -> T-1478
- decide: plugins/sdlc/scripts/onboard.py, `_setup_todo`: `setup --init` without `--mode` in a repository that is not light still declares factory, not the suggestion. -> T-1478
- decide: the builder reports that a light setup without a session agent fails `onboard.py check` after its first ticket. I did not reproduce it. -> T-1478

## T-1402: product-metadata P1 — portable contract, discovery and read-only audit (2026-12-30)

- note: `bash plugins/sdlc/scripts/check.sh --changed dbe4863b112f` (named under Verification, not a criterion) did not run: it waited about 10 minutes in the gate queue at load 40 to 48 and I stopped it. The builder's run predates the last repair and the merge of main; the land gate still has to run.
- decide: docs/work/1402-product-metadata-p1-audit/handoff.md:45 criterion 6 holds paid fresh sessions that run after verification; give them a criterion of their own with `[owner: nonoun-author]` so the close does not drop them. -> T-1402
- decide: plugins/dev-tools/skills/product-metadata/scripts/audit.py the builder reports that Python 3.9 drops an HTML comment inside a `<title>`, which gave a META finding on an unfilled template; I did not reproduce this.

## T-1541: design: the new skill ui-docs-site makes documentation pages for a UI kit (2026-12-30)

- note: scripts/check-design.sh:125 adds `ui-docs-site/scripts/check-page.mjs` to `SKIPS` (headless classification of a new script); `ui-docs-site/test` runs it in the browser gate.
- note: plugins/design/skills/ui-docs-site/scripts/test.mjs:48 the `PLAYWRIGHT_FROM: ''` clear is not in the builder's rule list; removed here with `PLAYWRIGHT_FROM` set, the case went red, so it is proven. `NODE_PATH: ''` was not removed alone.
- decide: plugins/design/.claude-plugin/plugin.json:4 and plugins/design/.codex-plugin/plugin.json:4 descriptions list the design topics and do not name UI kit documentation sites. -> T-1575
- note: scripts/check-design.sh:221 when `check-design.sh` is in the diff, the selection comes from `CHECKS`, so a removed row also drops that skill from the script audit (older behavior).
- note: the verifier hook refused `git worktree add` (`SDLC_TMP_WORKTREES` unset in this session), so all mutations ran in a `git archive` copy of b047ecb under the scratch folder; the lane stayed unchanged. Playwright was installed only into that scratch folder.

## T-1403: product-metadata P2 — destination assets and Presence Proof Sheet (2026-12-31)

- fix-now: plugins/dev-tools/skills/product-metadata/tests/guard.py:26 `inside()` compares path text. Under `guard.guarded(<folder>)` a write to `<folder>/../escaped.txt` went through and the file lay beside the folder. `assets.py` cannot build such a path today (an export name has no `/`), but `plugins/dev-tools/AGENTS.md:27` says the guard holds it to the folder. Compare resolved paths or refuse a `..` part, with a case. -> T-1404
- decide: plugins/sdlc/scripts/check.sh the pool prints `ok: product-metadata-pictures-if-pillow` when the picture tests did not run. Only the job's name and the `NOT RUN` line in its output say so. A state "not run" in the pool is outside this ticket's files. -> T-1591
- decide: plugins/dev-tools/skills/product-metadata/scripts/assets.py:222 the record names a font by name and SHA-256, with FreeType's version in `made_with`. Criterion 5 says "font versions"; I counted the hash. A version text from the font's name table would end the question. -> T-1404
- note: plugins/dev-tools/skills/product-metadata/references/destinations.md:108 says the lower limit 10.1 was not tried. It ran here: Python 3.9.6, Pillow 10.1.0, 55 tests OK, export and `--verify` `SAME`. Its pictures differ in bytes from those of 11.3.0 for 9 of 13.
- note: plugins/dev-tools/skills/product-metadata/scripts/assets.py:391 `--verify` believes `made_with` of the record. A record whose `made_with` was edited gets `ANOTHER VERSION`, exit 2, not `STALE` (seen).
- note: plugins/dev-tools/skills/product-metadata/tests/test_optional.py:22 in a Python without Pillow this case cannot see a guarded `import PIL` in `audit.py`, because nothing lands in `sys.modules`. It is red only where Pillow is installed (seen with 11.3.0). `import assets` is caught in both.
- note: rule proofs: 26 removals of my own, each alone in a copy of the skill, all red, among them `assets.py:126`, `:128`, `:139`, `:187`, `:205`, `:216`, `:220`, `:246`, `:269`, `:384`, `:393`, `:395`, `:406`, `:52`, `guard.py:26` and `:48`, the `SkipTest` block and one schema rule. The builder's list has every `need(` line of `assets.py` and `guard.py:26`, `:32`, `:37`; I found no rule of the diff that it leaves out. `redck.py deviations` prints nothing.
- note: Verification commands in the lane at the review sha: `plugin-tests.py run product-metadata` exit 0 (84 tests), `run product-metadata-pictures-if-pillow` exit 0 (`NOT RUN`; 55 OK with a Pillow `python3` first on PATH), `plugin-tests.py check` PASS (59 commands), `check_skill_independence.py --run product-metadata` SAME, `check-packaging.py` PASS, `check.sh --changed e0fdd2fd` exit 0 (7 jobs ok), `git diff --check e0fdd2fd` exit 0, `context_review.py inventory`: 2,965 of 2,978 characters for dev-tools. The builder ran `check.sh` against 2d5e02c4c, not the base of this brief.
- note: unverified: routing in a fresh Claude or Codex session (no paid calls; the static route and probe checks are green), a real tab, phone, store or chat, and any recognition or approval by a person.

## T-1404: product-metadata P3: channel adapters, live reconciliation and cross-project acceptance (2026-12-31)

- fix-now: plugins/dev-tools/AGENTS.md:27 ends "without a record of any channel", but the trial inputs of the first project held records that could not answer (no last day); `references/channels.md` says it correctly.
- note: plugins/dev-tools/skills/product-metadata/tests/test_title.py:1 not run on a real Python newer than 3.10.17 (carried from try 1).
- note: plugins/sdlc/scripts/check.sh `--changed` is unverified by me in both tries; no criterion names it. The land gate must run it.

## T-1624: repository: the test of the browser check runner takes less time (2026-12-31)

- note: scripts/test-design-browser.sh:220 the output group's `collect "$output"` is not in the rule list | pasted pair command keeps the default companion path | red: with `wait "$output"` and the case forced to fail, `--output` exit 0 although it printed `not ok` (run in the previous try on the same script)
- note: scripts/test-design-browser.sh:220 the removed-row group's `collect "$row"` call is not listed by itself | deleted skill needs no row | red: with `wait "$row"` and the case forced to fail, `--output` exit 0 although it printed `not ok` (previous try)
- note: scripts/test-design-browser.sh:630 the width group's `exit "$fails"` is not in the rule list | 1, 2 and 3 at once: only the planned failure | red: without it, with those cases forced to fail, three `not ok` lines printed but the tail did not count them (previous try)
- note: .sdlc/runtime/tasks/1624-browser-runner-test-takes-less-time/1624-solo-L2.md:17 the report says the slowest run after against the fastest before saves 23.8 percent, below a quarter; medians, means and both in-turn pairs are above it.
- note: scripts/test-design-browser.sh:220 when the whole script is started as a background job, "headless design queue" is not ok (INT is ignored); it passes in the foreground.
- note: scripts/check-design.sh still estimates 176 s for this check; it only decides start order.
- note: scripts/test-design-browser.sh:541 sample of listed rule proofs, reproduced in the previous try on the same script: without the `wait` after the four summaries all four rejection cases are not ok; with the refused call removing `run.env` and the earlier summary reused, the stale-inputs case passes.
- decide: scripts/test-design-browser.sh:662 the builder reports that "no stub left running after the host kill" searches a path most stubs do not carry, so the case may see little; pre-existing, not tested by me.

## T-1627: repository: the checks on a Mac start Git without the starter of Apple (2027-01-01)

- note: plugins/sdlc/scripts/check.sh:242 the `git:` line is printed after the job list, not before it | release-check-local selftest | red: with the line moved to the top, `FAIL: check.sh queues this selftest as a fast job`, rc=1 (rc=0, 0 failed on Tree)
- decide: docs/work/1627-checks-use-the-real-git-on-macos/handoff.md criterion 6 was measured as sums of cases; say whether a run of the six whole jobs is still wanted.
- decide: plugins/sdlc/scripts/gate_lock.py selftest failed once with `git commit` exit 128 with the program folder first (builder report); cause unknown, not rerun by me.
- note: plugins/sdlc/scripts/check.sh full tier and `--changed <base>` without `--fast` were not run by me; the builder leaves the latter to the team lead before landing.
- note: `packages.test.mjs` of ui-design-system (3 pass) and `release-check-local.py selftest` (0 failed) are green on Tree.
