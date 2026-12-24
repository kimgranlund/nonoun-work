#!/usr/bin/env python3
"""lanes.py: the one home of the lane lifecycle. Probe, open, close, finish, ready, sweep, list, status, check, port and archive a lane.

  lanes.py probe <name> [--agent claude|codex] [--ticket ID]... [--kind K] [--base REF] [--into REF] [--path DIR] [--branch NAME] [--json]
                                           read-only (T-1254): what open would do here: instructions, action (open, reuse, stay,
                                           blocked), owner, path, branch, base, into, command, reason; exit 1 only when blocked
  lanes.py open <name> [--base REF] [--into REF] [--ticket ID]... [--tickets ID,ID] [--kind fanout|integration|live|solo|standalone]
                [--agent claude|codex] [--title TEXT] [--root .sdlc] [--path DIR] [--branch NAME]
                [--no-claim | --claim [--by AGENT]] [--dry-run]
  lanes.py close <name|path> [--into REF] [--discard] [--force] [--dry-run]
  lanes.py finish <name|path> [--backup REMOTE/REF] [--transcript JSONL] [--verifier-transcript JSONL]
                  [--solo-agent-id ID] [--verifier-agent-id ID] [--no-ticket [--allow-root]] [--force] [--approved "<who: why>"]
                                           --no-ticket (T-0821): a lane with no local ticket commits, merges into a scratch
                                           tree at into, runs the land gate there, fast-forwards into and closes the lane;
                                           no record, verdict or ticket close; a hash_bound: path needs a pass verdict
                                           from --verifier-agent-id (its transcript's final message or the file it names);
                                           T-0872: refuses conflict markers, regenerates lane_generated: conflicts, runs
                                           lane_after_land:, and lands into the record's into, main or not (Finish);
                                           T-0942: stops at scope before the commit on a new or changed host-loaded root
                                           file (stray_root), unless --allow-root lands it on purpose
  lanes.py ready [<name|path>] [--ticket ID] [--notify-cmd CMD]   pin the review sha, unlock, and tell the factory (default: the current lane)
  lanes.py sweep [--apply [--delete-branches]] [--json]   a dry run by default: per worktree its path, branch, tip, target, owner
                                           and remove or keep reason; --apply removes the retired lanes' trees, unforced, and
                                           keeps each branch unless --delete-branches (Sweep, below)
  lanes.py list [--all] [--stale [--fail]] [--json]
  lanes.py list --ready [--json]           one line per ready ref: ticket, lane, sha, path, and stale when the lane moved
  lanes.py list --overlap <path>...        `overlap <lane> <path>` per open plugin lane (not the current tree) whose diff
                                           from its base (committed, uncommitted, untracked) holds the path or a path under it,
                                           then `claimed <lane> <glob>` (` (append)` for an append claim) per claim of such a
                                           lane that meets a path (T-0874)
  lanes.py status [--json]                 read-only (T-0873): one row per plugin lane: ahead/behind its into, merges
                                           clean (git merge-tree --write-tree; ? on git before 2.38), uncommitted count,
                                           last commit age, newest uncommitted-file mtime, its gate_lock grant or queue
                                           row (cwd under the lane), its path claims (T-0874), and `overlaps <lane>` per lane
                                           sharing a changed path
  lanes.py claim <lane> <glob>... [--append]   T-0874 (#102): record that the lane will create or change the paths a git
                                           :(top,glob) glob names, in <lanes root>/claims.json (every worktree shares it) under
                                           the lanes.lock flock as {glob: [{lane, path, mode own|append, at}]}; exit 1 with
                                           `claim refused: <glob> meets <glob>, claimed <mode> by <lane>`, nothing written,
                                           when a glob meets another open lane's claim, unless both are --append (shared
                                           append-only paths such as a CHANGELOG), which print `warn: ... expect conflicts`.
                                           Two globs meet when equal or either matches the other as a path, by git's own
                                           pathspec rules on a throwaway index, so a planned file not yet created counts.
                                           ready and finish refuse an owned path (claims check). close drops the lane's claims
  lanes.py claim --release <lane> [<glob>...]  drop the lane's claims, all or the globs given
                                           With write_areas: on (T-1286) open claims for the ticket: Write areas, below
  lanes.py claims check [--staged]         T-0875 (#102): in the current lane tree, each changed path (lane_paths: committed
                                           since base, uncommitted, untracked; --staged: the index, GIT_INDEX_FILE under a
                                           hook) that meets another open lane's own claim prints `owned by <lane>: <path>
                                           (<glob>)` and exits 1; an append claim prints `append: <path> also claimed by
                                           <lane>` and exits 0; outside a lane `not in a lane`, exit 0. ready and both
                                           finish forms run it first and stop with nothing pinned, committed or merged.
                                           Nothing installs a git hook (.git/hooks is shared by every worktree); to refuse
                                           commits too, the user adds to .git/hooks/pre-commit (executable) the line
                                           exec python3 <plugin>/scripts/lanes.py claims check --staged
  lanes.py owners [--json]                 `<glob>  <lane>  <mode>  <at>` per claim, or none; drops claims of a gone lane
  lanes.py who [--json]                    `factory <session> <evidence>` per sign of an active factory session (T-0821):
                                           a live claude receiver naming a factory, a *.running marker a live process names,
                                           an open fanout or solo lane other than the current tree; else `none`; exit 0
  lanes.py check [--warn]                  C1 placement, C2 ports, C3 record drift; --warn prints and exits 0
  lanes.py port [<path>]                   the port of the lane holding <path> (default the cwd); exit 1 if none
  lanes.py archive list [<branch>]
  lanes.py archive restore <date>/<branch>
  lanes.py orphans                         read-only: snapshot refs and dangling commits whose work is on no local branch
  lanes.py selftest [--shard i/n] [--list]

Design: docs/specs/sdlc/lane-lifecycle.md (section 17 wins over sections 1 to 16). Python API for callers:
open_lane, close_lane, finish, sweep, list_lanes, lane_status, claim_paths, release_claims, owners, still_open(root, ticket), landed, patch_landed, landed_and_gone, config, host_record. open_lane and close_lane
return a dict with rc, message, lane, path and branch; sweep returns (list of those dicts, rc); finish returns the exit code
and prints through its say= callable. open_lane takes
keyword-only path= (the tree; the leaf is its basename), branch= (used verbatim) and check_claim=False (skip the claim
rule for local ids; the ids are still recorded); the CLI spells them --path, --branch and --no-claim.
host_record(name, branch, into, tickets, base=None, cwd='.') writes <lanes root>/host/<name>.lane.json with every
record field (kind host), overwriting a record of that name, and returns it.

Kinds. A tree is a plugin lane when it has a .lane.json at its root, a host record <lanes root>/host/<name>.lane.json,
or a legacy fanout parent (its parent dir holds merge.lock and logs/). Every other tree is manual: list --all shows
it, and nothing here changes it. Old and new branch names are read alike; ownership never comes from a name.

  kind             made by                             path                                branch                into (target)              closed by
  fanout lane      lanes.py open --kind fanout         <lanes root>/<ticket>-<slug>        lane/<ticket>-<slug>  --into, else --base        close after its last ticket lands, or sweep
  integration      lanes.py open --kind integration    <lanes root>/<slug of name>         <name> (wave/<N>)     lane_into:, else main      sweep after the fast-forward
  rolling scratch  fanout.py roll                      <lanes-dir>/rolling, detached       none                  none                       roll itself, at its end
  solo worktree    lanes.py open --kind solo           <lanes root>/<ticket>-<slug>        lane/<ticket>-<slug>  lane_into:, else main      sweep
  live lane        lanes.py open --kind live           <lanes root>/<slug of name>         lane/<slug of name>   --into, else lane_into:, else main  finish --no-ticket, close or sweep
  standalone       lanes.py open --agent A, no ticket  <lanes root>/<slug of name>         claude/<slug> or codex/<slug>, or the standalone_prefix:  as live  as live
  host lane        the Claude host, isolation:worktree .claude/worktrees/<name> (host-owned) worktree-<name>     the integration branch     dispatch.py prune --done, else sweep
  runner tmp       run.sh, dispatch.py                 <lanes root>/tmp/<name>, detached   none                  none                       run.sh EXIT, remove_tmp, reap-tmp-worktrees.sh, wtroot sweep
  manual           a person                            anywhere                            any                   none                       the person; listed, never touched
  host-owned       Codex ($CODEX_HOME/worktrees/*) or Claude Code (.claude/worktrees/agent-*), wtroot.host_owned: sweep prints
                   `kept <path>: host-owned (<host>)` and never closes it, even with a host record; prune --done may (T-0564)

  Names (17.1): kinds fanout and solo need --ticket; kind live (T-0870, a live session's lane) refuses --ticket and
  --claim, so it writes no ticket line, claim ref or main commit, and is locked as solo is; the slug is <name> lowercased with every run of characters
  outside [a-z0-9-] replaced by -, cut to 40 characters; a leading # is dropped from the ticket in the leaf.
  Integration uses <name> verbatim as its branch. Before open creates anything it runs git check-ref-format
  --branch, the clash test over refs/heads (a flat lane beside lane/x, and the reverse) and refuses a tree path that
  exists or is a lanes dir, so a refusal leaves no directory and no record. A legacy fanout lane's into is the branch
  of <lanes-dir>/integration, else main; the integration tree's into is lane_into:, else main. Main is the branch of
  the first git worktree list entry.

  Mapping (T-1254, lane_names): lane/<leaf> names the tree <leaf>, and a prefix the name already carries (lane/, the
  ticket id, the agent's own claude/ or codex/) is not doubled. An explicit branch wins: --branch, else the `branch:`
  line of the ticket. A name with an empty, . or .. part, an invalid ref, a reserved leaf (wtroot.RESERVED), a tree
  outside the root through a symlink, an occupied path and an existing branch are refused with nothing changed. So is, with
  --path too, a folder above the tree or a root that is a symlink, a file or not writable (T-1279, wtroot.path_blocked).
  Reuse (T-1254, locate): the CLI open and solo_run first stay in a checkout its host made (`stay in <path>: ...`, exit
  1), then reuse a lane when same_owner says it is the requester's (`reused <leaf> at <path>; no lane opened`, exit 0)
  and lane_differs finds no difference (T-1282): the same ticket plus every --path, --branch (or branch: line) and --into
  given; without a ticket the same task name, kind, path, branch and target, defaults resolved. Another owner's lane or a
  part match is refused, naming each field that differs. So is an into that is neither a ref nor a valid branch name (bad_target), before any
  claim. A worktree root that cannot hold a tree is reported (root_blocked), never replaced by another folder. Python callers opt in with steer=True.

  Claim rule (8.1): a T-<digits> id is local when --root exists: open refuses `ticket <id> not claimed: set
  claimed_by: first` or `no ticket <id>`. Any other id prints `claim <id> in its tracker (assignee) before work; not
  checked here`. With --claim [--by AGENT] (T-0800) the CLI open first runs tickets.py claim on each unclaimed local
  id in the main checkout and commits what it changed as `claim <ids>` (printed `claim: committed <sha> claim <ids>`;
  an id already claimed prints `claim: <id> already claimed`; a main tracking an upstream gets no commit, as T-0609,
  unless a `lane_landing: local` config line says the repo lands locally, T-0804); a
  failed claim stops before any lane is made. After a close by row 9 or pr merged, close prints `ticket still open: <id>` for each local
  ticket of the record whose status is neither done nor dropped, read in the tree owning ticket-close (wtroot.owner_tree:
  the integration tree holding the lane's into branch, else main; main for a ticket that tree lacks, T-0769).

  Ticket branch (T-0530): the CLI open writes `branch: <lane branch>` after each local ticket's `claimed_by:` (through
  tickets.record_branch, which regenerates the roadmap and router) and prints `ticket <id>: branch: <b>`; with it goes
  `worktree: <tree relative to the main checkout>` (T-0550, printed as `ticket <id>: worktree: <path>`; none for a
  tree outside the checkout); the Python open_lane does so only with record_branch=True. The same open then commits the
  paths those writes changed in main as `<ids>: record lane <leaf>` (T-0599, printed as `committed: <sha> <message>`),
  so main is clean and a fast-forward settle is not blocked. With no --root, an --into branch checked out in an
  integration tree (not the main checkout) takes both writes and the commit in that tree instead, printed as `recorded
  in <tree>`, and main does not move (T-0680); it writes and commits there under the merge.lock fanout.py land holds
  (<tree parent>/merge.lock beside a fanout integration tree, else the default lanes dir's, T-0725); a ticket missing from that tree's root falls back to main, printed as
  `recorded in the main checkout: <ids> not in <tree>/<root>`. An explicit --root records in the main checkout.
  A path already dirty before the open (staged or not) is never committed, compared by path: a ticket handoff left out this way prints `not committed: <path> (dirty before
  open); commit it yourself`. When main tracks an upstream (T-0609: the repo lands through it, as by PR) and no
  `lane_landing: local` line says it lands locally (T-0804), open writes and commits neither line, printing `not recorded: <main> tracks <upstream>, ...`, so main never gains a commit its
  landing path does not push; the claim is the refs/sdlc/claims ref (T-0588). Every close removes a record
  ticket's `branch:` line whose value is the lane branch, and its `worktree:` line with it, in main and in the integration
  tree holding the lane's into branch, where it commits `<ids>: clear lane record <leaf>` (T-0695, printed as `committed in
  <tree>: <sha> <message>`). A ticket that tree cleared stays byte-identical in main, which merging into brings the clear
  to; a clear in main for any other into than main is committed there the same way (T-0713), so a land leaves main clean.
  list rows carry ticket (the local ticket whose `branch:` is the row's branch, else the record's first local ticket,
  else null) and verdict (its newest verifier result: pass, fail, inherited, invalid, or null), so a
  manual worktree with verified, unmerged work shows its ticket.

Landed test. Every ref is named in full (refs/heads/<b>, refs/remotes/<r>/<b>), so a local pr/1 beside
refs/remotes/pr/1 is never ambiguous.
  1. into must resolve to a commit, else `cannot decide`. A remote-tracking into is fetched first; a failed fetch
     with a ref that still resolves goes on against the stale ref and says so.
  2. ancestor: git merge-base --is-ancestor refs/heads/<b> <into> exit 0.
  3. pr merged: a merged pull request from <b> whose head sha is the tip, whose base is into (T-1254) and whose base
     repository is the one into lives in by its remote URL (T-1281, target_repos), by the REST read
     gh api repos/{owner}/{repo}/pulls?state=closed&head={owner}:<b> (merged_at set, head.sha; read only; never
     `gh pr`, which a cloud thread's proxy refuses, T-0998; skipped when gh or a remote is absent).
  3a. patch (tickets.py inventory only, landed(patch=True)): git cherry <into> <b> <merge base> prints no `+`
     line, so every branch commit has a patch-equivalent in into (patch_landed, shared with orphans).
  4. content: m = git merge-base <into> refs/heads/<b>; git diff --no-renames --name-only m refs/heads/<b>; either
     command failing is `cannot decide`, never an empty list. Landed when every listed path has the same blob at
     the branch and at into, absent on both counting as equal. It is a diagnosis, never proof (T-1281): it misses a file mode
     and a later empty commit, so close and sweep keep the lane and say why no pull request proves it (pr_gap).
  5. else not landed, naming the first path that differs.

Truth table for close and sweep; the first matching row wins.

  row        state                                                          outcome                                                    exit
  host-owned sweep only, before row 1: host_of names the tree                   kept <path>: host-owned (<host>)                           0
  1          not a plugin lane                                              not a plugin lane: <path>                                  2
  2          neither tree nor branch exists                                 no lane <name>                                             1
  3          the branch is checked out in another worktree                  branch <b> checked out at <path>                           1
  4          an integration tree with an open lane whose into is its branch lanes still open into <b>: <names>                         1
             (T-0743: a clean host-owned tree whose branch is an ancestor of <b> is not open; the close then prints
             `host-owned <path> landed in <b>; remove it yourself: git worktree remove <path>` and leaves the tree;
             T-0871: when the harness has locked that tree (it holds the lock until its agent ends), the line reads
             `host-owned <path> landed in <b>; locked by the harness (<reason>), which releases it when its agent ends;
             once that agent has ended: git worktree unlock <path> && git worktree remove <path>`, and no command removes it;
             T-0762: nor is a host record whose tree is gone and whose branch is an ancestor of <b>)
  5          into does not resolve, or a git read fails                     cannot decide: <reason>                                    1
  6          tracked changes, or untracked files outside .sdlc/, the        uncommitted changes in <lane>: <first path>                1
             work_root: dir when set, and .lane.json, and no --discard
  locked     the tree is locked (git worktree list --porcelain), except a   locked: <reason>                                           1
             plain close of a lock equal to the record's lock (open's own)
  7          sweep only: no commit since base_sha                           kept <lane>: no commits                                    0
  8          sweep only: a host lane queued in .sdlc/runtime/prune.json     kept <lane>: agent not pruned                              0
             less than 6 hours ago
  recent     sweep only: the tip is younger than lane_min_age_hours         kept <lane>: recent                                        0
  in use     sweep only: a ps line other than this script's names the path  kept <lane>: in use by pid <p>                             0
  9          landed by ancestry                                             closed <lane> (ancestor)                                   0
  pr merged  landed by a merged pull request whose head sha is the tip      closed <lane> (pr merged)                                  0
  10         equal content only, no --discard (T-1281)                      kept <lane>: <why no pull request proves it>; ...           1
  11         not landed, no --discard                                       not landed in <into>: first <path>; merge it or --discard  1
  12         close --discard on row 6, 7, 10 or 11                              closed <lane> (discarded <sha>)                            0

  merging    sweep --apply only: a lane whose parent dir holds merge.lock   kept <lane>: merging (merge.lock held)              0
             while another process holds that flock (a land is merging)
  user files, in use (T-1262, tree_block): close and finish stop at these two sweep rows as well, exit 1, before an archive
             ref, a carried record or a removal: `kept <lane>: <file, pid or marker>; lanes.py close <path> --force removes
             it anyway`. finish checks before its commit step too, so nothing is merged. --force passes both; --discard does
             not. Not counted: untracked files (row 6 judges them), the command lines of this command's own parents, and
             an ignored file unchanged since open, lane_setup: or a fanout gate wrote it (tool_files, <git dir>/sdlc-tool-files.json)
  moved      (T-1278, identity_block) sweep, close and finish, after row 5's branch test: the checkout is not the one its
             record describes. Its registration, folder, repository, record (unchanged since it was read, its path: this
             tree), symbolic HEAD (the lane branch, never detached) and tip must all match, or `kept <lane>: <reason>`,
             exit 0 in sweep and 1 in close. --force and --discard do not pass it: they archive the branch, not that HEAD.
             finish asks before its commit step. A tree that is gone is judged by the HEAD its registration still holds.
  The rest is sweep only, on a landed lane, and each prints `kept <lane>: <reason>`, exit 0 (T-1254, retire_block):
  unproven   (T-1281, proof_gap) sweep and close: the evidence of row 9 or pr merged is resolved again before the tree goes and
             before the branch goes; a target that no longer holds the tip, or that moved under a pull request, keeps what is left
  user files  an ignored file no commit, cache rule or copy in the primary checkout holds
  active     a ticket of the record is not done or dropped, or the lane holds a path claim, of any age (T-1278, path_claims; not a ticket's lane with write_areas: on; a
             named close or finish releases the claims once the lane is gone, a sweep never does)
  open pr    a pull request from the branch is open, or GitHub cannot say
  in use     also a process whose working directory is in the tree, a live .owner.json, a *.running marker
  primary    the primary checkout; manual: a tree with no lane record, or a runner tmp tree: listed, never touched
  Rows 1 to 5 and locked refuse even with --discard. In sweep a refusing row prints `kept <lane>: <outcome>` and the
  sweep goes on; its exit is 0 unless a close step failed. Sweep keeps any branch in lane_keep:, acts only on plugin
  lanes, deletes no branch that has no lane, and never touches the main worktree or the current checkout. A bare
  sweep is a dry run that prints `would close <lane> (<how>)`; --apply closes. It then runs the wtroot.py crash sweep
  over <worktree root>/tmp (and the legacy tmp dirs) and this repo's own scratch dir with lane_min_age_hours as the limit: `would remove
  <path>` or `removed <path>` for a dead owner past the limit, `unmarked: <path>` for a folder with no owner marker
  (never deleted; one line, `unmarked: <n> folders, first <path>` for several, T-0764), `kept <path>: <why>` for a folder that
  holds a foreign, locked, used or unsaved checkout (T-1278); a live or recent owner is kept silently, and another repo's
  scratch dir is never read.

Sweep (T-1254) removes the tree and keeps the branch: it checks every row again at --apply and once more right before
`git worktree remove`, which runs without --force, so a file written in between makes git refuse and the lane stays (exit
1). --delete-branches deletes the local branch after its tree went, behind the archive ref of step 2, only at the checked
tip while its merge is still proven, not in lane_keep:, not main, lane_into:, a release/ branch or another lane's target, and checked out nowhere. No
remote ref is deleted and nothing prunes globally. Naming a lane to close or finish is the explicit request to retire
its branch too, by the steps below.

Close steps (rows 9, pr merged, 12), in order, so a failure leaves a lane a rerun closes:
  1. Copy the tree's untracked and ignored .sdlc/ files (and the work_root: dir's untracked files when set), and the ignored
     .sdlc/runtime/tasks/ records (minus *.log, *.running, *.run.lock), to <git common dir>/sdlc-lane-archive/<lane>/; a
     failed write stops the close here. Then, under the lanes.lock flock a path claim takes too, held until the tree is gone,
     check the tree once more (rows moved, unproven, user files, in use and 6; for sweep every row).
  2. Write an annotated tag object (git mktag, never a ref under refs/tags) whose message holds the branch
     description `<ticket> <title>`, the reason (ancestor, pr merged, discarded), into, the tip
     sha and the UTC time; point refs/archive/<UTC date>/<branch> at it with update-ref and a zero old value. If that
     fails, retry once with the leaf <branch>.<sha7>; a second failure stops the close with the branch intact.
  3. Unless discarded, carry each local ticket's records dir into the main checkout's runtime records dir, keeping a
     file there at least as new (T-0566), and print `records: <path>`: after the check of step 1, and undone when a later step keeps the lane, so a
     kept lane leaves nothing there (T-1262, T-1283).
  4. Take the tree's own HEAD.lock, so git moves its HEAD no more, and compare the checkout and the target a last time (rows moved, unproven; a stop
     here drops the archive ref and the carried records again, T-1278, T-1283). Then git worktree unlock <path> when the lane holds its own lock, and git
     worktree remove --force <path>; a missing tree skips this step.
  5. git update-ref -d refs/heads/<b> <sha>: by full name, and only while the branch is at the sha the test read and row
     unproven does not hold.
  6. Remove a host record; print `port <n> still listening (pid <p>)` when a listener holds
     the lane's port.
  Restore with `lanes.py archive restore <date>/<branch>` (git branch <branch> <ref>; refuses an existing branch).
  archive list reads tag and plain commit targets alike.
  orphans (T-0580) lists each commit that holds work no local branch has: every ref outside refs/heads/ and
  refs/remotes/ that peels to a commit (refs/archive/*, refs/stash, ...) and every dangling commit from
  `git fsck --no-reflogs --connectivity-only` (never --lost-found). A candidate is listed when one of its commits
  is on no local branch (the default branch included) and git cherry finds no patch-equivalent commit there; one
  line each: `<sha> <ref|dangling> <subject> (<n> files)`, n the files the tip commit changes against its first parent. It changes
  nothing, deletes nothing, restores nothing, and exits 0.

Finish (T-0594): `finish <lane>` runs, from the main checkout, the whole end of a lane whose record names one local
ticket and whose into is the main checkout's branch, composing the existing commands. It prints one `<step>: ...` line
per step and stops at the first failure with `<step>: stopped: <why>; fix it, then rerun lanes.py finish <lane>: done
steps are skipped` (exit 1). Each step skips itself when its effect is already there, so a rerun goes on from the stop.
  0. claims   (T-0875) a path the lane changed that meets another open lane's own claim stops with its `owned by`
              lines before anything is recorded, committed or merged; append matches print and go on. Skipped when
              the tree is clean and the branch is in into. finish --no-ticket runs it first too.
              With write_areas: on (T-1288) a changed file that no claim of the lane covers stops too, one `not claimed: <path>` line
              each and the lanes.py claim command for them (Write areas). Then `gate: stopped: ...` without a land_gate: line.
  1. record   dispatch.py record each *.dispatch.json in the ticket's records dir in the lane tree (and in its step-<n>/
              dirs, T-1002): a verifier whose attempt is still running (--verifier-transcript prices it), and the solo (--transcript prices its row
              once; it is idempotent); `nothing pending` when neither is due. --verifier-agent-id ID (--solo-agent-id
              for the solo, T-0800) finds subagents/agent-<ID>.jsonl under the Claude projects folder as dispatch.py
              record --agent-id does (a --transcript or --verifier-transcript names it instead), passes --agent-id,
              --tool-uses and --duration-ms read from it (cost_estimate.transcript_activity; tokens and the result come
              from the transcript inside record); for the verifier then dispatch.py prune --done <dispatch name>, printed
              `; pruned <name>` (the solo is queued later, by the land); no transcript found stops.
  2. verdict  the newest verifier result there must say pass; with live step-<n>/ dirs (a chain ticket, T-1002) each
              step's newest verifier result must say pass instead, or the step be covered by a ## Skipped verifier entry, as close
              reads it (tickets.gated_verifiers, T-1004);
              anything else (fail, none, or invalid: a pass its own Criteria contradict, T-1228) stops before any commit or merge: finish never closes without a pass verdict.
              With write_areas: on the pass counts only for the commit it judged (T-1287, moved_since): `verdict: stopped: pass (<file>)
              judged <sha12>, and <lane> changed since: <files>; ...` when the lane's content, uncommitted work and a merge of
              main included, differs from the review_sha in the dispatch record of the newest pass (of a chain ticket: the
              newest over its steps), or that record has none. The ticket folder's handoff.md, skips.md and in-place run records do not count.
              Then a loosened check stops it (T-1297, loosened_stop): `loosened: <line>` per line under ## Loosened checks of a passing
              result and per sign of loosened.py between the merge base and the lane, uncommitted work included. --approved "<who: why>"
              lands them, kept in the skips.md of the records dir and by close in the ## Outcome. A passing result without that section stops too,
              --approved or not. Not in finish --no-ticket, which has no verdict and no Outcome.
  3. commit   a dirty lane tree is committed as `<id>: <title>` (logs and lock files left out); else `commit: clean`.
              First, a new or changed host-loaded root path (.mcp.json, .claude/**, .agents/**, .codex/**, AGENTS.md,
              CLAUDE.md) in the lane, committed or not, that no scope line of the ticket's handoff (Do, Scope, Files) names (the path or a folder
              of it below the top one) stops it: `scope: stopped: host-loaded root files ...` naming each (T-0938).
              The marker guard (below) covers a ticketed lane too (T-1186): a conflict marker in the staged change stops
              here, `commit: stopped: conflict marker in <path> (staged): <line>; nothing committed`.
  gate files  (T-1298, main_checks) only with gate_files: when the lane changes, deletes or renames a file it matches, land_gate: first runs on
              the merged code with each such file as into has it; a file only the lane has stays. It runs in a detached tree of its own,
              <lanes root>/finish-checks/<lane>/tree, removed after green and red, and by the next finish when this one was killed. Red stops
              before anything merges: `gate files: stopped: main's own checks refused the change to <files>; ...`, its log beside that
              tree. It reads and writes no receipt, and step 4 runs the normal gate after a green one all the same. --approved "<who: why>" lands
              a refused lane on the normal gate alone, kept as in step 2; when the approval already covers loosened checks, only a refusal an
              earlier finish printed for the same lane content. A rerun skips this once finish/<lane> holds the lane and into.
              finish --no-ticket runs it too, on its scratch merge, with no --approved.
  4. land     fanout.py land <branch> --ticket <id> --integration finish/<lane> --lanes-dir <lanes root>/finish/<lane>
              --base <into> --rewrite-refs (--lane solo for a solo lane, --gate <land_gate:> when .sdlc/config sets it,
              default none): the merge with its conflict rules, the record carry, the gate and the ticket close stay
              fanout's. Skipped when the branch is already in into or in finish/<lane>. Before the merge the marker
              guard reads <into>..<branch> (T-1186): a conflict marker any commit added stops it, `land: stopped:
              conflict marker in <path> at <sha7> <subject>: <line>; nothing merged`. With write_areas: on (T-1288) a red gate, here
              or in settle, says so with its log and that into did not move, and a finish/<lane> without the lane's present tip (the
              lane was fixed after a stop) is retired behind an archive ref first, so the merge starts again from into.
  5. settle   fanout.py settle finish/<lane> (--forward --gate <land_gate:> with a gate): into fast-forwards and the
              integration tree closes; the per-lane lanes dir goes. The gate of step 4 is not run again (T-1303) when it was green and
              only plain files in the ticket's folder and under lane_generated: changed since its merge, and the notes file by the section close adds for it: `settle: gate not run again:
              ... (receipt <path>, log <path>)`. Any other change, a merge of into, a new land_gate:, a run that was red, printed nothing,
              was stopped or passed only with a flaky test, and gate_receipts: off run it again. Skipped when finish/<lane> does not exist. With no
              gate and into moved past finish/<lane> (a rerun after a stop), finish first merges into into it in its
              tree, the generated files resolved as a land does (fanout.merge_generated), and commits (T-0595).
  6. close    when the ticket in main is not done or dropped (a merge made by hand, a land stopped after its merge):
              carry the lane's records into main (carry_records), tickets.py close <slug> --rewrite-refs (the verdict
              gate), and commit what it changed as `close <id>`.
  7. lane     close_lane (landed by ancestry), then commit what that close wrote in main as `<id>: lane <lane> closed`,
              a tracked path in an ignored directory included; a failed commit stops (T-0595).
  8. backup   only with --backup REMOTE/REF: git push REMOTE refs/heads/<into>:REF (refs/heads/ added to a bare REF)
              in a detached background process (T-0800), printed `backup: pushing <into> to <remote> <ref> in the
              background; log <git common dir>/sdlc-backup.log`; finish does not wait, and the log ends `exit <code>`.
              A later finish whose log ends `exit <code>` nonzero prints `backup: previous push failed (exit N), see
              <log>` after its steps and exits 1 at least (T-0802).
              Without it nothing is pushed.
  A lane already gone with a landed archive ref prints `finish: <lane> is already finished (archive <ref>)` and exits 0,
  after the backup step when --backup is given.
  --no-ticket (T-0821, T-0872 for #92): a lane whose record lists no local ticket (a live or integration lane) lands into
  the record's into, which may be any local branch (a live lane opened --into <b>), with no record, verdict or close:
  verdict (a hash_bound: path needs --verifier-agent-id with a pass), commit (`lane <lane>`), land, settle, lane, backup.
    stray root (T-0942)  a ticketless lane has no handoff to name a host-loaded root path (HOST_ROOT), so a new or changed one
                  stops before the commit step (`scope: stopped: host-loaded root files ...; nothing committed or merged`)
                  unless --allow-root is given.
    marker guard  (ticketed lanes too, T-1186: steps 3 and 4 above) a line `<<<<<<< ` or `>>>>>>> ` (MARKER_RE, agents/planner.md's pattern: `^\\+\\+?(<<<<<<<|>>>>>>>)( |$)`
                  over a diff; a bare ======= alone is a setext heading, not a marker) added by the staged change stops
                  the commit step (`commit: stopped: conflict marker in <path> (staged): <line>; nothing committed`), and
                  one added by any commit in <into>..<branch> (git log --cc, so a merge resolved with markers counts)
                  stops before the merge (`land: stopped: conflict marker in <path> at <sha7> <subject>: <line>; nothing
                  merged`). Trailing whitespace is not checked (no git diff --check).
    land          git merge --no-ff in a detached scratch tree <lanes root>/finish/<lane> at into. A conflict stops with
                  nothing merged, unless lane_regenerate: is set and every conflicted path matches a lane_generated: glob:
                  then each takes into's side (removed when into lacks it), lane_regenerate runs through the shell (sh, as
                  lane_setup) in the scratch tree, every path the globs match is staged, the marker guard reruns over
                  the staged merge, and the merge commits, printed `land: regenerated <paths> (<cmd>)`. Any other
                  conflicted path stops: `conflict in <path> (not a lane_generated: path); nothing merged`. Then the
                  land_gate: runs there (through gate_lock.py unless SDLC_GATE_SLOTS=0).
    settle        into fast-forwards to the gated merge: merge --ff-only in the worktree that has into checked out (the
                  main checkout for main), else update-ref from its old sha; into only ever moves by fast-forward.
    after-land    each lane_after_land: command, in order, through the shell (sh) in that worktree, only on the run that
                  fast-forwarded into; `after-land: ok (<cmd>)` each, or `after-land: failed rc=<n> (<cmd>)` and the rest
                  skipped. A failure keeps the landing, the lane still closes, and finish exits 1 (`finish: <lane>
                  landed and closed, but lane_after_land failed; ...`): rerun the command by hand. No worktree holding
                  into prints `after-land: skipped (no worktree has <into> checked out)`.
  On Codex these commands write .git and trees outside the checkout: run finish with full access (plugins/sdlc AGENTS.md
  Lanes).

Ready (T-0590): `ready [<lane>] [--ticket ID]`, run by the worker when its ticket is done, on any host. The ticket is
--ticket, else the record's first local ticket; a live lane with neither (T-0870) uses its leaf as the <id>, skips the
criteria test, and names ticket none in the message. It refuses (exit 1, nothing written) when the ticket's handoff (the lane
tree's copy, else the main checkout's) lists no item under ## Acceptance criteria, or when the lane's state has the tree
of base_sha (else the merge base with into): `no changes in <lane> since <sha>`, or (T-0875) when a path the lane
changed meets another open lane's own claim: its `owned by` lines, then `ready: stopped: ... nothing pinned`. The state is HEAD plus every tracked and
untracked file git does not ignore (minus *.log, .run.lock, *.running), written through a copy of the index with
add -A and write-tree, never git stash. A state equal to HEAD pins HEAD; otherwise git commit-tree writes a snapshot
commit on HEAD (subject `sdlc ready snapshot: <id> in <lane>`, a `Lane-Base: <base sha>` trailer, printed as
`snapshot: ...`), and nothing in the tree or its index changes. Then:
  1. git update-ref refs/sdlc/ready/<id> <sha> (a rerun moves it) and print `ready: <ref> <sha>`.
  2. Clear the lane's own lock (the record's lock, as close does): `unlocked: <reason>`; a foreign lock is kept and
     printed as `still locked: <reason> (not the lock open set)`.
  3. messages.py send --receiver <factory> --sender <lane name as a mailbox name> --kind handoff --topic "ready <id>"
     --follow-up false with the body `<sha> <lane path>` and a line naming ticket, lane and branch. The receiver is the
     .sdlc/config factory: line, else factory. A receiver with no registered mailbox prints a `warning: not
     sent to <receiver>` line naming `lanes.py list --ready` and `messages.py register --name <receiver>` and exits 0
     (the ref is pinned and the lane unlocked, T-0610); that warning prints in full once per session (the session is
     CLAUDE_CODE_SESSION_ID, else the parent pid; marker files under <git common dir>/sdlc/ready-warned/), and later
     readies print `not sent: no <receiver> mailbox (warned once)` (T-0694); any other refused send prints `not sent to <receiver>: <why>;
     tell the factory yourself` and exits 1 with the ref kept.
  --notify-cmd CMD (T-0694): once the ref is pinned, run CMD through the shell in the main checkout with
  SDLC_READY_TICKET, SDLC_READY_SHA and SDLC_READY_PATH set; print `notified: CMD rc=<n>`. A non-zero rc prints a
  warning and the ready still exits 0. With it the missing-mailbox warning is not printed; a registered mailbox still
  gets the message.
list --ready reads refs/sdlc/ready/* and joins each to the lane whose record lists the ticket (a live lane's leaf). A row is stale when the
lane's HEAD differs from the pinned HEAD (a snapshot's parent, else the sha) or its state's tree from the sha's tree,
or when no lane holds the ticket. dispatch.py prepare verifier reads the same ref: `Review sha: <sha>`, and Base sha
from the snapshot's Lane-Base: trailer (pin(), the Python API it shares). Every close deletes
refs/sdlc/ready/<id> for each local ticket of the record, and a live lane's refs/sdlc/ready/<leaf>.

Open also adds /node_modules to <git common dir>/info/exclude (T-0773): .gitignore's node_modules/ does not match a symlink.

Record fields. .lane.json at the tree root, written by open, added to <git common dir>/info/exclude; a host record
<lanes root>/host/<name>.lane.json has the same fields.
  lane      the lane name (the tree leaf)          kind      fanout, integration, live, solo or standalone (host for a host record)
  owner     who opened it: the claim holder, else the --agent, else <host>:<session>                    agent     claude, codex or null
  path      the tree's real path (T-1254; a record without owner or path is an older one: its lock names the owner)
  branch    the lane branch                        base      the --base ref          base_sha  its sha at open
  into      the ref the landed test reads          tickets   the ticket ids          port      a port, or null
  opened    UTC time of open                       run_id    $SDLC_RUN_ID, or null   setup     ok, failed rc=<n> (<cmd>), or null
  lock      the reason open locked the tree with, or null
  task      the name a ticketless lane was asked for, or null (T-1282)
  open also writes branch.<b>.description as `<ticket> <title>` (cut to 120 characters).
  open moves an untracked skips.md of each local ticket's folder in the main checkout (what `steps.py lane` writes before a lane
  exists) into the same folder of the new lane, merging its lines into the lane's own skips.md without duplicates; a tracked one stays (T-1015).
  Lock (T-0589): the CLI open of a fanout, solo or live lane (the Python open_lane only with lock=True) runs git worktree lock
  --reason "<holder> <tickets>" and prints `locked: <reason>`; the holder is refs/sdlc/claims/<id> (T-0588), else the
  ticket's claimed_by:, its date dropped, else <host>:<session> from the environment (a live lane's whole reason). A locked lane is running: list
  shows `running (<reason>)` where it would show open or closable (`stale, locked` stays), and sweep keeps it. ready
  (T-0590) or a plain close of a landed lane clears that lock; close --discard refuses until `git worktree unlock`.

Write areas (T-1286; docs/planning/sdlc/write-areas.md), off without `write_areas: on`. open (the CLI and solo_run.py; fanout.py
run keeps its own scope check and claims nothing) reads each ticket's handoff, or its issue when only that has it, and under
lanes.lock, in the step that makes the lane, claims the paths of its `Files:` lines as own and of its `Shared:` lines as append.
  A path that a shared_paths: glob covers is append in both, and in lanes.py claim. A path with no * or ? is a file or a folder
  with all below it; a path need not exist. Two globs meet when one path could fit both (globs_meet).
  Listed is every `backticked` word on the line and the lines nested under it, or without backticks each word that looks like a path.
  Refused, exit 1, all reasons at once, nothing made, --claim's ticket claim included: a path another open lane claims (`claim
  refused: <path> meets <glob>, claimed <mode> by <lane>`; append meets append with a warning), a path outside the repository,
  a ticket with no `Files:` path while another writer lane is open, any writer lane beside one that may write anything, and one more
  writer lane than max_writers:. probe and --dry-run give the same answer. An unreadable claims.json stops open and claim.
  A writer lane is every open plugin lane but an integration lane: ticket, live, standalone and host lanes, claims or not.
  One may write anything when it claims `**` (what open claims for a ticket with no `Files:` path) or has a ticket and no claim (a
  lane opened before the setting, or by fanout.py run). A ticketless lane claims nothing at open; it claims by lanes.py claim.
  An entry that covers a top-level folder or a whole plugin prints `warn: ... covers all of <folder>`. A lane gives part back by
  claiming the files it changes and then releasing the entry: its own claims never refuse it, so nothing is unclaimed between.
  sweep does not count the claims of a ticket's lane as a sign of work: the ticket's status says that.
  A verdict counts for one commit (T-1287): dispatch.py prepare verifier pins the ticket's lane as it stands in its ready ref
  (pin_review: ready's snapshot, with no message, unlock or criteria test; a ref that holds that state stays), and finish lands only that content (Finish, 2. verdict).
  finish stops on a loosened check until a person approved it (Finish, 2. verdict; T-1297).
  finish lands only what the lane claimed, own or append (T-1288, unclaimed): both names of a renamed file and a deleted one count. No
  claim is needed for the ticket's handoff.md, skips.md and run records, a lane_generated: file, an integration lane, or a lane with no
  claim whose ticket lists no file. It also needs a land_gate:, which runs on the merge that would become into. What a lane changed
  (lane_paths, for every command, setting on or off) leaves out a file that only came with main: it is compared with the newest main taken in.

Config (.sdlc/config of the main worktree; blank and # lines ignored):
  lanes_root: <path>        default wtroot.py root: the sibling <main checkout parent>/<name>.wt (T-1254; lanes under the
                            legacy <name>.worktrees, .claude/worktrees and .worktrees stay registered), or a bare clone's <bare parent>/lanes
                            or a worktree_root: line (T-0561); a set path is relative to the main worktree's toplevel
  lane_into: <ref>          default none (main)
  lane_setup: <cmd>         run in a new tree; repeat the line for several commands, run in order, the first failure stops the rest;
                            open prints and records setup: ok or setup: failed rc=<n> (<cmd>) and keeps the lane (T-0692);
                            with package.json and no lane_setup: line, open prints a note instead (T-0773)
  lane_ports: <lo>-<hi>     off when absent; open picks the lowest free port under a flock on <lanes root>/lanes.lock
  lane_stale_days: <n>      default 10        lane_min_age_hours: <n>  default 2
  lane_disposable: <glob>...  ignored files sweep, close and finish may drop beside the built-in caches (DISPOSABLE: node_modules, __pycache__, ...)
  standalone_prefix: <p>    the branch prefix of standalone lanes, in place of claude/ and codex/
  write_areas: on           a lane claims its ticket's files when it opens (Write areas), and a verdict counts only for the
                            commit it judged (T-1287); finish lands only claimed files and needs a land_gate: line (T-1288),
                            and a loosened check only with --approved (T-1297);
                            default off (T-1286)
  max_writers: <n>          with write_areas: on, the writer lanes open at once; default 4, also for a value that is no positive number
  shared_paths: <glob>...   with write_areas: on, the paths every ticket only adds to; repeat or list several; default none
  lane_keep: <branch>...    sweep keeps these  lane_names:, lane_sweep:  read and returned only (fanout owns them)
  plugin_min: <X.Y.Z>       open refuses (exit 2) when the running plugin ($SDLC_BACKEND's manifest) is older (T-0593)
  land_gate: <cmd>          the gate finish passes to fanout.py land and settle; default none. With write_areas: on it is required,
                            and `none` lands without testing the merged code (T-1288)
  gate_files: <glob>...     the files land_gate: runs through (git :(top,glob) pathspecs, a folder with all below it; repeat or list several):
                            a lane that changes one is also judged with main's version (Finish, gate files; T-1298); default none
  gate_receipts: off        the land gate always runs; default on: a green receipt of the same command on the merged tree
                            stands in for it (gate_receipt.py, T-1269)
  factory: <name>         the mailbox receiver ready sends to; default factory (T-0590)
  lane_landing: local       finish lands into main locally although main tracks an upstream, so open commits the claim
                            and the record in main; default: a PR repo when main tracks an upstream (T-0609, T-0804)
  lane_generated: <glob>... finish --no-ticket's generated paths (git :(top,glob) pathspecs; repeat or list several), which need no claim
                            and, changed by the close, no second gate run (T-1303); default none (T-0872)
  lane_regenerate: <cmd>    run in the scratch tree when a --no-ticket merge conflicts only in lane_generated: paths,
                            after into's side is taken; default none, and then every conflict stops (T-0872)
  lane_after_land: <cmd>    run after finish --no-ticket fast-forwards into, in the worktree holding into (the main
                            checkout for main); repeat the line for several, run in order, the first failure stops the
                            rest and makes finish exit 1 with the landing kept (T-0872)
"""
import argparse, contextlib, datetime, fcntl, fnmatch, json, os, pathlib, re, shlex, shutil, socket, subprocess, sys, tempfile, time, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tickets  # same scripts/ dir: the only front matter parser
TICKETS = tickets  # open_lane's tickets= parameter shadows the module name
import order  # same scripts/ dir: newest-result ordering
import results  # same scripts/ dir: the verifier verdict
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
import plugin_min  # same scripts/ dir: the repo's minimum plugin version (T-0593)
import roots  # same scripts/ dir: the work-root record prefixes (T-0626)
import shards  # same scripts/ dir: the selftest cases as check.sh shard jobs (T-0860)
import gate_receipt  # same scripts/ dir: a green run that covers the merged tree (T-1269)
import loosened  # same scripts/ dir: the signs of a loosened check (T-1297)

