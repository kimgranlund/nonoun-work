"""lane_view.py: what lanes.py only reads: list, status, check and port.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import json, os, sys, time
import tickets  # same scripts/ dir: the only front matter parser
import order  # same scripts/ dir: newest-result ordering
import results  # same scripts/ dir: the verifier verdict
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
from lane_shared import (
    AGENTS, Ctx, discover, git, has_ref, HERE, LaneError, local_tickets, out, Path, plain_under, read_json, RECORD, resolve_into, run, samepath,
    tmp_dirs, under)
from lane_claims import lane_areas, lane_paths, read_claims
from lane_closing import evaluate, gh_pulls, landed, PROOF, tip_age

USAGE = {'list': """\
  lanes.py list [--all] [--stale [--fail]] [--json]
                                           with area: lines in the project settings each open writer lane shows the areas it writes in (T-1320)
  lanes.py list --ready [--json]           one line per ready ref: ticket, lane, sha, path, and stale when the lane moved
  lanes.py list --overlap <path>...        `overlap <lane> <path>` per open plugin lane (not the current tree) whose diff
                                           from its base (committed, uncommitted, untracked) holds the path or a path under it,
                                           then `claimed <lane> <glob>` (` (append)` for an append claim) per claim of such a
                                           lane that meets a path (T-0874)
""", 'status': """\
  lanes.py status [--json]                 read-only (T-0873): one row per plugin lane: ahead/behind its into, merges
                                           clean (git merge-tree --write-tree; ? on git before 2.38), uncommitted count,
                                           last commit age, newest uncommitted-file mtime, its gate_lock grant or queue
                                           row (cwd under the lane), its path claims (T-0874), and `overlaps <lane>` per lane
                                           sharing a changed path
""", 'check': """\
  lanes.py check [--warn]                  C1 placement, C2 ports, C3 record drift; --warn prints and exits 0
""", 'port': """\
  lanes.py port [<path>]                   the port of the lane holding <path> (default the cwd); exit 1 if none
"""}
HELP = {}

NAMESPACES = ('lane/', 'wave/', 'release/') + tuple(a + '/' for a in AGENTS)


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
    held = read_claims(ctx) if ctx.cfg['areas'] else None  # LIST-AREAS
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
        if held is not None:
            rows[-1]['areas'] = lane_areas(ctx, held, d)
    return rows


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
