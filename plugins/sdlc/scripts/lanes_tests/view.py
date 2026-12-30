"""The lanes.py cases of what only looks: list, status, who, --overlap and check."""
import json, os, re, time
from lanes import RECORD, utcnow
from lanes_tests.fixtures import Fixture, area_fixture, area_open, area_ticket, fixed, ticket_file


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


LAST = ['not looked at: files that a ticket does not list, and whether its status lets it start',
        'Two tickets can still meet in behaviour without sharing a file.']


def together_ticket(t, num, *body, depends='', status='ready'):
    """An area_ticket with a depends: list; only the first is claimed."""
    area_ticket(t, num, *body, claimed=num == 1, status=status)
    p = t.top / f'.sdlc/{num:04d}-t/handoff.md'
    p.write_text(p.read_text().replace('depends: []', f'depends: [{depends}]'))


def together_is(t, fails, what, names, want):
    """list --together of names prints the lines of want, in their order, and changes nothing."""
    o = fixed(t, fails, f'together {what}', 'list', '--together', *names, want=0)
    if o.splitlines() != want:
        fails.append(f'together {what}: want\n  ' + '\n  '.join(want) + '\ngot\n  ' + '\n  '.join(o.splitlines()))


def case_together(script, base):
    """T-1390: every kind of line of list --together, beside one open lane and with room for two more."""
    t, fails = area_fixture(script, base, 'together', 'max_writers: 3', 'area: contracts alone db/**', 'area: app src/**', 'shared_paths: log/**'), []
    together_is(t, fails, 'no lane, no list', ['7'], [
        'group 1, can start now: none', 'not known: T-0007 has no handoff here with a `Files:` line, so it may meet any other and starts only alone',
        'limit: max_writers: 3; open now: none', *LAST])
    together_ticket(t, 1, '- Files: `lib/x.py`', '- Shared: `notes.md`', depends='T-0013')
    together_ticket(t, 2, '- Files: `src/a.py`', '- Shared: `notes.md`')
    together_ticket(t, 3, '- Files: `src/a.py`')
    together_ticket(t, 4, '- Files: `src/own.py`, `log/4.md`')
    together_ticket(t, 5, '- Files: `db/a.sql`, `log/**`')
    together_ticket(t, 6, '- Files: `db/b.sql`')
    together_ticket(t, 7, '- Files: `lib`')
    together_ticket(t, 8, '- Shared: `notes.md`')
    together_ticket(t, 9, '- Files: `src/nine.py`', depends='T-0002')
    together_ticket(t, 10, '- Files: `../out.py`')
    together_ticket(t, 11, '- Files: `src/done.py`', depends='T-0013', status='done')
    together_ticket(t, 12, '- Files: `src/twelve.py`', depends='T-0011, T-0013, T-0099, file:src/a.py')
    together_ticket(t, 13, '- Files: `src/thirteen.py`')
    together_ticket(t, 14, '- Files: `src/fourteen.py`', depends='T-0011')
    together_ticket(t, 15, '- Files: `src/fifteen.py`', depends='T-0001')
    together_ticket(t, 16, '- Files: `src/sixteen.py`', depends='T-0008', status='dropped')
    together_ticket(t, 17, '- Files: `src/seventeen.py`', depends='T-0016')
    together_ticket(t, 18, '- Files: `src/eighteen.py`', '- Shared: `lib/x.py`')
    together_is(t, fails, 'no lane', ['2', '3'], [
        'group 1, can start now: T-0002', 'group 2, after group 1: T-0003',
        'apart: T-0002 and T-0003: claim refused: src/a.py meets src/a.py, claimed own by T-0002', 'limit: max_writers: 3; open now: none', *LAST])
    rc, o = area_open(t, 1)
    if rc:
        return fails + [f'together: no lane opened: {o}']
    lane, own = 'T-0001-n1', 'claimed own by'
    open_now = f'limit: max_writers: 3; open now: {lane}'
    area = 'area refused: contracts takes one writer at a time, and lane T-0005 writes there: wait until it lands'
    together_is(t, fails, 'all', ['2', 'T-0003', '4', 'T-0004', '5', '6', '7', '8', '9', '10', '11', '12', '1'], [
        'group 1, can start now: T-0002, T-0004',
        'group 2, after group 1 and the open lanes: T-0003, T-0007',
        'group 2, max_writers reached, one landing frees a place: T-0005',
        'group 3, after group 2: T-0006, T-0009',
        'not known: T-0008 has no `Files:` line that names a path, so it may meet any other and starts only alone',
        'cannot open: T-0010 lists ../out.py, which is outside the repository: list paths relative to its root',
        'closed: T-0011 is done',
        f'already open: T-0001 in lane {lane}',
        f'apart: T-0002 and T-0003: claim refused: src/a.py meets src/a.py, {own} T-0002',
        f'apart: T-0005 and T-0006: {area}',
        f'waits for an open lane: T-0007: claim refused: lib meets lib/x.py, {own} {lane}',
        'order: T-0002 before T-0009 (depends:)',
        'order: T-0012 waits for T-0013, which is ready and in no group',
        'order: T-0012 waits for T-0099, which is not in this checkout and in no group',
        f'shared: notes.md: T-0002, {lane}',
        'shared: log/4.md: T-0004, T-0005',
        'shared: log/**: T-0004, T-0005',
        'Shared files keep nobody apart: one agent joins them at the end.',
        open_now,
        'not looked at: whether file:src/a.py is there, which T-0012 depends on', *LAST])
    together_is(t, fails, 'order', ['9', '2', '15', '14'], [
        'group 1, can start now: T-0002, T-0014', 'group 2, after group 1 and the open lanes: T-0009, T-0015',
        'order: T-0002 before T-0009 (depends:)', 'order: T-0001 before T-0015 (depends:)',
        f'shared: notes.md: T-0002, {lane}', 'Shared files keep nobody apart: one agent joins them at the end.', open_now, *LAST])
    together_is(t, fails, 'dropped', ['16', '17'], ['group 1, can start now: T-0017', 'closed: T-0016 is dropped', open_now, *LAST])
    together_is(t, fails, 'waits', ['T-7'], [
        'group 1, can start now: none', 'group 2, after the open lanes: T-0007',
        f'waits for an open lane: T-0007: claim refused: lib meets lib/x.py, {own} {lane}', open_now, *LAST])
    together_is(t, fails, 'shared with an owner', ['18'], [
        'group 1, can start now: none', 'group 2, after the open lanes: T-0018',
        f'waits for an open lane: T-0018: claim refused: lib/x.py meets lib/x.py, {own} {lane}', open_now, *LAST])
    fixed(t, fails, 'together number', 'list', '--together', '2', 'T-2x', '#3', tell='lanes.py: T-2x, #3: no ticket number, such as T-0042 or 42')
    for flag in (['--all'], ['--stale'], ['--ready'], ['--json'], ['--overlap', 'src']):
        fixed(t, fails, f'together {flag[0]}', 'list', *flag, '--together', '2', want=2, tell='--together takes no --all, --stale, --ready, --json or --overlap')
    rc, o = t.lanes('open', 'talk', '--kind', 'live', '--agent', 'claude')
    if rc:
        return fails + [f'together: no live lane opened: {o}']
    together_is(t, fails, 'silent lane', ['2', '4'], [
        'group 1, can start now: T-0002', 'group 2, max_writers reached, one landing frees a place: T-0004', f'shared: notes.md: T-0002, {lane}',
        'Shared files keep nobody apart: one agent joins them at the end.', 'limit: max_writers: 3; open now: T-0001-n1, talk',
        'not looked at: what open lane talk writes: it holds no claim', *LAST])
    t.lanes('open', 'more', '--kind', 'live', '--agent', 'claude')
    together_is(t, fails, 'full', ['4'], [
        'group 1, can start now: none', 'group 2, max_writers reached, one landing frees a place: T-0004', 'limit: max_writers: 3; open now: T-0001-n1, more, talk',
        'not looked at: what open lane more writes: it holds no claim', 'not looked at: what open lane talk writes: it holds no claim', *LAST])
    t.lanes('close', 'more')
    t.lanes('close', 'talk')
    t.lanes('claim', '--release', lane)
    together_is(t, fails, 'lane without its claims', ['4'], [
        'group 1, can start now: none', 'group 2, after the open lanes: T-0004',
        f'waits for an open lane: T-0004: lane {lane} holds no claim, so it may write anything and no other writer lane opens beside it: '
        f'add a `Files:` line to T-0001 and run lanes.py claim {lane} <path>...', open_now, *LAST])
    return fails