Path = pathlib.Path
RECORD = '.lane.json'
LOCAL_SETTINGS = '.claude/settings.local.json'
NODE_MODULES = '/node_modules'  # T-0773, #81: .gitignore's `node_modules/` does not match a symlink; the lane exclude does
FIELDS = ('lane', 'kind', 'branch', 'base', 'base_sha', 'into', 'tickets', 'port', 'opened', 'run_id', 'setup', 'lock',
          'owner', 'agent', 'path',  # T-1254: who opened it, on which host, and its canonical path
          'task')  # T-1282: the name a ticketless lane was asked for, which --path and --branch do not change
KINDS = ('fanout', 'integration', 'live', 'solo', 'standalone')
AGENTS = ('claude', 'codex')  # T-1254: the hosts a standalone branch prefix and an owner name
LOCAL_ID = re.compile(r'T-\d+')
PRUNE_REL = Path('.sdlc') / 'runtime' / 'prune.json'  # dispatch.py PRUNE_REL
PRUNE_TTL = 6 * 3600
NAMESPACES = ('lane/', 'wave/', 'release/') + tuple(a + '/' for a in AGENTS)
CONFIG_KEYS = ('lanes_root', 'lane_into', 'lane_setup', 'lane_ports', 'lane_stale_days', 'lane_min_age_hours',
               'lane_keep', 'lane_names', 'lane_sweep', 'land_gate', 'factory', 'lane_landing', 'lane_generated',
               'lane_regenerate', 'lane_after_land', 'lane_disposable', 'standalone_prefix', 'write_areas', 'max_writers',
               'shared_paths', 'gate_files')
WHOLE = '**'  # T-1286: the own claim of a lane that may write anything
WRITERS = tuple(k for k in KINDS if k != 'integration') + ('host',)  # T-1286: the kinds max_writers: counts
MARKER_RE = re.compile(r'^\+\+?(<<<<<<<|>>>>>>>)( |$)')  # T-0872: agents/planner.md's conflict-marker pattern over a diff
READY_REFS = 'refs/sdlc/ready/'  # T-0590: dispatch.py READY_REFS
SNAPSHOT_SUBJECT = 'sdlc ready snapshot:'
SNAPSHOT_SKIP = (':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock', ':(exclude,glob)**/*.running')
CLAIMS = 'claims.json'  # T-0874: <lanes root>/claims.json, the path claims every worktree shares
DISPOSABLE = ('node_modules', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.DS_Store')  # T-1254: rebuilt, never user data
TOOL_FILES = 'sdlc-tool-files.json'  # T-1262: in a tree's own git dir, the ignored files its tooling wrote
EMPTY_BLOB = 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'  # meets(): an index entry needs a sha, never its object


class LaneError(Exception):
    pass


# ---- git and small helpers --------------------------------------------------------------------------------

def git(cwd, *args, inp=None):
    return subprocess.run(['git', *args], cwd=str(cwd), capture_output=True, text=True, input=inp)


def out(cwd, *args):
    r = git(cwd, *args)
    return r.stdout.strip() if r.returncode == 0 else None


def run(cmd, cwd, timeout=30):
    try:
        return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


def err(r):
    lines = (r.stderr or r.stdout or '').strip().splitlines()
    return lines[-1] if lines else f'exit {r.returncode}'


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def samepath(a, b):
    return os.path.realpath(str(a)) == os.path.realpath(str(b))


def plain_under(child, parent):
    child, parent = os.path.normpath(str(child)), os.path.normpath(str(parent))
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def under(child, parent):
    """True when child is parent or lies inside it, compared by real path (C1 as amended in 17.7)."""
    child, parent = os.path.realpath(str(child)), os.path.realpath(str(parent))  # REALPATH
    return child == parent or child.startswith(parent.rstrip(os.sep) + os.sep)


def slug(s):
    return re.sub(r'[^a-z0-9-]+', '-', s.lower())[:40]


def result(rc, message, lane=None, path=None, branch=None, **extra):
    d = dict(rc=rc, message=message, lane=lane, path=None if path is None else str(path), branch=branch)
    d.update(extra)
    return d


def read_json(p):
    try:
        d = json.loads(Path(p).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) else None


@contextlib.contextmanager
def flock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


# ---- config and repository context ------------------------------------------------------------------------

def config(toplevel):
    """The lane keys of <toplevel>/.sdlc/config with their defaults (see the docstring)."""
    top = Path(toplevel)
    vals, keep, setups, gen, after, disp, shared, own = {}, [], [], [], [], [], [], []
    path = top / '.sdlc' / 'config'
    lines = path.read_text(encoding='utf-8').splitlines() if path.is_file() else []
    for line in lines:
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        m = re.match(r'\s*(%s)\s*:\s*(.*?)\s*$' % '|'.join(CONFIG_KEYS), line)
        if not m:
            continue
        k, v = m.groups()
        if k == 'lane_keep':
            keep += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'lane_disposable':  # T-1254: ignored paths a sweep may remove with the tree
            disp += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'shared_paths':  # T-1286: globs on every line, as lane_keep
            shared += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'gate_files':  # T-1298: globs on every line, as shared_paths
            own += [x for x in re.split(r'[\s,]+', v) if x]
        elif k == 'lane_setup':  # T-0692: every line counts, in order
            if v:
                setups.append(v)
        elif k == 'lane_generated':  # T-0872: globs on every line, as lane_keep
            gen += [x for x in re.split(r'[\s,]+', v) if x and x not in gen]
        elif k == 'lane_after_land':  # T-0872: every line counts, in order, as lane_setup
            if v:
                after.append(v)
        else:
            vals[k] = v
    ports = None
    m = re.fullmatch(r'(\d+)\s*-\s*(\d+)', vals.get('lane_ports', ''))
    if m and int(m.group(1)) <= int(m.group(2)):
        ports = (int(m.group(1)), int(m.group(2)))

    def num(k, d):
        try:
            return float(vals[k])
        except (KeyError, ValueError):
            return d
    # T-0561: no lanes_root line takes wtroot.py root (a worktree_root: line, else the sibling <parent>/<name>.wt
    # of the main checkout, T-1254, else a bare clone's <bare parent>/lanes), never a path under the current lane
    root = os.path.expanduser(vals.get('lanes_root') or str(wtroot.root(top) or wtroot.default_root(top)))
    return dict(lanes_root=Path(os.path.normpath(os.path.join(str(top), root))), lane_into=vals.get('lane_into') or None,
                lane_setup=setups, lane_ports=ports, lane_stale_days=num('lane_stale_days', 10),
                lane_min_age_hours=num('lane_min_age_hours', 2), lane_keep=keep, lane_names=vals.get('lane_names'),
                lane_sweep=vals.get('lane_sweep'), land_gate=vals.get('land_gate') or None, factory=vals.get('factory') or None,
                lane_landing=vals.get('lane_landing') or None, lane_generated=gen,
                lane_regenerate=vals.get('lane_regenerate') or None, lane_after_land=after, lane_disposable=disp,
                standalone_prefix=vals.get('standalone_prefix') or None, write_areas=vals.get('write_areas') == 'on',
                max_writers=int(vals['max_writers']) if re.fullmatch(r'0*[1-9]\d*', vals.get('max_writers', '')) else 4,
                shared_paths=[g for g in map(claim_path, shared) if g], gate_files=own)


def worktrees(cwd):
    r = git(cwd, 'worktree', 'list', '--porcelain')
    if r.returncode:
        raise LaneError(f'not a git repository: {cwd} ({err(r)})')
    res, cur = [], None
    for line in r.stdout.splitlines() + ['']:
        if line.startswith('worktree '):
            cur = dict(path=line[9:], head=None, branch=None, locked=None, bare=False)
        elif cur is None:
            continue
        elif line.startswith('HEAD '):
            cur['head'] = line[5:]
        elif line.startswith('branch '):
            b = line[7:]
            cur['branch'] = b[len('refs/heads/'):] if b.startswith('refs/heads/') else b
        elif line == 'bare':
            cur['bare'] = True
        elif line == 'locked' or line.startswith('locked '):
            cur['locked'] = line[7:]
        elif line == '':
            res.append(cur)
            cur = None
    return res


class Ctx:
    def __init__(self, cwd='.'):
        cwd = os.path.abspath(str(cwd))
        if not os.path.isdir(cwd):
            raise LaneError(f'no such directory: {cwd}')
        self.cwd = cwd
        self.refresh()
        first = self.wts[0]
        self.top = first['path'] if not first['bare'] else (out(cwd, 'rev-parse', '--show-toplevel') or first['path'])
        main = next((w for w in self.wts if not w['bare']), first)
        self.main = main['branch'] or main['head']
        self.cfg = config(self.top)
        self.root = self.cfg['lanes_root']
        cd = out(cwd, 'rev-parse', '--path-format=absolute', '--git-common-dir') or out(cwd, 'rev-parse', '--git-common-dir')
        self.common = Path(os.path.normpath(os.path.join(cwd, cd or '.git')))
        cur = out(cwd, 'rev-parse', '--show-toplevel')
        self.current = os.path.realpath(cur) if cur else None
        self.fetched = {}

    def refresh(self):
        self.wts = worktrees(self.cwd)


def has_ref(top, ref):
    return git(top, 'rev-parse', '--verify', '-q', ref).returncode == 0


def landed_and_gone(top, path, branch, into, commit=None):
    """T-0762 and T-0777: True when the tree at path is gone and branch is a local ref that is an ancestor of the local
    branch into, so the lane landed and holds nothing open (evaluate's HOST-GONE rule; fanout.py's land report).
    T-0784: with the branch ref deleted too (settle prints `git branch -d` for it), a land journal's merge commit that
    is an ancestor of into says the same, as a second round's integration branch cut from main holds it."""
    if pathlib.Path(path).is_dir():
        return False
    if has_ref(top, f'refs/heads/{branch}'):
        return git(top, 'merge-base', '--is-ancestor', f'refs/heads/{branch}', f'refs/heads/{into}').returncode == 0
    return bool(commit) and has_ref(top, f'{commit}^{{commit}}') \
        and git(top, 'merge-base', '--is-ancestor', commit, f'refs/heads/{into}').returncode == 0


# ---- lane discovery and ownership -------------------------------------------------------------------------

def blank(path, exists, branch=None, head=None, locked=None):
    return dict(path=str(path), exists=exists, branch=branch, head=head, locked=locked, owner='', kind='manual',
                lane=os.path.basename(str(path)), into=None, base=None, base_sha=None, tickets=[], port=None,
                record=None, record_path=None, record_branch=None, setup=None, lock=None, holder=None, agent=None, task=None)


def apply_record(ctx, d, rec, host=False):
    d['record'] = rec
    d['kind'] = rec.get('kind') or ('host' if host else 'fanout')
    d['lane'] = rec.get('lane') or d['lane']
    d['record_branch'] = rec.get('branch')
    if rec.get('branch'):
        d['branch'] = rec['branch']
    d['into'] = rec.get('into') or ctx.cfg['lane_into'] or ctx.main
    for k in ('base', 'base_sha', 'port', 'setup', 'lock', 'agent', 'task'):
        d[k] = rec.get(k)
    d['holder'] = rec.get('owner')  # d['owner'] is how the lane is registered; holder is who opened it (T-1254)
    t = rec.get('tickets') or []
    d['tickets'] = [t] if isinstance(t, str) else list(t)


def lane_of(ctx, w):
    p = w['path']
    d = blank(p, os.path.isdir(p), w['branch'], w['head'], w['locked'])
    d['tree_branch'] = w['branch']
    rec = read_json(os.path.join(p, RECORD))
    hp = next((h / (os.path.basename(p) + '.lane.json') for h in host_dirs(ctx) if (h / (os.path.basename(p) + '.lane.json')).is_file()),
              ctx.root / 'host' / (os.path.basename(p) + '.lane.json'))
    hrec = read_json(hp) if hp.is_file() else None
    parent = os.path.dirname(p)
    if rec is not None:
        d.update(owner='record', record_path=os.path.join(p, RECORD))
        apply_record(ctx, d, rec)
    elif hrec is not None:
        d.update(owner='host', record_path=str(hp))
        apply_record(ctx, d, hrec, host=True)
        d['lane'] = hrec.get('lane') or os.path.basename(p)
    elif os.path.isfile(os.path.join(parent, 'merge.lock')) and os.path.isdir(os.path.join(parent, 'logs')):
        d['owner'] = 'legacy'
        base = os.path.basename(p)
        if base == 'integration':
            d['kind'] = 'integration'
            d['into'] = ctx.cfg['lane_into'] or ctx.main
        else:
            d['kind'] = 'rolling scratch' if (base == 'rolling' and not w['branch']) else 'fanout'
            integ = next((x for x in ctx.wts if samepath(x['path'], os.path.join(parent, 'integration'))), None)
            d['into'] = (integ and integ['branch']) or ctx.main
    elif any(plain_under(p, t) for t in tmp_dirs(ctx.top)):
        d['kind'] = 'runner tmp'
    return d


def tmp_dirs(top):
    """The runner tmp dirs: wtroot.py's tmp root (the sibling root's, T-0563, or under a worktree_root: line or a bare
    clone's root, T-0561), then the tmp dir of each legacy root (wtroot.legacy_roots)."""
    return wtroot.tmp_roots(top) or [wtroot.default_root(top) / 'tmp']


def host_dirs(ctx):
    """Where host records live: <lanes root>/host, and the host dir of each legacy root
    (wtroot.legacy_roots; T-0563, T-0550, T-1254)."""
    return [h for h in dict.fromkeys([ctx.root / 'host'] + [r / 'host' for r in wtroot.legacy_roots(ctx.top)]) if h.is_dir()]


def discover(ctx):
    """A lane dict for every worktree except the main one, plus host records whose tree is absent."""
    lanes, seen = [], set()
    for w in ctx.wts:
        if w['bare'] or samepath(w['path'], ctx.top):
            continue
        seen.add(os.path.realpath(w['path']))
        lanes.append(lane_of(ctx, w))
    for hp in sorted(hp for hd in host_dirs(ctx) for hp in hd.glob('*.lane.json')):
        name = hp.name[:-len('.lane.json')]
        tp = Path(ctx.top, *wtroot.CLAUDE, name)  # the host's own worktree dir, not the lanes root
        if os.path.realpath(str(tp)) in seen:
            continue
        seen.add(os.path.realpath(str(tp)))
        rec = read_json(hp)
        if rec is None:
            continue
        d = blank(tp, False)
        d.update(owner='host', record_path=str(hp), tree_branch=None)
        apply_record(ctx, d, rec, host=True)
        d['lane'] = rec.get('lane') or name
        lanes.append(d)
    return lanes


def find(ctx, lanes, target):
    """(lane, None) or (None, refusal result) for a close target, a name or a path."""
    if os.path.exists(target):
        for d in lanes:
            if samepath(d['path'], target):
                return d, None
        return None, result(2, f'not a plugin lane: {os.path.realpath(target)}', path=os.path.realpath(target), row='1')
    hits = [d for d in lanes if target in (d['lane'], os.path.basename(d['path']), d['branch'])]
    hits.sort(key=lambda d: not d['owner'])
    if hits:
        return hits[0], None
    return None, result(1, f'no lane {target}', lane=target, row='2')


# ---- the landed test --------------------------------------------------------------------------------------

def blob(cwd, ref, path):
    return out(cwd, 'rev-parse', '-q', '--verify', f'{ref}:{path}')


def has_remote(cwd):
    return bool(out(cwd, 'remote'))


def gh_pulls(cwd, state, branch):
    """The pull requests of the checkout's GitHub repository whose head is branch on the owner's repository, by
    REST (`gh api`, never GraphQL; T-0998), as a list of REST pull objects; None when gh, a remote or the call
    fails."""
    if not shutil.which('gh') or not has_remote(cwd):
        return None
    path = ('repos/{owner}/{repo}/pulls?state=%s&per_page=100&head={owner}:%s'
            % (state, urllib.parse.quote(branch, safe='/')))
    r = run(['gh', 'api', '-X', 'GET', path], cwd, timeout=30)
    if r is None or r.returncode:
        return None
    try:
        data = json.loads(r.stdout or '[]')
    except ValueError:
        return None
    return data if isinstance(data, list) else None


def pr_target(cwd, into):
    """The branch name a pull request into the ref into would carry as its base (refs/remotes/<r>/<b> is <b>)."""
    into = short_branch(into)
    if into.startswith('refs/remotes/'):
        return into.split('/', 3)[3] if into.count('/') > 2 else into
    remote = into.split('/')[0]
    return into[len(remote) + 1:] if '/' in into and remote in (out(cwd, 'remote') or '').split() else into


def target_repos(cwd, into):
    """The owner/name pairs, lower case, of the repository the ref into lives in, read from the remote URLs: its own remote
    for a remote-tracking ref, the tracked remote for a local branch, else the one repository every remote names; when they name
    several, none, since a merge in a fork proves nothing here (T-1281)."""
    remotes = (out(cwd, 'remote') or '').split()
    b = short_branch(into)
    rem = b.split('/')[2] if b.startswith('refs/remotes/') else out(cwd, 'config', '--get', f'branch.{b}.remote')
    use = [rem] if rem in remotes else remotes  # TARGET-REMOTE
    urls = [out(cwd, 'remote', 'get-url', r) or '' for r in use]
    hits = [re.search(r'(?:^\w[\w+.-]*://[^/]+/|^[^/:]+:)(?:.*/)?([^/]+/[^/]+?)(?:\.git)?/?$', u) for u in urls]
    names = sorted({m.group(1).lower() for m in hits if m})
    return names if rem in remotes or len(names) < 2 else []  # TARGET-ONE


def pr_gap(cwd, branch, tip, into):
    """None when a merged pull request from branch proves tip is in into, else why not (T-1254, T-1281): it must be in the
    repository into lives in, have into as its base and exactly this tip as its head. gh_pulls asks for this branch only."""
    data = gh_pulls(cwd, 'closed', branch)
    if data is None:
        return f'GitHub did not say whether a pull request from {branch} merged' if has_remote(cwd) else 'no remote to ask for a merged pull request'
    pulls = [(x, x.get('base') or {}, x.get('head') or {}) for x in data if isinstance(x, dict) and x.get('merged_at')]
    if not pulls:
        return f'no merged pull request from {branch}'
    name = lambda base: str((base.get('repo') or {}).get('full_name') or 'an unnamed repository')  # noqa: E731
    repos, target = target_repos(cwd, into), pr_target(cwd, into)
    here = [x for x in pulls if name(x[1]).lower() in repos]  # PR-REPO
    if not here:
        return f'its merged pull request is in {name(pulls[0][1])}, not in this repository ({", ".join(repos) or "no one repository is known: set the upstream of the target"})'
    aimed = [x for x in here if x[1].get('ref') == target]  # PR-TARGET
    if not aimed:
        return f'its merged pull request went into {here[0][1].get("ref")}, not {target}'
    if not any(x[2].get('sha') == tip for x in aimed):  # PR-HEAD
        return f'stale merge evidence: no merged pull request into {target} has the tip {tip[:12]}'
    return None


def patch_landed(top, into, ref):
    """The set of ref's commits (since its merge base with into) that git cherry finds no patch-equivalent of in
    into; empty means every commit landed by patch. None when git cherry fails."""
    mb = out(top, 'merge-base', into, ref)
    c = git(top, 'cherry', into, ref, *([mb] if mb else []))
    if c.returncode:
        return None
    return {l[2:].strip() for l in c.stdout.splitlines() if l.startswith('+ ')}


def landed(cwd, ref, into, branch=None, pr=True, patch=False):
    """('ancestor' | 'pr merged' | 'patch' | 'content' | 'not landed' | 'cannot decide', detail) for a full ref
    against into. 'patch' only with patch=True (tickets.py inventory); close and sweep never ask for it. Only PROOF lets a
    lane go (T-1281): 'content' says the files look alike, not that this tip was merged; its detail is why no pull request proves it."""
    if git(cwd, 'rev-parse', '--verify', '-q', into + '^{commit}').returncode:
        return 'cannot decide', f'into {into} does not resolve'
    tip = out(cwd, 'rev-parse', '--verify', '-q', ref + '^{commit}')
    if not tip:
        return 'cannot decide', f'{ref} does not resolve'
    r = git(cwd, 'merge-base', '--is-ancestor', ref, into)
    if r.returncode == 0:
        return 'ancestor', ''
    if r.returncode != 1:
        return 'cannot decide', f'git merge-base --is-ancestor failed: {err(r)}'
    gap = pr_gap(cwd, branch, tip, into) if pr and branch else 'merged pull requests not checked'
    if gap is None:
        return 'pr merged', ''
    if patch and patch_landed(cwd, into, ref) == set():
        return 'patch', ''
    m = git(cwd, 'merge-base', into, ref)
    mb = m.stdout.strip()
    d = git(cwd, 'diff', '--no-renames', '--name-only', '-z', mb, ref)  # NO-RENAMES
    if m.returncode or d.returncode: return 'cannot decide', f'no diff from the merge base of {ref} and {into}: {err(m) if m.returncode else err(d)}'  # DIFF-FAIL
    for p in [x for x in d.stdout.split('\0') if x]:
        a, b = blob(cwd, ref, p), blob(cwd, into, p)
        if a != b: return 'not landed', p  # ABSENT-EQUAL
    return 'content', gap


PROOF = ('ancestor', 'pr merged')  # CONTENT-ONLY


def proof_gap(ctx, sha, b, info, ask=True):
    """Why the evidence evaluate accepted for sha, the tip of b, no longer holds, or None (T-1281): do_close and retire_branch
    ask again right before the tree and the branch go. Ancestry is read anew, so a target that only moved on still holds
    the tip; a pull request counts while the target is the one evaluated. ask=False leaves GitHub out: a merge
    it confirmed seconds ago stays merged, and an outage must not stop a close half way."""
    into, how = info['into'], info['how']
    if how == 'discarded':
        return None
    ref, _ = resolve_into(ctx, into, fetch=False)
    now = out(ctx.top, 'rev-parse', '--verify', '-q', f'{ref}^{{commit}}') if ref else None
    if not now:
        return f'{into} no longer resolves'
    if how == 'ancestor':
        return None if git(ctx.top, 'merge-base', '--is-ancestor', sha, now).returncode == 0 else f'{into} no longer holds {sha[:12]}'
    if now != info['into_sha']:  # TARGET-MOVED
        return f'{into} moved since the check, from {info["into_sha"][:12]} to {now[:12]}; run it again'
    return pr_gap(ctx.top, b, sha, ref) if ask else None


def resolve_into(ctx, into, fetch=True):
    """(full ref or sha, note); the ref is None when into does not resolve. A remote-tracking ref is fetched first."""
    top, note = ctx.top, ''
    remotes = (out(top, 'remote') or '').split()
    if into.startswith('refs/'):
        ref = into
    elif has_ref(top, f'refs/heads/{into}'):
        ref = f'refs/heads/{into}'
    elif into.split('/')[0] in remotes or has_ref(top, f'refs/remotes/{into}'):
        ref = f'refs/remotes/{into}'
    else:
        ref = into
    if fetch and ref.startswith('refs/remotes/') and ref.split('/')[2] in remotes:
        rem = ref.split('/')[2]
        if rem not in ctx.fetched:
            r = git(top, 'fetch', '-q', rem)
            ctx.fetched[rem] = r.returncode == 0
        if not ctx.fetched[rem]:
            note = f'fetch {rem} failed; testing against the stale ref'
    if git(top, 'rev-parse', '--verify', '-q', ref + '^{commit}').returncode:
        return None, note
    return ref, note


def trail_prefixes(path):
    """The repo-relative prefixes of the tree's work records: '.sdlc/', plus '<work_root>/' when its .sdlc/config
    sets one (T-0626). A config roots refuses keeps '.sdlc/' alone."""
    try:
        return roots.record_prefixes(path)
    except roots.Fail:
        return ('.sdlc/',)


def first_dirty(path):
    """(first dirty path or None, error or None): tracked changes, or untracked files outside .lane.json and the
    trail_prefixes (.sdlc/, and the work root when set)."""
    prefixes = trail_prefixes(path)
    r = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all')
    if r.returncode:
        return None, f'git status failed in {path}: {err(r)}'
    parts = r.stdout.split('\0')
    i = 0
    while i < len(parts):
        e = parts[i]
        i += 1
        if len(e) < 4:
            continue
        code, p = e[:2], e[3:]
        if code[0] in 'RC':
            i += 1
        if code == '??' and (p == RECORD or any(p == x.rstrip('/') or p.startswith(x) for x in prefixes)):
            continue
        return p, None
    return None, None


def prune_queued(ctx, name):
    try:
        data = json.loads((Path(ctx.top) / PRUNE_REL).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return False
    for e in data if isinstance(data, list) else []:
        if not isinstance(e, dict) or e.get('name') != name:
            continue
        try:
            at = datetime.datetime.fromisoformat(str(e.get('recorded_at', '')).replace('Z', '+00:00'))
        except ValueError:
            continue
        if at.tzinfo is None:
            at = at.replace(tzinfo=datetime.timezone.utc)
        if (utcnow() - at).total_seconds() < PRUNE_TTL:
            return True
    return False


def ancestors():
    """The pids above this process: the shell or agent that typed the command, whose command line may name the lane."""
    r = run(['ps', '-axo', 'pid=,ppid='], '/', timeout=15)
    up = dict(l.split() for l in r.stdout.splitlines() if len(l.split()) == 2) if r is not None and not r.returncode else {}
    pids, pid = set(), str(os.getpid())
    while up.get(pid, '0') != '0' and int(up[pid]) not in pids:
        pid = up[pid]
        pids.add(int(pid))
    return pids


def in_use(path, skip=()):
    r = run(['ps', '-axo', 'pid=,command='], '/', timeout=15)
    if r is None or r.returncode:
        return None
    variants = {str(path), os.path.realpath(str(path))}
    variants |= {v[len('/private'):] for v in list(variants) if v.startswith('/private/')}
    pat = re.compile('|'.join(re.escape(v) + r'(?=$|[/\s\'"])' for v in variants))
    me = os.getpid()
    for line in r.stdout.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) != me and int(parts[0]) not in skip and pat.search(parts[1]):
            return int(parts[0])
    return None


def tip_age(top, ref):
    ct = out(top, 'log', '-1', '--format=%ct', ref)
    return time.time() - int(ct) if ct and ct.isdigit() else None


def cwd_user(path):
    """The pid of another process whose working directory is path or lies in it, None for none, or '?' when the host
    cannot say (T-1254): a shell or an agent sitting in a tree is not named by its command line."""
    me, real = str(os.getpid()), os.path.realpath(path)  # the host reports real paths
    if os.path.isdir('/proc/self'):
        for p in Path('/proc').iterdir():
            if p.name.isdigit() and p.name != me:
                with contextlib.suppress(OSError):
                    if plain_under(os.readlink(p / 'cwd'), real):
                        return int(p.name)
        return None
    r = run(['lsof', '-w', '-a', '-d', 'cwd', '-Fpn'], '/', timeout=30)
    if r is None or not r.stdout.strip():
        return '?'
    pid = None
    for line in r.stdout.splitlines():
        if line.startswith('p'):
            pid = line[1:]
        elif line.startswith('n') and pid != me and plain_under(line[1:], real):
            return int(pid)
    return None


def ignored_files(path):
    """(code, repo-relative path) of each untracked ('??') and ignored ('!!') file of a tree, ignored folders walked but
    for the DISPOSABLE ones. A failed git status raises LaneError."""
    r = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignored=matching')
    if r.returncode:
        raise LaneError(f'git status failed in {path}: {err(r)}')
    for e in r.stdout.split('\0'):
        code, rel = e[:2], e[3:]
        if code not in ('??', '!!'):
            continue
        if code == '??' or not rel.endswith('/') or os.path.islink(os.path.join(path, rel.rstrip('/'))):
            yield code, rel.rstrip('/')
            continue
        for root, dirs, files in os.walk(os.path.join(path, rel)):
            dirs[:] = [x for x in dirs if x not in DISPOSABLE]
            links = [x for x in dirs if os.path.islink(os.path.join(root, x))]
            for f in sorted(files + links):
                yield code, os.path.relpath(os.path.join(root, f), path)


def tool_stamps(path):
    """{ignored file: [size, mtime_ns]} of a tree."""
    stamps = {}
    for code, rel in ignored_files(path):
        if code == '!!':
            with contextlib.suppress(OSError):
                st = os.lstat(os.path.join(path, rel))
                stamps[rel] = [st.st_size, st.st_mtime_ns]
    return stamps


def tool_record(path):
    gd = out(path, 'rev-parse', '--absolute-git-dir')
    return Path(gd, TOOL_FILES) if gd else None


@contextlib.contextmanager
def tool_files(path, fresh=False):
    """T-1262: record the ignored files the body (open's setup, a land gate) writes in the tree, by size and mtime, in
    the tree's own git dir, so user_file tells them from a file a person made or edited later. fresh: the tree is new,
    so every ignored file in it is the tooling's. Never raises for its own part."""
    before = {}
    if not fresh:
        with contextlib.suppress(LaneError, OSError):
            before = tool_stamps(path)
    try:
        yield
    finally:
        with contextlib.suppress(LaneError, OSError):
            rec = tool_record(path)
            made = (read_json(rec) if rec else None) or {}
            # a file that was there before the body stays a person's, whatever the body did to it
            new = {k: v for k, v in tool_stamps(path).items() if k not in before or made.get(k) == before[k] != v}
            if new and rec:
                rec.write_text(json.dumps(dict(made, **new)), encoding='utf-8')


def user_file(ctx, path, untracked=True):
    """(first file a removal would lose, its kind, error): untracked, or ignored and not SDLC's own (T-1254). git
    worktree remove deletes ignored files without a word, so each one must be the lane record, a trail file the close
    copies to the lane archive, a DISPOSABLE cache, a lane_disposable: glob, a byte copy of the primary checkout's, or
    unchanged since the lane's own tooling wrote it (tool_files). untracked False passes over untracked files: a close
    has judged them (row 6) and archives the trail's."""
    prefixes = trail_prefixes(path)
    rec = tool_record(path)
    made = (read_json(rec) if rec else None) or {}

    def keep(rel):
        if rel == RECORD or any(rel.startswith(x) for x in prefixes) or any(x in DISPOSABLE for x in rel.split('/')) or rel.endswith('.pyc') \
                or any(fnmatch.fnmatch(rel, g) for g in ctx.cfg['lane_disposable']):
            return False
        a, b = Path(path, rel), Path(ctx.top, rel)
        try:
            st = os.lstat(a)
            if made.get(rel) == [st.st_size, st.st_mtime_ns]:  # TOOL-FILES
                return False
            return a.is_symlink() or not b.is_file() or a.read_bytes() != b.read_bytes()
        except OSError:
            return True
    try:
        for code, rel in ignored_files(path):
            if code == '??' and untracked:
                return rel, 'untracked', None
            if code == '!!' and keep(rel):
                return rel, 'ignored', None
    except LaneError as e:
        return None, None, str(e)
    return None, None, None


def unfinished(ctx, d, into):
    """Why the lane's work is not known to be complete, or None: every local ticket it records must read done or
    dropped in the tree that owns its close, or in main; a ticket of another tracker counts as complete once its lane
    is unlocked and landed, unless its claim ref is still held."""
    closer = wtroot.owner_tree('ticket-close', None, d['path']) if d['exists'] else None
    metas = local_tickets(close_tree(ctx, closer, into)) + local_tickets(ctx.top)
    for t in map(str, d['tickets']):
        st = [m.get('status') for _, m in metas if m.get('id') == t]
        if any(x in ('done', 'dropped') for x in st):
            continue
        if st:
            return f'active claim: ticket {t} is {st[0]}'
        if LOCAL_ID.fullmatch(t) and (Path(ctx.top) / '.sdlc').is_dir() and metas:
            return f'ticket {t} not found, so its status is unknown'
        if has_ref(ctx.top, TICKETS.CLAIM_REFS + t):
            return f'active claim: ticket {t} is claimed'
    return None


def identity_block(ctx, d, tip=None):
    """(row, why) when the checkout at the lane's path is not the one its record describes, else None (T-1278): sweep's
    preview, close and finish share it, and do_close asks again right before the removal, each time from git and the disk
    rather than from d. The landed test reads the recorded branch, so it says nothing about a tree that is detached, on
    another branch, moved, or another repository's. --force and --discard never pass it: what they archive is the branch."""
    path, b = d['path'], d['branch']
    tip = tip or out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}')
    w = next((w for w in worktrees(ctx.top) if samepath(w['path'], path)), None)
    if not os.path.lexists(path):  # only a registration can be left, and its HEAD may be the last hold on a commit
        off = w and (w['branch'] != b or w['head'] != tip)
        return ('moved', f'its tree is gone and its registration is at {(w["head"] or "-")[:12]}, not on branch {b}') if off else None
    if w is None:
        return 'moved', f'no worktree of this repository is registered at {path}'
    common, top = (out(path, 'rev-parse', *a) for a in (('--git-common-dir',), ('--show-toplevel',)))
    if not common or not samepath(os.path.join(path, common), ctx.common) or not top or not samepath(top, path):
        return 'moved', f'{path} is not the checkout this repository registered there'
    if d['record'] is not None:
        rec = read_json(d['record_path'])
        if rec != d['record']:  # RECORD-SAME
            return 'moved', f'its lane record changed since it was read: {d["record_path"]}'
        if rec.get('path') and not samepath(rec['path'], path):  # RECORD-PATH
            return 'moved', f'its lane record names another path, {rec["path"]}; correct "path" in {d["record_path"]} if the tree was moved'
    ref = out(path, 'symbolic-ref', '-q', 'HEAD')
    head = out(path, 'rev-parse', '--verify', '-q', 'HEAD')
    if ref != f'refs/heads/{b}':  # LIVE-HEAD
        at = f'on {short_branch(ref)}' if ref else 'detached'
        return 'moved', f'its HEAD is {at} at {(head or "-")[:12]}, not on branch {b}; keep that work on a branch, then git switch {b} there'
    if not tip or head != tip or out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') != tip:
        return 'moved', f'branch {b} or its tree moved off the checked tip {(tip or "-")[:12]}'
    if w['locked'] != d['locked']:
        return 'locked', f'locked: {w["locked"] or "no reason"}' if w['locked'] is not None else 'its lock changed since it was read'
    return None


