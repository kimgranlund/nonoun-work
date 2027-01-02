"""lane_landing.py: lanes.py finish, with and without a ticket: its gates, the merge and the backup push.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import argparse, ast, json, os, re, shlex, shutil, subprocess, sys, tempfile
from collections import Counter
from typing import Callable, NamedTuple, Optional
import json_limits
import tickets  # same scripts/ dir: the only front matter parser
import order  # same scripts/ dir: newest-result ordering
import results  # same scripts/ dir: the verifier verdict
import gate_receipt  # same scripts/ dir: a green run that covers the merged tree (T-1269)
import loosened  # same scripts/ dir: the signs of a loosened check (T-1297)
import roots  # same scripts/ dir: where the project settings are (T-1337)
from lane_shared import (
    claim_path, commit_new, Ctx, discover, err, find, git, has_ref, HERE, LaneError, LOCAL_ID, out, Path, porcelain, read_json, samepath, script_run,
    script_why, short_branch, snapshot, ticket_notes, under, worktrees)
from lane_claims import claim_lines, covers, FILES_LABEL, listed, SHARED_LABEL, unclaimed
from lane_ready import changed_since, moved_since
from lane_closing import archive_entries, carry_records, close_lane, identity_block, owner_root, tree_block

USAGE = {'finish': """\
  lanes.py finish <name|path> [--private-notes] [--backup REMOTE/REF] [--transcript JSONL] [--verifier-transcript JSONL]
                  [--solo-agent-id ID] [--verifier-agent-id ID] [--no-ticket [--allow-root]] [--force] [--approved "<who: why>"]
                                           --no-ticket (T-0821): a lane with no local ticket commits, merges into a scratch
                                           tree at into, runs the land gate there, fast-forwards into and closes the lane;
                                           no record, verdict or ticket close; a hash_bound: path needs a pass verdict
                                           from --verifier-agent-id (its transcript's final message or the file it names),
                                           with write_areas: on for the commit of its `Review sha:` line (T-1331);
                                           T-0872: refuses conflict markers, regenerates lane_generated: conflicts, runs
                                           lane_after_land:, and lands into the record's into, main or not (Finish);
                                           T-0942: stops at scope before the commit on a new or changed host-loaded root
                                           file (stray_root), unless --allow-root lands it on purpose
"""}
HELP = {'Finish': """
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
              A passing result that is not the bytes dispatch.py record stored in its attempt record (result_sha256, T-1314) stops it too:
              `verdict: stopped: <folder>/<file> differs from the report dispatch.py record stored; ...`.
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
              CLAUDE.md) in the lane, committed or not, that no Files: or Shared: line under ## Constraints names
              (an exact path or matching glob) stops it: `scope: stopped: host-loaded root files ...` naming each (T-1462).
              The marker guard (below) covers a ticketed lane too (T-1186): a conflict marker in the staged change stops
              here, `commit: stopped: conflict marker in <path> (staged): <line>; nothing committed`.
  gate files  (T-1298, main_checks) only with gate_files: when the lane changes, deletes or renames a file it matches, land_gate: first runs on
              the merged code with each such file as into has it; a file only the lane has stays. It runs in a detached tree of its own,
              <lanes root>/finish-checks/<lane>/tree, removed after green and red, and by the next finish when this one was killed. Red stops
              before anything merges: `gate files: stopped: main's own checks refused the change to <files>; ...`, its log beside that
              tree. It reads and writes no receipt, and step 4 runs the normal gate after a green one all the same. --approved "<who: why>" lands
              a refused lane on the normal gate alone, kept as in step 2; when the approval already covers loosened checks, only a refusal an
              earlier finish printed for the same lane content. A retry checks a hand resolution against into before settle (T-1527).
              finish --no-ticket runs it too, on its scratch merge, with no --approved.
              With gate_prompts: skip this extra run if the only changed gate file is listed and only adds JSON probes for
              plugin:skill pairs whose plugins/<plugin>/skills/<skill>/SKILL.md is new in this merge. The normal gate still runs.
  4. land     fanout.py land <branch> --ticket <id> --integration finish/<lane> --lanes-dir <lanes root>/finish/<lane>
              --base <into> --rewrite-refs (--lane solo for a solo lane, --gate <land_gate:> when the settings set it,
              default none): the merge with its conflict rules, the record carry, the gate and the ticket close stay
              fanout's. Skipped when the branch is already in into or in finish/<lane>. Before the merge the marker
              guard reads <into>..<branch> (T-1186): a conflict marker any commit added stops it, `land: stopped:
              conflict marker in <path> at <sha7> <subject>: <line>; nothing merged`. With write_areas: on (T-1288) a red gate, here
              or in settle, says so with its log and that into did not move, and a finish/<lane> without the lane's present tip (the
              lane was fixed after a stop) is retired behind an archive ref first, so the merge starts again from into.
              A conflict is resolved in the finish tree (T-1311): git merge <branch> there, resolve, commit, then finish again. A merge still
              open there stops first (rule_open_merge): `land: stopped: <tree> holds a merge ...` names the files still in conflict, or
              the command that commits it. With write_areas: on each commit there that finish did not make is checked before into moves
              (rule_by_hand, T-1528). After an interrupt, an unrecorded conflict merge may include generated changes only
              if repeating the landing merge produces the same complete tree. For manual commits, finish prints
              `finish tree: <sha7> changed <path>` per file beyond what git makes of the merge, each of which needs the lane's
              claim; a merge that resolves a conflict changes only the files that were in conflict, which holds for the roadmap and
              lane_generated: files too (T-1340). In a commit that resolves none these two and the ticket's records need no claim.
  5. settle   fanout.py settle finish/<lane> (--forward --gate <land_gate:> with a gate): into fast-forwards and the
              integration tree closes; the per-lane lanes dir goes. The gate of step 4 is not run again (T-1303) when it was green and
              only plain files in the ticket's folder and under lane_generated: changed since its merge, and the notes file by the section close adds for it: `settle: gate not run again:
              ... (receipt <path>, log <path>)`. Any other change, a merge of into, a new land_gate:, a run that was red, printed nothing,
              was stopped or passed only with a flaky test, and gate_receipts: off run it again. Skipped when finish/<lane> does not exist. With no
              gate and into moved past finish/<lane> (a rerun after a stop), finish first merges into into it in its
              tree, the generated files resolved as a land does (fanout.merge_generated), and commits (T-0595).
  6. close    when the ticket in main is not done or dropped (a merge made by hand, a land stopped after its merge):
              carry the lane's records into main (carry_records), tickets.py close <slug> --rewrite-refs (the verdict
              gate), and commit what it changed as `close <id>`. Here and at land each warning of the close is printed, and the
              source issues still open (T-1330).
  7. lane     close_lane (landed by ancestry), then commit what that close wrote in main as `<id>: lane <lane> closed`,
              a tracked path in an ignored directory included; a failed commit stops (T-0595).
  8. backup   only with --backup REMOTE/REF: git push REMOTE <tip of into>:REF (refs/heads/ added to a bare REF)
              in a detached background process (T-0800), printed `backup: pushing <into> to <remote> <ref> in the
              background; log <git common dir>/sdlc-backup.log`; finish does not wait, and the log ends `exit <code>`.
              On failure keep both attempts in a separate log beside it, with the commit, active Git locks
              and processes in the checkout at failure time. Retry once with the same commit (T-1418).
              A later finish whose log ends `exit <code>` nonzero prints `backup: previous push failed (exit N), see
              <log>` after its steps and exits 1 at least (T-0802).
              Without it nothing is pushed.
  A lane already gone with a landed archive ref prints `finish: <lane> is already finished (archive <ref>)` and exits 0,
  after the backup step when --backup is given. That step pushes only for a lane whose newest landing was into the branch of the main
  checkout; for another it stops with `backup: stopped: <lane> landed into <into>, not <main>, ...`, exit 1, nothing pushed (T-1331).
  --no-ticket (T-0821, T-0872 for #92): a lane whose record lists no local ticket (a live or integration lane) lands into
  the record's into, which may be any local branch (a live lane opened --into <b>), with no record, verdict or close:
  verdict (a hash_bound: path needs --verifier-agent-id with a pass), commit (`lane <lane>`), land, settle, lane, backup.
    verdict       with write_areas: on (T-1331) that pass counts only for the commit it judged: the line `Review sha: <sha>` of the last message the
                  verifier was sent before its final one. A pass with no such line, or a lane that differs from that commit in any file,
                  uncommitted work and a merge of main included, stops: `verdict: stopped: pass (agent <ID>) ...; nothing committed or merged`.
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
                  nothing merged, unless every conflicted path matches a merge_union: glob, or a lane_generated: glob with
                  lane_regenerate: set. A merge_union: path is merged by union, printed `land: union-merged <paths>` (T-1331). A
                  generated one takes into's side (removed when into lacks it), lane_regenerate runs through the shell (sh, as
                  lane_setup) in the scratch tree, and every path the globs match is staged, printed `land: regenerated <paths>
                  (<cmd>)`. The marker guard reruns over the staged merge, after a union merge_union_gate: has to pass, and the
                  merge commits. Any other conflicted path stops: `conflict in <path> (not a lane_generated: or merge_union: path);
                  nothing merged`. Then the land_gate: runs there as fanout.py land runs it (through gate_lock.py unless
                  SDLC_GATE_SLOTS=0). A gate that ran no tests is no pass, one that waited for a slot is not called red, and a red one
                  names its log, <lanes root>/finish-checks/<lane>/land-gate.log, kept until the lane lands, and with write_areas: on
                  the way on as in step 4 (T-1331).
    settle        into fast-forwards to the gated merge: merge --ff-only in the worktree that has into checked out (the
                  main checkout for main), else update-ref from its old sha; into only ever moves by fast-forward.
    after-land    each lane_after_land: command, in order, through the shell (sh) in that worktree, only on the run that
                  fast-forwarded into; `after-land: ok (<cmd>)` each, or `after-land: failed rc=<n> (<cmd>)` and the rest
                  skipped. A failure keeps the landing, the lane still closes, and finish exits 1 (`finish: <lane>
                  landed and closed, but lane_after_land failed; ...`): rerun the command by hand. No worktree holding
                  into prints `after-land: skipped (no worktree has <into> checked out)`. When that run ended before they did, the next
                  finish runs none, prints `after-land: did not run, or not to the end: ...: <commands>`, closes the lane and exits 1 (T-1331).
  On Codex these commands write .git and trees outside the checkout: run finish with full access (plugins/sdlc AGENTS.md
  Lanes).
"""}

MARKER_RE = re.compile(r'^\+\+?(<<<<<<<|>>>>>>>)( |$)')  # T-0872: agents/planner.md's conflict-marker pattern over a diff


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


def finish_tree(top, integ):
    """The path of the worktree that has finish/<lane> (integ) checked out, or None."""
    return next((w['path'] for w in worktrees(top) if w['branch'] == integ and os.path.isdir(w['path'])), None)  # HAND-LOST


def finish_commits(run):
    """T-1311: the commits of finish/<lane> that neither the lane nor into holds, oldest first."""
    return (out(run.top, 'rev-list', '--reverse', '--topo-order', f'refs/heads/finish/{run.name}', f'^refs/heads/{run.branch}', f'^refs/heads/{run.into}') or '').split()


def noted(run, step):
    """T-1311: step(), with each commit it makes on finish/<lane> noted in <lanes dir>/commits: rule_by_hand checks the others."""
    old = finish_commits(run)
    got = step()
    new = [c for c in finish_commits(run) if c not in old]  # HAND-NEW
    if new:  # HAND-NONE
        run.ldir.mkdir(parents=True, exist_ok=True)  # HAND-FOLDER
        with open(run.ldir / 'commits', 'a', encoding='utf-8') as f:
            f.write('\n'.join(new) + '\n')
    return got


def hand_changes(wt, commit):
    """T-1311: (paths, conflicts, tree) of a commit: the files it changes beyond tree, which is its first parent or, for a merge of two, what
    git makes of that merge again; conflicts are the files git could not merge there. Raises LaneError when git cannot say."""
    parents, conflicts = (out(wt, 'rev-list', '--parents', '-n', '1', commit) or '').split()[1:], set()
    if not parents:  # HAND-ROOT
        raise LaneError(f'{commit[:7]} has no parent to compare it with')
    tree = parents[0]
    if len(parents) == 2:  # HAND-MERGE
        r = git(wt, 'merge-tree', '--write-tree', '--name-only', '-z', '--no-messages', *parents)
        if r.returncode not in (0, 1):  # HAND-REPEAT
            raise LaneError(f'cannot repeat the merge {commit[:7]}: {err(r)}')
        tree, *names = r.stdout.split('\0')
        conflicts = {p for p in names if p}
    r = git(wt, 'diff-tree', '-r', '-z', '--no-renames', '--name-only', tree, commit)
    if r.returncode:  # HAND-READ
        raise LaneError(f'cannot read {commit[:7]}: {err(r)}')
    return {p for p in r.stdout.split('\0') if p}, conflicts, tree


HOST_ROOT = re.compile(r'(\.mcp\.json|AGENTS\.md|CLAUDE\.md|\.(claude|agents|codex)/.+)')  # T-0938: host-loaded at the root


def named_in(text, path):
    """T-1462: only a direct Files or Shared line in Constraints can allow a host file."""
    text = re.sub(r'<!--.*?(?:-->|\Z)', '', text, flags=re.S)
    fence = None
    constraints = False
    for line in text.splitlines():
        if fence:
            if re.fullmatch(r'\s*' + fence + fence[0] + r'*\s*', line):
                fence = None
            continue
        mark = re.match(r'\s*(`{3,}|~{3,})', line)
        if mark:
            fence = mark[1]
        elif re.match(r'\s*#{1,6}\s', line):
            constraints = line.strip().lower() == '## constraints'
        elif constraints and line == line.lstrip():
            for label in (FILES_LABEL, SHARED_LABEL):
                for glob in map(claim_path, listed(line, label)):
                    if glob and covers(glob.split('/'), path.split('/')):
                        return True
    return False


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
    return sorted(p for p in paths if HOST_ROOT.fullmatch(p) and not named_in(text, p))


