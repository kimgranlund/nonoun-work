"""The lanes.py cases of what only looks: list, status, who, --overlap and check."""
import json, os, re, time
from lanes import RECORD, utcnow
from lanes_tests.fixtures import Fixture, ticket_file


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
    @cases(4)
    def status_view():
        need('status', case_status(script, base),
             'status shows ahead/behind, merges clean or conflict, uncommitted count, the gate row by cwd and overlaps on both rows (T-0873)')
