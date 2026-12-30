"""lane_view.py: what lanes.py only reads: list, status, check and port.

A part of lanes.py (T-1305), which is the command and passes these names on. USAGE and HELP are its parts of `lanes.py --help`."""
import copy, json, os, re, sys, time
import tickets  # same scripts/ dir: the only front matter parser
import order  # same scripts/ dir: newest-result ordering
import results  # same scripts/ dir: the verifier verdict
import wtroot  # same scripts/ dir: the worktree root, owner markers and the crash sweep (T-0550)
from lane_shared import (
    AGENTS, blank, Ctx, discover, git, has_ref, HERE, LaneError, local_tickets, out, Path, plain_under, read_json, RECORD, resolve_into, run, samepath,
    tmp_dirs, under)
from lane_claims import area_refused, config_areas, globs_meet, held_claims, lane_areas, lane_claims_of, lane_paths, open_writers, read_claims, write_area
from lane_closing import evaluate, gh_pulls, landed, PROOF, tip_age

USAGE = {'list': """\
  lanes.py list [--all] [--stale [--fail]] [--json]
                                           with area: lines in the project settings each open writer lane shows the areas it writes in (T-1320)
  lanes.py list --ready [--json]           one line per ready ref: ticket, lane, sha, path, and stale when the lane moved
  lanes.py list --overlap <path>...        `overlap <lane> <path>` per open plugin lane (not the current tree) whose diff
                                           from its base (committed, uncommitted, untracked) holds the path or a path under it,
                                           then `claimed <lane> <glob>` (` (append)` for an append claim) per claim of such a
                                           lane that meets a path (T-0874)
  lanes.py list --together <ticket>...     read-only (T-1390): which of these tickets can run at the same time, by the checks open makes: groups
                                           within max_writers:, first named first; what keeps two of them, or one and an open lane,
                                           apart; the order from depends:; the shared files; `not known` for a ticket with no Files: path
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
    try:
        config_areas(ctx)  # LIST-FAULT
    except LaneError as e:
        print(f'lanes.py: {e}', file=sys.stderr)  # LIST-STDERR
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


def beside(ctx, lanes, claims, wants, others, t):
    """T-1390: open's own answer (area_refused) for ticket t while lanes are open, and one more for each ticket of others: the lines that
    refuse it, [] when it can open. wants is {ticket: write_area(...)}."""
    claims = dict(claims)
    for o in others:
        d = blank(ctx.root / '.planned' / o, True, branch=o)
        d.update(lane=o, owner='record', kind='solo', tickets=[o], into='refs/sdlc/planned')  # TOGETHER-INTO: a planned lane has not landed
        lanes = lanes + [d]
        for g, mode in wants[o]['want'].items():
            claims[g] = claims.get(g, []) + [dict(lane=o, path=d['path'], mode=mode)]
    return area_refused(ctx, lanes, claims, wants[t])


def together(names, cwd='.'):
    """T-1390: the lines of list --together. A group holds tickets that open would let in one after the other; the first group starts beside
    the open lanes, and each later one when what stands before it has landed. Reads only, and takes no lock."""
    ctx = Ctx(cwd)
    rootp = Path(ctx.top, '.sdlc')  # TOGETHER-ROOT
    wrong = [x for x in names if not re.fullmatch(r'(T-)?\d+', x)]
    if wrong:  # TOGETHER-NUMBER
        raise LaneError(f'{", ".join(wrong)}: no ticket number, such as T-0042 or 42')
    ids = dict.fromkeys(f'T-{x[2 * x.startswith("T-"):].zfill(4)}' for x in names)  # TOGETHER-IDS
    off = not ctx.cfg['write_areas']
    ctx.cfg['write_areas'] = True  # TOGETHER-OFF: without the setting the lists are still there to compare
    lanes = sorted(discover(ctx), key=lambda d: d['lane'])
    claims, writers, unseen = held_claims(ctx, lanes), open_writers(lanes), []
    running = {t: d['lane'] for d in writers for t in d['tickets']}
    for i, d in enumerate(lanes):
        if d not in writers or lane_claims_of(claims, d):  # TOGETHER-SILENT
            continue
        if off and d['tickets']:  # TOGETHER-LISTS: open claimed nothing for it, so its ticket says what it writes
            area = write_area(ctx, d['kind'], d['tickets'], rootp, ctx.main)
            if not area['gaps']:
                for g, mode in area['want'].items():
                    claims.setdefault(g, []).append(dict(lane=d['lane'], path=d['path'], mode=mode))
                continue
            d = lanes[i] = dict(d, tickets=[])  # TOGETHER-GAP: a writer still, but open would not wait for it
        if not d['tickets']:  # TOGETHER-UNSEEN
            unseen.append(f'what open lane {d["lane"]} writes: it holds no claim')
    if off:  # TOGETHER-SAY
        unseen.append('area: lines, because write_areas: is not on; open claims and refuses nothing here')
    wants = {t: write_area(ctx, 'solo', [t], rootp, ctx.main) for t in ids}
    status = {m.get('id'): m.get('status') for _, m in local_tickets(ctx.top)}  # TOGETHER-STATUS
    needs = {}
    for t in ids:
        entries = tickets.deps_of(tickets.parse(tickets.handoff_text(rootp, t) or '') or {})
        needs[t] = [x for x in entries if tickets.dep_kind(x) == 'id']
        unseen += [f'whether {x} is there, which {t} depends on' for x in entries if x not in needs[t]]  # TOGETHER-ENTRY
    closed = {t for t, st in status.items() if st in ('done', 'dropped')}
    at = {**dict.fromkeys(running, 1), **dict.fromkeys(closed, 0)}  # the group after which a ticket holds nobody up
    lines, known = [], []
    for t in ids:
        if t in closed:  # TOGETHER-CLOSED
            lines.append(f'closed: {t} is {status[t]}')
        elif t in running:  # TOGETHER-RUNNING
            lines.append(f'already open: {t} in lane {running[t]}')
        elif wants[t]['bad']:  # TOGETHER-BAD
            lines += [f'cannot open: {x}' for x in wants[t]['bad']]
        elif wants[t]['gaps']:  # TOGETHER-GAPS
            lines.append(f'not known: {wants[t]["gaps"][0]}, so it may meet any other and starts only alone')
        else:
            known.append(t)
    groups, left, capacity = [], known, set()
    while len(groups) < 2 or groups[-1]:  # the first group can be empty: every ticket waits for an open lane
        n, group = len(groups) + 1, []
        for t in left:
            ready = all(at.get(x, n) < n for x in needs[t])  # TOGETHER-DEPENDS
            if not ready:
                continue
            reasons = beside(ctx, lanes if n == 1 else [], claims if n == 1 else {}, wants, group, t)
            if not reasons:  # TOGETHER-GROUP
                group.append(t)
            elif n == 1 and len(reasons) == 1 and reasons[0].startswith('max_writers:'):  # TOGETHER-LIMIT
                capacity.add(t)
        at.update(dict.fromkeys(group, n))
        left = [t for t in left if t not in group]
        groups.append(group)
    first = ' and '.join((['group 1'] if groups[0] else []) + (['the open lanes'] if writers else []))  # TOGETHER-FIRST
    say = []
    for n, group in enumerate(groups, 1):
        waiting = [t for t in group if n == 2 and t in capacity]
        rest = [t for t in group if t not in waiting]
        if rest or n == 1:
            when = 'can start now' if n == 1 else 'after ' + (first if n == 2 else f'group {n - 1}')
            say.append(f'group {n}, {when}: {", ".join(rest) or "none"}')
        if waiting:
            say.append(f'group {n}, max_writers reached, one landing frees a place: {", ".join(waiting)}')
    lines = say + lines
    wide = copy.copy(ctx)
    wide.cfg = {**ctx.cfg, 'max_writers': float('inf')}  # TOGETHER-WIDE: the limit parts no pair, it only sizes a group
    for i, t in enumerate(known):
        lines += [f'apart: {o} and {t}: {x}' for o in known[:i] for x in beside(wide, [], {}, wants, [o], t)]  # TOGETHER-PAIR
        lines += [f'waits for an open lane: {t}: {x}' for x in beside(wide, lanes, claims, wants, [], t)]  # TOGETHER-LANE
    for t in ids:
        for x in needs[t] if t not in closed and t not in running else ():
            if x not in at:  # TOGETHER-WAITS
                lines.append(f'order: {t} waits for {x}, which is {status.get(x) or "not in this checkout"} and in no group')
            elif at[x]:  # TOGETHER-ORDER
                lines.append(f'order: {x} before {t} (depends:)')
    adds = {t: [g for g, mode in wants[t]['want'].items() if mode == 'append'] for t in known}
    held = {d['lane']: [g for g, mode in lane_claims_of(claims, d).items() if mode == 'append'] for d in lanes}
    shared = {g: [who for who, gs in {**adds, **held}.items() if any(globs_meet(g, x) for x in gs)] for gs in adds.values() for g in gs}
    shared = {g: who for g, who in shared.items() if len(who) > 1}  # TOGETHER-SHARED
    lines += [f'shared: {g}: {", ".join(who)}' for g, who in shared.items()]
    if shared:  # TOGETHER-JOIN
        lines.append('Shared files keep nobody apart: one agent joins them at the end.')
    lines.append(f'limit: max_writers: {ctx.cfg["max_writers"]}; open now: {", ".join(d["lane"] for d in writers) or "none"}')
    unseen.append('files that a ticket does not list, and whether its status lets it start')
    lines += [f'not looked at: {x}' for x in unseen]
    return lines + ['Two tickets can still meet in behaviour without sharing a file.']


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