def case_together_locations(script, base):
    """T-1479: the main ticket store is absent in a lane, and a subfolder can have its own files."""
    t = area_fixture(script, base, 'together-locations', 'max_writers: 1')
    area_ticket(t, 1, '- Files: `lib/a.py`')
    area_ticket(t, 2, '- Files: `src/b.py`')
    together_ticket(t, 3, '- Files: `docs/b.md`', status='done')
    rc, o = area_open(t, 1)
    if rc:
        return [f'no writer opened: {o}']
    fails = []
    for cmd, line in ((('list', '--together', '2', '3'), 'group 2, max_writers reached, one landing frees a place: T-0002'),
                      (('open', 'n2', '--ticket', 'T-0002', '--kind', 'solo', '--dry-run'), 'max_writers: 1 writer lanes are open')):
        want = t.lanes(*cmd)
        if want[0] != int(cmd[0] == 'open') or 'Traceback' in want[1]:
            return [f'command failed: {want}']
        if line not in want[1] or cmd[0] == 'list' and 'closed: T-0003 is done' not in want[1]:
            fails.append(f'together limit: {want}')
        for cwd in (t.top / 'plugins/p', t.tree('T-0001-n1')):
            got = t.lanes(*cmd, cwd=cwd)
            if 'Traceback' in got[1] or not got[1]:
                return [f'command failed: {got}']
            if got != want:
                fails.append(f'together {cmd[0]} location: {got} instead of {want}')
    return fails