def finished(top, target):
    """The newest archive entry of a lane that finish (or any landed close) already removed, else None."""
    rows = [e for e in archive_entries(top) if (e['branch'] == target or e['branch'].endswith('/' + target))
            and not e['branch'].startswith('finish/') and e['reason'] != 'discarded']
    return max(rows, key=lambda e: e['time'], default=None)  # BACKUP-NEWEST: a lane name is used again


def backup_log(top):
    return Path(top, out(top, 'rev-parse', '--git-common-dir') or '.git', 'sdlc-backup.log').resolve()


def failed_backup(top):
    """(exit code, log path) when the last background push ended nonzero (T-0802), else None: no log, a push still
    running (no `exit` line yet) and `exit 0` are all fine."""
    log = backup_log(top)
    try:
        last = log.read_text(errors='replace').rstrip().rsplit('\n', 1)[-1]
    except OSError:
        return None
    m = re.fullmatch(r'exit (\d+)', last)
    return (int(m.group(1)), log) if m and int(m.group(1)) else None


# Each push writes its own file. A simultaneous finish can change the latest log without
# truncating this one. Keep the separate name on failure, even when the retry succeeds.
BACKUP_PUSH = r"""
git push -- "$1" "$2:$3"
rc=$?
if [ "$rc" -ne 0 ]; then
    printf '\nfirst exit %s, commit %s, activity at %s (UTC)\n' "$rc" "$2" "$(date -u +%FT%TZ)"
    for lock in "$4"/*.lock "$4"/gc.pid "$4"/objects/pack/*.lock "$4"/refs/heads/*.lock; do
        if [ -f "$lock" ]; then printf 'active: %s\n' "$lock"; fi
    done
    echo 'processes with the checkout as working directory (pid and command name):'
    if command -v lsof >/dev/null; then
        if [ "$(uname)" = Darwin ]; then
            # Match the physical directory ourselves: -b skips the stat needed for a path operand.
            # lsof doubles literal backslashes in name fields.
            folder=$(pwd -P | sed 's/\\/\\\\/g')
            lsof -b -w -nP -a -d cwd -Fpcn | checkout="$folder" awk '
                /^p/ { pid = $0; cmd = "" }
                /^c/ { cmd = $0 }
                /^n/ && substr($0, 2) == ENVIRON["checkout"] { print pid; print cmd; found = 1 }
                END { exit !found }
            ' || echo 'no process information available'
        else
            # Linux lsof -b with "." loses every match, even in a local checkout.
            lsof -nP -a -d cwd -Fpc . || echo 'no process information available'
        fi
    else
        echo 'lsof unavailable'
    fi
    echo "retrying commit $2 once"
    git push -- "$1" "$2:$3"
    rc=$?
else
    rm -f -- "$5"
fi
printf '\nexit %s\n' "$rc"
"""


def push_backup(top, branch, backup, say, private_slug=None):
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
    tip = out(top, 'rev-parse', '--verify', f'refs/heads/{branch}')
    if not tip:
        say(f'backup: stopped: cannot resolve {branch}')
        return 1
    if private_slug is not None:
        try:
            tickets.private_notes_path(Path(top), private_slug, tip)
        except (tickets.Fail, OSError) as e:
            say(f'backup: stopped: {e}')
            return 1
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=log.parent, prefix='sdlc-backup-', suffix='.log', delete=False) as f:
            latest = Path(f.name + '.latest')
            os.link(f.name, latest)
            os.replace(latest, log)
            f.write(f'git push {remote} {tip}:{dst} (refs/heads/{branch})\n')
            f.flush()
            subprocess.Popen(['sh', '-c', BACKUP_PUSH, 'backup', remote, tip, dst, str(log.parent), f.name],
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
           verifier_agent_id=None, no_ticket=False, allow_root=False, force=False, approved=None, private_notes=False):
    """Finish one lane end to end (see the docstring, finish); say prints each step's line. Returns the exit code, 1
    at least when the previous background backup push failed (T-0802): read before this run's own push rewrites the log."""
    prev = failed_backup(Ctx(cwd).top)
    rc = finish_steps(target, backup, transcript, verifier_transcript, cwd, say, solo_agent_id, verifier_agent_id, no_ticket, allow_root,
                      force, approved, private_notes)
    if prev:
        say(f'backup: previous push failed (exit {prev[0]}), see {prev[1]}')
    return rc or (1 if prev else 0)