@contextlib.contextmanager
def hold_head(path):
    """Hold git's own HEAD.lock of the worktree at path, so no checkout, switch or commit moves its HEAD while the body
    checks and removes it (T-1278). Yields None, or why it cannot be held: another git command is moving HEAD."""
    gd = out(path, 'rev-parse', '--absolute-git-dir')
    lock = Path(gd or path, 'HEAD.lock')
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except OSError as e:
        yield f'cannot hold its HEAD: {lock}: {e.strerror}'
        return
    try:
        yield None
    finally:
        with contextlib.suppress(OSError):  # gone with the worktree when the removal succeeded
            lock.unlink()


def path_claims(ctx, path):
    """Why the path claims of the lane at path keep an unattended sweep off it, or None (T-1278): a claim says someone
    still works there, and only a named close or finish, or claim --release, may drop it."""
    p = claims_file(ctx)
    if p.exists() and read_json(p) is None:
        return f'cannot read the path claims in {p}'
    held = sorted(g for g, hs in read_claims(ctx).items() if any(samepath(h['path'], path) for h in hs))
    return f'active path claim: {", ".join(held)}; lanes.py close or claim --release drops it' if held else None


def tree_block(ctx, path, asked=False):
    """(row, why) when removing the tree would lose a file or pull it from under a process, else None: the checks sweep,
    close and finish share (T-1262). asked: a person or a run named this lane, so untracked files are not judged again
    and the command lines above this process, which may name the lane, do not count."""
    f, what, e = user_file(ctx, path, untracked=not asked)  # USER-FILES
    if e or f:
        return 'user files', f'cannot decide: {e}' if e else f'{what} file {f} is in no commit'
    own = wtroot.owner(path)
    if own and wtroot.live(own):
        return 'in use', f'owner live (pid {own.get("pid")})'
    mark = next((m for x in trail_prefixes(path) for m in sorted(Path(path, x).glob('**/*.running'))), None)
    if mark:
        return 'in use', f'running marker {os.path.relpath(mark, path)}'
    pid = in_use(path, ancestors() if asked else ()) or cwd_user(path)  # CWD-USER
    if pid:
        return 'in use', 'cannot tell whether a process uses it' if pid == '?' else f'in use by pid {pid}'
    return None


def retire_block(ctx, d, into, lanes):
    """(row, why) that keeps a landed lane in sweep, or None (T-1254). The preview runs it, --apply runs it again, and
    do_close once more right before the removal, each after identity_block, so the tree that goes is the tree that was checked."""
    path, b = d['path'], d['branch']
    lock = next((w['locked'] for w in worktrees(ctx.top) if samepath(w['path'], path)), None)
    if lock is not None:
        return 'locked', f'locked: {lock or "no reason"}'
    dirty, e = first_dirty(path)
    if e or dirty:
        return '6', f'cannot decide: {e}' if e else f'uncommitted changes in {d["lane"]}: {dirty}'
    held = tree_block(ctx, path)
    if held:
        return held
    why = unfinished(ctx, d, into)  # ACTIVE-CLAIM
    if why:
        return 'active', why
    # T-1286: open claimed for the ticket, whose status was just read
    if not (ctx.cfg['write_areas'] and d['tickets']):  # AREA-SWEEP
        why = path_claims(ctx, path)  # PATH-CLAIM
    if why:
        return 'active', why
    pulls = gh_pulls(ctx.top, 'open', b)
    if any(isinstance(x, dict) and x.get('state') == 'open' for x in pulls or ()):  # OPEN-PR
        return 'open pr', f'a pull request from {b} is open'
    if pulls is None and 'github' in (out(ctx.top, 'config', '--get-regexp', r'^remote\..*\.url$') or ''):
        return 'open pr', 'cannot check GitHub for an open pull request'
    if any(o is not d and o['owner'] and o['exists'] and short_branch(o['into']) == b for o in lanes):
        return '4', f'another lane lands into {b}'
    return None


def evaluate(ctx, d, lanes, mode, discard=False, into=None, fetch=True, pr=True):
    """(row, outcome, rc, info) by the truth table; info carries how, sha and into when the row closes."""
    top, name = ctx.top, d['lane']
    if not d['owner']:
        return '1', f'not a plugin lane: {d["path"]}', 2, {}
    b = d['branch']
    hb = bool(b) and has_ref(top, f'refs/heads/{b}')
    if not d['exists'] and not hb:
        return '2', f'no lane {name}', 1, {}
    if b:
        for w in ctx.wts:
            if w['branch'] == b and not samepath(w['path'], d['path']):
                return '3', f'branch {b} checked out at {w["path"]}', 1, {}
    hosts, host_locks = [], {}  # T-0743: landed host-owned trees that do not hold the integration tree open, named in the close
    if d['kind'] == 'integration' and b:
        names = []
        for o in lanes:
            if o is d or not o['owner'] or o['kind'] == 'integration':
                continue
            oi = (o['into'] or '')
            oi = oi[len('refs/heads/'):] if oi.startswith('refs/heads/') else oi
            if oi == b and (o['exists'] or (o['branch'] and has_ref(top, f'refs/heads/{o["branch"]}'))):
                if o['exists'] and o['branch'] and wtroot.host_owned(o['path']) and has_ref(top, f'refs/heads/{o["branch"]}') \
                        and not git(top, 'merge-base', '--is-ancestor', f'refs/heads/{o["branch"]}', f'refs/heads/{b}').returncode \
                        and first_dirty(o['path']) == (None, None):  # dirty work has not landed
                    hosts.append(o['path'])
                    host_locks[o['path']] = o['locked']  # T-0871: the harness's lock on a live agent tree
                    continue
                if not o['exists'] and o['owner'] == 'host' and o['branch'] \
                        and landed_and_gone(top, o['path'], o['branch'], b):  # HOST-GONE
                    continue  # T-0762: a host record whose tree is gone and whose branch landed holds nothing open
                names.append(o['lane'])
        if names:
            return '4', f'lanes still open into {b}: {", ".join(names)}', 1, {}
    if not b:
        return '5', f'cannot decide: no branch at {d["path"]}', 1, {}
    if not hb:
        return '5', f'cannot decide: branch {b} not found', 1, {}
    tip = out(top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}')
    moved = identity_block(ctx, d, tip)  # IDENTITY
    if moved:
        return moved[0], f'kept {name}: {moved[1]}' if mode == 'close' else moved[1], 1, {}
    target = into or d['into'] or ctx.cfg['lane_into'] or ctx.main
    ref, note = resolve_into(ctx, target, fetch)
    if ref is None:
        return '5', f'cannot decide: into {target} does not resolve' + (f' ({note})' if note else ''), 1, {}
    dirty = None
    if d['exists']:
        dirty, e = first_dirty(d['path'])
        if e:
            return '5', f'cannot decide: {e}', 1, {}
    force = False
    if dirty and not discard: return '6', f'uncommitted changes in {name}: {dirty}', 1, {}  # DIRTY-CHECK
    if dirty:
        force = True
    own = mode == 'close' and not discard and d['lock'] and d['locked'] == d['lock']  # the lock this lane's open set
    if d['locked'] is not None and not own:
        return 'locked', f'locked: {d["locked"] or "no reason"}', 1, {}
    if mode == 'sweep':
        if d['base_sha']:
            n = out(top, 'rev-list', '--count', f'{d["base_sha"]}..refs/heads/{b}')
            if n == '0':
                return '7', 'no commits', 0, {}
        if d['owner'] == 'host' and prune_queued(ctx, name):
            return '8', 'agent not pruned', 0, {}
        age = tip_age(top, f'refs/heads/{b}')
        if age is not None and age < ctx.cfg['lane_min_age_hours'] * 3600:
            return 'recent', 'recent', 0, {}
        if d['exists']:
            pid = in_use(d['path'])
            if pid:
                return 'in use', f'in use by pid {pid}', 0, {}
    into_sha = out(top, 'rev-parse', '--verify', '-q', f'{ref}^{{commit}}')  # read before the landed test, for proof_gap (T-1281)
    info = dict(sha=tip, into=target, into_sha=into_sha, note=note, hosts=hosts, host_locks=host_locks)
    if force:
        return '12', f'closed {name} (discarded {tip})', 0, dict(info, how='discarded')
    how, detail = landed(top, f'refs/heads/{b}', ref, branch=b, pr=pr)
    if how in PROOF:
        info['how'] = how
        if mode == 'sweep' and d['exists']:
            blocked = retire_block(ctx, d, target, lanes)  # APPLY-RECHECK
            if blocked:
                return blocked[0], blocked[1], 1, {}
        return {'ancestor': '9'}.get(how, how), f'closed {name} ({how})', 0, info
    if how == 'cannot decide':
        return '5', f'cannot decide: {detail}', 1, {}
    if discard:
        return '12', f'closed {name} (discarded {tip})', 0, dict(info, how='discarded')
    if how == 'content':  # T-1281: a file mode, a later empty commit or a chance match looks the same
        why = f'{detail}; equal files in {target} do not prove the merge of {tip[:12]}; merge it or --discard'
        return '10', f'kept {name}: {why}' if mode == 'close' else why, 1, {}
    return '11', f'not landed in {target}: first {detail}; merge it or --discard', 1, {}


# ---- close ------------------------------------------------------------------------------------------------

def write_archive(ctx, b, sha, desc, reason, into):
    """(ref, None) after the archive tag and ref are written, or (None, error) with nothing deleted."""
    top = ctx.top
    now = utcnow()
    head = desc or '(no description)'  # DESC-COPY
    msg = (f'{head}\n\nbranch: {b}\nreason: {reason}\ninto: {into}\nsha: {sha}\n'
           f'time: {now.strftime("%Y-%m-%dT%H:%M:%SZ")}\n')
    ident = out(top, 'var', 'GIT_COMMITTER_IDENT') or f'lanes.py <lanes.py@localhost> {int(time.time())} +0000'
    body = f'object {sha}\ntype commit\ntag {b}\ntagger {ident}\n\n{msg}'
    r = git(top, 'mktag', inp=body)
    if r.returncode:
        r = git(top, 'hash-object', '-t', 'tag', '-w', '--stdin', inp=body)
    if r.returncode:
        return None, f'cannot write the archive tag for {b}: {err(r)}; branch {b} kept'
    tag = r.stdout.strip()
    zero = '0' * len(sha)
    ref = f'refs/archive/{now.strftime("%Y-%m-%d")}/{b}'
    r = git(top, 'update-ref', ref, tag, zero)  # ARCHIVE-ZERO
    if r.returncode:
        ref = f'{ref}.{sha[:7]}'
        r = git(top, 'update-ref', ref, tag, zero)
    if r.returncode: return None, f'cannot write {ref}: {err(r)}; branch {b} kept'  # ARCHIVE-STOP
    return ref, None


def copy_sdlc(path, dest):
    r = git(path, 'ls-files', '--others', '-z', '--', *(x.rstrip('/') for x in trail_prefixes(path)))
    if r.returncode:
        return f'git ls-files failed: {err(r)}'
    skip = ('.log', '.running', '.run.lock')
    rels = [x for x in r.stdout.split('\0')
            if x and not (x.startswith('.sdlc/runtime/tasks/') and x.endswith(skip))]
    try:
        for rel in rels:
            src, dst = Path(path) / rel, Path(dest) / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(src), str(dst))
    except OSError as e:
        return str(e)
    return None


def runtime_records(task_dir):
    """The runtime records dir of a ticket folder, <nearest .sdlc>/runtime/tasks/<name without leading dots>, whatever
    order.records_dir's legacy rule says for it (order._base finds the base)."""
    p = os.path.abspath(os.fspath(task_dir))
    return Path(order._base(p)) / 'runtime' / 'tasks' / os.path.basename(p).lstrip('.')


def merge_runs(src, dst):
    """T-0775: append to the runs.jsonl dst each line of the runs.jsonl src that dst lacks, keeping every dst line; a
    line is present when dst holds its attempt_id (dst's row wins), else the same whole line. Returns True when dst
    changed."""
    def key(line):
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        return ('a', row['attempt_id']) if isinstance(row, dict) and row.get('attempt_id') else ('l', line)
    d = Path(dst)
    have = d.read_text(encoding='utf-8') if d.is_file() else ''
    seen = {key(ln.strip()) for ln in have.splitlines() if ln.strip()}
    add = []
    for ln in Path(src).read_text(encoding='utf-8').splitlines():
        k = key(ln.strip())
        if ln.strip() and k not in seen:
            seen.add(k)
            add.append(ln.strip() + '\n')
    if not add:
        return False
    d.parent.mkdir(parents=True, exist_ok=True)
    d.write_text(have + ('\n' if have and not have.endswith('\n') else '') + ''.join(add), encoding='utf-8')
    return True


def copy_record(src, dst):
    """copytree's copy_function for a records dir: a runs.jsonl merges into dst (merge_runs), any other file overwrites."""
    if os.path.basename(src) == 'runs.jsonl':
        merge_runs(src, dst)
    else:
        shutil.copy2(src, dst)
    return dst


@contextlib.contextmanager
def noted(saved, path, src=None):
    """Around one write of path, copied from src: append what undo_carry needs to the list saved (T-1283): each parent dir the
    write makes, and (path, src, bytes before or None, its times, bytes after). saved None notes nothing."""
    if saved is None:
        yield
        return
    path = Path(path)
    saved += [(p, None, None, None, None) for p in reversed(path.parents) if not p.exists()]
    st = path.stat() if path.exists() else None
    before = path.read_bytes() if st else None
    try:
        yield
    finally:  # a copy that stopped halfway is undone too
        if path.is_file():
            saved.append((path, src, before, st, path.read_bytes()))


def undo_carry(saved):
    """Put back what a carry changed, newest first, for a lane that stays (T-1283). A file someone else wrote since, a copy
    whose source is gone, and a dir that is not empty are left."""
    for path, src, before, st, after in reversed(saved):
        with contextlib.suppress(OSError):
            if after is None:
                path.rmdir()
            elif path.read_bytes() != after or (src and not os.path.lexists(src)):
                continue
            elif before is None:
                path.unlink()
            elif before != after:
                path.write_bytes(before)
                os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))


def copy_newer(src, dst, saved=None):
    """Copy the files under records dir src into dst, without logs or lock files, keeping (never overwriting or
    deleting) a dst file at least as new as its source, except runs.jsonl, whose rows merge (merge_runs, T-0775).
    saved: a list that takes what undo_carry needs. Returns the number of files copied."""
    n = 0
    for dirpath, _, files in os.walk(str(src)):
        for f in files:
            if f.endswith(('.log', '.running', '.run.lock')):
                continue
            s = Path(dirpath) / f
            d = Path(dst) / s.relative_to(src)
            if f == 'runs.jsonl':
                with noted(saved, d, s):
                    n += merge_runs(s, d)
                continue
            if d.exists() and d.stat().st_mtime >= s.stat().st_mtime:
                continue
            with noted(saved, d, s):
                d.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(s), str(d))
            n += 1
    return n


def carry_records(src_folder, dst_folder, saved=None):
    """T-0566: carry ticket folder src_folder's records dir (order.records_dir) into dst_folder's runtime records dir
    (copy_newer), so a close in the main checkout finds the lane's verdict. Returns the dst records dir, or None when
    there is nothing to carry: no records dir, a legacy ticket whose records travel in the folder itself, or the same
    dir on both sides."""
    src = order.records_dir(src_folder)
    if not src.is_dir() or samepath(src, src_folder):
        return None
    dst = runtime_records(dst_folder)
    if samepath(src, dst):
        return None
    with noted(saved, dst.parent.parent / '.gitignore'), noted(saved, dst / 'runs.jsonl'):  # the dirs it makes
        dst = order.records_dir(dst, create=True)
    copy_newer(src, dst, saved)
    return dst


def owner_root(kind, tree):
    """<the checkout that owns kind for the lane or checkout tree>/.sdlc (wtroot.owner_tree, T-0752), else tree's."""
    return Path(wtroot.owner_tree(kind, None, tree) or tree) / '.sdlc'