def case_together_planned(script, base):
    """An earlier clean, landed branch of the same name must not make a planned writer disappear."""
    t = area_fixture(script, base, 'together-planned', 'max_writers: 3', 'area: contracts alone db/**')
    t.g('switch', '-q', '-c', 'T-0002')
    t.commit('old work', {'done': 'earlier'})
    t.g('switch', '-q', '-C', 'main')
    t.g('worktree', 'add', '-q', str(t.tree('.planned/T-0002')), 'T-0002')
    area_ticket(t, 2, '- Files: `db/a.sql`')
    area_ticket(t, 3, '- Files: `db/b.sql`')
    rc, out = t.lanes('list', '--together', '2', '3')
    if rc:
        return [f'list failed: {out}']
    if 'apart: T-0002 and T-0003: area refused: contracts' not in out:
        return [f'together planned: missing area conflict: {out}']
    return []


def case_together_open(script, base):
    """T-1390: open gives the answer that list --together gave: what the first group holds opens, one ticket after the other, and each
    other ticket is refused with the lines given for it."""
    t, fails = area_fixture(script, base, 'together-open', 'max_writers: 6', 'area: contracts alone db/**', 'shared_paths: log/**'), []
    for n, files in ((1, '`lib/**`'), (2, '`src/a.py`, `docs/guide.md`'), (3, '`db/a.sql`'), (4, '`src/*.py`'), (5, '`db/b.sql`, `docs/*`'),
                     (6, '`lib/x.py`'), (7, '`plugins/p/x.py`'), (8, '`new.py`, `log/x.md`'), (9, '`other.py`'), (10, '`log/x.md`')):
        area_ticket(t, n, f'- Files: {files}')
    area_open(t, 1)
    area_open(t, 10)  # holds only a shared path, and keeps it when a ticket of the group adds to it too
    said = t.lanes('list', '--together', '8', '2', '3', '4', '5', '6', '7', '9')[1].splitlines()
    group = said[0].split(': ')[1].split(', ')
    if group != ['T-0008', 'T-0002', 'T-0003', 'T-0007']:
        fails.append(f'together open: want the group T-0008, T-0002, T-0003, T-0007, got {said}')
    for n in (8, 2, 3, 7):
        rc, o = area_open(t, n)
        if rc:
            fails.append(f'together open: T-{n:04d} of the first group did not open: {o}')
    for n in (4, 5, 6, 9):
        tid = f'T-{n:04d}'
        rc, o = area_open(t, n)
        got = sorted(re.sub(r'(T-000[2378])-n\d', r'\1', x) for x in o.splitlines() if 'refused: ' in x)
        # what is said of two tickets that both wait is no line of open: only the first group stands open here
        want = sorted(x.split(f'{tid}: ', 1)[1] for x in said if re.match(rf'apart: ({"|".join(group)}) and {tid}: |waits for an open lane: {tid}: ', x))
        if not rc or got != want or 'max_writers: 6 writer lanes are open' not in o:
            fails.append(f'together open: {tid} was given {want}, open says {rc}: {o}')
    return fails