def finish_steps(target, backup, transcript, verifier_transcript, cwd, say, solo_agent_id, verifier_agent_id, no_ticket=False, allow_root=False,
                 force=False, approved=None, private_notes=False):
    """Find the lane and run RULES on it in order, those of the other form left out. The first one that stops ends the run."""
    if private_notes and no_ticket:
        say('finish: --private-notes needs a ticket')
        return 1
    ctx = Ctx(cwd)
    top = ctx.top
    lanes = discover(ctx)
    d, refusal = find(ctx, lanes, str(target))
    if refusal:
        gone = finished(top, str(target))
        if not gone:
            say(refusal['message'])
            return refusal['rc']
        private_slug = None
        if backup:
            marker = ctx.common / f'sdlc-private-{gone["sha"]}'
            if marker.is_file():
                try:
                    private_slug = marker.read_text(encoding='utf-8')
                except OSError as e:
                    say(f'backup: stopped: {e}')
                    return 1
            elif private_notes:
                say('backup: stopped: cannot apply --private-notes after a public close')
                return 1
        if backup and short_branch(gone['into']) != ctx.main:  # BACKUP-INTO
            say(f'backup: stopped: {target} landed into {gone["into"] or "a branch its archive does not name"}, not {ctx.main}, the branch of the main checkout; '
                'nothing pushed, so push that branch yourself')
            return 1
        if push_backup(top, ctx.main, backup, say, private_slug):  # a rerun after the lane step still owes the backup
            return 1
        say(f'finish: {target} is already finished (archive {gone["ref"]})')
        return 0
    form = NO_TICKET if no_ticket else TICKET
    run = Landing(ctx, lanes, d, say, backup=backup, transcript=transcript, verifier_transcript=verifier_transcript, solo_agent_id=solo_agent_id,
                  verifier_agent_id=verifier_agent_id, force=force, approved=approved, allow_root=no_ticket and allow_root)  # LIST-ROOT
    # Per-worktree Git metadata survives a stop, including a discarded integration tree,
    # and disappears with the lane. A later lane with the same name starts fresh.
    run.private_notes = False
    if not no_ticket and d['exists'] and d['owner']:
        gitdir = out(run.tree, 'rev-parse', '--absolute-git-dir')
        if not gitdir:
            return run.stop('lane', 'cannot read the lane Git directory')
        marker = Path(gitdir) / 'sdlc-private-notes'
        try:
            if private_notes:
                marker.touch()
            run.private_notes = marker.is_file()
        except OSError as e:
            return run.stop('lane', f'cannot remember --private-notes: {e}')
    try:
        for rule in RULES:
            if rule.only not in (None, form) or rule.merging and run.merged:  # LIST-SKIP
                continue
            rc = rule.check(run)
            if rc:  # LIST-STOP
                return rc
    finally:
        run.drop()  # LIST-DROP
    if run.after_why:  # T-0872: the landing is kept; the after-land command is the user's to run
        say(f'finish: {run.name} landed and closed, but lane_after_land {run.after_why}')
        return 1
    say(f'finish: {run.name} done')
    return 0


TICKET, NO_TICKET = 'with a ticket', 'with no ticket'  # the two forms of finish


class Landing:
    """One finish run: what its rules read, and what each leaves for the later ones."""

    def __init__(self, ctx, lanes, d, say, **options):
        vars(self).update(options, ctx=ctx, top=ctx.top, lanes=lanes, d=d, say=say)
        self.name, self.tree, self.branch, self.into = d['lane'], Path(d['path']), d['branch'], d['into']
        self.ids = [str(t) for t in d['tickets'] if LOCAL_ID.fullmatch(str(t))]
        self.gate, self.ldir = land_gate(ctx), ctx.root / 'finish' / d['lane']
        # the ticket form sets these to its ticket's: the id, its folder in the lane, its handoff.md, the lane's commit message and what its later ones start with
        self.tid = self.own = self.handoff = None
        self.message, self.tag = f'lane {self.name}', ''
        self.scratch, self.after_why = None, ''
        self.checks = ctx.root / 'finish-checks' / self.name  # beside the trees finish makes: the logs of red gates, and the after-land commands still due

    def close_script(self, argv, cwd):
        # fanout land inherits this ticket-specific choice into its tickets.py close.
        if not self.private_notes:
            return script_run(argv, cwd)
        env = dict(os.environ, SDLC_PRIVATE_NOTES=self.tid, SDLC_PRIVATE_TOP=str(self.top))
        return subprocess.run([sys.executable, *argv], cwd=str(cwd), capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, env=env)

    def stop(self, step, why):
        self.say(f'{step}: stopped: {why}; fix it, then rerun lanes.py finish {self.name}: done steps are skipped')
        return 1

    def drop(self):
        """Remove the scratch tree of a merge with no ticket."""
        if self.scratch and self.scratch.exists():  # LIST-LOST
            git(self.top, 'worktree', 'remove', '--force', str(self.scratch))
            shutil.rmtree(str(self.scratch), ignore_errors=True)


def is_in(top, commit, ref):
    return git(top, 'merge-base', '--is-ancestor', commit, ref).returncode == 0


# The rules of a landing, each once; RULES below has their order. A rule returns the exit code that ends the run, or 0 or None to go on.

def rule_tree(run):
    """The lane is one of the plugin's, its tree is there, and finish does not run from it."""
    d, stop = run.d, run.stop
    if not d['owner']:
        run.say(f'not a plugin lane: {d["path"]}')
        return 2
    if not d['exists']:
        return stop('lane', f'no tree at {d["path"]}')
    if run.ctx.current and samepath(run.tree, run.ctx.current):
        return stop('lane', f'run finish from the main checkout {run.top}, not from the lane it removes')


def rule_ticket(run):
    """The lane has one local ticket and lands into the branch of the main checkout."""
    ctx, tree, stop = run.ctx, run.tree, run.stop
    if run.into != ctx.main:
        return stop('lane', f'the lane lands into {run.into}, not {ctx.main} (the branch of the main checkout {run.top})')
    if len(run.ids) != 1:
        return stop('lane', f'finish takes a lane with one local ticket; the record lists {run.ids or "none"}')
    tid = run.tid = run.ids[0]
    try:
        ltdir = tickets.ticket_dir(tree / '.sdlc')
        run.slug, meta = next((s, m) for s, m in tickets.load(ltdir) if m.get('id') == tid)
    except (tickets.Fail, StopIteration):
        return stop('lane', f'no ticket {tid} under {tree / ".sdlc"}')
    run.folder, run.trel = ltdir / run.slug, ltdir.relative_to(tree)
    run.own, run.handoff = (run.trel / run.slug).as_posix(), run.folder / 'handoff.md'
    if run.private_notes:
        try:
            for checkout in (tree, Path(run.top)):
                tickets.private_notes_path(checkout, run.slug, 'HEAD')
        except (tickets.Fail, OSError) as e:
            return stop('lane', str(e))
    run.tag, run.message = f'{tid}: ', f'{tid}: {meta.get("title") or ""}'
    run.rfolder = owner_root('records', tree).parent / run.folder.relative_to(tree)  # T-0752: the tree that owns the records


def rule_no_ticket(run):
    """T-0872: the lane has no local ticket and lands into its own into, main or not (a live lane --into <branch>)."""
    top, b, into, stop = run.top, run.branch, run.into, run.stop
    if run.ids:
        return stop('lane', f'--no-ticket takes a lane with no local ticket; the record lists {", ".join(run.ids)}')
    if not has_ref(top, f'refs/heads/{into}'):
        return stop('lane', f'the lane lands into {into}, which is no local branch')
    run.base = out(top, 'merge-base', f'refs/heads/{into}', f'refs/heads/{b}')
    if not run.base:
        return stop('lane', f'no merge base of {b} and {into}')


def rule_claims(run):
    why = claims_stop(run.ctx, run.lanes, run.d, run.say, run.own)
    return run.stop('claims', why) if why else 0


def rule_gate_line(run):
    why = gate_stop(run.ctx, run.d, run.say)
    return run.stop('gate', why) if why else 0


def rule_record(run):
    """Record each pending verifier dispatch, then the solo (dispatch.py record prices its row once, T-0350)."""
    top, tree, stop, done = run.top, run.tree, run.stop, []
    rdir = order.records_dir(run.rfolder)
    pending = sorted(rdir.glob('*.dispatch.json')) + sorted(rdir.glob('step-*/*.dispatch.json')) if rdir.is_dir() else ()
    for df in pending:  # T-1002: a chain ticket's step verifiers dispatch from step-<n>/
        rec = read_json(df) or {}
        if rec.get('role') == 'verifier':
            att = read_json(rec.get('attempt_file') or '') or {}
            if att.get('status') not in ('running', 'limit-stopped'):
                continue
            aid, extra, why = run.verifier_agent_id, *agent_flags(run.verifier_agent_id, run.verifier_transcript)
        elif rec.get('role') == 'solo':
            aid, extra, why = run.solo_agent_id, *agent_flags(run.solo_agent_id, run.transcript)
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
    run.say('record: ' + ('; '.join(done) or 'nothing pending'))