def carry_lane_records(ctx, d, saved=None):
    """Carry the records of each local ticket of lane d from the tree that owns them into the one that owns the lane
    close (carry_records; wtroot.owner_tree records and lane-close, T-0752), before the tree is removed. saved: a
    list that takes what undo_carry needs. Returns the `records: <path>` lines."""
    lines = []
    lroot = owner_root('records', d['path'])
    mroot = owner_root('lane-close', ctx.top)
    if not lroot.is_dir():
        return lines
    try:
        ltdir = tickets.ticket_dir(lroot)
        mtdir = tickets.ticket_dir(mroot)  # T-0639: the main checkout's own ticket dir, docs/work under a work_root
        metas = tickets.load(ltdir)
    except tickets.Fail:
        return lines
    want = {str(t) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))}
    for slug, meta in metas:
        if meta.get('id') in want:
            dst = carry_records(ltdir / slug, mtdir / slug, saved)
            if dst is not None:
                lines.append(f'records: {dst}')
    return lines


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(('127.0.0.1', int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def port_line(port):
    if not port or port_free(port):
        return None
    pid = '?'
    if shutil.which('lsof'):
        r = run(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN', '-t'], '/', timeout=10)
        if r is not None and r.stdout.strip():
            pid = r.stdout.split()[0]
    return f'port {port} still listening (pid {pid})'


def local_tickets(top):
    rootp = Path(top) / '.sdlc'
    if not rootp.is_dir():
        return []
    try:
        return tickets.load(tickets.ticket_dir(rootp))
    except tickets.Fail:
        return []


def do_close(ctx, d, outcome, info, dry, retire=None, force=False):
    """Close lane d. retire None is close, finish and fanout: archive ref, tree, branch, stopped by tree_block unless
    force (T-1262; True passes every row, 'in use' that row alone, for fanout.py settle --force). A dict is sweep's rule
    (T-1254): the tree goes by an unforced git worktree remove after one last retire_block, and the branch stays unless
    retire['branch'] asks for it."""
    top, name, b, sha, how, into = ctx.top, d['lane'], d['branch'], info['sha'], info['how'], info['into']
    pre = [info['note']] if info.get('note') else []

    def kept(row, why, rc=1):
        return result(rc, '\n'.join(pre + [f'kept {name}: {why}']), lane=name, path=d['path'], branch=b, row=row, kept=True)

    def held():
        block = tree_block(ctx, d['path'], asked=True) if retire is None and d['exists'] and force is not True else None  # CLOSE-CHECK
        if not block or block[0] == force:
            return None
        return result(1, '\n'.join(pre + [f'kept {name}: {block[1]}; lanes.py close {shlex.quote(d["path"])} --force removes it anyway']),
                                lane=name, path=d['path'], branch=b, row=block[0], kept=True)
    stop = held()
    if stop:
        return stop
    if dry:
        return result(0, '\n'.join(pre + ['would close ' + outcome[len('closed '):]]), lane=name, path=d['path'], branch=b, row=how)
    desc = out(top, 'config', '--get', f'branch.{b}.description') or ''
    ref, carried, saved = None, [], []
    # T-0752: the tree that owns the branch: and worktree: lines, read while the lane record still exists
    owner = wtroot.owner_tree('branch', None, d['path']) if d['exists'] else None
    closer = wtroot.owner_tree('ticket-close', None, d['path']) if d['exists'] else None  # T-0769, read at the end
    if d['exists']:
        e = copy_sdlc(d['path'], ctx.common / 'sdlc-lane-archive' / name)
        if e:
            return result(1, '\n'.join(pre + [f'cannot archive the .sdlc files of {name}: {e}; lane not closed']),
                          lane=name, path=d['path'], branch=b)
    with flock(ctx.root / 'lanes.lock'):  # T-1278: no path claim lands between the last check and the removal
        moved = identity_block(ctx, d, sha)  # CLOSE-IDENTITY
        gap = None if moved else proof_gap(ctx, sha, b, info)  # CLOSE-PROOF
        if moved or gap:
            return kept(*(moved or ('unproven', gap)), rc=0 if retire is not None else 1)
        if d['exists'] and retire is not None:
            blocked = retire_block(ctx, d, into, retire['lanes'])  # LAST-CHECK
            if blocked:
                return kept(*blocked, rc=0)
        elif d['exists']:
            stop = held()  # CLOSE-LAST
            if stop:
                return stop
            dirty, e = first_dirty(d['path']) if how != 'discarded' else (None, None)  # CLOSE-DIRTY
            if e or dirty:
                return kept('6', f'cannot decide: {e}' if e else f'uncommitted changes in {name}: {dirty}')
        if retire is None:
            ref, e = write_archive(ctx, b, sha, desc, how, into)
            if e:
                return result(1, '\n'.join(pre + [e]), lane=name, path=d['path'], branch=b)
        if d['exists']:
            if how != 'discarded':  # a discarded lane's verdict must not close the ticket in main
                try:
                    carried = carry_lane_records(ctx, d, saved)  # after the check above (T-1262); undone when the lane stays (T-1283)
                except OSError as e:
                    undo_carry(saved)
                    kept_ref = f'archive ref {ref} kept, ' if ref else ''
                    return result(1, '\n'.join(pre + [f'cannot carry the records of {name} into the main checkout: {e}; '
                                                      f'{kept_ref}lane not closed']), lane=name, path=d['path'], branch=b)
            with hold_head(d['path']) as busy:
                moved = ('in use', busy) if busy else identity_block(ctx, d, sha)  # HEAD-HELD
                gap = None if moved else proof_gap(ctx, sha, b, info, ask=False)  # PROOF-HELD
                if moved or gap:
                    undo_carry(saved)  # CARRY-UNDO
                    if ref:
                        git(top, 'update-ref', '-d', ref)  # nothing was closed, so nothing is archived
                    return kept(*(moved or ('unproven', gap)), rc=0 if retire is not None else 1)
                if retire is not None:
                    r = git(top, 'worktree', 'remove', d['path'])  # NO-FORCE
                else:
                    if d['locked'] is not None:  # only the lane's own lock gets here (evaluate); a locked tree needs a second --force
                        git(top, 'worktree', 'unlock', d['path'])
                    r = git(top, 'worktree', 'remove', '--force', d['path'])
            if r.returncode:
                undo_carry(saved)  # REFUSED-UNDO
                return result(1, '\n'.join(pre + [f'cannot remove {d["path"]}: {err(r)}']), lane=name, path=d['path'], branch=b)
        elif any(samepath(w['path'], d['path']) for w in ctx.wts):  # a registered tree that is gone: drop its entry alone
            git(top, 'worktree', 'remove', d['path'])
    branch_line = []
    if retire is not None:
        ref, line = None, f'branch kept: {b} at {sha[:12]} (--delete-branches deletes it)'
        if retire['branch']:  # BRANCH-OPT-IN
            ref, line = retire_branch(ctx, d, sha, desc, info)
        branch_line = [line]
    else:
        gap = proof_gap(ctx, sha, b, info, ask=False)  # BRANCH-PROOF
        if gap:
            return result(1, '\n'.join(pre + [f'branch {b} kept: {gap} (archive ref {ref})']), lane=name, path=d['path'], branch=b)
        r = git(top, 'update-ref', '-d', f'refs/heads/{b}', sha)
        if r.returncode:
            return result(1, '\n'.join(pre + [f'branch {b} moved since the test; kept (archive ref {ref})']), lane=name, path=d['path'], branch=b)
    if ref:
        git(top, 'config', '--remove-section', f'branch.{b}')  # as git branch -D does: the description goes with the branch
    if d['owner'] == 'host' and d['record_path']:
        with contextlib.suppress(OSError):
            os.unlink(d['record_path'])
    # T-0874: a closed lane's path claims go with it; a sweep has no say over a claim, and takes no lane that holds one (T-1278)
    released = drop_claims(ctx, d['path']) if retire is None else []
    cleared, done = clear_integration_record(ctx, d, into, owner)
    # T-0713: a ticket the integration tree cleared stays byte-identical in main (merging into brings the clear); any
    # other clear in main is committed there when into is another branch, so a land never leaves main dirty
    mpre, mains = porcelain(top), []
    for t in d['tickets']:
        if LOCAL_ID.fullmatch(str(t)):
            if str(t) not in done:
                with contextlib.suppress(tickets.Fail, OSError):
                    if tickets.record_branch(Path(top) / '.sdlc', t, None, only=b):
                        mains.append(str(t))
            git(top, 'update-ref', '-d', READY_REFS + str(t))  # T-0590: the review pin goes with its lane
    if live_pin(d, d['lane']):
        git(top, 'update-ref', '-d', READY_REFS + d['lane'])  # T-0870: a live lane's pin is named for its leaf
    if mains and short_branch(into) not in ('', 'HEAD', ctx.main):
        cleared += commit_clear(ctx, top, mpre, mains, d['lane'])
    lines = pre + [outcome] + branch_line + carried + cleared + released
    for p in info.get('hosts', []):
        lock = info.get('host_locks', {}).get(p)
        if lock is None:
            lines.append(f'host-owned {p} landed in {b}; remove it yourself: git worktree remove {p}')
        else:  # T-0871 (#97): the harness locks an agent tree while its agent runs; a plain remove refuses it
            lines.append(f'host-owned {p} landed in {b}; locked by the harness ({lock or "no reason"}), which releases it '
                         f'when its agent ends; once that agent has ended: git worktree unlock {p} && git worktree remove {p}')
    pl = port_line(d['port'])
    if pl:
        lines.append(pl)
    if how != 'discarded':
        metas = local_tickets(close_tree(ctx, closer, into)) + local_tickets(top)  # done in either tree counts (T-0769 verifier)
        for t in d['tickets']:
            st = [m.get('status') for _, m in metas if m.get('id') == t]
            if LOCAL_ID.fullmatch(str(t)) and st and not any(x in ('done', 'dropped') for x in st):
                lines.append(f'ticket still open: {t}')
    return result(0, '\n'.join(lines), lane=name, path=d['path'], branch=b, archive=ref, row=how)


def retire_branch(ctx, d, sha, desc, info):
    """(archive ref or None, report line): delete the swept lane's local branch, on request only (T-1254), once its tree
    is gone: still at the verified tip, still proven merged, unprotected, checked out nowhere and no lane's target. The archive ref goes
    first, so the tip stays reachable; no remote ref is touched."""
    top, b, how, into = ctx.top, d['branch'], info['how'], info['into']
    lanes = discover(Ctx(ctx.cwd))
    if b in ctx.cfg['lane_keep'] or b in (ctx.main, short_branch(ctx.cfg['lane_into']), short_branch(into)) or b.startswith('release/'):
        return None, f'branch kept: {b} is protected'
    if any(w['branch'] == b for w in worktrees(top)):
        return None, f'branch kept: {b} is checked out elsewhere'
    if any(o['owner'] and short_branch(o['into']) == b for o in lanes):
        return None, f'branch kept: a lane lands into {b}'
    if out(top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') != sha:  # BRANCH-TIP
        return None, f'branch kept: {b} moved off the verified tip {sha[:12]}'
    gap = proof_gap(ctx, sha, b, info)  # RETIRE-PROOF
    if gap:
        return None, f'branch kept: {b}: {gap}'
    ref, e = write_archive(ctx, b, sha, desc, how, into)
    if e:
        return None, f'branch kept: {e}'
    r = git(top, 'update-ref', '-d', f'refs/heads/{b}', sha)
    if r.returncode:
        git(top, 'update-ref', '-d', ref)
        return None, f'branch kept: {b} could not be deleted at {sha[:12]}: {err(r)}'
    return ref, f'branch deleted: {b} (archived {ref})'


def close_tree(ctx, closer, into):
    """T-0769 (#77): the tree `ticket still open` reads ticket status in: the one owning ticket-close (wtroot.owner_tree,
    resolved before the lane tree is removed), since fanout.py land closes the ticket on the integration branch and main
    still reads it open. A lane whose tree is already gone has no record for the helper to read, so closer None takes the
    worktree holding into; no such tree with a .sdlc takes the main checkout."""
    into = short_branch(into)
    wt = closer if closer is not None else next((Path(w['path']) for w in worktrees(ctx.top) if into and w['branch'] == into), None)
    return wt if wt is not None and (wt / '.sdlc').is_dir() else ctx.top


def clear_integration_record(ctx, d, into, owner=None):
    """T-0695: the lane's `branch:` and `worktree:` lines in owner, the tree that owns them (wtroot.owner_tree branch,
    T-0752; T-0680 wrote them there), cleared and committed in that tree. A lane whose tree is gone has no record for
    the helper to read, so owner None takes the worktree holding into. Returns (report lines, ids cleared); none when
    the owner is the main checkout or holds no record."""
    top, b = ctx.top, d['branch']
    into = short_branch(into)
    wt = owner if owner is not None else next((Path(w['path']) for w in worktrees(top) if into and w['branch'] == into), None)
    if wt is None or samepath(str(wt), str(top)) or not (wt / '.sdlc').is_dir():
        return [], []
    pre = porcelain(wt)
    cleared = []
    for t in d['tickets']:
        if LOCAL_ID.fullmatch(str(t)):
            with contextlib.suppress(tickets.Fail, OSError):
                if tickets.record_branch(wt / '.sdlc', t, None, only=b):
                    cleared.append(str(t))
    if not cleared:
        return [], []
    return commit_clear(ctx, wt, pre, cleared, d['lane']), cleared


def short_branch(into):
    into = into or ''
    return into[len('refs/heads/'):] if into.startswith('refs/heads/') else into


def commit_clear(ctx, wt, pre, cleared, lane):
    """Commit the cleared lane record of tickets cleared in tree wt as `<ids>: clear lane record <lane>`, leaving any
    path dirty before (pre) alone. Returns the report line."""
    msg = f'{", ".join(cleared)}: clear lane record {lane}'
    pre_paths = {l[3:].split(' -> ')[-1].strip('"') for l in pre}
    held = {l for l in porcelain(wt) if l[3:].split(' -> ')[-1].strip('"') in pre_paths}
    sha = commit_new(wt, pre | held, msg)
    where = 'main' if samepath(str(wt), str(ctx.top)) else os.path.relpath(os.path.realpath(str(wt)), os.path.realpath(str(ctx.top)))
    if sha:
        return [f'committed in {where}: {sha} {msg}']
    return [f'not committed in {where}: the cleared record is left in the tree; commit it yourself']


def close_lane(target, into=None, discard=False, dry_run=False, cwd='.', force=False):
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        return refusal
    row, outcome, rc, info = evaluate(ctx, d, lanes, 'close', discard=discard, into=into)
    if rc:
        return result(rc, outcome, lane=d['lane'], path=d['path'], branch=d['branch'], row=row)
    return do_close(ctx, d, outcome, info, dry_run, force=force)


def sweep_row(ctx, d, x, action, reason, target=None):
    """x (a sweep result) with what the preview lists per tree (T-1254): path, branch, tip, target, owner, the action
    (remove or keep) and its reason; x['detail'] is that as one line under the message."""
    b = d['branch']
    tip = (out(ctx.top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') if b else None) or d['head']
    who = host_of(d) or (owner_text(d) if d['owner'] else x.get('holder') or 'unknown (no lane record)')
    x.update(action=action, reason=reason, tip=tip, target=target or d['into'], holder=who)
    x['detail'] = f'  {action}: path {d["path"]} | branch {b or "(detached)"} | tip {(tip or "-")[:12]} | target {x["target"] or "-"} | ' \
                  f'owner {who} | reason {reason}'
    return x


def sweep(apply=False, cwd='.', branches=False):
    """([result dict], rc): remove the tree of every retired plugin lane (apply), or report what would go (dry run),
    one row per registered worktree with its remove or keep reason. The branch stays unless branches asks for it."""
    ctx = Ctx(cwd)
    res, rc = [], 0
    lanes = discover(ctx)

    def kept(d, line, reason, row=None, **kw):
        res.append(sweep_row(ctx, d, result(0, line, lane=d['lane'], path=d['path'], branch=d['branch'], row=row, **kw), 'keep', reason))
    for w in ctx.wts:
        if not w['bare'] and samepath(w['path'], ctx.top):
            d = blank(w['path'], True, w['branch'], w['head'], w['locked'])
            kept(d, f'kept {d["path"]}: primary checkout', 'primary checkout', 'primary', holder='primary checkout')
    order = sorted(lanes, key=lambda x: x['kind'] == 'integration')
    for d0 in order:
        host = host_of(d0)  # HOST-OWNED
        if host and d0['exists']:  # T-0564: a tree the host made for itself is never closed, record or not
            kept(d0, f"kept {d0['path']}: host-owned ({host})", f'host-owned ({host})', 'host-owned')
            continue
        if not d0['owner'] and d0['exists']:
            why = 'its run owns its cleanup' if d0['kind'] == 'runner tmp' else 'no lane record, so nothing here may remove it'
            kept(d0, f'kept {d0["path"]}: {why}', why, 'manual')
            continue
        if not d0['exists']:
            continue
        d = next((x for x in lanes if x['path'] == d0['path']), None)
        if d is None:
            continue
        name = d['lane']
        if ctx.current and samepath(d['path'], ctx.current):
            kept(d, f'kept {name}: current checkout', 'current checkout')
            continue
        if d['branch'] and d['branch'] in ctx.cfg['lane_keep']:
            kept(d, f'kept {name}: lane_keep', 'lane_keep')
            continue
        row, outcome, r, info = evaluate(ctx, d, lanes, 'sweep')
        if r or not info:
            kept(d, f'kept {name}: {outcome}', outcome, row)
            continue
        mlock = os.path.join(os.path.dirname(d['path']), 'merge.lock')
        retire = dict(branch=branches, lanes=lanes)
        if apply and os.path.isfile(mlock):
            with open(mlock, 'a') as mf:  # a fanout lanes dir: close only while no land holds the merge lock
                try:
                    fcntl.flock(mf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    kept(d, f'kept {name}: merging (merge.lock held)', 'merging (merge.lock held)', 'merging')
                    continue
                try:
                    x = do_close(ctx, d, outcome, info, dry=False, retire=retire)
                finally:
                    fcntl.flock(mf, fcntl.LOCK_UN)
        else:
            x = do_close(ctx, d, outcome, info, dry=not apply, retire=retire)
        proof = {'ancestor': f'the tip is in {info["into"]}'}.get(info['how'], f'a merged pull request into {info["into"]} has this tip')
        lost = x['rc'] or x.get('kept')
        res.append(sweep_row(ctx, dict(d, head=info['sha']), x, 'keep' if lost else 'remove', x['message'].splitlines()[-1] if lost else
                             f'complete, clean and unused; {proof}', info['into']))
        if x['rc']:
            rc = 1
        elif apply and not x.get('kept'):
            ctx.refresh()
            lanes = discover(ctx)
    # T-0550: the crash sweep of run folders (<root>/tmp, the scratch dir): a dead owner past lane_min_age_hours goes,
    # a live or recent one stays, an unmarked one is reported and never deleted
    # T-1278: only this repo's own dirs are read, so another repo's folders are neither named nor removed; unmarked ones get one line
    unmarked = []
    for v, p in wtroot.sweep(ctx.top, hours=ctx.cfg['lane_min_age_hours'], apply=apply):
        if v in ('live', 'recent'):
            continue
        if v == 'unmarked':
            unmarked.append(p)
            continue
        res.append(result(1 if v == 'failed' else 0, wtroot.lines([(v, p)])[0], path=p, row='run folder'))
        rc = 1 if v == 'failed' else rc
    if unmarked:
        line = wtroot.lines([('unmarked', unmarked[0])])[0] if len(unmarked) == 1 \
            else f'unmarked: {len(unmarked)} folders, first {unmarked[0]}'
        res.append(result(0, line, path=unmarked[0], row='run folder'))
    if not apply:
        res.append(result(0, 'dry run; pass --apply to close'))  # each branch stays unless --delete-branches is given too
    return res, rc


# ---- finish (T-0594) --------------------------------------------------------------------------------------

def porcelain(cwd):
    r = git(cwd, 'status', '--porcelain', '--untracked-files=all')
    return set(r.stdout.splitlines()) if r.returncode == 0 else set()


def commit_new(top, pre, msg):
    """Stage the paths whose `git status --porcelain` line is new since pre (as fanout's close commit does) and commit
    them as msg. Returns the commit sha7, '' when nothing changed, or None when git refused."""
    paths = sorted({l[3:].split(' -> ')[-1].strip('"') for l in porcelain(top) - pre})
    if not paths:
        return ''
    r = git(top, 'add', '-A', '--', *paths)
    # T-0595: a tracked path in an ignored directory (the .sdlc/messages/ router files) is staged, and git exits 1 for it
    if r.returncode and 'ignored by one of your .gitignore' not in r.stderr:
        return None
    if git(top, 'commit', '-q', '-m', msg, '--', *paths).returncode:
        return None
    return out(top, 'rev-parse', '--short=7', 'HEAD')


def forward(top, integ, into, ldir):
    """T-0595: merge into into the diverged integ in its worktree, under <ldir>/merge.lock, the generated files resolved
    as a land does (fanout.merge_generated, T-0565), and commit it. Returns None, or why with the merge aborted."""
    import fanout  # same scripts/ dir; local because fanout imports lanes
    wt = next((Path(w['path']) for w in worktrees(top) if w['branch'] == integ), None)
    if wt is None:
        return f'no worktree has {integ} checked out; nothing merged'
    if out(wt, 'status', '--porcelain', '--untracked-files=no'):
        return f'{wt} has uncommitted tracked changes: commit or discard them first; nothing merged'
    sha = out(top, 'rev-parse', f'refs/heads/{into}')
    ldir.mkdir(parents=True, exist_ok=True)
    with fanout.MergeLock(ldir / 'merge.lock'):
        m = fanout.merge_generated(wt, sha, wt / '.sdlc')
        if m in (None, 'up to date'):
            c = git(wt, 'commit', '-q', '-m', f'finish: merge {into} {sha[:7]} into {integ}') if m is None else None
            if c is None or c.returncode == 0:
                return None
            why = f'the merge commit failed: {err(c)}'
        else:
            why = f'{m[0]}: {m[1]}'
        git(wt, 'merge', '--abort')
    return f'merging {into} {sha[:7]} into {integ} in {wt}: {why}; the merge is aborted'


def script_run(argv, cwd):
    """Run a sibling script with no time limit (a land runs the gates) and return the CompletedProcess."""
    return subprocess.run([sys.executable, *argv], cwd=str(cwd), capture_output=True, text=True, stdin=subprocess.DEVNULL)


def claim_ref_left(r):
    """T-1230: the `warning:` lines of a tickets.py close (or a fanout.py land that ran one) that succeeded with the
    remote claim ref left behind: the caller prints them, since they hold the recovery command."""
    return re.findall(r'(?m)warning: .*refs/sdlc/claims/.*$', r.stdout or '')


def script_why(r):
    """The outcome of a fanout.py run that failed: its refusal on stderr, else its last `[<run>] [<lane>] <id> <event>`
    line, else its last output line."""
    errs = [l.strip() for l in (r.stderr or '').splitlines() if l.strip()]
    events = re.findall(r'(?m)^\[fanout-[0-9a-f]+\] \[[^\]]*\] \S+ (.*)$', r.stdout or '')
    if errs and (r.returncode == 2 or not events):
        return errs[-1]
    if events:
        return events[-1]
    lines = [l.strip() for l in (r.stdout or '').splitlines() if l.strip()]
    return lines[-1] if lines else f'exit {r.returncode}'


HOST_ROOT = re.compile(r'(\.mcp\.json|AGENTS\.md|CLAUDE\.md|\.(claude|agents|codex)/.+)')  # T-0938: host-loaded at the root


def named_in(text, path):
    """True when text names path, or a folder of it below the top one (`.claude/skills/x` names .claude/skills/x/SKILL.md),
    as a whole path: not a part of a longer one."""
    parts = path.split('/')
    for i in range(len(parts), 1 if len(parts) > 2 else len(parts) - 1, -1):
        p = '/'.join(parts[:i])
        if re.search(r'(?<![\w./-])' + re.escape(p) + r'(?![\w-]|/[\w.-]|\.\w)', text):
            return True
    return False


SCOPE_LABEL = re.compile(r'^(\s*)(?:[-*]\s+)?\**(?:do|scope|files?|file scope)\**\s*:', re.I)


def scope_text(text, label=SCOPE_LABEL):
    """T-0983: the handoff's scope lines: a `Do:`, `Scope:` or `Files:` line with the lines nested under it, and the
    body of a `### Do` section. A Context, Repro or other line that only quotes a path is not one. With another label
    (T-1286) only the lines it matches, each with the lines nested under it."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        m = label.match(lines[i])
        h = label is SCOPE_LABEL and re.match(r'^#{2,6}\s+do\s*$', lines[i], re.I)
        if not (m or h):
            i += 1
            continue
        out.append(lines[i])
        i += 1
        while i < len(lines):
            l = lines[i]
            if h and re.match(r'^#{1,6}\s', l):
                break
            if m and l.strip() and len(l) - len(l.lstrip()) <= len(m.group(1)):
                break
            out.append(l)
            i += 1
    return '\n'.join(out)


def stray_root(tree, into, handoff):
    """T-0938: the new or changed host-loaded paths at the lane's root (HOST_ROOT), committed since it left into or
    uncommitted, that the ticket's handoff does not name; a role's generated .mcp.json or .claude/ files never land
    unasked."""
    mb = out(tree, 'merge-base', 'HEAD', f'refs/heads/{into}')
    paths = set(out(tree, 'diff', '--name-only', '--no-renames', '--diff-filter=d', mb, 'HEAD').splitlines()) if mb else set()
    for l in porcelain(tree):
        if 'D' not in l[:2]:
            paths.add(l[3:].split(' -> ')[-1].strip('"'))
    try:
        text = Path(handoff).read_text() if handoff else ''
    except OSError:
        text = ''
    text = scope_text(text)  # T-0983: only a scope line names a root path
    return sorted(p for p in paths if HOST_ROOT.fullmatch(p) and not named_in(text, p))


def finished(top, target):
    """The archive ref of a lane that finish (or any landed close) already removed, else None."""
    for e in archive_entries(top):
        b = e['branch']
        if (b == target or b.endswith('/' + target)) and not b.startswith('finish/') and e['reason'] != 'discarded':
            return e['ref']
    return None


def backup_log(top):
    return Path(top, out(top, 'rev-parse', '--git-common-dir') or '.git', 'sdlc-backup.log').resolve()


def failed_backup(top):
    """(exit code, log path) when the last background push ended nonzero (T-0802), else None: no log, a push still
    running (no `exit` line yet) and `exit 0` are all fine."""
    log = backup_log(top)
    try:
        last = log.read_text().rstrip().rsplit('\n', 1)[-1]
    except OSError:
        return None
    m = re.fullmatch(r'exit (\d+)', last)
    return (int(m.group(1)), log) if m and int(m.group(1)) else None


def push_backup(top, branch, backup, say):
    """The backup step: push refs/heads/<branch> to <remote>/<ref> only when backup names one, in a detached
    background process logging to <git common dir>/sdlc-backup.log (its last line `exit <code>` once the push ends), so
    finish never waits on the push (T-0800).
    Returns 1 when it stopped, else 0."""
    if not backup:
        say('backup: none (no --backup)')
        return 0
    remote, _, ref = backup.partition('/')
    dst = ref if ref.startswith('refs/') else f'refs/heads/{ref}'
    if not (remote and ref):
        say(f'backup: stopped: --backup {backup}: give <remote>/<ref>, as origin/backup-main; fix it, then rerun lanes.py '
            'finish: done steps are skipped')
        return 1
    log = backup_log(top)
    try:
        with open(log, 'w') as f:
            f.write(f'git push -q {remote} refs/heads/{branch}:{dst}\n')
            f.flush()
            # the last log line is `exit <code>` once the push ends
            subprocess.Popen(['sh', '-c', 'git push -q "$0" "$1"; echo "exit $?"', remote, f'refs/heads/{branch}:{dst}'],
                             cwd=str(top), stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as e:
        say(f'backup: stopped: {e}; fix it, then rerun lanes.py finish: done steps are skipped')
        return 1
    say(f'backup: pushing {branch} to {remote} {dst} in the background; log {log}')
    return 0


def agent_flags(agent_id, transcript):
    """(dispatch.py record flags, why) for one sub-agent (T-0800): with agent_id, its transcript found under the Claude
    projects folder (dispatch.find_subagent_transcript) unless transcript names it, plus --agent-id, --tool-uses and
    --duration-ms read from it; why is set when no transcript is found."""
    if not agent_id:
        return (['--transcript', transcript] if transcript else []), None
    import dispatch  # same scripts/ dir; local because dispatch imports lanes (and is heavy)
    import cost_estimate
    path = transcript or dispatch.find_subagent_transcript(agent_id)
    if not path:
        return [], f'no transcript agent-{agent_id}.jsonl under the Claude projects folder; pass its path'
    flags = ['--agent-id', agent_id, '--transcript', path]
    tools, ms = cost_estimate.transcript_activity(path) or (None, None)
    flags += ['--tool-uses', str(tools)] if tools is not None else []
    flags += ['--duration-ms', str(ms)] if ms is not None else []
    return flags, None


def finish(target, backup=None, transcript=None, verifier_transcript=None, cwd='.', say=print, solo_agent_id=None,
           verifier_agent_id=None, no_ticket=False, allow_root=False, force=False, approved=None):
    """Finish one lane end to end (see the docstring, finish); say prints each step's line. Returns the exit code, 1
    at least when the previous background backup push failed (T-0802): read before this run's own push rewrites the log."""
    prev = failed_backup(Ctx(cwd).top)
    rc = finish_steps(target, backup, transcript, verifier_transcript, cwd, say, solo_agent_id, verifier_agent_id, no_ticket, allow_root,
                      force, approved)
    if prev:
        say(f'backup: previous push failed (exit {prev[0]}), see {prev[1]}')
    return rc or (1 if prev else 0)


def finish_steps(target, backup, transcript, verifier_transcript, cwd, say, solo_agent_id, verifier_agent_id, no_ticket=False, allow_root=False,
                 force=False, approved=None):
    ctx = Ctx(cwd)
    top = ctx.top
    lanes = discover(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        ref = finished(top, str(target))
        if not ref:
            say(refusal['message'])
            return refusal['rc']
        if push_backup(top, ctx.main, backup, say):  # a rerun after the lane step still owes the backup
            return 1
        say(f'finish: {target} is already finished (archive {ref})')
        return 0
    name = d['lane']

    def stop(step, why):
        say(f'{step}: stopped: {why}; fix it, then rerun lanes.py finish {name}: done steps are skipped')
        return 1

    if not d['owner']:
        say(f'not a plugin lane: {d["path"]}')
        return 2
    if not d['exists']:
        return stop('lane', f'no tree at {d["path"]}')
    tree, b, into = Path(d['path']), d['branch'], d['into']
    if ctx.current and samepath(tree, ctx.current):
        return stop('lane', f'run finish from the main checkout {top}, not from the lane it removes')
    ids = [str(t) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))]
    if no_ticket:  # T-0872: a ticketless lane lands into its own into, main or not (a live lane --into <branch>)
        if ids:
            return stop('lane', f'--no-ticket takes a lane with no local ticket; the record lists {", ".join(ids)}')
        if not has_ref(top, f'refs/heads/{into}'):
            return stop('lane', f'the lane lands into {into}, which is no local branch')
        return finish_ticketless(ctx, lanes, d, stop, say, backup, verifier_agent_id, verifier_transcript, allow_root, force)
    if into != ctx.main:
        return stop('lane', f'the lane lands into {into}, not {ctx.main} (the branch of the main checkout {top})')
    if len(ids) != 1:
        return stop('lane', f'finish takes a lane with one local ticket; the record lists {ids or "none"}')
    tid = ids[0]
    try:
        ltdir = tickets.ticket_dir(tree / '.sdlc')
        slug, meta = next((s, m) for s, m in tickets.load(ltdir) if m.get('id') == tid)
    except (tickets.Fail, StopIteration):
        return stop('lane', f'no ticket {tid} under {tree / ".sdlc"}')
    folder, title = ltdir / slug, str(meta.get('title') or '')
    trel = ltdir.relative_to(tree)
    why = claims_stop(ctx, lanes, d, say, (trel / slug).as_posix())
    if why:
        return stop('claims', why)
    why = gate_stop(ctx, d, say)
    if why:
        return stop('gate', why)

    # 1. record: each pending verifier dispatch, then the solo (dispatch.py record prices its row once, T-0350)
    done = []
    rfolder = owner_root('records', tree).parent / folder.relative_to(tree)  # T-0752: the tree that owns the records
    rdir = order.records_dir(rfolder)
    pending = sorted(rdir.glob('*.dispatch.json')) + sorted(rdir.glob('step-*/*.dispatch.json')) if rdir.is_dir() else ()
    for df in pending:  # T-1002: a chain ticket's step verifiers dispatch from step-<n>/
        rec = read_json(df) or {}
        if rec.get('role') == 'verifier':
            att = read_json(rec.get('attempt_file') or '') or {}
            if att.get('status') not in ('running', 'limit-stopped'):
                continue
            aid, extra, why = verifier_agent_id, *agent_flags(verifier_agent_id, verifier_transcript)
        elif rec.get('role') == 'solo':
            aid, extra, why = solo_agent_id, *agent_flags(solo_agent_id, transcript)
        else:
            continue
        if why:
            return stop('record', f'{df.name}: {why}')
        r = script_run([str(HERE / 'dispatch.py'), 'record', *extra, str(df)], tree)
        if r.returncode:
            return stop('record', f'{df.name}: {script_why(r)}')
        done.append(f'{df.name} ({script_why(r)})')
        if aid and rec.get('role') == 'verifier' and rec.get('name'):  # T-0800: it leaves the prune queue (the stop is the factory's TaskStop); land queues the solo
            p = script_run([str(HERE / 'dispatch.py'), 'prune', '--root', top, '--done', rec['name']], top)
            if p.returncode:
                return stop('record', f'prune --done {rec["name"]}: {script_why(p)}')
            done[-1] += f'; pruned {rec["name"]}'
    say('record: ' + ('; '.join(done) or 'nothing pending'))

    # 2. verdict: the newest verifier result of the lane's records dir must pass, before anything is committed or merged;
    # a chain ticket (live step-<n>/ dirs) needs each step's newest verifier to pass, as tickets.py close does (T-1002)
    if tickets.live_steps(rfolder):
        sf = tickets.skips_path(rfolder)  # T-1004: a recorded verifier skip covers a step, as in tickets.py close
        vskips = [kv for role, kv in tickets.skip_entries(sf.read_text(encoding='utf-8') if sf.is_file() else '') if role == 'verifier']  # CHAIN-SKIP
        rows = tickets.gated_verifiers(rfolder, vskips)
        bad = [r for r in rows if r['verdict'] != 'pass' and not r['cover']]
        if bad:
            return stop('verdict', ', '.join(f"{r['label']} {r['verdict'] or 'no verifier result'}"
                                             + (f" ({os.path.basename(r['path'])})" if r['path'] else '') for r in bad)
                        + '; nothing merged')
        passes = [r['path'] for r in rows if r['verdict'] == 'pass']
        said = ('verdict: pass (' + ', '.join(f"{r['label']}/{os.path.basename(r['path'])}" if r['verdict'] == 'pass'
                                          else f"{r['label']} skipped" for r in rows) + ')')
    else:
        newest = order.newest(str(rfolder), 'verifier')
        verdict = results.checked_verdict(newest) if newest else None  # T-1228: a pass its own Criteria contradict is 'invalid'
        if verdict != 'pass':
            return stop('verdict', f'{verdict or "no verifier result"}' + (f' ({os.path.basename(newest)})' if newest else '') +
                        '; nothing merged')
        passes, said = [newest], f'verdict: pass ({os.path.basename(newest)})'
    why = moved_since(d, (trel / slug).as_posix(), passes) if ctx.cfg['write_areas'] else None  # PIN-FINISH
    if why:  # T-1287: a pass counts only for the commit it judged
        return stop('verdict', f'{why}; nothing committed or merged')
    say(said)
    why = loosened_stop(ctx, d, say, passes, rfolder, approved)
    if why:
        return stop('loosened', why)

    # 3. commit: the lane's uncommitted work as `<id>: <title>`, never a host-loaded root file its handoff does not name
    stray = stray_root(tree, into, folder / 'handoff.md')  # STRAY-ROOT
    if stray:
        return stop('scope', f'host-loaded root files the {tid} handoff does not name: {", ".join(stray)}; remove them '
                    'from the lane, or name each in the handoff; nothing committed or merged')
    moved = identity_block(ctx, d)  # FINISH-IDENTITY
    if moved:  # T-1278: a commit made here would not be on the lane's branch
        return stop('lane', f'{moved[1]}; nothing committed or merged')
    held = None if force else tree_block(ctx, str(tree), asked=True)  # FINISH-CHECK
    if held:  # T-1262: the lane step would stop on it after the merge
        return stop('lane', f'{held[1]}; nothing committed or merged (--force removes it with the lane)')
    if porcelain(tree):
        r = git(tree, 'add', '-A', '--', '.', ':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock',
                ':(exclude,glob)**/*.running')
        if r.returncode:
            return stop('commit', err(r))
        hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))  # MARKER-T-STAGED
        if hit:  # T-1186: the T-0872 guard, as finish --no-ticket runs it
            return stop('commit', f'conflict marker in {hit[1]} (staged): {hit[2]}; nothing committed')
        if git(tree, 'commit', '-q', '-m', f'{tid}: {title}').returncode:
            return stop('commit', 'git commit failed')
        say(f'commit: {out(tree, "rev-parse", "--short=7", "HEAD")} {tid}: {title}')
    else:
        say('commit: clean')

    # 4. land: fanout.py land into a per-lane integration branch (the merge, the generated-file handling, the record
    #    carry, the land_gate, the close), skipped when the branch is already in it or in main
    tip = out(top, 'rev-parse', '--verify', f'refs/heads/{b}^{{commit}}')
    if not tip:
        return stop('land', f'no branch {b}')
    integ = f'finish/{name}'
    ldir = ctx.root / 'finish' / name
    gate = land_gate(ctx)
    held = [git(top, 'merge-base', '--is-ancestor', x, y).returncode == 0 for x, y in (
        (tip, f'refs/heads/{into}'), (tip, f'refs/heads/{integ}'), (f'refs/heads/{into}', f'refs/heads/{integ}'))]
    if not held[0] and not (held[1] and held[2]):  # CHECKS-AGAIN: finish/<lane> with both was made after these checks
        why = main_checks(ctx, d, out(top, 'rev-parse', f'refs/heads/{into}'), tip, say, rfolder, approved)
        if why:
            return stop('gate files', why)
        if porcelain(tree):  # CHECKS-IN-PLACE: records kept in the ticket folder are tracked, so the approval lands with the lane
            if git(tree, 'add', '-A', '--', trel / slug).returncode or git(tree, 'commit', '-q', '-m', f'{tid}: approval').returncode:
                return stop('gate files', 'cannot commit the approval')
            tip = out(tree, 'rev-parse', 'HEAD')
    if held[0]:
        say(f'land: skipped ({b} is in {into})')
    elif has_ref(top, f'refs/heads/{integ}') and git(top, 'merge-base', '--is-ancestor', tip, f'refs/heads/{integ}').returncode == 0:
        say(f'land: skipped ({b} is in {integ})')
    else:
        # T-1186 (#521): a marker any lane commit added (a merge of main resolved with one) never reaches into
        log = git_text(top, 'log', '--reverse', '--cc', *DIFF_FLAGS, '--format=%x00%h %s', f'refs/heads/{into}..refs/heads/{b}')
        if log is None:
            return stop('land', f'cannot read the commits {into}..{b}; nothing merged')
        hit = diff_markers(log)  # MARKER-T-RANGE
        if hit:
            return stop('land', f'conflict marker in {hit[1]} at {hit[0]}: {hit[2]}; nothing merged')
        if ctx.cfg['write_areas'] and has_ref(top, f'refs/heads/{integ}'):  # LAND-FRESH
            line, why = fresh_land(ctx, name, integ)
            if why:
                return stop('land', why)
            say(line)
        argv = [str(HERE / 'fanout.py'), 'land', b, '--ticket', tid, '--integration', integ, '--lanes-dir', str(ldir),
                '--base', f'refs/heads/{into}', '--rewrite-refs']
        argv += ['--lane', 'solo'] if d['kind'] == 'solo' else []
        argv += ['--gate', gate, '--receipt'] if gate else []  # ONCE-RECEIPT
        r = script_run(argv, top)
        if r.returncode:
            return stop('land', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))  # LAND-RED
        say(f'land: merged {b} into {integ}' + (f' (gate: {gate})' if gate else ' (no land_gate)'))
        for line in claim_ref_left(r):  # the land closed the ticket
            say(line)

    # 5. settle: fast-forward main to the integration branch, then close its tree (fanout.py settle)
    if has_ref(top, f'refs/heads/{integ}'):
        # a rerun after into moved past the land: with no gate, settle cannot --forward, so finish merges into first
        if not gate and git(top, 'merge-base', '--is-ancestor', f'refs/heads/{into}', f'refs/heads/{integ}').returncode \
                and git(top, 'merge-base', '--is-ancestor', f'refs/heads/{integ}', f'refs/heads/{into}').returncode:
            why = forward(top, integ, into, ldir)
            if why:
                return stop('settle', why)
        argv = [str(HERE / 'fanout.py'), 'settle', integ] + (['--forward', '--gate', gate] if gate else [])
        if gate:  # T-1303: close may rename the ticket folder to .<slug>
            own = [f':(top,literal){(trel / n).as_posix()}' for n in (slug, f'.{slug}')]  # ONCE-FOLDER
            own += [f':(top,glob){g}' for g in ctx.cfg['lane_generated']]  # ONCE-GENERATED
            argv += [f'--records={p}' for p in own] + ['--notes-of', tid]  # ONCE-NOTES
        r = script_run(argv, top)
        if r.returncode:
            return stop('settle', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))  # SETTLE-RED
        if ldir.is_dir() and not any(under(w['path'], ldir) for w in worktrees(top)):
            shutil.rmtree(str(ldir), ignore_errors=True)
        shutil.rmtree(str(ctx.root / 'finish-checks' / name), ignore_errors=True)  # CHECKS-LOG: of an approved refusal
        for line in re.findall(r'(?m)^gate not run again: .*$', r.stdout):  # ONCE-SAID
            say(f'settle: {line}')
        say(f'settle: {into} at {out(top, "rev-parse", "--short=7", "HEAD")}')
    else:
        say(f'settle: skipped (no {integ})')

    # 6. close: the ticket in main, when the land did not (a merge made by hand, or a land stopped after its merge)
    mtdir = Path(top) / trel
    m = next((m for _, m in tickets.load(mtdir) if m.get('id') == tid), None) if mtdir.is_dir() else None
    if m is not None and m.get('status') in ('done', 'dropped'):
        say(f'close: skipped ({tid} is {m["status"]} in {into})')
    else:
        try:
            carry_records(folder, mtdir / slug)
        except OSError as e:
            return stop('close', f'cannot carry the records of {tid} into {top}: {e}')
        pre = porcelain(top)
        r = script_run([str(HERE / 'tickets.py'), '--root', '.sdlc', 'close', slug, '--rewrite-refs'], top)
        if r.returncode:
            return stop('close', script_why(r))
        sha = commit_new(top, pre, f'close {tid}')
        if sha is None:
            return stop('close', f'{tid} closed but the close commit failed: commit it as `close {tid}`')
        say(f'close: {tid} done' + (f' ({sha} close {tid})' if sha else ''))
        for line in claim_ref_left(r):
            say(line)

    # 7. lane: close_lane (landed by ancestry), then commit what its close wrote in main (the ticket's branch: line)
    pre = porcelain(top)
    r = close_lane(str(tree), cwd=top, force=force)
    if r['rc']:
        return stop('lane', r['message'].splitlines()[-1] if r['message'] else f'rc={r["rc"]}')
    sha = commit_new(top, pre, f'{tid}: lane {name} closed')
    if sha is None:
        return stop('lane', f'{name} closed but the commit failed: commit what it changed as `{tid}: lane {name} closed`')
    say('lane: ' + '; '.join(l for l in r['message'].splitlines() if l) + (f' ({sha} {tid}: lane {name} closed)' if sha else ''))

    # 8. backup: only with --backup, the one push, of main as it now stands
    if push_backup(top, into, backup, say):
        return 1
    say(f'finish: {name} done')
    return 0


def transcript_verdict(agent_id, transcript):
    """(verdict, why) of a verifier sub-agent (T-0821): its transcript's final message read as a verifier result, else
    the first existing file that message names; why is set when no transcript or no verdict is found."""
    import dispatch  # same scripts/ dir; local as in agent_flags
    import cost_estimate
    path = transcript or dispatch.find_subagent_transcript(agent_id)
    final = cost_estimate.transcript_final(path) if path else None
    if not final:
        return None, f'no final message in the transcript of agent {agent_id}; pass --verifier-transcript'
    with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as f:
        f.write(final[0])
    try:
        verdict = results.checked_verdict(f.name)  # T-1228: 'invalid', never None, stops the fallback
    finally:
        os.unlink(f.name)
    for tok in re.findall(r'\S+\.md\b', final[0]) if verdict is None else ():
        if os.path.isfile(tok):
            verdict = results.checked_verdict(tok)
            break
    return verdict, None if verdict else f'no verifier verdict in the final message of agent {agent_id}'


def nothing_left(ctx, d):
    """True when lane d has nothing to land: a clean tree and its branch in into."""
    b, into = d['branch'], d['into'] or ctx.main
    return not porcelain(d['path']) and bool(b) and \
        git(ctx.top, 'merge-base', '--is-ancestor', f'refs/heads/{b}', f'refs/heads/{into}').returncode == 0


def land_gate(ctx):
    """The land_gate: command or None. With write_areas: on `none` is no command but the choice to land untested (T-1288)."""
    gate = ctx.cfg['land_gate']
    return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate  # LAND-NONE


GATE_FILES = 'gate files: '  # T-1298: how the approval line of main_checks starts, beside those of loosened_stop


def main_checks(ctx, d, start, ref, say, folder=None, approved=None):
    """T-1298: why finish may not land lane d, or None. When the lane changes, deletes or renames a gate_files: file, land_gate: runs on the
    merged code with each such file as into has it, in a tree of its own that is always removed. start is into's commit, which ref (the
    lane's) is merged into here as a land does; or with ref None the merge itself. No receipt is read or written: the normal gate still runs.
    A red run stops until approved ("<who: why>"), which goes into the skips.md of the ticket's records dir (folder). An approval that
    already covers loosened checks does not cover a refusal nobody was shown, so that one stops once more."""
    gate, globs = land_gate(ctx), ctx.cfg['gate_files']
    if not (gate and globs):
        return None
    import fanout  # same scripts/ dir; local because fanout imports lanes
    top, into, home = ctx.top, d['into'], ctx.root / 'finish-checks' / d['lane']
    tree, log, shown = home / 'tree', home / 'gate.log', home / 'refused'  # shown: the lane content whose refusal was printed
    skips, others = None, []
    if folder:
        skips, mark = Path(order.records_dir(folder, create=True)) / 'skips.md', f'{loosened.APPROVED}{approved}: '
        others = [x[len(mark):] for x in loosened.kept(skips) if x.startswith(mark) and not x.startswith(mark + GATE_FILES)]
        loosened.keep(skips, approved, others)  # CHECKS-STALE

    def drop():
        git(top, 'worktree', 'remove', '--force', '--force', str(tree))  # twice: one stopped while git made it is locked
        shutil.rmtree(str(tree), ignore_errors=True)

    drop()  # CHECKS-LEFT
    home.mkdir(parents=True, exist_ok=True)
    try:
        r = git(top, 'worktree', 'add', '-q', '--detach', str(tree), start)
        if r.returncode:
            return f'cannot make {tree}: {err(r)}'
        if ref:
            m = fanout.merge_generated(tree, ref, tree / '.sdlc', union=tickets.merge_union_globs(tree / '.sdlc'))  # CHECKS-UNION
            if m not in (None, 'up to date'):  # CHECKS-CONFLICT
                return f'merging {d["branch"]} into {into}: {m[0]}: {m[1]}'
            r = git(tree, 'commit', '-q', '--no-verify', '-m', f'Merge {d["branch"]}') if m is None else r
            if r.returncode:
                return f'merging {d["branch"]} into {into}: {err(r)}'
        base = start if ref else out(tree, 'rev-parse', 'HEAD^1')
        r = git(tree, 'diff', '-z', '--name-only', '--no-renames', '--diff-filter=a', base, 'HEAD', '--', *(':(top,glob)' + g for g in globs))
        if r.returncode:
            return f'cannot compare the gate_files: of {into} with the merged code: {err(r)}'
        files = [x for x in r.stdout.split('\0') if x]
        if not files:  # CHECKS-NONE
            shutil.rmtree(str(home), ignore_errors=True)
            return None
        names, state = ', '.join(files), out(top, 'rev-parse', f'{ref or start}^{{tree}}')
        seen = shown.is_file() and shown.read_text(encoding='utf-8') == state  # CHECKS-STATE
        if not (approved and seen):  # CHECKS-SEEN
            r = git(tree, '--literal-pathspecs', 'checkout', base, '--', *files)  # CHECKS-MAIN
            r = r if r.returncode else git(tree, 'commit', '-q', '--no-verify', '--allow-empty', '--amend', '--no-edit')
            if r.returncode:
                return f'cannot put {names} back as {into} has them: {err(r)}'
            say(f'gate files: the lane changes {names}; first the land gate with them as {into} has them')
            rc = fanout.run_logged(fanout.gate_argv({'gate_lock': not fanout.gate_slots_off()}, argparse.Namespace(name=d['lane']),
                                                    argparse.Namespace(id='gate_files'), gate), str(tree), fanout.ENV, log, 'gate-files')
            text = fanout.log_tail(log)
            waited = fanout.gate_timeout(rc, text)
            if waited:  # CHECKS-WAITED
                return f'the land gate waited {waited} s for a slot and did not run'
            empty, rc = fanout.gate_decision(rc, text, gate)  # CHECKS-EMPTY
            if not rc:
                shutil.rmtree(str(home), ignore_errors=True)
                say(f"gate files: {into}'s own checks pass")
                return None
            say(f"gate files: {into}'s own checks refused the change: {gate} " + ('ran no tests' if empty else f'rc={rc}')
                + f' with {names} as {into} has {"it" if len(files) == 1 else "them"} (log {log}): {fanout.gate_fail_line(text).removeprefix("[gate-files] ")}')
            if not approved or others:  # CHECKS-STOP
                shown.write_text(state, encoding='utf-8')
                return (f"{into}'s own checks refused the change to {names}; {into} did not move. Fix the lane, or "
                        + ('when they cannot judge it (a script they run was renamed), show a person the line above and add --approved "<who: why>" '
                           'to this finish' if folder else 'land it with a ticket, where a person can approve it')
                        + (f' again: the approval by {approved} was for the loosened checks' if others else ''))
        loosened.keep(skips, approved, [*others, f"{GATE_FILES}{names}: {into}'s own checks refused the change"])  # CHECKS-KEEP
        say(f'gate files: approved by {approved}; the normal land gate decides')
        return None
    finally:
        drop()  # CHECKS-DROP


def gate_stop(ctx, d, say):
    """T-1288: why finish may not land lane d with write_areas: on, or None: .sdlc/config has no land_gate: line, so nothing would
    test the merged code. `land_gate: none` lands, and says so."""
    if not ctx.cfg['write_areas'] or nothing_left(ctx, d):  # LAND-REQUIRED
        return None
    if not ctx.cfg['land_gate']:
        return ('write_areas: on needs a land gate, the tests to run on the merged code; add the line `land_gate: <command>` to '
                '.sdlc/config, or `land_gate: none` to land without testing it; nothing committed or merged')
    if not land_gate(ctx):
        say('gate: land_gate: none, so the merged code is not tested')
    return None


def loosened_stop(ctx, d, say, passes, folder, approved):
    """T-1297: why finish may not land lane d with write_areas: on, or None: a passing verifier result (passes) says nothing under
    ## Loosened checks, or it or loosened.signs names a loosened check, each said first, and approved ("<who: why>") is not given.
    The approval and its lines go into the skips.md of the ticket's records dir, which tickets.py close reads. A lane with nothing left to
    land is not checked."""
    if not ctx.cfg['write_areas'] or nothing_left(ctx, d):  # LOOSE-ON
        return None
    told = {p: results.loosened_checks(p) for p in passes}
    silent = [os.path.relpath(p, order.records_dir(folder)) for p, lines in told.items() if lines is None]
    if silent:  # LOOSE-SILENT
        return (f'{", ".join(silent)} has no `## {results.LOOSENED}` section, or an empty one; ask that verifier for it (None, or one line per loosened '
                'check), or verify again with a new dispatch.py prepare verifier; nothing committed or merged')
    lines = [re.sub(r'^[-*]\s+', '', x) for got in told.values() for x in got]  # LOOSE-TOLD
    try:
        base = out(ctx.top, 'merge-base', f'refs/heads/{d["into"]}', f'refs/heads/{d["branch"]}')
        lines += [x for _, x in loosened.signs(ctx.top, base, snapshot(d['path'])[1])]  # LOOSE-SIGNS
        for x in lines:
            say(f'loosened: {x}')
        if lines and not approved:  # LOOSE-STOP
            return (f'{d["lane"]} loosens a check, and a person approves that: show them the lines above, then add --approved "<who: why>" '
                    'to this finish; nothing committed or merged')
        loosened.keep(Path(order.records_dir(folder, create=True)) / 'skips.md', approved, lines)
    except (LaneError, ValueError, OSError) as e:  # LOOSE-READ
        return f'cannot tell whether the lane loosens a check: {e}; nothing committed or merged'
    if lines:
        say(f'loosened: approved by {approved}')
    return None


def fresh_land(ctx, name, integ):
    """T-1288: with write_areas: on, retire a finish/<lane> an earlier stopped finish left without the lane's present tip: its merge
    of the old tip closed the ticket there, so the fixed lane could not land into it. An archive ref keeps it. (line or None, why
    it stopped or None)."""
    wt = next((w['path'] for w in worktrees(ctx.top) if w['branch'] == integ), None)
    if wt and out(wt, 'status', '--porcelain', '--untracked-files=no'):  # LAND-EDITED
        return None, f'{wt} has uncommitted changes and lacks the present {name}: move them to the lane or discard them'
    r = close_lane(wt or integ, discard=True, cwd=ctx.top, force=True)
    if r['rc']:
        return None, f'cannot retire {integ} of the earlier run: {r["message"]}'
    return f'land: {integ} of the earlier run lacks the present {name}, so its merge starts again (the old one: {r["archive"]})', None


def red_gate(r, into, ldir):
    """T-1288: what to say when the land gate failed on the merged code in a fanout.py land or settle run, else None."""
    red = re.findall(r'(?m)^(?:\[fanout-[0-9a-f]+\] \[[^\]]*\] \S+ )?(red: .*)$', r.stdout or '')
    logs = '' if not red or '(log ' in red[-1] else f' (logs in {ldir / "logs"})'
    return (f'the merged code fails the land gate: {red[-1]}{logs}; {into} did not move. Merge {into} into the lane to see it there, fix it, '
            'and have the lane verified again') if red else None


def claims_stop(ctx, lanes, d, say, folder=None):
    """T-0875: finish's claims step, before anything is recorded, committed or merged: the refusal text when the lane
    changes a path another open lane owns (each `owned by` line said first), else None after saying the append warnings.
    With write_areas: on (T-1288) also when it changes a path its own claims do not cover (folder is its ticket's, lane-relative).
    A lane with nothing left to land (clean, its branch in into: a rerun after the land) is not checked."""
    if nothing_left(ctx, d):
        return None
    try:
        owned, append = claim_lines(ctx, lanes, d)
        loose = unclaimed(ctx, lanes, d, folder) if ctx.cfg['write_areas'] else []  # LAND-SETTING
    except (LaneError, tickets.Fail, OSError) as e:
        return f'{e}; nothing committed or merged'
    for line in owned + append:
        say(line)
    if owned:
        return f'{d["lane"]} changes a path another lane owns; nothing committed or merged'
    for p in loose:
        say(f'not claimed: {p}')
    if loose:  # LAND-CLAIM
        return (f'{d["lane"]} changes {len(loose)} file{"s" if len(loose) > 1 else ""} it did not claim; claim with `lanes.py claim '
                f'{shlex.join([d["lane"], *loose])}` (--append for one it only adds lines to), or take the change out of the lane; '
                'nothing committed or merged')
    say('claims: ' + ('append warnings only' if append else 'no path another lane claims'))
    return None


def finish_ticketless(ctx, lanes, d, stop, say, backup, verifier_agent_id, verifier_transcript, allow_root=False, force=False):
    """finish --no-ticket (T-0821): a lane with no local ticket (a live session's lane) lands behind the land gate with
    no record, verdict or ticket close. A lane touching a hash_bound: path stops unless --verifier-agent-id names a
    verifier whose verdict is pass. Steps: commit (refused when the staged change adds a conflict marker), land (refused
    when a commit in into..branch added one; merge into a detached scratch tree at into, lane_generated: conflicts
    regenerated by lane_regenerate:, run the gate there), settle (fast-forward into in the tree holding it, else
    update-ref), after-land (lane_after_land:), lane (close_lane), backup; a rerun skips the done steps (T-0872)."""
    import steps  # same scripts/ dir; local because steps is heavy
    top, tree, b, into, name = ctx.top, Path(d['path']), d['branch'], d['into'], d['lane']
    base = out(top, 'merge-base', f'refs/heads/{into}', f'refs/heads/{b}')
    if not base:
        return stop('lane', f'no merge base of {b} and {into}')
    why = claims_stop(ctx, lanes, d, say)
    if why:
        return stop('claims', why)
    why = gate_stop(ctx, d, say)
    if why:
        return stop('gate', why)
    try:
        hits = steps.declared_hits(str(tree), tickets.hash_bound_globs(Path(top) / '.sdlc'), base, untracked=True)
    except ValueError as e:
        return stop('verdict', f'cannot read the hash_bound paths: {e}')
    if hits:
        if not verifier_agent_id:
            return stop('verdict', f'the lane touches hash_bound paths {", ".join(hits)}; land it with a pass verdict '
                                   f'(--verifier-agent-id ID); nothing merged')
        verdict, why = transcript_verdict(verifier_agent_id, verifier_transcript)
        if verdict != 'pass':
            return stop('verdict', f'{why or verdict} (hash_bound paths {", ".join(hits)}); nothing merged')
        say(f'verdict: pass (agent {verifier_agent_id}, hash_bound paths {", ".join(hits)})')
    else:
        say('verdict: none needed (no ticket, no hash_bound path)')

    # T-0942: no handoff can name a host-loaded root file here, so it lands only on purpose (--allow-root)
    stray = [] if allow_root else stray_root(tree, into, None)  # STRAY-ROOT-NT
    if stray:
        return stop('scope', f'host-loaded root files with no ticket handoff to name them: {", ".join(stray)}; remove them '
                    'from the lane, or land them on purpose with --allow-root; nothing committed or merged')

    moved = identity_block(ctx, d)  # FINISH-IDENTITY-NT
    if moved:  # T-1278: a commit made here would not be on the lane's branch
        return stop('lane', f'{moved[1]}; nothing committed or merged')
    held = None if force else tree_block(ctx, str(tree), asked=True)  # FINISH-CHECK-NT
    if held:  # T-1262: the lane step would stop on it after the merge
        return stop('lane', f'{held[1]}; nothing committed or merged (--force removes it with the lane)')
    if porcelain(tree):
        r = git(tree, 'add', '-A', '--', '.', ':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock',
                ':(exclude,glob)**/*.running')
        if r.returncode:
            return stop('commit', err(r))
        hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))  # MARKER-STAGED
        if hit:
            return stop('commit', f'conflict marker in {hit[1]} (staged): {hit[2]}; nothing committed')
        if git(tree, 'commit', '-q', '-m', f'lane {name}').returncode:
            return stop('commit', 'git commit failed')
        say(f'commit: {out(tree, "rev-parse", "--short=7", "HEAD")} lane {name}')
    else:
        say('commit: clean')

    tip = out(top, 'rev-parse', '--verify', f'refs/heads/{b}^{{commit}}')
    gate = land_gate(ctx)
    landed_tree, after_rc = None, 0
    if git(top, 'merge-base', '--is-ancestor', tip, f'refs/heads/{into}').returncode == 0:
        say(f'land: skipped ({b} is in {into})')
    else:
        # T-0872 (#92): a marker any lane commit added (a rebase or merge continued over one) never reaches into
        log = git_text(top, 'log', '--reverse', '--cc', *DIFF_FLAGS, '--format=%x00%h %s', f'refs/heads/{into}..refs/heads/{b}')
        if log is None:
            return stop('land', f'cannot read the commits {into}..{b}; nothing merged')
        hit = diff_markers(log)  # MARKER-RANGE
        if hit:
            return stop('land', f'conflict marker in {hit[1]} at {hit[0]}: {hit[2]}; nothing merged')
        scratch = ctx.root / 'finish' / name
        if scratch.exists():
            git(top, 'worktree', 'remove', '--force', str(scratch))
            shutil.rmtree(str(scratch), ignore_errors=True)
        scratch.parent.mkdir(parents=True, exist_ok=True)
        r = git(top, 'worktree', 'add', '-q', '--detach', str(scratch), f'refs/heads/{into}')
        if r.returncode:
            return stop('land', err(r))

        def drop():
            git(top, 'worktree', 'remove', '--force', str(scratch))
            shutil.rmtree(str(scratch), ignore_errors=True)

        r = git(scratch, 'merge', '--no-ff', '-q', '-m', f'Merge lane {name}', f'refs/heads/{b}')
        if r.returncode:
            why = resolve_generated(ctx, scratch, f'Merge lane {name}', err(r), say)
            if why:
                drop()
                return stop('land', f'merging {b} into {into} failed: {why}')
        why = main_checks(ctx, d, out(scratch, 'rev-parse', 'HEAD'), None, say)  # CHECKS-NT
        if why:
            drop()
            return stop('gate files', f'{why}; nothing merged')
        got = gate_receipt.reuse(scratch, [gate]) if gate else None
        if got:  # REUSE-FINISH
            note = gate_receipt.flaky_note(got)
            say(f"land: gate reused: {gate} (receipt {got['receipt']}, log {got['log']})" + (f': {note}' if note else ''))  # FLAKY-FINISH
        elif gate:
            cmd = ['bash', '-c', gate]
            try:
                slots = int(os.environ.get('SDLC_GATE_SLOTS') or 1)
            except ValueError:
                slots = 1
            if slots >= 1:
                cmd = [sys.executable, str(HERE / 'gate_lock.py'), 'run', '--nice', '--'] + cmd
            g = subprocess.run(cmd, cwd=str(scratch), capture_output=True, text=True)
            if g.returncode:
                drop()
                tail = (g.stdout + g.stderr).strip().splitlines()[-1:] or ['']
                return stop('land', f'land gate red (exit {g.returncode}): {tail[0]}; nothing merged')
        merged = out(scratch, 'rev-parse', 'HEAD')
        drop()
        landed_tree, why = advance(top, into, merged)  # T-0872: into's own tree, so a live lane --into <b> lands too
        if why:
            return stop('settle', f'{into} cannot fast-forward to the gated merge {merged[:7]}: {why}')
        say(f'land: merged {b} into {into}' + (f' (gate: {gate})' if gate else ' (no land_gate)'))
        say(f'settle: {into} at {out(top, "rev-parse", "--short=7", f"refs/heads/{into}")}')
        if ctx.cfg['lane_after_land']:
            if landed_tree:
                after_rc = after_land(ctx.cfg['lane_after_land'], landed_tree, say)
            else:
                say(f'after-land: skipped (no worktree has {into} checked out)')

    pre = porcelain(top)
    r = close_lane(str(tree), cwd=top, force=force)
    if r['rc']:
        return stop('lane', r['message'].splitlines()[-1] if r['message'] else f'rc={r["rc"]}')
    sha = commit_new(top, pre, f'lane {name} closed')
    if sha is None:
        return stop('lane', f'{name} closed but the commit failed: commit what it changed as `lane {name} closed`')
    say('lane: ' + '; '.join(l for l in r['message'].splitlines() if l) + (f' ({sha} lane {name} closed)' if sha else ''))
    if push_backup(top, into, backup, say):
        return 1
    if after_rc:  # T-0872: the landing is kept; the after-land command is the user's to fix and rerun
        say(f'finish: {name} landed and closed, but lane_after_land failed; rerun that command in {landed_tree}')
        return 1
    say(f'finish: {name} done')
    return 0