def case_together_off(script, base):
    """T-1390: without write_areas: on the lists of the tickets are compared all the same, those of the open lanes too."""
    t, fails = area_fixture(script, base, 'together-off', 'max_writers: 9', 'area: contracts alone src/**', on=False), []
    area_ticket(t, 1, '- Files: `lib/x.py`', '- Shared: `notes.md`')
    area_ticket(t, 2, '- Shared: `notes.md`')
    area_ticket(t, 3, '- Files: `lib/**`')
    area_ticket(t, 4, '- Files: `src/a.py`', '- Shared: `notes.md`')
    area_ticket(t, 5, '- Files: `src/b.py`')
    for n in (1, 2):
        area_open(t, n)
    t.open('wave/1', None, '--kind', 'integration')
    t.open('talk', None, '--kind', 'live', '--agent', 'claude')
    together_is(t, fails, 'off', ['3', '4', '5'], [
        'group 1, can start now: T-0004, T-0005', 'group 2, after group 1 and the open lanes: T-0003',
        'waits for an open lane: T-0003: claim refused: lib/** meets lib/x.py, claimed own by T-0001-n1',
        'shared: notes.md: T-0004, T-0001-n1', 'Shared files keep nobody apart: one agent joins them at the end.',
        'limit: max_writers: 9; open now: T-0001-n1, T-0002-n2, talk', 'not looked at: what open lane T-0002-n2 writes: it holds no claim',
        'not looked at: what open lane talk writes: it holds no claim',
        'not looked at: area: lines, because write_areas: is not on; open claims and refuses nothing here', *LAST])
    t.lanes('claim', 'T-0002-n2', 'src/b.py')
    together_is(t, fails, 'off, claimed by hand', ['5'], [
        'group 1, can start now: none', 'group 2, after the open lanes: T-0005',
        'waits for an open lane: T-0005: claim refused: src/b.py meets src/b.py, claimed own by T-0002-n2',
        'limit: max_writers: 9; open now: T-0001-n1, T-0002-n2, talk', 'not looked at: what open lane talk writes: it holds no claim',
        'not looked at: area: lines, because write_areas: is not on; open claims and refuses nothing here', *LAST])
    return fails


def together_row(marker, line, repl, case, tell, why):
    return f'TOGETHER-{marker}', f'{line}  # TOGETHER-{marker}', f'{repl}  # TOGETHER-{marker}', case, f'together {tell}', why