def rule_verdict(run):
    """The newest verifier result of the lane's records dir passes, for the commit it judged; a chain ticket (live step-<n>/ dirs) needs each
    step's newest verifier to pass, as tickets.py close does (T-1002)."""
    ctx, d, trel, slug, rfolder, stop = run.ctx, run.d, run.trel, run.slug, run.rfolder, run.stop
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
    import dispatch  # same scripts/ dir; local as in agent_flags
    changed = [f'{Path(p).parent.name}/{Path(p).name}' for p in passes
               if dispatch.report_changed(read_json(Path(p).with_suffix('.attempt.json')) or {}, Path(p))]  # REPORT-CHANGED
    if changed:
        return stop('verdict', f'{", ".join(changed)} differs from the report dispatch.py record stored; nothing committed or merged; '
                               'verify again with a new dispatch.py prepare verifier')
    why = moved_since(d, (trel / slug).as_posix(), passes) if ctx.cfg['write_areas'] else None  # PIN-FINISH
    if why:  # T-1287: a pass counts only for the commit it judged
        return stop('verdict', f'{why}; nothing committed or merged')
    run.say(said)
    run.passes = passes


def rule_hash_bound(run):
    """A lane that touches a hash_bound: path has a pass verdict from the verifier --verifier-agent-id names (T-0821)."""
    import steps  # same scripts/ dir; local because steps is heavy
    stop = run.stop
    try:
        hits = steps.declared_hits(str(run.tree), tickets.hash_bound_globs(Path(run.top) / '.sdlc'), run.base, untracked=True)
    except ValueError as e:
        return stop('verdict', f'cannot read the hash_bound paths: {e}')
    if not hits:
        run.say('verdict: none needed (no ticket, no hash_bound path)')
        return 0
    if not run.verifier_agent_id:
        return stop('verdict', f'the lane touches hash_bound paths {", ".join(hits)}; land it with a pass verdict '
                               f'(--verifier-agent-id ID); nothing merged')
    verdict, why = transcript_verdict(run.verifier_agent_id, run.verifier_transcript)
    if verdict != 'pass':
        return stop('verdict', f'{why or verdict} (hash_bound paths {", ".join(hits)}); nothing merged')
    if run.ctx.cfg['write_areas']:  # JUDGED-ON
        why = changed_since(run.d, judged_commit(run.verifier_agent_id, run.verifier_transcript), f'pass (agent {run.verifier_agent_id})',
                            "commit the lane's work and verify again, with the line `Review sha: <that commit>` in the verifier's brief")
        if why:  # JUDGED-STOP: T-1331, as T-1287 for a ticket
            return stop('verdict', f'{why}; nothing committed or merged')
    run.say(f'verdict: pass (agent {run.verifier_agent_id}, hash_bound paths {", ".join(hits)})')


def rule_loosened(run):
    why = loosened_stop(run.ctx, run.d, run.say, run.passes, run.rfolder, run.approved)
    return run.stop('loosened', why) if why else 0


def rule_scope(run):
    """A host-loaded root file lands only when the ticket's handoff names it (T-0938), or with no ticket on purpose, with --allow-root (T-0942)."""
    stray = [] if run.allow_root else stray_root(run.tree, run.into, run.handoff)  # STRAY-ROOT
    if stray:
        unnamed, how = (f'the {run.tid} handoff does not name', 'name each under ## Constraints on a Files: or Shared: line') if run.tid else \
            ('with no ticket handoff to name them', 'land them on purpose with --allow-root')
        return run.stop('scope', f'host-loaded root files {unnamed}: {", ".join(stray)}; remove them from the lane, or {how}; nothing committed or merged')


def rule_checkout(run):
    ctx, d = run.ctx, run.d
    moved = identity_block(ctx, d)  # FINISH-IDENTITY
    if moved:  # T-1278: a commit made here would not be on the lane's branch
        return run.stop('lane', f'{moved[1]}; nothing committed or merged')


def rule_in_use(run):
    ctx, tree, force = run.ctx, run.tree, run.force
    held = None if force else tree_block(ctx, str(tree), asked=True)  # FINISH-CHECK
    if held:  # T-1262: the lane step would stop on it after the merge
        return run.stop('lane', f'{held[1]}; nothing committed or merged (--force removes it with the lane)')


def rule_commit(run):
    """The lane's uncommitted work becomes one commit, with no log or lock file in it and no conflict marker (T-0872, T-1186)."""
    tree, stop = run.tree, run.stop
    if run.private_notes:
        try:
            tickets.private_notes_path(tree, run.slug)
        except (tickets.Fail, OSError) as e:
            return stop('commit', str(e))
    if not porcelain(tree):
        run.say('commit: clean')
        return 0
    r = git(tree, 'add', '-A', '--', '.', ':(exclude,glob)**/*.log', ':(exclude,glob)**/.run.lock',
            ':(exclude,glob)**/*.running')
    if r.returncode:
        return stop('commit', err(r))
    hit = diff_markers(git_text(tree, 'diff', '--cached', *DIFF_FLAGS))  # MARKER-STAGED
    if hit:
        return stop('commit', f'conflict marker in {hit[1]} (staged): {hit[2]}; nothing committed')
    if git(tree, 'commit', '-q', '-m', run.message).returncode:
        return stop('commit', 'git commit failed')
    run.say(f'commit: {out(tree, "rev-parse", "--short=7", "HEAD")} {run.message}')


def rule_landed(run):
    """No merging rule runs for a lane whose commits are in into: finish goes on from there after a stop, or after a merge made by hand."""
    b, into = run.branch, run.into  # run.merged: into, or finish/<lane> of an earlier run, holds the lane's commits
    run.tip = out(run.top, 'rev-parse', '--verify', f'refs/heads/{b}^{{commit}}')
    if not run.tip:
        return run.stop('land', f'no branch {b}')
    run.merged = is_in(run.top, run.tip, f'refs/heads/{into}')
    if run.merged:
        run.say(f'land: skipped ({b} is in {into})')


def rule_open_merge(run):
    """T-1311: a merge left open in the finish tree is committed there, setting on or off, so a conflict resolved by hand is not thrown away."""
    top, b, integ = run.top, run.branch, f'finish/{run.name}'
    wt = finish_tree(top, integ)
    theirs = wt and out(wt, 'rev-parse', '--verify', '-q', 'MERGE_HEAD')
    if not theirs:  # OPEN-MERGE
        return 0
    commit = f'git -C {shlex.quote(wt)} commit --no-edit'
    if not (is_in(top, run.tip, theirs) or is_in(top, run.tip, f'refs/heads/{integ}')):  # OPEN-TIP: rule_land starts again without the present lane
        commit += f' && git -C {shlex.quote(wt)} merge --no-edit {shlex.quote(b)}'
    left = [p for p in git(wt, 'diff', '-z', '--name-only', '--diff-filter=U').stdout.split('\0') if p]
    if left:  # OPEN-LEFT
        return run.stop('land', f'{wt} holds a merge with unresolved conflicts in {", ".join(left)}: resolve them and `git add` them there, then `{commit}`')
    return run.stop('land', f'{wt} holds a merge whose conflicts are resolved: commit it there with `{commit}`')


def rule_own_checks(run):
    """Main's own checks (T-1298) on a merge main_checks makes. An approval kept in the ticket's folder lands with the lane."""
    ctx, d, top, tree, into, stop, integ = run.ctx, run.d, run.top, run.tree, run.into, run.stop, f'refs/heads/finish/{run.name}'
    if is_in(top, run.tip, integ) and (is_in(top, f'refs/heads/{into}', integ) or manual_commits(run)):  # CHECKS-AGAIN: rule_by_hand checks a manual resolution before settle
        return 0
    why = main_checks(ctx, d, out(top, 'rev-parse', f'refs/heads/{into}'), run.tip, run.say, run.rfolder, run.approved)
    if why:
        return stop('gate files', why)
    if porcelain(tree):  # CHECKS-IN-PLACE: records kept in the ticket folder are tracked, so the approval lands with the lane
        if git(tree, 'add', '-A', '--', run.own).returncode or git(tree, 'commit', '-q', '-m', f'{run.tid}: approval').returncode:
            return stop('gate files', 'cannot commit the approval')


def rule_in_finish(run):
    """Nor for one an earlier run merged into finish/<lane>, from where rule_settle goes on."""
    b, integ = run.branch, f'finish/{run.name}'
    run.merged = is_in(run.top, f'refs/heads/{b}', f'refs/heads/{integ}')
    if run.merged:
        run.say(f'land: skipped ({b} is in {integ})')


def rule_markers(run):
    """A conflict marker any lane commit added (a rebase or merge continued over one) never reaches into (T-0872 #92, T-1186 #521)."""
    b, into, stop = run.branch, run.into, run.stop
    log = git_text(run.top, 'log', '--reverse', '--cc', *DIFF_FLAGS, '--format=%x00%h %s', f'refs/heads/{into}..refs/heads/{b}')
    if log is None:
        return stop('land', f'cannot read the commits {into}..{b}; nothing merged')
    hit = diff_markers(log)  # MARKER-RANGE
    if hit:
        return stop('land', f'conflict marker in {hit[1]} at {hit[0]}: {hit[2]}; nothing merged')


