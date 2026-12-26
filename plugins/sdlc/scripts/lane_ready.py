"""lane_ready.py: the review pin of lanes.py: ready, pin_review for dispatch.py, and whether a lane moved since its verdict.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import os, re, subprocess, sys
import tickets  # same scripts/ dir: the only front matter parser
from lane_shared import (
    Ctx, discover, err, find, git, LaneError, LOCAL_ID, local_tickets, out, Path, read_json, READY_REFS, result, run, RUN_RECORD, samepath, snapshot,
    utcnow)
from lane_claims import claim_lines

USAGE = {'ready': """\
  lanes.py ready [<name|path>] [--ticket ID] [--notify-cmd CMD]   pin the review sha, unlock, and tell the factory (default: the current lane)
"""}
HELP = {'Ready': """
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
     factory: line of the project settings, else factory. A receiver with no registered mailbox prints a `warning: not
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
"""}

SNAPSHOT_SUBJECT = 'sdlc ready snapshot:'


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


def moved_since(d, folder, passes):
    """T-1287: why the newest of passes (passing verifier result files) does not count for lane d as it stands, else None: its
    dispatch record names no commit it judged (review_sha), or the lane's content, uncommitted work included, differs from that
    commit in a file other than the pipeline's own in the ticket folder (lane-relative; RUN_RECORD)."""
    if not passes:  # PIN-SKIPPED: a chain ticket whose every verifier was skipped: nothing was judged
        return None
    newest = max(passes, key=lambda p: str((read_json(Path(p).with_suffix('.attempt.json')) or {}).get('started_at') or ''))  # PIN-NEWEST
    sha = (read_json(Path(newest).with_suffix('.dispatch.json')) or {}).get('review_sha')
    return changed_since(d, sha, f'pass ({os.path.basename(newest)})', 'verify again with a new dispatch.py prepare verifier', folder)


def changed_since(d, sha, name, again, folder=''):
    """The comparison of moved_since for the pass called name that judged the commit sha (None: it names none); again says how to get a new one.
    Without folder, as for a lane with no ticket (T-1331), every file counts."""
    if not sha:  # PIN-NONE
        return f'{name} names no commit it judged; {again}'
    r = git(d['path'], 'diff-tree', '-r', '-z', '--no-renames', '--name-only', f'{sha}^{{tree}}', snapshot(d['path'])[1])
    if r.returncode:  # PIN-READ
        return f'{name}: cannot read the commit it judged, {sha[:12]}: {err(r)}; {again}'
    own = f'{folder}/'
    moved = [p for p in r.stdout.split('\0') if p and not (p.startswith(own) and RUN_RECORD.fullmatch(p[len(own):]))]  # PIN-OWN
    if not moved:
        return None
    more = f' and {len(moved) - 20} more' if len(moved) > 20 else ''
    return f'{name} judged {sha[:12]}, and {d["lane"]} changed since: {", ".join(moved[:20])}{more}; {again}'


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