LOCATION_MUTANTS = (
    together_row('ROOT', "rootp = Path(ctx.top, '.sdlc')", "rootp = Path(cwd, '.sdlc')", case_together_locations, 'list location', 'the list depends on the folder'),
    together_row('STATUS', 'local_tickets(ctx.top)}', 'local_tickets(ctx.cwd)}', case_together_locations, 'list location', 'a closed ticket becomes open'),
    together_row('LIMIT', "elif n == 1 and len(reasons) == 1 and reasons[0].startswith('max_writers:'):", 'elif False:', case_together_locations, 'limit', 'one free place is enough'),
    together_row('INTO', ", into='refs/sdlc/planned')", ')', case_together_planned, 'planned', 'a planned writer already looks landed'),
    ('OPEN-TICKET-ROOT', 'Path(cwd if explicit_root else top, root)  # OPEN-TICKET-ROOT', 'Path(cwd, root)  # OPEN-TICKET-ROOT',
     case_together_locations, 'together open location', 'the dry run depends on the folder'),
)


TOGETHER_MUTANTS = tuple(together_row(*x) for x in (  # T-1390
    ('PAIR', 'for o in known[:i] for x in beside(wide, [], {}, wants, [o], t)]', 'for o in known[:0] for x in ()]', case_together, 'all',
     'without it nothing says which file or area keeps two tickets apart'),
    ('LANE', 'for x in beside(wide, lanes, claims, wants, [], t)]', 'for x in ()]', case_together_open, 'open', 'without it an open lane is no reason'),
    ('GROUP', 'if not reasons:', 'if True:', case_together_open, 'open',
     'without it a ticket that open refuses stands in the first group'),
    ('GAPS', "elif wants[t]['gaps']:", 'elif False:', case_together, 'all', 'without it a ticket with no Files: path counts as free'),
    ('DEPENDS', 'ready = all(at.get(x, n) < n for x in needs[t])', 'ready = True', case_together, 'all', 'without it a ticket starts before the one it depends on'),
    ('SHARED', 'shared = {g: who for g, who in shared.items() if len(who) > 1}', 'shared = {}', case_together, 'all', 'without it no shared file is named'),
    ('LISTS', "if off and d['tickets']:", 'if False:', case_together_off, 'off', 'without it a lane that open claimed nothing for is no reason'),
))


MUTANTS_3 = (
    ('REALPATH', 'child, parent = os.path.realpath(str(child)), os.path.realpath(str(parent))' + '  # REALPATH',
     'child, parent = os.path.normpath(str(child)), os.path.normpath(str(parent))' + '  # REALPATH', case_c1_outside,
     'passed a symlinked path', 'C1 passes a symlinked path'),
    ('STATUS-OVERLAP', "r['overlaps'] = {k: v for k, v in hits.items() if v}" + '  # STATUS-OVERLAP',
     "r['overlaps'] = {}" + '  # STATUS-OVERLAP', case_status, 'status overlap',
     'without the overlap column status names no lane sharing a changed path'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
    @cases(10)
    def together_locations():
        need('together locations', case_together_locations(script, base), 'same ticket store and reasons from every checkout')
        need('together planned', case_together_planned(script, base), 'a planned writer has not landed')

    @cases(40)
    def together_view():
        need('together', case_together(script, base), 'list --together prints the groups, what keeps tickets apart, the order, the shared files and what it cannot know (T-1390)')
        need('together open', case_together_open(script, base), 'open lets in what the first group holds and refuses the others with the same lines (T-1390)')
        need('together off', case_together_off(script, base), 'without write_areas: on the lists are compared all the same (T-1390)')

    @cases(25)
    def together_location_mutants():
        each_mutant(LOCATION_MUTANTS)

    @cases(97)
    def together_mutants():
        each_mutant(TOGETHER_MUTANTS)

    @cases(4)
    def status_view():
        need('status', case_status(script, base),
             'status shows ahead/behind, merges clean or conflict, uncommitted count, the gate row by cwd and overlaps on both rows (T-0873)')