def rule_land(run):
    """fanout.py land into finish/<lane>: the merge, the generated-file handling, the record carry, the land_gate and the ticket's close."""
    ctx, d, top, name, b, into, tid, gate, ldir, say, stop = (
        run.ctx, run.d, run.top, run.name, run.branch, run.into, run.tid, run.gate, run.ldir, run.say, run.stop)
    integ = f'finish/{name}'
    if ctx.cfg['write_areas'] and has_ref(top, f'refs/heads/{integ}'):  # LAND-FRESH
        line, why = fresh_land(ctx, name, integ)
        if why:
            return stop('land', why)
        say(line)
    argv = [str(HERE / 'fanout.py'), 'land', b, '--ticket', tid, '--integration', integ, '--lanes-dir', str(ldir),
            '--base', f'refs/heads/{into}', '--rewrite-refs']
    argv += ['--lane', 'solo'] if d['kind'] == 'solo' else []
    argv += ['--gate', gate, '--receipt'] if gate else []  # ONCE-RECEIPT
    script_run = run.close_script
    r = noted(run, lambda: script_run(argv, top))  # HAND-LAND
    if r.returncode:
        return stop('land', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))  # LAND-RED
    say(f'land: merged {b} into {integ}' + (f' (gate: {gate})' if gate else ' (no land_gate)'))
    for line in ticket_notes(r, land=True):  # NOTES-LAND: the land closed the ticket
        say(line)


def manual_commits(run):
    note = run.ldir / 'commits'
    made = note.read_text().split() if note.is_file() else []
    return [c for c in finish_commits(run) if c not in made]  # HAND-MADE


def repeats_land(run, commit):
    """T-1528: replay only a merge of this lane into its target, including fanout's generated files."""
    import fanout
    top = run.top
    parents = (out(top, 'show', '-s', '--format=%P', commit) or '').split()
    if len(parents) != 2 or parents[1] != run.tip or not is_in(top, parents[0], f'refs/heads/{run.into}'):
        return False
    with tempfile.TemporaryDirectory(dir=run.ctx.root) as td:
        tree = Path(td) / 'tree'
        if git(top, 'worktree', 'add', '-q', '--detach', str(tree), parents[0]).returncode:
            return False
        try:
            root = tree / '.sdlc'
            if fanout.merge_generated(tree, parents[1], root, union=tickets.merge_union_globs(root)) is not None:
                return False
            expected = out(tree, 'write-tree')
            return bool(expected) and expected == out(top, 'rev-parse', f'{commit}^{{tree}}')
        finally:
            git(top, 'worktree', 'remove', '--force', str(tree))


def rule_by_hand(run):
    """T-1311: with write_areas: on, what a commit in the finish tree that finish did not make changes beyond its merge is printed and needs the
    lane's claim, except the roadmap, which each land writes again, and what unclaimed() lets pass. A resolved conflict changes only the files that were in
    conflict, claimed, generated (T-1340) or not."""
    ctx, d, integ, trel, slug = run.ctx, run.d, f'finish/{run.name}', run.trel, run.slug
    manual = manual_commits(run)
    if not manual:
        return 0
    wt, loose = finish_tree(run.top, integ) or run.top, set()
    resolved = set()
    try:
        for c in manual:
            if not ctx.cfg['write_areas']:  # HAND-SETTING
                continue
            paths, conflicts, merged = hand_changes(wt, c)
            if conflicts and paths - conflicts and repeats_land(run, c):
                run.say(f'finish tree: {c[:7]} matches the repeated landing merge including generated files')
                continue
            resolved.update(conflicts)
            for p in sorted(paths):
                run.say(f'finish tree: {c[:7]} changed {p}' + (' (it was in conflict)' if p in conflicts else ''))
            extra = sorted(paths - conflicts) if conflicts else []
            if extra:  # HAND-CONFLICT
                return run.stop('land', f'{c[:7]} in {wt} resolves a conflict in {", ".join(sorted(conflicts))} and also changes {", ".join(extra)}; put that back as the '
                                        f'merge gives it with `git -C {shlex.quote(str(wt))} restore --source {merged[:12]} --staged --worktree -- {shlex.join(extra)}`, '
                                        f'amend that commit, and make the change in the lane; {run.into} did not move')
            rest = paths - {tickets.layout_paths(Path(wt) / '.sdlc').roadmap.relative_to(wt).as_posix()}  # HAND-ROADMAP
            for folder in (slug, f'.{slug}'):  # HAND-CLOSED: the close renames the ticket's folder
                rest = set(unclaimed(ctx, run.lanes, d, (trel / folder).as_posix(), rest))
            loose |= rest
    except (LaneError, tickets.Fail) as e:  # HAND-UNSURE
        return run.stop('land', f'cannot check the commits made by hand in {wt}: {e}; {run.into} did not move')
    if loose:  # HAND-CLAIM
        names = sorted(loose)
        return run.stop('land', f'commits made by hand in {wt} change {len(names)} file{"s" if len(names) > 1 else ""} {run.name} did not claim: {", ".join(names)}; claim '
                                f'with `lanes.py claim {shlex.join([run.name, *names])}` (--append for one it only adds lines to), or take the change out of those '
                                f'commits; {run.into} did not move')
    return check_resolution(run, out(run.top, 'rev-parse', f'refs/heads/{integ}'), resolved)


def check_resolution(run, tip, resolved):
    """T-1527: check the final finish tree, including any follow-up commits. Neither its first parent nor the lane need be main."""
    top, ctx = run.top, run.ctx
    target = out(top, 'rev-parse', f'refs/heads/{run.into}')
    base = target and tip and out(top, 'merge-base', target, tip)
    if not base:
        return run.stop('land', f'cannot compare the resolution with {run.into}; {run.into} did not move')
    diff = git_text(top, 'diff', *DIFF_FLAGS, base, tip)
    if diff is None:
        return run.stop('land', f'cannot read the resolution at {tip}; {run.into} did not move')
    hit = diff_markers(diff, numbered=True)  # HAND-MARKER
    if hit:
        return run.stop('land', f'conflict marker in {hit[1]}: {hit[2]}; {run.into} did not move')
    why = loosened_stop(ctx, run.d, run.say, run.passes, run.rfolder, run.approved, (base, run.tip, tip, resolved))  # HAND-LOOSE
    if why:
        return run.stop('loosened', why)
    # If main moved, check its merge with this resolution, as settle --forward will do.
    start, ref = (tip, None) if target == base else (target, tip)
    why = main_checks(ctx, run.d, start, ref, run.say, run.rfolder, run.approved, target)  # HAND-GATE
    if why:
        return run.stop('gate files', why)


def rule_settle(run):
    """fanout.py settle: into fast-forwards to finish/<lane>, whose tree closes."""
    ctx, top, name, into, tid, trel, slug, gate, ldir, say, stop = (
        run.ctx, run.top, run.name, run.into, run.tid, run.trel, run.slug, run.gate, run.ldir, run.say, run.stop)
    integ = f'finish/{name}'
    if not has_ref(top, f'refs/heads/{integ}'):
        say(f'settle: skipped (no {integ})')
        return 0
    # a rerun after into moved past the land: with no gate, settle cannot --forward, so finish merges into first
    if not gate and not is_in(top, f'refs/heads/{into}', f'refs/heads/{integ}') and not is_in(top, f'refs/heads/{integ}', f'refs/heads/{into}'):
        why = noted(run, lambda: forward(top, integ, into, ldir))  # HAND-FORWARD
        if why:
            return stop('settle', why)
    argv = [str(HERE / 'fanout.py'), 'settle', integ] + (['--forward', '--gate', gate] if gate else [])
    if gate:  # T-1303: close may rename the ticket folder to .<slug>
        own = [f':(top,literal){(trel / n).as_posix()}' for n in (slug, f'.{slug}')]  # ONCE-FOLDER
        own += [f':(top,glob){g}' for g in ctx.cfg['lane_generated']]  # ONCE-GENERATED
        argv += [f'--records={p}' for p in own] + ['--notes-of', tid]  # ONCE-NOTES
    r = noted(run, lambda: script_run(argv, top))  # HAND-SETTLE
    if r.returncode:
        return stop('settle', (ctx.cfg['write_areas'] and red_gate(r, into, ldir)) or script_why(r))  # SETTLE-RED
    if ldir.is_dir() and not any(under(w['path'], ldir) for w in worktrees(top)):
        shutil.rmtree(str(ldir), ignore_errors=True)
    for line in re.findall(r'(?m)^gate not run again: .*$', r.stdout):  # ONCE-SAID
        say(f'settle: {line}')
    say(f'settle: {into} at {out(top, "rev-parse", "--short=7", "HEAD")}')