DIFF_FLAGS = ('-p', '-U0', '--no-color', '--no-ext-diff', '--no-textconv')


def git_text(cwd, *args):
    """git output decoded with errors replaced (a diff may hold any bytes), or None when git fails."""
    r = subprocess.run(['git', '-c', 'core.quotePath=false', *args], cwd=str(cwd), capture_output=True, text=True,
                       errors='replace')
    return r.stdout if r.returncode == 0 else None


def diff_markers(text):
    """T-0872 (#92): (commit, path, line) of the first conflict-marker line (MARKER_RE: a `<<<<<<< ` or `>>>>>>> ` line,
    with `++` in a combined diff) a git diff or `git log --format=%x00%h %s -p` output adds; commit is `<sha7> <subject>`
    from the log's NUL-led line, '' for a plain diff. None when there is none or text is None. A bare `=======` alone is
    not a marker (a setext heading)."""
    commit, path, head = '', '', False
    for line in (text or '').splitlines():
        if line.startswith('\x00'):
            commit, path, head = line[1:].strip(), '', False
        elif line.startswith('diff '):
            head, path = True, line.split(' ')[-1]
        elif head and line.startswith('+++ '):
            p = line[4:].strip('"')
            path = p[2:] if p.startswith('b/') else p
        elif line.startswith('@@'):
            head = False
        elif not head and MARKER_RE.match(line):
            return commit, path, line.lstrip('+')[:60]
    return None


def resolve_generated(ctx, scratch, msg, why, say):
    """T-0872 (#92): after a conflicted scratch merge, when lane_regenerate: is set and every conflicted path matches a
    lane_generated: glob (a git :(top,glob) pathspec): take into's side of each (ours in the scratch tree; removed when
    into lacks it), run lane_regenerate through the shell in the scratch tree, stage every path the globs match, re-run
    the marker guard and commit the merge as msg. Returns None once committed, else why it stopped (why unchanged when
    neither key is set, so such a repo stops as before)."""
    globs, cmd = ctx.cfg['lane_generated'], ctx.cfg['lane_regenerate']
    if not (globs or cmd):
        return why
    conflicted = (out(scratch, 'diff', '--name-only', '--diff-filter=U') or '').splitlines()
    if not conflicted:
        return why
    specs = ['--'] + [':(top,glob)' + g for g in globs]
    gen = set((out(scratch, 'diff', '--name-only', '--diff-filter=U', *specs) or '').splitlines()) if globs else set()
    other = [p for p in conflicted if p not in gen]
    if other:
        return f'conflict in {other[0]} (not a lane_generated: path); nothing merged'
    if not cmd:
        return f'conflict in generated {conflicted[0]} and no lane_regenerate: line; nothing merged'
    for p in conflicted:
        took = git(scratch, 'checkout', '--ours', '--', p) if git(scratch, 'cat-file', '-e', f'HEAD:{p}').returncode == 0 \
            else git(scratch, 'rm', '-q', '-f', '--', p)
        if took.returncode:
            return f'cannot take {p} from into: {err(took)}; nothing merged'
    try:
        g = subprocess.run(cmd, shell=True, cwd=str(scratch), capture_output=True, text=True, errors='replace',
                           stdin=subprocess.DEVNULL)
        rc, tail = g.returncode, ((g.stdout + g.stderr).strip().splitlines() or [''])[-1]
    except OSError as e:
        rc, tail = 127, str(e)
    if rc:
        return f'lane_regenerate failed rc={rc} ({cmd}): {tail}; nothing merged'
    listed = git(scratch, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', *specs)
    paths = sorted({x for x in listed.stdout.split('\0') if x}) if not listed.returncode else None
    r = git(scratch, 'add', '-A', '--', *paths) if paths else listed  # by path: an unmatched glob must not fail the add
    if paths is None or r.returncode:
        return f'cannot stage the regenerated paths: {err(r)}; nothing merged'
    left = out(scratch, 'diff', '--name-only', '--diff-filter=U')
    if left:
        return f'{left.splitlines()[0]} is still conflicted after lane_regenerate; nothing merged'
    hit = diff_markers(git_text(scratch, 'diff', '--cached', *DIFF_FLAGS))
    if hit:
        return f'conflict marker in {hit[1]} after lane_regenerate: {hit[2]}; nothing merged'
    r = git(scratch, 'commit', '-q', '-m', msg)
    if r.returncode:
        return f'cannot commit the regenerated merge: {err(r)}; nothing merged'
    say(f'land: regenerated {", ".join(conflicted)} ({cmd})')
    return None


def advance(top, into, new):
    """T-0872: fast-forward refs/heads/<into> to new: merge --ff-only in the worktree that has into checked out (the main
    checkout for main), else update-ref from its old sha. Returns (that worktree or None, why it failed or None)."""
    holder = next((w['path'] for w in worktrees(top) if w['branch'] == into and not w['bare']), None)
    if holder:
        r = git(holder, 'merge', '--ff-only', '-q', new)
        return holder, (err(r) if r.returncode else None)
    old = out(top, 'rev-parse', '--verify', f'refs/heads/{into}')
    if not old or git(top, 'merge-base', '--is-ancestor', old, new).returncode:
        return None, f'{new[:7]} is not a fast-forward of {into}'
    r = git(top, 'update-ref', f'refs/heads/{into}', new, old)
    return None, (err(r) if r.returncode else None)


def after_land(cmds, cwd, say):
    """T-0872 (#92): each lane_after_land: command through the shell in cwd, in order; prints `after-land: ok (<cmd>)`,
    or `after-land: failed rc=<n> (<cmd>)` and its last output line, and the first failure stops the rest. Returns that
    rc, else 0."""
    for cmd in cmds:
        try:
            g = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True, errors='replace',
                               stdin=subprocess.DEVNULL)
            rc, tail = g.returncode, ((g.stdout + g.stderr).strip().splitlines() or [''])[-1]
        except OSError as e:
            rc, tail = 127, str(e)
        if rc:
            say(f'after-land: failed rc={rc} ({cmd})' + (f'\nafter-land: {tail}' if tail else ''))
            return rc
        say(f'after-land: ok ({cmd})')
    return 0


# ---- open -------------------------------------------------------------------------------------------------

def claim(rootp, tid):
    """('local', title) | ('external', directive) | ('refuse', message) by the 8.1 claim rule."""
    if LOCAL_ID.fullmatch(tid) and rootp.is_dir():
        try:
            metas = tickets.load(tickets.ticket_dir(rootp))
        except tickets.Fail as e:
            return 'refuse', str(e)
        for _, meta in metas:
            if meta.get('id') == tid:
                cb = meta.get('claimed_by')
                if not (' '.join(cb) if isinstance(cb, list) else str(cb or '')).strip():
                    return 'refuse', f'ticket {tid} not claimed: set claimed_by: first'
                return 'local', str(meta.get('title') or '')
        return 'refuse', f'no ticket {tid}'
    return 'external', f'claim {tid} in its tracker (assignee) before work; not checked here'


def pr_upstream(ctx):
    """The upstream main tracks when the repo lands through it (T-0609, a PR repo), else None: no upstream, or a
    `lane_landing: local` config line (T-0804: finish lands into main locally, so open commits there)."""
    if ctx.cfg['lane_landing'] == 'local':
        return None
    return out(ctx.top, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', f'{ctx.main}@{{upstream}}')


def claim_tickets(ids, root='.sdlc', by=None, cwd='.'):
    """T-0800: open --claim: tickets.py claim each local ticket id in the main checkout and commit what the claims
    changed there as `claim <ids>`; a ticket already claimed keeps its holder. Not committed when main tracks an upstream
    (T-0609) and no `lane_landing: local` line says the repo lands locally (T-0804). Returns result(rc, message)."""
    ctx = Ctx(cwd)
    top, rootp, lines, done = ctx.top, Path(ctx.top, root), [], []
    pre = porcelain(top)
    for t in ids:
        if not LOCAL_ID.fullmatch(t):
            continue
        if claim(rootp, t)[0] == 'local':
            lines.append(f'claim: {t} already claimed')
            continue
        r = script_run([str(HERE / 'tickets.py'), '--root', root, 'claim', t] + (['--by', by] if by else []), top)
        if r.returncode:
            return result(1, '\n'.join(lines + [f'claim: stopped: {t}: {script_why(r)}; no lane opened']))
        done.append(t)
        lines.append(f'claim: {t} claimed')
    if done:
        msg = 'claim ' + ' '.join(done)
        upstream = pr_upstream(ctx)
        sha = None if upstream else commit_new(top, pre, msg)
        lines.append(f'claim: committed {sha} {msg}' if sha else
                     f'claim: not committed: {ctx.main} tracks {upstream}' if upstream else f'claim: not committed: commit it as `{msg}`')
    return result(0, '\n'.join(lines), claimed=done)


def unclaim_tickets(ids, root='.sdlc', cwd='.'):
    """T-1286: undo claim_tickets for the ids it claimed when their open made no lane: tickets.py release each, and commit
    it as `release <ids>` where the claim was committed. Returns the lines to print."""
    ctx = Ctx(cwd)
    pre, lines, done = porcelain(ctx.top), [], []
    for t in ids:
        r = script_run([str(HERE / 'tickets.py'), '--root', root, 'release', t], ctx.top)
        lines.append(f'claim: {t} not released: {script_why(r)}; run tickets.py release {t}' if r.returncode else
                     f'claim: {t} released, status ready: no lane opened')
        done += [] if r.returncode else [t]
    if done and not pr_upstream(ctx):
        msg = 'release ' + ' '.join(done)
        sha = commit_new(ctx.top, pre, msg)
        lines.append(f'claim: committed {sha} {msg}' if sha else f'claim: not committed: commit it as `{msg}`')
    return lines


def name_refusal(ctx, branch, tree):
    top = ctx.top
    if git(top, 'check-ref-format', '--branch', branch).returncode:
        return f'not a valid branch name: {branch}'
    full = 'refs/heads/' + branch
    for r in (out(top, 'for-each-ref', '--format=%(refname)', 'refs/heads') or '').splitlines():
        if r == full:
            return f'branch {branch} exists'
        if full.startswith(r + '/'):
            return f'branch {branch} clashes with {r}: rename the flat branch {r[len("refs/heads/"):]} first'
        if r.startswith(full + '/'):
            return f'branch {branch} clashes with {r}: a flat {branch} cannot sit beside it; pick another name'
    if (tree / 'merge.lock').exists():
        return f'{tree} is a lanes dir'
    if os.path.lexists(tree):  # a dangling symlink too
        return f'tree {tree} exists'
    return None


def pick_port(ctx, lanes):
    lo, hi = ctx.cfg['lane_ports']
    held = {int(d['port']) for d in lanes if d['owner'] and isinstance(d['port'], int)}
    for p in range(lo, hi + 1):
        if p not in held and port_free(p):
            return p
    return None


def add_exclude(common, entry=RECORD):
    path = Path(common) / 'info' / 'exclude'
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding='utf-8') if path.is_file() else ''
    if not any(l.strip() in (entry, '/' + entry) for l in text.splitlines()):
        path.write_text(text + ('' if not text or text.endswith('\n') else '\n') + entry + '\n', encoding='utf-8')


def write_record(tree, rec):
    (Path(tree) / RECORD).write_text(json.dumps({k: rec.get(k) for k in FIELDS}) + '\n', encoding='utf-8')


def ticket_title(rootp, tid):
    """The title of local ticket tid under rootp, or '' when it is not readable."""
    try:
        metas = tickets.load(tickets.ticket_dir(rootp))
    except (tickets.Fail, OSError):
        return ''
    return next((str(m.get('title') or '') for _, m in metas if m.get('id') == tid), '')


def lock_reason(rootp, ids, agent=None):
    """`<holder> <ids>`: the holder is refs/sdlc/claims/<first local id> (T-0588), else that ticket's claimed_by:, with
    the trailing date dropped; else tickets.claim_by from the environment (<host>:<session>); else unknown."""
    holder = claim_holder(rootp, ids) or agent or TICKETS.claim_by('', os.environ) or 'unknown'
    return ' '.join([holder] + list(ids))


def record_tree(ctx, tree, root, ids):
    """T-0680: (tree, note) for the lane record: the tree that owns the branch: line of lane tree (wtroot.owner_tree,
    T-0752: the worktree holding its into branch) when it is not the main checkout and its root holds every local
    ticket in ids, else the main checkout with note saying why (None when no other tree owns it)."""
    wt = wtroot.owner_tree('branch', None, tree)
    if wt is None or os.path.realpath(str(wt)) == os.path.realpath(str(ctx.top)):
        return ctx.top, None
    rel = os.path.relpath(os.path.realpath(str(wt)), os.path.realpath(str(ctx.top)))
    want = [t for t in ids if LOCAL_ID.fullmatch(t)]
    try:
        have = {m.get('id') for _, m in TICKETS.load(TICKETS.ticket_dir(wt / root))} if (wt / root).is_dir() else set()
    except TICKETS.Fail:
        have = set()
    missing = [t for t in want if t not in have]
    if missing:
        return ctx.top, f'recorded in the main checkout: {", ".join(missing)} not in {rel}/{root}'
    return wt, None


def integration_lock(top, tree):
    """T-0725: the fanout.MergeLock a land holds over the integration branch checked out in tree: <tree parent>/merge.lock
    for a fanout integration tree, else the default lanes dir's (fanout.resolve_lanes_dir); a null context where land
    refuses that dir."""
    import fanout  # same scripts/ dir; local because fanout imports lanes
    ldir = Path(tree).parent
    if not (ldir / 'merge.lock').is_file():
        top = Path(top).resolve()
        try:
            ldir = fanout.resolve_lanes_dir(argparse.Namespace(lanes_dir=None), top, top)
        except fanout.Refuse:
            return contextlib.nullcontext()
    ldir.mkdir(parents=True, exist_ok=True)
    return fanout.MergeLock(ldir / 'merge.lock')


def merge_tickets(single, csv):
    """T-0691: --ticket ids then the ids of each --tickets T-1,T-2, in order, duplicates dropped."""
    out = []
    for t in list(single or ()) + [x.strip() for c in (csv or ()) for x in c.split(',')]:  # TICKETS-CSV
        if t and t not in out:
            out.append(t)
    return out


def merge_skips(old, new):
    """T-1015: skips.md text old with each list line of new that old lacks, appended under the same ## heading
    (after that section's last non-blank line), a new section at the end when old has none. Other lines of old are kept."""
    lines = old.splitlines()
    have = {x.strip() for x in lines}
    head = None
    for x in new.splitlines():
        if x.startswith('## '):
            head = x.rstrip()
            continue
        if not x.startswith('- ') or x.strip() in have:
            continue
        have.add(x.strip())
        bare = [y.rstrip() for y in lines]
        start = next((i for i, y in enumerate(bare) if y == head), None) if head else None
        if start is None:
            if head:
                lines += ([''] if lines and lines[-1].strip() else []) + [head]
            lines.append(x)
            continue
        end = next((j for j in range(start + 1, len(bare)) if bare[j].startswith('## ')), len(bare))
        while end > start + 1 and not bare[end - 1].strip():
            end -= 1
        lines.insert(end, x)
    return '\n'.join(lines) + '\n'


def move_main_skips(top, rootp, tree, ids):
    """T-1015: move each untracked <ticket folder>/skips.md of the main checkout (what `steps.py lane` writes before a
    lane exists) into the same folder of the new lane tree, merging its lines into one already there without duplicates,
    so finish and close leave no untracked skips.md in main. A tracked file, or a folder the lane lacks, stays.
    Returns one `moved` or `not moved` line per ticket that had one."""
    lines = []
    try:
        td = tickets.ticket_dir(rootp)
        metas = tickets.load(td)
    except (tickets.Fail, OSError):
        return lines
    for t in ids:
        slug_ = next((s for s, m in metas if m.get('id') == t), None)
        src = Path(td, slug_, 'skips.md') if slug_ else None
        if not src or not src.is_file():
            continue
        rel = os.path.relpath(os.path.realpath(str(src)), os.path.realpath(str(top)))
        if rel.startswith('..') or git(top, 'ls-files', '--error-unmatch', '--', rel).returncode == 0:
            continue
        dst = Path(tree, rel)
        if not dst.parent.is_dir():
            lines.append(f'ticket {t}: skips.md not moved: {rel} has no folder in the lane')
            continue
        try:
            new = src.read_text(encoding='utf-8')
            old = dst.read_text(encoding='utf-8') if dst.is_file() else None
            dst.write_text(new if old is None else merge_skips(old, new), encoding='utf-8')
            src.unlink()
            lines.append(f'ticket {t}: skips.md moved into the lane')
        except OSError as e:
            lines.append(f'ticket {t}: skips.md not moved: {e.strerror or "error"}')
    return lines


def host_of(d, agent=''):
    """The host that made worktree d for itself, or None (T-1254): wtroot.host_owned by its path; Claude Code for an
    unrecorded tree under a .claude/worktrees/ folder, or one its harness locked (`claude ...`); Codex for the
    unrecorded detached tree a Codex session (agent) runs in, since the app may keep its worktrees under any root."""
    host = wtroot.host_owned(d['path'])
    if host or d['owner'] or d['kind'] == 'runner tmp':
        return host
    parts = Path(os.path.realpath(d['path'])).parts
    if any(parts[i:i + 2] == wtroot.CLAUDE for i in range(len(parts) - 2)) or (d['locked'] or '').startswith('claude '):
        return 'Claude Code'
    return 'Codex' if agent == 'codex' and not d['branch'] else None


