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
import argparse, contextlib, datetime, fcntl, fnmatch, importlib.util, io, json, os, pathlib, re, shlex, shutil, signal, socket, subprocess, sys, tempfile, time, urllib.parse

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


# ---- selftest ---------------------------------------------------------------------------------------------

class Fixture:
    """One throwaway repo with a local bare origin; all git runs with cwd inside it."""
    n = 0

    def __init__(self, base, script, label):
        Fixture.n += 1
        self.dir = Path(base) / f'{label}-{Fixture.n}'
        self.dir.mkdir(parents=True)
        self.script = script
        self.sh(['git', 'init', '-q', '--bare', 'origin.git'], self.dir)
        self.sh(['git', 'init', '-q', '-b', 'main', 'repo'], self.dir)
        self.top = Path(os.path.realpath(str(self.dir / 'repo')))
        self.commit('init', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/\n', 'README': 'r\n', 'old.txt': 'old\n',
                             'keep.txt': 'keep\n'})
        self.g('remote', 'add', 'origin', str(self.dir / 'origin.git'))
        self.g('push', '-q', 'origin', 'main')

    def sh(self, cmd, cwd, env=None):
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env)
        if r.returncode:
            raise LaneError(f'{" ".join(cmd)}: {r.stderr.strip()}')
        return r.stdout.strip()

    def g(self, *a, cwd=None, env=None):
        return self.sh(['git', *a], cwd or self.top, env)

    def ok(self, *a, cwd=None):
        return subprocess.run(['git', *a], cwd=str(cwd or self.top), capture_output=True, text=True).returncode == 0

    def write(self, files, cwd=None):
        for k, v in files.items():
            p = Path(cwd or self.top) / k
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(v)

    def commit(self, msg, files=None, cwd=None, days=3):
        if files:
            self.write(files, cwd)
            self.g('add', '--', *files, cwd=cwd)
        ts = f'@{int(time.time() - days * 86400)} +0000'
        env = dict(os.environ, GIT_AUTHOR_DATE=ts, GIT_COMMITTER_DATE=ts)
        self.g('commit', '-q', '--allow-empty', '-m', msg, cwd=cwd, env=env)

    def lanes(self, *a, cwd=None, env=None):
        e = dict(os.environ)
        e.update(env or {})
        r = subprocess.run([sys.executable, str(self.script), *a], cwd=str(cwd or self.top), capture_output=True,
                           text=True, env=e, timeout=300)
        return r.returncode, (r.stdout + r.stderr).strip()

    def tree(self, leaf):
        return wtroot.default_root(self.top) / leaf

    def open(self, name, ticket=None, *extra, keep_lock=False):
        """Open a lane with the CLI; unless keep_lock, unlock it as its worker's ready would (T-0589)."""
        args = ['open', name] + (['--ticket', ticket] if ticket else []) + list(extra)
        rc, o = self.lanes(*args)
        if rc:
            raise LaneError(f'open {name} failed: {o}')
        m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
        if not keep_lock:
            self.ok('worktree', 'unlock', m.group(2))  # an unlocked tree (an integration lane) fails harmlessly
        return m.group(1), Path(m.group(2)), m.group(3)

    def work(self, tree, files=None, days=3):
        self.commit('work', files or {'f-%s.txt' % Path(tree).name: 'x\n'}, cwd=tree, days=days)

    def merge(self, branch, squash=False):
        if squash:
            self.g('merge', '--squash', '-q', f'refs/heads/{branch}')
            self.commit('squash')
        else:
            self.g('merge', '--no-ff', '-q', '-m', f'merge {branch}', f'refs/heads/{branch}')

    def archive_refs(self):
        return [l for l in self.g('for-each-ref', '--format=%(refname)', 'refs/archive').splitlines() if l]

    def ticket(self, num, title, claimed=False, status='ready'):
        cb = 'claimed_by: claude 2026-10-11\n' if claimed else ''
        self.write({f'.sdlc/{num:04d}-t/handoff.md': f'---\nid: T-{num}\ntitle: "{title}"\ntype: feature\nstatus: {status}\n'
                                                    f'size: L1\npriority: P2\ndepends: []\ncreated: 2026-10-11\n{cb}---\n\nbody\n'})


def today():
    return utcnow().strftime('%Y-%m-%d')


def case_row1(script, base):
    t = Fixture(base, script, 'row1')
    t.g('worktree', 'add', '-q', '-b', 'manual', str(t.dir / 'manual'))
    rc, o = t.lanes('close', str(t.dir / 'manual'))
    fails = [] if rc == 2 and 'not a plugin lane: ' in o else [f'row 1: want exit 2 and not a plugin lane, got {rc}: {o}']
    if not (t.dir / 'manual').is_dir() or not t.ok('rev-parse', '--verify', 'refs/heads/manual'):
        fails.append('row 1: the manual tree or branch changed')
    return fails


def case_row2(script, base):
    t = Fixture(base, script, 'row2')
    rc, o = t.lanes('close', 'nosuch')
    return [] if rc == 1 and o == 'no lane nosuch' else [f'row 2: got {rc}: {o}']


def case_row3(script, base):
    t = Fixture(base, script, 'row3')
    t.write({'.worktrees/host/h3.lane.json': json.dumps(dict(lane='h3', kind='host', branch='worktree-h3', into='main'))})
    t.g('worktree', 'add', '-q', '-b', 'worktree-h3', str(t.dir / 'other'))
    rc, o = t.lanes('close', 'h3')
    return [] if rc == 1 and o.startswith('branch worktree-h3 checked out at ') else [f'row 3: got {rc}: {o}']


def case_row4(script, base):
    t = Fixture(base, script, 'row4')
    t.open('wave/1', None, '--kind', 'integration')
    leaf, _, _ = t.open('a', 'T-4', '--base', 'wave/1')
    rc, o = t.lanes('close', 'wave/1')
    return [] if rc == 1 and o == f'lanes still open into wave/1: {leaf}' else [f'row 4: got {rc}: {o}']


def case_row5(script, base):
    t = Fixture(base, script, 'row5')
    leaf, tree, b = t.open('a', 'T-5')
    t.work(tree)
    fails = []
    rc, o = t.lanes('close', leaf, '--into', 'refs/remotes/origin/nope')
    if not (rc == 1 and o.startswith('cannot decide: ')):
        fails.append(f'row 5 (unresolvable into): got {rc}: {o}')
    tree_sha = subprocess.run(['git', 'mktree'], cwd=str(t.top), input='', capture_output=True, text=True).stdout.strip()
    c = t.g('commit-tree', tree_sha, '-m', 'orphan')
    t.g('update-ref', 'refs/heads/orphan', c)
    rc, o = t.lanes('close', leaf, '--into', 'orphan')
    if not (rc == 1 and o.startswith('cannot decide: ')):
        fails.append(f'row 5 (unrelated into, failed diff) closed or gave another outcome: {rc}: {o}')
    if not tree.is_dir() or not t.ok('rev-parse', '--verify', f'refs/heads/{b}'):
        fails.append('row 5: the lane was closed')
    return fails


def case_row6(script, base):
    t = Fixture(base, script, 'row6')
    leaf, tree, b = t.open('a', 'T-6')
    t.work(tree)
    t.merge(b)
    (tree / 'keep.txt').write_text('edited\n')
    rc, o = t.lanes('close', leaf)
    fails = [] if rc == 1 and o == f'uncommitted changes in {leaf}: keep.txt' else [f'row 6: dirty lane closed or other outcome: {rc}: {o}']
    if not tree.is_dir():
        fails.append('row 6: the dirty lane was closed')
    return fails


def case_row9(script, base):
    t = Fixture(base, script, 'row9')
    leaf, tree, b = t.open('a', 'T-9')
    t.work(tree)
    t.merge(b)
    t.write({'.sdlc/note.md': 'kept\n', '.sdlc/runtime/.gitignore': '*\n', '.sdlc/runtime/tasks/x/verifier-L1.md': 'kept\n', '.sdlc/runtime/tasks/x/run.log': 'noise\n'}, cwd=tree)
    rc, o = t.lanes('close', leaf)
    fails = [] if rc == 0 and o == f'closed {leaf} (ancestor)' else [f'row 9: got {rc}: {o}']
    if tree.exists() or t.ok('rev-parse', '--verify', f'refs/heads/{b}'):
        fails.append('row 9: the tree or branch is still there')
    if f'refs/archive/{today()}/{b}' not in t.archive_refs():
        fails.append(f'row 9: no archive ref, have {t.archive_refs()}')
    if not (t.top / '.git' / 'sdlc-lane-archive' / leaf / '.sdlc' / 'note.md').is_file():
        fails.append('row 9: the .sdlc file was not archived')
    if not (t.top / '.git' / 'sdlc-lane-archive' / leaf / '.sdlc' / 'runtime' / 'tasks' / 'x' / 'verifier-L1.md').is_file():
        fails.append('row 9: the runtime records were not archived')
    if (t.top / '.git' / 'sdlc-lane-archive' / leaf / '.sdlc' / 'runtime' / 'tasks' / 'x' / 'run.log').exists():
        fails.append('row 9: a runtime log was archived')
    if t.g('for-each-ref', 'refs/tags'):
        fails.append('row 9: a ref under refs/tags was created')
    return fails


def case_work_root(script, base):
    """T-0626: under `work_root: docs/work` an untracked ticket folder there is trail like .sdlc/, not dirt, and
    close archives it with the .sdlc files."""
    t = Fixture(base, script, 'workroot')
    leaf, tree, b = t.open('a', 'T-13')
    t.work(tree)
    t.merge(b)
    t.write({'.sdlc/config': 'work_root: docs/work\n', 'docs/work/0002-b/handoff.md': 'trail\n'}, cwd=tree)
    rc, o = t.lanes('close', leaf)
    fails = [] if rc == 0 and o == f'closed {leaf} (ancestor)' else [f'work root: got {rc}: {o}']
    if not (t.top / '.git' / 'sdlc-lane-archive' / leaf / 'docs' / 'work' / '0002-b' / 'handoff.md').is_file():
        fails.append('work root: the untracked docs/work ticket was not archived')
    return fails


def case_carry(script, base):
    """T-0566: close carries a lane ticket's runtime records into the main checkout, keeps a newer main file, and a
    discarded lane carries nothing."""
    t = Fixture(base, script, 'carry')
    fails = []
    for num, discard in ((8, False), (9, True)):
        t.ticket(num, f'T{num}', claimed=True, status='claimed')
        leaf, tree, b = t.open(f'c{num}', f'T-{num}')
        t.work(tree)
        if not discard:
            t.merge(b)
        key = f'.sdlc/runtime/tasks/{num:04d}-t'
        t.write({f'.sdlc/{num:04d}-t/handoff.md': (t.top / f'.sdlc/{num:04d}-t/handoff.md').read_text(),
                 '.sdlc/runtime/.gitignore': '*\n', f'{key}/verifier-L2.md': 'lane\n', f'{key}/runs.jsonl': 'lane\n'}, cwd=tree)
        t.write({f'{key}/runs.jsonl': 'main\n'})
        future = time.time() + 3600
        os.utime(t.top / key / 'runs.jsonl', (future, future))
        rc, o = t.lanes('close', leaf, *(['--discard'] if discard else []))
        carried = [ln[len('records: '):] for ln in o.splitlines() if ln.startswith('records: ')]
        got = (t.top / key / 'verifier-L2.md').is_file()
        if discard:
            if rc or carried or got:
                fails.append(f'carry: a discarded lane carried records: {rc}: {o}')
            continue
        if rc or len(carried) != 1 or not samepath(carried[0], t.top / key) or not got:
            fails.append(f'carry: the lane records did not reach the main checkout: {rc}: {o}')
        if (t.top / key / 'runs.jsonl').read_text() != 'main\nlane\n':
            fails.append('carry: a main runs.jsonl newer than the lane copy was overwritten or missed the lane row (T-0775)')
    return fails


def case_carry_work_root(script, base):
    """T-0639: under `work_root: docs/work` the ticket folder sits outside .sdlc, and close still carries its runtime
    records into the main checkout's records dir."""
    t = Fixture(base, script, 'carrywr')
    num = 8
    leaf, tree, b = t.open('c8', f'T-{num}')
    t.work(tree)
    t.merge(b)
    key = f'.sdlc/runtime/tasks/{num:04d}-t'
    t.write({'.sdlc/config': 'work_root: docs/work\n'})
    t.write({'.sdlc/config': 'work_root: docs/work\n', '.sdlc/runtime/.gitignore': '*\n', f'{key}/verifier-L2.md': 'lane\n',
             f'docs/work/{num:04d}-t/handoff.md': f'---\nid: T-{num}\ntitle: "T8"\ntype: feature\nstatus: claimed\nsize: L1\n'
                                                f'priority: P2\ndepends: []\ncreated: 2026-10-11\n---\n\nbody\n'}, cwd=tree)
    rc, o = t.lanes('close', leaf)
    carried = [ln[len('records: '):] for ln in o.splitlines() if ln.startswith('records: ')]
    if rc or len(carried) != 1 or not samepath(carried[0], t.top / key) or not (t.top / key / 'verifier-L2.md').is_file():
        return [f'carry work root: the lane records did not reach the main checkout: {rc}: {o}']
    return []


def stub_env(base, data):
    p = Path(base) / f'gh-{time.time_ns()}.json'
    p.write_text(json.dumps(data))
    return {'LANES_STUB_GH': str(p)}


def case_prmerged(script, base):
    t = Fixture(base, script, 'pr')
    leaf, tree, b = t.open('a', 'T-7')
    t.work(tree)
    tip = t.g('rev-parse', f'refs/heads/{b}')
    t.g('remote', 'add', 'hub', 'git@github.com:Acme/widget.git')
    here = {'ref': 'main', 'repo': {'full_name': 'acme/Widget'}}
    rc, o = t.lanes('close', leaf, env=stub_env(base, [{'head': {'sha': tip}, 'base': here, 'merged_at': None}]))
    if rc == 0 or tree.exists() is False:
        return [f'row pr merged: a closed, unmerged PR at the tip counted as merged: {rc}: {o}']
    rc, o = t.lanes('close', leaf, env=stub_env(base, [{'head': {'sha': tip}, 'base': here, 'merged_at': '2026-12-01T00:00:00Z'}]))
    return [] if rc == 0 and o == f'closed {leaf} (pr merged)' and not tree.exists() else [f'row pr merged: got {rc}: {o}']


def case_row10(script, base):
    t = Fixture(base, script, 'row10')
    leaf, tree, b = t.open('a', 'T-10')
    t.work(tree)
    t.merge(b, squash=True)
    rc, o = t.lanes('close', leaf)
    if rc != 1 or not o.startswith(f'kept {leaf}: no merged pull request from {b}; equal files in main do not prove') or not tree.is_dir():
        return [f'row 10: want a squash with no evidence kept (T-1281), got {rc}: {o}']
    rc, o = t.lanes('close', leaf, '--discard')
    return [] if rc == 0 and o.startswith(f'closed {leaf} (discarded ') and not tree.exists() else [f'row 10 discard: got {rc}: {o}']


def case_row11(script, base):
    t = Fixture(base, script, 'row11')
    leaf, tree, b = t.open('a', 'T-11')
    t.work(tree, {'new.md': 'n\n'})
    rc, o = t.lanes('close', leaf)
    return [] if rc == 1 and o == f'not landed in main: first new.md; merge it or --discard' and tree.is_dir() else [f'row 11: got {rc}: {o}']


def case_rename(script, base):
    t = Fixture(base, script, 'rename')
    leaf, tree, b = t.open('a', 'T-12')
    t.g('mv', 'old.txt', 'new.txt', cwd=tree)
    t.commit('rename', cwd=tree)
    t.commit('copy', {'new.txt': 'old\n'})
    rc, o = t.lanes('close', leaf)
    return [] if rc == 1 and o.startswith('not landed in main: first old.txt') and tree.is_dir() else [f'rename case closed or other outcome: {rc}: {o}']


def case_deleted(script, base):
    t = Fixture(base, script, 'deleted')
    leaf, tree, b = t.open('a', 'T-13')
    t.g('rm', '-q', 'keep.txt', cwd=tree)
    t.commit('delete', cwd=tree)
    rc, o = t.lanes('close', leaf)
    return [] if rc == 1 and o.startswith('not landed in main: first keep.txt') and tree.is_dir() else [f'deleted-file case closed or other outcome: {rc}: {o}']


def case_row12(script, base):
    t = Fixture(base, script, 'row12')
    leaf, tree, b = t.open('a', 'T-14')
    t.work(tree)
    tip = t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('close', leaf, '--discard')
    fails = [] if rc == 0 and o == f'closed {leaf} (discarded {tip})' else [f'row 12: got {rc}: {o}']
    ref = f'refs/archive/{today()}/{b}'
    if ref not in t.archive_refs() or 'reason: discarded' not in t.g('cat-file', '-p', ref):
        fails.append('row 12: no archive tag with reason discarded')
    if t.ok('rev-parse', '--verify', f'refs/heads/{b}') or tree.exists():
        fails.append('row 12: the branch or tree is still there')
    return fails


def case_sweep(script, base):
    """Rows 7, 8, recent, in use and locked in sweep, and C5: only the landed lane goes."""
    t = Fixture(base, script, 'sweep')
    land = t.open('land', 'T-20')
    t.work(land[1])
    t.merge(land[2])
    empty = t.open('empty', 'T-21')
    host = t.top / '.claude' / 'worktrees' / 'h8'
    t.g('worktree', 'add', '-q', '-b', 'worktree-h8', str(host))
    t.write({'.worktrees/host/h8.lane.json': json.dumps(dict(lane='h8', kind='host', branch='worktree-h8', into='main'))})
    t.work(host)
    t.merge('worktree-h8')
    recent = t.open('recent', 'T-22')
    t.work(recent[1], days=0)
    t.merge(recent[2])
    inuse = t.open('inuse', 'T-23')
    t.work(inuse[1])
    t.merge(inuse[2])
    locked = t.open('locked', 'T-24')
    t.work(locked[1])
    t.merge(locked[2])
    t.g('worktree', 'lock', '--reason', 'run-x T-24', str(locked[1]))
    unl = t.open('unl', 'T-25')
    t.work(unl[1])
    dirty = t.open('dirty', 'T-26')
    t.work(dirty[1])
    t.merge(dirty[2])
    (dirty[1] / 'keep.txt').write_text('edited\n')
    t.g('worktree', 'add', '-q', '-b', 'manual2', str(t.dir / 'manual2'))
    t.write({'.sdlc/runtime/prune.json': json.dumps([dict(name='h8', recorded_at=utcnow().isoformat())])})
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)', str(inuse[1])])
    try:
        rc, dry = t.lanes('sweep')
        before = t.archive_refs() + ([] if land[1].is_dir() else ['the landed tree went in the dry run'])
        rc2, o = t.lanes('sweep', '--apply')
    finally:
        child.terminate()
        child.wait()
    fails = []
    if f'would close {land[0]} (ancestor)' not in dry or before:
        fails.append(f'sweep dry run changed something or did not report: {dry}')
    want = {'row 7': f'kept {empty[0]}: no commits', 'row 8': 'kept h8: agent not pruned',
            'row recent': f'kept {recent[0]}: recent', 'row in use': f'kept {inuse[0]}: in use by pid {child.pid}',
            'row locked': f'kept {locked[0]}: locked: run-x T-24', 'C5': f'closed {land[0]} (ancestor)'}
    for k, line in want.items():
        if line not in o.splitlines():
            fails.append(f'{k}: sweep printed no {line!r}: {o}')
    if f'kept {unl[0]}: not landed in main' not in o or f'kept {dirty[0]}: uncommitted changes in {dirty[0]}: keep.txt' not in o:
        fails.append(f'C5: the unlanded or dirty lane was not kept: {o}')
    gone = [x[0] for x in (land, empty, recent, inuse, locked, unl, dirty) if not x[1].exists()]
    if rc2 or gone != [land[0]] or not host.is_dir() or not (t.dir / 'manual2').is_dir() or t.archive_refs() or not t.ok('rev-parse', '--verify', f'refs/heads/{land[2]}'):
        fails.append(f'C5: want only the {land[0]} tree gone, its branch kept and no archive ref; gone {gone}, refs {t.archive_refs()}, rc {rc2}')
    rc, o = t.lanes('close', locked[0])
    if not (rc == 1 and o == 'locked: run-x T-24'):
        fails.append(f'row locked: close of a locked lane did not refuse: {rc}: {o}')
    return fails


def case_c1_nested(script, base):
    t = Fixture(base, script, 'c1')
    fails = []
    t.g('worktree', 'add', '-q', '-b', 'x', str(t.top / 'stray'))
    rc, o = t.lanes('check')
    if rc != 1 or 'stray' not in o:
        fails.append(f'C1: a stray nested tree passed: {rc}: {o}')
    t.g('worktree', 'remove', '--force', str(t.top / 'stray'))
    t.open('a', 'T-30')
    rc, o = t.lanes('check')
    if rc != 0:
        fails.append(f'C1: a lane from open failed check: {o}')
    t.g('worktree', 'add', '-q', '-b', 'lane/T-31-e', str(t.top / 'elsewhere' / 'T-31-e'))
    t.write({'elsewhere/T-31-e/.lane.json': json.dumps(dict(lane='T-31-e', kind='fanout', branch='lane/T-31-e', into='main'))})
    rc, o = t.lanes('check')
    if rc != 1 or 'T-31-e' not in o:
        fails.append(f'C1: a lane record outside the lanes root passed: {rc}: {o}')
    return fails


def case_c1_outside(script, base):
    t = Fixture(base, script, 'c1out')
    fails = []
    t.write({'.sdlc/config': 'lanes_root: ../outside\n'})
    leaf, tree, b = t.open('a', 'T-32', '--root', '.none')
    rc, o = t.lanes('check')
    if rc != 0 or not str(tree).startswith(str(t.dir / 'outside')):
        fails.append(f'C1: a lane under ../outside failed: {rc}: {o} ({tree})')
    t.g('worktree', 'add', '-q', '-b', 'lane/T-33-x', str(t.top / '.worktrees' / 'x'))
    t.write({'.worktrees/x/.lane.json': json.dumps(dict(lane='x', kind='fanout', branch='lane/T-33-x', into='main'))})
    rc, o = t.lanes('check')
    if rc != 1 or ' x ' not in o + ' ':
        fails.append(f'C1: a lane under the checkout passed with lanes_root outside: {rc}: {o}')
    t.g('worktree', 'remove', '--force', str(t.top / '.worktrees' / 'x'))
    moved = t.top / '.worktrees' / 'moved'
    os.rename(str(t.dir / 'outside'), str(moved))
    os.symlink(str(moved), str(t.dir / 'outside'))
    rc, o = t.lanes('check')
    if rc != 1 or leaf not in o:
        fails.append(f'C1 passed a symlinked path: a lane really under the checkout passed: {rc}: {o}')
    return fails


def case_c2(script, base):
    t = Fixture(base, script, 'c2')
    fails = []
    la, ta, ba = t.open('a', 'T-34')
    lb, tb, bb = t.open('b', 'T-35')
    for tr in (ta, tb):
        rec = json.loads((tr / RECORD).read_text())
        rec['port'] = 7400
        (tr / RECORD).write_text(json.dumps(rec))
    rc, o = t.lanes('check')
    if rc != 1 or 'port 7400' not in o:
        fails.append(f'C2: two records on one port passed: {rc}: {o}')
    t.work(ta)
    t.merge(ba)
    t.lanes('close', la)
    rc, o = t.lanes('check')
    if rc != 0:
        fails.append(f'C2: one record on 7400 after a close failed: {o}')
    t.write({'.sdlc/config': 'lane_ports: 7500-7510\n'})
    rc, o = t.lanes('check')
    if rc != 1 or 'outside lane_ports' not in o:
        fails.append(f'C2: a port outside lane_ports passed: {rc}: {o}')
    t.write({'.sdlc/config': 'lane_ports: 47600-47699\n'})
    rec = json.loads((tb / RECORD).read_text())
    rec['port'] = 47699
    (tb / RECORD).write_text(json.dumps(rec))
    l1 = t.open('p1', 'T-36', '--root', '.none')
    l2 = t.open('p2', 'T-37', '--root', '.none')
    ports = [json.loads((x[1] / RECORD).read_text())['port'] for x in (l1, l2)]
    rc1, o1 = t.lanes('port', str(l1[1]))
    rc2, o2 = t.lanes('port', cwd=l2[1])
    rc3, o3 = t.lanes('port', str(t.top))
    if None in ports or ports[0] == ports[1] or o1 != str(ports[0]) or o2 != str(ports[1]) or rc3 != 1:
        fails.append(f'C2: open picked ports {ports}; port printed {o1!r}, {o2!r}; outside a lane rc {rc3}')
    rc, o = t.lanes('check')
    if rc != 0:
        fails.append(f'C2: ports from open failed check: {o}')
    return fails


def case_c3(script, base):
    t = Fixture(base, script, 'c3')
    leaf, tree, b = t.open('a', 'T-38')
    rec = json.loads((tree / RECORD).read_text())
    rec['branch'] = 'lane/T-38-other'
    (tree / RECORD).write_text(json.dumps(rec))
    rc, o = t.lanes('check')
    return [] if rc == 1 and 'C3' in o and leaf in o else [f'C3: a record on another branch passed: {rc}: {o}']


def case_c4(script, base):
    t = Fixture(base, script, 'c4')
    s11 = t.open('s11', 'T-40')
    t.work(s11[1], days=11)
    s9 = t.open('s9', 'T-41')
    t.work(s9[1], days=9)
    cl = t.open('cl', 'T-42')
    t.work(cl[1], days=30)
    t.merge(cl[2])
    sl = t.open('sl', 'T-43')
    t.work(sl[1], days=11)
    t.g('worktree', 'lock', '--reason', f'agent pid {os.getpid()}', str(sl[1]))
    rc, o = t.lanes('list', '--stale', '--json')
    fails = []
    try:
        rows = {r['lane']: r['state'] for r in json.loads(o)}
    except ValueError:
        return [f'C4: list --stale --json is not JSON: {o}']
    want = {s11[0]: 'stale', cl[0]: 'closable', sl[0]: 'stale, locked'}
    if rc != 0 or rows != want:
        fails.append(f'C4: want {want}, got {rows} (rc {rc})')
    rc, o = t.lanes('list', '--stale', '--fail')
    if rc != 1:
        fails.append(f'C4: list --stale --fail exit {rc}')
    rc, o = t.lanes('sweep', '--apply')
    if not sl[1].is_dir() or f'kept {sl[0]}: locked: agent pid {os.getpid()}' not in o:
        fails.append(f'C4: sweep --apply did not keep the locked stale lane: {o}')
    return fails


def case_c9(script, base):
    t = Fixture(base, script, 'c9')
    fails = []
    t.g('branch', 'lane')
    rc, o = t.lanes('open', 'a', '--ticket', 'T-50')
    if rc != 1 or 'clashes with refs/heads/lane' not in o:
        fails.append(f'C9: lane/T-50-a beside lane was not refused: {rc}: {o}')
    if t.tree('T-50-a').exists():
        fails.append('C9: a refusal left a directory (lane/x beside lane)')
    t.g('branch', '-D', 'lane')
    t.g('branch', 'lane/x')
    rc, o = t.lanes('open', 'lane', '--kind', 'integration')
    if rc != 1 or 'clashes with refs/heads/lane/x' not in o:
        fails.append(f'C9: lane beside lane/x was not refused: {rc}: {o}')
    if t.tree('lane').exists():
        fails.append('C9: a refusal left a directory (lane beside lane/x)')
    rc, o = t.lanes('open', 'a')
    if rc != 1 or 'needs --ticket' not in o:
        fails.append(f'C9: a lane with no ticket was not refused: {rc}: {o}')
    if t.ok('rev-parse', '--verify', 'refs/heads/lane/T-50-a') or t.ok('rev-parse', '--verify', 'refs/heads/lane'):
        fails.append('C9: a refusal left a branch')
    rc, o = t.lanes('open', 'a', '--ticket', 'T-1')
    if rc != 0 or not (t.tree('T-1-a') / RECORD).is_file() or not t.ok('rev-parse', '--verify', 'refs/heads/lane/T-1-a'):
        fails.append(f'C9: lane/T-1-a did not open: {rc}: {o}')
    return fails


def case_tickets_csv(script, base):
    """T-0691: --tickets T-1,T-2 is two --ticket; mixed forms concatenate and drop duplicates."""
    t = Fixture(base, script, 'csv')
    t.ticket(1, 'First', claimed=True)
    t.ticket(2, 'Second', claimed=True)
    t.ticket(3, 'Third')
    fails = []
    rc, o = t.lanes('open', 'a', '--tickets', 'T-1,T-2', '--dry-run')
    rc2, o2 = t.lanes('open', 'a', '--ticket', 'T-1', '--ticket', 'T-2', '--dry-run')
    rc3, o3 = t.lanes('open', 'a', '--ticket', 'T-1', '--tickets', 'T-1,T-2', '--dry-run')
    if rc != 0 or (rc, o) != (rc2, o2) or (rc, o) != (rc3, o3):
        fails.append(f'tickets csv: --tickets differs from two --ticket: {(rc, o)} vs {(rc2, o2)} vs {(rc3, o3)}')
    rc, o = t.lanes('open', 'b', '--tickets', 'T-1,T-3')
    if rc != 1 or 'T-3' not in o or 'not claimed' not in o:
        fails.append(f'tickets csv: the second id of --tickets was not checked: {rc}: {o}')
    return fails


def case_plugin_min(script, base):
    """T-0593: a plugin_min: line above the running manifest refuses open with exit 2 naming both versions and the
    host's update command, leaving no tree and no branch; an equal version opens."""
    t = Fixture(base, script, 'pmin')
    fails = []
    have = json.loads((HERE.parent / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
    parts = have.split('.')
    need = '.'.join(parts[:-1] + [str(int(parts[-1]) + 1)])
    t.write({'.sdlc/0070-pmin/handoff.md': ticket_file('T-0070', claimed=True)})
    t.write({'.sdlc/config': f'plugin_min: {need}\n'})
    for host, cmd in (('claude', 'claude plugin update'), ('codex', 'codex plugin marketplace upgrade')):
        rc, o = t.lanes('open', 'a', '--ticket', 'T-0070', env={'SDLC_BACKEND': host})
        if rc != 2 or need not in o or have not in o or cmd not in o:
            fails.append(f'plugin_min {need} above {have} on {host}: want exit 2 naming both and {cmd}: {rc}: {o}')
    if t.tree('T-0070-a').exists() or t.ok('rev-parse', '--verify', 'refs/heads/lane/T-0070-a'):
        fails.append('plugin_min: a refusal left a tree or a branch')
    t.write({'.sdlc/config': f'plugin_min: {have}\n'})
    rc, o = t.lanes('open', 'a', '--ticket', 'T-0070', env={'SDLC_BACKEND': 'claude', 'CLAUDE_PLUGIN_ROOT': '',  # T-0596: no install
                                                           'SDLC_PLUGIN_CACHE': str(base / 'no-cache')})
    if rc != 0 or not (t.tree('T-0070-a') / RECORD).is_file():
        fails.append(f'plugin_min equal to {have}: open did not pass: {rc}: {o}')
    return fails


def case_codex_agents(script, base):
    """T-0598: a lane opened in a repo onboarded with codex_roles.py install gets the generated .codex/agents too (they
    are git-ignored, so a new tree never has them), and install --check passes there; a repo never onboarded gets none."""
    roles = HERE / 'codex_roles.py'
    fails = []
    t = Fixture(base, script, 'cxag')
    t.write({'.sdlc/0071-cxag/handoff.md': ticket_file('T-0071', claimed=True)})
    t.sh([sys.executable, str(roles), 'install', str(t.top)], t.top)
    leaf, tree, b = t.open('a', 'T-0071')
    r = subprocess.run([sys.executable, str(roles), 'install', '--check', str(tree)], capture_output=True, text=True)
    if r.returncode:
        fails.append(f'onboarded repo: install --check in the new lane exit {r.returncode}: {(r.stdout + r.stderr).strip()}')
    u = Fixture(base, script, 'cxno')
    u.write({'.sdlc/0072-cxno/handoff.md': ticket_file('T-0072', claimed=True)})
    leaf, tree, b = u.open('a', 'T-0072')
    if (tree / '.codex').exists():
        fails.append('repo never onboarded: the lane got a .codex directory')
    return fails


def case_c10(script, base):
    t = Fixture(base, script, 'c10')
    fails = []
    leaf, tree, b = t.open('a', 'T-60')
    t.work(tree)
    t.merge(b)
    tip = t.g('rev-parse', f'refs/heads/{b}')
    t.lanes('close', leaf)
    rc, o = t.lanes('archive', 'list', b)
    if rc or f'{today()} {b} {tip} ancestor T-60' not in o:
        fails.append(f'C10: archive list did not show the close: {o}')
    rc, o = t.lanes('archive', 'restore', f'{today()}/{b}')
    if rc or t.g('rev-parse', f'refs/heads/{b}') != tip:
        fails.append(f'C10: archive restore did not return the tip: {rc}: {o}')
    rc, o = t.lanes('archive', 'restore', f'{today()}/{b}')
    if rc != 1 or 'exists' not in o:
        fails.append(f'C10: archive restore over an existing branch did not refuse: {rc}: {o}')
    t.g('update-ref', 'refs/archive/2026-01-01/old-commit-ref', tip)
    rc, o = t.lanes('archive', 'list')
    if '2026-01-01 old-commit-ref ' + tip not in o:
        fails.append(f'C10: archive list did not read a plain commit ref: {o}')
    return fails


def case_archive_twice(script, base):
    t = Fixture(base, script, 'twice')
    for i in (1, 2):
        leaf, tree, b = t.open('z', 'T-61')
        t.work(tree, {f'z{i}.txt': f'{i}\n'})
        t.merge(b)
        rc, o = t.lanes('close', leaf)
        if rc:
            return [f'C10: close {i} of one name failed: {o}']
    refs = [r for r in t.archive_refs() if '/lane/T-61-z' in r]
    return [] if len(refs) == 2 else [f'C10: two closes of one name on one date left one ref or another count: {refs}']


def case_archive_clash(script, base):
    t = Fixture(base, script, 'clash')
    leaf, tree, b = t.open('c', 'T-62')
    t.work(tree)
    t.merge(b)
    t.g('update-ref', f'refs/archive/{today()}/lane', t.g('rev-parse', 'HEAD'))
    rc, o = t.lanes('close', leaf)
    fails = []
    if not t.ok('rev-parse', '--verify', f'refs/heads/{b}'):
        fails.append(f'C10: a failed archive write still let the branch be deleted: {rc}: {o}')
    if rc != 1 or not tree.is_dir() or 'cannot write' not in o:
        fails.append(f'C10: a forced ref directory clash did not stop the close: {rc}: {o}')
    return fails


def case_orphans(script, base):
    """T-0580: a dangling commit holding a unique change is listed; a snapshot ref whose change reached main by
    squash is not; orphans writes no ref and no lost-found."""
    t = Fixture(base, script, 'orphans')
    leaf, tree, b = t.open('s', 'T-63')
    t.work(tree, {'landed.txt': 'landed\n'})
    t.merge(b, squash=True)
    rc, o = t.lanes('close', leaf, '--discard')
    if rc:
        return [f'orphans: the squash-landed lane did not close: {o}']
    snap = [r for r in t.archive_refs() if r.endswith('/' + b)]
    snap_sha = t.g('rev-parse', snap[0] + '^{commit}') if snap else ''
    t.write({'unique.txt': 'only here\n'})
    t.g('add', 'unique.txt')
    tree_sha = t.g('write-tree')
    t.g('reset', '-q')
    (t.top / 'unique.txt').unlink()
    dangling = t.g('commit-tree', tree_sha, '-p', 'HEAD', '-m', 'stranded work')
    refs_before = t.g('for-each-ref')
    rc, o = t.lanes('orphans')
    fails = []
    if rc != 0 or f'{dangling} dangling stranded work (1 files)' not in o.splitlines():
        fails.append(f'orphans: the dangling commit with a unique change is not listed: {rc}: {o}')
    if not snap_sha or snap_sha in o:
        fails.append(f'orphans: the snapshot ref whose change is on main is listed (or missing: {snap}): {o}')
    if t.g('for-each-ref') != refs_before or (t.top / '.git' / 'lost-found').exists():
        fails.append('orphans: the repo changed')
    return fails


def case_c13(script, base):
    t = Fixture(base, script, 'c13')
    leaf, tree, b = t.open('a', 'T-70', '--title', 'Make the thing')
    fails = []
    if t.g('config', '--get', f'branch.{b}.description') != 'T-70 Make the thing':
        fails.append('C13: the branch description is not <ticket> <title>')
    t.work(tree)
    t.merge(b)
    t.lanes('close', leaf)
    ref = f'refs/archive/{today()}/{b}'
    msg = t.g('cat-file', '-p', ref) if ref in t.archive_refs() else ''
    if 'T-70 Make the thing' not in msg:
        fails.append(f'C13: the archive tag message lacks the description: {msg!r}')
    return fails


def case_claim_unclaimed(script, base):
    t = Fixture(base, script, 'claim')
    t.ticket(1, 'First')
    fails = []
    rc, o = t.lanes('open', 'a', '--ticket', 'T-1')
    if rc != 1 or o != 'ticket T-1 not claimed: set claimed_by: first':
        fails.append(f'claim unclaimed: got {rc}: {o}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-99')
    if rc != 1 or o != 'no ticket T-99':
        fails.append(f'claim unclaimed: an unknown local id got {rc}: {o}')
    if t.tree('T-1-a').exists() or t.ok('rev-parse', '--verify', 'refs/heads/lane/T-1-a'):
        fails.append('claim unclaimed: a refusal created something')
    return fails


def case_claim_external(script, base):
    t = Fixture(base, script, 'ext')
    fails = []
    rc, o = t.lanes('open', 'a', '--ticket', '#123')
    if rc or 'claim #123 in its tracker (assignee) before work; not checked here' not in o or \
            not t.ok('rev-parse', '--verify', 'refs/heads/lane/123-a'):
        fails.append(f'claim external: got {rc}: {o}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-7')
    if rc or 'claim T-7 in its tracker' not in o:
        fails.append(f'claim external: a T- id with no --root got {rc}: {o}')
    return fails


def case_claim_still_open(script, base):
    t = Fixture(base, script, 'still')
    t.ticket(2, 'Second', claimed=True, status='claimed')
    fails = []
    leaf, tree, b = t.open('a', 'T-2')
    if t.g('config', '--get', f'branch.{b}.description') != 'T-2 Second':
        fails.append('claim still open: the description does not carry the local title')
    t.work(tree)
    t.merge(b)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        lines = still_open(str(t.top / '.sdlc'), 'T-2')
    if buf.getvalue() or lines != [f'lane still open: {tree} (branch {b}, landed: ancestor)']:
        fails.append(f'still_open: got {lines} and printed {buf.getvalue()!r}')
    rc, o = t.lanes('close', leaf)
    if rc or o.splitlines() != [f'closed {leaf} (ancestor)', 'ticket still open: T-2']:
        fails.append(f'claim still open: got {rc}: {o}')
    return fails


def ticket_file(tid, branch=None, claimed=False):
    cb = 'claimed_by: claude 2026-10-11\n' if claimed else ''
    br = f'branch: {branch}\n' if branch else ''
    return (f'---\nid: {tid}\ntitle: "Ticket {tid}"\ntype: feature\nstatus: {"claimed" if claimed else "ready"}\n'
            f'size: L1\npriority: P2\ndepends: []\ncreated: 2026-10-11\n{cb}{br}---\n\nbody\n')


def case_branch_list(script, base):
    """T-0530: a manual worktree joins its ticket by `branch:`, with the newest verifier verdict; no line, no join."""
    fails = []
    for with_line in (True, False):
        t = Fixture(base, script, 'brlist')
        t.write({'.sdlc/0520-fix/handoff.md': ticket_file('T-0520', 'fix-0520' if with_line else None),
                 '.sdlc/0520-fix/verifier-L2.md': '# verifier\n\n## Verdict\n\npass\n'})
        t.g('worktree', 'add', '-q', '-b', 'fix-0520', str(t.top / '.worktrees' / 'fix-0520'))
        rc, o = t.lanes('list', '--all', '--json')
        try:
            rows = [r for r in json.loads(o) if r['branch'] == 'fix-0520']
        except ValueError:
            rows = []
        got = [(r['owner'], r.get('ticket'), r.get('verdict')) for r in rows]
        want = [('manual', 'T-0520', 'pass')] if with_line else [('manual', None, None)]
        if rc or got != want:
            fails.append(f'branch list ({"with" if with_line else "without"} branch:): want {want}, got {rc}: {got} {o[:300]}')
    return fails


def case_branch_record(script, base):
    """T-0530: open --kind solo --ticket writes `branch: lane/...` on the ticket, close removes it."""
    t = Fixture(base, script, 'brrec')
    h = t.top / '.sdlc' / '0001-one' / 'handoff.md'
    t.write({'.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    fails = []
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo')
    text = h.read_text()
    if b != 'lane/T-0001-one' or 'claimed_by: claude 2026-10-11\nbranch: lane/T-0001-one\n' not in text:
        fails.append(f'branch record: open did not write branch: {b} after claimed_by: {text!r}')
    if 'branch: lane/T-0001-one\nworktree: ../repo.wt/T-0001-one\n' not in text:
        fails.append(f'branch record: open did not write worktree: ../repo.wt/T-0001-one after branch: (T-0550, T-0563): {text!r}')
    t.work(tree)
    t.merge(b)
    rc, o = t.lanes('close', leaf)
    if rc or 'branch:' in h.read_text() or 'worktree:' in h.read_text():
        fails.append(f'branch record: close did not remove branch: and worktree: {rc}: {o} {h.read_text()!r}')
    # T-0550: a fanout lane writes both lines too, and its close removes both
    h2 = t.top / '.sdlc' / '0002-two' / 'handoff.md'
    t.write({'.sdlc/0002-two/handoff.md': ticket_file('T-0002', claimed=True)})
    leaf2, tree2, b2 = t.open('two', 'T-0002', '--kind', 'fanout')
    text = h2.read_text()
    if f'branch: {b2}\nworktree: ../repo.wt/{leaf2}\n' not in text:
        fails.append(f'branch record: a fanout lane did not write branch: and worktree: {text!r}')
    t.work(tree2)
    t.merge(b2)
    rc, o = t.lanes('close', leaf2)
    if rc or 'branch:' in h2.read_text() or 'worktree:' in h2.read_text():
        fails.append(f'branch record: a fanout close did not remove branch: and worktree: {rc}: {o} {h2.read_text()!r}')
    return fails


def case_open_commits_record(script, base):
    """T-0599: open commits the ticket's branch:/worktree: lines (and the roadmap and router they regenerate) in main, so
    main is clean and a fast-forward settle is not blocked; paths that were already dirty are left alone."""
    t = Fixture(base, script, 'opencommit')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    t.write({'keep.txt': 'dirty\n'})  # an unrelated tracked change that open must not sweep in
    head0 = t.g('rev-parse', 'HEAD')
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo')
    fails = []
    dirty = [l for l in t.g('status', '--porcelain', '--untracked-files=all').splitlines() if l.strip() != 'M keep.txt']
    if dirty:
        fails.append(f'open commit: main is dirty after open: {dirty}')
    if t.g('rev-parse', 'HEAD') == head0 or f'branch: {b}\nworktree:' not in t.g('show', 'HEAD:.sdlc/0001-one/handoff.md'):
        fails.append('open commit: HEAD does not hold the branch: and worktree: lines')
    if 'keep.txt' in t.g('show', '--name-only', '--format=', 'HEAD').splitlines():
        fails.append('open commit: the unrelated dirty keep.txt was committed')
    t.work(tree)
    return fails


def case_open_dirty_ticket(script, base):
    """T-0599: a ticket handoff already dirty before open (here a staged edit) is not swept into the record commit."""
    t = Fixture(base, script, 'opendirty')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', h: ticket_file('T-0001', claimed=True)})
    t.write({h: ticket_file('T-0001', claimed=True).replace('body\n', 'body\nSTAGED EDIT\n')})
    t.g('add', '--', h)
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    fails = []
    if rc:
        return [f'open dirty ticket: open failed: {rc}: {o}']
    if 'STAGED EDIT' in t.g('show', f'HEAD:{h}'):
        fails.append('open dirty ticket: the staged edit was committed by the record commit')
    if f'not committed: {h} (dirty before open); commit it yourself' not in o:
        fails.append(f'open dirty ticket: no not-committed line for the dirty handoff: {o}')
    if 'STAGED EDIT' not in t.g('diff', '--cached', '--', h):
        fails.append('open dirty ticket: the staged edit is no longer staged')
    return fails


def case_open_into_integration(script, base):
    """T-0680: open --into a branch checked out in an integration tree commits the lane record there, not on main; a
    ticket missing from that tree falls back to main and says why."""
    t = Fixture(base, script, 'openinto')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    head0, ihead0 = t.g('rev-parse', 'HEAD'), t.g('rev-parse', ib)
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--into', ib)
    if rc:
        return [f'open into integration: open failed: {rc}: {o}']
    fails = []
    if t.g('rev-parse', 'HEAD') != head0:
        fails.append(f'open into integration: main moved: {t.g("log", "--oneline", f"{head0}..HEAD")}')
    if t.g('log', '--format=%s', f'{ihead0}..{ib}') != 'T-0001: record lane T-0001-one':
        fails.append(f'open into integration: {ib} lacks the record commit: {t.g("log", "--oneline", f"{ihead0}..{ib}")!r}')
    if 'branch: lane/T-0001-one\nworktree:' not in t.g('show', f'{ib}:.sdlc/0001-one/handoff.md'):
        fails.append('open into integration: the integration tip lacks the branch: and worktree: lines')
    if t.g('status', '--porcelain', cwd=integ) or t.g('status', '--porcelain'):
        fails.append('open into integration: a tree is dirty after open')
    if f'recorded in {os.path.relpath(integ, t.top)}' not in o:
        fails.append(f'open into integration: no recorded in line: {o}')
    # filed on main after the integration branch forked: the record falls back to main
    t.commit('file T-0002', {'.sdlc/0002-two/handoff.md': ticket_file('T-0002', claimed=True)})
    head1 = t.g('rev-parse', 'HEAD')
    rc, o = t.lanes('open', 'two', '--ticket', 'T-0002', '--kind', 'solo', '--into', ib)
    if rc or 'recorded in the main checkout: T-0002 not in' not in o or t.g('rev-parse', 'HEAD') == head1:
        fails.append(f'open into integration: a ticket missing there did not fall back to main: {rc}: {o}')
    return fails


def case_open_into_mergelock(script, base):
    """T-0725: open --into an integration tree waits for the merge.lock fanout.py land holds (the default lanes dir's),
    so the record commit never lands while a land's gates or auto-reset run; once released it commits."""
    t = Fixture(base, script, 'openlock')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    ihead0 = t.g('rev-parse', ib)
    ldir = wtroot.default_root(t.top) / 'fanout'
    ldir.mkdir(parents=True, exist_ok=True)
    fails = []
    with open(ldir / 'merge.lock', 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            p = subprocess.Popen([sys.executable, str(script), 'open', 'one', '--ticket', 'T-0001', '--kind', 'solo',
                                  '--into', ib], cwd=str(t.top), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try:
                p.wait(timeout=6)
                fails.append(f'open into mergelock: open finished while merge.lock was held: {p.returncode}: {p.stdout.read()}')
            except subprocess.TimeoutExpired:
                pass
            if t.g('rev-parse', ib) != ihead0:
                fails.append(f'open into mergelock: {ib} moved while merge.lock was held')
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
    o, _ = p.communicate(timeout=300)
    if p.returncode or t.g('log', '--format=%s', f'{ihead0}..{ib}') != 'T-0001: record lane T-0001-one':
        fails.append(f'open into mergelock: once released want the record committed in {ib}: {p.returncode}: {o}')
    return fails


def case_close_integration_record(script, base):
    """T-0695: close clears the branch: and worktree: lines in the integration tree that open wrote them in (T-0680), and
    commits that there; main does not move."""
    t = Fixture(base, script, 'closeinto')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', h: ticket_file('T-0001', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo', '--into', ib)
    t.work(tree)
    t.g('merge', '--no-ff', '-q', '-m', f'merge {b}', f'refs/heads/{b}', cwd=integ)
    head0, ihead0 = t.g('rev-parse', 'HEAD'), t.g('rev-parse', ib)
    rc, o = t.lanes('close', leaf)
    if rc:
        return [f'close integration record: close failed: {rc}: {o}']
    fails = []
    text = (integ / h).read_text()
    if 'branch:' in text or 'worktree:' in text:
        fails.append(f'close integration record: the integration ticket still holds branch: or worktree: {text!r}')
    if t.g('rev-parse', 'HEAD') != head0:
        fails.append(f'close integration record: main moved: {t.g("log", "--oneline", f"{head0}..HEAD")}')
    if t.g('log', '--format=%s', f'{ihead0}..{ib}') != 'T-0001: clear lane record ' + leaf:
        fails.append(f'close integration record: {ib} lacks the clear commit: {t.g("log", "--oneline", f"{ihead0}..{ib}")!r}')
    if t.g('status', '--porcelain', cwd=integ):
        fails.append('close integration record: the integration tree is dirty after close')
    return fails


def case_close_done_in_integration(script, base):
    """T-0769 (#77): a ticket closed on the integration branch (status done there, still claimed in main) is not
    reported `ticket still open` by the close that lands its lane; a ticket still open in the integration tree is."""
    t = Fixture(base, script, 'closedone')
    h, h2 = '.sdlc/0001-one/handoff.md', '.sdlc/0002-two/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', h: ticket_file('T-0001', claimed=True),
                             h2: ticket_file('T-0002', claimed=True)})
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    leaf, tree, b = t.open('one', 'T-0001', '--kind', 'solo', '--into', ib)
    leaf2, tree2, b2 = t.open('two', 'T-0002', '--kind', 'solo', '--into', ib)
    for tr, br in ((tree, b), (tree2, b2)):
        t.work(tr)
        t.g('merge', '--no-ff', '-q', '-m', f'merge {br}', f'refs/heads/{br}', cwd=integ)
    t.commit('close T-0001', {h: (integ / h).read_text().replace('status: claimed', 'status: done')}, cwd=integ)
    if 'status: claimed' not in (t.top / h).read_text():
        return ['close done in integration: main already reads the ticket as done']
    fails = []
    rc, o = t.lanes('close', leaf)
    if rc or 'ticket still open: T-0001' in o.splitlines():
        fails.append(f'close done in integration: T-0001 is done in {ib} but close reported it open: {rc}: {o}')
    rc, o = t.lanes('close', leaf2)
    if rc or 'ticket still open: T-0002' not in o.splitlines():
        fails.append(f'close done in integration: T-0002 is open in {ib} but close did not say so: {rc}: {o}')
    return fails


def case_open_upstream(script, base):
    """T-0609: in a main that tracks an upstream (a repo landing by PR), open commits nothing on main and leaves it
    clean, so main stays fast-forwardable to origin."""
    t = Fixture(base, script, 'openupstream')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-one/handoff.md': ticket_file('T-0001', claimed=True)})
    t.g('push', '-q', '-u', 'origin', 'main')
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    if rc:
        return [f'open upstream: open failed: {rc}: {o}']
    fails = []
    ahead = t.g('rev-list', 'origin/main..main')
    if ahead:
        fails.append(f'open upstream: main has commits origin lacks: {ahead.split()}')
    dirty = t.g('status', '--porcelain')
    if dirty:
        fails.append(f'open upstream: main is dirty after open: {dirty!r}')
    if 'not recorded: main tracks origin/main' not in o:
        fails.append(f'open upstream: no not recorded line: {o}')
    return fails


def case_open_local_finish(script, base):
    """T-0609: a main with no upstream (a repo landing locally) keeps the T-0599 record commit, so main is clean after
    open with no commit of its own, and finish lands and closes."""
    t = Fixture(base, script, 'openlocal')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/0001-fin/handoff.md': ticket_file('T-0001', claimed=True)})
    leaf, tree, b = t.open('fin', 'T-0001', '--kind', 'solo')
    fails = []
    if t.g('status', '--porcelain'):
        fails.append(f'open local: main is dirty after open: {t.g("status", "--porcelain")!r}')
    if f'branch: {b}' not in t.g('show', 'HEAD:.sdlc/0001-fin/handoff.md'):
        fails.append('open local: main HEAD does not hold the branch: line')
    t.work(tree, {'fin.txt': 'work\n'})
    rd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True)
    (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o:
        fails.append(f'open local: finish wants exit 0 and done, got {rc}: {o}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'open local: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if t.g('status', '--porcelain'):
        fails.append(f'open local: main is left dirty after finish: {t.g("status", "--porcelain")!r}')
    return fails


def case_pr_ref(script, base):
    t = Fixture(base, script, 'prref')
    leaf, tree, b = t.open('pr/1', None, '--kind', 'integration')
    t.work(tree)
    t.merge(b)
    t.g('update-ref', 'refs/remotes/pr/1', t.g('rev-parse', 'HEAD'))
    rc, o = t.lanes('close', 'pr/1')
    fails = [] if rc == 0 and o == f'closed {leaf} (ancestor)' else [f'case pr ref: got {rc}: {o}']
    if t.ok('rev-parse', '--verify', 'refs/heads/pr/1') or not t.ok('rev-parse', '--verify', 'refs/remotes/pr/1'):
        fails.append('case pr ref: want only the local branch gone')
    return fails


def case_bare_root(script, base):
    """T-0561: in a bare clone (lanes beside the bare dir) the default lanes root and the runner tmp dir sit outside the lane."""
    t = Fixture(base, script, 'bare')
    fails = []
    kit = t.dir / 'kit'
    t.sh(['git', 'clone', '-q', '--bare', str(t.top), str(kit / '.bare')], t.dir)
    lane = Path(os.path.realpath(str(kit))) / 'lanes' / 'a'
    t.sh(['git', 'worktree', 'add', '-q', '--detach', str(lane), 'HEAD'], kit / '.bare')
    ctx = Ctx(lane)
    if ctx.root != lane.parent or plain_under(ctx.root, lane):
        fails.append(f'bare: the default lanes root from a lane is {ctx.root}, want {lane.parent}')
    if not any(samepath(d, lane.parent / 'tmp') for d in tmp_dirs(ctx.top)):
        fails.append(f'bare: the runner tmp dirs {tmp_dirs(ctx.top)} miss {lane.parent / "tmp"}')
    return fails


def case_sibling_root(script, base):
    """T-0563: a normal repo's default lanes root is the sibling <parent>/<name>.wt, outside the main checkout,
    from the main checkout and from a lane alike; a lane opens there; .claude/worktrees is read as legacy."""
    t = Fixture(base, script, 'sib')
    t.ticket(7, 'Seven', claimed=True)
    sib = Path(os.path.realpath(str(t.dir))) / 'repo.wt'
    fails = []
    ctx = Ctx(t.top)
    if ctx.root != sib or plain_under(ctx.root, t.top):
        fails.append(f'sibling: the default lanes root is {ctx.root}, want {sib} outside {t.top}')
    leaf, tree, _ = t.open('a', 'T-7')
    if not samepath(tree.parent, sib):
        fails.append(f'sibling: open made {tree}, want it directly under {sib}')
    elif Ctx(tree).root != sib:
        fails.append(f'sibling: the lanes root from the lane is {Ctx(tree).root}, want {sib}')
    if not any(samepath(d, sib / 'tmp') for d in tmp_dirs(t.top)) or \
            not any(samepath(d, t.top / '.claude' / 'worktrees' / 'tmp') for d in tmp_dirs(t.top)):
        fails.append(f'sibling: the runner tmp dirs {tmp_dirs(t.top)} miss {sib / "tmp"} or the legacy .claude/worktrees/tmp')
    old = t.top / '.claude' / 'worktrees' / 'h9'
    t.g('worktree', 'add', '-q', '-b', 'worktree-h9', str(old))
    t.write({'.claude/worktrees/host/h9.lane.json': json.dumps(dict(lane='h9', kind='host', branch='worktree-h9', into='main'))})  # legacy
    d = next((x for x in discover(Ctx(t.top)) if x['lane'] == 'h9'), None)
    if not d or d['owner'] != 'host':
        fails.append(f'sibling: a legacy host record under .claude/worktrees/host was not read: {d}')
    rc, o = t.lanes('check')
    if 'C1' in o:
        fails.append(f'sibling: check flags a lane under the sibling root or a legacy one: {rc}: {o}')
    return fails


def case_open_path(script, base):
    t = Fixture(base, script, 'opath')
    t.ticket(5, 'Five')
    tree = t.top / '.worktrees' / 'fan' / 'alpha'
    args = ('open', 'alpha', '--ticket', 'T-5', '--path', str(tree), '--branch', 'wave1-alpha')
    fails = []
    rc, o = t.lanes(*args)
    if rc != 1 or o != 'ticket T-5 not claimed: set claimed_by: first' or tree.exists() or t.ok('rev-parse', '--verify', 'refs/heads/wave1-alpha'):
        fails.append(f'open path: without --no-claim want the claim refusal and nothing made, got {rc}: {o}')
    rc, o = t.lanes(*args, '--no-claim')
    rec = read_json(tree / RECORD) or {}
    if rc or f'opened alpha at {tree} (branch wave1-alpha, into main)' not in o:
        fails.append(f'open path: --no-claim did not open at the path: {rc}: {o}')
    if (rec.get('lane'), rec.get('branch'), rec.get('kind'), rec.get('tickets')) != ('alpha', 'wave1-alpha', 'fanout', ['T-5']) or \
            t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=tree) != 'wave1-alpha':
        fails.append(f'open path: want the tree on wave1-alpha with its record, got {rec}')
    if t.g('config', '--get', 'branch.wave1-alpha.description') != 'T-5 Five':
        fails.append('open path: the description lacks the ticket title')
    os.symlink(str(t.dir), str(t.dir) + '-alias')  # T-1279: another spelling of the project's own folder, as /tmp is on macOS
    for name, at in (('beta', t.dir / 'elsewhere' / 'new' / 'beta'), ('gamma', Path(str(t.dir) + '-alias', 'elsewhere', 'gamma'))):
        real = Path(os.path.realpath(str(t.dir)), 'elsewhere', *at.parts[at.parts.index('elsewhere') + 1:])
        prc, got = probe_of(t, name, '--agent', 'claude', '--path', str(at))
        rc, o = t.lanes('open', name, '--agent', 'claude', '--path', str(at))
        if prc or got.get('action') != 'open' or rc or (read_json(real / RECORD) or {}).get('path') != str(real):
            fails.append(f'open path: a legitimate path {at} was refused: {prc} {got}, {rc}: {o}')
    return fails


def case_local_settings(script, base):
    t = Fixture(base, script, 'lset')
    t.ticket(6, 'Six', claimed=True)
    t.write({'.claude/settings.local.json': '{"permissions": {"allow": ["Bash(ls:*)"]}}\n', '.claude/other.json': 'x\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-6')
    f, o = wt.joinpath('.claude', 'settings.local.json'), wt.joinpath('.claude', 'other.json')
    if not f.is_file() or f.read_bytes() != t.top.joinpath('.claude', 'settings.local.json').read_bytes():
        fails.append('local settings: want the ignored settings file in the lane, byte for byte')
    if o.exists():
        fails.append('local settings: another ignored file was copied')
    return fails


def case_local_settings_unignored(script, base):
    """T-0724: in a repo that does not ignore .claude/settings.local.json, a lane's `git add -A` never stages it."""
    t = Fixture(base, script, 'lsetx')
    t.commit('unignore', {'.gitignore': '.worktrees/\n.sdlc/\n'})
    t.ticket(6, 'Six', claimed=True)
    t.write({'.claude/settings.local.json': '{"permissions": {"allow": ["Bash(ls:*)"]}}\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-6')
    if not wt.joinpath('.claude', 'settings.local.json').is_file():
        fails.append('local settings unignored: want the settings file copied into the lane')
    t.write({'new.txt': 'n\n'}, cwd=wt)
    t.g('add', '-A', cwd=wt)
    staged = t.g('diff', '--cached', '--name-only', cwd=wt).splitlines()
    if staged != ['new.txt']:
        fails.append(f'local settings unignored: git add -A in the lane want only new.txt staged, got {staged}')
    return fails


def case_lane_setup(script, base):
    """T-0692: two lane_setup: lines both run in order in the new tree; a failing first line records failed and skips the second."""
    t = Fixture(base, script, 'lsetup')
    t.ticket(7, 'Seven', claimed=True)
    t.write({'.sdlc/config': 'lane_setup: echo one >> marker.txt\nlane_setup: echo two >> marker.txt\n'})
    fails = []
    leaf, wt, _ = t.open('a', 'T-7')
    marker = wt / 'marker.txt'
    got = marker.read_text().split() if marker.is_file() else None
    rec = read_json(wt / RECORD) or {}
    if got != ['one', 'two'] or rec.get('setup') != 'ok':
        fails.append(f'lane_setup: two lines want marker [one, two] and setup ok, got {got} and {rec.get("setup")!r}')
    rc, o = t.lanes('open', 'b', '--ticket', 'T-8', '--root', '.none')
    if rc or 'setup: ok' not in o.splitlines():
        fails.append(f'lane_setup: a successful open want a setup: ok line, got {rc}: {o}')
    t.write({'.sdlc/config': 'lane_setup: echo first >> marker.txt; exit 3\nlane_setup: echo second >> marker.txt\n'})
    rc, o = t.lanes('open', 'c', '--ticket', 'T-9', '--root', '.none')
    m = re.search(r'opened (\S+) at (.+?) \(branch', o)
    wc = Path(m.group(2)) if m else None
    got = wc.joinpath('marker.txt').read_text().split() if wc and wc.joinpath('marker.txt').is_file() else None
    rec = read_json(wc / RECORD) if wc else {}
    want = 'failed rc=3 (echo first >> marker.txt; exit 3)'
    if rc or got != ['first'] or (rec or {}).get('setup') != want or f'setup: {want}' not in o.splitlines():
        fails.append(f'lane_setup: a failing first line want marker [first], the lane kept and {want!r}, got {rc} {got} {(rec or {}).get("setup")!r}: {o}')
    return fails


def case_node_modules(script, base):
    """T-0773 (#81): .gitignore's `node_modules/` does not match a symlink, so a lane's commit and close must leave a
    node_modules symlink alone; open warns when package.json exists and lane_setup: is unset, and is quiet when it is set."""
    t, leaf, tree, b = finish_fixture(script, base, 'nodemod', gate='test -e fin2.txt')
    t.commit('ignore node_modules', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\nnode_modules/\n'})
    (tree / 'node_modules').symlink_to(t.top)  # added by hand to the lane, as in the report
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 else [f'node_modules: finish want exit 0, got {rc}: {o}']
    if t.ok('cat-file', '-e', 'main:node_modules') or not t.ok('cat-file', '-e', 'main:fin2.txt'):
        fails.append('node_modules: want main with the committed fin2.txt and no node_modules symlink')
    t2 = Fixture(base, script, 'nodemod-open')
    t2.ticket(7, 'Seven', claimed=True)
    t2.commit('pkg', {'package.json': '{}\n'})
    rc, o = t2.lanes('open', 'a', '--ticket', 'T-7', '--root', '.none')
    if rc or 'note: package.json but no lane_setup:' not in o:
        fails.append(f'node_modules: open with package.json and no lane_setup want the note, got {rc}: {o}')
    t2.write({'.sdlc/config': 'lane_setup: true\n'})
    rc, o = t2.lanes('open', 'b', '--ticket', 'T-7', '--root', '.none')
    if rc or 'no lane_setup' in o:
        fails.append(f'node_modules: open with lane_setup set want no note, got {rc}: {o}')
    return fails


def case_host_record(script, base):
    t = Fixture(base, script, 'hostrec')
    t.write({'.sdlc/config': 'lane_ports: 47110-47130\n'})
    fails = []
    os.environ['SDLC_RUN_ID'] = 'run-h1'
    try:
        host_record('h1', 'worktree-h1', 'wave/1', ['T-9'], cwd=str(t.top))
        rec = host_record('h1', 'worktree-h1', 'wave/2', ['T-9'], cwd=str(t.top))
    finally:
        os.environ.pop('SDLC_RUN_ID', None)
    hp = wtroot.default_root(t.top) / 'host' / 'h1.lane.json'
    disk = read_json(hp) or {}
    want = dict(lane='h1', kind='host', branch='worktree-h1', base='main', base_sha=t.g('rev-parse', 'main'), into='wave/2',
                tickets=['T-9'], run_id='run-h1', setup=None)
    if set(disk) != set(FIELDS) or disk != rec or any(disk.get(k) != v for k, v in want.items()) or \
            not isinstance(disk.get('port'), int) or not disk.get('opened'):
        fails.append(f'host record: want every field with kind host and the second into, got {disk}')
    d = next((x for x in discover(Ctx(t.top)) if x['lane'] == 'h1'), None)
    if not d or d['owner'] != 'host' or d['kind'] != 'host' or d['branch'] != 'worktree-h1' or d['into'] != 'wave/2':
        fails.append(f'host record: discover did not read it: {d}')
    return fails


def case_host_owned(script, base):
    """T-0564: a Codex tree under ~/.codex/worktrees and a host-owned .claude/worktrees/agent-x tree, both landed (agent-x
    with a host record, which sweep closed before), are named host-owned and never closed by sweep."""
    t = Fixture(base, script, 'hostown')
    home = Path(os.path.realpath(str(t.dir))) / 'home'
    codex = home / '.codex' / 'worktrees' / 'ab12' / 'repo'
    agent = t.top / '.claude' / 'worktrees' / 'agent-x'
    for tree, br in ((codex, 'codex-x'), (agent, 'worktree-agent-x')):
        t.g('worktree', 'add', '-q', '-b', br, str(tree))
        t.work(tree)
        t.merge(br)
    t.write({str(t.tree('host') / 'agent-x.lane.json'): json.dumps(dict(lane='agent-x', kind='host', branch='worktree-agent-x',
                                                                       into='main'))})
    rc, dry = t.lanes('sweep', env={'HOME': str(home)})
    rc2, o = t.lanes('sweep', '--apply', env={'HOME': str(home)})
    fails = []
    for tree, host in ((codex, 'Codex'), (agent, 'Claude Code')):
        line = f'kept {tree}: host-owned ({host})'
        if line not in dry.splitlines() or line not in o.splitlines():
            fails.append(f'host-owned tree listed without its host-owned line {line!r}: {dry} || {o}')
    if 'agent-x (' in dry + o or not codex.is_dir() or not agent.is_dir() or rc or rc2:
        fails.append(f'host-owned tree listed for removal or removed: rc {rc}/{rc2}: {dry} || {o}')
    return fails


def case_host_landed_integration(script, base):
    """T-0743 (GitHub #71): a host-owned .claude/worktrees/agent-x tree with a host record into the integration branch, its
    branch merged there, does not hold the integration tree open: close removes the integration tree, keeps agent-x and
    prints the git worktree remove line for it. An unmerged agent-y, or agent-x with a modified file, still holds it open."""
    t = Fixture(base, script, 'hostinteg')
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    agents = {}
    for leaf in ('agent-x', 'agent-y'):
        tree = t.top / '.claude' / 'worktrees' / leaf
        t.g('worktree', 'add', '-q', '-b', f'worktree-{leaf}', str(tree), ib)
        t.work(tree)
        t.write({str(t.tree('host') / f'{leaf}.lane.json'): json.dumps(dict(lane=leaf, kind='host', branch=f'worktree-{leaf}',
                                                                          into=ib))})
        agents[leaf] = tree
    t.g('merge', '--no-ff', '-q', '-m', 'merge agent-x', 'refs/heads/worktree-agent-x', cwd=integ)
    rc, o = t.lanes('close', ib, '--into', 'main')
    fails = [] if rc == 1 and o == f'lanes still open into {ib}: agent-y' else [f'host landed: want agent-y alone open, got {rc}: {o}']
    t.g('worktree', 'remove', '--force', str(agents['agent-y']))
    t.g('branch', '-D', 'worktree-agent-y')
    t.g('merge', '-q', '--ff-only', f'refs/heads/{ib}')
    dirty = agents['agent-x'] / 'f-agent-x.txt'
    dirty.write_text('changed\n')
    rc, o = t.lanes('close', ib, '--into', 'main')
    if rc != 1 or o != f'lanes still open into {ib}: agent-x' or not integ.is_dir():
        fails.append(f'host landed: a merged agent-x with a modified file must hold it open, got {rc}: {o}')
    dirty.write_text('x\n')
    rc, o = t.lanes('close', ib, '--into', 'main')
    line = f'host-owned {agents["agent-x"]} landed in {ib}; remove it yourself: git worktree remove {agents["agent-x"]}'
    if rc or line not in o.splitlines() or integ.exists():
        fails.append(f'host landed: want the integration tree closed and {line!r}, got {rc}: {o}')
    if not agents['agent-x'].is_dir():
        fails.append('host landed: the host-owned agent-x tree was removed')
    return fails


def case_host_landed_locked(script, base):
    """T-0871 (GitHub #97): the same landed agent-x tree locked by the harness (`git worktree lock --reason "claude agent x"`)
    gets the lock-aware hint (reason, who releases it, unlock then remove) and is neither unlocked nor removed."""
    t = Fixture(base, script, 'hostlock')
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    tree = t.top / '.claude' / 'worktrees' / 'agent-x'
    t.g('worktree', 'add', '-q', '-b', 'worktree-agent-x', str(tree), ib)
    t.work(tree)
    t.write({str(t.tree('host') / 'agent-x.lane.json'): json.dumps(dict(lane='agent-x', kind='host', branch='worktree-agent-x',
                                                                      into=ib))})
    t.g('worktree', 'lock', '--reason', 'claude agent x', str(tree))
    t.g('merge', '--no-ff', '-q', '-m', 'merge agent-x', 'refs/heads/worktree-agent-x', cwd=integ)
    t.g('merge', '-q', '--ff-only', f'refs/heads/{ib}')
    rc, o = t.lanes('close', ib, '--into', 'main')
    line = (f'host-owned {tree} landed in {ib}; locked by the harness (claude agent x), which releases it when its agent ends; '
            f'once that agent has ended: git worktree unlock {tree} && git worktree remove {tree}')
    fails = []
    if rc or line not in o.splitlines() or integ.exists():
        fails.append(f'host landed locked: want the integration tree closed and {line!r}, got {rc}: {o}')
    if 'remove it yourself' in o or not tree.is_dir() or 'locked' not in t.g('worktree', 'list', '--porcelain'):
        fails.append(f'host landed locked: the locked agent-x tree must stay, locked, with no plain remove line: {o}')
    return fails


def case_host_removed_integration(script, base):
    """T-0762: a host record whose .claude/worktrees/agent-z tree was removed after its branch landed does not hold the
    integration tree open: close removes the integration tree and prints the remove line for the landed agent-x tree
    still present, and none for agent-z."""
    t = Fixture(base, script, 'hostgone')
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    agents = {}
    for leaf in ('agent-x', 'agent-z'):
        tree = t.top / '.claude' / 'worktrees' / leaf
        t.g('worktree', 'add', '-q', '-b', f'worktree-{leaf}', str(tree), ib)
        t.work(tree)
        t.write({str(t.tree('host') / f'{leaf}.lane.json'): json.dumps(dict(lane=leaf, kind='host', branch=f'worktree-{leaf}',
                                                                          into=ib))})
        t.g('merge', '--no-ff', '-q', '-m', f'merge {leaf}', f'refs/heads/worktree-{leaf}', cwd=integ)
        agents[leaf] = tree
    t.g('worktree', 'remove', '--force', str(agents['agent-z']))
    t.g('merge', '-q', '--ff-only', f'refs/heads/{ib}')
    rc, o = t.lanes('close', ib, '--into', 'main')
    line = f'host-owned {agents["agent-x"]} landed in {ib}; remove it yourself: git worktree remove {agents["agent-x"]}'
    if rc or line not in o.splitlines() or 'agent-z' in o or integ.exists():
        return [f'host removed: want the integration tree closed, {line!r} and no agent-z line, got {rc}: {o}']
    return []


def case_host_removed_unmerged(script, base):
    """T-0762 verifier control: a host record whose tree was removed but whose branch is NOT an ancestor of the
    integration branch still holds the integration tree open (unmerged work is never orphaned)."""
    t = Fixture(base, script, 'hostgoneun')
    _, integ, ib = t.open('wave/1', None, '--kind', 'integration')
    tree = t.top / '.claude' / 'worktrees' / 'agent-z'
    t.g('worktree', 'add', '-q', '-b', 'worktree-agent-z', str(tree), ib)
    t.work(tree)
    t.write({str(t.tree('host') / 'agent-z.lane.json'): json.dumps(dict(lane='agent-z', kind='host',
                                                                       branch='worktree-agent-z', into=ib))})
    t.g('worktree', 'remove', '--force', str(tree))
    rc, o = t.lanes('close', ib, '--into', 'main')
    if rc != 1 or o != f'lanes still open into {ib}: agent-z' or not integ.is_dir():
        return [f'host removed unmerged: want agent-z alone holding the integration tree open, got {rc}: {o}']
    return []


def case_sweep_other_repo(script, base):
    """T-0764: the sweep run from repo A names an unmarked scratch folder of A (one line for several) and none of repo B's;
    B's folder is kept."""
    t = Fixture(base, script, 'sweepother')
    tmpd = Path(base) / 'sweepother-tmp'
    shutil.rmtree(tmpd, ignore_errors=True)  # a mutant run reuses base
    mine = tmpd / 'sdlc' / wtroot.repo_key(t.top)
    theirs = tmpd / 'sdlc' / 'other-deadbeef'
    for d in (mine / 'probe-a', theirs / 'probe-b', theirs / 'probe-c'):
        d.mkdir(parents=True)
    env = {'TMPDIR': str(tmpd)}
    fails = []
    for args in (('sweep',), ('sweep', '--apply')):
        rc, o = t.lanes(*args, env=env)
        got = [x for x in o.splitlines() if 'unmarked' in x]
        if rc or got != [f'unmarked: {mine / "probe-a"}']:
            fails.append(f'sweep other repo {args}: want one unmarked line for this repo only, got {rc}: {o}')
    (mine / 'probe-d').mkdir()
    rc, o = t.lanes('sweep', env=env)
    got = [x for x in o.splitlines() if 'unmarked' in x]
    if rc or len(got) != 1 or not got[0].startswith('unmarked: 2 folders, first ') or 'other-deadbeef' in o:
        fails.append(f'sweep other repo: want one summary line for two folders, got {rc}: {o}')
    if not all(d.is_dir() for d in (theirs / 'probe-b', theirs / 'probe-c', mine / 'probe-a')):
        fails.append('sweep other repo: an unmarked folder was deleted')
    return fails


def case_lock(script, base):
    """T-0589: open locks the tree with its owner (the claim ref holder, else claimed_by) and the ticket; list shows the
    lane with no commits as running, not closable; sweep --apply keeps it; close --discard refuses it; a plain close
    unlocks and closes it; an explicit unlock lets close --discard close a dirty lane."""
    t = Fixture(base, script, 'lock')
    t.ticket(77, 'owned lane', claimed=True)
    t.ticket(78, 'unlocked by hand', claimed=True)
    blob = subprocess.run(['git', 'hash-object', '-w', '--stdin'], cwd=str(t.top), input='codex:s1 2026-10-15\n',
                          capture_output=True, text=True).stdout.strip()
    t.g('update-ref', 'refs/sdlc/claims/T-77', blob)
    own = t.open('own', 'T-77', keep_lock=True)
    dis = t.open('dis', 'T-78', keep_lock=True)
    fails = []
    wl = t.g('worktree', 'list', '--porcelain')
    for tree, reason in ((own[1], 'codex:s1 T-77'), (dis[1], 'claude T-78')):
        if f'worktree {tree}\n' not in wl + '\n' or f'locked {reason}' not in wl:
            fails.append(f'lock: open did not lock {tree.name} with {reason!r}: {wl}')
    rc, o = t.lanes('list', '--json')
    try:
        rows = {r['lane']: r for r in json.loads(o)}
    except ValueError:
        return fails + [f'lock: list --json is not JSON: {o}']
    r = rows.get(own[0]) or {}
    if r.get('state') != 'running (codex:s1 T-77)' or 'closable' in (r.get('states') or []):
        fails.append(f'lock: want {own[0]} running (codex:s1 T-77), not closable; got {r.get("state")!r}')
    rc, o = t.lanes('sweep', '--apply')
    if rc or f'kept {own[0]}: locked: codex:s1 T-77' not in o.splitlines() or not own[1].is_dir():
        fails.append(f'lock: sweep --apply did not keep the locked lane: {rc}: {o}')
    rc, o = t.lanes('close', own[0], '--discard')
    if rc != 1 or o != 'locked: codex:s1 T-77' or not own[1].is_dir():
        fails.append(f'lock: close --discard of a locked lane did not refuse: {rc}: {o}')
    rc, o = t.lanes('close', own[0])
    if rc or f'closed {own[0]} (ancestor)' not in o.splitlines() or own[1].exists() or str(own[1]) in t.g('worktree', 'list'):
        fails.append(f'lock: close did not unlock and close the lane it locked: {rc}: {o}')
    (dis[1] / 'keep.txt').write_text('edited\n')
    t.g('worktree', 'unlock', str(dis[1]))
    rc, o = t.lanes('close', dis[0], '--discard')
    if rc or f'closed {dis[0]} (discarded' not in o or dis[1].exists():
        fails.append(f'lock: close --discard after an explicit unlock did not close: {rc}: {o}')
    return fails


def case_ready(script, base):
    """T-0590: ready refuses an unchanged lane and a ticket with no criteria; on uncommitted work it pins a snapshot
    commit holding it (index and stash untouched), unlocks the lane and mails the factory; list --ready shows the
    row, stale once the lane is edited; close deletes the ref."""
    t = Fixture(base, script, 'ready')
    crit = '\n## Acceptance criteria\n1. `true` exits 0.\n'
    t.ticket(90, 'ready lane', claimed=True)
    t.ticket(91, 'no criteria', claimed=True)
    hp = t.top / '.sdlc' / '0090-t' / 'handoff.md'
    hp.write_text(hp.read_text() + crit)
    reg = subprocess.run([sys.executable, str(HERE / 'messages.py'), 'register', '--name', 'factory', '--harness', 'claude'],
                         cwd=str(t.top), capture_output=True, text=True)
    if reg.returncode:
        return [f'ready: cannot register the factory: {reg.stderr}']
    lane, tree, _ = t.open('rdy', 'T-90', keep_lock=True)
    bare, btree, _ = t.open('bare', 'T-91', keep_lock=True)
    fails, ref = [], 'refs/sdlc/ready/T-90'
    inbox = t.top / '.sdlc' / 'messages' / 'new' / 'factory'
    rc, o = t.lanes('ready', lane)
    if rc != 1 or f'no changes in {lane} since' not in o or t.ok('rev-parse', '--verify', '-q', ref) or list(inbox.glob('*.md')):
        fails.append(f'ready: an unchanged lane did not refuse with nothing written: {rc}: {o}')
    (btree / 'keep.txt').write_text('bare\n')
    rc, o = t.lanes('ready', bare)
    if rc != 1 or 'T-91 has no acceptance criteria' not in o or t.ok('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-91'):
        fails.append(f'ready: a ticket with no acceptance criteria did not refuse: {rc}: {o}')
    (tree / 'keep.txt').write_text('edited\n')
    (tree / 'new.txt').write_text('new\n')
    status = t.g('status', '--porcelain', cwd=tree)
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines():
        return fails + [f'ready: ready on uncommitted work did not pin {ref}: {rc}: {o}']
    if t.g('show', f'{sha}:new.txt') != 'new' or t.g('show', f'{sha}:keep.txt') != 'edited' \
            or t.g('rev-parse', f'{sha}^1') != t.g('rev-parse', 'HEAD', cwd=tree) \
            or f'Lane-Base: {t.g("rev-parse", "main")}' not in t.g('log', '-1', '--format=%B', sha):
        fails.append(f'ready: the ready sha {sha} is not a snapshot commit of the uncommitted work on the lane HEAD naming its base')
    if t.g('status', '--porcelain', cwd=tree) != status or t.g('stash', 'list'):
        fails.append('ready: the lane index or the stash stack changed')
    if any(b.startswith(f'worktree {tree}\n') and '\nlocked' in b for b in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append(f'ready: the lane is still locked: {o}')
    msgs = list(inbox.glob('*.md'))
    text = msgs[0].read_text() if len(msgs) == 1 else ''
    if 'topic: ready T-90' not in text or 'kind: handoff' not in text or f'{sha} {tree}' not in text:
        fails.append(f'ready: want one handoff message `ready T-90` carrying the sha and lane path, got {len(msgs)}: {text}')
    rc, o = t.lanes('list', '--ready')
    want = f'T-90  {lane}  {sha}  {tree}'
    if rc or o.splitlines() != [want]:
        fails.append(f'ready: list --ready want {want!r}, got {rc}: {o}')
    (tree / 'new.txt').write_text('changed after ready\n')
    rc, o = t.lanes('list', '--ready')
    if rc or o.splitlines() != [want + '  stale']:
        fails.append(f'ready: an edit after ready did not show stale: {rc}: {o}')
    rc, o = t.lanes('close', lane, '--discard')
    if rc or t.ok('rev-parse', '--verify', '-q', ref):
        fails.append(f'ready: close did not delete {ref}: {rc}: {o}')
    return fails


def case_ready_unregistered(script, base):
    """T-0610: in a repo whose factory mailbox is not registered, ready on uncommitted work pins the ref, unlocks the
    lane, prints a warning naming `lanes.py list --ready` and `messages.py register --name factory`, and exits 0."""
    t = Fixture(base, script, 'readyun')
    t.ticket(92, 'unregistered', claimed=True)
    hp = t.top / '.sdlc' / '0092-t' / 'handoff.md'
    hp.write_text(hp.read_text() + '\n## Acceptance criteria\n1. `true` exits 0.\n')
    lane, tree, _ = t.open('unreg', 'T-92', keep_lock=True)
    (tree / 'keep.txt').write_text('edited\n')
    ref = 'refs/sdlc/ready/T-92'
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    fails = []
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines():
        fails.append(f'ready: with no factory registered ready did not exit 0 with {ref} pinned: {rc}: {o}')
    if 'not sent to factory' not in o or 'lanes.py list --ready' not in o or 'messages.py register --name factory' not in o:
        fails.append(f'ready: the unregistered-factory warning does not name list --ready and the register step: {o}')
    if any(b.startswith(f'worktree {tree}\n') and '\nlocked' in b for b in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append(f'ready: the lane is still locked: {o}')
    if list((t.top / '.sdlc' / 'messages' / 'new' / 'factory').glob('*.md')):
        fails.append('ready: a message reached an unregistered factory')
    return fails


def case_ready_once(script, base):
    """T-0694: with no factory mailbox, two readies in one session print the full warning once and then
    `not sent: no factory mailbox (warned once)`; a new session warns in full again; --notify-cmd runs in the main
    checkout with the ticket, sha and lane path in its environment, prints `notified:`, replaces the warning, and a
    failing command is a warning that leaves the exit code 0."""
    t = Fixture(base, script, 'readyonce')
    t.ticket(93, 'warn once', claimed=True)
    hp = t.top / '.sdlc' / '0093-t' / 'handoff.md'
    hp.write_text(hp.read_text() + '\n## Acceptance criteria\n1. `true` exits 0.\n')
    lane, tree, _ = t.open('once', 'T-93', keep_lock=True)
    (tree / 'keep.txt').write_text('edited\n')
    sess = {'CLAUDE_CODE_SESSION_ID': 'once-a'}
    full, short = 'warning: not sent to factory', 'not sent: no factory mailbox (warned once)'
    fails = []
    rc1, o1 = t.lanes('ready', cwd=tree, env=sess)
    (tree / 'keep.txt').write_text('edited again\n')
    rc2, o2 = t.lanes('ready', cwd=tree, env=sess)
    if rc1 or rc2 or full not in o1 or short in o1 or full in o2 or short not in o2.splitlines():
        fails.append(f'ready once: want the full warning then the short line in one session, got {rc1}: {o1} / {rc2}: {o2}')
    rc3, o3 = t.lanes('ready', cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-b'})
    if rc3 or full not in o3:
        fails.append(f'ready once: a new session did not warn in full: {rc3}: {o3}')
    mark = t.dir / 'notified.txt'
    cmd = f'echo "$SDLC_READY_TICKET $SDLC_READY_SHA $SDLC_READY_PATH $(pwd -P)" > {mark}'
    rc4, o4 = t.lanes('ready', '--notify-cmd', cmd, cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-c'})
    sha = t.g('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-93')
    want = f'T-93 {sha} {os.path.realpath(tree)} {os.path.realpath(t.top)}'
    if rc4 or f'notified: {cmd} rc=0' not in o4 or full in o4 or short in o4 or not mark.exists() \
            or mark.read_text().strip() != want:
        fails.append(f'ready once: --notify-cmd want {want!r} written and no mailbox warning, got {rc4}: {o4}')
    rc5, o5 = t.lanes('ready', '--notify-cmd', 'exit 3', cwd=tree, env={'CLAUDE_CODE_SESSION_ID': 'once-d'})
    if rc5 or 'notified: exit 3 rc=3' not in o5 or 'warning: --notify-cmd exited 3' not in o5:
        fails.append(f'ready once: a failing --notify-cmd did not warn with exit 0: {rc5}: {o5}')
    return fails


def case_sweep_mergelock(script, base):
    t = Fixture(base, script, 'mlock')
    lanes_dir = t.top / '.worktrees' / 'fanout'
    (lanes_dir / 'logs').mkdir(parents=True)
    mlock = lanes_dir / 'merge.lock'
    mlock.write_text('')
    tree = lanes_dir / 'a'
    t.g('worktree', 'add', '-q', '-b', 'wave1-a', str(tree))
    t.work(tree)
    t.merge('wave1-a')
    fails = []
    with open(mlock, 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            rc, o = t.lanes('sweep', '--apply')
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)
    if rc or 'kept a: merging (merge.lock held)' not in o.splitlines() or not tree.is_dir():
        fails.append(f'sweep merge.lock: with the lock held want the lane kept as merging, got {rc}: {o}')
    rc, o = t.lanes('sweep', '--apply')
    if rc or 'closed a (ancestor)' not in o.splitlines() or tree.exists():
        fails.append(f'sweep merge.lock: once released want the lane closed, got {rc}: {o}')
    return fails


def case_live_lane(script, base):
    """T-0870: kind live opens with no ticket, locked by the session, with no ticket record, claim ref or commit in main;
    list --overlap from main names it, who does not count it; ready pins refs/sdlc/ready/<leaf> with no criteria and
    mails the factory, list --ready shows it, finish --no-ticket lands it and drops the pin. Live refuses a ticket or
    --claim, and fanout and solo still refuse an open with no ticket."""
    t = Fixture(base, script, 'live')
    fails = []
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('open', 'live-docs', '--kind', 'live')
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
    if rc or not m or 'locked: ' not in o:
        return [f'open live: want exit 0, opened and locked:, got {rc}: {o}']
    leaf, tree, b = m.group(1), Path(m.group(2)), m.group(3)
    rec = json.loads((tree / RECORD).read_text())
    if (leaf, b, rec.get('kind'), rec.get('tickets'), rec.get('into')) != ('live-docs', 'lane/live-docs', 'live', [], 'main') \
            or not rec.get('lock') or LOCAL_ID.search(str(rec['lock'])):
        fails.append(f'open live: want leaf live-docs, branch lane/live-docs, kind live, no tickets, into main and a lock, got {leaf} {b} {rec}')
    if not any(x.startswith(f'worktree {tree}\n') and '\nlocked' in x for x in t.g('worktree', 'list', '--porcelain').split('\n\n')):
        fails.append('open live: the tree is not locked')
    if t.g('rev-parse', 'main') != head or t.g('status', '--porcelain') or t.g('for-each-ref', 'refs/sdlc'):
        fails.append('open live: main moved, is dirty, or a claim or ready ref was written')
    rc, o = t.lanes('list', '--json')
    rows = json.loads(o) if not rc else []
    if [r.get('kind') for r in rows if r.get('lane') == leaf] != ['live']:
        fails.append(f'open live: list --json does not show kind live, got {rc}: {o}')
    rc, o = t.lanes('who')
    if rc or o != 'none':
        fails.append(f'who: a live lane counted as a factory, got {rc}: {o}')
    t.work(tree, {'src/a.txt': 'a\n'})
    t.write({'b.txt': 'b\n'}, cwd=tree)
    rc, o = t.lanes('list', '--overlap', 'src/a.txt', 'b.txt')
    if rc or set(o.splitlines()) != {f'overlap {leaf} src/a.txt', f'overlap {leaf} b.txt'}:
        fails.append(f'overlap: want the live lane named for src/a.txt and b.txt, got {rc}: {o}')
    reg = subprocess.run([sys.executable, str(HERE / 'messages.py'), 'register', '--name', 'factory', '--harness', 'claude'],
                         cwd=str(t.top), capture_output=True, text=True)
    if reg.returncode:
        return fails + [f'ready live: cannot register the factory: {reg.stderr}']
    ref = READY_REFS + leaf
    rc, o = t.lanes('ready', cwd=tree)
    sha = t.g('rev-parse', '--verify', '-q', ref) if t.ok('rev-parse', '--verify', '-q', ref) else ''
    if rc or not sha or f'ready: {ref} {sha}' not in o.splitlines() or f'unlocked: {rec.get("lock")}' not in o:
        fails.append(f'ready live: want {ref} pinned and the lane unlocked, got {rc}: {o}')
    msgs = list((t.top / '.sdlc' / 'messages' / 'new' / 'factory').glob('*.md'))
    text = msgs[0].read_text() if len(msgs) == 1 else ''
    if f'topic: ready {leaf}' not in text or f'{sha} {tree}' not in text:
        fails.append(f'ready live: want one message `ready {leaf}` carrying the sha and lane path, got {len(msgs)}: {text}')
    rc, o = t.lanes('list', '--ready')
    if rc or o.splitlines() != [f'{leaf}  {leaf}  {sha}  {tree}']:
        fails.append(f'ready live: list --ready want the live row, got {rc}: {o}')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o:
        fails.append(f'finish live: want exit 0 and done, got {rc}: {o}')
    if not (t.ok('cat-file', '-e', 'main:src/a.txt') and t.ok('cat-file', '-e', 'main:b.txt')):
        fails.append('finish live: main lacks the lane work')
    if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}') or t.ok('rev-parse', '--verify', '-q', ref):
        fails.append('finish live: the lane tree, branch or ready ref is left')
    for args, want in ((('open', 'tk', '--kind', 'live', '--ticket', 'T-1'), 'kind live takes no --ticket'),
                       (('open', 'cl', '--kind', 'live', '--claim'), 'kind live takes no --ticket or --claim'),
                       (('open', 'nf'), 'kind fanout needs --ticket'), (('open', 'ns', '--kind', 'solo'), 'kind solo needs --ticket')):
        rc, o = t.lanes(*args)
        if rc != 1 or want not in o:
            fails.append(f'{" ".join(args)}: want exit 1 and {want!r}, got {rc}: {o}')
    if t.g('for-each-ref', 'refs/sdlc', 'refs/heads/lane') or t.g('status', '--porcelain'):
        fails.append('refusals: a claim, ready or lane ref was left, or main is dirty')
    return fails


# conflict-marker lines for the T-0872 cases, built so no line of this script starts with one
LT, EQ, GT = '<' * 7, '=' * 7, '>' * 7
CONFLICTED = f'top\n{LT} HEAD\nours\n{EQ}\ntheirs\n{GT} lane\n'


def case_finish_markers(script, base):
    """T-0872 (#92): finish --no-ticket refuses a staged conflict marker at the commit step with nothing committed, and a
    lane commit that added one (under a clean tip) before the merge with nothing merged; trailing whitespace still lands."""
    t = Fixture(base, script, 'fin-markers')
    fails = []
    leaf, tree, b = t.open('staged', None, '--kind', 'integration')
    t.work(tree, {'ok.txt': 'ok\n'})
    t.write({'a.txt': CONFLICTED}, cwd=tree)
    head, tip = t.g('rev-parse', 'main'), t.g('rev-parse', b)
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if t.g('rev-parse', b) != tip:
        fails.append(f'staged marker committed: the lane branch moved, got {rc}: {o}')
    if rc != 1 or 'commit: stopped: conflict marker in a.txt (staged)' not in o or 'nothing committed' not in o:
        fails.append(f'staged marker: want exit 1 naming a.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('staged marker: main moved or the lane was closed')
    leaf, tree, b = t.open('range', None, '--kind', 'integration')
    t.work(tree, {'b.txt': CONFLICTED})
    bad = t.g('rev-parse', '--short=7', 'HEAD', cwd=tree)
    t.work(tree, {'b.txt': 'resolved\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append(f'range marker landed: main moved or the lane was closed, got {rc}: {o}')
    if rc != 1 or f'land: stopped: conflict marker in b.txt at {bad} work' not in o or 'nothing merged' not in o:
        fails.append(f'range marker: want exit 1 naming b.txt at {bad}, got {rc}: {o}')
    leaf, tree, b = t.open('space', None, '--kind', 'integration')
    t.work(tree, {'w.txt': 'trailing   \n\tmixed \t\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or t.g('show', 'main:w.txt') != 'trailing   \n\tmixed':
        fails.append(f'trailing whitespace: want it landed, got {rc}: {o}')
    return fails


def case_finish_markers_ticketed(script, base):
    """T-1186 (#521): a ticketed finish refuses a staged conflict marker at the commit step, and a merge commit of the lane
    that added one (resolved with the markers kept) at the land step, main unmoved and the lane open; a clean lane lands."""
    fails = []
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-staged')
    t.write({'m.txt': CONFLICTED}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if t.g('rev-parse', f'refs/heads/{b}') != tip0:
        fails.append(f'ticketed staged marker committed: the lane branch moved, got {rc}: {o}')
    if rc != 1 or 'commit: stopped: conflict marker in m.txt (staged)' not in o or 'nothing committed' not in o:
        fails.append(f'ticketed staged marker: want exit 1 naming m.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
        fails.append(f'ticketed staged marker: main moved or the lane was closed: {finish_state(t, b, leaf)}')
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-range')
    t.work(tree, {'c.txt': 'base\n'})
    t.g('checkout', '-q', '-b', 'side', cwd=tree)
    t.commit('side edit', {'c.txt': 'side\n'}, cwd=tree)
    t.g('checkout', '-q', b, cwd=tree)
    t.commit('lane edit', {'c.txt': 'lane\n'}, cwd=tree)
    if t.ok('merge', '-q', '-m', 'Merge side', 'side', cwd=tree):
        fails.append('ticketed range fixture: the merge did not conflict')
    t.g('add', 'c.txt', cwd=tree)  # the resolve that kept the markers
    t.g('commit', '-q', '-m', 'Merge side', cwd=tree)
    bad = t.g('rev-parse', '--short=7', 'HEAD', cwd=tree)
    main0 = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
        fails.append(f'ticketed range marker landed: main moved or the lane was closed {finish_state(t, b, leaf)}, got {rc}: {o}')
    if rc != 1 or f'land: stopped: conflict marker in c.txt at {bad} Merge side' not in o or 'nothing merged' not in o:
        fails.append(f'ticketed range marker: want exit 1 naming c.txt at {bad}, got {rc}: {o}')
    t, leaf, tree, b = finish_fixture(script, base, 'fin-t-clean')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'ticketed clean lane: want it landed, got {rc} {finish_state(t, b, leaf)}: {o}')
    return fails


def case_finish_generated(script, base):
    """T-0872 (#92): a scratch-merge conflict only in lane_generated: paths takes into's side, runs lane_regenerate and
    lands the regenerated content; a conflict in any other path stops with nothing merged."""
    t = Fixture(base, script, 'fin-gen')
    t.write({'.sdlc/config': 'lane_generated: gen/*.txt none/*.json\nlane_regenerate: cat src/a.txt src/b.txt > gen/out.txt\n'})
    t.commit('sources', {'src/a.txt': 'a1\n', 'src/b.txt': 'b1\n', 'gen/out.txt': 'a1\nb1\n'})
    fails = []
    leaf, tree, b = t.open('regen', None, '--kind', 'integration')
    t.work(tree, {'src/b.txt': 'b2\n', 'gen/out.txt': 'a1\nb2\n'})
    t.commit('main moves', {'src/a.txt': 'a2\n', 'gen/out.txt': 'a2\nb1\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    got = t.g('show', 'main:gen/out.txt') if t.ok('cat-file', '-e', 'main:gen/out.txt') else None
    if rc or 'land: regenerated gen/out.txt (cat src/a.txt src/b.txt > gen/out.txt)' not in o or got != 'a2\nb2':
        fails.append(f'generated conflict: want exit 0 and gen/out.txt regenerated as a2 b2, got {got!r}, {rc}: {o}')
    if tree.exists() or t.g('status', '--porcelain'):
        fails.append('generated conflict: the lane is left or main is dirty')
    leaf, tree, b = t.open('other', None, '--kind', 'integration')
    t.work(tree, {'keep.txt': 'lane\n', 'gen/out.txt': 'lane\n'})
    t.commit('main keeps', {'keep.txt': 'main\n', 'gen/out.txt': 'main\n'})
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'conflict in keep.txt (not a lane_generated: path)' not in o or 'nothing merged' not in o:
        fails.append(f'other conflict: want exit 1 naming keep.txt, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('other conflict: main moved or the lane was closed')
    return fails


def case_finish_after_land(script, base):
    """T-0872 (#92): lane_after_land: commands run in order in the main checkout after the fast-forward; a failing one
    prints after-land: failed rc=<n> (<cmd>), skips the rest and exits 1 with main fast-forwarded and the lane closed."""
    t = Fixture(base, script, 'fin-after')
    log = t.dir / 'after.log'
    t.write({'.sdlc/config': f'lane_after_land: pwd -P > {log}\nlane_after_land: git log -1 --format=%s >> {log}\n'})
    fails = []
    leaf, tree, b = t.open('after', None, '--kind', 'integration')
    t.work(tree, {'built.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    got = log.read_text().splitlines() if log.is_file() else []
    if rc or f'after-land: ok (pwd -P > {log})' not in o or got != [str(t.top), f'Merge lane {leaf}']:
        fails.append(f'after-land: want exit 0 and the commands run in main after the merge, got {got}, {rc}: {o}')
    never = t.dir / 'never'
    t.write({'.sdlc/config': f'lane_after_land: exit 3\nlane_after_land: touch {never}\n'})
    leaf, tree, b = t.open('fails', None, '--kind', 'integration')
    t.work(tree, {'built2.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'after-land: failed rc=3 (exit 3)' not in o or never.exists():
        fails.append(f'after-land failed: want exit 1, the failed line and the rest skipped, got {rc}: {o}')
    if not t.ok('cat-file', '-e', 'main:built2.txt') or t.g('show', '-s', '--format=%s', 'main') != f'Merge lane {leaf}' \
            or tree.exists():
        fails.append('after-land failed: main is not fast-forwarded to the merge or the lane is left')
    return fails


def case_finish_live_into(script, base):
    """T-0872: finish --no-ticket lands a live lane opened --into another branch into that branch, by update-ref when no
    tree has it checked out and by a fast-forward in the tree that has; main does not move."""
    t = Fixture(base, script, 'fin-into')
    fails = []
    head = t.g('rev-parse', 'main')
    t.g('branch', 'dev')
    t.g('branch', 'wip')
    wt = t.dir / 'wip-tree'
    t.g('worktree', 'add', '-q', str(wt), 'wip')
    for into, f in (('dev', 'dev.txt'), ('wip', 'wip.txt')):
        leaf, tree, b = t.open(f'live-{into}', None, '--kind', 'live', '--into', into)
        t.work(tree, {f: 'x\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc or f'land: merged {b} into {into}' not in o or not t.ok('cat-file', '-e', f'{into}:{f}'):
            fails.append(f'live --into {into}: want exit 0 and {f} on {into}, got {rc}: {o}')
        if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'):
            fails.append(f'live --into {into}: the lane tree or branch is left')
    if t.g('rev-parse', 'main') != head:
        fails.append('live --into: main moved')
    if not (wt / 'wip.txt').is_file() or t.g('status', '--porcelain', cwd=wt):
        fails.append('live --into wip: the tree holding wip was not fast-forwarded clean')
    return fails


def case_claims(script, base):
    """T-0874 (#102): lane a owns src/lib/*.ts; b's own claim on the uncreated src/lib/app-scopes.ts is refused naming
    a, as is an append claim against a's own; two append claims on CHANGELOG.md both hold with a warning; list
    --overlap from main prints the claims, status shows them on a's row, owners lists them; closing a releases its
    claims so b's claim then succeeds; claim --release drops one glob."""
    t = Fixture(base, script, 'claims')
    la, ta, _ = t.open('a', 'T-1')
    lb, tb, _ = t.open('b', 'T-2')
    fails = []
    rc, o = t.lanes('claim', la, 'src/lib/*.ts')
    if rc or o != f'claimed {la} src/lib/*.ts (own)':
        fails.append(f'claim: want a to own src/lib/*.ts, got {rc}: {o}')
    rc, o = t.lanes('claim', lb, 'src/lib/app-scopes.ts')
    if rc != 1 or f'claim refused: src/lib/app-scopes.ts meets src/lib/*.ts, claimed own by {la}' not in o:
        fails.append(f'claim owner: want the second own claim refused naming {la}, got {rc}: {o}')
    rc, o = t.lanes('claim', lb, 'src/lib/*.ts', '--append')
    if rc != 1 or f'claimed own by {la}' not in o:
        fails.append(f'claim owner: want an append claim on an owned glob refused naming {la}, got {rc}: {o}')
    rc, o = t.lanes('claim', la, 'CHANGELOG.md', '--append')
    rc2, o2 = t.lanes('claim', lb, 'CHANGELOG.md', '--append')
    if rc or rc2 or f'warn: CHANGELOG.md meets CHANGELOG.md, also claimed append by {la}; expect conflicts' not in o2:
        fails.append(f'claim append: want both append claims held and a warning, got {rc}: {o} and {rc2}: {o2}')
    rc, o = t.lanes('list', '--overlap', 'src/lib/app-scopes.ts', 'CHANGELOG.md')
    want = {f'claimed {la} src/lib/*.ts', f'claimed {la} CHANGELOG.md (append)', f'claimed {lb} CHANGELOG.md (append)'}
    if rc or set(o.splitlines()) != want:
        fails.append(f'claim overlap: want {sorted(want)}, got {rc}: {o}')
    rc, o = t.lanes('claim', lb, 'docs/', '--append')
    rc2, o2 = t.lanes('list', '--overlap', './docs//new.md')
    if rc or o != f'claimed {lb} docs (append)' or rc2 or o2 != f'claimed {lb} docs (append)':
        fails.append(f'claim normalize: want docs/ stored as docs and met by ./docs//new.md, got {rc}: {o} then {rc2}: {o2}')
    rc, o = t.lanes('claim', '--release', lb, 'docs')
    rc2, o2 = t.lanes('claim', la, '../x')
    if rc or rc2 != 1 or 'bad claim glob' not in o2:
        fails.append(f'claim normalize: want docs released and ../x refused, got {rc}: {o} then {rc2}: {o2}')
    rc, o = t.lanes('list', '--overlap', 'src/lib/app-scopes.ts', cwd=ta)
    if rc or o:
        fails.append(f'claim overlap: the current lane\'s own claim is not listed, got {rc}: {o}')
    rc, o = t.lanes('status', '--json', env={'SDLC_GATE_DIR': str(t.dir / 'no-gate')})
    try:
        rows = {r['lane']: r for r in json.loads(o)} if not rc else {}
    except ValueError:
        rows = {}
    if rows.get(la, {}).get('claims') != ['CHANGELOG.md', 'src/lib/*.ts'] or rows.get(lb, {}).get('claims') != ['CHANGELOG.md']:
        fails.append(f'claim status: want each row to carry its claims, got {rc}: {o}')
    rc, o = t.lanes('owners')
    if rc or len(o.splitlines()) != 3 or not all(f'  {x}  ' in o for x in (la, lb)):
        fails.append(f'owners: want three claims of {la} and {lb}, got {rc}: {o}')
    rc, o = t.lanes('close', la)
    if rc or f'released {la} src/lib/*.ts' not in o or f'released {la} CHANGELOG.md' not in o:
        fails.append(f'claim close: want close to release both claims of {la}, got {rc}: {o}')
    rc, o = t.lanes('claim', lb, 'src/lib/app-scopes.ts')
    if rc:
        fails.append(f'claim close: want b to claim the path once a closed, got {rc}: {o}')
    rc, o = t.lanes('claim', '--release', lb, 'CHANGELOG.md')
    rc2, o2 = t.lanes('owners')
    if rc or o != f'released {lb} CHANGELOG.md' or rc2 or [l.split()[:3] for l in o2.splitlines()] != [['src/lib/app-scopes.ts', lb, 'own']]:
        fails.append(f'claim release: want one glob dropped, got {rc}: {o} then {rc2}: {o2}')
    return fails


def case_claims_check(script, base):
    """T-0875 (#102): lane own owns fin2.txt and nt.txt and holds fin.txt as append; the finish lane fin claims its
    own mine.txt. claims check in fin refuses fin2.txt naming own, warns on fin.txt, passes mine.txt; --staged sees
    only the index; outside a lane it passes. ready and finish stop with nothing pinned, committed or merged, as does
    finish --no-ticket on a lane changing nt.txt; once own releases fin2.txt, ready pins and finish lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'claims-check', gate='true')
    lo, _, _ = t.open('own', None, '--kind', 'integration')
    for args in ((lo, 'fin2.txt', 'nt.txt'), (lo, 'fin.txt', '--append'), (leaf, 'mine.txt')):
        rc, o = t.lanes('claim', *args)
        if rc:
            return [f'claims check: cannot claim {args}: {rc}: {o}']
    t.write({'mine.txt': 'mine\n'}, cwd=tree)
    fails = []
    owned, warn = f'owned by {lo}: fin2.txt (fin2.txt)', f'append: fin.txt also claimed by {lo}'
    rc, o = t.lanes('claims', 'check', cwd=tree)
    if rc != 1 or set(o.splitlines()) != {owned, warn}:
        fails.append(f'claims check: want exit 1 with {owned!r} and {warn!r} only, got {rc}: {o}')
    rc, o = t.lanes('claims', 'check', '--staged', cwd=tree)
    t.g('add', 'fin2.txt', cwd=tree)
    rc2, o2 = t.lanes('claims', 'check', '--staged', cwd=tree)
    t.g('reset', '-q', cwd=tree)
    if rc or 'meets no claim' not in o or rc2 != 1 or o2 != owned:
        fails.append(f'claims check --staged: want 0 with nothing staged, then 1 on a staged fin2.txt, got {rc}: {o} then {rc2}: {o2}')
    rc, o = t.lanes('claims', 'check')
    if rc or o != 'not in a lane':
        fails.append(f'claims check: outside a lane want exit 0 and not in a lane, got {rc}: {o}')
    rc, o = t.lanes('ready', cwd=tree)
    if rc != 1 or owned not in o or 'nothing pinned' not in o or t.ok('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-0001'):
        fails.append(f'claims ready: want ready refused naming {lo} with no ready ref, got {rc}: {o}')
    head, lhead, dirty = t.g('rev-parse', 'main'), t.g('rev-parse', 'HEAD', cwd=tree), t.g('status', '--porcelain', cwd=tree)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or owned not in o or 'claims: stopped:' not in o or 'record:' in o:
        fails.append(f'claims finish: want finish stopped at claims naming {lo}, got {rc}: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', 'HEAD', cwd=tree), t.g('status', '--porcelain', cwd=tree)) != (head, lhead, dirty):
        fails.append('claims finish: a refused finish moved main, committed in the lane or changed its tree')
    ln, tn, _ = t.open('nt', None, '--kind', 'integration')
    t.work(tn, {'nt.txt': 'nt\n'})
    rc, o = t.lanes('finish', ln, '--no-ticket', env=FIN_ENV)
    if rc != 1 or f'owned by {lo}: nt.txt (nt.txt)' not in o or 'claims: stopped:' not in o or t.g('rev-parse', 'main') != head \
            or not tn.is_dir():
        fails.append(f'claims finish --no-ticket: want a stop naming {lo} with main unmoved, got {rc}: {o}')
    rc, o = t.lanes('claim', '--release', lo, 'fin2.txt')
    rc2, o2 = t.lanes('ready', cwd=tree)
    if rc or rc2 or warn not in o2 or not t.ok('rev-parse', '--verify', '-q', 'refs/sdlc/ready/T-0001'):
        fails.append(f'claims ready: once {lo} released fin2.txt want ready to pin with the append warning, got {rc2}: {o2}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or warn not in o or f'finish: {leaf} done' not in o or not t.ok('cat-file', '-e', 'main:mine.txt'):
        fails.append(f'claims finish: once released want finish to land with the append warning, got {rc}: {o}')
    return fails


def case_status(script, base):
    """T-0873: lanes.py status, two lanes touching keep.txt: a commits it twice-ahead, b commits b.txt and edits
    keep.txt uncommitted, main then changes keep.txt. a is +2/-1 and conflicts, b is +1/-1, clean, 1 uncommitted file
    with a change time; each row names the other in overlaps. A fake gate ledger (temp SDLC_GATE_DIR) with a grant
    whose cwd is under a and a queue row in b shows running on a and queued on b; an empty one shows none."""
    import gate_lock  # same scripts/ dir; local because only this case writes a ledger
    t = Fixture(base, script, 'status')
    la, ta, _ = t.open('a', 'T-1')
    lb, tb, _ = t.open('b', 'T-2')
    t.work(ta, {'keep.txt': 'a\n'})
    t.work(ta, {'a2.txt': 'a2\n'})
    t.work(tb, {'b.txt': 'b\n'})
    (tb / 'keep.txt').write_text('b\n')
    t.commit('main moves', {'keep.txt': 'main\n'})
    empty, gdir = t.dir / 'gate-empty', t.dir / 'gate'
    empty.mkdir()
    gdir.mkdir()
    led = gate_lock.empty_ledger()
    me = dict(pid=os.getpid(), need={gate_lock.COMPUTE: 1}, repo=str(t.top), priority=0)
    led['grants'].append(dict(me, id='g1', name='gate-a', seq=1, granted_at=time.time(), cwd=str(ta / 'src')))
    led['queue'].append(dict(me, id='q1', name='gate-b', seq=2, enqueued_at=time.time(), cwd=str(tb)))
    led['seq'] = 2
    (gdir / 'ledger.json').write_text(json.dumps(led))
    fails = []
    rc, o = t.lanes('status', '--json', env={'SDLC_GATE_DIR': str(empty)})
    try:
        rows = {r['lane']: r for r in json.loads(o)} if not rc else {}
    except ValueError:
        rows = {}
    a, b = rows.get(la, {}), rows.get(lb, {})
    if set(rows) != {la, lb}:
        return [f'status: want rows for {la} and {lb}, got {rc}: {o}']
    if (a.get('ahead'), a.get('behind'), a.get('merge'), a.get('uncommitted'), a.get('last_change')) != (2, 1, 'conflict', 0, None):
        fails.append(f'status a: want +2/-1, conflict, 0 uncommitted, no change time, got {a}')
    if (b.get('ahead'), b.get('behind'), b.get('merge'), b.get('uncommitted')) != (1, 1, 'clean', 1) or not b.get('last_change'):
        fails.append(f'status b: want +1/-1, clean, 1 uncommitted with a change time, got {b}')
    if not a.get('last_commit') or a.get('last_commit_age_s', 0) < 86400:
        fails.append(f'status a: want a last commit days old, got {a}')
    if a.get('overlaps') != {lb: ['keep.txt']} or b.get('overlaps') != {la: ['keep.txt']}:
        fails.append(f'status overlap: want each row to name the other on keep.txt, got {a.get("overlaps")} and {b.get("overlaps")}')
    if a.get('gate') != [] or b.get('gate') != []:
        fails.append(f'status gate: an empty ledger shows a gate row, got {a.get("gate")} and {b.get("gate")}')
    rc, o = t.lanes('status', env={'SDLC_GATE_DIR': str(gdir)})
    lines = o.splitlines()
    row = {l.split()[0]: l for l in lines[1:] if l.split()}
    if rc or not lines or not lines[0].startswith('lane') or set(row) != {la, lb}:
        return fails + [f'status text: want a header and two rows, got {rc}: {o}']
    if not re.search(r'\+2/-1\s+conflict\s+0\s', row[la]) or 'running gate-a' not in row[la] or not row[la].endswith(f'overlaps {lb}'):
        fails.append(f'status text a: want +2/-1 conflict 0, running gate-a and overlaps {lb}, got {row[la]}')
    if not re.search(r'\+1/-1\s+clean\s+1\s', row[lb]) or 'queued #1 gate-b' not in row[lb] or not row[lb].endswith(f'overlaps {la}'):
        fails.append(f'status text b: want +1/-1 clean 1, queued #1 gate-b and overlaps {la}, got {row[lb]}')
    return fails


def case_finish_receipt(script, base):
    """T-1269: the land gate of finish --no-ticket is reused when the lane ran it green with a receipt on the tree the merge
    gives, and runs when main moved since or .sdlc/config says gate_receipts: off."""
    fails = []
    for label, moved, off, want in (('same', False, False, 1), ('moved', True, False, 2), ('off', False, True, 2), ('flaky', False, False, 1)):
        t = Fixture(base, script, f'fin-receipt-{label}')
        count = t.dir / 'count'
        gate = f'echo ran | tee -a {shlex.quote(str(count))}'
        t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                                 '.sdlc/config': f'land_gate: {gate}\n' + ('gate_receipts: off\n' if off else '')})
        leaf, tree, _ = t.open('live', None, '--kind', 'integration')
        t.work(tree, {'live.txt': 'live\n'})
        subprocess.run([sys.executable, str(HERE / 'gate_lock.py'), 'run', '--slots', '0', '--receipt', str(t.dir / 'copy.json'), '--', 'bash', '-c', gate],
                       cwd=str(tree), capture_output=True, text=True, timeout=60)
        if label == 'flaky':  # T-1270: green only because its one failed test passed alone
            rec = pathlib.Path(json.loads((t.dir / 'copy.json').read_text())['log']).with_suffix('.json')
            rec.write_text(json.dumps(dict(json.loads(rec.read_text()), outcome='child_failed', rc=1, failed_tests=1,
                                           alone=[{'test': 't.py::test_x', 'result': 'passed'}])))
        if moved:
            t.commit('main moved', {'other.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        n = len(count.read_text().splitlines())
        if rc or n != want or ('land: gate reused: ' in o) != (want == 1):
            fails.append(f'finish receipt {label}: want exit 0 and {want} gate run(s), got {rc} and {n}: {o}')
        if ('passed with 1 flaky test: t.py::test_x' in o) != (label == 'flaky'):
            fails.append(f'finish receipt {label}: the flaky test is named only when there is one: {o}')
    return fails


def case_finish_chain_skip(script, base):
    """T-1004: a chain task whose step 2 has no verifier result but a `## Skipped` verifier entry for step 2 finishes,
    as tickets.py close lets it close; the verdict line names the skipped step. Without the entry it stops at verdict."""
    fails = []
    for label, entry, want_rc in (('finish-chain-skip', True, 0), ('finish-chain-noskip', False, 1)):
        t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, size='L4')
        folder = tree / '.sdlc' / '0001-fin'
        rd = order.records_dir(folder, create=True)
        for n in (1, 2):
            (rd / f'step-{n}').mkdir()
        (rd / 'step-1' / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
        if entry:
            (folder / 'skips.md').write_text('## Skipped\n- skip: verifier; step: 2; reason: docs only; decided: maintainer\n')
        main0 = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if want_rc == 0:
            if rc or 'verdict: pass (step-1/verifier-L2.md, step-2 skipped)' not in o \
                    or f'lane: closed {leaf}' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
                fails.append(f'finish chain skip: want exit 0, step 2 skipped, closed and landed, got {rc} '
                             f'{finish_state(t, b, leaf)}: {o}')
        elif rc != 1 or 'verdict: stopped: step-2 no verifier result; nothing merged' not in o \
                or t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
            fails.append(f'finish chain no skip: want exit 1 at verdict naming step-2, main unmoved, got {rc} '
                         f'{finish_state(t, b, leaf)}: {o}')
    return fails


# markers the mutant copies edit; each is joined so the selftest's own text does not contain the marked line
def case_finish_stray_root(script, base):
    """T-0938: a lane holding an unnamed .mcp.json (uncommitted) and AGENTS.md (in a lane commit) stops finish at scope
    naming both, nothing committed or merged; once the handoff names them the same lane lands them."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-stray')
    t.work(tree, {'AGENTS.md': 'generated\n'})
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'scope: stopped: host-loaded root files the T-0001 handoff does not name: .mcp.json, ' \
        'AGENTS.md;' in o else [f'stray root: want exit 1 and a scope stop naming .mcp.json and AGENTS.md, got {rc}: {o}']
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle', 'close')):
        fails.append(f'stray root: a step after the scope stop ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0) or t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append('stray root: main or the lane branch moved')
    h = tree / '.sdlc' / '0001-fin' / 'handoff.md'
    h.write_text(h.read_text() + '\n## Intent\n- Do:\n  - write `.mcp.json` and the root AGENTS.md\n- Non-goals: none\n')  # T-0983: a Do line names them
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not (t.ok('cat-file', '-e', 'main:.mcp.json') and t.ok('cat-file', '-e', 'main:AGENTS.md')):
        fails.append(f'stray root: once the handoff names them want finish to land .mcp.json and AGENTS.md, got {rc}: {o}')
    return fails


def case_finish_stray_root_context(script, base):
    """T-0983: a handoff that quotes .mcp.json only in Context (an example, not a scope line) still stops finish at scope
    naming it; a Do line that lists it lets the lane land."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-stray-ctx')
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    h = tree / '.sdlc' / '0001-fin' / 'handoff.md'
    h.write_text(h.read_text() + '\n## Context\n- a role may generate `.mcp.json`, quoted here as an example\n')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'scope: stopped: host-loaded root files the T-0001 handoff does not name: .mcp.json;' in o \
        else [f'stray root context: want exit 1 and a scope stop naming .mcp.json, got {rc}: {o}']
    if fails:
        return fails
    h.write_text(h.read_text() + '\n## Intent\n- Do:\n  - add `.mcp.json`\n')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append(f'stray root context: once a Do line lists it want finish to land .mcp.json, got {rc}: {o}')
    return fails


def case_finish_no_ticket_stray(script, base):
    """T-0942: a --no-ticket lane holding an uncommitted .mcp.json and a committed AGENTS.md stops at scope naming both,
    nothing committed or merged; --allow-root lands them."""
    t = Fixture(base, script, 'fin-nt-stray')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.sdlc/runtime/\n', '.sdlc/config': 'land_gate: test -e live.txt\n'})
    leaf, tree, b = t.open('live', None, '--kind', 'integration')
    t.work(tree, {'live.txt': 'live\n', 'AGENTS.md': 'generated\n'})
    t.write({'.mcp.json': '{}\n'}, cwd=tree)
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    fails = [] if rc == 1 and 'scope: stopped: host-loaded root files with no ticket handoff to name them: .mcp.json, ' \
        'AGENTS.md;' in o else [f'no-ticket stray root: want exit 1 and a scope stop naming .mcp.json and AGENTS.md, got {rc}: {o}']
    if fails:
        return fails  # the guard missed: the lane landed, nothing more to compare
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle')):
        fails.append(f'no-ticket stray root: a step after the scope stop ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0) or t.ok('cat-file', '-e', 'main:.mcp.json'):
        fails.append('no-ticket stray root: main or the lane branch moved')
    rc, o = t.lanes('finish', leaf, '--no-ticket', '--allow-root', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or not (t.ok('cat-file', '-e', 'main:.mcp.json') and t.ok('cat-file', '-e', 'main:AGENTS.md')):
        fails.append(f'no-ticket stray root: with --allow-root want finish to land .mcp.json and AGENTS.md, got {rc}: {o}')
    return fails


def case_open_skips(script, base):
    """T-1015: `steps.py lane` run in main before a lane exists writes an untracked skips.md there; open moves it
    into the lane (its `- lane:` line in the lane's skips.md, merged without a duplicate into one the lane already has)
    and main lists no skips.md. A committed skips.md stays in main."""
    t = Fixture(base, script, 'openskips')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             h: ticket_file('T-0001', claimed=True)})
    r = subprocess.run([sys.executable, str(HERE / 'steps.py'), 'lane', '.sdlc/0001-one'], cwd=str(t.top), capture_output=True, text=True)
    sk = t.top / '.sdlc' / '0001-one' / 'skips.md'
    if r.returncode or not sk.is_file() or '- lane: ' not in sk.read_text(encoding='utf-8'):
        return [f'open skips: steps.py lane did not write main\'s skips.md: {r.returncode} {(r.stdout + r.stderr).strip()}']
    line = next(x for x in sk.read_text(encoding='utf-8').splitlines() if x.startswith('- lane: '))
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo')
    if rc:
        return [f'open skips: want exit 0, got {rc}: {o}']
    fails = []
    lane_sk = t.tree('T-0001-one') / '.sdlc' / '0001-one' / 'skips.md'
    if any(x.endswith('skips.md') for x in t.g('status', '--porcelain', '--untracked-files=all').splitlines()):
        fails.append(f'open skips: main still lists a skips.md: {t.g("status", "--porcelain", "--untracked-files=all")!r}')
    if sk.exists() or not lane_sk.is_file() or line not in lane_sk.read_text(encoding='utf-8').splitlines():
        fails.append(f'open skips: the lane\'s skips.md lacks the `- lane:` line: {o}')
    merged = merge_skips('# Skips\n\n## Lane\n- lane: solo; point: a\n\n## Skipped\n- skip: x\n',
                         '# Skips\n\n## Lane\n- lane: solo; point: a\n- lane: full; point: b\n\n## Skipped\n- skip: y\n- skip: x\n')
    if merged != '# Skips\n\n## Lane\n- lane: solo; point: a\n- lane: full; point: b\n\n## Skipped\n- skip: x\n- skip: y\n':
        fails.append(f'open skips: merge_skips repeated or misplaced a line: {merged!r}')
    return fails


# ---- worktree lifecycle cases (T-1254) --------------------------------------------------------------------

def as_agent(host='', session='s1'):
    """The environment of a Codex or Claude Code session, or of neither, whatever host runs the selftest."""
    env = {k: '' for k in ('SDLC_HOST', 'SDLC_BACKEND', 'CODEX_THREAD_ID', 'CODEX_SANDBOX', 'CODEX_HOME', 'CLAUDECODE',
                           'CLAUDE_CODE_ENTRYPOINT', 'CLAUDE_PID', 'CLAUDE_CODE_SESSION_ID')}
    env.update({'codex': {'CODEX_THREAD_ID': session}, 'claude': {'CLAUDECODE': '1', 'CLAUDE_CODE_SESSION_ID': session}}.get(host, {}))
    return env


def everything(t):
    """Worktrees, refs and every file with its bytes outside .git: equal before and after means nothing changed."""
    files = []
    for root, dirs, names in os.walk(str(t.dir)):
        dirs[:] = sorted(x for x in dirs if x not in ('.git', 'origin.git'))
        files += [(root, tuple(dirs))] + [(os.path.join(root, n), Path(root, n).read_bytes() if Path(root, n).is_file() else '')
                                          for n in sorted(names)]
    return t.g('worktree', 'list', '--porcelain'), t.g('for-each-ref'), files


def probe_of(t, *a, cwd=None, env=None):
    rc, o = t.lanes('probe', *a, cwd=cwd, env=env)
    return rc, dict(x.split(': ', 1) for x in o.splitlines() if ': ' in x)


def fixed(t, fails, label, *a, want=1, tell='', cwd=None, env=None):
    """Run a lanes.py command that must change nothing, exit want and say tell."""
    was = everything(t)
    rc, o = t.lanes(*a, cwd=cwd, env=env)
    if rc != want or tell not in o:
        fails.append(f'{label}: want exit {want} and {tell!r}, got {rc}: {o}')
    if everything(t) != was:
        fails.append(f'{label}: something changed: {o}')
    return o


def case_onboard_codex(script, base):
    """The Codex Local/CLI answers: a new task opens, the same task in a fresh session reuses it, an app-owned detached
    checkout is stayed in, and a blocked configured root is reported with no fallback."""
    t = Fixture(base, script, 'codex')
    t.commit('guidance', {'AGENTS.md': '# Guidance\n', 'CLAUDE.md': '@AGENTS.md\n'})
    me, fails, wt = as_agent('codex'), [], t.tree('fix-picker')
    main = t.g('rev-parse', 'main')
    was = everything(t)
    rc, got = probe_of(t, 'fix-picker', env=me)
    want = dict(instructions='AGENTS.md, CLAUDE.md', action='open', owner='codex:s1', path=str(wt), branch='codex/fix-picker', base=f'main {main[:12]}', into='main')
    if rc or {k: got.get(k) for k in want} != want or 'open fix-picker --kind standalone --agent codex' not in got.get('command', ''):
        fails.append(f'codex new: want {want}, got {rc}: {got}')
    if everything(t) != was:
        fails.append('codex new: the probe changed something')
    r = subprocess.run(shlex.split(got.get('command', 'false'))[:1] + [str(script)] + shlex.split(got.get('command', ''))[2:], cwd=str(t.top),
                       capture_output=True, text=True, env=dict(os.environ, **me))
    if r.returncode or not wt.is_dir() or t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=wt) != 'codex/fix-picker':
        fails.append(f'codex new: the probed command did not open the lane: {r.stdout}{r.stderr}')
    fresh = as_agent('codex', 's2')
    was = everything(t)
    rc, got = probe_of(t, 'fix-picker', env=fresh)
    if rc or (got.get('action'), got.get('path'), got.get('branch'), got.get('command')) != ('reuse', str(wt), 'codex/fix-picker', f'cd {wt}') \
            or everything(t) != was:
        fails.append(f'codex reuse: got {rc}: {got}')
    fixed(t, fails, 'codex reuse', 'open', 'fix-picker', '--agent', 'codex', want=0, tell='no lane opened', env=fresh)
    home = Path(os.path.realpath(str(t.dir))) / 'chome'
    for label, tree, env in (('app-owned', home / 'worktrees' / 'ab12' / 'repo', dict(fresh, CODEX_HOME=str(home))),
                             ('app-owned elsewhere', t.top.parent / 'app-root' / 'cd34', fresh)):
        t.g('worktree', 'add', '-q', '--detach', str(tree))
        rc, got = probe_of(t, 'new-task', cwd=tree, env=env)
        if rc or (got.get('action'), got.get('owner'), got.get('path'), got.get('branch')) != ('stay', 'Codex', str(tree), '(detached)'):
            fails.append(f'codex {label}: want stay, got {rc}: {got}')
        fixed(t, fails, f'codex {label}', 'open', 'new-task', '--agent', 'codex', tell=f'stay in {tree}', cwd=tree, env=env)
    t.write({'.sdlc/config': 'worktree_root: ../blocked/trees\n', '../blocked': 'a file\n'})
    rc, got = probe_of(t, 'other', env=me)
    if rc != 1 or got.get('action') != 'blocked':
        fails.append(f'codex blocked root: got {rc}: {got}')
    fixed(t, fails, 'codex blocked root', 'open', 'other', '--agent', 'codex', tell='is not a directory', env=me)
    return fails


def case_onboard_claude(script, base):
    """The Claude Code answers: standalone, a registered ticket, a ticket naming its branch, a host-owned checkout, and
    a Codex-owned fix-picker the Claude attempt must leave alone."""
    t = Fixture(base, script, 'claude')
    me, fails = as_agent('claude'), []
    rc, o = t.lanes('open', 'fix-picker', '--agent', 'codex', env=as_agent('codex'))
    wt = t.tree('fix-picker')
    for name in ('fix-picker', 'codex/fix-picker', 'claude/fix-picker'):
        fixed(t, fails, f'claude against codex {name}', 'open', name, '--agent', 'claude', env=me)
    if (read_json(wt / RECORD) or {}).get('agent') != 'codex' or t.ok('rev-parse', '--verify', '-q', 'refs/heads/claude/fix-picker'):
        fails.append('claude against codex: the ownership or refs moved')
    t.lanes('close', 'fix-picker', env=as_agent('codex'))
    rc, o = t.lanes('open', 'fix-picker', '--agent', 'claude', env=me)
    rec = read_json(wt / RECORD) or {}
    want = dict(owner='claude', agent='claude', kind='standalone', tickets=[], path=str(wt), branch='claude/fix-picker',
                base_sha=t.g('rev-parse', 'main'), into='main')
    if rc or {k: rec.get(k) for k in want} != want:
        fails.append(f'claude standalone: want {want}, got {rc} {rec}: {o}')
    fixed(t, fails, 'claude no double prefix', 'open', 'claude/fix-picker', '--agent', 'claude', want=0, tell=f'reused fix-picker at {wt}', env=me)
    t.ticket(1234, 'Fix picker', claimed=True)
    rc, o = t.lanes('open', 'T-1234-fix-picker', '--ticket', 'T-1234', '--kind', 'solo', env=me)
    tk = t.tree('T-1234-fix-picker')
    if rc or t.g('rev-parse', '--abbrev-ref', 'HEAD', cwd=tk if tk.is_dir() else t.top) != 'lane/T-1234-fix-picker':
        fails.append(f'claude ticket: double id: want {tk} on lane/T-1234-fix-picker, got {rc}: {o}')
    for name in ('fix-picker', 'another-name'):
        fixed(t, fails, 'claude registered task', 'open', name, '--ticket', 'T-1234', '--kind', 'solo', want=0, tell='reused T-1234-fix-picker', env=me)
    fixed(t, fails, 'claude registered task, claimed', 'open', 'x', '--ticket', 'T-1234', '--claim', want=0, tell='reused T-1234-fix-picker', env=me)
    fixed(t, fails, 'codex on a claude ticket', 'open', 'x', '--ticket', 'T-1234', tell='another owner holds', env=as_agent('codex'))
    t.ticket(77, 'Own branch', claimed=True)
    h = t.top / '.sdlc' / '0077-t' / 'handoff.md'
    h.write_text(h.read_text().replace('---\n\nbody', 'branch: claude/T-77-own\n---\n\nbody'))
    rc, o = t.lanes('open', 'own', '--ticket', 'T-77', '--kind', 'solo', env=me)
    if rc or '(branch claude/T-77-own,' not in o or t.ok('rev-parse', '--verify', '-q', 'refs/heads/lane/T-77-own'):
        fails.append(f'claude explicit branch: want the ticket branch as written, got {rc}: {o}')
    host = t.top / '.claude' / 'worktrees' / 'picker'
    t.g('worktree', 'add', '-q', '-b', 'worktree-picker', str(host))
    t.work(host)
    t.merge('worktree-picker')
    fixed(t, fails, 'claude host checkout', 'open', 'more', '--agent', 'claude', tell=f'stay in {host}: Claude Code made this checkout', cwd=host, env=me)
    o = fixed(t, fails, 'claude host sweep', 'sweep', '--apply', want=0, env=me)
    if f'kept {host}: host-owned (Claude Code)' not in o:
        fails.append(f'claude host sweep: the host tree has no keep reason: {o}')
    return fails


def case_open_refusals(script, base):
    """Names, refs, paths and roots open must refuse, each with nothing changed and the existing branch where it was."""
    t = Fixture(base, script, 'refuse')
    me, fails, wt = as_agent('claude'), [], t.tree('x').parent
    (wt / 'taken').mkdir(parents=True)
    (wt / 'taken' / 'mine.txt').write_text('mine\n')
    (t.dir / 'outside').mkdir()
    os.symlink(str(t.dir / 'outside' / 'gone'), str(wt / 'dangling'))
    os.symlink(str(t.dir / 'outside'), str(wt / 'escape'))
    t.g('branch', 'claude/old')
    t.commit('main moves on')
    t.g('worktree', 'add', '-q', '-b', 'by-hand', str(wt / 'hand'))
    for label, args, tell in (
            ('traversal', ('../x',), 'not a valid lane name'), ('inner traversal', ('a/../../x',), 'not a valid lane name'),
            ('absolute', ('/x',), 'not a valid lane name'), ('ticket traversal', ('x', '--ticket', '../../x'), 'not a valid ticket id'),
            ('invalid ref', ('x', '--branch', 'bad..ref'), 'not a valid branch name'), ('reserved', ('tmp',), 'reserved folder'),
            ('occupied', ('taken',), 'exists'), ('dangling symlink', ('dangling',), 'leaves the worktree root'),
            ('symlink escape', ('escape',), 'leaves the worktree root'), ('existing branch', ('old',), 'branch claude/old exists'),
            ('unmanaged tree', ('hand',), 'no lane record')):
        fixed(t, fails, label, 'open', *args, '--agent', 'claude', tell=tell, env=me)
    t.write({'.sdlc/config': 'standalone_prefix: feature/\n'})
    rc, o = t.lanes('open', 'policy', '--agent', 'claude', env=me)
    if rc or '(branch feature/policy,' not in o:
        fails.append(f'branch policy: want feature/policy, got {rc}: {o}')
    t2 = Fixture(base, script, 'rootlink')
    (t2.dir / 'far').mkdir()
    os.symlink(str(t2.dir / 'far'), str(t2.tree('x').parent))
    fixed(t2, fails, 'symlinked default root', 'open', 'x', '--agent', 'claude', tell='is a symlink to', env=me)
    return fails


def both(t, fails, label, *a, want=1, tell='', env=None):
    """T-1282: probe and open give one answer to one request (refused, or the lane to reuse) and change nothing."""
    fixed(t, fails, label + ' probe', 'probe', *a, want=want, tell=tell if want else 'action: reuse', env=env)
    fixed(t, fails, label + ' open', 'open', *a, want=want, tell=tell or 'no lane opened', env=env)


def case_open_identity(script, base, only=None):
    """T-1282: a lane that shares only its branch, its path or its names with the request is refused by probe and open, with
    the fields that differ; the request that made it, repeated by a fresh session, reuses it. only (a mutant's) is the one label to run."""
    t = Fixture(base, script, 'identity')
    me, fresh, fails = as_agent('codex'), as_agent('codex', 's2'), []
    cx = ('--agent', 'codex')
    t.g('branch', 'dev')
    made = {'original': ('original', *cx, '--branch', 'codex/second'), 'third': ('third', *cx, '--path', '../repo.wt/fourth'),
            'aim': ('aim', *cx, '--into', 'dev')}
    for name, args in made.items():
        rc, o = t.lanes('open', *args, env=me)
        if rc:
            fails.append(f'identity {name}: the open failed: {o}')
    at = str(t.tree('original'))
    for label, args, tell in (
            ('branch only', ('second', *cx), f'task original, asked second; path {at}, asked {t.tree("second")}. Nothing changed'),
            ('path only', ('fourth', *cx), 'task third, asked fourth; branch codex/third, asked codex/fourth. Nothing'),
            ('task', ('second', *cx, '--path', at, '--branch', 'codex/second'), 'into main: task original, asked second. Nothing'),
            ('kind', ('original', *cx, '--kind', 'live', '--branch', 'codex/second'), 'into main: kind standalone, asked live. Nothing'),
            ('path', (*made['original'], '--path', '../repo.wt/else'), f'into main: path {at}, asked {t.tree("else")}. Nothing'),
            ('branch', ('original', *cx), 'into main: branch codex/second, asked codex/original. Nothing'),
            ('target', (*made['original'], '--into', 'dev'), 'into main: target main, asked dev. Nothing'),
            ('default target', ('aim', *cx), 'into dev: target dev, asked main. Nothing'),
            ('owner', ('original', '--agent', 'claude', '--branch', 'codex/second'), 'another owner holds')):
        if only in (None, label):
            both(t, fails, f'identity {label}', *args, tell=tell, env=me)
    for name, args in (*made.items(), ('full ref', ('aim', *cx, '--into', 'refs/heads/dev'))):
        if only in (None, f'repeat {name}'):
            both(t, fails, f'identity repeat {name}', *args, want=0, env=fresh)
    if only:
        return fails
    rec = t.tree('original') / RECORD  # as open wrote it before T-1282
    rec.write_text(json.dumps({k: v for k, v in read_json(rec).items() if k != 'task'}))
    both(t, fails, 'identity old record', 'other', *cx, '--path', at, '--branch', 'codex/second', tell='task original, asked other', env=me)
    both(t, fails, 'identity old record repeat', *made['original'], want=0, env=fresh)
    return fails


def case_open_identity_kept(script, base):
    """T-1282, the lanes an exact match must still find: a ticket's under any name, its branch: line, a configured root and
    a lane under the root used before, for each agent; and the ticket requests that name another path, branch or target."""
    t = Fixture(base, script, 'kept')
    fails, cl = [], as_agent('claude', 's2')
    t.g('branch', 'dev')
    t.ticket(1, 'One', claimed=True)
    t.ticket(2, 'Two', claimed=True)
    tk = ('one', '--ticket', 'T-1', '--kind', 'solo')
    rc, o = t.lanes('open', *tk, '--into', 'dev', env=as_agent('claude'))
    if rc:
        fails.append(f'kept ticket: the open failed: {o}')
    for args in (tk, ('other-name', '--ticket', 'T-1'), (*tk, '--into', 'dev', '--branch', 'lane/T-1-one', '--path', str(t.tree('T-1-one')))):
        both(t, fails, f'kept ticket {args}', *args, want=0, env=cl)
    for label, args, tell in (('path', (*tk, '--path', '../repo.wt/else'), 'path '), ('branch', (*tk, '--branch', 'lane/T-1-else'), 'branch lane/T-1-one'),
                              ('target', (*tk, '--into', 'main'), 'target dev, asked main'),
                              ('second ticket', ('two', '--ticket', 'T-2', '--branch', 'lane/T-1-one'), 'ticket T-1, asked T-2')):
        both(t, fails, f'kept ticket {label}', *args, tell=tell, env=cl)
    h = t.top / '.sdlc' / '0001-t' / 'handoff.md'
    was = h.read_text()
    h.write_text(was.replace('created: ', 'branch: lane/T-1-moved\ncreated: '))
    both(t, fails, 'kept ticket branch line', *tk, tell='branch lane/T-1-one, asked lane/T-1-moved', env=cl)
    h.write_text(was)
    conf = t.top / '.sdlc' / 'config'
    for root, line in (('repo.worktrees', 'worktree_root'), ('special', 'lanes_root')):
        conf.write_text(f'{line}: ../{root}\n')
        for agent in AGENTS:
            args = (f'{agent}-{line[:5]}', '--agent', agent)
            rc, o = t.lanes('open', *args, env=as_agent(agent))
            if rc or f' at {t.top.parent / root / args[0]} ' not in o:
                fails.append(f'kept {root} {agent}: want the lane in the configured root, got {rc}: {o}')
            both(t, fails, f'kept {root} {agent}', *args, want=0, env=as_agent(agent, 's2'))
    conf.unlink()
    for agent in AGENTS:  # LEGACY: the first root is <name>.worktrees, which no config names now
        both(t, fails, f'kept legacy {agent}', f'{agent}-workt', '--agent', agent, want=0, env=as_agent(agent, 's2'))
    return fails


def case_open_target(script, base):
    """T-1282: probe and open refuse an invalid target, given or configured, before a folder, ref, record or claim is
    made; a branch, its full name, a remote branch and a branch not made yet (fanout.py prep's integration branch) open."""
    t = Fixture(base, script, 'target')
    fails, me = [], as_agent('codex')
    cx = ('--agent', 'codex')
    t.ticket(1, 'One')
    for into in ('bad..ref', '-x', 'main^{tree}'):
        both(t, fails, f'target {into}', 'badtarget', *cx, f'--into={into}', tell=f'not a valid target: {into}', env=me)
    fixed(t, fails, 'target claim', 'open', 'one', '--ticket', 'T-1', '--kind', 'solo', '--claim', '--into', 'bad..ref', tell='not a valid target: bad..ref', env=me)
    fixed(t, fails, 'target integration', 'open', 'wave/1', '--kind', 'integration', '--into', 'bad..ref', tell='not a valid target: bad..ref', env=me)
    conf = t.top / '.sdlc' / 'config'
    conf.write_text('lane_into: bad..ref\n')
    both(t, fails, 'target configured', 'badtarget', *cx, tell='not a valid target: bad..ref', env=me)
    conf.unlink()
    t.g('branch', 'dev')
    for name, into in (('short', 'dev'), ('full', 'refs/heads/dev'), ('remote', 'origin/main'), ('later', 'fanout/new')):
        rc, got = probe_of(t, name, *cx, '--into', into, env=me)
        rc2, o = t.lanes('open', name, *cx, '--into', into, env=me)
        if rc or rc2 or got.get('action') != 'open' or (read_json(t.tree(name) / RECORD) or {}).get('into') != into:
            fails.append(f'target valid {into}: want a lane into it, got {rc} {got}, {rc2}: {o}')
    return fails


def case_open_redirect(script, base):
    """T-1279: an explicit path whose parent folder is a symlink to a sibling, one swapped in after the probe, a file in the
    way, and a redirected root: probe and open refuse, the sibling stays empty and no ref, record or claim is made."""
    t = Fixture(base, script, 'redirect')
    me, fails, wt, sib = as_agent('claude'), [], t.tree('x').parent, t.dir / 'sibling'
    sib.mkdir()
    (wt / 'inner').mkdir(parents=True)
    (wt / 'file').write_text('mine\n')
    os.symlink(str(sib), str(wt / 'redirect'))
    t.ticket(8, 'Eight')
    swapped = ('swapped', '--agent', 'claude', '--path', '../repo.wt/inner/swapped')
    rc, got = probe_of(t, *swapped, env=me)
    if rc or got.get('action') != 'open' or got.get('path') != str(wt / 'inner' / 'swapped'):
        fails.append(f'redirect: the probe of a plain parent: want open, got {rc}: {got}')
    (wt / 'inner').rmdir()
    os.symlink(str(sib), str(wt / 'inner'))
    for label, args, tell in (('redirect parent', ('alternate', '--agent', 'claude', '--path', '../repo.wt/redirect/alternate'), 'redirect is a symlink to'),
                              ('redirect above', ('deep', '--agent', 'claude', '--path', '../repo.wt/redirect/new/deep'), 'redirect is a symlink to'),
                              ('redirect swapped', swapped, 'inner is a symlink to'),
                              ('redirect ticket', ('eight', '--ticket', 'T-8', '--kind', 'solo', '--path', '../repo.wt/redirect/eight'), 'redirect is a symlink to'),
                              ('redirect file', ('x', '--agent', 'claude', '--path', '../repo.wt/file/x'), 'file is not a directory')):
        fixed(t, fails, label + ' probe', 'probe', *args, tell='action: blocked', env=me)
        fixed(t, fails, label + ' open', 'open', *args, *(('--claim',) if '--ticket' in args else ()), tell=tell, env=me)
    t.write({'.sdlc/config': 'lanes_root: ../special\n'})
    os.symlink(str(sib), str(t.dir / 'special'))
    for args in ((), ('--path', '../plain/other')):
        fixed(t, fails, f'redirect root {args}', 'open', 'other', '--agent', 'claude', *args, tell='special is a symlink to', env=me)
    if list(sib.iterdir()):
        fails.append(f'redirect: the sibling holds {list(sib.iterdir())}')
    return fails


def case_moved_by(script, base):
    """T-1279: which trees under a legacy root moved_by takes for SDLC's own, and which destinations move_blocked refuses."""
    t = Fixture(base, script, 'movedby')
    m, fails, old, head = load_script(script), [], t.top.parent / 'repo.worktrees', t.g('rev-parse', 'HEAD')
    dead = subprocess.Popen([sys.executable, '-c', 'pass'])
    dead.wait()
    marker = dict(pid=dead.pid, started=1, role='builder-L1', running=str(t.top / '.sdlc' / 'x.running'))
    trees = {  # tree under the legacy root: (its record: .lane.json, or a tmp folder's .owner.json, what moved_by says)
        'whole': (dict(path=str(old / 'whole'), base_sha=head), 'lane'), 'before-t1254': ({}, 'lane'), 'manual': (None, 'not managed by SDLC (no .lane.json)'),
        'empty': ('{}', 'is not a lane record'), 'text': ('not json', 'is not a lane record'), 'kindless': (dict(kind='mine'), 'is not a lane record'),
        'linked': (dict(), 'is not a lane record'), 'renamed': (dict(lane='other'), 'names lane other'),
        'branched': (dict(branch='lane/other'), 'names branch lane/other'), 'copied': (dict(path=str(old / 'whole')), 'names path'),
        'foreign': (dict(base_sha='1' * 40), 'names base'), 'replaced': (dict(), 'not a registered checkout'),
        f'tmp/builder-{dead.pid}/w': (marker, 'runner'), 'tmp/T-1-builder/w': (marker, 'runner'),
        'tmp/notes-2147483646/w': (None, 'no tmp/notes-2147483646/.owner.json'), 'tmp/notes-2147483645/w': ('{}', 'is not an owner record'),
        'tmp/builder-2147483644/w': (marker, 'names pid'), 'tmp/T-2-builder/w': (dict(marker, running='/nowhere/x.running'), 'names a run outside'),
        'tmp/T-3-builder/w': (dict(marker, pid=os.getpid()), 'live owner')}
    for rel, (rec, _) in trees.items():
        leaf = rel.replace('/', '-')
        t.g('worktree', 'add', '-q', '-b', 'lane/' + leaf, str(old / rel))
        if rec is not None:
            whole = json.dumps(dict(dict(lane=leaf, kind='fanout', branch='lane/' + leaf), **rec)) if isinstance(rec, dict) and rel[:4] != 'tmp/' else \
                rec if isinstance(rec, str) else json.dumps(rec)
            (old / rel / RECORD if rel[:4] != 'tmp/' else (old / rel).parent / wtroot.MARKER).write_text(whole)
    os.rename(str(old / 'linked' / RECORD), str(t.dir / 'record'))
    os.symlink(str(t.dir / 'record'), str(old / 'linked' / RECORD))
    rec = (old / 'replaced' / RECORD).read_text()
    shutil.rmtree(old / 'replaced')
    t.sh(['git', 'clone', '-q', str(t.top), str(old / 'replaced')], t.dir)
    t.g('checkout', '-q', '-b', 'lane/replaced', cwd=old / 'replaced')
    (old / 'replaced' / RECORD).write_text(rec)
    ctx = m.Ctx(t.top)
    for rel, (_, want) in trees.items():
        try:
            kind, why = m.moved_by(ctx, str(old / rel))
        except Exception as e:  # a mutant may trip over the record the rule keeps out
            kind, why = None, repr(e)
        if (want not in (why or '')) if ' ' in want else (kind, why) != (want, None):
            fails.append(f'moved by {rel}: want {want!r}, got {kind} {why}')
    home = t.tree('x').parent
    home.mkdir()
    os.symlink(str(t.dir), str(home / 'link'))
    t.g('worktree', 'add', '-q', '--detach', str(home / 'gone'))
    shutil.rmtree(home / 'gone')
    t.g('worktree', 'add', '-q', '--detach', str(home / 'other'))
    ctx = m.Ctx(t.top)
    for rel, want in (('new/x', None), ('link/x', 'is a symlink to'), ('gone', 'registered for a missing worktree'), ('other', 'exists'),
                      ('other/x', 'lies in the checkout')):
        why = m.move_blocked(ctx, home / rel, home)
        if (want not in (why or '')) if want else why:
            fails.append(f'moved to {rel}: want {want!r}, got {why}')
    return fails


def case_upgrade_legacy(script, base):
    """A lane and a path claim made under <name>.worktrees/ before the default moved: still registered, claimed,
    reused and closed there, and nothing moves."""
    t = Fixture(base, script, 'upgrade')
    me, fails = as_agent('claude'), []
    t.ticket(1, 'Old', claimed=True)
    t.ticket(2, 'New', claimed=True)
    t.write({'.sdlc/config': 'worktree_root: ../repo.worktrees\n'})
    old = t.open('old', 'T-1')
    t.lanes('claim', old[0], 'src/**', env=me)
    (t.top / '.sdlc' / 'config').unlink()
    new = t.open('new', 'T-2')
    if new[1].parent != t.tree('x').parent or old[1].parent.name != 'repo.worktrees' or not old[1].is_dir():
        fails.append(f'upgrade: want the new lane under repo.wt and the old one unmoved, got {new[1]} and {old[1]}')
    fixed(t, fails, 'upgrade claim', 'claim', new[0], 'src/a.py', tell=f'claimed own by {old[0]}', env=me)
    fixed(t, fails, 'upgrade check', 'check', want=0, tell='check: ok', env=me)
    fixed(t, fails, 'upgrade reuse', 'open', 'old', '--ticket', 'T-1', want=0, tell=f'reused {old[0]} at {old[1]}', env=me)
    t.work(old[1])
    t.merge(old[2])
    rc, o = t.lanes('close', old[0], env=me)
    if rc or old[1].exists() or f'released {old[0]} src/**' not in o:
        fails.append(f'upgrade close: {rc}: {o}')
    return fails


def pull(t, base, branch, state, tip, into='main', merged=True, repo='acme/widget', raw=None):
    """Canned GitHub answer for one branch and state; the fixture gets a GitHub remote that nothing contacts (T-1281)."""
    d = Path(base) / f'pulls-{t.dir.name}'
    d.mkdir(exist_ok=True)
    if 'hub' not in t.g('remote').split():
        t.g('remote', 'add', 'hub', 'https://github.com/acme/widget.git')
    (d / f'{branch.replace("/", "_")}.{state}').write_text(raw if raw is not None else json.dumps([dict(
        state=state, head=dict(sha=tip, ref=branch), base=dict(ref=into, repo=dict(full_name=repo)),
        merged_at='2026-12-01T00:00:00Z' if merged else None)]))
    return {'LANES_STUB_GH': str(d)}


def retire_fixture(script, base, label, names, **status):
    """One landed lane per name, each on its own ticket, done unless status says otherwise."""
    t = Fixture(base, script, label)
    t.commit('ignore', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/\nnode_modules/\n*.env\n'})
    t.g('push', '-q', 'origin', 'main')
    ls = {}
    for i, n in enumerate(names, 1):
        t.ticket(i, n, claimed=True)
        ls[n] = t.open(n, f'T-{i}')
        t.work(ls[n][1], {f'{n}.txt': f'{n}\n'})
    for i, n in enumerate(names, 1):
        t.ticket(i, n, claimed=True, status=status.get(n.replace('-', '_'), 'done'))
    return t, ls


def case_retire_evidence(script, base):
    """What proves a tip landed: ancestry, or a merged pull request with this head and target. A commit after the merge,
    equal files alone (T-1281), another target or another tip keeps the tree. An open pull request and an open ticket keep it too."""
    names = ('anc', 'squash', 'rebased', 'later', 'later-empty', 'other-base', 'openpr', 'claimed')
    t, ls = retire_fixture(script, base, 'evidence', names, claimed='claimed')
    fails, env = [], as_agent()
    for n in ('anc', 'openpr', 'claimed'):
        t.merge(ls[n][2])
    for n in ('squash', 'later', 'later-empty'):
        t.merge(ls[n][2], squash=True)
    tip = {n: t.g('rev-parse', f'refs/heads/{ls[n][2]}') for n in names}
    for n in ('rebased', 'later', 'later-empty', 'other-base'):
        env.update(pull(t, base, ls[n][2], 'closed', tip[n], 'release/1' if n == 'other-base' else 'main'))
    env.update(pull(t, base, ls['openpr'][2], 'open', tip['openpr'], merged=False))
    t.work(ls['later'][1], {'later.txt': 'more\n'})
    t.work(ls['later-empty'][1], {'later-empty.txt': 'later-empty\n'})
    o = fixed(t, fails, 'evidence preview', 'sweep', want=0, tell='dry run', env=env)
    want = dict(anc='would close {} (ancestor)', squash='kept {}: no merged pull request from', rebased='would close {} (pr merged)',
                later='kept {}: not landed in main', openpr='kept {}: a pull request from', claimed='kept {}: active claim: ticket T-8 is claimed')
    want.update({'other-base': 'kept {}: not landed in main', 'later-empty': 'kept {}: stale merge evidence'})
    for n, line in want.items():
        if line.format(ls[n][0]) not in o:
            fails.append(f'evidence {n}: want {line.format(ls[n][0])!r}: {o}')
    row = f'  remove: path {ls["anc"][1]} | branch {ls["anc"][2]} | tip {tip["anc"][:12]} | target main | owner claude | reason '
    if row not in o or f'  keep: path {t.top} | branch main | ' not in o:
        fails.append(f'evidence preview: want path, branch, tip, target, owner and reason per tree, {row!r}: {o}')
    return fails


def case_retire_proof(script, base):
    """T-1281: sweep --apply --delete-branches takes a tree and its branch on ancestry or on a merged pull request of this
    repository, tip and target. Equal files alone never do: a lost file mode, a commit after the squash, a local squash,
    another repository, another target, an unanswered lookup. A named close keeps those too, and no remote ref changes."""
    goes_ = ('anc', 'pr-squash', 'pr-rebase')
    stays = ('mode', 'after-squash', 'local', 'other-repo', 'other-target', 'no-answer', 'stale-head')
    t, ls = retire_fixture(script, base, 'proof', goes_ + stays)
    fails, env = [], as_agent()
    t.g('add', '--chmod=+x', 'mode.txt', cwd=ls['mode'][1])
    t.commit('mode', cwd=ls['mode'][1])
    (ls['mode'][1] / 'mode.txt').chmod(0o755)  # clean on disk too
    t.commit('same bytes', {'mode.txt': 'mode\n'})
    modes = [t.g('ls-tree', r, 'mode.txt').split()[0] for r in (ls['mode'][2], 'main')]
    t.merge(ls['anc'][2])
    t.g('cherry-pick', ls['pr-rebase'][2])
    for n in ('pr-squash',) + stays[1:]:
        t.merge(ls[n][2], squash=True)
    t.commit('after squash', cwd=ls['after-squash'][1])
    tip = {n: t.g('rev-parse', f'refs/heads/{ls[n][2]}') for n in ls}
    for n, kw in {'pr-squash': {}, 'pr-rebase': {}, 'other-repo': dict(repo='acme/other'), 'other-target': dict(into='release/1'),
                  'no-answer': dict(raw='HTTP 502'), 'stale-head': {}}.items():
        env.update(pull(t, base, ls[n][2], 'closed', tip[n], **kw))
    t.commit('empty after the merge', cwd=ls['stale-head'][1])
    tip['stale-head'] = t.g('rev-parse', f'refs/heads/{ls["stale-head"][2]}')
    if modes != ['100755', '100644'] or any(t.ok('merge-base', '--is-ancestor', tip[n], 'main') for n in ls if n != 'anc'):
        return [f'proof fixture: want modes 100755 and 100644 and only anc in main, got {modes}']
    t.g('push', '-q', 'origin', *(ls[n][2] for n in ls))
    t.g('remote', 'add', 'fork', 'https://github.com/acme/other.git')  # main tracks hub, so a merge in fork proves nothing
    t.g('config', 'branch.main.remote', 'hub')
    remote = t.g('for-each-ref', 'refs/remotes'), t.g('ls-remote', 'origin')
    want = {'mode': 'no merged pull request from', 'after-squash': 'no merged pull request from', 'local': 'no merged pull request from',
            'other-repo': 'its merged pull request is in acme/other, not in this repository (acme/widget)',
            'other-target': 'its merged pull request went into release/1, not main', 'no-answer': 'GitHub did not say whether',
            'stale-head': f'stale merge evidence: no merged pull request into main has the tip {tip["stale-head"][:12]}'}
    o = t.lanes('list', '--stale', env=env)[1]
    bad = [n for n in ls if any('closable' in x for x in o.splitlines() if ls[n][0] in x) != (n in goes_)]
    if bad:
        fails.append(f'proof list: want only the proven lanes closable, wrong for {bad}: {o}')
    o = fixed(t, fails, 'proof preview', 'sweep', want=0, tell='dry run', env=env)
    rc, o2 = t.lanes('sweep', '--apply', '--delete-branches', env=env)
    for n in goes_:
        how = 'ancestor' if n == 'anc' else 'pr merged'
        if f'would close {ls[n][0]} ({how})' not in o or f'closed {ls[n][0]} ({how})' not in o2 or ls[n][1].exists() \
                or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls[n][2]}'):
            fails.append(f'proof {n}: want its tree and branch gone by {how}: {o2}')

    def kept(n, label, said):
        if not all(f'kept {ls[n][0]}: {want[n]}' in x for x in said) or not (ls[n][1] / RECORD).is_file() \
                or not t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls[n][2]}') or t.g('rev-parse', f'refs/heads/{ls[n][2]}') != tip[n]:
            fails.append(f'proof {label} {n}: want the tree, record and branch at {tip[n][:12]} kept with {want[n]!r}: {said[-1]}')
    for n in stays:
        kept(n, 'sweep', (o, o2))
    for n in stays:
        if ls[n][1].is_dir():
            rc3, o3 = t.lanes('close', ls[n][0], env=env)
            kept(n, 'close', (o3,))
            if rc3 != 1:
                fails.append(f'proof close {n}: want exit 1, got {rc3}: {o3}')
    t.g('config', '--unset', 'branch.main.remote')  # main tracks nothing and hub and fork differ
    want['other-repo'] = 'its merged pull request is in acme/other, not in this repository (no one repository is known'
    kept('other-repo', 'untracked close', (t.lanes('close', ls['other-repo'][0], env=env)[1],))
    if rc or (t.g('for-each-ref', 'refs/remotes'), t.g('ls-remote', 'origin')) != remote:
        fails.append(f'proof: want exit 0 and every remote ref unchanged, got {rc}: {o2}')
    return fails


def case_retire_target(script, base):
    """T-1281: evidence is resolved again before the tree goes and before the branch goes, in sweep and in close: a target
    rewound, or a lane committed to, since the evaluation keeps what is left, with no archive ref or carried record behind."""
    fails = []
    for how in ('sweep', 'close'):
        names = ('early', 'late', 'branch', 'moved-pr', 'commit-pr')
        t = Fixture(base, script, f'target{how}')
        ls = {}
        for i, n in enumerate(names, 1):
            t.ticket(i, n, claimed=True)
            t.g('branch', f'to-{n}', 'main')
            ls[n] = t.open(n, f'T-{i}', '--into', f'to-{n}')
            t.work(ls[n][1], {f'{n}.txt': f'{n}\n'})
            t.ticket(i, n, claimed=True, status='done')
        tree, tip = {n: ls[n][1] for n in names}, {n: t.g('rev-parse', f'refs/heads/{ls[n][2]}') for n in names}
        for n in names[:3]:
            t.g('update-ref', f'refs/heads/to-{n}', tip[n])  # landed by ancestry
        key = '.sdlc/runtime/tasks/0001-t'
        t.write({'.sdlc/0001-t/handoff.md': (t.top / '.sdlc/0001-t/handoff.md').read_text(), f'{key}/verifier-L2.md': 'lane\n'}, cwd=tree['early'])
        env = {}
        for n in names[3:]:
            env = pull(t, base, ls[n][2], 'closed', tip[n], f'to-{n}')
        mod = load_script(script)
        started = []
        real_copy, real_carry, real_git = mod.copy_sdlc, mod.carry_lane_records, mod.git
        old, new = t.g('rev-parse', 'main'), t.g('commit-tree', 'main^{tree}', '-p', 'main', '-m', 'other work')

        def copy(path, dest):
            for n, to in (('early', old), ('moved-pr', new)):
                if samepath(path, tree[n]):
                    t.g('update-ref', f'refs/heads/to-{n}', to)
            if samepath(path, tree['commit-pr']):
                t.commit('typed during the retirement', cwd=path)
            return real_copy(path, dest)

        def carry(ctx, d, *a):
            started.append(d['path'])
            if samepath(d['path'], tree['late']):
                t.g('update-ref', 'refs/heads/to-late', old)
            return real_carry(ctx, d, *a)

        def git_(cwd, *a, **kw):
            r = real_git(cwd, *a, **kw)
            if a[:2] == ('worktree', 'remove') and a[-1] == str(tree['branch']):
                t.g('update-ref', 'refs/heads/to-branch', old)
            return r
        mod.copy_sdlc, mod.carry_lane_records, mod.git = copy, carry, git_
        os.environ.update(env)
        try:
            res = mod.sweep(apply=True, cwd=str(t.top), branches=True)[0] if how == 'sweep' else \
                [mod.close_lane(ls[n][0], cwd=str(t.top)) for n in names]
        finally:
            for k in env:
                os.environ.pop(k, None)
        said = '\n'.join(x['message'] for x in res)
        want = {'early': 'to-early no longer holds', 'late': 'to-late no longer holds', 'moved-pr': 'to-moved-pr moved',
                'commit-pr': f'branch {ls["commit-pr"][2]} or its tree moved off the checked tip'}
        for n, why in want.items():
            if f'kept {ls[n][0]}: {why}' not in said or not (tree[n] / RECORD).is_file() \
                    or not t.ok('merge-base', '--is-ancestor', tip[n], f'refs/heads/{ls[n][2]}'):
                fails.append(f'target {how} {n}: want the tree and branch kept with {why!r}: {said}')
        if tree['branch'].exists() or not t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls["branch"][2]}') \
                or 'to-branch no longer holds' not in said:
            fails.append(f'target {how} branch: want the tree gone and the branch kept once its target moved: {said}')
        if (t.top / key / 'verifier-L2.md').exists() or any(samepath(x, tree['early']) for x in started):  # T-1283 undoes a carry; this one must not start
            fails.append(f'target {how}: a stopped retirement carried a record: {said}')
        if [r for r in t.archive_refs() if not r.endswith(ls['branch'][2])]:
            fails.append(f'target {how}: a stopped retirement left an archive ref: {t.archive_refs()}')
    return fails


def case_retire_apply(script, base):
    """--apply takes only the clean finished lanes; every protected tree, every branch and remote ref, and another
    missing tree's registration stay; a second apply changes nothing."""
    names = ('clean', 'staged', 'unstaged', 'untracked', 'ignored', 'cached', 'locked', 'shell', 'marker')
    t, ls = retire_fixture(script, base, 'apply', names)
    fails, env = [], as_agent()
    for n in names:
        t.merge(ls[n][2])
    t.write({'keep.txt': 'edited\n', 'new.txt': 'n\n'}, ls['staged'][1])
    t.g('add', 'keep.txt', 'new.txt', cwd=ls['staged'][1])
    t.write({'keep.txt': 'edited\n'}, ls['unstaged'][1])
    t.write({'notes.txt': 'mine\n'}, ls['untracked'][1])
    t.write({'my.env': 'SECRET=1\n'}, ls['ignored'][1])
    t.write({'.claude/settings.local.json': '{}\n'})
    t.write({'node_modules/a/index.js': 'x\n', '.claude/settings.local.json': '{}\n', '.sdlc/runtime/n.txt': 'n\n'}, ls['cached'][1])
    t.write({'.sdlc/runtime/tasks/x/solo.running': '1\n'}, ls['marker'][1])
    t.g('worktree', 'lock', '--reason', 'claude:s9 T-7', str(ls['locked'][1]))
    wt = t.tree('x').parent
    t.g('worktree', 'add', '-q', '-b', 'by-hand', str(wt / 'hand'))
    t.g('worktree', 'add', '-q', '--detach', str(wt / 'loose'))
    t.g('worktree', 'add', '-q', '--detach', str(t.dir / 'missing'))
    shutil.rmtree(t.dir / 'missing')
    t.g('clone', '-q', str(t.top), str(wt / 'clone'))
    home = Path(os.path.realpath(str(t.dir))) / 'chome'
    env['CODEX_HOME'] = str(home)
    t.g('worktree', 'add', '-q', '--detach', str(home / 'worktrees' / 'ab' / 'repo'))
    t.g('worktree', 'add', '-q', '-b', 'worktree-agent-q', str(t.top / '.claude' / 'worktrees' / 'agent-q'))
    heads = t.g('for-each-ref', 'refs/heads', 'refs/remotes')
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'], cwd=str(ls['shell'][1]))
    try:
        o = fixed(t, fails, 'apply preview', 'sweep', want=0, env=env)
        rc, o2 = t.lanes('sweep', '--apply', env=env)
        was = everything(t)
        rc3, o3 = t.lanes('sweep', '--apply', env=env)
        if everything(t) != was or rc3 or 'closed ' in o3:
            fails.append(f'apply twice: the second apply changed something: {rc3}: {o3}')
    finally:
        child.terminate()
        child.wait()
    gone = [n for n in names if not ls[n][1].exists()]
    if rc or gone != ['clean', 'cached']:
        fails.append(f'apply: want only clean and cached gone, got {gone}, rc {rc}: {o2}')
    want = dict(staged='uncommitted changes', unstaged='uncommitted changes', untracked='uncommitted changes', locked='locked: claude:s9 T-7',
                ignored='ignored file my.env is in no commit', shell=f'in use by pid {child.pid}', marker='running marker')
    for n, why in want.items():
        if not all(f'kept {ls[n][0]}: {why}' in x for x in (o, o2)):
            fails.append(f'apply {n}: want {why!r} in the preview and the apply: {o2}')
    for p, why in ((t.top, 'primary checkout'), (wt / 'hand', 'no lane record'), (wt / 'loose', 'no lane record'),
                   (home / 'worktrees' / 'ab' / 'repo', 'host-owned (Codex)'), (t.top / '.claude/worktrees/agent-q', 'host-owned (Claude Code)')):
        if f'kept {p}: {why}' not in o2 or not p.is_dir():
            fails.append(f'apply {p.name}: want it kept as {why}: {o2}')
    if str(wt / 'clone') in o2 or not (wt / 'clone' / 'README').is_file():
        fails.append('apply: the unrelated clone was listed or touched')
    if t.g('for-each-ref', 'refs/heads', 'refs/remotes') != heads or t.archive_refs():
        fails.append('apply: a branch or remote ref changed without --delete-branches')
    if str(t.dir / 'missing') not in t.g('worktree', 'list'):
        fails.append('apply: a global prune dropped the registration of another missing tree')
    return fails


def load_script(script):
    spec = importlib.util.spec_from_file_location('lanes_race', str(script))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def case_retire_race(script, base):
    """A lane dirtied after the preview, one dirtied inside the apply, and a removal git refuses: each keeps its tree and
    branch; the refused one goes on a later apply."""
    t, ls = retire_fixture(script, base, 'race', ('after', 'inside', 'refused'))
    fails, env = [], as_agent()
    for n in ls:
        t.merge(ls[n][2])
    o = fixed(t, fails, 'race preview', 'sweep', want=0, env=env)
    if o.count('would close ') != 3:
        fails.append(f'race preview: want three trees to go: {o}')
    t.write({'keep.txt': 'edited\n'}, ls['after'][1])
    mod, real = load_script(script), None
    real_copy, real_git = mod.copy_sdlc, mod.git

    def copy(path, dest):
        if samepath(path, ls['inside'][1]):
            t.write({'my.env': 'typed during the apply\n'}, ls['inside'][1])
        return real_copy(path, dest)

    def git_(cwd, *a, **kw):
        if a[:2] == ('worktree', 'remove') and a[-1] == str(ls['refused'][1]):
            t.write({'last.txt': 'typed after the last check\n'}, ls['refused'][1])
        return real_git(cwd, *a, **kw)
    mod.copy_sdlc, mod.git = copy, git_
    heads = t.g('for-each-ref')
    res, rc = mod.sweep(apply=True, cwd=str(t.top), branches=True)
    said = '\n'.join(x['message'] for x in res)
    if not (ls['after'][1] / 'keep.txt').is_file() or f'kept {ls["after"][0]}: uncommitted changes' not in said:
        fails.append(f'race after the preview: the dirty lane went: {said}')
    if not (ls['inside'][1] / 'my.env').is_file() or f'kept {ls["inside"][0]}: ignored file my.env' not in said:
        fails.append(f'race inside the apply: the dirtied lane went: {said}')
    if rc != 1 or not (ls['refused'][1] / 'last.txt').is_file() or f'cannot remove {ls["refused"][1]}' not in said:
        fails.append(f'race refused removal: want exit 1 and the tree kept, got {rc}: {said}')
    if t.g('for-each-ref') != heads:
        fails.append(f'race: a ref changed though no tree went: {said}')
    for f in (ls['inside'][1] / 'my.env', ls['refused'][1] / 'last.txt'):
        with contextlib.suppress(OSError):
            f.unlink()
    rc, o = t.lanes('sweep', '--apply', env=env)
    if rc or [n for n in ls if ls[n][1].exists()] != ['after']:
        fails.append(f'race retry: want the two cleaned lanes gone, got {rc}: {o}')
    return fails


def case_retire_branch(script, base):
    """--delete-branches deletes a removed tree's branch at its verified tip behind an archive ref; a protected branch,
    a lane's target and a moved branch stay, and so do the remote refs."""
    t, ls = retire_fixture(script, base, 'branch', ('gone', 'moved'))
    fails, env = [], as_agent()
    rel = t.open('release/1.0.0', None, '--kind', 'integration')
    t.work(rel[1])
    for b in (ls['gone'][2], ls['moved'][2], rel[2]):
        t.merge(b)
    t.g('push', '-q', 'origin', ls['gone'][2])
    remote, tip = t.g('for-each-ref', 'refs/remotes'), t.g('rev-parse', f'refs/heads/{ls["gone"][2]}')
    rc, o = t.lanes('sweep', '--delete-branches', env=env)
    if rc != 2 or not ls['gone'][1].is_dir():
        fails.append(f'branch opt-in: --delete-branches without --apply must be a usage error: {rc}: {o}')
    mod = load_script(script)
    real = mod.git

    def git_(cwd, *a, **kw):
        r = real(cwd, *a, **kw)
        if a[:2] == ('worktree', 'remove') and a[-1] == str(ls['moved'][1]):
            t.g('update-ref', f'refs/heads/{ls["moved"][2]}', 'main')
        return r
    mod.git = git_
    res, rc = mod.sweep(apply=True, cwd=str(t.top), branches=True)
    said = '\n'.join(x['message'] for x in res)
    if rc or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls["gone"][2]}') or \
            [t.g('rev-parse', f'{r}^{{commit}}') for r in t.archive_refs()] != [tip]:
        fails.append(f'branch: want {ls["gone"][2]} deleted and archived at its tip, refs {t.archive_refs()}, rc {rc}: {said}')
    if not t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls["moved"][2]}') or f'{ls["moved"][2]} moved off the verified tip' not in said:
        fails.append(f'branch moved: a branch off its verified tip was deleted: {said}')
    if rel[1].exists() or not t.ok('rev-parse', '--verify', '-q', 'refs/heads/release/1.0.0') or 'release/1.0.0 is protected' not in said:
        fails.append(f'branch protected: want the release tree gone and its branch kept: {said}')
    if t.g('for-each-ref', 'refs/remotes') != remote or not t.ok('ls-remote', '--exit-code', 'origin', f'refs/heads/{ls["gone"][2]}'):
        fails.append('branch: a remote ref changed')
    return fails


def case_live_checkout(script, base):
    """T-1278: the landed test reads the recorded branch, so sweep, close and finish read the checkout too. A detached
    tree (with a commit of its own or at the merged tip), a switched branch, a record naming another path and a path claim
    keep the tree, its refs, record and claim; the clean lane goes once and keeps its branch; a named close drops the claim."""
    names = ('unique', 'same', 'switched', 'elsewhere', 'claimed', 'clean')
    t, ls = retire_fixture(script, base, 'live', names)
    fails, env = [], as_agent()
    for n in names:
        t.merge(ls[n][2])
    tree = {n: ls[n][1] for n in names}
    for n in ('unique', 'same'):
        t.g('checkout', '-q', '--detach', cwd=tree[n])
    t.commit('only here', {'unique2.txt': 'u\n'}, cwd=tree['unique'])
    sha = t.g('rev-parse', 'HEAD', cwd=tree['unique'])
    t.g('switch', '-q', '-c', 'other', cwd=tree['switched'])
    rec = tree['elsewhere'] / RECORD
    rec.write_text(json.dumps(dict(read_json(rec), path=str(t.dir / 'other-tree'))))
    t.lanes('claim', ls['claimed'][0], 'README', env=env)
    want = dict(unique=f'its HEAD is detached at {sha[:12]}, not on branch {ls["unique"][2]}', same='its HEAD is detached at ',
                switched='its HEAD is on other at ', elsewhere=f'its lane record names another path, {t.dir / "other-tree"}',
                claimed='active path claim: README')
    refs = t.g('for-each-ref')
    o = fixed(t, fails, 'live preview', 'sweep', want=0, tell=f'would close {ls["clean"][0]} (ancestor)', env=env)
    rc, o2 = t.lanes('sweep', '--apply', env=env)
    for n, why in want.items():
        if not all(f'kept {ls[n][0]}: {why}' in x for x in (o, o2)) or not (tree[n] / RECORD).is_file():
            fails.append(f'live {n}: want its tree kept in the preview and the apply with {why!r}: {o2}')
    if rc or tree['clean'].exists() or f'closed {ls["clean"][0]} (ancestor)' not in o2 or t.g('for-each-ref') != refs \
            or str(tree['clean']) in t.g('worktree', 'list'):
        fails.append(f'live clean: want only its tree and registration gone and every ref kept, got {rc}: {o2}')
    fixed(t, fails, 'live again', 'sweep', '--apply', want=0, env=env)
    for n in ('unique', 'same', 'switched', 'elsewhere'):
        for args in (('--dry-run',), (), ('--discard', '--force')) if n == 'unique' else ((),):
            fixed(t, fails, f'live close {n} {args}', 'close', ls[n][0], *args, want=1, tell=f'kept {ls[n][0]}: {want[n]}', env=env)
    if fails:
        return fails
    goes(t, fails, 'live close claimed', 'close', ls['claimed'][0], tell=f'released {ls["claimed"][0]} README', env=env)
    if 'README' in t.lanes('owners', env=env)[1]:
        fails.append('live close claimed: the claim outlived the named close')
    return fails


def case_live_race(script, base):
    """T-1278: what changes after the inspection stops sweep --apply and close at the last check: a detach, a rewritten
    record, a claim (sweep) and an edit (close) during the copy leave no archive ref and no carried record, and a detach
    right before git removes the tree leaves the tree. Once the removal has begun, git itself refuses the detach."""
    fails = []
    for how in ('sweep', 'close'):
        names = ('copied', 'record', 'typed', 'last', 'removing')
        t, ls = retire_fixture(script, base, f'liverace{how}', names)
        for n in names:
            t.merge(ls[n][2])
        tree, key = {n: ls[n][1] for n in names}, '.sdlc/runtime/tasks/0001-t'
        t.write({'.sdlc/0001-t/handoff.md': (t.top / '.sdlc/0001-t/handoff.md').read_text(), f'{key}/verifier-L2.md': 'lane\n'}, cwd=tree['copied'])
        mod, tried, early = load_script(script), [], []
        real_copy, real_carry, real_git = mod.copy_sdlc, mod.carry_lane_records, mod.git

        def copy(path, dest):
            if samepath(path, tree['copied']):
                t.g('checkout', '-q', '--detach', cwd=path)
            elif samepath(path, tree['record']):
                Path(path, RECORD).write_text(json.dumps(dict(read_json(Path(path, RECORD)), owner='codex:s9')))
            elif samepath(path, tree['typed']) and how == 'sweep':
                mod.claim_paths(ls['typed'][0], ['README'], cwd=str(t.top))
            elif samepath(path, tree['typed']):
                t.write({'keep.txt': 'edited\n'}, path)
            return real_copy(path, dest)

        def carry(ctx, d, *a):
            early.extend(n for n in ('copied', 'record', 'typed') if samepath(d['path'], tree[n]))  # the undo would hide it (T-1283)
            if samepath(d['path'], tree['last']):
                t.g('checkout', '-q', '--detach', cwd=d['path'])
            return real_carry(ctx, d, *a)

        def git_(cwd, *a, **kw):
            if a[:2] == ('worktree', 'remove') and a[-1] == str(tree['removing']):
                tried.append(real_git(tree['removing'], 'checkout', '-q', '--detach').returncode)
            return real_git(cwd, *a, **kw)
        mod.copy_sdlc, mod.carry_lane_records, mod.git = copy, carry, git_
        refs = t.g('for-each-ref')
        res = mod.sweep(apply=True, cwd=str(t.top))[0] if how == 'sweep' else [mod.close_lane(ls[n][0], cwd=str(t.top)) for n in names[:4]]
        said = '\n'.join(x['message'] for x in res)
        want = dict(copied='its HEAD is detached at', record='its lane record changed', last='its HEAD is detached at',
                    typed='active path claim: README' if how == 'sweep' else f'uncommitted changes in {ls["typed"][0]}: keep.txt')
        for n, why in want.items():
            if f'kept {ls[n][0]}: {why}' not in said or not (tree[n] / RECORD).is_file():
                fails.append(f'live race {how} {n}: want the tree kept with {why!r}: {said}')
        if t.g('for-each-ref') != refs or (t.top / key / 'verifier-L2.md').exists() or early:
            fails.append(f'live race {how}: a stopped removal changed a ref or carried a record {early}: {said}')
        if how == 'close':
            said = mod.close_lane(ls['removing'][0], cwd=str(t.top))['message']
        if tried in ([], [0]) or tree['removing'].exists() or f'closed {ls["removing"][0]}' not in said:
            fails.append(f'live race {how} removing: want the detach refused and the lane closed, got {tried}: {said}')
        if list((t.top / '.git' / 'worktrees').glob('*/HEAD.lock')):
            fails.append(f'live race {how}: a HEAD.lock was left behind')
    return fails


def case_live_finish(script, base):
    """T-1278: finish, with a ticket or without, stops on a detached lane tree before its commit step, --force too."""
    t, leaf, tree, b = finish_fixture(script, base, 'live-finish')
    live = t.open('live', None, '--kind', 'integration')
    t.work(live[1], {'live.txt': 'live\n'})
    fails = []
    for label, name, where, args in (('no-ticket', live[0], live[1], ('--no-ticket',)), ('ticketed', leaf, tree, ())):
        t.g('checkout', '-q', '--detach', cwd=where)
        for force in ((), ('--force',)):
            o = fixed(t, fails, f'live finish {label} {force}', 'finish', name, *args, *force, want=1, tell='its HEAD is detached at', env=FIN_ENV)
            if 'nothing committed or merged' not in o:
                fails.append(f'live finish {label} {force}: want the stop before the commit step: {o}')
    return fails


def goes(t, fails, label, *a, tell, env):
    rc, o = t.lanes(*a, env=env)
    if rc or tell not in o:
        fails.append(f'{label}: want exit 0 and {tell!r}, got {rc}: {o}')


def case_close_check(script, base):
    """T-1262: close stops where sweep does, on an ignored file or a process in the tree, before an archive ref or a
    removal; --force alone passes it. What the lane's own tooling wrote, and the shell that typed the close, never stop it."""
    names = ('ignored', 'shell', 'clean', 'tools', 'edited')
    t, ls = retire_fixture(script, base, 'closecheck', names)
    fails, env = [], as_agent()
    for n in names:
        t.merge(ls[n][2])
    t.write({'my.env': 'SECRET=1\n'}, ls['ignored'][1])
    t.write({'.sdlc/config': 'lane_setup: echo 1 > made.env\n'})
    for n in ('tools', 'edited'):  # opened under the new config, so lane_setup: runs in them
        t.lanes('close', ls[n][0], env=env)
        ls[n] = t.open(n + '2', None, '--kind', 'integration')
        t.work(ls[n][1], {f'{n}2.txt': 'x\n'})
        t.merge(ls[n][2])
        if not (ls[n][1] / 'made.env').is_file():
            fails.append(f'close check fixture: lane_setup: wrote no made.env in {n}')
    t.write({'node_modules/a/index.js': 'x\n', '.sdlc/runtime/n.txt': 'n\n'}, ls['tools'][1])
    t.write({'made.env': 'typed by a person\n'}, ls['edited'][1])
    refs = t.archive_refs()
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'], cwd=str(ls['shell'][1]))
    try:
        for n, why in (('ignored', 'ignored file my.env is in no commit'), ('shell', f'in use by pid {child.pid}'),
                       ('edited', 'ignored file made.env is in no commit')):
            for args in (('--dry-run',), (), ('--discard',)):
                o = fixed(t, fails, f'close check {n} {args}', 'close', ls[n][0], *args, want=1, tell=why, env=env)
                if '--force' not in o or not ls[n][1].is_dir() or not t.ok('rev-parse', '--verify', '-q', f'refs/heads/{ls[n][2]}'):
                    fails.append(f'close check {n} {args}: want the tree, the branch and a --force hint: {o}')
        if t.archive_refs() != refs:
            fails.append(f'close check: a stopped close left an archive ref: {t.archive_refs()}')
        for n in ('ignored', 'shell'):
            goes(t, fails, f'close check {n} forced', 'close', ls[n][0], '--force', tell='closed ', env=env)
    finally:
        child.terminate()
        child.wait()
    goes(t, fails, 'close check tools', 'close', ls['tools'][0], tell='closed ', env=env)
    r = subprocess.run(['sh', '-c', f'{shlex.quote(sys.executable)} {shlex.quote(str(script))} close {shlex.quote(str(ls["clean"][1]))} ; exit $?'],
                       cwd=str(t.top), capture_output=True, text=True, env=dict(os.environ, **env))
    if r.returncode or ls['clean'][1].exists():
        fails.append(f'close check parent: the shell that names the lane stopped its close: {r.returncode}: {r.stdout}{r.stderr}')
    return fails


def case_close_carry(script, base):
    """T-1262: a close stopped by its last check, on a file written during the close, leaves no record in the primary
    checkout and no archive ref."""
    t, ls = retire_fixture(script, base, 'closecarry', ('a',))
    leaf, tree, b = ls['a']
    t.merge(b)
    key = '.sdlc/runtime/tasks/0001-t'
    t.write({'.sdlc/0001-t/handoff.md': (t.top / '.sdlc/0001-t/handoff.md').read_text(), f'{key}/verifier-L2.md': 'lane\n'}, cwd=tree)
    mod = load_script(script)
    real = mod.copy_sdlc

    def copy(path, dest):
        t.write({'my.env': 'typed during the close\n'}, tree)
        return real(path, dest)
    mod.copy_sdlc = copy
    r = mod.close_lane(leaf, cwd=str(t.top))
    fails = []
    if r['rc'] != 1 or not (tree / 'my.env').is_file():
        fails.append(f'close carry: want exit 1 and my.env kept: {r["rc"]}: {r["message"]}')
    if (t.top / key / 'verifier-L2.md').exists():
        fails.append('close carry: records reached the primary checkout before the last check')
    if t.archive_refs():
        fails.append(f'close carry: a stopped close left {t.archive_refs()}')
    return fails


def case_carry_undo(script, base):
    """T-1283: a lane kept after the carry, by a detach during it (sweep and close) or by a removal git refuses (sweep), leaves
    the primary checkout's records as they were; the same close then carries them once the lane is back on its branch."""
    fails = []
    for how, stop in (('close', 'detach'), ('sweep', 'detach'), ('sweep', 'refused')):
        what = f'carry undo {how} {stop}'
        t, ls = retire_fixture(script, base, f'carryundo{how}{stop}', ('a', 'b'))
        rt = t.top / '.sdlc/runtime'
        for i, n in enumerate(ls, 1):
            t.merge(ls[n][2])
            key = f'.sdlc/runtime/tasks/000{i}-t'
            t.write({f'.sdlc/000{i}-t/handoff.md': (t.top / f'.sdlc/000{i}-t/handoff.md').read_text(), f'{key}/verifier-L2.md': 'lane\n',
                     f'{key}/step-1/builder-L1.md': 'lane\n', f'{key}/runs.jsonl': '{"attempt_id":"lane"}\n'}, cwd=ls[n][1])
        old = rt / 'tasks/0001-t'  # ticket 1 has older records in the primary checkout, ticket 2 none
        t.write({'verifier-L2.md': 'main\n', 'runs.jsonl': '{"attempt_id":"main"}\n', 'note.md': 'main\n'}, cwd=old)
        os.utime(old / 'verifier-L2.md', (1, 1))

        def state():
            return {str(p.relative_to(t.top)): (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None for p in (t.top / '.sdlc').rglob('*')
                    if rt in (p, *p.parents)}
        was, copied = state(), []
        mod = load_script(script)
        real_carry, real_git = mod.carry_lane_records, mod.git

        def carry(ctx, d, *a):
            if stop == 'detach':
                t.g('checkout', '-q', '--detach', cwd=d['path'])
            got = real_carry(ctx, d, *a)
            copied.append(state() != was)
            return got

        def git_(cwd, *a, **kw):
            if stop == 'refused' and a[:2] == ('worktree', 'remove'):
                t.write({'late.txt': 'typed\n'}, a[-1])
            return real_git(cwd, *a, **kw)
        mod.carry_lane_records, mod.git = carry, git_
        res = mod.sweep(apply=True, cwd=str(t.top))[0] if how == 'sweep' else [mod.close_lane(ls[n][0], cwd=str(t.top)) for n in ls]
        said = '\n'.join(x['message'] for x in res)
        if copied != [True, True] or not all(ls[n][1].is_dir() for n in ls):
            fails.append(f'{what}: want both lanes stopped after their records were copied, got {copied}: {said}')
        if state() != was:
            fails.append(f'{what}: the primary records changed: {sorted(k for k in state() if state()[k] != was.get(k, 0))}')
        if t.archive_refs():
            fails.append(f'{what}: a stopped close left {t.archive_refs()}')
        for n in ls:
            t.g('checkout', '-q', ls[n][2], cwd=ls[n][1])
            (ls[n][1] / 'late.txt').unlink(missing_ok=True)
            rc, o = t.lanes('close', ls[n][0])
            if rc:
                fails.append(f'{what}: the later close failed: {o}')
        got = state()
        if [got.get(f'.sdlc/runtime/tasks/000{i}-t/verifier-L2.md', (b'',))[0] for i in (1, 2)] != [b'lane\n'] * 2 \
                or b'"main"' not in (old / 'runs.jsonl').read_bytes() or b'"lane"' not in (old / 'runs.jsonl').read_bytes():
            fails.append(f'{what}: the later close did not carry the records')
    src, dst, saved = base / 'undo-src', base / 'undo-dst', []
    t.write({n: 'lane\n' for n in ('plain', 'theirs', 'lost')}, src)
    mod.copy_newer(src, dst, saved)
    (dst / 'theirs').write_text('someone else\n')
    (src / 'lost').unlink()
    mod.undo_carry(saved)
    if sorted(p.name for p in dst.iterdir()) != ['lost', 'theirs']:
        fails.append(f'carry undo keeps: want a file changed since and one whose source is gone kept, got {sorted(p.name for p in dst.iterdir())}')
    shutil.rmtree(src)
    shutil.rmtree(dst)  # the mutants run this case again under the same base
    return fails


def case_finish_check(script, base):
    """T-1262: finish, with a ticket or without, stops before its commit step on an ignored file a person made; --force
    lands it, and an ignored file the land gate builds in the integration tree never stops the settle."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-check', gate='test -e fin2.txt && echo b > built.env')
    live = t.open('live', None, '--kind', 'integration')
    t.work(live[1], {'live.txt': 'live\n'})
    with (t.top / '.git' / 'info' / 'exclude').open('a') as f:
        f.write('*.env\n')
    fails = []
    for label, name, where, args in (('no-ticket', live[0], live[1], ('--no-ticket',)), ('ticketed', leaf, tree, ())):
        t.write({'my.env': 'SECRET=1\n'}, cwd=where)
        was = everything(t)
        o = fixed(t, fails, f'finish check {label}', 'finish', name, *args, want=1, tell='ignored file my.env is in no commit', env=FIN_ENV)
        if everything(t) != was or 'nothing committed or merged' not in o:
            fails.append(f'finish check {label}: a ref or tree changed before the stop: {o}')
    goes(t, fails, 'finish check forced', 'finish', leaf, '--force', tell=f'finish: {leaf} done', env=FIN_ENV)
    return fails


def case_no_prune(script, base):
    """T-1262: no sdlc script runs a global git worktree prune; run-selftest.sh prunes its own throwaway repo."""
    call = re.compile(r"""worktree['"]?,?\s+['"]?prune(['"]|\s*(>|$))""")
    return [f'global prune: {p.name}:{i}' for p in sorted([*HERE.glob('*.py'), *HERE.glob('*.sh'), *HERE.glob('traces/*.py')])
            if p.name != 'run-selftest.sh' for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1)
            if call.search(line) and not line.lstrip().startswith('#')]


def case_sdlc_variable(script, base):
    """T-1262: references/worktrees.md sets $SDLC, per host, before its first use, and each command finds the newest
    installed version."""
    text = (HERE.parent / 'references' / 'worktrees.md').read_text(encoding='utf-8')
    cmds = re.findall(r'^SDLC=.*$', text, re.M)
    if len(cmds) != 2 or '"$SDLC/' not in text or text.index(cmds[-1]) > text.index('"$SDLC/'):
        return [f'sdlc variable: want one SDLC= command per host before the first use, got {cmds}']
    home, fails = Path(base) / 'sdlc-home', []
    for host in ('.claude', '.codex'):
        for v in ('1.9.0', '1.10.0'):
            (home / host / 'plugins' / 'cache' / 'nonoun-work' / 'sdlc' / v / 'scripts').mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if k not in ('CODEX_HOME', 'SDLC')}
    for host, cmd in zip(('.claude', '.codex'), cmds):
        r = subprocess.run(['sh', '-c', cmd + '\nprintf %s "$SDLC"'], capture_output=True, text=True, env=dict(env, HOME=str(home)))
        if r.stdout != str(home / host / 'plugins/cache/nonoun-work/sdlc/1.10.0'):
            fails.append(f'sdlc variable {host}: {cmd!r} gave {r.stdout!r} {r.stderr!r}')
    return fails


def beside(script):
    """Links the other scripts into a mutant's folder: open --claim and finish run the ones beside lanes.py."""
    if not (Path(script).parent / 'tickets.py').exists():
        for f in HERE.glob('*.py'):
            if f.name != 'lanes.py':
                os.symlink(str(f), str(Path(script).parent / f.name))


def area_fixture(script, base, label, *config, on=True):
    """A repo with folders src, lib and a plugin plugins/p, `write_areas: on` and the config lines given (T-1286)."""
    beside(script)
    t = Fixture(base, script, label)
    t.commit('files', {k: 'x\n' for k in ('src/a.py', 'src/b.py', 'lib/x.py', 'docs/guide.md', 'docs/other.md',
                                          'plugins/p/.claude-plugin/plugin.json', 'plugins/p/x.py')})
    t.write({'.sdlc/config': '\n'.join((['write_areas: on'] if on else []) + list(config)) + '\n'})
    return t


def area_ticket(t, num, *body, claimed=True, status='ready'):
    t.write({f'.sdlc/{num:04d}-t/handoff.md': ticket_file(f'T-{num:04d}', claimed=claimed).replace('status: ready', f'status: {status}').replace(
        'body\n', '## Constraints\n' + '\n'.join(body) + '\n')})
    return f'T-{num:04d}'


def area_open(t, num, *a, env=None):
    return t.lanes('open', f'n{num}', '--ticket', f'T-{num:04d}', '--kind', 'solo', *a, env=env)


def area_holds(t):
    """{(lane number, glob, mode)} of owners."""
    rows = [x.split('  ') for x in t.lanes('owners')[1].splitlines() if '  ' in x]
    return {(int(lane.split('-')[1]), g, mode) for g, lane, mode, _ in rows}


def case_area_open(script, base, only=None):
    """T-1286: opening a lane claims `Files:` as own and `Shared:` and shared_paths: as append; a folder, a glob and a file not
    made yet hold what they mean; a path another lane claims, or one outside the repository, refuses with nothing left. only: one part, for a mutant."""
    t, fails = area_fixture(script, base, 'area-open', 'max_writers: 9', 'shared_paths: changelog.d/** docs/guide.md'), []
    area_ticket(t, 1, '- Files: `src/`, `new/file.py`, `gen/*.py`,', '  `changelog.d/`', '- Shared: `notes.md`')
    rc, o = area_open(t, 1)
    want = {(1, 'src', 'own'), (1, 'new/file.py', 'own'), (1, 'gen/*.py', 'own'), (1, 'changelog.d', 'append'), (1, 'notes.md', 'append')}
    if rc or area_holds(t) != want or 'claimed T-0001-n1 src (own)' not in o:
        fails.append(f'area claims: want {sorted(want)}, got {rc}: {sorted(area_holds(t))}: {o}')
    if 'warn: T-0001 `Files:` entry src/ covers all of src' not in o or 'entry new/file.py' in o or 'entry changelog.d' in o:
        fails.append(f'area broad: want a warning for src/ alone, got {o}')
    if only in (None, 'meets'):
        for path, held in (('src/a.py', 'src'), ('src/deep/new.py', 'src'), ('new/file.py', 'new/file.py'), ('new', 'new/file.py'),
                           ('gen/x.py', 'gen/*.py'), ('gen/a*', 'gen/*.py'), ('**/b.py', 'src'), ('notes.md', 'notes.md')):
            area_ticket(t, 2, f'- Files: `free.py`, `{path}`')
            o = fixed(t, fails, f'area meets {path}', 'open', 'n2', '--ticket', 'T-0002', '--kind', 'solo', tell=f'claim refused: {path} meets {held}, claimed ')
            if 'T-0001-n1' not in o:
                fails.append(f'area meets {path}: the refusal names no lane: {o}')
    if only in (None, 'outside'):
        os.symlink(str(t.dir), str(t.top / 'out'))
        for path in ('../x.py', '/etc/x', '~/x', 'out/x', 'src/../../x'):
            area_ticket(t, 2, f'- Files: `free.py`, `{path}`')
            fixed(t, fails, f'area outside {path}', 'open', 'n2', '--ticket', 'T-0002', '--kind', 'solo', tell=f'T-0002 lists {path}, which is outside')
        (t.top / 'out').unlink()
    if only in (None, 'shared'):
        area_ticket(t, 2, '- Files: `free.py`, `changelog.d/**`, `changelog.d/T-0002.md`, `gen/x.txt`', '- Shared: `notes.md`')
        rc, o = area_open(t, 2)
        if rc or not {(2, 'changelog.d/**', 'append'), (2, 'changelog.d/T-0002.md', 'append'), (2, 'notes.md', 'append'), (2, 'free.py', 'own')} <= area_holds(t) \
                or 'warn: notes.md meets notes.md, also claimed append by T-0001-n1' not in o:
            fails.append(f'area shared: want a second lane on the changelog folder and notes.md with a warning, got {rc}: {o}')
        area_ticket(t, 3, '- Files: `docs/**`, `plugins/p/**`')
        rc, o = area_open(t, 3)
        if rc or not {(3, 'docs/**', 'own'), (3, 'plugins/p/**', 'own')} <= area_holds(t) or 'plugins/p/** covers all of plugins/p' not in o:
            fails.append(f'area shared: want a folder that only holds a shared path claimed own, and the plugin named, got {rc}: {o}')
    if only in (None, 'back'):
        area_ticket(t, 4, '- Files: `src/b.py`')
        area_ticket(t, 5, '- Files: `src/a.py`')
        for a in (('claim', 'T-0001-n1', 'src/a.py'), ('claim', '--release', 'T-0001-n1', 'src/')):
            rc, o = t.lanes(*a)
            if rc or 'src' not in o:
                fails.append(f'area give back: {a}: {rc}: {o}')
        rc, o = area_open(t, 4)
        if rc:
            fails.append(f'area give back: want src/b.py free once src was released, got {rc}: {o}')
        fixed(t, fails, 'area give back kept', 'open', 'n5', '--ticket', 'T-0005', '--kind', 'solo', tell='src/a.py meets src/a.py, claimed own by T-0001-n1')
    return fails


def case_area_lists(script, base):
    """T-1286, in process: which words of a handoff are paths, when two globs share a path, when a glob covers another, and
    which lanes are writers."""
    mod, fails = load_script(script), []
    for text, want in (
            ('- Files: `a/b.py` (new), c.md, and `d/**`. The rest stays, etc.\n- Shared: `n`', ['a/b.py', 'd/**', 'c.md']),
            ('- Files:\n  - `a`\n  - b.md\n- Shared: x', ['a', 'b.md']), ('**Files:** `a`,\n`b`', ['a', 'b']),
            ('Files: a.py, b.py and c.py', ['a.py', 'b.py', 'c.py']), ('Files: README, Makefile.', ['README', 'Makefile']),
            ('Files: `a`,\nShared: `b`', ['a']), ('- Files:\n- Shared: `b`', []), ('Files: none', []), ('Files: the config', []),
            ('```\nFiles: z\n```\n<!-- Files: `q` -->\n- files: `r`', ['r']), ('Do: `x`\nScope: `y`\nProfiles: `z`', [])):
        got = mod.listed(text, mod.FILES_LABEL)
        if got != want:
            fails.append(f'area lists {text!r}: want {want}, got {got}')
    for a, b, want in (('doc*', 'docs', 1), ('doc*', 'docs/new.md', 0), ('src/*.ts', 'src/a*', 1), ('src/*.ts', 'src/*.js', 0), ('**', 'a/b', 1),
                       ('src', 'src/a/b', 1), ('src/a.ts', 'src/ab.ts', 0), ('a/**/x.md', 'a/b/**', 1), ('src/[ab].py', 'src/b.py', 1),
                       ('src/**', 'srcs/a', 0), ('src/*', 'src/lib/a.ts', 0), ('a?c', 'abc', 1), ('a?c', 'abbc', 0), ('app/[id]', 'app/[id]/p.tsx', 1)):
        if not mod.globs_meet(a, b) == mod.globs_meet(b, a) == bool(want):
            fails.append(f'area globs: want {a} and {b} to {"meet" if want else "stay apart"}')
    top = Path(base) / f'area-lists-{Fixture.n}-{Path(script).parent.name}'
    (top / 'docs' / 'sub').mkdir(parents=True)
    for shared, g, want in (('c.d/**', 'c.d', 1), ('c.d', 'c.d/**', 1), ('c.d/**', 'c.d/x.md', 1), ('p/*/C.md', 'p/a/C.md', 1), ('p/*/C.md', 'p/*/C.md', 1),
                            ('docs/a.md', 'docs', 0), ('docs/a.md', 'docs/**', 0), ('docs/*', 'docs/sub', 0), ('docs/*.md', 'docs/*', 0), ('a?', 'a*', 0)):
        if mod.is_shared(argparse.Namespace(top=str(top), cfg=dict(shared_paths=[shared])), g) != bool(want):
            fails.append(f'area covers: want shared_paths: {shared} {"to cover" if want else "not to cover"} {g}')
    ctx = argparse.Namespace(top=str(top), cfg=dict(max_writers=1, write_areas=True))
    for kind, owner, exists, want in (('solo', 'record', True, 1), ('fanout', 'legacy', True, 1), ('live', 'record', True, 1), ('standalone', 'record', True, 1),
                                      ('host', 'host', True, 1), ('integration', 'record', True, 0), ('manual', '', True, 0), ('host', 'host', False, 0)):
        d = dict(lane='other', path=str(top), kind=kind, owner=owner, exists=exists, tickets=[])
        if bool(mod.area_refused(ctx, [d], {}, dict(want={'a': 'own'}, gaps=[], bad=[]))) != bool(want):
            fails.append(f'area writers: want an open {kind} lane {"counted" if want else "not counted"} (owner {owner!r}, tree {exists})')
    got = [mod.area_glob(ctx, x) for x in ('.', './', 'docs/', './docs//a.md', '', '/x', 'a/../..', '~')]
    if got != ['**', '**', 'docs', 'docs/a.md', None, None, None, None]:
        fails.append(f'area glob: got {got}')
    return fails


def case_area_alone(script, base):
    """T-1286: a ticket with no `Files:` path opens only alone and nothing opens beside it; naming its files ends that."""
    t, fails = area_fixture(script, base, 'area-alone', 'max_writers: 9'), []
    area_ticket(t, 1, '- Files: `src/a.py`')
    area_ticket(t, 3, '- Files: `lib/x.py`')
    if area_open(t, 1)[0]:
        return ['area alone: the first lane did not open']
    for body in (('None.',), ('- Files:', '- Shared: `lib/x.py`'), ('```', '- Files: `lib/x.py`', '```')):
        area_ticket(t, 2, *body)
        for cmd in ('open', 'probe'):
            fixed(t, fails, f'area alone {cmd} {body[0]}', cmd, 'n2', '--ticket', 'T-0002', '--kind', 'solo', tell='open now: T-0001-n1. Add a `- Files:` line')
    fixed(t, fails, 'area alone tracker', 'open', 'x', '--ticket', 'X-9', '--kind', 'solo', tell='X-9 has no handoff here')
    t.lanes('close', 'T-0001-n1', '--discard')
    t.ok('worktree', 'unlock', str(t.tree('T-0001-n1')))
    rc, o = t.lanes('close', 'T-0001-n1', '--discard')
    rc2, o2 = area_open(t, 2)
    if rc or rc2 or area_holds(t) != {(2, '**', 'own')} or 'no other writer lane opens beside it' not in o2:
        fails.append(f'area alone: want the ticket open alone, got {rc}: {o} then {rc2}: {o2}')
    beside = 'lane T-0002-n2 claims the whole repository'
    fixed(t, fails, 'area beside', 'open', 'n3', '--ticket', 'T-0003', '--kind', 'solo', tell=beside)
    fixed(t, fails, 'area beside live', 'open', 'talk', '--kind', 'live', tell=beside)
    t.lanes('claim', '--release', 'T-0002-n2', '**')
    fixed(t, fails, 'area beside no claim', 'open', 'n3', '--ticket', 'T-0003', '--kind', 'solo', tell='lane T-0002-n2 holds no claim')
    t.lanes('claim', 'T-0002-n2', 'src/a.py')
    rc, o = area_open(t, 3)
    rc2, o2 = t.lanes('open', 'talk', '--kind', 'live')
    if rc or rc2 or 'no ticket, so nothing is claimed' not in o2:
        fails.append(f'area beside: want lanes to open once T-0002 names its files, got {rc}: {o} then {rc2}: {o2}')
    return fails


def case_area_max(script, base):
    """T-1286: max_writers: writer lanes at once, 4 without a usable line; an integration lane does not count."""
    fails = []
    for line, most in (('max_writers: 2', 2), ('max_writers: 0', 4)):
        t = area_fixture(script, base, 'area-max', line)
        t.lanes('open', 'wave/1', '--kind', 'integration')
        for n in range(1, most + 2):
            area_ticket(t, n, f'- Files: `f{n}.py`')
            rc, o = area_open(t, n) if n <= most else (0, '')
            if rc:
                fails.append(f'area max {line}: want lane {n} open, got {rc}: {o}')
        names = ', '.join(f'T-{n:04d}-n{n}' for n in range(1, most + 1))
        fixed(t, fails, f'area max {line}', 'open', 'over', '--ticket', f'T-{most + 1:04d}', '--kind', 'solo',
              tell=f'max_writers: {most} writer lanes are open, the limit is {most}: {names}')
    return fails


def area_left(t):
    """What an open that made nothing leaves alone: worktrees, refs and claims."""
    p = t.tree('claims.json')
    trees = re.findall(r'^worktree .*', t.g('worktree', 'list', '--porcelain'), re.M)
    return trees, t.g('for-each-ref', 'refs/heads/lane'), json.loads(p.read_text()) if p.exists() else {}, \
        t.tree('T-0002-n2').exists()


def case_area_race(script, base, acts=('open', 'name', 'claim', 'owners', 'two')):
    """T-1286: a lane that opens between another open's check and its lock keeps its file, and its claim survives a claim and an
    owners that looked before it, and an open of the same name leaves it whole; of two opens started at once, --claim too, one opens and the other leaves its ticket free."""
    fails = []
    for act in [x for x in acts if x != 'two']:
        t = area_fixture(script, base, f'area-race-{act}')
        area_ticket(t, 1, '- Files: `src/a.py`')
        area_ticket(t, 2, '- Files: `src/`' if act == 'open' else '- Files: `lib/x.py`')
        if act in ('claim', 'owners') and area_open(t, 2)[0]:
            fails.append(f'area race {act}: the second lane did not open')
        mod, seen = load_script(script), []
        real = mod.flock

        def flock_(path):
            if not seen:
                seen.append(area_open(t, 1) if act != 'name' else t.lanes('open', 'talk', '--kind', 'live'))
                seen.append(area_left(t))
            return real(path)
        mod.flock = flock_
        if act == 'open':
            r = mod.open_lane('n2', tickets=['T-0002'], kind='solo', cwd=str(t.top), steer=True)
        elif act == 'name':
            r = mod.open_lane('talk', kind='live', cwd=str(t.top), steer=True)
        elif act == 'claim':
            r = mod.claim_paths('T-0002-n2', ['src/a.py'], cwd=str(t.top))
        else:
            r = dict(rc=1, message=str(mod.owners(cwd=str(t.top))))
        if not seen or seen[0][0] or r['rc'] != 1 or ('talk' if act == 'name' else 'T-0001-n1') not in r['message'] or area_left(t) != seen[1]:
            fails.append(f'area race {act}: want the first lane kept and the late one refused, got {r}: {seen[:1]}')
    if 'two' not in acts:
        return fails
    t = area_fixture(script, base, 'area-race-two')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n'})
    for n in (1, 2):
        area_ticket(t, n, '- Files: `src/a.py`', claimed=False)
    t.g('add', '.sdlc')
    t.commit('tickets')
    ps = [subprocess.Popen([sys.executable, str(script), 'open', f'n{n}', '--ticket', f'T-{n:04d}', '--kind', 'solo', '--claim', '--by', 'x'],
                           cwd=str(t.top), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in (1, 2)]
    said = [p.communicate(timeout=300)[0] for p in ps]
    rcs, held = [p.returncode for p in ps], area_holds(t)
    won = rcs.index(0) + 1 if 0 in rcs else 0
    free = [m.get('id') for _, m in tickets.load(t.top / '.sdlc') if not m.get('claimed_by')]
    if sorted(rcs) != [0, 1] or held != {(won, 'src/a.py', 'own')} or free != [f'T-{3 - won:04d}'] \
            or [t.tree(f'T-{n:04d}-n{n}').exists() for n in (1, 2)] != [won == 1, won == 2]:
        fails.append(f'area race two: want one lane, one claim and the other ticket free, got {rcs}, {held}, free {free}: {said}')
    return fails


def case_area_undo(script, base):
    """T-1286: an open that fails after its checks takes back the tree, the branch, the claim and the ticket claim."""
    t, fails = area_fixture(script, base, 'area-undo'), []
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n'})
    area_ticket(t, 2, '- Files: `src/a.py`', claimed=False)
    t.g('add', '.sdlc')
    t.commit('ticket')
    was = area_left(t)
    hook = t.top / '.git' / 'hooks' / 'post-checkout'
    hook.parent.mkdir(exist_ok=True)
    hook.write_text('#!/bin/sh\nexit 1\n')
    hook.chmod(0o755)
    rc, o = area_open(t, 2, '--claim', '--by', 'x')
    hook.unlink()
    meta = next(m for _, m in tickets.load(t.top / '.sdlc'))
    if rc != 1 or area_left(t) != was:
        fails.append(f'area undo failed add: want nothing left, got {rc}: {o}')
    if meta.get('claimed_by') or 'claim: T-0002 released' not in o or t.g('status', '--porcelain') or t.ok('rev-parse', '-q', '--verify', 'refs/sdlc/claims/T-0002'):
        fails.append(f'area undo ticket: want the ticket claim released and committed, got {meta}: {o}')
    mod = load_script(script)

    def broken(*a):
        raise OSError('disk full')
    mod.write_claims = broken
    try:
        mod.open_lane('n2', tickets=['T-0002'], kind='solo', cwd=str(t.top), steer=True, check_claim=False, lock=True)
        fails.append('area undo write: a failed claim write was not reported')
    except OSError:
        pass
    if area_left(t) != was:
        fails.append(f'area undo write: want no tree, branch or claim, got {area_left(t)}')
    return fails


def case_area_claim(script, base):
    """T-1286: with the setting on lanes.py claim knows shared paths and two wildcards that meet, refuses a path outside the
    repository, and no command reads an unreadable claims.json as empty."""
    t, fails = area_fixture(script, base, 'area-claim', 'shared_paths: changelog.d/**'), []
    for n, f in ((1, 'src/a*'), (2, 'lib/x.py')):
        area_ticket(t, n, f'- Files: `{f}`')
        rc, o = area_open(t, n)
        if rc:
            return [f'area claim: lane {n} did not open: {o}']
    for lane in ('T-0001-n1', 'T-0002-n2'):
        rc, o = t.lanes('claim', lane, 'changelog.d/x.md')
        if rc or f'claimed {lane} changelog.d/x.md (append)' not in o:
            fails.append(f'area claim shared: want an append claim, got {rc}: {o}')
    fixed(t, fails, 'area claim held', 'claim', 'T-0002-n2', 'src/*.py', tell='claim refused: src/*.py meets src/a*, claimed own by T-0001-n1')
    fixed(t, fails, 'area claim outside', 'claim', 'T-0002-n2', '~/x', tell="bad claim glob '~/x'")
    t.tree('claims.json').write_text('{')
    area_ticket(t, 3, '- Files: `src/a.py`')
    for a in (('open', 'n3', '--ticket', 'T-0003', '--kind', 'solo'), ('claim', 'T-0002-n2', 'src/a.py')):
        fixed(t, fails, f'area unreadable {a[0]}', *a, tell='cannot read the path claims in ')
    return fails


def case_area_store(script, base):
    """T-1286: with ticket_store: github the lists of a ticket only its issue holds are read before --claim claims it."""
    import ticket_issues as ti  # same scripts/ dir; local as the issue store is
    t, fails = area_fixture(script, base, 'area-store', 'ticket_folders: numbered', 'ticket_store: github', 'ticket_repo: o/r'), []
    bindir, gdir = t.dir / 'gh-bin', t.dir / 'gh-state'
    bindir.mkdir()
    gdir.mkdir()
    (bindir / 'gh').write_text(ti.FAKE_GH)
    (bindir / 'gh').chmod(0o755)
    env = dict(PATH=f'{bindir}{os.pathsep}{os.environ.get("PATH", "")}', FAKE_GH_DIR=str(gdir))
    rows = []
    for n, f in ((1, 'src/'), (2, 'src/a.py')):
        text = ticket_file(f'T-{n:04d}').replace('body\n', f'## Goal\nx\n\n## Constraints\n- Files: `{f}`\n')
        rows.append({'number': n, 'title': ti.title_for(f'T-{n:04d}', 't'), 'body': ti.body_from_local(text, f't{n}'), 'state': 'open',
                     'state_reason': None, 'html_url': f'https://github.com/o/r/issues/{n}',
                     'labels': [{'name': x} for x in ti.labels_for(tickets.parse(text), f'T-{n:04d}')]})
    (gdir / 'issues.json').write_text(json.dumps(rows))
    rc, o = area_open(t, 1, '--claim', '--by', 'x', env=env)
    if rc or area_holds(t) != {(1, 'src', 'own')}:
        fails.append(f'area store: want src claimed from the issue, got {rc}: {o}')
    issues, refs = (gdir / 'issues.json').read_text(), (gdir / 'refs.json').read_text()
    rc, o = area_open(t, 2, '--claim', '--by', 'x', env=env)
    if rc != 1 or 'src/a.py meets src, claimed own by T-0001-n1' not in o or 'claim: ' in o.replace('claim refused: ', '') \
            or ((gdir / 'issues.json').read_text(), (gdir / 'refs.json').read_text()) != (issues, refs) or (t.top / '.sdlc' / '0002-t2').exists():
        fails.append(f'area store: want the refusal before any ticket claim, got {rc}: {o}')
    return fails


def case_area_sweep(script, base):
    """T-1286: the claims open made for a ticket do not hold its finished lane in sweep; a ticketless lane's claim does."""
    t, fails, env = area_fixture(script, base, 'area-sweep'), [], as_agent()
    area_ticket(t, 1, '- Files: `src/a.py`')
    lanes = [t.open('n1', 'T-0001', '--kind', 'solo'), t.open('talk', None, '--kind', 'live')]
    t.lanes('claim', 'talk', 'lib/x.py')
    for i, (_, tree, b) in enumerate(lanes):
        t.work(tree, {('src/a.py', 'lib/x.py')[i]: 'done\n'})
        t.merge(b)
    area_ticket(t, 1, '- Files: `src/a.py`', status='done', claimed=False)
    rc, o = t.lanes('sweep', '--apply', env=env)
    if rc or lanes[0][1].exists() or not lanes[1][1].exists():
        fails.append(f'area sweep: want the finished ticket lane gone and the claimed live lane kept, got {rc}: {o}')
    return fails


def case_area_off(script, base):
    """T-1286: without `write_areas: on` (or for a caller without steer, as fanout.py run) nothing is claimed, warned or refused."""
    fails = []
    for cfg in ('max_writers: 1', 'write_areas: off', 'write_areas: on'):
        t = area_fixture(script, base, 'area-off', cfg, 'shared_paths: src/**', on=False)
        for n, body in ((1, '- Files: `src/a.py`'), (2, '- Files: `src/a.py`, `../x`'), (3, 'None.')):
            area_ticket(t, n, body)
            if cfg == 'write_areas: on':
                r = load_script(script).open_lane(f'n{n}', tickets=[f'T-{n:04d}'], cwd=str(t.top))
                rc, o = r['rc'], r['message']
            else:
                rc, o = area_open(t, n)
            if rc or 'warn' in o or 'claimed T-' in o:
                fails.append(f'area off {cfg}: want lane {n} open and nothing said, got {rc}: {o}')
        if t.tree('claims.json').exists():
            fails.append(f'area off {cfg}: a claim was written')
    return fails


def pin_fixture(script, base, label, **kw):
    """finish_fixture with no verdict, `write_areas: on` and a commit on main the lane lacks (T-1287); and judged(name, verdict='pass',
    step='', at=''), which pins the lane as prepare does and writes the result with the dispatch and attempt records."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, **kw)
    t.commit('main moved', {'.sdlc/config': 'write_areas: on\nland_gate: none\n', 'other.py': 'x\n'})
    return t, leaf, tree, b, judge(t, script, tree, b)


def judge(t, script, tree, b):
    """judged(name, step='', at='') of pin_fixture for the lane at tree; loose is its ## Loosened checks, None for no section."""
    rd, pin_it = order.records_dir(tree / '.sdlc' / '0001-fin', create=True), load_script(script).pin_review

    def judged(name, step='', at='', pinned=True, loose='None\n', verdict='pass'):
        d = rd / step
        d.mkdir(exist_ok=True)
        got = pin_it(str(tree), 'T-0001', t.g('merge-base', 'main', b)) if pinned else None
        sha = t.g('rev-parse', READY_REFS + 'T-0001') if got else None
        (d / f'{name}.md').write_text(FIN_VERDICT.format(verdict) + ('' if loose is None else f'\n## Loosened checks\n{loose}'))
        (d / f'{name}.dispatch.json').write_text(json.dumps(dict(role='verifier', review_sha=sha)))
        (d / f'{name}.attempt.json').write_text(json.dumps(dict(status='completed', started_at=at)))
        return sha
    return judged


def case_pin_review(script, base):
    """T-1287: pin_review pins the lane with its uncommitted work, keeps a ref that holds that state, moves it after an edit,
    finds the lane from the main checkout, and pins nothing without the setting."""
    t, leaf, tree, b, _ = pin_fixture(script, base, 'pin-review')
    fails, mod, ref = [], load_script(script), READY_REFS + 'T-0001'
    t.open('integ', 'T-0001', '--kind', 'integration')
    start, before = t.g('rev-parse', f'{b}~1'), t.g('status', '--porcelain', cwd=tree)
    got = mod.pin_review(str(tree), 'T-0001', start)
    one = t.g('rev-parse', ref)
    if got != (str(tree), start) or t.g('show', f'{one}:fin2.txt') != 'more' or f'Lane-Base: {start}' not in t.g('log', '-1', '--format=%B', one) \
            or t.g('status', '--porcelain', cwd=tree) != before:
        fails.append(f'pin review: want the uncommitted fin2.txt pinned with its base and the lane untouched, got {got} {one}')
    mod.pin_review(str(tree), 'T-0001', t.g('rev-parse', b))
    if t.g('rev-parse', ref) != one:
        fails.append('pin review fresh: a ref that holds the present state moved')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    got = mod.pin_review(str(t.top), 'T-0001', t.g('rev-parse', 'main'))
    if not got or got[0] != str(tree) or got[1] == t.g('rev-parse', 'main') or t.g('show', f'{ref}:fin2.txt') != 'fixed':
        fails.append(f'pin review main: want the edited lane pinned from the main checkout with its own base, got {got}')
    if mod.pin_review(str(t.dir / 'repo'), 'T-0099', start) is not None:
        fails.append('pin review main: a ticket with no lane was pinned')
    two = t.g('rev-parse', ref)
    t.write({'fin2.txt': 'again\n'}, cwd=tree)
    t.write({'.sdlc/config': '\n'})
    if mod.pin_review(str(tree), 'T-0001', start) is not None or t.g('rev-parse', ref) != two:
        fails.append('pin review off: pinned without the setting')
    return fails


def case_pin_finish(script, base):
    """T-1287: finish stops, naming the files, when the lane differs from the commit its newest pass judged: an edit, a file in
    the ticket folder, a merge of main, a new pin with no new pass, a pass with no commit; the pipeline's own files do not count."""
    t, leaf, tree, b, judged = pin_fixture(script, base, 'pin-finish')
    fails, main0 = [], t.g('rev-parse', 'main')

    def stops(label, *tell):
        tip = t.g('rev-parse', b)
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc != 1 or 'verdict: stopped: pass (' not in o or 'verify again' not in o or 'commit:' in o or any(x not in o for x in tell) \
                or (t.g('rev-parse', 'main'), t.g('rev-parse', '-q', '--verify', b) if t.ok('rev-parse', '-q', '--verify', b) else '') != (main0, tip):
            fails.append(f'pin finish {label}: want exit 1 at verdict with {tell} and nothing committed, got {rc}: {o}')
        return not fails

    judged('verifier-L2', pinned=False)
    if not stops('none', 'names no commit it judged'):
        return fails
    judged('verifier-L2')
    t.write({'fin2.txt': 'fixed\n', '.sdlc/0001-fin/tool.py': 'x\n'}, cwd=tree)
    if not stops('edit', 'changed since: .sdlc/0001-fin/tool.py, fin2.txt;'):
        return fails
    load_script(script).pin_review(str(tree), 'T-0001', main0)  # a second verifier is prepared; its verdict is not in yet
    if not stops('second', 'fin2.txt'):
        return fails
    judged('verifier-L2-2', at='2')
    t.commit('kept', {'fin2.txt': 'fixed\n', '.sdlc/0001-fin/tool.py': 'x\n'}, cwd=tree)
    t.g('merge', '-q', '--no-edit', 'main', cwd=tree)
    if not stops('merge', 'other.py'):
        return fails
    judged('verifier-L2-3', at='3')
    rec = tree / '.sdlc' / '0001-fin'
    was = json.loads((order.records_dir(rec) / 'verifier-L2-3.dispatch.json').read_text())
    (order.records_dir(rec) / 'verifier-L2-3.dispatch.json').write_text(json.dumps(dict(was, review_sha='f' * 40)))
    if not stops('unreadable', 'cannot read the commit it judged'):
        return fails
    (order.records_dir(rec) / 'verifier-L2-3.dispatch.json').write_text(json.dumps(was))
    hand = (rec / 'handoff.md').read_text()
    t.write({'handoff.md': hand.replace('priority: P2', 'priority: P1'), 'skips.md': '## Skipped\n', 'runs.jsonl': '{}\n', 'step-1/verifier-L2.md': 'x\n',
             'step-1/verifier-L2.attempt.json': '{}\n'}, cwd=rec)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'verdict: pass (verifier-L2-3.md)' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'pin finish own files: want the handoff and run records to pass and the lane landed, got {rc}: {o}')
    return fails


def case_pin_chain(script, base):
    """T-1287: of a chain ticket the newest pass over its steps decides, also when that is an earlier step's."""
    t, leaf, tree, b, judged = pin_fixture(script, base, 'pin-chain', size='L4')
    judged('verifier-L2', 'step-2', at='1')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    judged('verifier-L2', 'step-1', at='2')
    t.write({'fin2.txt': 'more\n'}, cwd=tree)  # what step 2's older pass judged
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'changed since: fin2.txt;' in o and 'commit:' not in o else [f'pin chain older: want exit 1 at verdict, got {rc}: {o}']
    try:
        none = load_script(script).moved_since(dict(path=str(tree), lane=leaf), '.sdlc/0001-fin', [])
    except ValueError as e:
        none = e
    if none is not None:
        fails.append(f'pin chain skipped: a ticket whose verifiers were all skipped has no judged commit to compare, got {none!r}')
    t.write({'fin2.txt': 'fixed\n'}, cwd=tree)
    if not fails:
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or finish_state(t, b, leaf) != ('done', False, False, False):
            fails.append(f'pin chain: want the state the newest pass judged landed, got {rc}: {o}')
    return fails


def paths_of(script, t, lane):
    """lane_paths of a lane, as a sorted list."""
    mod = load_script(script)
    ctx = mod.Ctx(str(t.top))
    got = mod.lane_paths(ctx, next(d for d in mod.discover(ctx) if d['lane'] == lane))
    return None if got is None else sorted(got)


def case_land_paths(script, base, only=('merge', 'stack', 'main')):
    """T-1288, setting off: a file main brought does not count as the lane's, after one merge, two, one not committed yet and a rebase; one both
    changed, one the merge commit itself wrote or took back, and a name git would quote do. The same for a lane opened on another lane's
    branch, one opened on a commit main dropped, one that took main's upstream, and one that landed and is still open. only: parts, for a mutant."""
    fails = []

    def want(label, t, lane, *paths):
        got = paths_of(script, t, lane)
        if got != sorted(paths):
            fails.append(f'land paths {label}: want {sorted(paths)}, got {got}')

    def merge(tree, ref, files=None, how='--no-commit'):
        t.ok('merge', '-q', '--no-ff', how, ref, cwd=tree)  # a conflict is resolved by files
        t.write(files or {}, cwd=tree)

    if 'merge' in only:
        t = Fixture(base, script, 'land-paths')
        t.commit('files', {'both.txt': 'a\n', 'drop.txt': 'a\n', 'z/m1.txt': 'a\n'})
        leaf, tree, b = t.open('a', 'T-1')
        t.work(tree, {'own.py': 'x\n', 'both.txt': 'lane\n', 'caf\u00e9.py': 'x\n'})
        t.commit('main one', {'both.txt': 'main\n', 'drop.txt': 'main\n', 'z/m1.txt': 'b\n'})
        merge(tree, 'main', {'both.txt': 'lane and main\n', 'drop.txt': 'a\n', 'merged.py': 'x\n'})
        mine = ('own.py', 'both.txt', 'caf\u00e9.py', 'drop.txt', 'merged.py')
        want('open merge', t, leaf, *mine)
        t.g('add', '-A', cwd=tree)
        t.commit('merge one', cwd=tree)
        want('one merge', t, leaf, *mine)
        t.commit('main two', {'z/m1.txt': 'c\n', 'z/m2.txt': 'x\n'})
        merge(tree, 'main', how='--no-edit')
        t.write({'new.py': 'x\n'}, cwd=tree)
        want('two merges', t, leaf, *mine, 'new.py')
        rc, o = t.lanes('list', '--overlap', 'z', 'both.txt')
        if rc or o != f'overlap {leaf} both.txt':
            fails.append(f'land paths overlap: want both.txt alone, got {rc}: {o}')
        t.g('add', '-A', cwd=tree)
        t.commit('rest', cwd=tree)
        t.merge(b)
        t.commit('main three', {'z/m3.txt': 'x\n'})
        want('landed', t, leaf, *mine, 'new.py')
    if 'stack' in only:
        t = Fixture(base, script, 'land-paths')
        la, ta, ba = t.open('a', 'T-1')
        t.work(ta, {'a.py': 'x\n', 'a2.py': 'x\n'})
        lb, tb, bb = t.open('b', 'T-2', '--base', ba)
        t.work(tb, {'b.py': 'x\n'})
        want('stacked', t, lb, 'b.py')
        t.commit('main one', {'m.txt': 'x\n'})
        merge(tb, 'main', how='--no-edit')
        want('stacked merge', t, lb, 'b.py')
        t.merge(ba)
        t.g('rm', '-q', 'a2.py', 'm.txt', cwd=tb)
        t.commit('take back', cwd=tb)
        want('several', t, lb, 'b.py', 'a2.py', 'm.txt')
    if 'main' in only:
        t = Fixture(base, script, 'land-paths')
        t.commit('soon dropped', {'d.txt': 'x\n'})
        leaf, tree, b = t.open('a', 'T-1')
        t.work(tree, {'own.py': 'x\n'})
        t.g('commit', '-q', '--amend', '-m', 'written again')
        want('rewritten main', t, leaf, 'own.py')
        t.commit('main one', {'m.txt': 'x\n'})
        t.g('rebase', '-q', '--onto', 'main', 'HEAD~1', cwd=tree)
        want('rebased', t, leaf, 'own.py')
        t.g('push', '-q', '-f', '-u', 'origin', 'main')
        t.commit('on origin', {'o.txt': 'x\n'})
        t.g('push', '-q', 'origin', 'main')
        t.g('reset', '-q', '--hard', 'HEAD~1')
        merge(tree, 'origin/main', how='--no-edit')
        want('upstream', t, leaf, 'own.py')
    return fails


def land_state(t, tree):
    """What a stopped finish leaves alone: main, its checkout, the lane's commit and files."""
    return t.g('rev-parse', 'main'), t.g('status', '--porcelain'), t.g('rev-parse', 'HEAD', cwd=tree), t.g('status', '--porcelain', cwd=tree)


def case_land_claim(script, base):
    """T-1288: finish stops before its first step and names each file no claim of the lane covers, a deleted one, both sides of a rename and an
    uncommitted one too; main's files, the ticket's records, a log and lane_generated: files need none. The command it prints goes on."""
    beside(script)
    t, leaf, tree, b = finish_fixture(
        script, base, 'land-claim', verdict=None, gate='true', config=('write_areas: on', 'lane_generated: gen/*.txt'),
        body='\n- Files: `src/`, `fin*.txt`\n- Shared: `notes.md`\n', more={'move.txt': 'a\nb\n', 'gen/a.txt': 'a\n', 'notes.md': 'n\n'})
    fails = []
    t.commit('main moved', {'README': 'main\n'})
    t.g('mv', 'move.txt', 'moved.txt', cwd=tree)
    t.commit('move', {'src/deep/a.py': 'x\n', 'notes.md': 'n\nm\n', 'gen/a.txt': 'b\n', '.sdlc/0001-fin/runs.jsonl': '{}\n'}, cwd=tree)
    t.g('merge', '-q', '--no-edit', 'main', cwd=tree)
    (tree / 'old.txt').unlink()
    t.write({'app/[id] x.py': 'x\n', '.sdlc/0001-fin/tool.py': 'x\n', 'gen/a.py': 'x\n', 'run.log': 'x\n'}, cwd=tree)  # finish commits no log
    judge(t, script, tree, b)('verifier-L2')
    was = land_state(t, tree)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    want = {'.sdlc/0001-fin/tool.py', 'app/[id] x.py', 'gen/a.py', 'move.txt', 'moved.txt', 'old.txt'}
    if rc != 1 or set(re.findall(r'(?m)^not claimed: (.*)$', o)) != want or 'claims: stopped: ' not in o or 'record:' in o or land_state(t, tree) != was:
        return [f'land claim: want a stop at claims that names {sorted(want)} and changes nothing, got {rc}: {o}']
    (tree / 'run.log').unlink()
    rc, o2 = t.lanes(*shlex.split(re.search(r'`lanes\.py (claim .*?)`', o).group(1)))
    rc2, o3 = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or rc2 or finish_state(t, b, leaf) != ('done', False, False, False) or not t.ok('cat-file', '-e', 'main:moved.txt'):
        fails.append(f'land claim again: want the printed command to let finish land, got {rc}: {o2} then {rc2}: {o3}')
    return fails


def case_land_claims(script, base):
    """T-1288, in process: which files a claim covers; a ticket with no `Files:` line needs none, one that lists files does although its claims
    are gone, an integration lane never, a live lane does; an unreadable claims.json stops."""
    beside(script)
    mod, fails = load_script(script), []
    for g, path, want in (('src', 'src/a/b.py', 1), ('src/a.py', 'src/a.py', 1), ('src/*.py', 'src/a.py', 1), ('src/*.py', 'src/x/a.py', 0), ('**', 'a/b', 1),
                          ('src/**', 'src/x/a.py', 1), ('src/a.py', 'src', 0), ('src/a.py', 'src/a.pyc', 0), ('app/[id]/x', 'app/[id]/x', 1),
                          ('app/i/x', 'app/[id]/x', 0), ('app/*/x', 'app/[id]/x', 1), ('a[^b]', 'ac', 1), ('a[^b]', 'ab', 0)):
        if mod.claim_holds(g, path) != bool(want):
            fails.append(f'land holds: want claim {g} {"to cover" if want else "not to cover"} {path}')
    t = area_fixture(script, base, 'land-claims', 'max_writers: 9', on=False)
    area_ticket(t, 1, 'None.')
    area_ticket(t, 2, '- Files: `src/a.py`')
    area_open(t, 1), area_open(t, 2)
    t.lanes('open', 'wave/1', '--kind', 'integration')
    t.lanes('open', 'talk', '--kind', 'live')
    ctx = mod.Ctx(str(t.top))
    lanes, said = mod.discover(ctx), []
    ctx.cfg['land_gate'] = 'none'
    if mod.land_gate(ctx) != 'none':
        fails.append('land off: without the setting land_gate: none is the command it was')
    ctx.cfg['land_gate'] = None
    for d in (x for x in lanes if x['owner']):
        t.work(d['path'], {'lib/x.py': 'new\n'})
        if mod.gate_stop(ctx, d, said.append) or said:
            fails.append('land off: without the setting no gate is asked for')
    ctx.cfg['write_areas'] = True
    for d in (x for x in lanes if x['owner']):
        want = [] if d['kind'] == 'integration' or d['tickets'] == ['T-0001'] else ['lib/x.py']
        got = mod.unclaimed(ctx, lanes, d)
        if got != want:
            fails.append(f'land alone {d["lane"]}: want {want}, got {got}')
    t.tree('claims.json').write_text('{')
    why = mod.claims_stop(ctx, lanes, next(d for d in lanes if d['tickets'] == ['T-0002']), lambda x: None)
    if 'cannot read the path claims' not in (why or ''):
        fails.append(f'land unreadable: want a stop, got {why}')
    return fails


def case_land_gate(script, base, only=None):
    """T-1288: with the setting on and no land_gate: finish and finish --no-ticket stop and name the line; `land_gate: none` lands and says the
    merged code is not tested. The ticket has no `Files:` line, so its lane claims the repository. only: the ticket lane, for a mutant."""
    beside(script)
    t, leaf, tree, b = finish_fixture(script, base, 'land-gate', verdict=None, config=('write_areas: on',))
    judge(t, script, tree, b)('verifier-L2')
    fails, was = [], land_state(t, tree)
    tell, said = 'add the line `land_gate: <command>` to .sdlc/config, or `land_gate: none`', 'gate: land_gate: none, so the merged code is not tested'
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'gate: stopped: write_areas: on needs' not in o or tell not in o or 'record:' in o or land_state(t, tree) != was:
        return [f'land gate missing: want a stop at gate that changes nothing, got {rc}: {o}']
    t.commit('none', {'.sdlc/config': 'write_areas: on\nland_gate: none\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or said not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'land gate none: want the lane landed and the line, got {rc}: {o}')
    if only:
        return fails
    leaf, tree, b = t.open('talk', None, '--kind', 'live')
    t.lanes('claim', leaf, 'live.txt')
    t.work(tree, {'live.txt': 'x\n', 'more.txt': 'x\n'})
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    t.lanes('claim', leaf, 'more.txt')
    t.commit('no gate', {'.sdlc/config': 'write_areas: on\n'})
    rc2, o2 = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    t.commit('none again', {'.sdlc/config': 'write_areas: on\nland_gate: none\n'})
    rc3, o3 = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'not claimed: more.txt' not in o or rc2 != 1 or tell not in o2 or 'verdict:' in o2 or rc3 or said not in o3 or not t.ok('cat-file', '-e', 'main:more.txt'):
        fails.append(f'land gate --no-ticket: want a stop at claims, one at gate, then the lane landed, got {rc}: {o} then {rc2}: {o2} then {rc3}: {o3}')
    return fails


LOOSE_FILES = {  # file: (in main, a loosened one, a neighbour that loosens nothing)
    'test_a.py': ('def test_a():\n    pass\n\n\ndef test_b():\n    pass\n', 'def test_a():\n    pass\n', 'def test_a():\n    pass\n\n\ndef test_c():\n    pass\n'),
    'test_b.py': ('def test_a():\n    pass\n', '@pytest.mark.skip\ndef test_a():\n    pass\n', 'def test_a():\n    assert True\n'),
    'check.sh': ('job fast one a.sh\njob fast two b.sh\n', 'job full one a.sh\n', 'job fast one a.sh\njob fast two b.sh\njob full three c.sh\n'),
    '.sdlc/config': ('write_areas: on\nland_gate: none\n', 'write_areas: off\nland_gate: none\n', 'write_areas: on\nland_gate: none\nmax_writers: 3\n'),
    'test_new.py': (None, '@pytest.mark.skip\ndef test_n():\n    pass\n', '@pytest.mark.skip\ndef test_n():\n    pass\n')}
LOOSE_LINES = ['.sdlc/config: write_areas: on is now off', 'check.sh: the job one moved from fast to full', 'check.sh: the job two is gone',
               'test_a.py: fewer test cases (2, now 1)', 'test_b.py: more skipped test cases (0, now 1)']


def loose_fixture(script, base, label, which, gate=None):
    """finish_fixture with `write_areas: on` and LOOSE_FILES: in the lane their loosened form (1), or the neighbour (2), one of them not
    committed yet."""
    beside(script)
    more = {f: x[0].replace('land_gate: none', f'land_gate: {gate or "none"}') for f, x in LOOSE_FILES.items() if x[0]}
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, more=more)
    lane = {f: x[which].replace('land_gate: none', f'land_gate: {gate or "none"}') for f, x in LOOSE_FILES.items()}
    first = lane.pop('test_a.py')
    t.g('add', '-A', cwd=tree)
    t.commit('loosen', lane, cwd=tree)
    t.write({'test_a.py': first}, cwd=tree)
    return t, leaf, tree, b, judge(t, script, tree, b)


def outcome_of(t):
    return next((t.top / '.sdlc').glob('*0001-fin/handoff.md')).read_text().partition('\n## Outcome\n')[2]


def case_loosened(script, base):
    """T-1297: a lane that loosens a check in each way a script sees, and in one the verifier tells, stops before the commit with a line each
    and lands with --approved, which the Outcome keeps in place of an older line. No section, or an empty one, a failed verdict and a value
    that is no "<who: why>" stop also with it."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened', 1)
    was, ok, listed = land_state(t, tree), ('--approved', 'the maintainer:  slow, and covered elsewhere'), 'a.py: a limit is 9, it was 3'
    for label, result, args, want, tell, lines in (
            ('no section', dict(loose=None), ok, 1, 'loosened: stopped: verifier-L2.md has no `## Loosened checks` section', []),
            ('empty section', dict(loose='\n'), ok, 1, 'ask that verifier for it', []),
            ('listed', dict(loose=f'- {listed}\n'), (), 1, 'loosened: stopped: ', [listed, *LOOSE_LINES]),
            ('failed verdict', dict(verdict='fail'), ok, 1, 'verdict: stopped: fail', []),
            ('signs', {}, (), 1, 'add --approved "<who: why>"', LOOSE_LINES),
            *((f'approved {x!r}', {}, ('--approved', x), 2, '--approved takes "<who: why>"', []) for x in ('yes', 'me:', ': why', '')),
            ('approved without a ticket', {}, (*ok, '--no-ticket'), 2, '--approved takes a lane with a ticket', [])):
        judged('verifier-L2', **result)
        rc, o = t.lanes('finish', leaf, *args, env=FIN_ENV)
        if rc != want or tell not in o or re.findall(r'(?m)^loosened: (?!stopped)(.*)$', o) != lines or 'commit:' in o or land_state(t, tree) != was:
            return [f'loosened {label}: want exit {want}, {tell!r}, the lines {lines} and nothing changed, got {rc}: {o}']
    (order.records_dir(tree / '.sdlc' / '0001-fin') / 'skips.md').write_text(f'{loosened.APPROVED}old: x: gone\n')
    judged('verifier-L2', loose=f'- {listed}\n')
    rc, o = t.lanes('finish', leaf, *ok, env=FIN_ENV)
    want = [f'- Deviation: {loosened.APPROVED}the maintainer: slow, and covered elsewhere: {x}' for x in (listed, *LOOSE_LINES)]
    got = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if rc or finish_state(t, b, leaf) != ('done', False, False, False) or got != want or t.g('status', '--porcelain'):
        return [f'loosened approved: want the lane landed and the Outcome lines {want}, got {rc}, {got}: {o}']
    return []


def case_loosened_not(script, base):
    """T-1297: a lane that changes the same files and loosens nothing lands with no approval, and one given goes unrecorded."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened-not', 2)
    for step, loose in (('step-1', '- one\n'), ('step-2', '- two\n'), ('step-3', None)):  # a chain ticket: every step's verifier counts
        judged('verifier-L2', step, loose=loose)
    mod, said, rec = load_script(script), [], tree / '.sdlc' / '0001-fin'
    ctx, res = mod.Ctx(str(t.top)), [str(order.records_dir(rec) / f'step-{n}' / 'verifier-L2.md') for n in (1, 2, 3)]
    d = next(x for x in mod.discover(ctx) if x['lane'] == leaf)
    why, two = (mod.loosened_stop(ctx, d, said.append, x, rec, None) for x in (res, res[:2]))
    try:
        lost = mod.loosened_stop(ctx, dict(d, branch='gone'), said.append, res[:2], rec, 'me: why')
    except ValueError as e:
        lost = repr(e)
    if not (lost or '').startswith('cannot tell whether'):
        return [f'loosened unread: want a stop when git cannot compare, got {lost!r}']
    for n in (1, 2, 3):
        shutil.rmtree(str(order.records_dir(rec) / f'step-{n}'))
    if not (why or '').startswith('step-3/verifier-L2.md has no') or not two or said != ['loosened: one', 'loosened: two']:
        return [f'loosened steps: want the silent step named and the lines of both others, got {why!r}, {two!r}, {said}']
    judged('verifier-L2')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: not needed', env=FIN_ENV)
    if rc or 'loosened:' in o or finish_state(t, b, leaf) != ('done', False, False, False) or loosened.APPROVED in outcome_of(t):
        return [f'loosened not: want the lane landed with nothing said, got {rc}: {o}']
    return []


def case_loosened_gate(script, base):
    """T-1297: --approved does not lift a red gate; the approval it recorded reaches the Outcome also when the lane is then merged by hand."""
    t, leaf, tree, b, judged = loose_fixture(script, base, 'loosened-gate', 1, gate='test -e green')
    judged('verifier-L2')
    main = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: why', env=FIN_ENV)
    if rc != 1 or 'the merged code fails the land gate' not in o or t.g('rev-parse', 'main') != main:
        return [f'loosened gate: want a stop at the red gate, got {rc}: {o}']
    t.lanes('close', f'finish/{leaf}', '--discard', '--force')
    t.merge(b)
    t.commit('on again', {'.sdlc/config': LOOSE_FILES['.sdlc/config'][0]})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'close: T-0001 done' not in o or outcome_of(t).count(loosened.APPROVED + 'me: why: ') != len(LOOSE_LINES):
        return [f'loosened by hand: want the ticket closed with the approval, got {rc}: {o}']
    return []


OWN_GATE = 'echo {} $(ls gate*) >> {}\n[ ! -f kill.txt ] || kill -9 $PPID\n# b\n# c\ngrep -q good code.txt\n'


def own_fixture(script, base, label, lane, *config, write_areas=False, main=()):
    """T-1298: finish_fixture whose land gate `bash gate.sh` wants the word good in code.txt and writes who ran and which gate files it saw
    to runs; the lane gets the files in lane (None: deleted). config stands in for `gate_files: gate*.sh`, main adds files to main.
    (t, lane, tree, branch, its throwaway tree, runs(): the lines written so far)."""
    beside(script)
    note = base / f'{label}-{Path(script).parent.name}.runs'
    more = {'gate.sh': OWN_GATE.format('main', shlex.quote(str(note))), 'gate-old.sh': 'x\n', 'code.txt': 'good\n', **dict(main)}
    t, leaf, tree, b = finish_fixture(script, base, label, verdict=None if write_areas else 'pass', gate='bash gate.sh', more=more,
                                      config=(config or ('gate_files: gate*.sh',)) + (('write_areas: on',) if write_areas else ()))
    for f in [f for f, x in lane.items() if x is None]:
        (tree / f).unlink()
    t.commit('change the gate', {f: x.replace('RUNS', shlex.quote(str(note))) for f, x in lane.items() if x is not None}, cwd=tree)
    return t, leaf, tree, b, t.tree(leaf).parent / 'finish-checks' / leaf / 'tree', lambda: note.read_text().splitlines() if note.is_file() else []


GUTTED = {'gate.sh': 'echo lane >> RUNS\n', 'code.txt': 'bad\n'}
REFUSED = "gate files: stopped: main's own checks refused the change to gate.sh; main did not move"


def case_checks_refuse(script, base, labels=('killed', 'lost')):
    """T-1298: a lane that guts the gate script and breaks the code is refused, main unmoved and nothing merged; also after a finish killed in
    the middle of that run, whose tree may be locked or lost. Without the gate_files: line the same lane lands. labels: the killed finishes to try, for a mutant; with fewer the last part is left out."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-refuse', GUTTED)
    main, log = t.g('rev-parse', 'main'), own.parent / 'gate.log'

    def refused(label):
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        left = own.exists() or str(own) in t.g('worktree', 'list', '--porcelain')
        if rc != 1 or REFUSED not in o or f'(log {log})' not in o or 'land:' in o or t.g('rev-parse', 'main') != main or finish_state(t, b, leaf)[1:] != (True, True, False) \
                or left or not log.is_file() or set(runs()) != {'main gate-old.sh gate.sh'}:
            return [f'checks refuse {label}: want a stop that names gate.sh, main unmoved and no tree left, got {rc}, {runs()}, left {left}: {o}']
        return []
    fails = refused('red')
    if fails:
        return fails
    for label in labels:
        t.commit(f'{label}: a gate that kills finish', {'kill.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc >= 0 or not own.is_dir():
            return [f'checks refuse {label}: the fixture must leave the tree of a killed finish, got {rc}: {o}']
        if label == 'lost':
            t.g('worktree', 'lock', str(own))
            shutil.rmtree(str(own))
        t.g('reset', '-q', '--hard', main)
        fails += refused(label)
    if fails or len(labels) < 2:
        return fails
    t.commit('no gate_files', {'.sdlc/config': 'land_gate: bash gate.sh\n'})
    n = len(runs())
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'gate files:' in o or t.g('show', 'main:code.txt') != 'bad' or set(runs()[n:]) != {'lane'}:
        return [f'checks off: want the lane landed by its own gate without the setting, got {rc}, {runs()}: {o}']
    return []


def case_checks_pass(script, base):
    """T-1298: a lane that tightens the gate script lands after main's own checks and then its own. Main's run has the changed and the deleted
    file as main has them now, not as the lane left it, and the file only the lane has; none of that reaches main. A rerun
    after a stop at settle does not run them again."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-pass', {
        'gate.sh': OWN_GATE.format('main', 'RUNS') + 'echo lane >> RUNS\ngrep -q better code.txt\n', 'gate-new.sh': 'x\n', 'gate-old.sh': None, 'code.txt': 'good, better\n',
        'list.txt': 'a\nlane\n'}, 'gate_files: gate*.sh', 'merge_union: list.txt', main={'list.txt': 'a\n'})
    t.commit('main moved', {'gate.sh': t.g('show', 'main:gate.sh').replace('echo main', 'echo newer') + '\n', 'list.txt': 'a\nmain\n'})
    t.write({'gate-new.sh': 'in the way\n'})  # the settle stops on it
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    (t.top / 'gate-new.sh').unlink()
    if rc != 1 or 'settle: stopped: ' not in o or "main's own checks pass" not in o:
        return [f"checks pass: want main's checks green and a stop at settle, got {rc}: {o}"]
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    want = ['newer gate-new.sh gate-old.sh gate.sh', 'newer gate-new.sh gate.sh', 'lane']
    if rc or 'gate files:' in o or runs()[:3] != want or sum('gate-old.sh' in x for x in runs()) != 1 or finish_state(t, b, leaf) != ('done', False, False, False) or own.parent.exists() \
            or t.ok('cat-file', '-e', 'main:gate-old.sh') or not t.ok('cat-file', '-e', 'main:gate-new.sh') or 'better' not in t.g('show', 'main:gate.sh') or t.g('status', '--porcelain'):
        return [f'checks pass: want the lane landed after the runs {want}, got {rc}, {runs()}: {o}']
    return []


def case_checks_none(script, base):
    """T-1298: a lane that changes no gate file, or only adds one, has no extra run, also when main changed one since."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-none', {'gate-new.sh': 'x\n', 'code.txt': 'good too\n'})
    t.commit('main moved', {'gate.sh': t.g('show', 'main:gate.sh').replace('echo main', 'echo newer') + '\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'gate files:' in o or own.parent.exists() or finish_state(t, b, leaf)[0] != 'done':
        return [f'checks none: want the lane landed with no extra run, got {rc}: {o}']
    return []


def case_checks_both(script, base):
    """T-1298: a tightened gate that fails still stops the lane after main's own checks passed; a lane that conflicts with main stops first."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-both', {'gate.sh': OWN_GATE.format('lane', 'RUNS') + 'grep -q better code.txt\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or "main's own checks pass" not in o or 'land: stopped: ' not in o or [x.split()[0] for x in runs()] != ['main', 'lane']:
        return [f"checks both: want main's checks green and then a stop at the lane's own, got {rc}, {runs()}: {o}"]
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-conflict', {'gate.sh': 'exit 0\n'})
    t.commit('main moved', {'gate.sh': 'exit 1\n'})
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or f'gate files: stopped: merging {b} into main: conflict: gate.sh' not in o or own.exists():
        return [f'checks conflict: want a stop that names the conflict, got {rc}: {o}']
    return []


KEPT_LINE = f"- Deviation: {loosened.APPROVED}me: renamed: gate files: gate.sh: main's own checks refused the change"
RUNS_PART = {'gate.sh': 'bash part.sh\n', 'part.sh': 'grep -q good code.txt\n'}
RENAMED = {'gate.sh': 'bash piece.sh\n', 'part.sh': None, 'piece.sh': 'grep -q good code.txt\n'}


def case_checks_approved(script, base):
    """T-1298: a lane that renames a script the gate runs is refused, and lands with --approved, which the Outcome keeps."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-approved', RENAMED, main=RUNS_PART)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    rc2, o2 = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    got = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if rc != 1 or REFUSED not in o or 'add --approved "<who: why>"' not in o or rc2 or finish_state(t, b, leaf) != ('done', False, False, False) \
            or got != [KEPT_LINE] or own.parent.exists():
        return [f'checks approved: want a stop, then the lane landed and {KEPT_LINE!r} kept, got {rc}: {o} then {rc2}, {got}: {o2}']
    return []


def case_checks_direct(script, base):
    """T-1298: an approval given at once lands the lane; one an earlier finish kept and this one did not need is dropped."""
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-direct', RENAMED, main=RUNS_PART)
    rc, o = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    if rc or KEPT_LINE not in outcome_of(t):
        return [f'checks direct: want an approval given at once to land the lane, got {rc}: {o}']
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-in-place', RENAMED, main=RUNS_PART)
    d = tree / '.sdlc' / '0001-fin'
    os.replace(order.records_dir(d) / 'verifier-L2.md', d / 'verifier-L2.md')  # an older ticket: its records are in its folder
    order.records_dir(d.parent / 'runtime' / 'tasks' / d.name).rmdir()
    (d / 'skips.md').write_text('')
    rc, o = t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV)
    if rc or KEPT_LINE not in outcome_of(t) or finish_state(t, b, leaf) != ('done', False, False, False):
        return [f'checks in place: want the lane landed and the approval kept, got {rc}: {o}']
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-stale', {'gate.sh': 'bash part.sh\n# more\n'}, main=RUNS_PART)
    skips = order.records_dir(tree / '.sdlc' / '0001-fin') / 'skips.md'
    skips.write_text(f'{loosened.APPROVED}me: renamed: gate files: gate.sh: old\n')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or loosened.APPROVED in outcome_of(t):
        return [f'checks stale: want the lane landed without the old approval, got {rc}: {o}']
    return []


def case_checks_loose(script, base):
    """T-1298: with write_areas: on an approval for a loosened check does not lift a refusal nobody was shown for this content of the lane: the
    finish stops once more, then lands with both approvals kept."""
    two = 'def test_a():\n    pass\n\n\ndef test_b():\n    pass\n'
    t, leaf, tree, b, own, runs = own_fixture(script, base, 'checks-loose', dict(RENAMED, **{'test_a.py': 'def test_a():\n    pass\n'}), write_areas=True,
                                              main=dict(RUNS_PART, **{'test_a.py': two}))
    judged, got = judge(t, script, tree, b), []
    for text in ('one\n', 'two\n', 'two\n'):  # a lane changed after the refusal is asked about again
        if not tree.is_dir():
            break
        t.write({'fin.txt': text}, cwd=tree)
        judged('verifier-L2')
        got.append(t.lanes('finish', leaf, '--approved', 'me: renamed', env=FIN_ENV))
    lines = [x for x in outcome_of(t).splitlines() if loosened.APPROVED in x]
    if [rc for rc, _ in got] != [1, 1, 0] or any(REFUSED not in o or 'was for the loosened checks' not in o for _, o in got[:2]) or len(lines) != 2 or lines[1] != KEPT_LINE:
        return [f'checks loose: want a stop at gate files for each content of the lane, then the lane landed with both approvals kept, got {lines}, {got}']
    return []


def case_checks_no_ticket(script, base, only=None):
    """T-1298: finish --no-ticket asks main's own checks too. A green receipt of the lane's gate on the merged tree does not stand in for them, nor a
    green run of them for the lane's gate. A run of main's checks that tests nothing is no pass."""
    beside(script)
    fails = []
    for label, was, now, code, want in (
            ('gutted', 'grep -q good code.txt\n', 'echo fine\n', 'bad\n', "gate files: stopped: main's own checks refused the change to gate.sh"),
            ('own gate', 'grep -q good code.txt\n', 'exit 3\n', 'good\n', 'land: stopped: land gate red (exit 3)'),
            ('empty', 'echo Ran 0 tests in 0.1s\n', 'echo fine\n', 'bad\n', 'ran no tests with gate.sh as main has it'),
            ('waited', 'echo gate_lock: timeout after 5s\nexit 3\n', 'echo fine\n', 'good\n', 'gate files: stopped: the land gate waited 5 s for a slot and did not run')):
        if only not in (None, label):
            continue
        t = Fixture(base, script, 'checks-nt-' + label.replace(' ', '-'))
        t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n', '.sdlc/config': 'land_gate: bash gate.sh\ngate_files: gate.sh\n',
                                 'gate.sh': was, 'code.txt': 'good\n'})
        leaf, tree, _ = t.open('live', None, '--kind', 'integration')
        t.work(tree, {'gate.sh': now, 'code.txt': code, 'more.txt': 'x\n'})
        for at in (tree, t.top):  # the merged tree with the lane's gate; main's own tree
            subprocess.run([sys.executable, str(HERE / 'gate_lock.py'), 'run', '--slots', '0', '--receipt', str(t.dir / 'copy.json'), '--', 'bash', '-c', 'bash gate.sh'],
                           cwd=str(at), capture_output=True, text=True, timeout=60)
        main = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
        if rc != 1 or want not in o or t.g('rev-parse', 'main') != main or 'finish-checks' in t.g('worktree', 'list', '--porcelain'):
            fails.append(f'checks no-ticket {label}: want a stop with {want!r}, got {rc}: {o}')
    return fails


def killed_finish(t, leaf, hold):
    """Start finish on lane leaf, whose gate writes its pid to hold and sleeps, and stop this whole run in the middle of that gate."""
    p = subprocess.Popen([sys.executable, str(t.script), 'finish', leaf], cwd=str(t.top), env=dict(os.environ, **FIN_ENV), stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
    end = time.time() + 60
    while time.time() < end and p.poll() is None and not hold.read_text().strip():
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    if hold.read_text().strip():
        os.kill(int(hold.read_text()), signal.SIGKILL)  # the gate has a session of its own
    hold.unlink()


def case_once(script, base, only=None):
    """T-1303: finish runs the land gate once when only the ticket's records and lane_generated: files changed since, and says which run it relies
    on. The section close adds to the notes file counts as a record, also under work_root:; an edit of an older line there, a notes file that is new, gate_receipts: off, a run that printed nothing, a new land_gate:, a main that moved and a finish killed in
    the middle of the gate each run it again. only: one label, for a mutant."""
    beside(script)
    fails = []
    for label, want in (('records', 1), ('numbered', 1), ('notes', 1), ('work root', 1), ('notes edited', 2), ('notes new', 2), ('not generated', 2), ('off', 2), ('silent', 2), ('new gate', 2), ('main moved', 2), ('killed', 2)):
        if only not in (None, label):
            continue
        name = 'once-' + label.replace(' ', '-')
        note, hold = (base / f'{name}-{Path(script).parent.name}.{x}' for x in ('runs', 'hold'))
        gate = f'echo ran >> {note}; ' + ('' if label == 'silent' else 'echo ran; ') + f'[ ! -f {hold} ] || {{ echo $$ > {hold}; exec sleep 60; }}'
        work = 'docs/work' if label == 'work root' else '.sdlc'
        config = {'numbered': ('ticket_folders: numbered',), 'off': ('gate_receipts: off',), 'work root': ('work_root: docs/work', 'lane_generated: docs/work/ROADMAP.md')}.get(label, ())
        config += () if label == 'not generated' else ('lane_generated: .sdlc/roadmap.md',)
        old = {'notes': '.sdlc/notes.md', 'notes edited': '.sdlc/notes.md', 'work root': 'docs/work/NOTES.md'}.get(label)
        t, leaf, tree, b = finish_fixture(script, base, name, gate=gate, config=config, work=work, more={old: '# Notes\n\n## T-0009: old (2026-01-01)\n\n- note: x\n'} if old else ())
        if old or label == 'notes new':
            rd = order.records_dir(tree / work / '0001-fin')
            (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass') + '\n## Notes\n- note: src/a.py:1 a loose end\n')
        if label in ('new gate', 'main moved', 'notes edited'):
            t.write({'fin.txt': 'in the way\n'})  # the settle stops on it, after the first run
            rc, o = t.lanes('finish', leaf, env=FIN_ENV)
            (t.top / 'fin.txt').unlink()
            if rc != 1 or 'settle: stopped: ' not in o:
                return fails + [f'once {label}: the fixture must stop at settle, got {rc}: {o}']
        if label == 'killed':
            hold.write_text('')
            killed_finish(t, leaf, hold)
            if not t.ok('merge-base', '--is-ancestor', b, f'finish/{leaf}'):
                return fails + ['once killed: the fixture must leave the merge of a killed finish']
        if label == 'notes edited':
            integ = t.tree(leaf).parent / 'finish' / leaf / 'integration'
            t.commit('hand edit', {old: (integ / old).read_text().replace('note: x', 'note: y')}, cwd=integ)
        if label == 'new gate':
            t.write({'.sdlc/config': t.g('show', 'main:.sdlc/config').replace('land_gate: ', 'land_gate: true; ') + '\n'})
        if label == 'main moved':
            t.commit('main moved', {'other.txt': 'x\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        n = len(note.read_text().splitlines())
        said = re.findall(r"(?m)^settle: gate not run again: only the ticket's records changed since its green run at ([0-9a-f]{7}): .*, log (\S+)\)$", o)
        merge = t.g('log', '--merges', '--format=%H', '-1', '--grep=^Merge .*T-0001$', 'main')[:7]
        if rc or n != want or finish_state(t, b, leaf) != ('done', False, False, False):
            fails.append(f'once {label}: want the lane landed after {want} gate run(s), got {rc} and {n}: {o}')
        elif len(said) != 2 - want or said and (said[0][0] != merge or Path(said[0][1]).read_text() != 'ran\n'):
            fails.append(f'once {label}: want the line of the run it relies on only without a second one, got {said}: {o}')
        if (old or label == 'notes new') and 'a loose end' not in t.g('show', 'main:' + (old or '.sdlc/notes.md')):
            fails.append(f'once {label}: the fixture must have close add to the notes file')
    return fails


def case_once_checks(script, base):
    """T-1303: the extra run with main's gate files (T-1298) stays and counts for no normal run: a lane whose own gate printed is tested by main's
    gate and once by its own; one whose own gate printed nothing twice, although main's printed."""
    fails = []
    for label, tail, want in (('once-checks', 'echo ok\n', ['main', 'lane']), ('once-checks-silent', '', ['main', 'lane', 'lane'])):
        note = shlex.quote(str(base / f'{label}-{Path(script).parent.name}.runs'))
        t, leaf, tree, b, own, runs = own_fixture(script, base, label, {'gate.sh': f'echo lane >> {note}\n{tail}'}, 'gate_files: gate.sh', 'lane_generated: .sdlc/roadmap.md',
                                                  main={'gate.sh': f'echo main >> {note}\necho ok\n'})
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or runs() != want or "main's own checks pass" not in o:
            fails.append(f'{label}: want the runs {want}, got {rc}, {runs()}: {o}')
    return fails


def case_land_red(script, base, moved=(False, True), edit=True):
    """T-1288: of two lanes that pass alone and fail together the second does not land: main and the lane's work stay, and the stop says how to go
    on; the fixed lane then lands. moved: the first lane lands before the second starts (False), or after its merge passed (True); edit: with a
    hand edit in the finish tree."""
    beside(script)
    fails = []
    for late in moved:
        t, leaf, tree, b = finish_fixture(script, base, 'land-red', verdict=None, config=('write_areas: on',), body='\n- Files: `fin.txt`, `fin2.txt`\n',
                                          gate='! test -e fin2.txt || ! test -e two.txt || test -e fix.txt')
        two, ttwo, _ = t.open('two', None, '--kind', 'live')
        t.lanes('claim', two, 'two.txt')
        t.work(ttwo, {'two.txt': 'x\n'})
        t.g('add', '-A', cwd=tree)
        t.commit('rest', cwd=tree)
        judged, integ = judge(t, script, tree, b), t.tree(leaf).parent / 'finish' / leaf
        judged('verifier-L2')
        if late:
            t.sh([sys.executable, str(HERE / 'fanout.py'), 'land', b, '--ticket', 'T-0001', '--integration', f'finish/{leaf}', '--lanes-dir', str(integ), '--base',
                  'refs/heads/main', '--rewrite-refs', '--lane', 'solo', '--gate', 'test -e fin2.txt'], t.top, dict(os.environ, **FIN_ENV))
        rc, o = t.lanes('finish', two, '--no-ticket', env=FIN_ENV)
        if rc:
            return fails + [f'land red {late}: the first lane did not land: {o}']
        was = land_state(t, tree)
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        step = 'settle' if late else 'land'
        if rc != 1 or f'{step}: stopped: the merged code fails the land gate: red: ' not in o or 'main did not move' not in o or 'then rerun lanes.py finish' not in o \
                or not re.search(r'\((?:log|logs in) ', o) or land_state(t, tree) != was or finish_state(t, b, leaf)[:3] != ('claimed', True, True):
            return fails + [f'land red {late}: want a stop at {step} with main and the lane as they were, got {rc}: {o}']
        t.commit('fix', {'fix.txt': 'x\n'}, cwd=tree)
        t.lanes('claim', leaf, 'fix.txt')
        judged('verifier-L2-2', at='2')
        if late and edit:
            keep = integ / 'integration' / 'fin.txt'
            keep.write_text('by hand\n')
            rc, o = t.lanes('finish', leaf, env=FIN_ENV)
            if rc != 1 or 'has uncommitted changes and lacks the present' not in o or not keep.exists() or keep.read_text() != 'by hand\n':
                return fails + [f'land red edited: want an edit in the finish tree kept, got {rc}: {o}']
            keep.write_text('work\n')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if rc or finish_state(t, b, leaf) != ('done', False, False, False) or not t.ok('cat-file', '-e', 'main:fix.txt') or 'its merge starts again' not in o:
            fails.append(f'land red {late} fixed: want the fixed lane landed, got {rc}: {o}')
    return fails


# T-1302: one table per mutants_<n> case, written out whole: loosened.py does not count the rows of a sliced table
MUTANTS = (
    ('CLOSE-CHECK', "and force is not True else None" + '  # CLOSE-CHECK', 'and False else None  # CLOSE-CHECK', case_close_check, 'close check ignored',
     'without the shared check close deletes my.env (T-1262)'),
    ('CLOSE-LAST', 'stop = held()' + '  # CLOSE-LAST', 'stop = None  # CLOSE-LAST', case_close_carry, 'close carry: records reached',
     'without the last check a stopped close has already carried the records (T-1262)'),
    ('TOOL-FILES', 'if made.get(rel) == [st.st_size, st.st_mtime_ns]:' + '  # TOOL-FILES', 'if False:  # TOOL-FILES', case_close_check,
     'close check tools', 'without the tool record a lane_setup: file stops the close (T-1262)'),
    ('ASKED-PARENT', 'in_use(path, ancestors() if asked else ())' + ' or cwd_user(path)', 'in_use(path) or cwd_user(path)', case_close_check,
     'close check parent', 'without the ancestor test the shell that typed the close stops it (T-1262)'),
    ('FINISH-CHECK', 'held = None if force else tree_block(ctx, str(tree), asked=True)' + '  # FINISH-CHECK\n', 'held = None\n', case_finish_check,
     'finish check ticketed: a ref', 'without the early check a ticketed finish merges before it stops (T-1262)'),
    ('FINISH-CHECK-NT', 'held = None if force else tree_block(ctx, str(tree), asked=True)' + '  # FINISH-CHECK-NT', 'held = None', case_finish_check,
     'finish check no-ticket: a ref', 'without the early check finish --no-ticket merges before it stops (T-1262)'),
    ('IDENTITY', 'moved = identity_block(ctx, d, tip)' + '  # IDENTITY', 'moved = None  # IDENTITY', case_live_checkout, 'live close unique',
     'without the check the preview of a close passes a detached tree (T-1278)'),
    ('LIVE-HEAD', "if ref != f'refs/heads/{b}':" + '  # LIVE-HEAD', 'if False:  # LIVE-HEAD', case_live_checkout, 'live same',
     'without the symbolic HEAD test sweep takes a tree detached at the merged tip (T-1278)'),
    ('RECORD-PATH', "if rec.get('path') and not samepath(rec['path'], path):" + '  # RECORD-PATH', 'if False:  # RECORD-PATH', case_live_checkout,
     'live elsewhere', 'without the path test sweep takes a tree whose record belongs to another (T-1278)'),
    ('PATH-CLAIM', 'why = path_claims(ctx, path)' + '  # PATH-CLAIM', 'why = None  # PATH-CLAIM', case_live_checkout, 'live claimed',
     'without the claim test sweep takes a lane that holds a path claim (T-1278)'),
    ('CLOSE-IDENTITY', 'moved = identity_block(ctx, d, sha)' + '  # CLOSE-IDENTITY', 'moved = None  # CLOSE-IDENTITY', case_live_race,
     'a stopped removal changed a ref or carried', 'without the recheck a close has carried the records before it stops (T-1278)'),
    ('RECORD-SAME', "if rec != d['record']:" + '  # RECORD-SAME', 'if False:  # RECORD-SAME', case_live_race, 'live race sweep record',
     'without the comparison sweep takes a lane another owner took over (T-1278)'),
    ('CLOSE-DIRTY', "first_dirty(d['path']) if how != 'discarded' else (None, None)" + '  # CLOSE-DIRTY', '(None, None)  # CLOSE-DIRTY', case_live_race,
     'live race close typed', 'without the recheck close deletes an edit made since the inspection (T-1278)'),
    ('HEAD-HELD', "moved = ('in use', busy) if busy else identity_block(ctx, d, sha)" + '  # HEAD-HELD', 'moved = None  # HEAD-HELD', case_live_race,
     'live race close last', 'without the last look a detach right before the removal loses the tree (T-1278)'),
    ('CARRY-UNDO', 'undo_carry(saved)' + '  # CARRY-UNDO', 'pass  # CARRY-UNDO', case_carry_undo, 'carry undo close detach: the primary records changed',
     'without the undo a lane stopped at the last look leaves its records in the primary checkout (T-1283)'),
    ('REFUSED-UNDO', 'undo_carry(saved)' + '  # REFUSED-UNDO', 'pass  # REFUSED-UNDO', case_carry_undo,
     'carry undo sweep refused: the primary records changed', 'without the undo a removal git refuses leaves the records there (T-1283)'),
    ('FINISH-IDENTITY', 'moved = identity_block(ctx, d)' + '  # FINISH-IDENTITY\n', 'moved = None\n', case_live_finish, 'live finish ticketed',
     'without the check a ticketed finish commits off the branch (T-1278)'),
    ('FINISH-IDENTITY-NT', 'moved = identity_block(ctx, d)' + '  # FINISH-IDENTITY-NT', 'moved = None', case_live_finish, 'live finish no-ticket',
     'without the check finish --no-ticket commits off the branch (T-1278)'),
    ('HOST-OWNED', 'host = host_of(d0)' + '  # HOST-OWNED', 'host = None  # HOST-OWNED', case_host_owned,
     'host-owned tree listed', 'without the host-owned test sweep lists a Codex or agent-x tree'),
    ('HOST-STAY', 'if host:' + '  # HOST-STAY', 'if False:  # HOST-STAY', case_onboard_codex, 'codex app-owned',
     'without the host test open makes a second lane from an app-owned checkout (T-1254)'),
    ('ROOT-BLOCKED', 'why = root_blocked(ctx)' + '  # ROOT-BLOCKED', 'why = None  # ROOT-BLOCKED', case_onboard_codex, 'codex blocked root',
     'without the root test a blocked root is not reported (T-1254)'),
    ('PATH-BLOCKED', "why = wtroot.path_blocked(tree.parent, top) or wtroot.path_blocked(ctx.root, top)" + '  # PATH-BLOCKED', 'why = None  # PATH-BLOCKED', case_open_redirect, 'redirect parent open: something changed',
     'without the parent check open makes the lane in the sibling (T-1279)'),
    ('MOVE-PARENTS', "why = wtroot.path_blocked(dest.parent, ctx.top)" + '  # MOVE-PARENTS', 'why = None  # MOVE-PARENTS', case_moved_by, 'moved to link/x',
     'without the parent check a move follows a symlink (T-1279)'),
    ('DEST-REGISTERED', "if any(samepath(w['path'], dest) for w in ctx.wts):" + '  # DEST-REGISTERED', 'if False:  # DEST-REGISTERED', case_moved_by, 'moved to gone',
     'without it a move takes the path of a missing tree (T-1279)'),
    ('DEST-NESTED', "if inside:" + '  # DEST-NESTED', 'if False:  # DEST-NESTED', case_moved_by, 'moved to other/x',
     'without it a move nests a tree in another (T-1279)'),)
MUTANTS_2 = (
    ('REGISTERED', "if not w or not top or not samepath(top, path) or not samepath(os.path.join(path, common or ''), ctx.common):" + '  # REGISTERED', 'if False:  # REGISTERED', case_moved_by, 'moved by replaced',
     'without it a clone at a registered path is taken for the lane (T-1279)'),
    ('RECORD-WHOLE', "if not all(isinstance(rec.get(k), str) and rec[k] for k in ('lane', 'branch')) or rec.get('kind') not in KINDS:" + '  # RECORD-WHOLE', 'if False:  # RECORD-WHOLE', case_moved_by, 'moved by kindless',
     'without it a malformed record counts (T-1279)'),
    ('RECORD-MATCH', "if rec[k] != have:" + '  # RECORD-MATCH', 'if False:  # RECORD-MATCH', case_moved_by, 'moved by branched',
     'without it a record of another lane or branch counts (T-1279)'),
    ('MOVED-PATH', "if rec.get('path') and not samepath(rec['path'], real):" + '  # MOVED-PATH', 'if False:  # MOVED-PATH', case_moved_by, 'moved by copied',
     'without it a record copied from another tree counts (T-1279)'),
    ('RECORD-BASE', "if rec.get('base_sha') and not has_ref(ctx.top, f'{rec[\"base_sha\"]}^{{commit}}'):" + '  # RECORD-BASE', 'if False:  # RECORD-BASE', case_moved_by, 'moved by foreign',
     'without it a record from another repository counts (T-1279)'),
    ('MARKER-WHOLE', "if not whole or not rec['role']:" + '  # MARKER-WHOLE', 'if False:  # MARKER-WHOLE', case_moved_by, 'moved by tmp/notes-2147483645/w',
     'without it a malformed owner marker counts (T-1279)'),
    ('MARKER-PID', "if wtroot.RUNNER.match(folder.name) and folder.name.rsplit('-', 1)[1] != str(rec['pid']):" + '  # MARKER-PID', 'if False:  # MARKER-PID', case_moved_by, 'moved by tmp/builder-2147483644/w',
     'without it the marker of another run counts (T-1279)'),
    ('MARKER-REPO', "if run_ and not (isinstance(run_, str) and any(under(run_, x['path']) for x in ctx.wts)):" + '  # MARKER-REPO', 'if False:  # MARKER-REPO', case_moved_by, 'moved by tmp/T-2-builder/w',
     "without it the marker of another repository's run counts (T-1279)"),
    ('MARKER-LIVE', "if wtroot.live(rec):" + '  # MARKER-LIVE', 'if False:  # MARKER-LIVE', case_moved_by, 'moved by tmp/T-3-builder/w',
     'without it the tree of a live role moves (T-1279)'),
    ('OWNER-MATCH', 'if not same_owner(d, who, explicit, holder):' + '  # OWNER-MATCH', 'if False:  # OWNER-MATCH', case_onboard_claude,
     'codex on a claude ticket', 'without the owner match Codex reuses a Claude lane (T-1254)'),
    ('LANE-EXACT', 'diff = lane_differs(ctx, d, ask)' + '  # LANE-EXACT', 'diff = []  # LANE-EXACT', lambda s, b: case_open_identity(s, b, 'branch only'),
     'identity branch only', 'without the comparison a branch-only match is reused (T-1282)'),
    ('LANE-REFUSE', 'if diff:' + "\n                return done('blocked', f'a different", "if True:\n                return done('blocked', f'a different",
     lambda s, b: case_open_identity(s, b, 'repeat original'), 'identity repeat original', 'a blanket refusal fails the exact repeats (T-1282)'),
    ('LANE-TASK', "if ask['task'] not in known:" + '  # LANE-TASK', 'if False:  # LANE-TASK', lambda s, b: case_open_identity(s, b, 'task'), 'identity task',
     "without the task another task's path and branch name its lane (T-1282)"),
    ('LANE-PATH', "if ask['paths'] and not any(samepath(d['path'], p) for p in ask['paths']):" + '  # LANE-PATH', 'if False:  # LANE-PATH',
     lambda s, b: case_open_identity(s, b, 'path'), 'identity path probe', 'without the path test a lane elsewhere is reused (T-1282)'),
    ('INTO-FIRST', 'why = bad_target(ctx, into_)' + '  # INTO-FIRST', 'why = None  # INTO-FIRST', case_open_target,
     'target bad..ref open', 'without the target test a lane is registered into bad..ref (T-1282)'),
    ('NO-DOUBLE-ID', "and len(short) > len(tid) + 1:" + '  # NO-DOUBLE-ID', 'and False:  # NO-DOUBLE-ID', case_onboard_claude, 'double id',
     'without the strip the ticket id is doubled in the lane name (T-1254)'),
    ('PR-TARGET', "aimed = [x for x in here if x[1].get('ref') == target]" + '  # PR-TARGET', 'aimed = here  # PR-TARGET',
     case_retire_evidence, 'evidence other-base', 'without the target test a pull request merged elsewhere proves a landing (T-1254)'),
    ('PR-HEAD', "if not any(x[2].get('sha') == tip for x in aimed):" + '  # PR-HEAD', 'if False:  # PR-HEAD', case_retire_proof,
     'proof sweep stale-head', 'without the exact-head test a commit made after the merge goes with its lane (T-1281)'),
    ('PR-REPO', 'here = [x for x in pulls if name(x[1]).lower() in repos]' + '  # PR-REPO', 'here = pulls  # PR-REPO', case_retire_proof,
     'proof sweep other-repo', 'without the repository test a pull request of another repository proves a landing (T-1281)'),
    ('TARGET-ONE', 'return names if rem in remotes or len(names) < 2 else []' + '  # TARGET-ONE', 'return names  # TARGET-ONE', case_retire_proof,
     'proof untracked close other-repo', 'with several repositories and no upstream a merge in a fork proves a landing (T-1281)'),
    ('TARGET-REMOTE', 'use = [rem] if rem in remotes else remotes' + '  # TARGET-REMOTE', 'use = remotes  # TARGET-REMOTE', case_retire_proof,
     'proof sweep other-repo', 'with any remote as the target a merge in a fork proves a landing (T-1281)'),
    ('LIST-PROOF', 'if how in PROOF:' + '  # LIST-PROOF', "if how in (*PROOF, 'content'):  # LIST-PROOF", case_retire_proof,
     'proof list', 'with equal files counted list calls a lane closable that no command closes (T-1281)'),
    ('CONTENT-ONLY', "PROOF = ('ancestor', 'pr merged')" + '  # CONTENT-ONLY', "PROOF = ('ancestor', 'pr merged', 'content')  # CONTENT-ONLY",
     case_retire_proof, 'proof sweep mode', 'with equal files as proof a lost file mode retires the lane (T-1281)'),
    ('CLOSE-PROOF', 'gap = None if moved else proof_gap(ctx, sha, b, info)' + '  # CLOSE-PROOF', 'gap = None  # CLOSE-PROOF', case_retire_target,
     'carried a record', 'without the recheck a target rewound since the evaluation is found only after records are carried (T-1281)'),
    ('PROOF-HELD', 'gap = None if moved else proof_gap(ctx, sha, b, info, ask=False)' + '  # PROOF-HELD', 'gap = None  # PROOF-HELD', case_retire_target,
     'late: want', 'without the last look a target rewound right before the removal loses the tree (T-1281)'),)
MUTANTS_3 = (
    ('TARGET-MOVED', "if now != info['into_sha']:" + '  # TARGET-MOVED', 'if False:  # TARGET-MOVED', case_retire_target,
     'moved-pr: want', 'without the comparison a pull request retires a lane whose target moved since the evaluation (T-1281)'),
    ('BRANCH-PROOF', 'gap = proof_gap(ctx, sha, b, info, ask=False)' + '  # BRANCH-PROOF', 'gap = None  # BRANCH-PROOF', case_retire_target,
     'target close branch', 'without the recheck close deletes a branch its target no longer holds (T-1281)'),
    ('RETIRE-PROOF', 'gap = proof_gap(ctx, sha, b, info)' + '  # RETIRE-PROOF', 'gap = None  # RETIRE-PROOF', case_retire_target,
     'target sweep branch', 'without the recheck sweep deletes a branch its target no longer holds (T-1281)'),
    ('BRANCH-OPT-IN', "if retire['branch']:" + '  # BRANCH-OPT-IN', 'if True:  # BRANCH-OPT-IN', case_retire_apply,
     'changed without --delete-branches', 'without the opt-in sweep deletes branches (T-1254)'),
    ('BRANCH-TIP', "if out(top, 'rev-parse', '--verify', '-q', f'refs/heads/{b}') != sha:" + '  # BRANCH-TIP', 'if False:  # BRANCH-TIP',
     case_retire_branch, 'branch moved', 'without the tip test a moved branch is not told apart (T-1254)'),
    ('TICKET-BRANCH', "branch = str(m.get('branch') or '').strip() or None" + '  # TICKET-BRANCH', 'branch = None  # TICKET-BRANCH',
     case_onboard_claude, 'claude explicit branch', 'without the read the branch: a ticket names is ignored (T-1254)'),
    ('ACTIVE-CLAIM', 'why = unfinished(ctx, d, into)' + '  # ACTIVE-CLAIM', 'why = None  # ACTIVE-CLAIM', case_retire_evidence, 'evidence claimed',
     'without the status test sweep takes the lane of an open ticket (T-1254)'),
    ('OPEN-PR', "x.get('state') == 'open' for x in pulls or ()):" + '  # OPEN-PR', "x.get('state') == 'none' for x in pulls or ()):  # OPEN-PR",
     case_retire_evidence, 'evidence openpr', 'without the open test sweep takes a lane whose pull request is open (T-1254)'),
    ('USER-FILES', 'f, what, e = user_file(ctx, path, untracked=not asked)' + '  # USER-FILES', 'f, what, e = None, None, None  # USER-FILES', case_retire_apply,
     'apply ignored', 'without the ignored-file test the removal deletes my.env (T-1254)'),
    ('CWD-USER', 'pid = in_use(path, ancestors() if asked else ()) or ' + 'cwd_user(path)' + '  # CWD-USER', 'pid = in_use(path)  # CWD-USER', case_retire_apply, 'apply shell',
     'without the cwd test sweep takes a tree a process sits in (T-1254)'),
    ('LAST-CHECK', "blocked = retire_block(ctx, d, into, retire['lanes'])" + '  # LAST-CHECK', 'blocked = None  # LAST-CHECK', case_retire_race,
     'race inside the apply', 'without the last check a file written during the apply is lost (T-1254)'),
    ('NO-FORCE', "r = git(top, 'worktree', 'remove', d['path'])" + '  # NO-FORCE', "r = git(top, 'worktree', 'remove', '--force', d['path'])  # NO-FORCE",
     case_retire_race, 'race refused removal', 'a forced removal takes a file written after the last check (T-1254)'),
    ('NO-RENAMES', "d = git(cwd, 'diff', '--no-renames', '--name-only', '-z', mb, ref)" + '  # NO-RENAMES',
     "d = git(cwd, 'diff', '--name-only', '-z', mb, ref)" + '  # NO-RENAMES', case_rename, 'rename case closed',
     'the rename case closes without --no-renames'),
    ('DIFF-FAIL', "if m.returncode or d.returncode: " + "return 'cannot decide'", "if False: return 'cannot decide'", case_row5,
     'failed diff', 'a failed diff read as empty closes the row 5 case'),
    ('DIRTY-CHECK', "if dirty and not discard: " + "return '6'", "if False: return '6'", case_row6, 'dirty lane closed',
     'row 6 closes without the dirty check'),
    ('ABSENT-EQUAL', 'if a != b: return ' + "'not landed', p", 'if a and b and a != b: return ' + "'not landed', p",
     case_deleted, 'deleted-file case closed', 'the deleted-file case of row 11 closes'),
    ('ARCHIVE-ZERO', "r = git(top, 'update-ref', ref, tag, zero)" + '  # ARCHIVE-ZERO',
     "r = git(top, 'update-ref', ref, tag)" + '  # ARCHIVE-ZERO', case_archive_twice, 'left one ref',
     'two closes of one name on one date leave one ref'),
    ('ARCHIVE-STOP', "if r.returncode: return None, " + "f'cannot write {ref}", "if False: return None, f'cannot write {ref}",
     case_archive_clash, 'branch be deleted', 'a forced ref directory clash deletes the branch'),
    ('NAME-FIRST', 'refusal = name_refusal(ctx, b, tree)' + '  # NAME-FIRST',
     'tree.mkdir(parents=True, exist_ok=True); refusal = name_refusal(ctx, b, tree)' + '  # NAME-FIRST', case_c9,
     'left a directory', 'a C9 refusal leaves a directory'),
    ('DESC-COPY', "head = desc or '(no description)'" + '  # DESC-COPY', "head = '(no description)'" + '  # DESC-COPY',
     case_c13, 'lacks the description', 'the C13 tag message lacks the description'),
    ('READY-STALE', "stale = snapshot(d['path']) != ready_state(ctx.top, sha)" + '  # READY-STALE',
     'stale = False  # READY-STALE', case_ready, 'did not show stale', 'list --ready shows no stale row after an edit'),
    ('REALPATH', 'child, parent = os.path.realpath(str(child)), os.path.realpath(str(parent))' + '  # REALPATH',
     'child, parent = os.path.normpath(str(child)), os.path.normpath(str(parent))' + '  # REALPATH', case_c1_outside,
     'passed a symlinked path', 'C1 passes a symlinked path'),
    ('TICKETS-CSV', "+ [x.strip() for c in (csv or ()) for x in c.split(',')]:" + '  # TICKETS-CSV', ':' + '  # TICKETS-CSV',
     case_tickets_csv, 'tickets csv', '--tickets adds no ticket to the open'),
    ('HOST-GONE', "and landed_and_gone(top, o['path'], o['branch'], b):"
     + '  # HOST-GONE', 'and True:  # HOST-GONE', case_host_removed_unmerged, 'host removed unmerged',
     'without the ancestor test a removed host tree with unmerged work no longer holds the integration tree open'),
    ('LIVE-OPEN', "if kind == 'live':" + '  # LIVE-OPEN', 'if False:  # LIVE-OPEN', case_live_lane, 'open live:',
     'without the live branch of open_lane a live lane does not open'),
    ('MARKER-STAGED', "hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))" + '  # MARKER-STAGED',
     'hit = None  # MARKER-STAGED', case_finish_markers, 'staged marker committed',
     'without the staged marker guard finish --no-ticket commits a conflict marker in the lane'),
    ('STATUS-OVERLAP', "r['overlaps'] = {k: v for k, v in hits.items() if v}" + '  # STATUS-OVERLAP',
     "r['overlaps'] = {}" + '  # STATUS-OVERLAP', case_status, 'status overlap',
     'without the overlap column status names no lane sharing a changed path'),
    ('CLAIM-OWNER', "if mode == 'own' or h['mode'] != 'append':" + '  # CLAIM-OWNER', 'if False:  # CLAIM-OWNER',
     case_claims, 'claim owner', 'without the owner check a lane claims a path another open lane owns'),
    ('CLAIMS-READY', 'owned, append = claim_lines(ctx, lanes, d)' + '  # CLAIMS-READY', 'owned, append = [], []  # CLAIMS-READY',
     case_claims_check, 'claims ready', 'without the claims check ready pins a lane changing a path another lane owns'),
    ('MARKER-RANGE', 'hit = diff_markers(log)' + '  # MARKER-RANGE', 'hit = None  # MARKER-RANGE', case_finish_markers,
     'range marker landed', 'without the range marker guard a lane commit holding a conflict marker lands'),
    ('MARKER-T-STAGED', "hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))" + '  # MARKER-T-STAGED',
     'hit = None  # MARKER-T-STAGED', case_finish_markers_ticketed, 'ticketed staged marker committed',
     'without the staged marker guard a ticketed finish commits a conflict marker in the lane (T-1186)'),
    ('MARKER-T-RANGE', 'hit = diff_markers(log)' + '  # MARKER-T-RANGE', 'hit = None  # MARKER-T-RANGE',
     case_finish_markers_ticketed, 'ticketed range marker: want exit 1 naming c.txt',
     'without the range marker guard a ticketed lane merge holding a conflict marker lands (T-1186)'),
    ('STRAY-ROOT', "stray = stray_root(tree, into, folder / 'handoff.md')" + '  # STRAY-ROOT', 'stray = []  # STRAY-ROOT',
     case_finish_stray_root, 'stray root: want exit 1', 'without the scope guard finish commits and lands an unnamed .mcp.json'),
    ('STRAY-ROOT-NT', "stray = [] if allow_root else stray_root(tree, into, None)" + '  # STRAY-ROOT-NT',
     'stray = []  # STRAY-ROOT-NT', case_finish_no_ticket_stray, 'no-ticket stray root: want exit 1',
     'without the guard finish --no-ticket commits and lands an unnamed .mcp.json'),
    ('SKIPS-MOVE', "lines += move_main_skips(top, rootp, tree, [t for t in ids if LOCAL_ID.fullmatch(t)])" + '  # SKIPS-MOVE',
     'pass  # SKIPS-MOVE', case_open_skips, 'open skips: main still lists',
     'without the move open leaves the untracked skips.md that steps.py lane wrote in main (T-1015)'),
    ('REUSE-FINISH', 'if got:' + '  # REUSE-FINISH', 'if False:  # REUSE-FINISH', case_finish_receipt, 'finish receipt same: want exit 0',
     'ignoring the receipt runs the land gate again on the tested tree (T-1269)'),
    ('FLAKY-FINISH', "(f': {note}' if note else ''))" + '  # FLAKY-FINISH', "'')  # FLAKY-FINISH", case_finish_receipt,
     'finish receipt flaky: the flaky test is named', 'a land gate reused after a flaky test would read as a plain pass (T-1270)'),
    ('CHAIN-SKIP', "vskips = [kv for role, kv in tickets.skip_entries(sf.read_text(encoding='utf-8') if sf.is_file() else '') if role == 'verifier']"
     + '  # CHAIN-SKIP', 'vskips = []  # CHAIN-SKIP', case_finish_chain_skip, 'finish chain skip: want exit 0',
     'passing [] as the skip entries stops finish at verdict on a step that close lets through (T-1004)'),
)

AREA_MUTANTS = (  # T-1286
    ('AREA-ON', "if not ctx.cfg['write_areas'] or kind == 'integration':" + '  # AREA-ON', "if kind == 'integration':  # AREA-ON", case_area_off,
     'area off', 'without the setting test every repository gets the claims (T-1286)'),
    ('AREA-INSIDE', 'if g is None:' + '  # AREA-INSIDE', 'if False:  # AREA-INSIDE', lambda s, b: case_area_open(s, b, 'outside'),
     'area outside', 'without the test a path outside the repository is claimed (T-1286)'),
    ('AREA-SHARED', 'if is_shared(ctx, g):' + '  # AREA-SHARED', 'if False:  # AREA-SHARED', lambda s, b: case_area_open(s, b, 'shared'),
     'area shared', 'without shared_paths: two tickets cannot both list the changelog folder (T-1286)'),
    ('AREA-BROAD', 'if whole:' + '  # AREA-BROAD', 'if False:  # AREA-BROAD', lambda s, b: case_area_open(s, b, 'none'),
     'area broad', 'without it a whole folder is claimed with no warning (T-1286)'),
    ('AREA-WRITERS', "writers = [d for d in lanes if d['owner'] and d['exists'] and d['kind'] in WRITERS]" + '  # AREA-WRITERS',
     "writers = [d for d in lanes if d['owner'] and d['exists']]  # AREA-WRITERS", case_area_lists,
     'area writers', 'without the kinds an integration lane takes a writer place (T-1286)'),
    ('AREA-NESTED', "return g.split('/') + ([] if re.search(r'[*?]', g) else ['**'])" + '  # AREA-NESTED', "return g.split('/')  # AREA-NESTED", case_area_lists,
     'area globs', 'without it a folder does not hold the files below it (T-1286)'),
    ('AREA-BESIDE', "if mine.get(WHOLE) == 'own' or (d['tickets'] and not mine):" + '  # AREA-BESIDE', 'if False:  # AREA-BESIDE', case_area_alone,
     'area beside', 'without it a lane opens beside one that may write anything (T-1286)'),
    ('AREA-ALONE', "if area['want'].get(WHOLE) == 'own' and writers:" + '  # AREA-ALONE', 'if False:  # AREA-ALONE', case_area_alone,
     'area alone', 'without it a ticket with no list opens beside others (T-1286)'),
    ('AREA-MAX', "if len(writers) >= ctx.cfg['max_writers']:" + '  # AREA-MAX', 'if False:  # AREA-MAX', case_area_max,
     'area max', 'without it any number of writers opens (T-1286)'),
    ('AREA-READ', "if ctx.cfg['write_areas'] and p.exists() and read_json(p) is None:" + '  # AREA-READ', 'if False:  # AREA-READ', case_area_claim,
     'area unreadable', 'without it a broken claims.json reads as no claim (T-1286)'),
    ('AREA-FIRST', 'refused = area_refused(ctx, lanes, held_claims(ctx, lanes), area)' + '  # AREA-FIRST', 'refused = []  # AREA-FIRST', case_area_store,
     'before any ticket claim', 'without the first look --claim claims the ticket of a refused lane (T-1286)'),
    ('AREA-LOCK', 'refused = [taken] if taken else area_refused(ctx, lanes, claims, area)' + '  # AREA-LOCK', 'refused = []  # AREA-LOCK', lambda s, b: case_area_race(s, b, ('open',)),
     'area race open', 'without the look under the lock two opens at once own one file (T-1286)'),
    ('AREA-NAME', 'taken = name_refusal(ctx, branch, tree)' + '  # AREA-NAME', 'taken = None  # AREA-NAME',
     lambda s, b: case_area_race(s, b, ('name',)), 'area race name', "without the look an open that fails on the name takes back another session's lane (T-1286)"),
    ('AREA-STEER', 'area = write_area(ctx, kind, ids, rootp, sha) if steer else None' + '  # AREA-STEER',
     'area = write_area(ctx, kind, ids, rootp, sha)  # AREA-STEER', case_area_off, 'area off write_areas: on', 'without it fanout.py run is refused (T-1286)'),
    ('OPEN-STEER', 'area = write_area(ctx, kind, ids, rootp, base_sha) if steer else None' + '  # OPEN-STEER',
     'area = write_area(ctx, kind, ids, rootp, base_sha)  # OPEN-STEER', case_area_off, 'area off write_areas: on', 'without it fanout.py run claims (T-1286)'),
    ('CLAIM-SHARED', "want = {g: 'append' if append or (on and is_shared(ctx, g)) else 'own' for g in claim_globs(globs)}" + '  # CLAIM-SHARED',
     "want = {g: 'append' if append else 'own' for g in claim_globs(globs)}  # CLAIM-SHARED", case_area_claim, 'area claim shared',
     'without it a further claim owns a shared path (T-1286)'),
    ('AREA-ADD', 'undo_open(top, tree, branch, base_sha)' + '  # AREA-ADD', 'pass  # AREA-ADD', case_area_undo,
     'area undo failed add', 'without the undo a failed open leaves its tree and branch (T-1286)'),
    ('AREA-UNDO', 'undo_open(top, tree, branch, base_sha)' + '  # AREA-UNDO', 'pass  # AREA-UNDO', case_area_undo,
     'area undo write', 'without the undo a lane whose claim was not written stays (T-1286)'),
    ('AREA-UNCLAIM', "if r['rc'] and undo:" + '  # AREA-UNCLAIM', 'if False:  # AREA-UNCLAIM', case_area_undo,
     'area undo ticket', 'without it the ticket of a failed open stays claimed (T-1286)'),
    ('CLAIM-INSIDE', 'far = next((g for g in want if on and area_glob(ctx, g) is None), None)' + '  # CLAIM-INSIDE', 'far = None  # CLAIM-INSIDE', case_area_claim,
     'area claim outside', 'without it claim records a path outside the repository (T-1286)'),
    ('CLAIM-FRESH', 'ctx.refresh()' + '  # CLAIM-FRESH', 'pass  # CLAIM-FRESH', lambda s, b: case_area_race(s, b, ('claim',)),
     'area race claim', 'without the refresh a claim drops the claims of a lane opened since (T-1286)'),
    ('OWNERS-FRESH', 'ctx.refresh()' + '  # OWNERS-FRESH', 'pass  # OWNERS-FRESH', lambda s, b: case_area_race(s, b, ('owners',)),
     'area race owners', 'without the refresh owners drops the claims of a lane opened since (T-1286)'),
    ('AREA-SWEEP', "if not (ctx.cfg['write_areas'] and d['tickets']):" + '  # AREA-SWEEP', 'if True:  # AREA-SWEEP', case_area_sweep,
     'area sweep', 'without it no finished ticket lane is swept (T-1286)'),
    ('AREA-GLOBS', "met = [globs_meet(*x) for x in names] if ctx.cfg['write_areas'] else meets(ctx.top, names)" + '  # AREA-GLOBS', 'met = meets(ctx.top, names)  # AREA-GLOBS', lambda s, b: case_area_open(s, b, 'meets'),
     'area meets gen/a*', 'without it two wildcards that share a file both open (T-1286)'),
)


PIN_MUTANTS = (  # T-1287
    ('PIN-ON', "if not ctx.cfg['write_areas']:" + '  # PIN-ON', 'if False:  # PIN-ON', case_pin_review, 'pin review off',
     'without the setting test every verifier pins its lane (T-1287)'),
    ('PIN-MAIN', 'if d is None and samepath(ctx.current, ctx.top):' + '  # PIN-MAIN', 'if False:  # PIN-MAIN', case_pin_review, 'pin review main: want',
     'without it a verifier prepared from the main checkout has no pin (T-1287)'),
    ('PIN-KIND', "next((x for x in mine if x['kind'] != 'integration'), None)" + '  # PIN-KIND', 'mine[0] if mine else None  # PIN-KIND', case_pin_review,
     'pin review main: want', 'without the kind the integration tree is pinned for the lane (T-1287)'),
    ('PIN-FRESH', 'if not sha or ready_state(path, sha) != state:' + '  # PIN-FRESH', 'if True:  # PIN-FRESH', case_pin_review, 'pin review fresh',
     'without the comparison a pin the worker made is replaced (T-1287)'),
    ('PIN-STALE', 'if not sha or ready_state(path, sha) != state:' + '  # PIN-FRESH', 'if not sha:  # PIN-FRESH', case_pin_review, 'pin review main: want',
     'without the comparison a second verifier gets the first one\'s commit (T-1287)'),
    ('PIN-FINISH', "why = moved_since(d, (trel / slug).as_posix(), passes) if ctx.cfg['write_areas'] else None" + '  # PIN-FINISH', 'why = None  # PIN-FINISH',
     case_pin_finish, 'pin finish none', 'without the check finish lands work no verifier saw (T-1287)'),
    ('PIN-SETTING', "passes) if ctx.cfg['write_areas'] else None" + '  # PIN-FINISH', 'passes)  # PIN-FINISH', lambda s, b: case_finish_pass(s, b), 'finish pass: want exit 0',
     'without the setting test every finish needs a pinned commit (T-1287)'),
    ('PIN-NONE', 'if not sha:' + '  # PIN-NONE', 'if not sha: return None  # PIN-NONE\n    if False:', case_pin_finish, 'pin finish none',
     'without it a pass that names no commit lands (T-1287)'),
    ('PIN-SKIPPED', 'if not passes:' + '  # PIN-SKIPPED', 'if False:  # PIN-SKIPPED', case_pin_chain, 'pin chain skipped',
     'without it finish breaks on a chain ticket whose verifiers were all skipped (T-1287)'),
    ('PIN-READ', 'if r.returncode:' + '  # PIN-READ', 'if False:  # PIN-READ', case_pin_finish, 'pin finish unreadable',
     'without it a commit that is gone reads as no change (T-1287)'),
    ('PIN-OWN', 'and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]' + '  # PIN-OWN', ']  # PIN-OWN', case_pin_finish, 'pin finish own files',
     'without it the records written after the verdict stop the landing (T-1287)'),
    ('PIN-BESIDE', 'and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]' + '  # PIN-OWN', 'and not p.startswith(own)]  # PIN-OWN', case_pin_finish,
     'pin finish edit', 'without the names a source file in the ticket folder goes unseen (T-1287)'),
    ('PIN-NEWEST', "newest = max(passes, key=lambda p: str((read_json(Path(p).with_suffix('.attempt.json')) or {}).get('started_at') or ''))" + '  # PIN-NEWEST',
     'newest = passes[-1]  # PIN-NEWEST', case_pin_chain, 'pin chain older', 'without the order an older pass of a later step decides (T-1287)'),
)


LAND_MUTANTS = (  # T-1288
    ('PATHS-MAIN', "for x in (d['into'] or ctx.main, ctx.main)) if r]" + '  # PATHS-MAIN', "for x in (d['into'] or ctx.main,)) if r]  # PATHS-MAIN",
     lambda s, b: case_land_paths(s, b, ('stack',)), 'land paths stacked merge', 'without main a lane into another branch owns what main brought (T-1288)'),
    ('PATHS-UPSTREAM', "refs += [r for r in (up or '').split() if has_ref(top, r)]" + '  # PATHS-UPSTREAM', 'pass  # PATHS-UPSTREAM',
     lambda s, b: case_land_paths(s, b, ('main',)), 'land paths upstream', 'without it a lane that took origin/main owns its files (T-1288)'),
    ('PATHS-LANDED', "if git(top, 'merge-base', '--is-ancestor', tips[0], ref).returncode == 0:" + '  # PATHS-LANDED', 'if False:  # PATHS-LANDED',
     lambda s, b: case_land_paths(s, b, ('merge',)), 'land paths landed', 'without it a landed open lane shows no files (T-1288)'),
    ('PATHS-OPENED', "if d['base_sha'] and git(top, 'merge-base', '--is-ancestor', d['base_sha'], tips[0]).returncode == 0:" + '  # PATHS-OPENED', 'if False:  # PATHS-OPENED',
     lambda s, b: case_land_paths(s, b, ('main',)), 'land paths rewritten main', 'without it a lane owns the commit it was opened on (T-1288)'),
    ('PATHS-MERGING', "merging = out(d['path'], 'rev-parse', '--verify', '-q', 'MERGE_HEAD') if d['exists'] else None" + '  # PATHS-MERGING', 'merging = None  # PATHS-MERGING',
     lambda s, b: case_land_paths(s, b, ('merge',)), 'land paths open merge', 'without it a merge not committed yet counts as the lane\'s work (T-1288)'),
    ('PATHS-SEVERAL', 'if mine.get(p) != (main.get(p) if len(new) > 1 else new.pop() if new else old.get(p)):' + '  # PATHS-SEVERAL', 'if mine.get(p) not in [x.get(p) for x in was]:  # PATHS-SEVERAL',
     lambda s, b: case_land_paths(s, b, ('stack',)), 'land paths several', 'without the older version a change the lane took back goes unseen (T-1288)'),
    ('LAND-SETTING', "loose = unclaimed(ctx, lanes, d, folder) if ctx.cfg['write_areas'] else []" + '  # LAND-SETTING', 'loose = unclaimed(ctx, lanes, d, folder)  # LAND-SETTING',
     lambda s, b: beside(s) or case_claims_check(s, b), 'claims finish: once released', 'without the setting test every lane needs claims (T-1288)'),
    ('LAND-CLAIM', 'if loose:' + '  # LAND-CLAIM', 'if False:  # LAND-CLAIM', case_land_claim, 'land claim: want', 'without it a file nobody claimed lands (T-1288)'),
    ('LAND-GENERATED', "mine += [g for g in map(claim_path, ctx.cfg['lane_generated']) if g]" + '  # LAND-GENERATED', 'pass  # LAND-GENERATED', case_land_claim,
     'land claim: want', 'without it a generated file needs a claim (T-1288)'),
    ('LAND-RECORDS', 'and not (own and p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):])))' + '  # LAND-RECORDS', ')  # LAND-RECORDS', case_land_claim,
     'land claim: want', 'without it the ticket\'s records need a claim (T-1288)'),
    ('LAND-KIND', "if d['kind'] not in WRITERS:" + '  # LAND-KIND', 'if False:  # LAND-KIND', case_land_claims, 'land alone wave', 'without it an integration lane needs claims (T-1288)'),
    ('LAND-ALONE', "if not mine and d['tickets']:" + '  # LAND-ALONE', 'if False:  # LAND-ALONE', case_land_claims, 'land alone T-0001',
     'without it a lane that ran alone is stopped (T-1288)'),
    ('LAND-LISTED', "if not mine and d['tickets']:" + '  # LAND-ALONE', "if not mine and d['tickets']: return []  # LAND-ALONE\n    if False:", case_land_claims,
     'land alone T-0002', 'without the list a lane that gave up its claims lands anything (T-1288)'),
    ('LAND-NONE', "return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate" + '  # LAND-NONE', 'return gate  # LAND-NONE',
     lambda s, b: case_land_gate(s, b, 'ticket'), 'land gate none', 'without it `none` runs as a command (T-1288)'),
    ('LAND-NONE-OFF', "return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate" + '  # LAND-NONE', "return None if (gate or '').lower() == 'none' else gate  # LAND-NONE",
     case_land_claims, 'land off: without the setting land_gate', 'without the setting test `none` changes meaning for every repository (T-1288)'),
    ('LAND-REQUIRED', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LAND-REQUIRED', 'if True:  # LAND-REQUIRED',
     lambda s, b: case_land_gate(s, b, 'ticket'), 'land gate missing', 'without it a lane lands with nothing tested and nothing said (T-1288)'),
    ('LAND-OPTIONAL', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LAND-REQUIRED', 'if nothing_left(ctx, d):  # LAND-REQUIRED', case_land_claims,
     'land off: without the setting no gate', 'without the setting test every repository needs a gate (T-1288)'),
    ('LAND-FRESH', "if ctx.cfg['write_areas'] and has_ref(top, f'refs/heads/{integ}'):" + '  # LAND-FRESH', 'if False:  # LAND-FRESH',
     lambda s, b: case_land_red(s, b, (True,), False), 'land red True fixed', 'without it a lane fixed after a red settle never lands (T-1288)'),
    ('LAND-EDITED', "if wt and out(wt, 'status', '--porcelain', '--untracked-files=no'):" + '  # LAND-EDITED', 'if False:  # LAND-EDITED',
     lambda s, b: case_land_red(s, b, (True,)), 'land red edited', 'without it an edit made in the finish tree is lost (T-1288)'),
    ('LAND-RED', "return stop('land', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))" + '  # LAND-RED', "return stop('land', script_why(r))  # LAND-RED",
     lambda s, b: case_land_red(s, b, (False,)), 'land red False: want a stop at land', 'without it the stop does not say how to go on (T-1288)'),
    ('SETTLE-RED', "return stop('settle', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))" + '  # SETTLE-RED', "return stop('settle', script_why(r))  # SETTLE-RED",
     lambda s, b: case_land_red(s, b, (True,)), 'land red True: want a stop at settle', 'without it the stop is a git bisect line (T-1288)'),
)


LOOSE_MUTANTS = (  # T-1297
    ('LOOSE-ON', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LOOSE-ON', 'if nothing_left(ctx, d):  # LOOSE-ON', lambda s, b: beside(s) or case_finish_pass(s, b),
     'finish pass', 'without the setting test every repository needs the section (T-1297)'),
    ('LOOSE-LEFT', "if not ctx.cfg['write_areas'] or nothing_left(ctx, d):" + '  # LOOSE-ON', "if not ctx.cfg['write_areas']:  # LOOSE-ON", case_loosened_gate,
     'loosened by hand', 'without it a rerun after the merge drops the approval (T-1297)'),
    ('LOOSE-SILENT', 'if silent:' + '  # LOOSE-SILENT', 'told = {p: x or [] for p, x in told.items()}\n    if False:  # LOOSE-SILENT', case_loosened, 'loosened no section',
     'without it a report that says nothing passes for None (T-1297)'),
    ('LOOSE-TOLD', "for got in told.values() for x in got]" + '  # LOOSE-TOLD', 'for x in ()]  # LOOSE-TOLD', case_loosened, 'loosened listed',
     'without it what the verifier found goes unsaid (T-1297)'),
    ('LOOSE-SIGNS', "lines += [x for _, x in loosened.signs(ctx.top, base, snapshot(d['path'])[1])]" + '  # LOOSE-SIGNS', 'pass  # LOOSE-SIGNS', case_loosened, 'loosened listed',
     'without it a sign the verifier missed lands (T-1297)'),
    ('LOOSE-OPEN', "snapshot(d['path'])[1])]" + '  # LOOSE-SIGNS', "f'refs/heads/{d[\"branch\"]}')]  # LOOSE-SIGNS", case_loosened, 'loosened listed',
     'without the snapshot a test removed but not committed goes unseen (T-1297)'),
    ('LOOSE-STEPS', "told = {p: results.loosened_checks(p)" + ' for p in passes}', 'told = {p: results.loosened_checks(p) for p in passes[-1:]}', case_loosened_not,
     'loosened steps', 'without it only the last step of a chain ticket is read (T-1297)'),
    ('LOOSE-READ', 'except (LaneError, ValueError, OSError) as e:' + '  # LOOSE-READ', 'except ZeroDivisionError as e:  # LOOSE-READ', case_loosened_not,
     'loosened unread', 'without it a lane git cannot compare ends in a traceback (T-1297)'),
    ('LOOSE-STOP', 'if lines and not approved:' + '  # LOOSE-STOP', 'if False:  # LOOSE-STOP', case_loosened, 'loosened listed', 'without it nobody is asked (T-1297)'),
    ('LOOSE-WHO', 'if not dispatch.APPROVAL_RE.match(a.approved):' + '  # LOOSE-WHO', 'if False:  # LOOSE-WHO', case_loosened, "loosened approved 'yes'",
     'without it an approval names nobody (T-1297)'),
    ('LOOSE-TICKET', 'if a.no_ticket:' + '  # LOOSE-TICKET', 'if False:  # LOOSE-TICKET', case_loosened, 'loosened approved without a ticket',
     'without it an approval is taken and kept nowhere (T-1297)'),
)


CHECKS_MUTANTS = (  # T-1298
    ('CHECKS-FIRST', "if not held[0] and not (held[1] and held[2]):" + '  # CHECKS-AGAIN', 'if False:  # CHECKS-AGAIN', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red',
     'without the first run a gutted gate script lands (T-1298)'),
    ('CHECKS-AGAIN', "if not held[0] and not (held[1] and held[2]):" + '  # CHECKS-AGAIN', 'if not held[0]:  # CHECKS-AGAIN', case_checks_pass, 'checks pass',
     'without it a rerun after the land pays for the first run again (T-1298)'),
    ('CHECKS-UNION', ", union=tickets.merge_union_globs(tree / '.sdlc'))" + '  # CHECKS-UNION', ')  # CHECKS-UNION', case_checks_pass, 'checks pass',
     'without it a merge the land can make stops here (T-1298)'),
    ('CHECKS-CONFLICT', "if m not in (None, 'up to date'):" + '  # CHECKS-CONFLICT', 'if False:  # CHECKS-CONFLICT', case_checks_both, 'checks conflict',
     'without it a half merge is judged (T-1298)'),
    ('CHECKS-WAITED', 'if waited:' + '  # CHECKS-WAITED', 'if False:  # CHECKS-WAITED', lambda s, b: case_checks_no_ticket(s, b, 'waited'), 'checks no-ticket waited',
     'without it a run that never started counts as a refusal (T-1298)'),
    ('CHECKS-STATE', "seen = shown.is_file() and shown.read_text(encoding='utf-8') == state" + '  # CHECKS-STATE', 'seen = shown.is_file()  # CHECKS-STATE', case_checks_loose, 'checks loose',
     'without it an approval covers a later change of the lane (T-1298)'),
    ('CHECKS-IN-PLACE', 'if porcelain(tree):' + '  # CHECKS-IN-PLACE', 'if False:  # CHECKS-IN-PLACE', case_checks_direct, 'checks in place',
     'without it a ticket with its records in its folder loses the approval (T-1298)'),
    ('CHECKS-LOG', "shutil.rmtree(str(ctx.root / 'finish-checks' / name), ignore_errors=True)" + '  # CHECKS-LOG', 'pass  # CHECKS-LOG', case_checks_approved, 'checks approved',
     'without it the log of an approved refusal stays for good (T-1298)'),
    ('CHECKS-LEFT', 'drop()' + '  # CHECKS-LEFT', 'pass  # CHECKS-LEFT', lambda s, b: case_checks_refuse(s, b, ('killed',)), 'checks refuse killed', 'without it a finish killed in that run blocks every later one (T-1298)'),
    ('CHECKS-LOCKED', "git(top, 'worktree', 'remove', '--force', '--force'," + ' str(tree))', "git(top, 'worktree', 'remove', '--force', str(tree))", lambda s, b: case_checks_refuse(s, b, ('lost',)), 'checks refuse lost',
     'without it a finish killed while git makes the tree blocks every later one (T-1298)'),
    ('CHECKS-DROP', 'drop()' + '  # CHECKS-DROP', 'pass  # CHECKS-DROP', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red', 'without it the throwaway tree stays (T-1298)'),
    ('CHECKS-MAIN', "r = git(tree, '--literal-pathspecs', 'checkout', base, '--', *files)" + '  # CHECKS-MAIN', '# CHECKS-MAIN', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red',
     "without main's files the lane's own gate judges twice (T-1298)"),
    ('CHECKS-DELETED', "'--diff-filter=a'" + ', base', "'--diff-filter=ad', base", case_checks_pass, 'checks pass', 'without it a deleted gate file stays gone (T-1298)'),
    ('CHECKS-ADDED', "'--diff-filter=a'" + ', base', "'--diff-filter=d', base", case_checks_pass, 'checks pass', 'without it a file only the lane has counts as changed (T-1298)'),
    ('CHECKS-NONE', 'if not files:' + '  # CHECKS-NONE', 'if False:  # CHECKS-NONE', case_checks_none, 'checks none', 'without it every lane pays for a second gate (T-1298)'),
    ('CHECKS-STOP', 'if not approved or others:' + '  # CHECKS-STOP', 'if False:  # CHECKS-STOP', lambda s, b: case_checks_refuse(s, b, ()), 'checks refuse red', 'without it a red run stops nothing (T-1298)'),
    ('CHECKS-LIFT', 'if not approved or others:' + '  # CHECKS-STOP', 'if True:  # CHECKS-STOP', case_checks_direct, 'checks direct',
     'without it an approval needs a second asking (T-1298)'),
    ('CHECKS-UNSEEN', 'if not approved or others:' + '  # CHECKS-STOP', 'if not approved:  # CHECKS-STOP', case_checks_loose, 'checks loose',
     'without it an approval for a lost test also lifts a refusal nobody was shown (T-1298)'),
    ('CHECKS-SEEN', 'if not (approved and seen):' + '  # CHECKS-SEEN', 'if True:  # CHECKS-SEEN', case_checks_loose, 'checks loose', 'without it a lane with a loosened check never lands (T-1298)'),
    ('CHECKS-KEEP', "[*others, f\"{GATE_FILES}{names}: {into}'s own checks refused the change\"]", 'others', case_checks_approved, 'checks approved',
     'without it the Outcome does not say who approved (T-1298)'),
    ('CHECKS-STALE', 'loosened.keep(skips, approved, others)' + '  # CHECKS-STALE', 'pass  # CHECKS-STALE', case_checks_direct, 'checks stale',
     'without it the Outcome keeps an approval nobody needed (T-1298)'),
    ('CHECKS-NT', "why = main_checks(ctx, d, out(scratch, 'rev-parse', 'HEAD'), None, say)" + '  # CHECKS-NT', 'why = None  # CHECKS-NT', lambda s, b: case_checks_no_ticket(s, b, 'gutted'),
     'checks no-ticket gutted', 'without it a lane with no ticket lands a gutted gate (T-1298)'),
    ('CHECKS-EMPTY', 'empty, rc = fanout.gate_decision(rc, text, gate)' + '  # CHECKS-EMPTY', 'empty = False  # CHECKS-EMPTY', lambda s, b: case_checks_no_ticket(s, b, 'empty'), 'checks no-ticket empty',
     "without it main's checks pass by testing nothing (T-1298)"),
)


FIN_ENV = {'SDLC_GATE_SLOTS': '0'}  # the land gate runs bare: no machine-wide gate queue in a selftest
FIN_VERDICT = '<!-- role=verifier level=L2 model=opus effort=high -->\n## Verdict\n{}\n\n## Evidence\nran\n'


ONCE_MUTANTS = (
    ('ONCE-RECEIPT', "gate, '--receipt'] if gate else []" + '  # ONCE-RECEIPT', 'gate] if gate else []  # ONCE-RECEIPT', lambda s, b: case_once(s, b, 'records'), 'once records',
     'without a receipt of the first run the gate runs twice (T-1303)'),
    ('ONCE-OPEN', "for n in (slug, f'.{slug}')]" + '  # ONCE-FOLDER', "for n in (f'.{slug}',)]  # ONCE-FOLDER", lambda s, b: case_once(s, b, 'records'), 'once records',
     'without the folder of the ticket its close runs the gate again (T-1303)'),
    ('ONCE-CLOSED', "for n in (slug, f'.{slug}')]" + '  # ONCE-FOLDER', 'for n in (slug,)]  # ONCE-FOLDER', lambda s, b: case_once(s, b, 'numbered'), 'once numbered',
     'without the closed name a renamed folder runs the gate again (T-1303)'),
    ('ONCE-GENERATED', "own += [f':(top,glob){g}' for g in ctx.cfg['lane_generated']]" + '  # ONCE-GENERATED', 'pass  # ONCE-GENERATED', lambda s, b: case_once(s, b, 'records'),
     'once records', 'without lane_generated: the roadmap runs the gate again (T-1303)'),
    ('ONCE-NOTES', " + ['--notes-of', tid]" + '  # ONCE-NOTES', '  # ONCE-NOTES', lambda s, b: case_once(s, b, 'notes'), 'once notes',
     'without it a verifier note that close files runs the gate again (T-1303)'),
    ('ONCE-SAID', "for line in re.findall(r'(?m)^gate not run again: .*$', r.stdout):" + '  # ONCE-SAID', 'for line in ():  # ONCE-SAID', lambda s, b: case_once(s, b, 'records'),
     'want the line of the run', 'without it finish does not name the run it relies on (T-1303)'),
)


def finish_fixture(script, base, label, verdict='pass', gate=None, size='L2', config=(), body='', more=(), work='.sdlc'):
    """A repo tracking .sdlc/ (not .sdlc/runtime/) with claimed ticket T-0001 (size L2, or size) and a solo lane on it: one
    commit, one uncommitted file and a verifier result with the given verdict in the lane's records dir. size L4 makes
    it a chain ticket, which fanout.py land merges as a full lane (T-1002). config, body and more add config lines, handoff text
    and files; work is the folder of the tickets, which config must name."""
    t = Fixture(base, script, label)
    files = {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
             f'{work}/0001-fin/handoff.md': '---\nid: T-0001\ntitle: "Finish me"\ntype: feature\nstatus: claimed\nsize: ' + size + '\n'
                                          'priority: P2\ndepends: []\ncreated: 2026-10-15\nclaimed_by: claude 2026-10-15\n---\n\n'
                                          '## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n' + body, **dict(more)}
    if gate or config:
        files['.sdlc/config'] = '\n'.join(([f'land_gate: {gate}'] if gate else []) + list(config)) + '\n'
    t.commit('track .sdlc', files)
    leaf, tree, b = t.open('fin', 'T-0001', '--kind', 'solo')
    t.g('add', '-A')
    t.commit('claim T-0001')  # open wrote branch: and worktree: into the ticket in main
    t.work(tree, {'fin.txt': 'work\n'})
    t.write({'fin2.txt': 'more\n'}, cwd=tree)
    if verdict:  # None: no result yet (a case prepares its own verifier dispatch)
        rd = order.records_dir(tree / work / '0001-fin', create=True)
        (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format(verdict))
    return t, leaf, tree, b


def finish_state(t, b, leaf):
    """(ticket status in main, lane tree exists, lane branch exists, finish branch exists)."""
    meta = next((m for _, m in tickets.load(tickets.ticket_dir(t.top / '.sdlc')) if m.get('id') == 'T-0001'), {})
    return (meta.get('status'), t.tree(leaf).exists(), t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'),
            t.ok('rev-parse', '--verify', '-q', f'refs/heads/finish/{leaf}'))


def origin_has(t, ref):
    return subprocess.run(['git', '--git-dir', str(t.dir / 'origin.git'), 'rev-parse', '--verify', '-q', ref],
                          capture_output=True, text=True).stdout.strip()


def case_finish_pass(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-pass', gate='test -e fin2.txt')
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 else [f'finish pass: want exit 0, got {rc}: {o}']
    for want in ('record: nothing pending', 'verdict: pass (verifier-L2.md)', 'commit: ', 'land: merged ', '(gate: test -e fin2.txt)',
                 'settle: main at ', 'close: skipped (T-0001 is done in main)', 'backup: pushing main to origin refs/heads/backup-main in the background',
                 f'lane: closed {leaf} (ancestor)', f'finish: {leaf} done'):
        if want not in o:
            fails.append(f'finish pass: no {want!r} line: {o}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish pass: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if not (t.ok('cat-file', '-e', 'main:fin.txt') and t.ok('cat-file', '-e', 'main:fin2.txt')):
        fails.append('finish pass: main lacks the lane work (fin.txt and the committed fin2.txt)')
    if wait_origin(t, 'refs/heads/backup-main') != t.g('rev-parse', 'main'):
        fails.append('finish pass: --backup did not push main to origin backup-main')
    if t.g('status', '--porcelain'):
        fails.append(f'finish pass: main is left dirty: {t.g("status", "--porcelain")}')
    rc2, o2 = t.lanes('finish', leaf, env=FIN_ENV)
    if rc2 or 'already finished' not in o2:
        fails.append(f'finish pass: a rerun after the finish wants exit 0 and already finished, got {rc2}: {o2}')
    return fails


def case_finish_resume(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-resume')
    t.commit('rest', {'fin2.txt': 'more\n'}, cwd=tree)
    tip = t.g('rev-parse', f'refs/heads/{b}')
    t.merge(b)  # the simulated stop: the lane is merged into main, the ticket is not closed, the lane is not removed
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 else [f'finish resume: want exit 0, got {rc}: {o}']
    for want in ('commit: clean', f'land: skipped ({b} is in main)', f'settle: skipped (no finish/{leaf})', 'close: T-0001 done',
                 'backup: none (no --backup)', f'lane: closed {leaf} (ancestor)'):
        if want not in o:
            fails.append(f'finish resume: no {want!r} line: {o}')
    merges = [l for l in t.g('log', '--merges', '--format=%P', 'main').splitlines() if tip in l.split()[1:]]
    if len(merges) != 1:
        fails.append(f'finish resume: want one merge of the lane tip in main, got {len(merges)}')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish resume: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if origin_has(t, 'refs/heads/backup-main'):
        fails.append('finish resume: pushed with no --backup')
    return fails


def case_finish_fail(script, base):
    t, leaf, tree, b = finish_fixture(script, base, 'finish-fail', verdict='fail')
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 1 and 'verdict: stopped: fail (verifier-L2.md); nothing merged' in o else \
        [f'finish fail: want exit 1 and verdict: stopped: fail, got {rc}: {o}']
    if any(f'{s}:' in o for s in ('commit', 'land', 'settle', 'close', 'backup')):
        fails.append(f'finish fail: a step after the verdict ran: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')) != (main0, tip0):
        fails.append('finish fail: main or the lane branch moved')
    if finish_state(t, b, leaf) != ('claimed', True, True, False) or not (tree / 'fin2.txt').is_file():
        fails.append(f'finish fail: want the ticket claimed and the lane whole, got {finish_state(t, b, leaf)}')
    return fails


CRIT = 'pass\n\n## Criteria\n- #1 fin.txt exists: {}. Evidence: test -f fin.txt'  # a FIN_VERDICT body: Verdict pass, one criterion


def case_finish_contradicted(script, base):
    """T-1228: a newest verifier result with Verdict pass beside a failed criterion stops finish before any commit, with
    main unmoved and the lane open; the same result with that criterion passing lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-contra', verdict=CRIT.format('fail'))
    main0, tip0 = t.g('rev-parse', 'main'), t.g('rev-parse', f'refs/heads/{b}')
    fails = []
    rows = json.loads(t.lanes('list', '--json')[1])
    if [r['verdict'] for r in rows if r['ticket'] == 'T-0001'] != ['invalid']:
        fails.append(f'finish contradicted: want list to show verdict invalid, got {rows}')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc != 1 or 'verdict: stopped: invalid (verifier-L2.md); nothing merged' not in o or 'commit:' in o:
        fails.append(f'finish contradicted: want exit 1 at verdict: stopped: invalid, got {rc}: {o}')
    if (t.g('rev-parse', 'main'), t.g('rev-parse', '-q', f'refs/heads/{b}')) != (main0, tip0):
        fails.append('finish contradicted: main or the lane branch moved')
    if finish_state(t, b, leaf) != ('claimed', True, True, False) or not (tree / 'fin2.txt').is_file():
        fails.append(f'finish contradicted: want the ticket claimed and the lane whole, got {finish_state(t, b, leaf)}')
    if fails:
        return fails
    (order.records_dir(tree / '.sdlc' / '0001-fin') / 'verifier-L2.md').write_text(FIN_VERDICT.format(CRIT.format('pass')))
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc or 'verdict: pass (verifier-L2.md)' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish contradicted: with the criterion passing want exit 0 and the lane closed, got {rc}: {o}')
    return fails


def case_finish_no_ticket_contradicted(script, base):
    """T-1228: finish --no-ticket on a hash_bound: lane refuses a verifier transcript whose pass its Criteria contradict,
    in the final message or in the file that message names, and lands on a valid one."""
    t = Fixture(base, script, 'fin-nt-contra')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'land_gate: test -e gen/x.json\nhash_bound: gen/*\n'})
    leaf, tree, b = t.open('gen', None, '--kind', 'integration')
    t.work(tree, {'gen/x.json': '{}\n'})
    head, env, fails = t.g('rev-parse', 'main'), dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects')), []
    named = t.dir / 'named-verifier.md'
    named.write_text(FIN_VERDICT.format(CRIT.format('fail')))
    agent_transcript(base, 'ag-contra', FIN_VERDICT.format(CRIT.format('fail')))
    agent_transcript(base, 'ag-named', f'verifier pass {named}')
    agent_transcript(base, 'ag-valid', FIN_VERDICT.format(CRIT.format('pass')))
    for agent in ('ag-contra', 'ag-named'):
        rc, o = t.lanes('finish', leaf, '--no-ticket', '--verifier-agent-id', agent, env=env)
        if rc != 1 or 'verdict: stopped: invalid (hash_bound paths gen/x.json); nothing merged' not in o:
            fails.append(f'finish --no-ticket {agent}: want exit 1 at verdict: stopped: invalid, got {rc}: {o}')
        if t.g('rev-parse', 'main') != head or not tree.is_dir():
            return fails + [f'finish --no-ticket {agent}: main moved or the lane was closed']
    rc, o = t.lanes('finish', leaf, '--no-ticket', '--verifier-agent-id', 'ag-valid', env=env)
    if rc or 'verdict: pass (agent ag-valid' not in o or tree.exists():
        fails.append(f'finish --no-ticket ag-valid: want exit 0 and the lane closed, got {rc}: {o}')
    return fails


def case_finish_chain(script, base):
    """T-1002: a chain task (step-1/ and step-2/ in its records dir, no ticket-level verifier result) finishes when
    each step's newest verifier passes, and stops at verdict, naming the step, when one step's newest verifier fails."""
    fails = []
    for label, step2, want_rc in (('finish-chain', ('fail', 'pass'), 0), ('finish-chain-fail', ('pass', 'fail'), 1)):
        t, leaf, tree, b = finish_fixture(script, base, label, verdict=None, size='L4')
        rd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True)
        for n, verdicts in ((1, ('pass',)), (2, step2)):
            (rd / f'step-{n}').mkdir()
            for i, v in enumerate(verdicts):  # the second write is the newer attempt (verifier-L2-2.md)
                f = rd / f'step-{n}' / ('verifier-L2.md' if i == 0 else f'verifier-L2-{i + 1}.md')
                f.write_text(FIN_VERDICT.format(v))
                os.utime(f, (1_700_000_000 + i, 1_700_000_000 + i))
        main0 = t.g('rev-parse', 'main')
        rc, o = t.lanes('finish', leaf, env=FIN_ENV)
        if want_rc == 0:
            if rc or 'verdict: pass (step-1/verifier-L2.md, step-2/verifier-L2-2.md)' not in o \
                    or f'lane: closed {leaf}' not in o or finish_state(t, b, leaf) != ('done', False, False, False):
                fails.append(f'finish chain: want exit 0, both steps pass, closed and landed, got {rc} '
                             f'{finish_state(t, b, leaf)}: {o}')
        elif rc != 1 or 'verdict: stopped: step-2 fail (verifier-L2-2.md); nothing merged' not in o \
                or t.g('rev-parse', 'main') != main0 or finish_state(t, b, leaf) != ('claimed', True, True, False):
            fails.append(f'finish chain fail: want exit 1 at verdict naming step-2, main unmoved, got {rc} '
                         f'{finish_state(t, b, leaf)}: {o}')
    return fails


def case_finish_ignored(script, base):
    """T-0595: the lane close rewrites a tracked file in an ignored directory (as the live .sdlc/messages/ is); git add
    stages it and exits 1, and finish still commits it, leaving main clean."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-ignored')
    with (t.top / '.git' / 'info' / 'exclude').open('a') as f:
        f.write('.sdlc/0001-fin/\n')  # the ticket's handoff is tracked, its directory ignored
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 and 'close: skipped (T-0001 is done in main)' in o and f'{leaf} closed)' in o else \
        [f'finish ignored: want exit 0, close skipped and the lane close committed, got {rc}: {o}']
    if t.g('status', '--porcelain'):
        fails.append(f'finish ignored: main is left dirty: {t.g("status", "--porcelain")}')
    return fails


def case_finish_moved(script, base):
    """T-0595: land merged into finish/<lane>, then main moved (a new ticket, so the roadmap conflicts) before settle;
    a finish with no land_gate merges main into finish/<lane> and settles."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-moved')
    t.commit('rest', {'fin2.txt': 'more\n'}, cwd=tree)
    r = subprocess.run([sys.executable, str(HERE / 'fanout.py'), 'land', b, '--ticket', 'T-0001', '--integration',
                        f'finish/{leaf}', '--lanes-dir', str(t.tree(leaf).parent / 'finish' / leaf), '--base', 'refs/heads/main',
                        '--rewrite-refs', '--lane', 'solo'], cwd=str(t.top), capture_output=True, text=True,
                       env=dict(os.environ, **FIN_ENV))
    if r.returncode:
        return [f'finish moved: fixture land failed: {r.stdout} {r.stderr}']
    t.write({'.sdlc/0002-t/handoff.md': '---\nid: T-0002\ntitle: "Moved on"\ntype: feature\nstatus: ready\nsize: L1\n'
                                        'priority: P2\ndepends: []\ncreated: 2026-10-15\n---\n\nbody\n'})
    t.sh([sys.executable, str(HERE / 'tickets.py'), '--root', '.sdlc', 'roadmap'], t.top)
    t.g('add', '-A')
    t.commit('file T-2')
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish moved: want exit 0 and done, got {rc}: {o}']
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish moved: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    if not (t.ok('cat-file', '-e', 'main:fin2.txt') and t.ok('cat-file', '-e', 'main:.sdlc/0002-t/handoff.md')):
        fails.append('finish moved: main lacks the lane work or the ticket filed after the land')
    if t.g('status', '--porcelain'):
        fails.append(f'finish moved: main is left dirty: {t.g("status", "--porcelain")}')
    return fails


def case_open_claim(script, base):
    """T-0800: open --claim on a proposed ticket claims it, commits the claim in main and opens the lane in one call."""
    t = Fixture(base, script, 'openclaim')
    h = '.sdlc/0001-one/handoff.md'
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             h: ticket_file('T-0001').replace('status: ready', 'status: proposed')})
    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
    if rc:
        return [f'open claim: want exit 0, got {rc}: {o}']
    fails = []
    meta = next((m for _, m in tickets.load(t.top / '.sdlc') if m.get('id') == 'T-0001'), {})
    if meta.get('status') != 'claimed' or not str(meta.get('claimed_by') or '').startswith('tester'):
        fails.append(f'open claim: want status claimed by tester, got {meta.get("status")} {meta.get("claimed_by")}')
    if 'claim T-0001' not in t.g('log', '--format=%s', 'main').splitlines():
        fails.append('open claim: no `claim T-0001` commit in main')
    if 'status: claimed' not in t.g('show', f'main:{h}'):
        fails.append('open claim: main does not hold the claim in a commit')
    if not re.search(r'opened (\S+) at (.+?) \(branch ', o) or not t.tree('T-0001-one').is_dir():
        fails.append(f'open claim: the lane is not open: {o}')
    if t.g('status', '--porcelain'):
        fails.append(f'open claim: main is dirty: {t.g("status", "--porcelain")!r}')
    return fails


def case_issue_store_claim_finish(script, base):
    """T-0997: with ticket_store: github, open --claim claims a ticket that exists only as a ticket issue on the fake
    remote (the remote claim ref, status:claimed, the ticket folder committed in main), and finish closes it (the issue
    closed with its ## Outcome, the remote claim ref gone, and close's warning about its lost DELETE printed, T-1230)."""
    import ticket_issues as ti  # same scripts/ dir; local as the issue store is
    t = Fixture(base, script, 'issueclaim')
    bindir, gdir = t.dir / 'gh-bin', t.dir / 'gh-state'
    bindir.mkdir()
    gdir.mkdir()
    (bindir / 'gh').write_text(ti.FAKE_GH)
    (bindir / 'gh').chmod(0o755)
    env = dict(FIN_ENV, PATH=f'{bindir}{os.pathsep}{os.environ.get("PATH", "")}', FAKE_GH_DIR=str(gdir))
    local = ('---\nid: T-0001\ntitle: "Issue me"\ntype: feature\nstatus: ready\nsize: L2\npriority: P2\ndepends: []\n'
             'created: 2026-10-15\n---\n\n## Goal\nfinish\n\n## Acceptance criteria\n1. fin.txt exists\n')
    (gdir / 'issues.json').write_text(json.dumps([{
        'number': 1, 'title': ti.title_for('T-0001', 'Issue me'), 'body': ti.body_from_local(local, 'one'),
        'state': 'open', 'state_reason': None, 'html_url': 'https://github.com/o/r/issues/1',
        'labels': [{'name': n} for n in ti.labels_for(tickets.parse(local), 'T-0001')]}]))
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'ticket_folders: numbered\nticket_store: github\nticket_repo: o/r\n'})

    def state():
        refs = json.loads((gdir / 'refs.json').read_text()) if (gdir / 'refs.json').is_file() else {}
        return json.loads((gdir / 'issues.json').read_text())[0], refs

    rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester', env=env)
    m = re.search(r'opened (\S+) at (.+?) \(branch (\S+),', o)
    if rc or not m:
        return [f'issue store: open --claim wants exit 0 and an open lane, got {rc}: {o}']
    fails, h = [], '.sdlc/0001-one/handoff.md'
    it, refs = state()
    if 'refs/sdlc/claims/T-0001' not in refs:
        fails.append(f'issue store: open --claim made no remote claim ref: {refs}')
    if 'status:claimed' not in ti.label_names(it):
        fails.append(f'issue store: open --claim left the labels {ti.label_names(it)}')
    if not t.ok('cat-file', '-e', f'main:{h}') or 'status: claimed' not in t.g('show', f'main:{h}'):
        fails.append(f'issue store: main holds no committed claimed ticket folder: {o}')
    if t.g('status', '--porcelain'):
        fails.append(f'issue store: main is dirty after open: {t.g("status", "--porcelain")!r}')
    leaf, tree = m.group(1), Path(m.group(2))
    t.ok('worktree', 'unlock', str(tree))
    t.work(tree, {'fin.txt': 'work\n'})
    rd = order.records_dir(tree / '.sdlc' / '0001-one', create=True)
    (rd / 'verifier-L2.md').write_text(FIN_VERDICT.format('pass'))
    (gdir / 'deny-delete.json').write_text(json.dumps(  # T-1230: the DELETE is applied, its response lost
        {'kind': 'claims', 'text': 'gh: Bad Gateway (HTTP 502)', 'drop': True}))
    rc, o = t.lanes('finish', leaf, env=env)
    if rc or f'finish: {leaf} done' not in o:
        return fails + [f'issue store: finish wants exit 0 and done, got {rc}: {o}']
    if not re.search(r'warning: .*refs/sdlc/claims/T-0001.*tickets\.py release T-0001', o):
        fails.append(f'issue store: finish dropped the claim ref warning of close (T-1230): {o}')
    it, refs = state()
    if it.get('state') != 'closed' or '## Outcome' not in (it.get('body') or ''):
        fails.append(f'issue store: finish left the issue {it.get("state")} with body {it.get("body")!r}')
    if 'refs/sdlc/claims/T-0001' in refs:
        fails.append(f'issue store: finish kept the remote claim ref: {refs}')
    return fails


def case_open_claim_upstream(script, base):
    """T-0804: with main tracking an upstream, open --claim commits the claim (and the record) only when .sdlc/config
    says `lane_landing: local`; a PR repo (no line) commits nothing on main, as T-0609."""
    fails = []
    for local in (True, False):
        t = Fixture(base, script, 'openclaimup')
        h = '.sdlc/0001-one/handoff.md'
        files = {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                 h: ticket_file('T-0001').replace('status: ready', 'status: proposed')}
        if local:
            files['.sdlc/config'] = 'lane_landing: local\n'
        t.commit('track .sdlc', files)
        t.g('push', '-q', '-u', 'origin', 'main')
        rc, o = t.lanes('open', 'one', '--ticket', 'T-0001', '--kind', 'solo', '--claim', '--by', 'tester')
        m = re.search(r'opened (\S+) at (.+?) \(branch ', o)
        if rc or not m:
            fails.append(f'open claim upstream (local={local}): want exit 0 and an open lane, got {rc}: {o}')
            continue
        claimed = 'claim T-0001' in t.g('log', '--format=%s', 'main').splitlines()
        if local:
            if not claimed:
                fails.append(f'open claim upstream: lane_landing local: no `claim T-0001` commit in main: {o}')
            if 'status: claimed' not in Path(m.group(2), h).read_text():
                fails.append('open claim upstream: lane_landing local: the lane copy is not claimed')
            if t.g('status', '--porcelain'):
                fails.append(f'open claim upstream: lane_landing local: main is dirty: {t.g("status", "--porcelain")!r}')
        else:
            if claimed or t.g('rev-list', 'origin/main..main'):
                fails.append(f'open claim upstream: PR repo: main gained commits origin lacks: {o}')
            if 'claim: not committed: main tracks origin/main' not in o:
                fails.append(f'open claim upstream: PR repo: no not committed line: {o}')
    return fails


def agent_transcript(base, agent_id, text, tools=2, secs=90):
    """A fixture sub-agent transcript under <base>/projects/-p/s/subagents (the SDLC_CLAUDE_PROJECTS layout): tools
    tool_use blocks, usage on each message, secs seconds from the first line to the last, text as the final message."""
    d = base / 'projects' / '-p' / 's' / 'subagents'
    d.mkdir(parents=True, exist_ok=True)
    t0 = datetime.datetime(2026, 10, 28, 12, 0, 0)
    ts = lambda s: (t0 + datetime.timedelta(seconds=s)).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    use = {'input_tokens': 10, 'output_tokens': 20, 'cache_read_input_tokens': 100, 'cache_creation_input_tokens': 5}
    lines = [dict(type='user', timestamp=ts(0), message=dict(role='user', content='go'))]
    for i in range(tools):
        lines.append(dict(type='assistant', timestamp=ts(1 + i), message=dict(
            id=f'm{i}', role='assistant', model='claude-sonnet-5-5', usage=use,
            content=[dict(type='tool_use', id=f'tu{i}', name='Bash', input={'command': 'true'})])))
    lines.append(dict(type='assistant', timestamp=ts(secs), message=dict(
        id='mz', role='assistant', model='claude-sonnet-5-5', usage=use, stop_reason='end_turn',
        content=[dict(type='text', text=text)])))
    p = d / f'agent-{agent_id}.jsonl'
    p.write_text(''.join(json.dumps(l) + '\n' for l in lines))
    return p


def case_finish_agent_id(script, base):
    """T-0800: finish --verifier-agent-id finds the verifier transcript, records the result with tokens, tool uses and
    duration from it, drops the verifier from the prune queue, then lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-agent', verdict=None)
    env = dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects'), SDLC_DISPATCH_PARENT_PID=str(os.getpid()))
    r = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', 'verifier', 'L2', '.sdlc/0001-fin/handoff.md',
                        '--solo-model', 'sonnet'], cwd=str(tree), capture_output=True, text=True, env=dict(os.environ, **env))
    try:
        got = json.loads(r.stdout)
    except ValueError:
        return [f'finish agent: fixture prepare failed: {r.returncode} {r.stdout} {r.stderr}']
    agent_transcript(base, 'ag-ver', '## Verdict\npass\n\n## Evidence\nran\n')
    sh = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prune', '--root', str(t.top), '--add', got['name']],
                        cwd=str(t.top), capture_output=True, text=True, env=dict(os.environ, **env))
    if sh.returncode:
        return [f'finish agent: fixture prune --add failed: {sh.stdout} {sh.stderr}']
    rc, o = t.lanes('finish', leaf, '--verifier-agent-id', 'ag-ver', env=env)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish agent: want exit 0 and done, got {rc}: {o}']
    for want in ('record: ', f'pruned {got["name"]}', 'verdict: pass', 'land: merged '):
        if want not in o:
            fails.append(f'finish agent: no {want!r} in: {o}')
    rows = []
    for f in (t.top / '.sdlc').rglob('runs.jsonl'):
        rows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    v = next((x for x in rows if x.get('role') == 'verifier'), None)
    if not v:
        fails.append(f'finish agent: no verifier row in main runs.jsonl: {rows}')
    else:
        u = v.get('usage') or {}
        if (v.get('agent_id'), u.get('tool_uses'), v.get('duration_ms'), u.get('input_tokens')) != ('ag-ver', 2, 90000, 30):
            fails.append(f'finish agent: want agent ag-ver, 2 tool uses, 90000 ms and 30 input tokens, got {v}')
    queue = t.top / '.sdlc' / 'runtime' / 'prune.json'
    if queue.is_file() and got['name'] in queue.read_text():
        fails.append(f'finish agent: {got["name"]} is still in the prune queue')
    if finish_state(t, b, leaf) != ('done', False, False, False):
        fails.append(f'finish agent: want (done, no tree, no branch, no finish branch), got {finish_state(t, b, leaf)}')
    return fails


def case_finish_chain_record(script, base):
    """T-1002: finish --verifier-agent-id records a step verifier whose dispatch sits in step-1/ of the records dir (a
    chain ticket), then reads that step's verdict and lands."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-chain-record', verdict=None, size='L4')
    sd = order.records_dir(tree / '.sdlc' / '0001-fin', create=True) / 'step-1'
    sd.mkdir()
    (sd / 'handoff.md').write_text('## Task goal\nfinish\n\n## Step 1: fin\nlevel: L2\n### Do\n1. write fin.txt\n\n'
                                   '## Acceptance criteria\n1. fin.txt exists\n')
    env = dict(FIN_ENV, SDLC_CLAUDE_PROJECTS=str(base / 'projects'), SDLC_DISPATCH_PARENT_PID=str(os.getpid()))
    r = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'prepare', 'verifier', 'L2', str(sd / 'handoff.md'),
                        '--solo-model', 'sonnet'], cwd=str(tree), capture_output=True, text=True, env=dict(os.environ, **env))
    try:
        got = json.loads(r.stdout)
    except ValueError:
        return [f'finish chain record: fixture prepare failed: {r.returncode} {r.stdout} {r.stderr}']
    if not (sd / 'verifier-L2.dispatch.json').is_file():
        return [f'finish chain record: fixture prepare wrote no step-1/verifier-L2.dispatch.json: {sorted(os.listdir(sd))}']
    agent_transcript(base, 'ag-step', '## Verdict\npass\n\n## Evidence\nran\n')
    rc, o = t.lanes('finish', leaf, '--verifier-agent-id', 'ag-step', env=env)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish chain record: want exit 0 and done, got {rc}: {o}']
    for want in ('record: verifier-L2.dispatch.json', 'verdict: pass (step-1/verifier-L2.md)', 'land: merged '):
        if want not in o:
            fails.append(f'finish chain record: no {want!r} in: {o}')
    return fails


def wait_origin(t, ref, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        sha = origin_has(t, ref)
        if sha:
            return sha
        time.sleep(0.2)
    return ''


def case_finish_backup_bg(script, base):
    """T-0800: finish --backup starts the push in a detached process and returns while it still runs, printing the log
    path; a pre-push hook holds the push until the case releases it."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-bg')
    gate = t.dir / 'release-push'
    hook = t.top / '.git' / 'hooks' / 'pre-push'
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(f'#!/bin/sh\ni=0\nwhile [ ! -e "{gate}" ] && [ $i -lt 600 ]; do sleep 0.1; i=$((i+1)); done\nexit 0\n')
    hook.chmod(0o755)
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 and f'finish: {leaf} done' in o else [f'finish bg: want exit 0 and done, got {rc}: {o}']
    if origin_has(t, 'refs/heads/backup-main'):
        fails.append('finish bg: the push completed before finish returned')
    m = re.search(r'^backup: pushing main to origin refs/heads/backup-main in the background; log (\S+)$', o, re.M)
    if not m:
        fails.append(f'finish bg: no background backup line with a log path: {o}')
    gate.write_text('')
    if wait_origin(t, 'refs/heads/backup-main') != t.g('rev-parse', 'main'):
        fails.append('finish bg: the background push never landed main on origin backup-main')
    elif m and not Path(m.group(1)).is_file():
        fails.append(f'finish bg: the log {m.group(1)} does not exist')
    return fails


def case_finish_backup_failed(script, base):
    """T-0802: a background push that exits 1 leaves `exit 1` in the log; the next finish prints `backup: previous push
    failed` and exits nonzero after its work."""
    t, leaf, tree, b = finish_fixture(script, base, 'finish-bgfail')
    hook = t.top / '.git' / 'hooks' / 'pre-push'
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text('#!/bin/sh\nexit 1\n')
    hook.chmod(0o755)
    rc, o = t.lanes('finish', leaf, '--backup', 'origin/backup-main', env=FIN_ENV)
    fails = [] if rc == 0 and 'previous push failed' not in o else [f'finish bgfail: want exit 0 and no failure line on the first finish, got {rc}: {o}']
    m = re.search(r'^backup: pushing main to origin refs/heads/backup-main in the background; log (\S+)$', o, re.M)
    if not m:
        return fails + [f'finish bgfail: no background backup line with a log path: {o}']
    end = time.time() + 60
    while time.time() < end and not Path(m.group(1)).read_text().rstrip().endswith('exit 1'):
        time.sleep(0.2)
    rc, o = t.lanes('finish', leaf, env=FIN_ENV)
    if rc == 0 or f'backup: previous push failed (exit 1), see {m.group(1)}' not in o:
        fails.append(f'finish bgfail: want a nonzero exit and `backup: previous push failed (exit 1), see {m.group(1)}`, got {rc}: {o}')
    if f'finish: {leaf} is already finished' not in o:
        fails.append(f'finish bgfail: the second finish did not report the lane finished: {o}')
    return fails


def case_who(script, base):
    """T-0821: who is none with no factory evidence (a codex receiver and a reader-less one do not count), then factory
    with a live claude receiver whose reader is a factory session."""
    t = Fixture(base, script, 'who')
    now = utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    entry = dict(harness='codex', repo='repo', reader='repo-codex-factory', last_seen=now, expiry='7d')
    reg = {'repo-codex-factory': entry, 'repo-claude-factory': dict(entry, harness='claude', reader='none')}
    t.write({'.sdlc/messages/receivers.json': json.dumps({'receivers': reg})})
    fails = []
    rc, o = t.lanes('who')
    if rc or o != 'none':
        fails.append(f'who: want exit 0 and none, got {rc}: {o}')
    reg['repo-claude-factory'] = dict(entry, harness='claude', reader='factory-session-1')
    t.write({'.sdlc/messages/receivers.json': json.dumps({'receivers': reg})})
    rc, o = t.lanes('who')
    if rc or not o.startswith('factory repo-claude-factory '):
        fails.append(f'who: want exit 0 and factory repo-claude-factory, got {rc}: {o}')
    rc, o = t.lanes('who', '--json')
    try:
        got = json.loads(o)
    except ValueError:
        got = None
    if rc or not got or got.get('who') != 'factory':
        fails.append(f'who --json: want who factory, got {rc}: {o}')
    return fails


def case_overlap(script, base):
    """T-0821: list --overlap names a lane whose diff from its base touches the path (committed or uncommitted), and
    not a lane that does not."""
    t = Fixture(base, script, 'overlap')
    la, ta, _ = t.open('a', 'T-1')
    lb, tb, _ = t.open('b', 'T-2')
    t.work(ta, {'src/a.txt': 'a\n'})
    t.work(tb, {'b.txt': 'b\n'})
    (tb / 'keep.txt').write_text('edited\n')
    fails = []
    rc, o = t.lanes('list', '--overlap', 'src/a.txt', 'keep.txt', 'README')
    want = {f'overlap {la} src/a.txt', f'overlap {lb} keep.txt'}
    if rc or set(o.splitlines()) != want:
        fails.append(f'overlap: want exit 0 and {sorted(want)}, got {rc}: {o}')
    rc, o = t.lanes('list', '--overlap', 'src')
    if rc or o != f'overlap {la} src':
        fails.append(f'overlap: a directory names the lane touching a path under it, got {rc}: {o}')
    return fails


def case_finish_no_ticket(script, base):
    """T-0821: finish --no-ticket lands a ticketless lane through the land gate and closes it; a lane touching a
    hash_bound: path is refused with nothing merged; a lane with a local ticket refuses --no-ticket."""
    t = Fixture(base, script, 'fin-noticket')
    t.commit('track .sdlc', {'.gitignore': '.worktrees/\n.claude/\n.sdlc/runtime/\n',
                             '.sdlc/config': 'land_gate: test -e live.txt\nhash_bound: gen/*\n'})
    leaf, tree, b = t.open('live', None, '--kind', 'integration')
    t.work(tree, {'live.txt': 'live\n'})
    t.write({'live2.txt': 'more\n'}, cwd=tree)
    fails = []
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc or f'finish: {leaf} done' not in o or '(gate: test -e live.txt)' not in o:
        fails.append(f'finish --no-ticket: want exit 0, the gate and done, got {rc}: {o}')
    if not (t.ok('cat-file', '-e', 'main:live.txt') and t.ok('cat-file', '-e', 'main:live2.txt')):
        fails.append('finish --no-ticket: main lacks the lane work')
    if tree.exists() or t.ok('rev-parse', '--verify', '-q', f'refs/heads/{b}'):
        fails.append('finish --no-ticket: the lane tree or branch is left')
    if t.g('status', '--porcelain'):
        fails.append(f'finish --no-ticket: main is dirty: {t.g("status", "--porcelain")!r}')
    leaf, tree, b = t.open('gen', None, '--kind', 'integration')
    t.work(tree, {'gen/x.json': '{}\n', 'live.txt': 'again\n'})
    head = t.g('rev-parse', 'main')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'hash_bound' not in o or 'gen/x.json' not in o:
        fails.append(f'finish --no-ticket hash_bound: want exit 1 naming gen/x.json, got {rc}: {o}')
    if t.g('rev-parse', 'main') != head or not tree.is_dir():
        fails.append('finish --no-ticket hash_bound: main moved or the lane was closed')
    t.commit('ticket', {'.sdlc/0003-t/handoff.md': ticket_file('T-0003', claimed=True)})
    leaf, tree, b = t.open('tk', 'T-0003', '--kind', 'solo')
    rc, o = t.lanes('finish', leaf, '--no-ticket', env=FIN_ENV)
    if rc != 1 or 'T-0003' not in o:
        fails.append(f'finish --no-ticket on a ticket lane: want exit 1 naming T-0003, got {rc}: {o}')
    return fails


def selftest(spec=None, listing=False):
    script = Path(__file__).resolve()
    src = script.read_text()
    cases = shards.Cases('lanes', spec)  # T-0860: check.sh runs them as `selftest --shard i/n` pool jobs
    if listing:
        run_selftest(script, src, None, cases)
        return cases.list()
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory() as t:
        base = Path(os.path.realpath(t))
        (base / 'bin').mkdir()
        gh = base / 'bin' / 'gh'
        # a cloud-thread gh (T-0998): only `gh api` REST answers; `gh pr`, `gh issue` and `gh api graphql` get 403
        gh.write_text('#!/bin/sh\nif [ "$1" != api ] || [ "$2" = graphql ]; then echo "HTTP 403: GraphQL" >&2; exit 1; fi\n'
                      'for a; do q=$a; done; s=${q#*state=}; b=$(printf %s "${q##*:}" | tr / _)\n'  # a folder answers per branch and state (T-1254)
                      'if [ -f "$LANES_STUB_GH/$b.${s%%&*}" ]; then cat "$LANES_STUB_GH/$b.${s%%&*}"; exit; fi\n'
                      'if [ -n "$LANES_STUB_GH" ] && [ -f "$LANES_STUB_GH" ]; then cat "$LANES_STUB_GH"; else echo "[]"; fi\n')
        gh.chmod(0o755)
        (base / 'gitconfig').write_text('')
        for k in list(os.environ):
            if k.startswith('GIT_') or k in ('SDLC_RUN_ID', 'LANES_STUB_GH'):
                del os.environ[k]
        ts = f'@{int(time.time() - 3 * 86400)} +0000'
        os.environ.update(GIT_CONFIG_GLOBAL=str(base / 'gitconfig'), GIT_CONFIG_NOSYSTEM='1', XDG_CONFIG_HOME=str(base / 'xdg'), GIT_AUTHOR_NAME='lanes selftest',
                          GIT_AUTHOR_EMAIL='lanes@selftest', GIT_COMMITTER_NAME='lanes selftest', GIT_COMMITTER_EMAIL='lanes@selftest',
                          GIT_AUTHOR_DATE=ts, GIT_COMMITTER_DATE=ts, SDLC_GATE_DIR=str(base / 'gate-state'), PATH=f'{base / "bin"}{os.pathsep}{os.environ.get("PATH", "")}',
                          PYTHONPATH=os.pathsep.join(x for x in (str(HERE), os.environ.get('PYTHONPATH')) if x))
        old_cwd = os.getcwd()
        try:
            sentinel = base / 'sentinel'
            sentinel.mkdir()
            for c in (['init', '-q', '-b', 'main'], ['commit', '-q', '--allow-empty', '-m', 'sentinel']):
                r = git(sentinel, *c)
                if r.returncode:
                    print(f'FAIL: isolation: cannot make the sentinel repo: {err(r)}')
                    return 1
            os.chdir(str(sentinel))  # a cwd-relative leak in any case lands here, never in the real repository
            before = sentinel_state(sentinel)
            run_selftest(script, src, base, cases)
            try:
                cases.run()
            except LaneError as e:
                print(f'FAIL: fixture: {e}')
                sys.exit(1)
            fails = []
            d = state_diff(before, sentinel_state(sentinel))
            if d:
                fails.append(d)
            git(sentinel, 'update-ref', 'refs/heads/leak', 'HEAD')
            if not state_diff(before, sentinel_state(sentinel)):
                fails.append('a planted refs/heads/leak was not caught')
            git(sentinel, 'update-ref', '-d', 'refs/heads/leak')
            git(sentinel, 'worktree', 'add', '-q', '--detach', str(base / 'planted-wt'))
            if not state_diff(before, sentinel_state(sentinel)):
                fails.append('a planted worktree was not caught')
            if fails:
                print('FAIL: isolation: ' + ' | '.join(fails))
                return 1
            print('ok: isolation: the sentinel repo is unchanged; a planted ref and a planted worktree are both caught')
            print('ok: lanes.py selftest')
            return 0
        finally:
            os.chdir(old_cwd)
            os.environ.clear()
            os.environ.update(saved)


def sentinel_state(repo):
    return [git(repo, 'worktree', 'list', '--porcelain').stdout, git(repo, 'for-each-ref').stdout]


def state_diff(a, b):
    """'' when the two snapshots match, else the changed lines marked - and +."""
    la, lb = (set(''.join(x).splitlines()) for x in (a, b))
    return '; '.join([f'-{l}' for l in sorted(la - lb)] + [f'+{l}' for l in sorted(lb - la)])


def run_selftest(script, src, base, cases):
    """Register the selftest cases on cases (shards.Cases, T-0860); selftest() runs them inside its sentinel check."""
    def need(label, fails, okline):
        if fails:
            print(f'FAIL: {label}: ' + ' | '.join(fails))
            sys.exit(1)
        print(f'ok: {label}: {okline}')

    @cases(50)
    def truth_table():
        rows = (('row 1', case_row1, 'a manual tree refuses with exit 2'), ('row 2', case_row2, 'no lane <name>'),
                ('row 3', case_row3, 'a branch checked out in another worktree refuses'),
                ('row 4', case_row4, 'an integration tree with an open lane refuses'),
                ('row 5', case_row5, 'an unresolvable target and a failed diff both say cannot decide'),
                ('row 6', case_row6, 'a dirty landed lane refuses'))
        for label, case, line in rows:
            need(label, case(script, base), line)
        sw = case_sweep(script, base)
        for k, line in (('row 7', 'sweep keeps an empty lane'), ('row 8', 'sweep keeps a host lane queued for prune'),
                        ('row recent', 'sweep keeps a lane with a young tip'), ('row in use', 'sweep keeps a lane a process names'),
                        ('row locked', 'sweep keeps and close refuses a locked lane')):
            need(k, [f for f in sw if f.startswith(k + ':')], line)
        need('C5', [f for f in sw if f.startswith('C5') or f.startswith('sweep')], 'sweep removes only the tree of the landed lane and keeps its branch (T-1254)')
        need('row 9', case_row9(script, base), 'a --no-ff merge closes by ancestry, archive ref and .sdlc copy written')
        need('work root', case_work_root(script, base),
             'under work_root: docs/work an untracked docs/work/0002-b/ is not dirt and is archived on close')
        need('row pr merged', case_prmerged(script, base), 'a merged PR whose head is the tip closes')
        need('row 10', case_row10(script, base), 'a git merge --squash with no pull request keeps the lane; --discard closes it (T-1281)')
        need('row 11', case_row11(script, base) + case_rename(script, base) + case_deleted(script, base),
             'a change, a rename and a deletion the target lacks refuse')
        need('row 12', case_row12(script, base), 'close --discard closes with an archive tag')
        need('carry', case_carry(script, base), 'close carries lane records into main, keeps a newer file, a discard carries none')
        need('carry work root', case_carry_work_root(script, base),
             'under work_root: docs/work close carries the lane records of a docs/work ticket into main')
        print('ok: C6: every truth table row gives its outcome')

    @cases(61)
    def checks_c1_to_c13():
        need('C1', case_c1_nested(script, base) + case_c1_outside(script, base),
             'a stray nested tree, a record outside the lanes root and a lane really under the checkout fail')
        need('C2', case_c2(script, base), 'two records on one port and a port outside lane_ports fail; open picks distinct ports')
        need('C3', case_c3(script, base), 'a record on another branch fails')
        need('bare root', case_bare_root(script, base), 'a bare clone lane gets <bare parent>/lanes and its tmp dir, outside the lane')
        need('C4', case_c4(script, base), 'stale at 11 days, not at 9, closable when landed, stale, locked kept by sweep')
        need('C9', case_c9(script, base), 'clashing names and a missing ticket refuse with nothing left; lane/T-1-a opens')
        need('tickets csv', case_tickets_csv(script, base),
             '--tickets T-1,T-2 equals two --ticket, mixed forms drop duplicates, and the second id is claim-checked (T-0691)')
        need('plugin_min', case_plugin_min(script, base),
             'plugin_min above the manifest refuses open with exit 2 and the host command, nothing left; equal opens')
        need('lane_setup', case_lane_setup(script, base),
             'two lane_setup: lines run in order; a failing first line records failed with its command and skips the second (T-0692)')
        need('node_modules', case_node_modules(script, base),
             'a node_modules symlink in a lane is never committed and finish closes clean; open warns on package.json without lane_setup (T-0773)')
        need('codex agents', case_codex_agents(script, base),
             'a lane in an onboarded repo gets current .codex/agents; a repo never onboarded gets none')
        need('C10', case_c10(script, base) + case_archive_twice(script, base) + case_archive_clash(script, base),
             'restore returns the tip, two closes leave two refs, a failed write keeps the branch')
        need('orphans', case_orphans(script, base),
             'a dangling commit with a unique change is listed, a squash-landed snapshot ref is not, nothing written')
        need('C13', case_c13(script, base), 'the description is set at open and copied into the archive tag')

    @cases(65)
    def open_and_close():
        need('branch list', case_branch_list(script, base),
             'list --all joins a manual worktree to its ticket by branch: with verdict pass; no branch:, no ticket')
        need('branch record', case_branch_record(script, base), 'open --kind solo --ticket writes branch:, close removes it')
        need('open commits record', case_open_commits_record(script, base),
             'open commits the ticket branch: and worktree: lines in main and leaves other dirty paths alone (T-0599)')
        need('open dirty ticket', case_open_dirty_ticket(script, base),
             'a staged edit to the ticket handoff before open is not committed and is named in a not committed line (T-0599)')
        need('open into integration', case_open_into_integration(script, base),
             'open --into an integration tree commits the record there and main does not move (T-0680)')
        need('open into mergelock', case_open_into_mergelock(script, base),
             'open --into an integration tree waits for the merge.lock land holds before it commits the record (T-0725)')
        need('close integration record', case_close_integration_record(script, base),
             'close clears branch: and worktree: in the integration tree that holds the record and commits it there (T-0695)')
        need('close done in integration', case_close_done_in_integration(script, base),
             'a ticket done on the integration branch is not reported still open after its lane closes; one open there is (T-0769)')
        need('open upstream', case_open_upstream(script, base),
             'a main tracking an upstream gets no record commit and stays clean and level with origin (T-0609)')
        need('open local finish', case_open_local_finish(script, base),
             'a main with no upstream gets the record commit, stays clean, and finish lands and closes (T-0609)')
        need('claim unclaimed', case_claim_unclaimed(script, base), 'an unclaimed or unknown local ticket refuses')
        need('claim external', case_claim_external(script, base), 'an external id prints the directive and opens')
        cs = case_claim_still_open(script, base)
        need('still_open', [f for f in cs if f.startswith('still_open')], 'the lane still open line, nothing printed')
        need('claim still open', [f for f in cs if not f.startswith('still_open')], 'close prints ticket still open')
        need('case pr ref', case_pr_ref(script, base), 'a local pr/1 beside refs/remotes/pr/1: only the local branch goes')
        need('open path', case_open_path(script, base),
             '--path, --branch and --no-claim open an unclaimed ticket there with a record; without --no-claim it refuses; a new '
             'folder outside the root and another spelling of the project folder open too (T-1279)')
        need('local settings', case_local_settings(script, base),
             'an ignored .claude/settings.local.json is copied into the lane and no other ignored file'),
        need('local settings unignored', case_local_settings_unignored(script, base),
             'a repo that does not ignore .claude/settings.local.json: git add -A in a lane never stages it (T-0724)')
        need('sibling root', case_sibling_root(script, base), 'the default lanes root is <parent>/<name>.wt, outside the main checkout (T-0563)')

    @cases(40)
    def host_lanes_and_ready():
        need('host record', case_host_record(script, base), 'every field written under the lanes.lock port pick, and discover reads it')
        need('host-owned', case_host_owned(script, base),
             'a landed Codex tree and a landed agent-x tree with a host record are kept as host-owned (T-0564)')
        need('host landed', case_host_landed_integration(script, base),
             'a landed host-owned agent-x tree does not hold the integration tree open; close prints its cleanup line (T-0743)')
        need('host landed locked', case_host_landed_locked(script, base),
             'a landed agent-x tree the harness has locked gets the lock-aware hint (reason, harness releases it, unlock then remove) and stays (T-0871)')
        need('host removed', case_host_removed_integration(script, base),
             'a landed host record whose tree was removed does not hold the integration tree open; the present tree gets its line (T-0762)')
        need('host removed unmerged', case_host_removed_unmerged(script, base),
             'a removed host tree whose branch is not an ancestor of the integration branch holds the integration tree open (T-0762)')
        need('sweep other repo', case_sweep_other_repo(script, base),
             "the sweep names no unmarked folder under another repo's scratch dir and one line for this repo's (T-0764)")
        need('lock', case_lock(script, base),
             'open locks the lane with its owner; list shows it running, sweep keeps it, close --discard refuses, '
             'close unlocks and closes it, and an explicit unlock lets --discard close')
        need('ready', case_ready(script, base),
             'an unchanged lane and a ticket with no criteria refuse; uncommitted work pins a snapshot ref, unlocks and '
             'mails the factory; list --ready shows it, stale after an edit; close deletes the ref')
        need('ready unregistered', case_ready_unregistered(script, base),
             'with no factory registered ready pins the ref, unlocks, warns naming list --ready and the register step, and exits 0')
        need('ready once', case_ready_once(script, base),
             'with no factory mailbox the warning prints in full once per session; --notify-cmd runs with the ticket, sha '
             'and lane path, replaces the warning, and a failing command still exits 0')
        need('sweep merge.lock', case_sweep_mergelock(script, base),
             'a held merge.lock keeps a landed lane as merging; once released sweep closes it')

    @cases(252)
    def finish():
        need('finish pass', case_finish_pass(script, base),
             'a pass verdict commits, lands through the gate, settles, closes, backs up and removes the lane; a rerun is done')
        need('finish resume', case_finish_resume(script, base),
             'after a stop between merge and close a rerun closes and removes the lane with no second merge')
        need('finish fail', case_finish_fail(script, base), 'a fail verdict stops before any commit or merge')
        need('finish contradicted', case_finish_contradicted(script, base),
             'a Verdict pass beside a failed criterion lists as invalid and stops before any commit or merge; with the '
             'criterion passing it lands (T-1228)')
        need('finish no ticket contradicted', case_finish_no_ticket_contradicted(script, base),
             'a hash_bound lane with no ticket refuses a contradicted pass in the verifier transcript or the file it names (T-1228)')
        need('finish chain', case_finish_chain(script, base),
             'a chain task whose step verifiers each pass (no ticket-level result) finishes; a failing newest step verifier '
             'stops at verdict naming the step, nothing merged (T-1002)')
        need('finish chain skip', case_finish_chain_skip(script, base),
             'a chain step with no verifier result but a ## Skipped verifier entry passes the verdict gate as tickets.py close '
             'does; without the entry it stops at verdict (T-1004)')
        need('finish markers ticketed', case_finish_markers_ticketed(script, base),
             'a ticketed finish refuses a staged conflict marker and a lane merge commit holding one, nothing committed or '
             'merged, the lane open; a clean lane lands (T-1186)')
        need('finish stray root', case_finish_stray_root(script, base),
             'an unnamed host-loaded root file (.mcp.json uncommitted, AGENTS.md committed) stops finish at scope naming '
             'each, nothing committed or merged; named in the handoff, the lane lands (T-0938)')
        need('finish stray root context', case_finish_stray_root_context(script, base),
             'a handoff that quotes .mcp.json only in Context still stops finish at scope; a Do line listing it lands (T-0983)')
        need('finish ignored', case_finish_ignored(script, base),
             'a skipped close still commits the lane close, an ignored tracked path included, and main is clean')
        need('finish moved', case_finish_moved(script, base),
             'main moved between land and settle: a rerun merges main into finish/<lane> and settles')
        need('open claim', case_open_claim(script, base), 'open --claim claims a proposed ticket, commits the claim and opens the lane (T-0800)')
        need('open skips', case_open_skips(script, base),
             'open moves the untracked skips.md steps.py lane wrote in main into the lane, merged; main lists none (T-1015)')
        need('open claim upstream', case_open_claim_upstream(script, base),
             'with main tracking an upstream, lane_landing: local commits the claim; a PR repo commits nothing (T-0804)')
        need('finish agent id', case_finish_agent_id(script, base),
             'finish --verifier-agent-id records tokens, tool uses and duration from the transcript, prunes, then lands (T-0800)')
        need('finish chain record', case_finish_chain_record(script, base),
             'finish --verifier-agent-id records a pending step-<n>/ verifier dispatch of a chain ticket, then lands (T-1002)')
        need('finish backup bg', case_finish_backup_bg(script, base),
             'finish --backup returns while the push still runs and prints the background log path (T-0800)')
        need('finish backup failed', case_finish_backup_failed(script, base),
             'a failed background push is reported by the next finish: a previous-push-failed line and a nonzero exit (T-0802)')
        need('who', case_who(script, base), 'none with no live claude factory receiver, factory with one (T-0821)')
        need('overlap', case_overlap(script, base),
             'list --overlap names each lane touching a path, committed or uncommitted, and not one that does not (T-0821)')
        need('finish receipt', case_finish_receipt(script, base),
             'a green receipt on the merged tree stands in for the land gate; a moved main or gate_receipts: off runs it (T-1269)')
        need('finish no ticket', case_finish_no_ticket(script, base),
             'finish --no-ticket lands a ticketless lane behind the gate, refuses a hash_bound path and a ticket lane (T-0821)')
        need('finish no ticket stray root', case_finish_no_ticket_stray(script, base),
             'finish --no-ticket stops at scope on an unnamed host-loaded root file, nothing committed or merged; --allow-root lands it (T-0942)')
        need('live lane', case_live_lane(script, base),
             'kind live opens with no ticket and locked; overlap names it, who skips it, ready pins refs/sdlc/ready/<leaf>, '
             'finish --no-ticket lands it; fanout and solo still refuse no ticket (T-0870)')
        need('finish markers', case_finish_markers(script, base),
             'finish --no-ticket refuses a staged conflict marker and an earlier lane commit holding one, nothing committed '
             'or merged; trailing whitespace lands (T-0872)')
        need('finish generated', case_finish_generated(script, base),
             'a conflict only in lane_generated: paths lands regenerated by lane_regenerate:; any other conflict stops (T-0872)')
        need('finish after land', case_finish_after_land(script, base),
             'lane_after_land: runs in main after the fast-forward; a failing command exits 1 with main landed (T-0872)')
        need('finish live into', case_finish_live_into(script, base),
             'finish --no-ticket lands a live lane --into another branch there, main unmoved (T-0872)')

    @cases(12)
    def issue_store_claim_finish():
        need('issue store', case_issue_store_claim_finish(script, base),
             'with ticket_store: github open --claim claims a ticket only a ticket issue holds and commits its folder; '
             'finish closes the issue with its ## Outcome and drops the remote claim ref (T-0997)')

    @cases(4)
    def status_view():
        need('status', case_status(script, base),
             'status shows ahead/behind, merges clean or conflict, uncommitted count, the gate row by cwd and overlaps on both rows (T-0873)')

    @cases(34)
    def claims():
        need('claims', case_claims(script, base),
             'a second own claim is refused naming the owner, two append claims hold, --overlap and status show claims, '
             'close releases them (T-0874)')
        need('claims check', case_claims_check(script, base),
             'claims check refuses an owned path, warns on an append one and passes its own; ready, finish and finish '
             '--no-ticket stop with nothing pinned, committed or merged; released, ready pins and finish lands (T-0875)')

    @cases(124)
    def write_areas():
        need('area open', case_area_open(script, base),
             'open claims Files: own and Shared: and shared_paths: append; a folder, a glob, a new file and a pair of wildcards refuse '
             'the second lane by name, a path outside the repository refuses, and a released folder lets another ticket in (T-1286)')
        need('area lists', case_area_lists(script, base),
             'the paths of a Files: line, two globs that share a path, a glob that covers another, and the kinds that count as writers (T-1286)')
        need('area alone', case_area_alone(script, base),
             'a ticket with no Files: path opens only alone, nothing opens beside it, and claims of its files end that (T-1286)')
        need('area max', case_area_max(script, base), 'max_writers: 2 stops the third writer and no usable line the fifth (T-1286)')
        need('area race', case_area_race(script, base),
             'a lane opened since the check keeps its file and its claim; of two opens at once one opens and the other ticket is free (T-1286)')
        need('area undo', case_area_undo(script, base), 'a failed open leaves no tree, branch, path claim or ticket claim (T-1286)')
        need('area claim', case_area_claim(script, base),
             'claim makes a shared path append and refuses a wildcard pair, a path outside and an unreadable claims.json (T-1286)')
        need('area store', case_area_store(script, base), 'the lists of a ticket only its issue holds refuse before it is claimed (T-1286)')
        need('area sweep', case_area_sweep(script, base), 'a finished ticket lane is swept with its claims, a claimed live lane is kept (T-1286)')
        need('area off', case_area_off(script, base), 'without the setting, or from fanout.py, nothing is claimed or refused (T-1286)')

    @cases(217)
    def worktree_lifecycle():
        need('onboard codex', case_onboard_codex(script, base),
             'probe and open: a new task opens codex/fix-picker, a fresh session reuses it, an app-owned detached checkout is '
             'stayed in and a blocked configured root is reported, with no tree, branch or fallback sibling made (T-1254)')
        need('onboard claude', case_onboard_claude(script, base),
             'claude/fix-picker, a registered ticket and a ticket naming its branch open once with no double prefix; a host '
             'checkout is unchanged by open and sweep; a Codex-owned fix-picker refuses Claude untouched (T-1254)')
        need('open refusals', case_open_refusals(script, base),
             'traversal, an invalid ref, a symlink escape, a reserved or occupied path, an existing branch and an unmanaged '
             'tree refuse with nothing changed; standalone_prefix: is honored (T-1254)')
        need('open identity', case_open_identity(script, base),
             'probe and open refuse a lane that shares only its branch, path or names with the request, another owner or another '
             'target, naming the fields; the same request from a fresh session reuses it (T-1282)')
        need('open identity kept', case_open_identity_kept(script, base),
             'a ticket under any name, its branch: line, a configured root and a lane under an older root are reused by Codex and '
             'Claude; a ticket request for another path, branch or target is refused (T-1282)')
        need('open target', case_open_target(script, base),
             'bad..ref, given or in lane_into:, is refused before any folder, ref, record or claim; a branch, its full name, a '
             'remote branch and a branch not made yet open (T-1282)')
        need('open redirect', case_open_redirect(script, base),
             'probe and open refuse an explicit path or a root behind a symlink, one swapped in after the probe too: the '
             'sibling stays empty and no tree, ref, record or claim is made (T-1279)')
        need('moved by', case_moved_by(script, base),
             'a whole lane record or a dead owner marker that matches the tree proves it; a manual tree, a folder name and a '
             'malformed or mismatched record do not, and a move goes to no redirected, registered or nested path (T-1279)')
        need('upgrade legacy', case_upgrade_legacy(script, base),
             'a lane and claim under <name>.worktrees/ stay registered, claimed, reusable and closable, unmoved (T-1254)')
        need('retire evidence', case_retire_evidence(script, base),
             'ancestry and an exact merged pull request count; equal files, a later commit, another target, an open pull '
             'request or an open ticket keep the tree, each with path, branch, tip, target, owner and reason (T-1254)')
        need('retire proof', case_retire_proof(script, base),
             'ancestry and a merged pull request of this repository, tip and target retire a tree and its branch; a lost file mode, '
             'an empty commit after a squash, a local squash, another repository or target, no answer and a stale head keep both, '
             'in close too, and no remote ref changes (T-1281)')
        need('retire target', case_retire_target(script, base),
             'a target rewound or a lane committed to since the evaluation keeps the tree, and the branch once the tree is gone, in '
             'sweep and close (T-1281)')
        need('retire apply', case_retire_apply(script, base),
             'only clean finished lanes go; dirty, ignored, locked, used, manual, detached, host and primary trees, a clone, '
             'every branch and another registration stay; a second apply changes nothing (T-1254)')
        need('retire race', case_retire_race(script, base),
             'a tree dirtied after the preview or during the apply stays, a refused removal exits 1 with tree and branch '
             'intact, and a later apply finishes (T-1254)')
        need('retire branch', case_retire_branch(script, base),
             '--delete-branches deletes at the verified tip behind an archive ref; protected and moved branches and remote '
             'refs stay (T-1254)')

    @cases(126)
    def close_checks():
        need('close check', case_close_check(script, base),
             'close stops on an ignored file and on a process in the tree, dry run and --discard too, with no archive ref; --force '
             'closes; tooling files and the calling shell never stop it (T-1262)')
        need('live checkout', case_live_checkout(script, base),
             'a detached tree, with a commit of its own or at the merged tip, a switched branch, a record of another path and a path '
             'claim keep tree, refs and record; the clean lane goes once, its branch kept; a named close drops the claim (T-1278)')
        need('live race', case_live_race(script, base),
             'a detach, a new record, a claim or an edit after the inspection stops the removal with nothing archived or carried; '
             'so does a detach right before it, and git refuses one during it (T-1278)')
        need('live finish', case_live_finish(script, base),
             'finish and finish --no-ticket stop on a detached tree before the commit step, --force too (T-1278)')
        need('close carry', case_close_carry(script, base),
             'a close stopped by its last check carried no record and left no archive ref (T-1262)')
        need('carry undo', case_carry_undo(script, base),
             'a lane kept after the carry leaves no new record in the primary checkout and the old ones with their bytes; a later '
             'close carries them (T-1283)')
        need('finish check', case_finish_check(script, base),
             'finish and finish --no-ticket stop on an ignored file with nothing committed or merged; --force lands, and a file the '
             'gate built never stops the settle (T-1262)')
        need('no prune', case_no_prune(script, base), 'no script runs a global git worktree prune (T-1262)')
        need('sdlc variable', case_sdlc_variable(script, base), 'worktrees.md sets $SDLC for each host before its first use (T-1262)')

    def each_mutant(rows):
        for marker, line, repl, case, tell, why in rows:
            if src.count(line) != 1:
                need(f'mutant {marker}', [f'the marked line is in the script {src.count(line)} times, want 1'], '')
            mdir = base / f'mutant-{marker}'
            mdir.mkdir()
            mutant = mdir / 'lanes.py'
            mutant.write_text(src.replace(line, repl))
            got = case(mutant, base)
            need(f'mutant {marker}', [] if any(tell in g for g in got) else [f'the mutant must fail its case with {tell!r}, got {got}'],
                 why)

    @cases(402)
    def mutants_1():
        each_mutant(MUTANTS)

    @cases(400)
    def mutants_2():
        each_mutant(MUTANTS_2)

    @cases(384)
    def mutants_3():
        each_mutant(MUTANTS_3)

    @cases(179)
    def area_mutants():
        each_mutant(AREA_MUTANTS)

    @cases(181)
    def verdict_pin():
        need('pin review', case_pin_review(script, base),
             'a verifier pins the lane with its uncommitted work, again after an edit, from the main checkout too; not without the setting (T-1287)')
        need('pin finish', case_pin_finish(script, base),
             'finish stops on an edit, a file in the ticket folder, a merge of main, a new pin with no pass and a pass with no commit; '
             'the handoff and run records do not count (T-1287)')
        need('pin chain', case_pin_chain(script, base), 'the newest pass over the steps of a chain ticket decides (T-1287)')
        each_mutant(PIN_MUTANTS)

    @cases(99)
    def landing():
        need('land paths', case_land_paths(script, base),
             'a file main brought is not the lane\'s after one merge, two, one not committed, a rebase, a stacked lane, a rewritten main and an upstream; one both '
             'changed and one the merge commit wrote or took back is; a landed lane keeps its files (T-1288)')
        need('land claim', case_land_claim(script, base),
             'finish names each file no claim covers, a deletion, a rename and an uncommitted one too, and changes nothing; the printed command lets it land (T-1288)')
        need('land claims', case_land_claims(script, base),
             'what a claim covers; a ticket with no list, an integration lane and the setting off need none; released claims and a live lane do (T-1288)')
        need('land gate', case_land_gate(script, base),
             'no land_gate: line stops finish and finish --no-ticket naming it; land_gate: none lands and says the merged code is not tested (T-1288)')
        need('land red', case_land_red(script, base),
             'the second of two lanes that fail only together stops at land or settle, main unmoved; fixed, it lands (T-1288)')

    @cases(210)
    def loosened_checks():
        need('loosened', case_loosened(script, base) + case_loosened_not(script, base) + case_loosened_gate(script, base),
             'finish stops with a line per loosened check, or without the section, and lands with --approved, kept in the Outcome; a neighbour that loosens '
             'nothing lands; a failed verdict, a red gate and a value that is no "<who: why>" still stop (T-1297)')
        each_mutant(LOOSE_MUTANTS)

    @cases(370)
    def own_checks():
        need('checks refuse', case_checks_refuse(script, base),
             'a lane that guts the gate script and breaks the code is refused with nothing merged and no tree left, after a killed finish too; without gate_files: it lands (T-1298)')
        need('checks pass', case_checks_pass(script, base) + case_checks_none(script, base) + case_checks_both(script, base),
             "a lane that tightens the gate lands after main's own checks and then its own; one that changes no gate file has no extra run (T-1298)")
        need('checks approved', case_checks_approved(script, base) + case_checks_direct(script, base) + case_checks_loose(script, base),
             'a renamed gate script lands with --approved, kept in the Outcome; an approval for a loosened check does not cover a refusal nobody saw (T-1298)')
        need('checks no-ticket', case_checks_no_ticket(script, base),
             "finish --no-ticket asks main's own checks too; no receipt stands in for either run, and a run that tests nothing is no pass (T-1298)")
        each_mutant(CHECKS_MUTANTS)

    @cases(222)
    def one_run():
        need('once', case_once(script, base),
             "the land gate runs once when only the ticket's records, its section of the notes file and generated files changed since, and finish names that run and its log; anything else, "
             'a killed, silent or replaced gate and a main that moved run it again (T-1303)')
        need('once checks', case_once_checks(script, base), "the extra run with main's gate files stays and stands in for no normal run (T-1303)")
        each_mutant(ONCE_MUTANTS)

    @cases(154)
    def land_mutants():
        each_mutant(LAND_MUTANTS)


if __name__ == '__main__':
    sys.exit(main())