def rule_merge(run):
    """The lane merges into a detached scratch tree at into. A conflict in generated files is resolved by lane_regenerate: (T-0872), one in a merge_union:
    file by union (T-1331)."""
    ctx, top, b, into, stop = run.ctx, run.top, run.branch, run.into, run.stop
    scratch = run.scratch = run.ldir
    run.drop()  # MERGE-LEFT
    scratch.parent.mkdir(parents=True, exist_ok=True)
    r = git(top, 'worktree', 'add', '-q', '--detach', str(scratch), f'refs/heads/{into}')
    if r.returncode:
        return stop('land', err(r))
    r = git(scratch, 'merge', '--no-ff', '-q', '-m', f'Merge lane {run.name}', f'refs/heads/{b}')
    if r.returncode:
        why = resolve_conflicts(ctx, scratch, f'Merge lane {run.name}', err(r), run.say)
        if why:
            return stop('land', f'merging {b} into {into} failed: {why}')


def rule_own_checks_merged(run):
    """Main's own checks (T-1298) on the scratch merge. Nobody can approve a refusal here, since no ticket would keep the approval."""
    ctx, d, scratch, say = run.ctx, run.d, run.scratch, run.say
    why = main_checks(ctx, d, out(scratch, 'rev-parse', 'HEAD'), None, say)  # CHECKS-NT
    if why:
        return run.stop('gate files', f'{why}; nothing merged')


def rule_gate(run):
    """The land gate runs in the scratch tree, or a green receipt of it on the same tree counts (T-1269). What is no pass, and what a red one says, is as in
    fanout.py land (T-1331)."""
    scratch, gate, say = run.scratch, run.gate, run.say
    got = gate_receipt.reuse(scratch, [gate]) if gate else None
    if got:  # REUSE-FINISH
        note = gate_receipt.flaky_note(got)
        say(f"land: gate reused: {gate} (receipt {got['receipt']}, log {got['log']})" + (f': {note}' if note else ''))  # FLAKY-FINISH
    elif gate:
        import fanout  # same scripts/ dir; local because fanout imports lanes
        log = run.checks / 'land-gate.log'  # not in the scratch tree, which goes
        rc, text = run_gate(run.d, gate, scratch, log)
        waited = fanout.gate_timeout(rc, text)
        if waited:  # GATE-WAITED
            return run.stop('land', f'the land gate waited {waited} s for a slot and did not run; nothing merged')
        if fanout.gate_vacuous(rc, text, gate):  # GATE-EMPTY
            return run.stop('land', f'the land gate ran no tests: {gate} (log {log}); nothing merged')
        if rc:  # GATE-RED
            bad = fail_line(text)
            if run.ctx.cfg['write_areas']:  # GATE-WAY
                return run.stop('land', way_on(f'red: {gate} rc={rc} (log {log}){bad}', run.into, 'have a lane that needs a verdict verified again'))
            return run.stop('land', f'land gate red (exit {rc}, log {log}){bad}; nothing merged')
    run.commit = out(scratch, 'rev-parse', 'HEAD')
    run.drop()  # GATE-DROP


def rule_advance(run):
    """into fast-forwards to the gated merge, in the tree that holds it, so a live lane --into <b> lands too (T-0872)."""
    top, into, gate, say, cmds = run.top, run.into, run.gate, run.say, run.ctx.cfg['lane_after_land']
    if cmds:
        run.checks.mkdir(parents=True, exist_ok=True)
        (run.checks / 'after-land').write_text('; '.join(cmds), encoding='utf-8')  # AFTER-NOTE: before into moves, so no stop falls in between
    run.landed_tree, why = advance(top, into, run.commit)
    if why:
        return run.stop('settle', f'{into} cannot fast-forward to the gated merge {run.commit[:7]}: {why}')
    say(f'land: merged {run.branch} into {into}' + (f' (gate: {gate})' if gate else ' (no land_gate)'))
    say(f'settle: {into} at {out(top, "rev-parse", "--short=7", f"refs/heads/{into}")}')


def rule_after_land(run):
    """lane_after_land: runs where into is checked out. A failure keeps the landing and ends finish with exit 1 (T-0872). They run only in the finish that
    landed the lane; when that one ended before they did, the next names them and ends with exit 1 too (T-1331)."""
    cmds, due = run.ctx.cfg['lane_after_land'], run.checks / 'after-land'
    if run.merged:  # AFTER-LATER
        if due.is_file():  # AFTER-DUE
            run.say(f'after-land: did not run, or not to the end: the finish that landed {run.name} was cut short: {due.read_text(encoding="utf-8")}')
            run.after_why = f'did not run; run what the after-land line names where {run.into} is checked out'
        return
    if cmds and run.landed_tree:
        if after_land(cmds, run.landed_tree, run.say):
            run.after_why = f'failed; rerun that command in {run.landed_tree}'
    elif cmds:
        run.say(f'after-land: skipped (no worktree has {run.into} checked out)')
    due.unlink(missing_ok=True)  # AFTER-RAN


def rule_close(run):
    """The ticket closes in main when the land did not close it (a merge made by hand, or a land stopped after its merge)."""
    top, tid, slug, say, stop = run.top, run.tid, run.slug, run.say, run.stop
    mtdir = Path(top) / run.trel
    found = next(((s, m) for s, m in tickets.load(mtdir) if m.get('id') == tid), None) if mtdir.is_dir() else None
    if found and found[1].get('status') in ('done', 'dropped'):
        closed, m = found
        if run.private_notes:
            body = (mtdir / closed / 'handoff.md').read_text(encoding='utf-8')
            if tickets.PRIVATE_NOTICE not in body.rpartition('\n## Outcome\n')[2]:
                return stop('close', 'cannot apply --private-notes after a public close')
        say(f'close: skipped ({tid} is {m["status"]} in {run.into})')
        return 0
    try:
        carry_records(run.folder, mtdir / slug)
    except OSError as e:
        return stop('close', f'cannot carry the records of {tid} into {top}: {e}')
    pre = porcelain(top)
    r = run.close_script([str(HERE / 'tickets.py'), '--root', '.sdlc', 'close', slug, '--rewrite-refs'], top)
    if r.returncode:
        return stop('close', script_why(r))
    sha = commit_new(top, pre, f'close {tid}')
    if sha is None:
        return stop('close', f'{tid} closed but the close commit failed: commit it as `close {tid}`')
    say(f'close: {tid} done' + (f' ({sha} close {tid})' if sha else ''))
    for line in ticket_notes(r):  # NOTES-CLOSE
        say(line)


def rule_lane(run):
    """close_lane (landed by ancestry), then a commit of what it wrote in main (the ticket's branch: line)."""
    top, name, stop, closed = run.top, run.name, run.stop, f'{run.tag}lane {run.name} closed'
    if run.private_notes:
        try:
            path = tickets.private_notes_path(Path(top), run.slug)
            count = len(path.read_text(encoding='utf-8').splitlines())
            # A backup can be retried after close_lane removes the worktree marker.
            (run.ctx.common / f'sdlc-private-{run.tip}').write_text(run.slug, encoding='utf-8')
        except (tickets.Fail, OSError) as e:
            return stop('lane', f'cannot confirm private notes: {e}')
        run.say(f'private notes: {count} kept in {path.relative_to(top)}')
    pre = porcelain(top)
    r = close_lane(str(run.tree), cwd=top, force=run.force)
    if r['rc']:
        return stop('lane', r['message'].splitlines()[-1] if r['message'] else f'rc={r["rc"]}')
    sha = commit_new(top, pre, closed)
    if sha is None:
        return stop('lane', f'{name} closed but the commit failed: commit what it changed as `{closed}`')
    shutil.rmtree(str(run.checks), ignore_errors=True)  # CHECKS-LOG: of a gate that was red before, or an approved refusal
    run.say('lane: ' + '; '.join(l for l in r['message'].splitlines() if l) + (f' ({sha} {closed})' if sha else ''))


def rule_backup(run):
    return push_backup(run.top, run.into, run.backup, run.say, run.slug if run.private_notes else None)


class Rule(NamedTuple):
    check: Callable
    only: Optional[str] = None  # the one form it holds for, TICKET or NO_TICKET; None for both
    why: str = ''  # why the other form is without it
    merging: bool = False  # skipped once the lane is merged (run.merged)


# T-1306: the one list both forms of finish run, in this order. A new landing rule is one line here, for both forms unless it says why not. Up to rule_commit
# nothing is committed or merged. A rule must not import a script of this folder for the first time once into has moved: the landing may replace it.
RULES = (
    Rule(rule_tree),
    Rule(rule_ticket, TICKET, 'its ticket closes in the main checkout, so it needs one ticket and lands there'),
    Rule(rule_no_ticket, NO_TICKET, 'it has no ticket to close, so it lands into any local branch'),
    Rule(rule_claims),
    Rule(rule_gate_line),
    Rule(rule_record, TICKET, 'only a ticket has a records dir with dispatches'),
    Rule(rule_verdict, TICKET, 'only a ticket has criteria a verifier judged'),
    Rule(rule_hash_bound, NO_TICKET, 'a ticket needs a pass whatever it touches; without one only a hash_bound: path does'),
    Rule(rule_loosened, TICKET, "the approval is kept in the ticket's ## Outcome, and the verifier's result names what no script sees"),
    Rule(rule_scope),
    Rule(rule_checkout),
    Rule(rule_in_use),
    Rule(rule_commit),
    Rule(rule_landed),
    Rule(rule_open_merge, TICKET, 'the merge with no ticket is made in a throwaway tree, where nobody works'),
    Rule(rule_own_checks, TICKET, 'fanout.py land merges, gates and closes in one command, so these run before it on a merge of their own', merging=True),
    Rule(rule_in_finish, TICKET, 'only fanout.py land leaves its merge on a branch', merging=True),
    Rule(rule_markers, merging=True),
    Rule(rule_land, TICKET, 'the merge also closes the ticket and carries its records, which fanout.py does', merging=True),
    Rule(rule_by_hand, TICKET, 'the merge with no ticket is made anew each time, so no commit made by hand is in it'),
    Rule(rule_settle, TICKET, 'fanout.py land left the merge on finish/<lane>, also after a stop'),
    Rule(rule_merge, NO_TICKET, 'nothing to close or carry, so a throwaway tree is enough', merging=True),
    Rule(rule_own_checks_merged, NO_TICKET, 'rule_own_checks on the merge that is there already', merging=True),
    Rule(rule_gate, NO_TICKET, 'fanout.py land runs it for a ticket', merging=True),
    Rule(rule_advance, NO_TICKET, 'fanout.py settle does it for a ticket', merging=True),
    Rule(rule_after_land, NO_TICKET, 'lane_after_land: is documented for finish --no-ticket alone (T-0872)'),
    Rule(rule_close, TICKET, 'only a ticket closes'),
    Rule(rule_lane),
    Rule(rule_backup),
)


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