def family(who):
    """'claude' or 'codex' for an owner such as `claude:1a2b3c4d`, else '' (a named holder says no host)."""
    f = str(who or '').split(':')[0].split()
    return f[0] if f and f[0] in AGENTS else ''


def same_owner(d, who, explicit, holder=''):
    """True when who may reuse the registered lane d (T-1254): the same owner, or a session of the host that owns it.
    holder is the ticket's claim holder now, which outranks the recorded one. A live lane belongs to one session. An
    owner nothing names is never a match, nor is an explicitly named requester that is not it."""
    owned = holder or d['holder'] or (d['lock'] or '').split(' ')[0]
    if not owned:
        return False
    if who == owned:
        return True
    if d['kind'] == 'live':
        return False
    mine, theirs = family(who), family(owned) or family(d['agent'])
    if mine and theirs:
        return mine == theirs
    return bool(d['tickets']) and not explicit


def owner_text(d):
    return d['holder'] or (d['lock'] or '').split(' ')[0] or 'owner not recorded'


def claim_holder(rootp, ids):
    """Who holds the first local ticket of ids now: refs/sdlc/claims/<id>, else its claimed_by:, the date dropped; ''."""
    tid = next((t for t in ids if LOCAL_ID.fullmatch(t)), None)
    if not tid:
        return ''
    g = TICKETS.ref_git(rootp)
    holder = (TICKETS.ref_read(g, TICKETS.CLAIM_REFS + tid)[1] or '') if g else ''
    if not holder.strip() and rootp.is_dir():
        try:
            cb = next((m.get('claimed_by') for _, m in TICKETS.load(TICKETS.ticket_dir(rootp)) if m.get('id') == tid), '')
        except (TICKETS.Fail, OSError):
            cb = ''
        holder = ' '.join(cb) if isinstance(cb, list) else str(cb or '')
    return re.sub(r'\s+\d{4}-\d{2}-\d{2}$', '', ' '.join(holder.split()))


def root_blocked(ctx):
    """Why no tree can be made under the worktree root, or None (T-1254). Read-only, and it never names another root."""
    root = Path(ctx.root)
    if ctx.wts[0]['bare'] is False and wtroot.root(ctx.cwd) is None:
        return 'git names no primary checkout here: set core.worktree or run from the primary checkout'
    if os.path.islink(root) and samepath(root.parent, wtroot.default_root(ctx.top).parent) and root.name == wtroot.default_root(ctx.top).name:
        return f'worktree root {root} is a symlink to {os.path.realpath(root)}: name that path in a worktree_root: line of .sdlc/config'
    why = wtroot.path_blocked(root, ctx.top)
    return f'worktree root {root} is blocked: {why}' if why else None


def moved_by(ctx, path):
    """('lane' or 'runner', None) when SDLC made the tree at path under a legacy root, else (None, why it stays): the
    ownership test of migrate-worktrees.sh (T-1279). Git must register the tree here and the tree must be this
    repository's checkout. A lane has a .lane.json with its name, a known kind and its branch, all as registered; a path or
    base commit it names must match too, and records from before T-1254 name no path. A role's tree sits in a
    <legacy root>/tmp/<name>/ whose .owner.json (wtroot.mark) is whole and dead. No folder name is proof."""
    w = next((w for w in ctx.wts if samepath(w['path'], path)), None)
    real, top, common = os.path.realpath(path), out(path, 'rev-parse', '--show-toplevel'), out(path, 'rev-parse', '--git-common-dir')
    if not w or not top or not samepath(top, path) or not samepath(os.path.join(path, common or ''), ctx.common):  # REGISTERED
        return None, 'not a registered checkout of this repository'
    f = os.path.join(path, RECORD)
    if os.path.lexists(f):
        rec = {} if os.path.islink(f) else read_json(f) or {}
        if not all(isinstance(rec.get(k), str) and rec[k] for k in ('lane', 'branch')) or rec.get('kind') not in KINDS:  # RECORD-WHOLE
            return None, f'its {RECORD} is not a lane record'
        for k, have in (('lane', os.path.basename(real)), ('branch', w['branch'])):
            if rec[k] != have:  # RECORD-MATCH
                return None, f'its {RECORD} names {k} {rec[k]}, not {have or "a detached HEAD"}'
        if rec.get('path') and not samepath(rec['path'], real):  # MOVED-PATH
            return None, f'its {RECORD} names path {rec["path"]}'
        if rec.get('base_sha') and not has_ref(ctx.top, f'{rec["base_sha"]}^{{commit}}'):  # RECORD-BASE
            return None, f'its {RECORD} names base {rec["base_sha"]}, not a commit here'
        return 'lane', None
    host = host_of(lane_of(ctx, w))
    if host:
        return None, f"{host}'s own worktree"
    tmp = next((t for t in (r / 'tmp' for r in wtroot.legacy_roots(ctx.top)) if plain_under(real, t) and real != str(t)), None)
    if not tmp:
        return None, f'not managed by SDLC (no {RECORD})'
    folder = tmp / Path(real).relative_to(tmp).parts[0]
    at, mark = f'tmp/{folder.name}/{wtroot.MARKER}', folder / wtroot.MARKER
    if not os.path.lexists(mark):
        return None, f'not managed by SDLC (no {RECORD} and no {at})'
    rec = {} if mark.is_symlink() else wtroot.owner(folder) or {}
    whole = type(rec.get('pid')) is int and rec['pid'] >= 0 and type(rec.get('started')) in (int, float) and isinstance(rec.get('role'), str)
    if not whole or not rec['role']:  # MARKER-WHOLE
        return None, f'{at} is not an owner record'
    if wtroot.RUNNER.match(folder.name) and folder.name.rsplit('-', 1)[1] != str(rec['pid']):  # MARKER-PID
        return None, f'{at} names pid {rec["pid"]}'
    run_ = rec.get('running')
    if run_ and not (isinstance(run_, str) and any(under(run_, x['path']) for x in ctx.wts)):  # MARKER-REPO
        return None, f'{at} names a run outside this repository: {run_}'
    if wtroot.live(rec):  # MARKER-LIVE
        return None, f'live owner ({at})'
    return 'runner', None


def move_blocked(ctx, dest, home):
    """Why a legacy tree may not go to dest under the root home, or None (T-1279). Reads only."""
    why = wtroot.path_blocked(dest.parent, ctx.top)  # MOVE-PARENTS
    if why:
        return f'destination {dest} is blocked: {why}'
    if os.path.lexists(dest):
        return f'destination {dest} exists'
    if any(samepath(w['path'], dest) for w in ctx.wts):  # DEST-REGISTERED
        return f'destination {dest} is registered for a missing worktree'
    inside = next((p for p in dest.parents if plain_under(p, home) and os.path.lexists(p / '.git')), None)
    if inside:  # DEST-NESTED
        return f'destination {dest} lies in the checkout {inside}'
    return None


def ticket_branch(rootp, ids):
    """The branch: line of the first ticket of ids when it is local, else None."""
    branch = None
    if LOCAL_ID.fullmatch(ids[0]) and rootp.is_dir():
        with contextlib.suppress(TICKETS.Fail, OSError):
            m = next((m for _, m in TICKETS.load(TICKETS.ticket_dir(rootp)) if m.get('id') == ids[0]), {})
            branch = str(m.get('branch') or '').strip() or None  # TICKET-BRANCH
    return branch


def bad_target(ctx, into):
    """Why no lane may land in into, or None (T-1282): it resolves (resolve_into, no fetch), or it is a valid name of a branch
    made later, as fanout.py's first land makes the integration branch its prep prints."""
    if resolve_into(ctx, into, fetch=False)[0] or git(ctx.top, 'check-ref-format', '--branch', into).returncode == 0:
        return None
    return f'not a valid target: {into}: name a branch with --into or lane_into:; nothing changed'


def same_target(ctx, a, b):
    """True when a and b name one integration ref: refs/heads/main is main. Reads only, no fetch."""
    return short_branch(a) == short_branch(b) or resolve_into(ctx, a, fetch=False)[0] == (resolve_into(ctx, b, fetch=False)[0] or '')


def lane_differs(ctx, d, ask):
    """What of the request ask is not what lane d is registered for, as `<field> <registered>, asked <asked>` (T-1282);
    [] is an exact match. A ticket is its lane's identity, so ask leaves out (None) a path, branch or target the request
    did not name; without a ticket all are set. With no --path the lane may sit under an older root (ask['paths'])."""
    diff = []
    if ask['tickets'] or d['tickets']:
        if not ask['tickets'] or not set(ask['tickets']) <= set(d['tickets']):  # LANE-TICKET
            diff.append(f'ticket {", ".join(d["tickets"]) or "none"}, asked {", ".join(ask["tickets"]) or "none"}')
    else:
        # a record from before T-1282 names no task: its lane name and its branch are the two names it was opened by
        known = [d['task']] if d['task'] else [d['lane'], (d['branch'] or '').rsplit('/', 1)[-1]]
        if ask['task'] not in known:  # LANE-TASK
            diff.append(f'task {known[0]}, asked {ask["task"]}')
        if ask['kind'] != d['kind']:  # LANE-KIND
            diff.append(f'kind {d["kind"]}, asked {ask["kind"]}')
    if ask['paths'] and not any(samepath(d['path'], p) for p in ask['paths']):  # LANE-PATH
        diff.append(f'path {d["path"]}, asked {ask["paths"][0]}')
    if ask['branch'] and ask['branch'] != d['branch']:  # LANE-BRANCH
        diff.append(f'branch {d["branch"]}, asked {ask["branch"]}')
    if ask['into'] and not same_target(ctx, ask['into'], d['into']):  # LANE-INTO
        diff.append(f'target {d["into"]}, asked {ask["into"]}')
    return diff


def lane_names(ctx, name, kind, ids, agent, branch, rootp):
    """((leaf, branch), None) by the one name mapping (T-1254), or (None, refusal). A prefix the name already carries
    (lane/, the ticket id, the agent's own) is not doubled. An explicit branch wins: --branch, else for a ticket its
    front matter `branch:`; lane/<leaf> names the tree <leaf>."""
    parts = re.split(r'[\\/]', name)
    if not name.strip() or any(x in ('', '.', '..') for x in parts) or name.startswith('-') or any(c < ' ' for c in name):
        return None, f'not a valid lane name: {name!r}'
    if any('..' in t or t.startswith('/') for t in ids[:1]):
        return None, f'not a valid ticket id: {ids[0]!r}'
    if kind == 'integration':
        return (slug(name), branch or name), None
    short = name[len('lane/'):] if name.startswith('lane/') and len(name) > len('lane/') else name
    if kind == 'live':  # LIVE-OPEN
        return (slug(short), branch or f'lane/{slug(short)}'), None
    if kind == 'standalone':
        prefix = ctx.cfg['standalone_prefix'] or agent + '/'
        other = next((a for a in AGENTS if a != agent and name.startswith(a + '/')), None)
        if other:
            return None, f'{name} is a {other} branch and this is {agent}: nothing changed; pick another name'
        short = next((name[len(x):] for x in (prefix, agent + '/') if name.startswith(x) and len(name) > len(x)), name)
        leaf = slug(short).strip('-')
        return ((leaf, branch or prefix + leaf), None) if leaf else (None, f'not a valid lane name: {name!r}')
    tid = ids[0].lstrip('#')
    if short.lower().startswith(tid.lower() + '-') and len(short) > len(tid) + 1:  # NO-DOUBLE-ID
        short = short[len(tid) + 1:]
    leaf = f'{tid}-{slug(short)}'
    branch = branch or ticket_branch(rootp, ids)
    if branch and re.fullmatch(r'lane/[^/]+', branch):
        leaf = branch[len('lane/'):]
    return (leaf, branch or f'lane/{leaf}'), None


def locate(ctx, name, kind, ids=(), agent='', who='', explicit=False, base=None, into=None, path=None, branch=None, rootp=None,
           steer=False):
    """Where work called name belongs, decided without writing anything (T-1254); probe prints it and open acts on it.
    A dict with action open, reuse, stay or blocked, reason, and lane, path, branch, base, base_sha, into, owner. Only
    with steer (the CLI and solo_run.py) does it stay in a host-managed checkout or reuse a registered lane. Reuse takes the
    whole identity (T-1282, lane_differs), and an invalid target (bad_target) is refused before a lane is looked up."""
    top, ids, rootp = ctx.top, list(ids), rootp or Path(top_dir(ctx), '.sdlc')
    res = dict(action='blocked', reason='', lane=None, path=None, branch=None, base=None, base_sha=None, into=None, owner=who or None, task=None)

    def done(action, reason='', **kw):
        res.update(kw, action=action, reason=reason)
        return res
    lanes = discover(ctx) if steer else []
    here = next((d for d in lanes if d['exists'] and ctx.current and samepath(d['path'], ctx.current)), None)
    host = host_of(here, agent) if here else None
    if host:  # HOST-STAY
        return done('stay', f'{host} made this checkout and owns its lifecycle: work here, open nothing', lane=here['lane'],
                    path=here['path'], branch=here['branch'], base='HEAD', base_sha=here['head'], owner=host)
    named, refusal = lane_names(ctx, name, kind, ids, agent, branch, rootp)
    if refusal:
        return done('blocked', refusal)
    leaf, b = named
    task = None if ids else leaf
    tree = Path(os.path.abspath(os.path.join(ctx.cwd, str(path)))) if path else ctx.root / leaf
    if path:
        leaf = tree.name
    base_ref = base or ctx.main
    into_ = into or (base if kind == 'fanout' and base else None) or ctx.cfg['lane_into'] or ctx.main
    res.update(lane=leaf, path=str(tree), branch=b, base=base_ref, into=into_, task=task)
    why = bad_target(ctx, into_)  # INTO-FIRST
    if why:
        return done('blocked', why)
    holder = claim_holder(rootp, ids)
    if holder:
        res['owner'] = holder
    if steer:
        hits = [d for d in lanes if d['owner'] and d['exists'] and d['kind'] != 'integration'
                and (samepath(d['path'], tree) or (b and d['branch'] == b) or (ids and set(ids) <= set(d['tickets'])))]
        if ids:  # the ticket is the identity: only what the request names, or its branch: line, can differ
            ask = dict(paths=[tree] if path else [], branch=branch or ticket_branch(rootp, ids),
                       into=into or (base if kind == 'fanout' else None))
        else:
            older = [] if path else [wtroot.root(ctx.cwd), wtroot.default_root(top), *wtroot.legacy_roots(top)]
            ask = dict(paths=[tree] + [Path(r) / leaf for r in older if r], branch=b, into=into_)
        ask.update(task=task, kind=kind, tickets=ids)
        d = next((x for x in hits if not lane_differs(ctx, x, ask)),
                 next((x for x in hits if ids and set(ids) <= set(x['tickets'])), hits[0] if hits else None))
        if d and kind != 'integration':
            at = f'{d["path"]} (branch {d["branch"]}, owner {owner_text(d)})'
            if not same_owner(d, who, explicit, holder):  # OWNER-MATCH
                return done('blocked', f'another owner holds {at}: nothing changed', owner=owner_text(d))
            diff = lane_differs(ctx, d, ask)  # LANE-EXACT
            if diff:
                return done('blocked', f'a different registration holds {at}, into {d["into"]}: {"; ".join(diff)}. Nothing changed: to '
                            'reuse it ask for its task with the same --path, --branch and --into, else pick another name', owner=owner_text(d))
            if d.get('tree_branch') != d['branch']:
                return done('blocked', f'{at} is on {d.get("tree_branch") or "a detached HEAD"}: nothing changed', owner=owner_text(d))
            note = f'; locked by {d["locked"]}: confirm that session has ended' if d['locked'] and not d['locked'].startswith(who or '\0') else ''
            return done('reuse', f'registered for this task{note}', lane=d['lane'], path=d['path'], branch=d['branch'],
                        base=d['base'], base_sha=d['base_sha'], into=d['into'], owner=owner_text(d))
    if not path:
        if leaf.lower() in wtroot.RESERVED:
            return done('blocked', f'{leaf} is a reserved folder of the worktree root: pick another name')
        why = root_blocked(ctx)  # ROOT-BLOCKED
        if why:
            return done('blocked', why)
        if not samepath(tree.parent, ctx.root) or os.path.islink(tree):
            return done('blocked', f'tree {tree} leaves the worktree root {ctx.root}')
    else:  # T-1279: the folders above an explicit path, and the root, where open keeps lanes.lock
        why = wtroot.path_blocked(tree.parent, top) or wtroot.path_blocked(ctx.root, top)  # PATH-BLOCKED
        if why:
            return done('blocked', f'tree {tree} is blocked: {why}')
    taken = next((w for w in ctx.wts if samepath(w['path'], tree)), None)
    if taken:
        return done('blocked', f'tree {tree} is a worktree with no lane record (branch {taken["branch"] or "detached"}): nothing changed')
    refusal = name_refusal(ctx, b, tree)  # NAME-FIRST
    if refusal:
        return done('blocked', refusal)
    sha = out(top, 'rev-parse', '--verify', '-q', base_ref + '^{commit}')
    if not sha:
        return done('blocked', f'cannot resolve base {base_ref}')
    area = write_area(ctx, kind, ids, rootp, sha) if steer else None  # AREA-STEER
    if area:  # T-1286: the answer for probe, --dry-run and before --claim claims; open_lane asks again under the lock
        refused = area_refused(ctx, lanes, held_claims(ctx, lanes), area)  # AREA-FIRST
        if refused:
            return done('blocked', '\n'.join(refused))
    return done('open', 'nothing holds this path or branch', base_sha=sha)


def top_dir(ctx):
    return ctx.cwd if (Path(ctx.cwd) / '.sdlc').is_dir() else ctx.top


def probe(name, kind=None, ids=(), agent=None, cwd='.', **kw):
    """T-1254: locate() for a fresh session, with the instruction files that govern it and the command that acts on it.
    Writes nothing."""
    ctx = Ctx(cwd)
    who = agent or TICKETS.claim_by('', os.environ)
    fam = family(agent or who)
    kind = kind or ('solo' if ids else 'standalone')
    if kind == 'standalone' and not fam:
        raise LaneError('name the agent: --agent claude or --agent codex')
    r = locate(ctx, name, kind, ids, fam, who, bool(agent), steer=True, **kw)
    r['instructions'] = [f for f in ('AGENTS.md', 'CLAUDE.md', '.sdlc/config') if Path(ctx.top, f).is_file()]
    argv = ['python3', str(HERE / 'lanes.py'), 'open', name, '--kind', kind]
    for flag, v in [('--ticket', t) for t in ids] + [('--agent', agent or (fam if kind == 'standalone' else None))] + \
            [('--' + k, v) for k, v in kw.items()]:
        argv += [flag, str(v)] if v else []
    r['command'] = shlex.join(argv) if r['action'] == 'open' else f'cd {shlex.quote(r["path"])}' if r['action'] in ('reuse', 'stay') else None
    return r


def probe_lines(r):
    base = ' '.join(x for x in (r['base'], (r['base_sha'] or '')[:12]) if x)
    return [f'{k}: {v or "-"}' for k, v in (
        ('instructions', ', '.join(r['instructions'])), ('action', r['action']), ('owner', r['owner']), ('path', r['path']),
        ('branch', r['branch'] or ('(detached)' if r['action'] == 'stay' else None)), ('base', base), ('into', r['into']),
        ('command', r['command']), ('reason', r['reason']))]


def undo_open(top, tree, branch, sha):
    """T-1286: take back the tree and branch of an open that failed under the lock; a branch no longer at sha stays."""
    git(top, 'worktree', 'unlock', str(tree))
    git(top, 'worktree', 'remove', '--force', str(tree))
    if os.path.isdir(tree) and not any(samepath(w['path'], tree) for w in worktrees(top)):
        shutil.rmtree(str(tree), ignore_errors=True)
    git(top, 'update-ref', '-d', f'refs/heads/{branch}', sha)


def open_lane(name, base=None, into=None, tickets=(), kind='fanout', title=None, root='.sdlc', dry_run=False, cwd='.', *,
              path=None, branch=None, check_claim=True, record_branch=False, lock=False, agent=None, steer=False):
    ctx = Ctx(cwd)
    top = ctx.top
    ids = list(tickets or ())
    lines = []
    if kind not in KINDS:
        return result(2, f'unknown kind {kind}: use {", ".join(KINDS)}')
    if kind in ('fanout', 'solo') and not ids:
        return result(1, f'kind {kind} needs --ticket: no ticket, no lane')
    if kind == 'live' and ids:  # T-0870: a live lane holds no ticket, so it never writes a ticket file or a claim ref
        return result(1, f'kind live takes no --ticket: open a ticket lane with --kind solo --ticket {ids[0]}')
    who = agent or TICKETS.claim_by('', os.environ)
    fam = family(who)
    if kind == 'standalone' and (ids or not fam):  # T-1254: the agent names the branch, so nothing may guess it
        return result(1, 'kind standalone takes no --ticket: open a ticket lane with --kind solo' if ids
                      else 'kind standalone needs --agent claude or --agent codex')
    refused = plugin_min.refusal(top)  # T-0593: before any claim, branch or tree
    if refused:
        return result(2, refused)
    explicit_root = root is not None  # T-0680: the CLI passes None when --root was not given
    root = root or '.sdlc'
    rootp = Path(cwd, root)
    titles = {}
    for t in ids:
        if not check_claim and LOCAL_ID.fullmatch(t) and rootp.is_dir():
            titles[t] = ticket_title(rootp, t)
            continue
        st, msg = claim(rootp, t)
        if st == 'refuse':
            return result(1, msg)
        if st == 'external':
            lines.append(msg)
        else:
            titles[t] = msg
    spot = locate(ctx, name, kind, ids, fam, who, bool(agent), base, into, path, branch, rootp, steer)
    leaf, tree, branch = spot['lane'], spot['path'] and Path(spot['path']), spot['branch']
    if spot['action'] == 'reuse':
        return result(0, '\n'.join(lines + [f'reused {leaf} at {tree} (branch {branch}, into {spot["into"]}); no lane opened: {spot["reason"]}']),
                      lane=leaf, path=tree, branch=branch, reused=True)
    if spot['action'] != 'open':
        head = f'stay in {tree}: ' if spot['action'] == 'stay' else ''
        return result(1, '\n'.join(lines + [head + spot['reason']]), lane=leaf, path=tree, branch=branch, action=spot['action'])
    base_ref, base_sha, into_ = spot['base'], spot['base_sha'], spot['into']
    tid = ids[0] if ids else ''
    ttl = titles.get(tid) or title or ''
    desc = ' '.join(x for x in (tid, ttl) if x)[:120]
    if dry_run:
        return result(0, '\n'.join(lines + [f'would open {leaf} at {tree} on {branch} from {base_ref} into {into_}']),
                      lane=leaf, path=tree, branch=branch)
    rec = dict(lane=leaf, kind=kind, branch=branch, base=base_ref, base_sha=base_sha, into=into_, tickets=ids, port=None,
               opened=utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), run_id=os.environ.get('SDLC_RUN_ID') or None, setup=None,
               owner=spot['owner'] or None, agent=fam or None, path=os.path.realpath(str(tree)), task=spot['task'])
    area = write_area(ctx, kind, ids, rootp, base_sha) if steer else None  # OPEN-STEER
    held = []
    ctx.root.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'):
        if area:  # T-1286: against the lanes and claims of this moment, not of the Ctx read before the lock
            ctx.refresh()
            lanes = discover(ctx)
            claims = held_claims(ctx, lanes)
            taken = name_refusal(ctx, branch, tree)  # AREA-NAME
            refused = [taken] if taken else area_refused(ctx, lanes, claims, area)  # AREA-LOCK
            if refused:
                return result(1, '\n'.join(lines + refused), lane=leaf, path=tree, branch=branch)
        if ctx.cfg['lane_ports']:
            rec['port'] = pick_port(ctx, discover(ctx))
            if rec['port'] is None:
                lo, hi = ctx.cfg['lane_ports']
                return result(1, '\n'.join(lines + [f'no free port in lane_ports {lo}-{hi}']), lane=leaf, path=tree, branch=branch)
        try:
            r = git(top, 'worktree', 'add', '-q', '-b', branch, str(tree), base_sha)
            if r.returncode:
                if area:
                    undo_open(top, tree, branch, base_sha)  # AREA-ADD
                return result(1, '\n'.join(lines + [f'git worktree add failed: {err(r)}']), lane=leaf, path=tree, branch=branch)
            if lock and kind != 'integration':  # T-0589: a locked tree is a running lane; list and sweep read its owner
                reason = lock_reason(rootp, ids, agent)
                r = git(top, 'worktree', 'lock', '--reason', reason, str(tree))
                if r.returncode:
                    lock_line = f'not locked: {err(r)}'
                else:
                    rec['lock'], lock_line = reason, f'locked: {reason}'
            write_record(tree, rec)
            if area and area['want']:
                held = claims_meeting(ctx, claims, area['want'])[0] + hold_claims(ctx, claims, area['want'], leaf, rec['path'])
        except BaseException:
            if area:
                undo_open(top, tree, branch, base_sha)  # AREA-UNDO
            raise
    add_exclude(ctx.common)
    add_exclude(ctx.common, NODE_MODULES)
    if git(top, 'check-ignore', '-q', LOCAL_SETTINGS).returncode:  # T-0724: host-personal, so a lane's `git add -A` never stages it
        add_exclude(ctx.common, LOCAL_SETTINGS)
    local = Path(top, '.claude', 'settings.local.json')  # gitignored, so a new worktree lacks it; copy only this file, never log it
    if local.is_file() and not Path(tree, '.claude', 'settings.local.json').exists():
        try:
            Path(tree, '.claude').mkdir(exist_ok=True)
            shutil.copy2(str(local), str(Path(tree, '.claude', 'settings.local.json')))
        except OSError as e:
            lines.append(f'settings.local.json not copied: {e.strerror or "error"}')
    if Path(top, '.codex', 'agents', '.sdlc-managed.json').is_file():  # T-0598: the generated agents are git-ignored, so a new tree lacks them
        r = subprocess.run([sys.executable, str(HERE / 'codex_roles.py'), 'install', str(tree)], capture_output=True, text=True)
        if r.returncode:
            lines.append(f'.codex/agents not installed: {(r.stderr or r.stdout).strip()}')
    if desc:
        git(top, 'config', f'branch.{branch}.description', desc)
    lines.append(f'opened {leaf} at {tree} (branch {branch}, into {into_})')
    if lock and kind != 'integration':
        lines.append(lock_line)
    lines += (area['lines'] if area else []) + held
    # T-0609: a main tracking an upstream lands through it (a PR repo), so a record commit there would diverge from origin;
    # a `lane_landing: local` line says finish lands into main locally, so the record commits there (T-0804)
    upstream = pr_upstream(ctx)
    if upstream and record_branch and rootp.is_dir() and any(LOCAL_ID.fullmatch(t) for t in ids):
        lines.append(f'not recorded: {ctx.main} tracks {upstream}, so open writes no branch: or worktree: line in main')
        record_branch = False
    rtop, rrootp = top, rootp  # T-0680: an --into checked out in an integration tree takes the record there
    if record_branch and not explicit_root and rootp.is_dir() and any(LOCAL_ID.fullmatch(t) for t in ids):
        rtop, note = record_tree(ctx, tree, root, ids)
        rrootp = rtop / root if rtop != top else rootp
        if note:
            lines.append(note)
    with integration_lock(top, rtop) if rtop != top else contextlib.nullcontext():  # T-0725: never under a land
        pre = porcelain(rtop)
        written, handoffs = [], []
        for t in ids if record_branch and rrootp.is_dir() else ():
            if LOCAL_ID.fullmatch(t):
                try:
                    # relative to the main checkout: inside it, or under the sibling root (../<name>.wt/..., T-0563)
                    rel = os.path.relpath(os.path.realpath(str(tree)), os.path.realpath(str(top)))
                    if rel.startswith('..') and not plain_under(os.path.realpath(str(tree)), os.path.realpath(str(wtroot.default_root(top)))):
                        rel = None
                    slug_ = TICKETS.record_branch(rrootp, t, branch, worktree=rel)
                    if slug_:
                        written.append(t)
                        handoffs.append(os.path.relpath(os.path.realpath(str(TICKETS.layout_paths(rrootp).tickets / slug_ / 'handoff.md')),
                                                        os.path.realpath(str(rtop))))
                        lines.append(f'ticket {t}: branch: {branch}')
                        if rel:
                            lines.append(f'ticket {t}: worktree: {rel}')
                except (TICKETS.Fail, OSError) as e:
                    lines.append(f'ticket {t}: branch: not written: {e}')
        if written:  # T-0599: commit what the writes changed, or main stays dirty and a fast-forward settle refuses
            msg = f'{", ".join(written)}: record lane {leaf}'
            # compared by path: a staged edit turns `M ` into `MM`, a line commit_new would count as new
            pre_paths = {l[3:].split(' -> ')[-1].strip('"') for l in pre}
            held = {l for l in porcelain(rtop) if l[3:].split(' -> ')[-1].strip('"') in pre_paths}
            sha = commit_new(rtop, pre | held, msg)
            where = 'main' if rtop == top else os.path.relpath(os.path.realpath(str(rtop)), os.path.realpath(str(top)))
            if sha:
                lines.append(f'committed: {sha} {msg}')
                if rtop != top:
                    lines.append(f'recorded in {where}')
            elif sha is None:
                lines.append(f'not committed: commit the ticket changes in {where} as `{msg}`')
            for h in handoffs:
                if h in pre_paths:
                    lines.append(f'not committed: {h} (dirty before open); commit it yourself')
    if rootp.is_dir():
        lines += move_main_skips(top, rootp, tree, [t for t in ids if LOCAL_ID.fullmatch(t)])  # SKIPS-MOVE
    if rec['port']:
        lines.append(f'port {rec["port"]}')
    if not ctx.cfg['lane_setup'] and Path(top, 'package.json').is_file():  # T-0773: a new tree has no node_modules
        lines.append('note: package.json but no lane_setup: in .sdlc/config; the new tree has no node_modules '
                     '(set lane_setup: to an install command; a node_modules symlink is no fix)')
    if ctx.cfg['lane_setup']:
        rec['setup'] = 'ok'
        for cmd in ctx.cfg['lane_setup']:  # T-0692: in order, the first failure stops the rest
            try:
                rc = subprocess.run(cmd, shell=True, cwd=str(tree)).returncode
            except OSError:
                rc = 127
            if rc:
                rec['setup'] = f'failed rc={rc} ({cmd})'
                break
        write_record(tree, rec)
        lines.append(f'setup: {rec["setup"]}')
    with tool_files(tree, fresh=True):  # T-1262: what open, the role install and lane_setup: wrote is not a person's
        pass
    return result(0, '\n'.join(lines), lane=leaf, path=tree, branch=branch, port=rec['port'])


def host_record(name, branch, into, tickets, base=None, cwd='.'):
    """Write <lanes root>/host/<name>.lane.json (kind host, every FIELDS key), overwriting one of that name; return it."""
    ctx = Ctx(cwd)
    base_ref = base or ctx.main
    ids = [tickets] if isinstance(tickets, str) else list(tickets or ())
    rec = dict(lane=name, kind='host', branch=branch, base=base_ref,
               base_sha=out(ctx.top, 'rev-parse', '--verify', '-q', base_ref + '^{commit}'), into=into, tickets=ids,
               port=None, opened=utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), run_id=os.environ.get('SDLC_RUN_ID') or None,
               setup=None, path=None)
    hp = ctx.root / 'host' / f'{name}.lane.json'
    hp.parent.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'):
        if ctx.cfg['lane_ports']:
            rec['port'] = pick_port(ctx, [d for d in discover(ctx) if not samepath(d['record_path'] or '', hp)])
        rec = {k: rec.get(k) for k in FIELDS}
        hp.write_text(json.dumps(rec) + '\n', encoding='utf-8')
    return rec


# ---- ready (T-0590) ---------------------------------------------------------------------------------------

def snapshot(path):
    """(HEAD sha, tree sha) of the tree at path as it stands: tracked and untracked files git does not ignore, minus logs
    and lock files, written through a copy of the index so the real index and the stash stack stay untouched. path may be
    any directory in the tree: the whole tree is read."""
    path = out(path, 'rev-parse', '--show-toplevel') or path
    head = out(path, 'rev-parse', '--verify', '-q', 'HEAD')
    idx = out(path, 'rev-parse', '--path-format=absolute', '--git-path', 'index')
    if not head or not idx:
        raise LaneError(f'cannot read HEAD or the index of {path}')
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, 'index')
        if os.path.isfile(idx):
            shutil.copy2(idx, tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp)
        r = subprocess.run(['git', 'add', '-A', '--', '.', *SNAPSHOT_SKIP], cwd=str(path), capture_output=True, text=True, env=env)
        w = subprocess.run(['git', 'write-tree'], cwd=str(path), capture_output=True, text=True, env=env) if r.returncode == 0 else r
    if w.returncode:
        raise LaneError(f'cannot snapshot {path}: {err(w)}')
    return head, w.stdout.strip()


def ready_state(top, sha):
    """(head, tree) a ready sha pins: a snapshot commit pins its parent and its tree, any other commit itself."""
    subject = out(top, 'log', '-1', '--format=%s', sha) or ''
    head = out(top, 'rev-parse', '--verify', '-q', f'{sha}^1') if subject.startswith(SNAPSHOT_SUBJECT) else sha
    return head, out(top, 'rev-parse', '--verify', '-q', f'{sha}^{{tree}}')


def has_criteria(handoff):
    """True when the handoff lists at least one item under ## Acceptance criteria."""
    try:
        text = Path(handoff).read_text(encoding='utf-8')
    except OSError:
        return False
    inside = False
    for line in text.splitlines():
        if line.startswith('## '):
            inside = line.rstrip() == '## Acceptance criteria'
        elif inside and re.match(r'\s*(?:[-*]|\d+[.)])\s+\S', line):
            return True
    return False


def pin(path, tid, name, base, state=None):
    """(sha, line or None): the commit that pins the tree at path, HEAD when its state equals HEAD, else a snapshot
    commit on HEAD (git commit-tree, nothing in the tree or index changes) whose message carries `Lane-Base: <base>`,
    which dispatch.py prepare verifier reads as Base sha. state is a snapshot(path) already taken."""
    head, tree = state or snapshot(path)
    if out(path, 'rev-parse', '--verify', '-q', 'HEAD^{tree}') == tree:
        return head, None
    msg = f'{SNAPSHOT_SUBJECT} {tid} in {name}\n\nUncommitted work at HEAD {head}.\n' + (f'\nLane-Base: {base}\n' if base else '')
    r = git(path, 'commit-tree', tree, '-p', head, '-m', msg)
    if r.returncode:
        raise LaneError(f'cannot write the snapshot commit: {err(r)}')
    sha = r.stdout.strip()
    return sha, f'snapshot: {sha[:12]} holds the uncommitted work on HEAD {head[:12]}'