def judged_commit(agent_id, transcript):
    """T-1331: the commit a verifier sub-agent judged, or None: the `Review sha: <sha>` line, as dispatch.py prepare writes it, of the last message sent to
    it before its final one. A file or output it read is no message."""
    import dispatch  # same scripts/ dir; local as in agent_flags
    asked = judged = None
    for line in Path(transcript or dispatch.find_subagent_transcript(agent_id)).read_text(encoding='utf-8').splitlines():
        try:
            msg = json.loads(line)['message']
            role, said = msg['role'], msg['content']
        except (ValueError, KeyError, TypeError):
            continue
        text = said if isinstance(said, str) else '\n'.join(b['text'] for b in said or () if b.get('type') == 'text')  # JUDGED-SENT
        if role == 'user':  # JUDGED-USER
            asked = (re.findall(r'(?m)^Review sha: ([0-9a-f]{7,64})\b', text) or [asked])[-1]
        elif text.strip():  # JUDGED-FINAL
            judged = asked
    return judged


def nothing_left(ctx, d):
    """True when lane d has nothing to land: a clean tree and its branch in into."""
    b, into = d['branch'], d['into'] or ctx.main
    return not porcelain(d['path']) and bool(b) and \
        git(ctx.top, 'merge-base', '--is-ancestor', f'refs/heads/{b}', f'refs/heads/{into}').returncode == 0


def land_gate(ctx):
    """The land_gate: command or None. With write_areas: on `none` is no command but the choice to land untested (T-1288)."""
    gate = ctx.cfg['land_gate']
    return None if ctx.cfg['write_areas'] and (gate or '').lower() == 'none' else gate  # LAND-NONE