def pin_review(tree, tid, base):
    """T-1287: with `write_areas: on`, pin refs/sdlc/ready/<tid> at the present state of the ticket's lane for its verifier, as
    ready pins it but with no message, unlock or check: (lane path, base). A ref that already holds that state stays. The lane
    is the tree itself when its record lists tid; from the main checkout, the open lane whose record does, with the base that
    lane started from. None without the setting or such a lane."""
    ctx = Ctx(tree)
    if not ctx.cfg['write_areas']:  # PIN-ON
        return None
    mine = [d for d in discover(ctx) if d['owner'] and d['exists'] and tid in map(str, d['tickets'])]
    d = next((x for x in mine if samepath(x['path'], ctx.current)), None)
    if d is None and samepath(ctx.current, ctx.top):  # PIN-MAIN
        d = next((x for x in mine if x['kind'] != 'integration'), None)  # PIN-KIND
        base = d['base_sha'] or base if d else base
    if d is None:
        return None
    path, ref = d['path'], READY_REFS + tid
    state, sha = snapshot(path), out(path, 'rev-parse', '--verify', '-q', ref + '^{commit}')
    if not sha or ready_state(path, sha) != state:  # PIN-FRESH
        r = git(path, 'update-ref', ref, pin(path, tid, d['lane'], base, state)[0])
        if r.returncode:
            raise LaneError(f'cannot write {ref}: {err(r)}')
    return path, base


# T-1287: the names the pipeline writes for a ticket: its handoff and the records of a ticket that keeps them in its folder
RUN_RECORD = re.compile(r'(?:step-\d+(?:\.superseded-\d+)?/)?(?:handoff\.md|skips\.md|(?:runs|red-checkpoint)\.jsonl|(?:base|end)-sha|(?:\d+-)?'
                        r'(?:scout|researcher|archaeologist|architect|planner|plan-reviewer|builder|verifier|filer|ui-designer|solo)'
                        r'-L\d+(?:-(?:fail-)?\d+)?\.(?:md|limit|(?:attempt|dispatch)\.json))')


def moved_since(d, folder, passes):
    """T-1287: why the newest of passes (passing verifier result files) does not count for lane d as it stands, else None: its
    dispatch record names no commit it judged (review_sha), or the lane's content, uncommitted work included, differs from that
    commit in a file other than the pipeline's own in the ticket folder (lane-relative; RUN_RECORD)."""
    if not passes:  # PIN-SKIPPED: a chain ticket whose every verifier was skipped: nothing was judged
        return None
    newest = max(passes, key=lambda p: str((read_json(Path(p).with_suffix('.attempt.json')) or {}).get('started_at') or ''))  # PIN-NEWEST
    name, again = os.path.basename(newest), 'verify again with a new dispatch.py prepare verifier'
    sha = (read_json(Path(newest).with_suffix('.dispatch.json')) or {}).get('review_sha')
    if not sha:  # PIN-NONE
        return f'pass ({name}) names no commit it judged; {again}'
    r = git(d['path'], 'diff-tree', '-r', '-z', '--no-renames', '--name-only', f'{sha}^{{tree}}', snapshot(d['path'])[1])
    if r.returncode:  # PIN-READ
        return f'pass ({name}): cannot read the commit it judged, {sha[:12]}: {err(r)}; {again}'
    own = f'{folder}/'
    moved = [p for p in r.stdout.split('\0') if p and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]  # PIN-OWN
    if not moved:
        return None
    more = f' and {len(moved) - 20} more' if len(moved) > 20 else ''
    return f'pass ({name}) judged {sha[:12]}, and {d["lane"]} changed since: {", ".join(moved[:20])}{more}; {again}'


def warned_before(ctx):
    """True when this session already saw the missing-mailbox warning; else records it. The session is
    CLAUDE_CODE_SESSION_ID when set, else the parent pid; the marker lives under the git common dir (T-0694)."""
    key = re.sub(r'[^A-Za-z0-9_.-]+', '-', os.environ.get('CLAUDE_CODE_SESSION_ID') or f'ppid-{os.getppid()}')
    marker = ctx.common / 'sdlc' / 'ready-warned' / key
    if marker.exists():
        return True
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(f'{utcnow().isoformat()}\n')
    except OSError:
        pass
    return False


def notify(cmd, cwd, tid, sha, path):
    """Run cmd through the shell in the main checkout with SDLC_READY_TICKET, SDLC_READY_SHA and SDLC_READY_PATH set;
    the lines to print (T-0694)."""
    env = dict(os.environ, SDLC_READY_TICKET=tid, SDLC_READY_SHA=sha, SDLC_READY_PATH=str(path))
    try:
        r = subprocess.run(cmd, shell=True, cwd=str(cwd), env=env, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return [f'warning: --notify-cmd did not run: {e}']
    lines = [f'notified: {cmd} rc={r.returncode}']
    if r.returncode:
        lines.append(f'warning: --notify-cmd exited {r.returncode}: {err(r)}')
    return lines


def ready(target=None, ticket=None, cwd='.', notify_cmd=None):
    """Pin refs/sdlc/ready/<ticket> at the lane's state, unlock the lane's own lock, and send the factory a ready
    message (see Ready in the docstring); notify_cmd runs after the pin. Returns a result dict."""
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    if target is None:
        d = next((x for x in lanes if ctx.current and samepath(x['path'], ctx.current)), None)
        if d is None:
            return result(1, f'not in a lane: {ctx.cwd}; name the lane')
    else:
        d, refusal = find(ctx, lanes, str(target))
        if refusal:
            return refusal
    name, path = d['lane'], d['path']
    if not d['owner'] or not d['exists']:
        return result(1, f'not a plugin lane with a tree: {path}', lane=name, path=path, branch=d['branch'])
    tid = ticket or next((t for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))), None)
    live = not tid and d['kind'] in ('live', 'standalone')  # T-0870: a ticketless live lane pins refs/sdlc/ready/<leaf>, no criteria
    if live:
        tid = name
    if not tid:
        return result(1, f'{name} has no local ticket: name it with --ticket', lane=name, path=path, branch=d['branch'])
    hits = [] if live else ticket_handoffs(ctx, path, tid)
    if not live and not any(has_criteria(h) for h in hits):
        where = hits[0] if hits else f'the {tid} handoff'
        return result(1, f'{tid} has no acceptance criteria: add them to {where} first', lane=name, path=path, branch=d['branch'])
    head, tree = snapshot(path)
    base = d['base_sha'] or out(path, 'merge-base', 'HEAD', d['into'] or ctx.main)
    if base and out(path, 'rev-parse', '--verify', '-q', f'{base}^{{tree}}') == tree:
        return result(1, f'no changes in {name} since {base[:12]}: nothing to review', lane=name, path=path, branch=d['branch'])
    try:
        owned, append = claim_lines(ctx, lanes, d)  # CLAIMS-READY
    except LaneError as e:
        return result(1, f'{e}; nothing pinned', lane=name, path=path, branch=d['branch'])
    if owned:
        return result(1, '\n'.join(owned + append + [f'ready: stopped: {name} changes a path another lane owns; nothing pinned']),
                      lane=name, path=path, branch=d['branch'])
    try:
        sha, line = pin(path, tid, name, base, (head, tree))
    except LaneError as e:
        return result(1, str(e), lane=name, path=path, branch=d['branch'])
    lines = list(append) + ([line] if line else [])
    ref = READY_REFS + tid
    r = git(path, 'update-ref', ref, sha)
    if r.returncode:
        return result(1, '\n'.join(lines + [f'cannot write {ref}: {err(r)}']), lane=name, path=path, branch=d['branch'])
    lines.append(f'ready: {ref} {sha}')
    if d['locked'] is not None and d['lock'] and d['locked'] == d['lock']:  # the lane's own lock, as close clears it
        r = git(ctx.top, 'worktree', 'unlock', path)
        lines.append(f'unlocked: {d["lock"]}' if r.returncode == 0 else f'not unlocked: {err(r)}')
    elif d['locked'] is not None:
        lines.append(f'still locked: {d["locked"] or "no reason"} (not the lock open set)')
    if notify_cmd:
        lines += notify(notify_cmd, ctx.top, tid, sha, path)
    receiver = ctx.cfg['factory'] or 'factory'
    sender = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')[:40].rstrip('-') or 'lane'
    body = f'{sha} {path}\nticket {"none" if live else tid}, lane {name}, branch {d["branch"] or "none"}: review this sha; lanes.py list --ready flags it stale once the lane moves'
    # beside tickets.py, the scripts dir this module imports from (a selftest mutant runs from a copy elsewhere)
    r = run([sys.executable, str(Path(tickets.__file__).resolve().parent / 'messages.py'), 'send', '--receiver', receiver, '--sender', sender, '--kind', 'handoff',
             '--topic', f'ready {tid}', '--follow-up', 'false', body], ctx.top)
    if r is not None and r.returncode and f'receiver {receiver} is not registered' in err(r):
        # the ref is pinned and the lane unlocked, so a missing mailbox is a warning, not a failure (T-0610); full
        # once per session, one short line after, none with --notify-cmd (T-0694)
        if notify_cmd:
            pass
        elif warned_before(ctx):
            lines.append(f'not sent: no {receiver} mailbox (warned once)')
        else:
            lines.append(f'warning: not sent to {receiver}: no {receiver} mailbox is registered; the ready ref is pinned, '
                         f'`lanes.py list --ready` shows it; to mail it, run `messages.py register --name {receiver} --harness claude|codex|human`')
        return result(0, '\n'.join(lines), lane=name, path=path, branch=d['branch'], sha=sha, ref=ref)
    if r is None or r.returncode:
        lines.append(f'not sent to {receiver}: {err(r) if r is not None else "messages.py did not run"}; tell the factory yourself')
        return result(1, '\n'.join(lines), lane=name, path=path, branch=d['branch'], sha=sha, ref=ref)
    lines.append(f'sent: ready {tid} to {receiver} ({r.stdout.strip()})')
    return result(0, '\n'.join(lines), lane=name, path=path, branch=d['branch'], sha=sha, ref=ref)


def ticket_handoffs(ctx, path, tid):
    """The handoff paths of local ticket tid, in the lane tree first, then the main checkout."""
    res = []
    for top in (path, ctx.top):
        rootp = Path(top) / '.sdlc'
        res += [tickets.ticket_dir(rootp) / s / 'handoff.md' for s, m in local_tickets(top) if m.get('id') == tid]
    return res


def live_pin(d, key):
    """T-0870: True when key names the ready ref of live lane d, one with no local ticket (refs/sdlc/ready/<leaf>)."""
    return d['kind'] in ('live', 'standalone') and d['lane'] == key and not any(LOCAL_ID.fullmatch(str(t)) for t in d['tickets'])


def ready_rows(cwd='.'):
    """One row per refs/sdlc/ready/<ticket>: ticket, lane, path, sha, and stale when the lane's HEAD or tree is no longer
    the pinned state (a lane that is gone is stale too)."""
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    rows = []
    for line in (out(ctx.top, 'for-each-ref', '--format=%(refname) %(objectname)', READY_REFS) or '').splitlines():
        ref, sha = line.split()
        tid = ref[len(READY_REFS):]
        d = next((x for x in lanes if x['owner'] and x['exists'] and (tid in x['tickets'] or live_pin(x, tid))), None)
        stale = True
        if d is not None:
            try:
                stale = snapshot(d['path']) != ready_state(ctx.top, sha)  # READY-STALE
            except LaneError:
                stale = True
        rows.append(dict(ticket=tid, lane=d['lane'] if d else None, path=d['path'] if d else None, sha=sha, ref=ref, stale=stale))
    return rows


# ---- list, still_open, check, port, archive ---------------------------------------------------------------

def lane_states(ctx, d):
    if not d['owner']:
        states = ['manual']
    else:
        primary = 'open'
        b = d['branch']
        if b and has_ref(ctx.top, f'refs/heads/{b}'):
            ref, _ = resolve_into(ctx, d['into'] or ctx.main, fetch=False)
            how = landed(ctx.top, f'refs/heads/{b}', ref, branch=b)[0] if ref else 'cannot decide'
            if how in PROOF:  # LIST-PROOF
                primary = 'closable'
            elif how in ('not landed', 'content'):  # content alone closes nothing (T-1281)
                age = tip_age(ctx.top, f'refs/heads/{b}')
                if age is not None and age > ctx.cfg['lane_stale_days'] * 86400 and \
                        not gh_pulls(ctx.top, 'open', b):
                    primary = 'stale'
        states = [primary]
    if d['locked'] is not None:
        if states in (['open'], ['closable']):  # T-0589: a locked lane is running, never closable
            states = [f'running ({d["locked"] or "no reason"})']
        else:
            states.append('locked')
    if d['owner'] and d['branch'] and not d['branch'].startswith(NAMESPACES):
        states.append('legacy')
    return states


def ticket_verdict(top, metas, d):
    """(ticket id, verdict) for lane d: the local ticket whose `branch:` is the lane branch, else the record's first
    local ticket; verdict is the newest verifier result's (pass, fail, inherited, invalid) in its folder in the tree that owns
    the records (the lane while it exists, T-0752), else None."""
    b = d['branch']
    hit = next((m for _, m in metas if b and isinstance(m.get('branch'), str) and m['branch'].strip() == b), None)
    if hit is None:
        hit = next((m for t in d['tickets'] for _, m in metas if m.get('id') == t), None)
    if hit is None:
        return None, None
    slug = next(s for s, m in metas if m is hit)
    try:
        rootp = Path(wtroot.owner_tree('records', hit.get('id'), top) or top) / '.sdlc'  # T-0752
        newest = order.newest(str(tickets.ticket_dir(rootp) / slug), 'verifier')
    except (OSError, tickets.Fail):
        newest = None
    return hit.get('id'), (results.checked_verdict(newest) if newest else None)


def list_lanes(all_=False, stale=False, cwd='.'):
    ctx = Ctx(cwd)
    rows = []
    metas = local_tickets(ctx.top)
    for d in discover(ctx):
        if not d['owner'] and not all_:
            continue
        st = lane_states(ctx, d)
        if stale and not ({'closable', 'stale'} & set(st)):
            continue
        desc = (out(ctx.top, 'config', '--get', f'branch.{d["branch"]}.description') or '') if d['branch'] else ''
        tid, verdict = ticket_verdict(ctx.top, metas, d)
        rows.append(dict(lane=d['lane'], path=d['path'], branch=d['branch'], kind=d['kind'], owner=d['owner'] or 'manual',
                         state=', '.join(st), states=st, description=desc, into=d['into'], tickets=d['tickets'],
                         port=d['port'], locked=d['locked'], exists=d['exists'], ticket=tid, verdict=verdict))
    return rows


def who(cwd='.'):
    """T-0821: the evidence of an active factory session in this repo, as dicts {session, evidence}, [] for none:
    a receiver in the main checkout's .sdlc/messages/receivers.json of harness claude whose name or reader names a
    factory and whose last_seen is within its expiry; a *.running marker under a .sdlc/runtime/tasks/ of the main
    checkout or a lane whose task dir a live process names (in_use); an open fanout or solo plugin lane other than the
    tree this runs in (a live session's own lane never counts as a factory)."""
    import messages  # same scripts/ dir; local because only who reads the mailbox
    ctx = Ctx(cwd)
    hits = []
    try:
        reg = messages.load_registry(os.path.join(ctx.top, '.sdlc', 'messages'))
    except messages.Refuse as e:
        reg = {}
        hits.append(dict(session='unknown', evidence=f'unreadable receivers registry: {e}'))
    now = utcnow()
    for name, e in sorted(reg.items()):
        if e['harness'] != 'claude' or e['reader'] == messages.NO_READER or 'factory' not in f'{name} {e["reader"]}':
            continue
        if (now - messages.parse_ts(e['last_seen'])).total_seconds() > messages.ttl_seconds(e['expiry']):
            continue
        hits.append(dict(session=name, evidence=f'receiver reader {e["reader"]} last seen {e["last_seen"]}'))
    lanes = discover(ctx)
    for tree in [ctx.top] + [d['path'] for d in lanes if d['exists']]:
        for m in sorted(Path(tree, '.sdlc', 'runtime', 'tasks').glob('*/*.running')):
            pid = in_use(m.parent)
            if pid:
                hits.append(dict(session=f'pid {pid}', evidence=f'running {m}'))
    for d in lanes:
        if d['owner'] and d['exists'] and d['kind'] in ('fanout', 'solo') and not (ctx.current and samepath(d['path'], ctx.current)):
            hits.append(dict(session=d['lane'], evidence=f'open {d["kind"]} lane {d["path"]}'))
    return hits


def tree_files(top, tree):
    """{path: (mode, type and blob)} of a commit or tree; {} for None."""
    r = git(top, 'ls-tree', '-r', '-z', '--full-tree', tree) if tree else None
    if r is not None and r.returncode:
        raise LaneError(f'cannot read the files of {tree[:12]}: {err(r)}')
    return {p: meta for meta, _, p in (x.partition('\t') for x in r.stdout.split('\0') if x)} if r else {}


def main_side(ctx, d, tips):
    """T-1288: (refs, bases) for a lane at tips: the branches that count as main (its into, main and the upstream of each), and the
    newest commits it got from them or was opened on. A main that already holds the lane is read as it was before that merge."""
    top, bases = ctx.top, []
    refs = [r for r in (resolve_into(ctx, x, fetch=False)[0] for x in (d['into'] or ctx.main, ctx.main)) if r]  # PATHS-MAIN
    up = out(top, 'for-each-ref', '--format=%(upstream)', *refs) if refs else ''
    refs += [r for r in (up or '').split() if has_ref(top, r)]  # PATHS-UPSTREAM
    refs = list(dict.fromkeys(refs))
    for i, ref in enumerate(refs):
        if git(top, 'merge-base', '--is-ancestor', tips[0], ref).returncode == 0:  # PATHS-LANDED
            after = set((out(top, 'rev-list', '--ancestry-path', f'{tips[0]}..{ref}') or '').split())
            line = [c for c in (out(top, 'rev-list', '--first-parent', ref) or '').split() if c in after]
            refs[i] = line[-1] + '^1' if line else ref
    for ref in refs:
        for tip in tips:
            bases += (out(top, 'merge-base', '--all', ref, tip) or '').split()
    if d['base_sha'] and git(top, 'merge-base', '--is-ancestor', d['base_sha'], tips[0]).returncode == 0:  # PATHS-OPENED
        bases.append(d['base_sha'])  # a lane opened on another branch, or on a main rewritten since
    if len(set(bases)) > 1:
        bases = (out(top, 'merge-base', '--independent', *dict.fromkeys(bases)) or '').split()
    return refs, list(dict.fromkeys(bases)) or ([d['base_sha']] if d['base_sha'] else [])


def lane_paths(ctx, d, landing=False):
    """The paths lane d changed: committed on its branch, plus uncommitted and untracked in its tree; with landing only what
    finish would commit and merge (snapshot). None when git cannot say. The comparison is with the main the lane last took in, else
    the commit it was opened on (main_side), so a file that came with main is not the lane's (T-1288). With several such commits a
    path is compared with the one that changed it; where they differ the lane chose, and only main's own content is not a change."""
    b, top = d['branch'], ctx.top
    if not b or not has_ref(top, f'refs/heads/{b}'):
        return None
    tip = f'refs/heads/{b}'
    merging = out(d['path'], 'rev-parse', '--verify', '-q', 'MERGE_HEAD') if d['exists'] else None  # PATHS-MERGING
    try:
        refs, bases = main_side(ctx, d, [tip] + ([merging] if merging else []))
        if not bases:
            return None
        whole = d['exists'] and (landing or merging)
        now = snapshot(d['path'])[1] if whole else tip
        if len(bases) == 1:
            r = git(top, 'diff-tree', '-r', '-z', '--no-renames', '--name-only', bases[0], now)
            if r.returncode:
                return None
            paths = set(r.stdout.split('\0'))
        else:
            old = tree_files(top, (out(top, 'merge-base', '--octopus', *bases) or '').strip() or None)
            mine, main, was = tree_files(top, now), tree_files(top, refs[0] if refs else None), [tree_files(top, x) for x in bases]
            paths = set()
            for p in set(mine).union(old, *was):
                new = {x.get(p) for x in was} - {old.get(p)}
                if mine.get(p) != (main.get(p) if len(new) > 1 else new.pop() if new else old.get(p)):  # PATHS-SEVERAL
                    paths.add(p)
    except LaneError:
        return None
    if d['exists'] and not whole:
        for args in (('diff', '-z', '--no-renames', '--name-only', 'HEAD'), ('ls-files', '-z', '--others', '--exclude-standard')):
            r = git(d['path'], *args)
            paths |= set(r.stdout.split('\0')) if not r.returncode else set()
    return {p for p in paths if p}


def overlap(paths, cwd='.'):
    """T-0821: (lane, path) for each open plugin lane other than the current tree whose lane_paths hold a path, or a
    path under it when it names a directory; paths are relative to the repository root."""
    ctx = Ctx(cwd)
    want = [p.strip('/') for p in paths if p.strip('/')]
    rows = []
    for d in discover(ctx):
        if not d['owner'] or (ctx.current and samepath(d['path'], ctx.current)):
            continue
        changed = lane_paths(ctx, d) or set()
        rows += [(d['lane'], p) for p in want if any(c == p or c.startswith(p + '/') for c in changed)]
    return rows


# ---- path claims (T-0874, #102) ---------------------------------------------------------------------------

def meets(top, pairs):
    """[bool] per (a, b) in pairs: True when the two meet, that is they are equal or either one, as a git :(top,glob)
    pathspec, matches the other as a path (a path not created yet, or another glob's own text). The names go into a
    throwaway index (GIT_INDEX_FILE in a temp dir), so git's own pathspec rules decide, as hash_bound: does, and
    nothing is written to the repository. Raises LaneError when git refuses a name."""
    pairs = list(pairs)
    names = sorted({x for p in pairs for x in p})
    if not names:
        return [False] * len(pairs)
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, 'index'))
        r = subprocess.run(['git', 'update-index', '-z', '--index-info'], cwd=str(top), capture_output=True, text=True,
                           env=env, input=''.join(f'100644 {EMPTY_BLOB}\t{n}\0' for n in names))
        if r.returncode:
            raise LaneError(f'cannot match claims: {err(r)}')
        hits = {}
        for n in names:
            r = subprocess.run(['git', 'ls-files', '-z', '--', ':(top,glob)' + n], cwd=str(top), capture_output=True,
                               text=True, env=env)
            if r.returncode:
                raise LaneError(f'cannot match claim {n}: {err(r)}')
            hits[n] = set(r.stdout.split('\0'))
    return [a == b or b in hits[a] or a in hits[b] for a, b in pairs]


def claim_path(g):
    """g as a repository-relative path git keeps in an index (normalized: no ./, // or trailing /), or None for an
    empty, absolute or .. path, which git's update-index would silently drop."""
    g = g.strip()
    if not g or g.startswith('/') or '..' in g.split('/') or any(c in g for c in '\0\n'):
        return None
    g = os.path.normpath(g)
    return None if g in ('.', '.git') or g.startswith('.git/') else g


def claim_globs(globs):
    """The globs as claim_path normalizes them; LaneError for one it refuses."""
    got = []
    for g0 in globs:
        g = claim_path(g0)
        if g is None:
            raise LaneError(f'bad claim glob {g0!r}: a path or git glob relative to the repository root')
        if g not in got:
            got.append(g)
    return got


def claims_file(ctx):
    """<lanes root>/claims.json, else the one a lane wrote under a legacy root before the default moved (T-1254), so an
    upgrade splits no open claim; <lanes root>/claims.json when none exists."""
    return next((p for p in [Path(r) / CLAIMS for r in [ctx.root] + wtroot.legacy_roots(ctx.top)] if p.exists()), ctx.root / CLAIMS)


def read_claims(ctx):
    """claims_file(ctx) as {glob: [{lane, path, mode, at}]}; {} when absent or unreadable."""
    d = read_json(claims_file(ctx)) or {}
    return {g: [h for h in v if isinstance(h, dict) and h.get('lane') and h.get('path')]
            for g, v in d.items() if isinstance(v, list)}


def write_claims(ctx, claims):
    p = claims_file(ctx)
    tmp = p.with_name(f'{p.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps({g: v for g, v in sorted(claims.items()) if v}, indent=2) + '\n', encoding='utf-8')
    os.replace(str(tmp), str(p))


def live_claims(claims, lanes):
    """claims less every holder whose lane is gone (no plugin lane at its path)."""
    alive = {os.path.realpath(d['path']) for d in lanes if d['owner']}
    return {g: [h for h in v if os.path.realpath(h['path']) in alive] for g, v in claims.items()}


def glob_parts(g):
    """g as path parts; one with no * or ? is a file or a folder, so everything below it counts too."""
    return g.split('/') + ([] if re.search(r'[*?]', g) else ['**'])  # AREA-NESTED


def meet_seq(a, b, star, same):
    """True when some sequence fits both patterns a and b; star is the item that stands for any run of items."""
    row = [False] * (len(b) + 1)
    for i in range(len(a), -1, -1):
        below, row = row, [False] * (len(b) + 1)
        for j in range(len(b), -1, -1):
            if i < len(a) and a[i] == star:
                row[j] = below[j] or (j < len(b) and row[j + 1])
            elif j < len(b) and b[j] == star:
                row[j] = row[j + 1] or (i < len(a) and below[j])
            elif i < len(a) and j < len(b):
                row[j] = same(a[i], b[j]) and below[j + 1]
            else:
                row[j] = i == len(a) and j == len(b)
    return row[0]


def globs_meet(a, b):
    """T-1286: True when one path, made or not, could fit both git globs. meets() cannot say that for two wildcards
    (src/*.ts and src/a*), and loses a folder when a file below it is in the same list. A [set] counts as any
    character, so a doubt refuses."""
    def chars(part):
        return ['?' if x[0] in '?[' else x[-1] if x[0] == '\\' else '**' if x[0] == '*' else x
                for x in re.findall(r'\[[!^]?\]?[^\]]*\]|\\.|\*+|.', part, re.S)]
    return meet_seq(glob_parts(a), glob_parts(b), '**', lambda x, y: meet_seq(
        chars(x), chars(y), '**', lambda c, e: c == e or '?' in (c, e)))


def covers(outer, inner):
    """True when every path that fits the parts inner also fits the parts outer (glob_parts)."""
    if not outer:
        return not inner
    if outer[0] == '**':
        return covers(outer[1:], inner) or (bool(inner) and covers(outer, inner[1:]))
    if not inner or inner[0] == '**':
        return False
    wild = re.search(r'[*?[]', inner[0])
    return (outer[0] in (inner[0], '*') or (not wild and fnmatch.fnmatchcase(inner[0], outer[0]))) and covers(outer[1:], inner[1:])


def is_shared(ctx, g):
    """T-1286: True when a shared_paths: glob covers all of g; a folder that only holds a shared path is not shared."""
    parts = g.split('/') + (['**'] if os.path.isdir(os.path.join(ctx.top, g)) else [])
    return any(covers(glob_parts(x), parts) for x in ctx.cfg['shared_paths'])


def area_glob(ctx, p):
    """p as a claim glob, or None when it is not inside the repository (absolute, .., ~ or through a link that leaves it)."""
    if p.strip() in ('.', './'):
        return WHOLE
    g = claim_path(p)
    if g is None or g.startswith('~'):
        return None
    fixed = g.split('/')
    fixed = fixed[:next((i for i, x in enumerate(fixed) if re.search(r'[*?[]', x)), len(fixed))]
    return g if under(os.path.join(ctx.top, *fixed), ctx.top) else None


FILES_LABEL, SHARED_LABEL = (re.compile(r'^(\s*)(?:[-*]\s+)?\**%s\**\s*:(?:\*\*(?=\s|$))?' % k, re.I) for k in ('files', 'shared'))


def listed(text, label):
    """T-1286: the paths of the handoff's label lines (FILES_LABEL, SHARED_LABEL) and the lines nested under them: every
    `backticked` word, and without backticks what looks like a path; other prose, comments and fenced blocks are skipped."""
    text = re.sub(r'(?ms)<!--.*?-->|^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$', '', text.replace('\r\n', '\n'))
    text = re.sub(r',[ \t]*\n[ \t]*(?![-*#\s]|\w+:)', ', ', text)  # a list wrapped after a comma goes on
    got = []
    for line in scope_text(text, label).splitlines():
        m = label.match(line)
        line = line[m.end():] if m else re.sub(r'^\s*[-*]\s+', '', line)
        words = re.findall(r'`([^`]+)`', line)
        ticks = bool(words)
        for part in re.split(r',|\s(?:and|or)\s', re.sub(r'`[^`]*`|\([^)]*\)', '', line)):
            some = [w.rstrip('.;:') for w in part.split()]
            if ticks and len(some) > 1:
                continue  # prose between backticked paths
            words += [w for w in some if not re.search(r'[<>]', w) and (re.search(r'\w[/.*]|[/.*]\w|\*\*', w) or (
                not ticks and len(some) == 1 and not re.fullmatch(r'(?i)none|tbd|n/a|\W*', w)))]
        got += [w.strip() for w in words if w.strip()]
    return list(dict.fromkeys(got))


def broad_folders(ctx, sha):
    """The top-level folders of commit sha and the folders that hold a plugin manifest."""
    names = git(ctx.top, 'ls-tree', '-r', '-z', '--name-only', sha).stdout.split('\0')
    plugins = {n.rsplit('/', 2)[0] for n in names if re.search(r'./\.(claude|codex)-plugin/plugin\.json$', n)}
    return sorted({n.split('/')[0] for n in names if '/' in n} | plugins)


def write_area(ctx, kind, ids, rootp, sha):
    """T-1286: what a lane for ids claims when it opens, or None without `write_areas: on` or for an integration lane:
    want {glob: mode} (`Files:` own, `Shared:` and shared_paths: append, WHOLE when a ticket lists no file), gaps (why it
    may write anything), bad (the paths no claim can hold) and lines to print. Takes no lock and writes nothing."""
    if not ctx.cfg['write_areas'] or kind == 'integration':  # AREA-ON
        return None
    want, gaps, bad, lines, folders = {}, [], [], [], None
    for t in ids:
        try:
            text = TICKETS.handoff_text(rootp, t) if LOCAL_ID.fullmatch(t) else None
        except (TICKETS.Fail, OSError) as e:
            raise LaneError(f'cannot read the handoff of {t} for its `Files:` line: {e}')
        files, shared = (listed(text or '', x) for x in (FILES_LABEL, SHARED_LABEL))
        if not files:
            gaps.append(f'{t} has no `Files:` line that names a path' if text else f'{t} has no handoff here with a `Files:` line')
        for p, mode in [(p, 'append') for p in shared] + [(p, 'own') for p in files]:
            g = area_glob(ctx, p)
            if g is None:  # AREA-INSIDE
                bad.append(f'{t} lists {p}, which is outside the repository: list paths relative to its root')
                continue
            if is_shared(ctx, g):  # AREA-SHARED
                mode = 'append'
            if mode == 'own' or g not in want:
                want[g] = mode
            if mode == 'own':
                folders = broad_folders(ctx, sha) if folders is None else folders
                whole = [f for f in folders if covers(glob_parts(g), f.split('/') + ['**'])] or \
                    ([g[:-3]] if re.fullmatch(r'[^/*?]+/\*\*', g) else [])
                if whole:  # AREA-BROAD
                    more = f' and {len(whole) - 3} more' if len(whole) > 3 else ''
                    lines.append(f'warn: {t} `Files:` entry {p} covers all of {", ".join(whole[:3])}{more}, so no other ticket that '
                                 'writes there opens: claim the files you change, then release this entry')
    if gaps:
        want[WHOLE] = 'own'
        lines.append(f'warn: {"; ".join(gaps)}: this lane claims the whole repository and no other writer lane opens beside it')
    if not ids:
        lines.append('write areas: no ticket, so nothing is claimed: run lanes.py claim <lane> <path>... before you edit')
    return dict(want=want, gaps=gaps, bad=bad, lines=lines)


def area_refused(ctx, lanes, claims, area):
    """T-1286: why a lane with this area cannot open beside lanes, one line each, [] when it can. Every open lane of a
    WRITERS kind is a writer, claims or not; one with a ticket and no claim, or with WHOLE, may write anything."""
    if area['bad']:
        return area['bad']
    writers = [d for d in lanes if d['owner'] and d['exists'] and d['kind'] in WRITERS]  # AREA-WRITERS
    names, res, whole = ', '.join(d['lane'] for d in writers), [], False
    for d in writers:
        mine = {g: h['mode'] for g, hs in claims.items() for h in hs if samepath(h['path'], d['path'])}
        if mine.get(WHOLE) == 'own' or (d['tickets'] and not mine):  # AREA-BESIDE
            whole = True
            res.append(f'lane {d["lane"]} {"claims the whole repository" if mine else "holds no claim"}, so it may write anything and no '
                       f'other writer lane opens beside it: add a `Files:` line to {", ".join(map(str, d["tickets"])) or "its ticket"} and '
                       f'run lanes.py claim {d["lane"]} <path>...' + (f", then lanes.py claim --release {d['lane']} '{WHOLE}'" if mine else ''))
    if area['want'].get(WHOLE) == 'own' and writers:  # AREA-ALONE
        res.append(f'{"; ".join(area["gaps"]) or "the ticket lists the whole repository"}, so it may write anything and opens only when no '
                   f'other writer lane is open; open now: {names}. Add a `- Files:` line with the paths it writes')
    elif not whole:
        res += claims_meeting(ctx, claims, area['want'])[1]
    if len(writers) >= ctx.cfg['max_writers']:  # AREA-MAX
        res.append(f'max_writers: {len(writers)} writer lanes are open, the limit is {ctx.cfg["max_writers"]}: {names}; land or close one first')
    return res


def held_claims(ctx, lanes):
    """The claims of the lanes given (live_claims). With write_areas: on an unreadable claims.json stops the caller: read
    as empty it would let two lanes own one file."""
    p = claims_file(ctx)
    if ctx.cfg['write_areas'] and p.exists() and read_json(p) is None:  # AREA-READ
        raise LaneError(f'cannot read the path claims in {p}: repair or remove it, then claim again in each open lane')
    return live_claims(read_claims(ctx), lanes)


def claims_meeting(ctx, claims, want, me=None):
    """(warnings, refusals) of the claims want {glob: mode} against those of every lane but the one at real path me."""
    pairs = [(g, mode, o, h) for g, mode in want.items() for o, hs in sorted(claims.items()) for h in hs
             if os.path.realpath(h['path']) != me]
    names = [(g, o) for g, _, o, _ in pairs]
    met = [globs_meet(*x) for x in names] if ctx.cfg['write_areas'] else meets(ctx.top, names)  # AREA-GLOBS
    lines, refused = [], []
    for (g, mode, o, h), hit in zip(pairs, met):
        if not hit:
            continue
        if mode == 'own' or h['mode'] != 'append':  # CLAIM-OWNER
            refused.append(f'claim refused: {g} meets {o}, claimed {h["mode"]} by {h["lane"]}')
        else:
            lines.append(f'warn: {g} meets {o}, also claimed append by {h["lane"]}; expect conflicts')
    return lines, refused


def hold_claims(ctx, claims, want, lane, path):
    """Write claims with want {glob: mode} held by the lane at path; the caller holds lanes.lock. The `claimed` lines."""
    at, me = utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), os.path.realpath(path)
    for g, mode in want.items():
        claims[g] = [h for h in claims.get(g, []) if os.path.realpath(h['path']) != me] + [dict(lane=lane, path=path, mode=mode, at=at)]
    write_claims(ctx, claims)
    return [f'claimed {lane} {g} ({mode})' for g, mode in want.items()]