def run_gate(d, gate, cwd, log):
    """(exit code, the end of its output) of the land gate run in cwd as fanout.py land runs it, with its output in log."""
    import fanout  # same scripts/ dir; local because fanout imports lanes
    log.parent.mkdir(parents=True, exist_ok=True)
    argv = fanout.gate_argv({'gate_lock': not fanout.gate_slots_off()}, argparse.Namespace(name=d['lane']),
                            argparse.Namespace(id='finish'), gate)
    # Keep the finish log format, but show queue progress before the gate exits.
    with open(log, 'wb') as f, subprocess.Popen(argv, cwd=str(cwd), env=fanout.ENV, stdin=subprocess.DEVNULL,
                                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
        for line in proc.stdout:
            f.write(b'[finish] ' + line)
            if line.startswith(b'gate_lock: ') and (b'waiting for a slot' in line or b'timeout after' in line):
                f.flush()
                print(line.decode('utf-8', errors='replace').rstrip(), file=sys.stderr, flush=True)
        rc = proc.wait()
    return rc, fanout.log_tail(log)


def fail_line(text):
    """`: <line>` for the last line of a run_gate output that looks like a failure, else ''."""
    import fanout  # same scripts/ dir; local as in run_gate
    bad = fanout.gate_fail_line(text).removeprefix('[finish] ')
    return f': {bad}' if bad else ''


GATE_FILES = 'gate files: '  # T-1298: how the approval line of main_checks starts, beside those of loosened_stop


def probe_list(tree, rev, path):
    """Read the committed probe file. Duplicate keys, ambiguous IDs or malformed entries cannot qualify."""
    entry = out(tree, '--literal-pathspecs', 'ls-tree', rev, '--', path)
    if not entry or not entry.startswith('100644 blob '):
        raise ValueError('not a regular data file')
    blob = git(tree, 'cat-file', 'blob', f'{rev}:{path}')  # out() strips whitespace that JSON forbids
    if blob.returncode:
        raise ValueError('cannot read probe file')
    data = json_limits.loads(blob.stdout, unique=True)
    probes = data.pop('probes') if isinstance(data, dict) else None
    if not isinstance(probes, list):
        raise ValueError('missing probe list')
    rows = {}
    for p in probes:
        if not isinstance(p, dict) or set(p) != {'id', 'set', 'skill', 'request', 'expected'}:
            raise ValueError('invalid probe')
        if not isinstance(p['expected'], list) or not p['expected'] or not all(
                isinstance(x, str) and x.strip() for x in (p['id'], p['request'], *p['expected'])):
            raise ValueError('invalid prompt or route')
        if p['id'] in rows or p['set'] not in ('negative', 'positive', 'near-miss'):
            raise ValueError('invalid probe id or set')
        if p['set'] == 'negative':
            if p['skill'] is not None:
                raise ValueError('negative probe has a skill')
        elif not isinstance(p['skill'], str) or not re.fullmatch(r'[\w-]+:[\w-]+', p['skill']):
            raise ValueError('invalid skill name')
        rows[p['id']] = p
    return json.dumps(data, sort_keys=True, allow_nan=False), rows


def added_prompts(tree, base, path):
    """T-1432: only insertions for skills added between into and the actual merge."""
    try:
        before, old = probe_list(tree, base, path)
        after, new = probe_list(tree, 'HEAD', path)
        if before != after or not old.keys() <= new.keys():
            return False
        if any(old[k] != new[k] for k in new if k in old):
            return False
        if [k for k in new if k in old] != [k for k in old if k in new]:
            return False
        skills = {new[k]['skill'] for k in new.keys() - old.keys()}
        if not skills or None in skills:
            return False
        for skill in skills:
            plugin, name = skill.split(':')
            guide = f'plugins/{plugin}/skills/{name}/SKILL.md'
            if out(tree, 'ls-tree', base, '--', guide) != '':
                return False
            if not (out(tree, 'ls-tree', 'HEAD', '--', guide) or '').startswith('100644 blob '):
                return False
        return True
    except (KeyError, TypeError, ValueError, RecursionError):
        return False


def main_checks(ctx, d, start, ref, say, folder=None, approved=None, target=None):
    """T-1298: why finish may not land lane d, or None. When the lane changes, deletes or renames a gate_files: file, land_gate: runs on the
    merged code with each such file as into has it, in a tree of its own that is always removed. start is into's commit, which ref (the
    lane's) is merged into here as a land does; or with ref None the merge itself (target defaults to its first parent). No receipt is read or written: the normal gate still runs.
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
        base = start if ref else target or out(tree, 'rev-parse', 'HEAD^1')
        r = git(tree, 'diff', '-z', '--name-only', '--no-renames', '--diff-filter=a', base, 'HEAD', '--', *(':(top,glob)' + g for g in globs))
        if r.returncode:
            return f'cannot compare the gate_files: of {into} with the merged code: {err(r)}'
        files = [x for x in r.stdout.split('\0') if x]
        if len(files) == 1 and files[0] in ctx.cfg['gate_prompts'] and added_prompts(tree, base, files[0]):
            say(f'gate files: {files[0]} only adds prompts for new skills; the normal land gate alone decides')
            files = []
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
            rc, text = run_gate(d, gate, tree, log)
            waited = fanout.gate_timeout(rc, text)
            if waited:  # CHECKS-WAITED
                return f'the land gate waited {waited} s for a slot and did not run'
            empty, rc = fanout.gate_decision(rc, text, gate)  # CHECKS-EMPTY
            if not rc:
                shutil.rmtree(str(home), ignore_errors=True)
                say(f"gate files: {into}'s own checks pass")
                return None
            say(f"gate files: {into}'s own checks refused the change: {gate} " + ('ran no tests' if empty else f'rc={rc}')
                + f' with {names} as {into} has {"it" if len(files) == 1 else "them"} (log {log}){fail_line(text)}')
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
    """T-1288: why finish may not land lane d with write_areas: on, or None: the settings have no land_gate: line, so nothing would
    test the merged code. `land_gate: none` lands, and says so."""
    if not ctx.cfg['write_areas'] or nothing_left(ctx, d):  # LAND-REQUIRED
        return None
    if not ctx.cfg['land_gate']:
        return ('write_areas: on needs a land gate, the tests to run on the merged code; add the line `land_gate: <command>` to '
                f'{os.path.relpath(roots.settings_path(Path(ctx.top, ".sdlc")), ctx.top)}, or `land_gate: none` to land without testing it; nothing committed or merged')
    if not land_gate(ctx):
        say('gate: land_gate: none, so the merged code is not tested')
    return None


def resolution_tests(top, rev, path):
    """Cases by identity in a conflicted file. Equal totals alone cannot tell whether one side was discarded."""
    ext = Path(path).suffix
    if ext not in ('.py', *loosened.OTHERS) or not loosened.git(top, '--literal-pathspecs', 'ls-tree', rev, '--', path):
        return Counter()
    text = loosened.git(top, 'show', f'{rev}:{path}')
    if ext != '.py':
        if not (loosened.TEST_NAME.search(path) or loosened.SELFTEST.search(text)):
            return Counter()
        pattern = loosened.OTHERS[ext][0]
        return Counter(line.strip() for line in text.splitlines() if pattern.match(line))
    tree = loosened.tested(path, text)
    checks = Counter()
    if tree:
        cases = loosened.Python({path: tree})
        for node in cases.nodes:
            if loosened.named(node):
                checks[node.name] += 1
            elif loosened.labelled(node) or (isinstance(node, ast.Assert) and any(parent in cases.own for parent in cases.above(node))):
                checks[ast.dump(node)] += 1
    return checks


def loosened_stop(ctx, d, say, passes, folder, approved, resolution=None):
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
        if resolution:
            main, lane, tip, resolved = resolution
            for side in (main, lane):
                lines += [x for _, x in loosened.signs(ctx.top, side, tip) if x not in lines]
            for path in sorted(resolved):
                expected = resolution_tests(ctx.top, main, path) | resolution_tests(ctx.top, lane, path)
                if expected - resolution_tests(ctx.top, tip, path):  # HAND-IDENTITY
                    lines.append(f'{path}: the resolution lost or changed a test case or assertion')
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
    return way_on(red[-1] + logs, into, 'have the lane verified again') if red else None


def way_on(red, into, then):
    """T-1288: how a lane whose merged code fails the land gate goes on."""
    return f'the merged code fails the land gate: {red}; {into} did not move. Merge {into} into the lane to see it there, fix it, and {then}'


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


DIFF_FLAGS = ('-p', '-U0', '--no-color', '--no-ext-diff', '--no-textconv')


def git_text(cwd, *args):
    """git output decoded with errors replaced (a diff may hold any bytes), or None when git fails."""
    r = subprocess.run(['git', '-c', 'core.quotePath=false', *args], cwd=str(cwd), capture_output=True, text=True,
                       errors='replace')
    return r.stdout if r.returncode == 0 else None


def diff_markers(text, numbered=False):
    """T-0872 (#92): (commit, path, line) of the first conflict-marker line (MARKER_RE: a `<<<<<<< ` or `>>>>>>> ` line,
    with `++` in a combined diff) a git diff or `git log --format=%x00%h %s -p` output adds; commit is `<sha7> <subject>`
    from the log's NUL-led line, '' for a plain diff. None when there is none or text is None. A bare `=======` alone is
    not a marker (a setext heading)."""
    commit, path, head, number = '', '', False, 0
    for line in (text or '').splitlines():
        if line.startswith('\x00'):
            commit, path, head = line[1:].strip(), '', False
        elif line.startswith('diff '):
            head, path = True, line.split(' ')[-1]
        elif head and line.startswith('+++ '):
            p = line[4:].rstrip('\t').strip('"')
            path = p[2:] if p.startswith('b/') else p
        elif line.startswith('@@'):
            head = False
            if numbered:  # single-parent diff
                number = int(re.match(r'@@ -[0-9,]+ \+(\d+)', line)[1])
        elif not head and MARKER_RE.match(line):
            return commit, f'{path}:{number}' if numbered else path, line.lstrip('+')[:60]
        elif numbered and line.startswith(('+', ' ')):
            number += 1
    return None


def union_file(scratch, path):
    """T-1331: why a conflicted file cannot be merged by union in scratch, or None once the result is staged; a side that has no such file counts as empty,
    as in fanout.merge_generated."""
    with tempfile.TemporaryDirectory() as td:
        names = [os.path.join(td, n) for n in ('ours', 'base', 'theirs')]
        for name, stage in zip(names, (2, 1, 3)):
            Path(name).write_bytes(subprocess.run(['git', 'show', f':{stage}:{path}'], cwd=str(scratch), capture_output=True).stdout)
        r = subprocess.run(['git', 'merge-file', '-p', '--union', *names], cwd=str(scratch), capture_output=True)
    if r.returncode:  # UNION-FAILED: a binary file
        return f'cannot merge {path} by union: {r.stderr.decode(errors="replace").strip()}'
    (Path(scratch) / path).write_bytes(r.stdout)
    r = git(scratch, 'add', '--', path)
    return f'cannot stage {path}: {err(r)}' if r.returncode else None


def resolve_conflicts(ctx, scratch, msg, why, say):
    """After a conflicted scratch merge, when every conflicted path matches a lane_generated: or a merge_union: glob (git :(top,glob) pathspecs): merge the
    merge_union: ones by union (T-1331), and for the generated ones (T-0872, #92), which need lane_regenerate:, take into's side of each (ours in the scratch
    tree; removed when into lacks it), run lane_regenerate through the shell in the scratch tree and stage every path the globs match. Then re-run the marker
    guard, and merge_union_gate: after a union, and commit the merge as msg. Returns None once committed, else why it stopped (why unchanged when none of the
    keys is set, so such a repo stops as before)."""
    globs, cmd, root = ctx.cfg['lane_generated'], ctx.cfg['lane_regenerate'], Path(ctx.top) / '.sdlc'
    unions = tickets.merge_union_globs(root)
    if not (globs or cmd or unions):
        return why

    def unmerged(globs=()):
        got = git(scratch, 'diff', '-z', '--name-only', '--diff-filter=U', '--', *(':(top,glob)' + g for g in globs)).stdout
        return [p for p in got.split('\0') if p]

    conflicted = unmerged()
    if not conflicted:
        return why
    gen = unmerged(globs) if globs else []
    union = [p for p in unmerged(unions) if p not in gen] if unions else []  # UNION-GENERATED
    other = [p for p in conflicted if p not in gen and p not in union]
    if other:
        return f'conflict in {other[0]} (not a lane_generated: or merge_union: path); nothing merged'
    if gen and not cmd:
        return f'conflict in generated {gen[0]} and no lane_regenerate: line; nothing merged'
    for p in union:  # before lane_regenerate, which may read them
        bad = union_file(scratch, p)
        if bad:
            return f'{bad}; nothing merged'
    if gen:
        bad = regenerate(scratch, gen, globs, cmd)
        if bad:
            return f'{bad}; nothing merged'
    hit = diff_markers(git_text(scratch, 'diff', '--cached', *DIFF_FLAGS))
    if hit:
        return f'conflict marker in {hit[1]} after lane_regenerate: {hit[2]}; nothing merged'
    gate = tickets.merge_union_gate(root) if union else None
    if gate:  # UNION-GATE: a union can break syntax
        r = subprocess.run(['bash', '-c', gate], cwd=str(scratch), stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace')
        if r.returncode:
            return f'merge_union_gate: red (exit {r.returncode}) after the union of {", ".join(union)}: {err(r)}; nothing merged'
    r = git(scratch, 'commit', '-q', '-m', msg)
    if r.returncode:
        return f'cannot commit the merge: {err(r)}; nothing merged'
    if union:
        say(f'land: union-merged {", ".join(union)}')
    if gen:
        say(f'land: regenerated {", ".join(gen)} ({cmd})')
    return None


def regenerate(scratch, gen, globs, cmd):
    """Why the conflicted generated files gen cannot be made again in scratch, or None once every path of globs is staged (resolve_conflicts)."""
    specs = ['--'] + [':(top,glob)' + g for g in globs]
    for p in gen:
        took = git(scratch, 'checkout', '--ours', '--', p) if git(scratch, 'cat-file', '-e', f'HEAD:{p}').returncode == 0 \
            else git(scratch, 'rm', '-q', '-f', '--', p)
        if took.returncode:
            return f'cannot take {p} from into: {err(took)}'
    try:
        g = subprocess.run(cmd, shell=True, cwd=str(scratch), capture_output=True, text=True, errors='replace',
                           stdin=subprocess.DEVNULL)
        rc, tail = g.returncode, ((g.stdout + g.stderr).strip().splitlines() or [''])[-1]
    except OSError as e:
        rc, tail = 127, str(e)
    if rc:
        return f'lane_regenerate failed rc={rc} ({cmd}): {tail}'
    listed = git(scratch, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', *specs)
    paths = sorted({x for x in listed.stdout.split('\0') if x}) if not listed.returncode else None
    r = git(scratch, 'add', '-A', '--', *paths) if paths else listed  # by path: an unmatched glob must not fail the add
    if paths is None or r.returncode:
        return f'cannot stage the regenerated paths: {err(r)}'
    left = out(scratch, 'diff', '--name-only', '--diff-filter=U')
    return f'{left.splitlines()[0]} is still conflicted after lane_regenerate' if left else None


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