def claim_paths(target, globs, append=False, cwd='.'):
    """T-0874 (#102): record in <lanes root>/claims.json, under the lanes.lock flock, that lane target owns each glob
    (mode own, or append with append=True). Refuses (rc 1, nothing written) when a glob meets one another open lane
    holds, naming that lane, unless both claims are append; two append claims warn. Holders whose lane is gone are
    dropped on the way. Returns a result dict."""
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        return refusal
    if not d['owner']:
        return result(2, f'not a plugin lane: {d["path"]}', lane=d['lane'], path=d['path'], branch=d['branch'])
    on, me = ctx.cfg['write_areas'], os.path.realpath(d['path'])
    want = {g: 'append' if append or (on and is_shared(ctx, g)) else 'own' for g in claim_globs(globs)}  # CLAIM-SHARED
    far = next((g for g in want if on and area_glob(ctx, g) is None), None)  # CLAIM-INSIDE
    if far:
        raise LaneError(f'bad claim glob {far!r}: it is outside the repository')
    ctx.root.mkdir(parents=True, exist_ok=True)
    with flock(ctx.root / 'lanes.lock'):
        # T-1286: a lane opened since the first look holds claims too
        ctx.refresh()  # CLAIM-FRESH
        claims = held_claims(ctx, discover(ctx))
        lines, refused = claims_meeting(ctx, claims, want, me)
        if refused:
            return result(1, '\n'.join(refused), lane=d['lane'], path=d['path'], branch=d['branch'])
        lines += hold_claims(ctx, claims, want, d['lane'], d['path'])
    return result(0, '\n'.join(lines), lane=d['lane'], path=d['path'], branch=d['branch'])


def release_claims(target, globs=(), cwd='.'):
    """Drop lane target's claims (every one, or only globs). A target that is no lane any more matches the lane name
    or path its claims recorded. Returns a result dict with a `released <lane> <glob>` line per claim dropped."""
    ctx = Ctx(cwd)
    d, _ = find(ctx, discover(ctx), str(target))
    lines = drop_claims(ctx, d['path'] if d else None, None if d else str(target), claim_globs(globs) if globs else None)
    return result(0, '\n'.join(lines) or f'released nothing for {target}', lane=d['lane'] if d else str(target))


def drop_claims(ctx, path=None, name=None, globs=None):
    """Remove the claims held by the lane at path (or recorded under lane name or path name), limited to globs when
    given; the `released <lane> <glob>` lines. close calls it with the closed lane's path."""
    if not claims_file(ctx).exists():
        return []
    me = os.path.realpath(path) if path else None
    lines = []
    with flock(ctx.root / 'lanes.lock'):
        claims = read_claims(ctx)
        for g, hs in claims.items():
            if globs is not None and g not in globs:
                continue
            gone = [h for h in hs if (me and os.path.realpath(h['path']) == me) or (name and name in (h['lane'], h['path']))]
            lines += [f'released {h["lane"]} {g}' for h in gone]
            claims[g] = [h for h in hs if h not in gone]
        if lines:
            write_claims(ctx, claims)
    return lines


def owners(cwd='.'):
    """[{glob, lane, path, mode, at}] for every claim of an open lane, sorted by glob; claims of a gone lane are
    dropped from claims.json under the lock."""
    ctx = Ctx(cwd)
    if not claims_file(ctx).exists():
        return []
    with flock(ctx.root / 'lanes.lock'):
        ctx.refresh()  # OWNERS-FRESH
        claims = read_claims(ctx)
        live = live_claims(claims, discover(ctx))
        if live != claims:
            write_claims(ctx, live)
    return [dict(glob=g, **h) for g, hs in sorted(live.items()) for h in hs]


def claim_hits(ctx, lanes, me, paths):
    """(lane, path, glob, mode) for each claim of an open lane other than the tree at me that meets one of paths;
    read-only. Raises LaneError when git cannot match them."""
    want = sorted({p for p in (claim_path(x) for x in paths) if p})  # a path claim_path refuses meets no claim
    if not want or not claims_file(ctx).exists():
        return []
    live = live_claims(read_claims(ctx), lanes)
    held = [(g, h) for g, hs in sorted(live.items()) for h in hs if not (me and samepath(h['path'], me))]
    pairs = [(p, g, h) for g, h in held for p in want]
    return [(h['lane'], p, g, h['mode']) for (p, g, h), met in zip(pairs, meets(ctx.top, [(p, g) for p, g, _ in pairs]))
            if met]


def claimed(paths, cwd='.'):
    """(lane, glob, mode) for each claim of an open lane other than the current tree that meets a path; read-only."""
    ctx = Ctx(cwd)
    rows = []
    for lane, _, g, mode in claim_hits(ctx, discover(ctx), ctx.current, paths):
        if (lane, g, mode) not in rows:
            rows.append((lane, g, mode))
    return rows


def claim_lines(ctx, lanes, d, staged=False):
    """T-0875 (#102): (owned, append) lines for the paths lane d changed (lane_paths), or with staged the paths staged
    in its tree's index (GIT_INDEX_FILE when a git hook runs it), that meet another open lane's claim:
    `owned by <lane>: <path> (<glob>)` for an own claim, `append: <path> also claimed by <lane>` for an append claim.
    Raises LaneError when git cannot say."""
    if staged:
        r = git(d['path'], 'diff', '--cached', '--no-renames', '--name-only')
        if r.returncode:
            raise LaneError(f'cannot read the staged paths of {d["lane"]}: {err(r)}')
        paths = set(r.stdout.splitlines())
    else:
        paths = lane_paths(ctx, d)
        if paths is None:
            raise LaneError(f'cannot read the paths {d["lane"]} changed')
    owned, append = [], []
    for lane, p, g, mode in claim_hits(ctx, lanes, d['path'], paths):
        if mode == 'append':
            line = f'append: {p} also claimed by {lane}'
            if line not in append:
                append.append(line)
        else:
            owned.append(f'owned by {lane}: {p} ({g})')
    return owned, append


def claim_holds(g, path):
    """T-1288: True when claim or config glob g covers the file at path, a name taken as it is (`app/[id]/x` has no pattern)."""
    def same(x, y):
        return x == y or fnmatch.fnmatchcase(y, x.replace('[^', '[!'))
    return meet_seq(glob_parts(g), path.split('/'), '**', same)


def unclaimed(ctx, lanes, d, folder=None):
    """T-1288: the files lane d would land that it did not claim, own or append, sorted. Needs no claim: the ticket's own records in
    folder (RUN_RECORD), a lane_generated: file, an integration lane, which opens without claims, and a ticket lane with no claim
    whose ticket lists no file, which writes alone (area_refused); one opened that way holds WHOLE."""
    if d['kind'] not in WRITERS:  # LAND-KIND
        return []
    mine = [g for g, hs in held_claims(ctx, lanes).items() for h in hs if samepath(h['path'], d['path'])]
    if not mine and d['tickets']:  # LAND-ALONE
        texts = [TICKETS.handoff_text(Path(ctx.top) / '.sdlc', str(t)) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))]
        if texts and not any(listed(x or '', FILES_LABEL) for x in texts):
            return []
    paths = lane_paths(ctx, d, landing=True)
    if paths is None:
        raise LaneError(f'cannot read the paths {d["lane"]} changed')
    mine += [g for g in map(claim_path, ctx.cfg['lane_generated']) if g]  # LAND-GENERATED
    own = f'{folder}/' if folder else None
    return sorted(p for p in paths if not any(claim_holds(g, p) for g in mine)
                  and not (own and p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):])))  # LAND-RECORDS


def claims_check(target=None, staged=False, cwd='.'):
    """T-0875 (#102): lanes.py claims check [--staged]. In lane target (default: the lane holding cwd) rc 1 when a
    changed path meets another open lane's own claim, one `owned by` line each; append matches warn with rc 0. rc 0 and
    `not in a lane` outside a plugin lane, so one pre-commit hook serves the main checkout and every lane."""
    ctx = Ctx(cwd)
    lanes = discover(ctx)
    if target is None:
        d = next((x for x in lanes if x['owner'] and ctx.current and samepath(x['path'], ctx.current)), None)
        if d is None:
            return result(0, 'not in a lane')
    else:
        d, refusal = find(ctx, lanes, str(target))
        if refusal:
            return refusal
        if not d['owner'] or not d['exists']:
            return result(1, f'not a plugin lane with a tree: {d["path"]}', lane=d['lane'], path=d['path'])
    owned, append = claim_lines(ctx, lanes, d, staged)
    lines = owned + append + ([] if owned or append else [f'claims: {d["lane"]} meets no claim of another lane'])
    return result(1 if owned else 0, '\n'.join(lines), lane=d['lane'], path=d['path'], branch=d['branch'],
                  owned=owned, append=append)


def add_claim_parsers(sub):
    p = sub.add_parser('claim', help='record the paths a lane will create or change (T-0874)')
    p.add_argument('lane')
    p.add_argument('globs', nargs='*', metavar='GLOB')
    p.add_argument('--append', action='store_true', help='a shared append-only path: other append claims warn, not refuse')
    p.add_argument('--release', action='store_true', help="drop the lane's claims (all, or the globs given)")
    p = sub.add_parser('owners')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('claims', help='check the lane against the other lanes\' path claims (T-0875)')
    p.add_argument('ccmd', choices=['check'])
    p.add_argument('--staged', action='store_true', help='the staged paths (a pre-commit hook), not the whole lane diff')


def claims_cli(a):
    """The claim, claims check and owners commands; their exit code."""
    if a.cmd == 'claims':
        r = claims_check(staged=a.staged)
        print(r['message'])
        return r['rc']
    if a.cmd == 'claim':
        if a.release and a.append:
            print('lanes.py: claim --release takes no --append', file=sys.stderr)
            return 2
        if not a.release and not a.globs:
            print('lanes.py: claim needs at least one glob', file=sys.stderr)
            return 2
        r = release_claims(a.lane, a.globs) if a.release else claim_paths(a.lane, a.globs, append=a.append)
        print(r['message'])
        return r['rc']
    rows = owners()
    if a.json:
        print(json.dumps(rows, indent=2))
    for r in rows if not a.json else ():
        print(f'{r["glob"]}  {r["lane"]}  {r["mode"]}  {r["at"]}')
    if not rows and not a.json:
        print('none')
    return 0


def gate_rows():
    """The grant and queue rows of `gate_lock.py status --json` (read-only), or None when it cannot say."""
    r = run([sys.executable, str(HERE / 'gate_lock.py'), 'status', '--json'], HERE, timeout=20)
    try:
        d = json.loads(r.stdout) if r is not None and r.returncode == 0 else None
    except ValueError:
        d = None
    if not isinstance(d, dict):
        return None
    return [dict(g, state='running' if g.get('state') != 'dead' else 'dead') for g in d.get('grants') or []] + \
        [dict(q, state='queued' if q.get('state') == 'queued' else 'dead') for q in d.get('queue') or []]


def age_text(s):
    if s is None:
        return '-'
    s = max(0, int(s))
    for unit, n in (('d', 86400), ('h', 3600), ('m', 60)):
        if s >= n:
            return f'{s // n}{unit}'
    return f'{s}s'


def lane_status(cwd='.'):
    """T-0873 (#101): one read-only row per plugin lane: ahead and behind its into, whether it merges cleanly
    (git merge-tree --write-tree; '?' when git cannot say), uncommitted count, last commit time, newest mtime of an
    uncommitted file, its gate_lock grant or queue row (by cwd under the lane path), and the lanes whose changed paths
    meet its own. No fetch, no lock (GIT_OPTIONAL_LOCKS=0), no write."""
    saved = os.environ.get('GIT_OPTIONAL_LOCKS')
    os.environ['GIT_OPTIONAL_LOCKS'] = '0'
    try:
        ctx = Ctx(cwd)
        now = time.time()
        gates = gate_rows()
        rows, changed = [], {}
        held = read_claims(ctx)  # T-0874: read without the lock; status writes nothing
        for d in discover(ctx):
            if not d['owner']:
                continue
            b = d['branch'] if d['branch'] and has_ref(ctx.top, f'refs/heads/{d["branch"]}') else None
            ref = resolve_into(ctx, d['into'] or ctx.main, fetch=False)[0] if b else None
            ahead = behind = None
            merge = '?'
            if ref:
                n = (out(ctx.top, 'rev-list', '--left-right', '--count', f'{ref}...refs/heads/{b}') or '').split()
                if len(n) == 2 and all(x.isdigit() for x in n):
                    behind, ahead = int(n[0]), int(n[1])
                rc = git(ctx.top, 'merge-tree', '--write-tree', ref, f'refs/heads/{b}').returncode
                merge = {0: 'clean', 1: 'conflict'}.get(rc, '?')
            ct = out(ctx.top, 'log', '-1', '--format=%ct', f'refs/heads/{b}') if b else None
            commit = int(ct) if ct and ct.isdigit() else None
            dirty = change = None
            if d['exists']:
                r = git(d['path'], 'status', '--porcelain', '--untracked-files=all')
                if r.returncode == 0:
                    lines = [l for l in r.stdout.splitlines() if l]
                    dirty = len(lines)
                    for l in lines:
                        try:
                            m = os.lstat(os.path.join(d['path'], l[3:].split(' -> ')[-1].strip('"'))).st_mtime
                        except OSError:
                            continue
                        change = m if change is None else max(change, m)
            gate = None if gates is None else [
                dict(state=g['state'], name=g.get('name', '?'), pid=g.get('pid'), position=g.get('position'))
                for g in gates if g.get('cwd') and d['exists'] and under(g['cwd'], d['path'])]
            changed[d['path']] = lane_paths(ctx, d) or set()  # keyed by path: two lanes can share a leaf name
            rows.append(dict(lane=d['lane'], path=d['path'], branch=d['branch'], kind=d['kind'], into=d['into'],
                             ahead=ahead, behind=behind, merge=merge, uncommitted=dirty, last_commit=commit,
                             last_commit_age_s=None if commit is None else int(now - commit), last_change=change,
                             last_change_age_s=None if change is None else int(now - change), gate=gate,
                             claims=sorted(g for g, hs in held.items() for h in hs if samepath(h['path'], d['path']))))
        for r in rows:
            hits = {}
            for o in rows:  # a union per name: two lanes can share a leaf name
                if o['path'] != r['path']:
                    hits[o['lane']] = sorted(set(hits.get(o['lane'], ())) | (changed[r['path']] & changed[o['path']]))
            r['overlaps'] = {k: v for k, v in hits.items() if v}  # STATUS-OVERLAP
        return rows
    finally:
        if saved is None:
            os.environ.pop('GIT_OPTIONAL_LOCKS', None)
        else:
            os.environ['GIT_OPTIONAL_LOCKS'] = saved


def status_lines(rows):
    """The status table: a header and one line per row of lane_status."""
    def gate(r):
        if r['gate'] is None:
            return '?'
        g = r['gate'][0] if r['gate'] else None
        return '-' if g is None else f"{g['state']}{' #' + str(g['position']) if g['state'] == 'queued' and g['position'] else ''} {g['name']}"
    table = [('lane', 'branch', 'ahead/behind', 'merge', 'uncommitted', 'commit', 'changed', 'gate', 'claims', 'overlaps')]
    for r in rows:
        ab = '?' if r['ahead'] is None else f'+{r["ahead"]}/-{r["behind"]}'
        table.append((r['lane'], r['branch'] or '(detached)', ab, r['merge'],
                      '-' if r['uncommitted'] is None else str(r['uncommitted']), age_text(r['last_commit_age_s']),
                      age_text(r['last_change_age_s']), gate(r), ','.join(r.get('claims') or ()) or '-',
                      ' '.join(f'overlaps {k}' for k in sorted(r['overlaps'])) or '-'))
    w = [max(len(t[i]) for t in table) for i in range(len(table[0]) - 1)]
    return ['  '.join(c.ljust(w[i]) for i, c in enumerate(t[:-1])) + '  ' + t[-1] for t in table]


def still_open(root, ticket):
    """The `lane still open: <path> (branch <b>, <reason>)` lines for every plugin lane whose record lists the
    ticket or whose host name is <ticket>-solo. Prints nothing."""
    try:
        ctx = Ctx(root)
    except LaneError:
        return []
    lanes = discover(ctx)
    res = []
    for d in lanes:
        if not d['owner']:
            continue
        if ticket not in d['tickets'] and not (d['owner'] == 'host' and d['lane'] == f'{ticket}-solo'):
            continue
        if not d['exists'] and not (d['branch'] and has_ref(ctx.top, f'refs/heads/{d["branch"]}')):
            continue
        row, outcome, rc, info = evaluate(ctx, d, lanes, 'close', fetch=False)
        reason = f'landed: {info["how"]}' if rc == 0 and info else outcome
        res.append(f'lane still open: {d["path"]} (branch {d["branch"] or "none"}, {reason})')
    return res


def check(warn=False, cwd='.'):
    """(findings, rc): C1 placement (17.7, by real path, plus a stray nested tree), C2 ports, C3 record drift."""
    ctx = Ctx(cwd)
    top = ctx.top
    lanes = discover(ctx)
    tops = [w['path'] for w in ctx.wts if not w['bare']]
    tmps, hostdir = tmp_dirs(top), Path(top, *wtroot.CLAUDE)
    found = []
    for d in lanes:
        if not d['exists'] or d['owner'] or any(under(d['path'], t) for t in tmps) or under(d['path'], hostdir):
            continue
        for t in tops:
            if not samepath(t, d['path']) and under(d['path'], t):
                found.append(f'C1: {os.path.basename(d["path"])} is nested in {t} and is not a plugin lane: {d["path"]}')
                break
    outside = not plain_under(ctx.root, top)
    for d in lanes:
        if d['owner'] != 'record' or not d['exists']:
            continue
        if not under(d['path'], ctx.root) and not wtroot.is_legacy(d['path'], top):  # legacy roots read for one release
            found.append(f'C1: {d["lane"]} lies outside the lanes root {ctx.root}: {d["path"]}')
            continue
        if outside:
            for t in tops:
                if not samepath(t, d['path']) and under(d['path'], t):
                    found.append(f'C1: {d["lane"]} lies under the checkout {t} while lanes_root is outside it: {d["path"]}')
                    break
    held = {}
    ports = ctx.cfg['lane_ports']
    for d in lanes:
        if d['owner'] and d['port'] is not None:
            held.setdefault(d['port'], []).append(d['lane'])
            if ports and not (isinstance(d['port'], int) and ports[0] <= d['port'] <= ports[1]):
                found.append(f'C2: {d["lane"]} holds port {d["port"]} outside lane_ports {ports[0]}-{ports[1]}')
    for p, names in sorted(held.items(), key=lambda x: str(x[0])):
        if len(names) > 1:
            found.append(f'C2: port {p} is held by {", ".join(names)}')
    for d in lanes:
        if d['owner'] in ('record', 'host') and d['exists'] and d['record_branch'] and d['record_branch'] != d.get('tree_branch'):
            found.append(f'C3: {d["lane"]} record says branch {d["record_branch"]}, the tree has {d.get("tree_branch") or "a detached HEAD"}: {d["path"]}')
    return found, (1 if found and not warn else 0)


def port_of(path=None):
    p = Path(os.path.abspath(path or os.getcwd()))
    for q in [p] + list(p.parents):
        rec = read_json(q / RECORD)
        if rec is not None:
            if isinstance(rec.get('port'), int):
                return rec['port'], f'{rec["port"]}'
            return None, f'no port for lane {rec.get("lane") or q.name}'
        if (q / RECORD).exists():
            return None, f'unreadable {q / RECORD}'
    return None, f'no lane holds {p}'


def archive_entries(top):
    rows = []
    for line in (out(top, 'for-each-ref', '--format=%(refname) %(objecttype) %(objectname)', 'refs/archive') or '').splitlines():
        refname, typ, obj = line.split(' ', 2)
        rest = refname[len('refs/archive/'):]
        date, _, leaf = rest.partition('/')
        e = dict(ref=refname, date=date, leaf=leaf, branch=leaf, sha=obj, reason='', title='')
        if typ == 'tag':
            e['sha'] = out(top, 'rev-parse', refname + '^{commit}') or obj
            body = out(top, 'cat-file', 'tag', obj) or ''
            msg = body.split('\n\n', 1)[1] if '\n\n' in body else ''
            mlines = msg.splitlines()
            e['title'] = mlines[0] if mlines else ''
            for l in mlines[1:]:
                k, _, v = l.partition(': ')
                if k in ('reason', 'branch') and v:
                    e[k] = v
        rows.append(e)
    return rows


def archive_list(branch=None, cwd='.'):
    ctx = Ctx(cwd)
    rows = archive_entries(ctx.top)
    if branch:
        rows = [e for e in rows if e['branch'] == branch or e['leaf'] == branch or e['leaf'].startswith(branch + '.')]
    return rows


def archive_restore(spec, cwd='.'):
    ctx = Ctx(cwd)
    ref = 'refs/archive/' + spec
    e = next((x for x in archive_entries(ctx.top) if x['ref'] == ref), None)
    if e is None:
        return 1, f'no archive ref {ref}'
    b = e['branch']
    if has_ref(ctx.top, f'refs/heads/{b}'):
        return 1, f'branch {b} exists: not restored'
    r = git(ctx.top, 'branch', b, ref + '^{commit}')
    if r.returncode:
        return 1, f'git branch {b} failed: {err(r)}'
    return 0, f'restored {b} at {e["sha"]}'


def orphans(cwd='.'):
    """[(sha, ref or 'dangling', subject, changed-file count)] for each snapshot ref or dangling commit whose work
    is on no local branch by reachability or patch (git cherry). Read-only."""
    top = Ctx(cwd).top
    branches = [l for l in (out(top, 'for-each-ref', '--format=%(refname)', 'refs/heads') or '').splitlines() if l]
    cands = []
    for line in (out(top, 'for-each-ref', '--format=%(refname)') or '').splitlines():
        if not line or line.startswith(('refs/heads/', 'refs/remotes/')):
            continue
        sha = out(top, 'rev-parse', '--verify', '-q', line + '^{commit}')
        if sha:
            cands.append((sha, line))
    r = git(top, 'fsck', '--no-reflogs', '--connectivity-only', '--no-progress')
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[:2] == ['dangling', 'commit']:
            cands.append((parts[2], 'dangling'))
    rows = []
    for sha, ref in cands:
        unique = None
        for b in branches:
            plus = patch_landed(top, b, sha) or set()
            unique = plus if unique is None else unique & plus
            if not unique:
                break
        if unique is None:  # no local branch at all: everything is unique
            unique = {sha}
        if not unique:
            continue
        subject = out(top, 'log', '-1', '--format=%s', sha) or ''
        files = [f for f in (out(top, 'diff-tree', '--no-commit-id', '-r', '--name-only', '--root', '-m', '--first-parent', sha) or '').splitlines() if f]
        rows.append((sha, ref, subject, len(files)))
    return rows


# ---- CLI --------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog='lanes.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', metavar='{open,probe,close,finish,ready,sweep,list,status,who,check,port,archive,orphans,claim,claims,owners,selftest}')
    sub.required = True
    p = sub.add_parser('open')
    p.add_argument('name')
    p.add_argument('--agent', choices=AGENTS, help='the host this work belongs to; with no ticket it opens a standalone lane on <agent>/<name> (T-1254)')
    p.add_argument('--base')
    p.add_argument('--into')
    p.add_argument('--ticket', action='append', default=[])
    p.add_argument('--tickets', action='append', default=[], metavar='ID,ID',
                   help='comma-separated ticket ids, merged after any --ticket in order, duplicates dropped (T-0691)')
    p.add_argument('--kind', choices=KINDS, help='default: standalone with --agent and no ticket, else fanout')
    p.add_argument('--title')
    p.add_argument('--root')
    p.add_argument('--path')
    p.add_argument('--branch')
    p.add_argument('--no-claim', action='store_true')
    p.add_argument('--claim', action='store_true', help='claim each local ticket (tickets.py claim) and commit the claim in main first (T-0800)')
    p.add_argument('--by', metavar='AGENT', help='with --claim: the claimant (default: tickets.py claim\'s, $SDLC_HOST or the host)')
    p.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('probe')
    p.add_argument('name')
    p.add_argument('--agent', choices=AGENTS)
    p.add_argument('--ticket', action='append', default=[])
    p.add_argument('--kind', choices=KINDS, help='default: solo with --ticket, else standalone')
    for f in ('--base', '--into', '--path', '--branch'):
        p.add_argument(f)
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('close')
    p.add_argument('target')
    p.add_argument('--into')
    p.add_argument('--discard', action='store_true')
    p.add_argument('--force', action='store_true', help='remove the lane although an ignored file or a process in it would stop the close (T-1262)')
    p.add_argument('--dry-run', action='store_true')
    p = sub.add_parser('finish')
    p.add_argument('target')
    p.add_argument('--backup', metavar='REMOTE/REF')
    p.add_argument('--transcript', metavar='JSONL')
    p.add_argument('--verifier-transcript', metavar='JSONL')
    p.add_argument('--verifier-agent-id', metavar='ID', help='record the verifier from its sub-agent transcript and prune it (T-0800)')
    p.add_argument('--solo-agent-id', metavar='ID', help='record the solo from its sub-agent transcript and prune it (T-0800)')
    p.add_argument('--no-ticket', action='store_true', help='land a lane with no ticket behind the land gate, no verdict and no close (T-0821)')
    p.add_argument('--allow-root', action='store_true', help='with --no-ticket, land new or changed host-loaded root files (.mcp.json, .claude/**, AGENTS.md ...) on purpose (T-0942)')
    p.add_argument('--force', action='store_true', help='close the lane although an ignored file or a process in it would stop it (T-1262)')
    p.add_argument('--approved', metavar='"WHO: WHY"', help='land the loosened checks finish listed with write_areas: on (T-1297), or a change main\'s own checks refused with gate_files: (T-1298): who approved it, and why')
    p = sub.add_parser('ready')
    p.add_argument('target', nargs='?')
    p.add_argument('--ticket')
    p.add_argument('--notify-cmd', metavar='CMD', help='shell command run in the main checkout after the pin, with SDLC_READY_TICKET, SDLC_READY_SHA, SDLC_READY_PATH')
    p = sub.add_parser('sweep')
    p.add_argument('--apply', action='store_true')
    p.add_argument('--delete-branches', action='store_true', help='with --apply, also delete the local branch of each removed tree, after its archive ref (T-1254)')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('list')
    p.add_argument('--all', action='store_true')
    p.add_argument('--ready', action='store_true')
    p.add_argument('--stale', action='store_true')
    p.add_argument('--fail', action='store_true')
    p.add_argument('--json', action='store_true')
    p.add_argument('--overlap', nargs='+', metavar='PATH', help='each open lane whose diff from its base touches a path (T-0821)')
    p = sub.add_parser('status')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('who')
    p.add_argument('--json', action='store_true')
    p = sub.add_parser('check')
    p.add_argument('--warn', action='store_true')
    p = sub.add_parser('port')
    p.add_argument('path', nargs='?')
    p = sub.add_parser('archive')
    asub = p.add_subparsers(dest='acmd', metavar='{list,restore}')
    asub.required = True
    q = asub.add_parser('list')
    q.add_argument('branch', nargs='?')
    q = asub.add_parser('restore')
    q.add_argument('spec', metavar='<date>/<branch>')
    sub.add_parser('orphans')
    add_claim_parsers(sub)  # T-0874: claim and owners; T-0875: claims check
    st = sub.add_parser('selftest')
    st.add_argument('--shard', metavar='I/N', help='run shard I of N of the cases (check.sh pool jobs, T-0860)')
    st.add_argument('--list', action='store_true', help='print the case names (of the shard) and run nothing')
    a = ap.parse_args(argv)
    if a.cmd == 'open' and a.claim and (a.dry_run or a.no_claim):
        ap.error('--claim takes no --dry-run or --no-claim')
    if a.cmd == 'open' and a.by and not a.claim:
        ap.error('--by needs --claim')
    if a.cmd == 'sweep' and a.delete_branches and not a.apply:
        ap.error('--delete-branches needs --apply')
    if a.cmd == 'list' and a.fail and not a.stale:
        ap.error('--fail needs --stale')
    if a.cmd == 'list' and a.ready and (a.all or a.stale):
        ap.error('--ready takes no --all or --stale')
    if a.cmd == 'list' and a.overlap and (a.all or a.stale or a.ready or a.json):
        ap.error('--overlap takes no --all, --stale, --ready or --json')
    if a.cmd == 'finish' and a.approved is not None:
        import dispatch  # local as in agent_flags
        a.approved = ' '.join(a.approved.split())
        if not dispatch.APPROVAL_RE.match(a.approved):  # LOOSE-WHO
            ap.error('--approved takes "<who: why>": who approved, a colon, and why')
        if a.no_ticket:  # LOOSE-TICKET
            ap.error('--approved takes a lane with a ticket, whose ## Outcome keeps it')
    if a.cmd == 'selftest':
        try:
            shards.parse_spec(a.shard) if a.shard else None
        except ValueError as e:
            print(f'lanes.py: {e}', file=sys.stderr)
            return 2
        return selftest(a.shard, a.list)
    if plugin_min.check_stale(warn_only=a.cmd in plugin_min.READ_ONLY):  # T-0808, T-0877: an older cache folder refuses
        return 2
    try:
        if a.cmd == 'open':
            ids = merge_tickets(a.ticket, a.tickets)
            a.kind = a.kind or ('standalone' if a.agent and not ids else 'fanout')
            if a.kind == 'live' and (ids or a.claim):  # T-0870: before claim_tickets writes a claim
                print('kind live takes no --ticket or --claim: a ticket lane is --kind solo --ticket <id> --claim')
                return 1
            if a.claim and ids:  # T-1254: a lane to reuse, or a host's checkout, must not be claimed for a second one
                spot = locate(Ctx('.'), a.name, a.kind, ids, family(a.agent or tickets.claim_by('', os.environ)),
                              a.by or a.agent or tickets.claim_by('', os.environ), bool(a.by or a.agent), a.base, a.into, a.path,
                              a.branch, Path('.', a.root or '.sdlc'), True)
                if spot['action'] != 'open':
                    print({'stay': f'stay in {spot["path"]}: ', 'blocked': '', 'reuse': f'reused {spot["lane"]} at {spot["path"]} '
                           f'(branch {spot["branch"]}, into {spot["into"]}); no lane opened: '}[spot['action']] + spot['reason'])
                    return 0 if spot['action'] == 'reuse' else 1
            undo = []
            if a.claim:
                r = claim_tickets(ids, a.root or '.sdlc', a.by)
                print(r['message'])
                if r['rc']:
                    return r['rc']
                undo = r['claimed'] if Ctx('.').cfg['write_areas'] else []
            try:
                r = open_lane(a.name, base=a.base, into=a.into, tickets=ids, kind=a.kind, title=a.title, root=a.root,
                              dry_run=a.dry_run, path=a.path, branch=a.branch, check_claim=not a.no_claim,
                              record_branch=True, lock=True, agent=a.agent, steer=True)
            except (LaneError, OSError) as e:
                if not undo:
                    raise
                r = result(1, f'lanes.py: {e}')
            print(r['message'])
            if r['rc'] and undo:  # AREA-UNCLAIM
                print('\n'.join(unclaim_tickets(undo, a.root or '.sdlc')))
            return r['rc']
        if a.cmd == 'probe':
            r = probe(a.name, a.kind, a.ticket, a.agent, base=a.base, into=a.into, path=a.path, branch=a.branch)
            print(json.dumps(r, indent=2) if a.json else '\n'.join(probe_lines(r)))
            return 1 if r['action'] == 'blocked' else 0
        if a.cmd == 'close':
            r = close_lane(a.target, into=a.into, discard=a.discard, dry_run=a.dry_run, force=a.force)
            print(r['message'])
            return r['rc']
        if a.cmd == 'finish':
            return finish(a.target, backup=a.backup, transcript=a.transcript, verifier_transcript=a.verifier_transcript,
                          solo_agent_id=a.solo_agent_id, verifier_agent_id=a.verifier_agent_id, no_ticket=a.no_ticket,
                          allow_root=a.allow_root, force=a.force, approved=a.approved)
        if a.cmd == 'ready':
            r = ready(a.target, ticket=a.ticket, notify_cmd=a.notify_cmd)
            print(r['message'])
            return r['rc']
        if a.cmd == 'status':
            rows = lane_status()
            print(json.dumps(rows, indent=2) if a.json else '\n'.join(status_lines(rows)))
            return 0
        if a.cmd == 'who':
            hits = who()
            if a.json:
                print(json.dumps(dict(who='factory' if hits else 'none', hits=hits), indent=2))
            for h in hits if not a.json else ():
                print(f'factory {h["session"]} {h["evidence"]}')
            if not hits and not a.json:
                print('none')
            return 0
        if a.cmd == 'list' and a.overlap:
            for lane, path in overlap(a.overlap):
                print(f'overlap {lane} {path}')
            for lane, glob, mode in claimed(a.overlap):  # T-0874
                print(f'claimed {lane} {glob}' + (' (append)' if mode == 'append' else ''))
            return 0
        if a.cmd == 'list' and a.ready:
            rows = ready_rows()
            if a.json:
                print(json.dumps(rows, indent=2))
            for r in rows if not a.json else ():
                print(f'{r["ticket"]}  {r["lane"] or "(no lane)"}  {r["sha"]}  {r["path"] or "-"}' + ('  stale' if r['stale'] else ''))
            return 0
        if a.cmd == 'sweep':
            res, rc = sweep(apply=a.apply, branches=a.delete_branches)
            if a.json:
                print(json.dumps(res, indent=2))
            for r in res if not a.json else ():
                print(r['message'] + ('\n' + r['detail'] if r.get('detail') else ''))
            return rc
        if a.cmd == 'list':
            rows = list_lanes(all_=a.all, stale=a.stale)
            if a.json:
                print(json.dumps(rows, indent=2))
            else:
                for r in rows:
                    print(f'{r["state"]:<16} {r["lane"]}  {r["branch"] or "(detached)"}  {r["path"]}' +
                          (f'  {r["description"]}' if r['description'] else '') +
                          (f'  {r["ticket"]} verifier {r["verdict"] or "none"}' if r['ticket'] else ''))
            return 1 if (a.stale and a.fail and rows) else 0
        if a.cmd == 'check':
            found, rc = check(warn=a.warn)
            for f in found:
                print(f)
            if not found:
                print('check: ok')
            return rc
        if a.cmd == 'port':
            port, msg = port_of(a.path)
            print(msg, file=sys.stdout if port else sys.stderr)
            return 0 if port else 1
        if a.cmd == 'archive':
            if a.acmd == 'list':
                for e in archive_list(a.branch):
                    print(f'{e["date"]} {e["branch"]} {e["sha"]} {e["reason"] or "-"} {e["title"]}'.rstrip())
                return 0
            rc, msg = archive_restore(a.spec)
            print(msg)
            return rc
        if a.cmd in ('claim', 'claims', 'owners'):
            return claims_cli(a)
        if a.cmd == 'orphans':
            for sha, ref, subject, n in orphans():
                print(f'{sha} {ref} {subject} ({n} files)')
            return 0
    except LaneError as e:
        print(f'lanes.py: {e}', file=sys.stderr)
        return 1
    return 2


def selftest(spec=None, listing=False):
    """Run or list the cases of lanes_tests/; no other command loads that folder."""
    import lanes_tests
    return lanes_tests.run_tests(spec, listing)


if __name__ == '__main__':
    sys.exit(main())
