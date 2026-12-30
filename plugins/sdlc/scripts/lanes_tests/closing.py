"""The lanes.py cases of close, sweep, archive and orphans: when a tree and a branch may go, and what is kept (T-1254, T-1262, T-1278, T-1281)."""
import contextlib, fcntl, io, json, os, re, shlex, shutil, subprocess, sys, time
import wtroot
from lanes import HERE, Path, read_json, RECORD, samepath, still_open, utcnow
from lanes_tests.fixtures import FIN_ENV, Fixture, area_fixture, area_ticket, as_agent, everything, finish_fixture, fixed, judge, load_script, replace, ticket_file, today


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


def case_reserved(script, base, methods=('ancestor', 'squash', 'rebase')):
    """A finished lane keeps its file until close, and a squash or rebase also keeps its area (T-1532)."""
    fails = []
    for how in methods:
        t = area_fixture(script, base, 'reserved-' + how, 'area: code alone src/**')
        ticket = area_ticket(t, 1, '- Files: `src/a.py`')
        lane, tree, branch = t.open('one', ticket, '--kind', 'solo')
        other, _, _ = t.open('other', None, '--kind', 'live')
        t.work(tree, {'src/a.py': 'done\n'})
        env = as_agent()
        if how == 'rebase':
            t.commit('main moved', {'README': 'new\n'})
            t.g('cherry-pick', branch)
        else:
            t.merge(branch, squash=how == 'squash')
        area_ticket(t, 1, '- Files: `src/a.py`', status='done', claimed=False)
        hint = f'lane {lane} is finished. Run lanes.py close {lane}'
        area_ticket(t, 2, '- Files: `src/a.py`')
        if how != 'ancestor':
            env.update(pull(t, base, branch, 'closed', '0' * 40))
            stale = fixed(t, fails, 'reserved stale', 'claim', other, 'src/b.py', tell='area refused:', env=env)
            if 'is finished' in stale:
                fails.append(f'reserved stale: a different head counted: {stale}')
            env.update(pull(t, base, branch, 'closed', t.g('rev-parse', branch)))
            # The stub returns merge evidence only if the query can take the lock itself.
            checker = t.dir / 'gh'
            checker.write_text(f'#!{sys.executable}\nimport fcntl, os, sys\n'
                               f'lock = open({str(tree.parent / "lanes.lock")!r})\n'
                               'fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)\n'
                               f'os.execv({shutil.which("gh")!r}, sys.argv)\n')
            checker.chmod(0o755)
            env['PATH'] = str(t.dir) + os.pathsep + os.environ['PATH']
            fixed(t, fails, 'reserved area', 'claim', other, 'src/b.py', tell=hint, env=env)
        fixed(t, fails, 'reserved open', 'open', 'two', '--ticket', 'T-0002', '--kind', 'solo', tell=hint, env=env)
        env.pop('PATH', None)
        for flags in ((), ('--apply', '--delete-branches')):
            fixed(t, fails, 'reserved sweep', 'sweep', *flags, want=0, env=env,
                  tell=f'kept {lane}: active path claim: src/a.py; run lanes.py close {lane}')
        fixed(t, fails, 'reserved file', 'claim', other, 'src/a.py', tell=hint, env=env)
        rc, o = t.lanes('close', lane, env=env)
        if rc or tree.exists() or f'released {lane} src/a.py' not in o or t.lanes('claim', other, 'src/a.py', env=env)[0]:
            fails.append(f'reserved close {how}: want a named close to free the file, got {rc}: {o}')
    return fails


def case_reserved_empty(script, base):
    """An empty lane may be finished only when its tickets say so and the tree is clean."""
    t = area_fixture(script, base, 'reserved-empty', 'area: code alone src/**')
    ticket = area_ticket(t, 1, '- Files: `src/a.py`')
    lane, tree, _ = t.open('one', ticket, '--kind', 'solo')
    other, _, _ = t.open('other', None, '--kind', 'live')
    area_ticket(t, 2, '- Files: `src/a.py`')
    fails = []
    for state in ('active', 'done', 'dirty'):
        if state == 'done':
            area_ticket(t, 1, '- Files: `src/a.py`', status='done', claimed=False)
        if state == 'dirty':
            t.write({'src/a.py': 'new work\n'}, cwd=tree)
        for args in (('claim', other, 'src/b.py'), ('open', 'two', '--ticket', 'T-0002', '--kind', 'solo')):
            o = fixed(t, fails, 'reserved empty', *args, tell='area refused:')
            hint = f'lane {lane} is finished. Run lanes.py close {lane}'
            if (hint in o) != (state == 'done') or (state == 'done' and 'wait until it lands' in o):
                fails.append(f'reserved empty {state}: {o}')
    return fails


def case_reserved_finish(script, base):
    t, lane, tree, branch = finish_fixture(script, base, 'reserved-finish', verdict=None, gate='true', config=['write_areas: on'],
                                          body='- Files: `fin.txt`, `fin2.txt`\n')
    judge(t, script, tree, branch)('verifier-L2')
    claims = tree.parent / 'claims.json'
    if lane not in claims.read_text():
        return ['reserved finish: no claim before finish']
    rc, o = t.lanes('finish', lane, env=FIN_ENV)
    if rc or tree.exists() or lane in claims.read_text():
        return [f'reserved finish: want finish to drop the claims, got {rc}: {o}']
    return []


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
        replace(mod, copy_sdlc=copy, carry_lane_records=carry, git=git_)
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
    replace(mod, copy_sdlc=copy, git=git_)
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
    replace(mod, git=git_)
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
        replace(mod, copy_sdlc=copy, carry_lane_records=carry, git=git_)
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
    replace(mod, copy_sdlc=copy)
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
        replace(mod, carry_lane_records=carry, git=git_)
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


def case_ignored_disposable(script, base):
    """T-1317: an ignored folder that is itself in DISPOSABLE yields nothing, at the top or deeper; a file of such a name,
    an untracked folder and an ignored folder of another name are listed as before."""
    t = Fixture(base, script, 'disposable')
    t.commit('ignore', {'.gitignore': 'node_modules/\n__pycache__/\n.pytest_cache/\n.mypy_cache/\n.ruff_cache/\n.DS_Store\nbuild/\n'
                                      '!/loose/__pycache__/\n!/vendor/__pycache__/\n', 'pkg/keep': 'k\n'})
    t.write({'node_modules/a.js': 'x\n', 'pkg/node_modules/a.js': 'x\n', '__pycache__/a.pyc': 'x\n', '.pytest_cache/a': 'x\n',
             '.mypy_cache/a': 'x\n', '.ruff_cache/a': 'x\n', '.DS_Store/a': 'x\n', 'pkg/.DS_Store': 'x\n', 'build/out.txt': 'x\n',
             'loose/__pycache__/m.txt': 'x\n'})
    t.g('init', '-q', str(t.top / 'vendor' / '__pycache__'))  # git names a nested repository as one '??' folder
    t.write({'vendor/__pycache__/n.txt': 'x\n'})
    got = sorted(load_script(script).ignored_files(str(t.top)))
    want = [('!!', 'build/out.txt'), ('!!', 'pkg/.DS_Store'), ('??', 'loose/__pycache__/m.txt'), ('??', 'vendor/__pycache__')]
    return [] if got == want else [f'disposable folders: want {want}, got {got}']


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
    ('FINISH-CHECK-NT', 'held = None if force else tree_block(ctx, str(tree), asked=True)' + '  # FINISH-CHECK\n', 'held = None\n', case_finish_check,
     'finish check no-ticket: a ref', 'without the early check finish --no-ticket merges before it stops (T-1262)'),
    ('IDENTITY', 'moved = identity_block(ctx, d, tip)' + '  # IDENTITY', 'moved = None  # IDENTITY', case_live_checkout, 'live close unique',
     'without the check the preview of a close passes a detached tree (T-1278)'),
    ('LIVE-HEAD', "if ref != f'refs/heads/{b}':" + '  # LIVE-HEAD', 'if False:  # LIVE-HEAD', case_live_checkout, 'live same',
     'without the symbolic HEAD test sweep takes a tree detached at the merged tip (T-1278)'),
    ('RECORD-PATH', "if rec.get('path') and not samepath(rec['path'], path):" + '  # RECORD-PATH', 'if False:  # RECORD-PATH', case_live_checkout,
     'live elsewhere', 'without the path test sweep takes a tree whose record belongs to another (T-1278)'),
    ('PATH-CLAIM', 'why = path_claims(ctx, d)' + '  # PATH-CLAIM', 'why = None  # PATH-CLAIM', case_live_checkout, 'live claimed',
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
    ('FINISH-IDENTITY-NT', 'moved = identity_block(ctx, d)' + '  # FINISH-IDENTITY\n', 'moved = None\n', case_live_finish, 'live finish no-ticket',
     'without the check finish --no-ticket commits off the branch (T-1278)'),
    ('HOST-OWNED', 'host = host_of(d0)' + '  # HOST-OWNED', 'host = None  # HOST-OWNED', case_host_owned,
     'host-owned tree listed', 'without the host-owned test sweep lists a Codex or agent-x tree'),
)


MUTANTS_2 = (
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
     'late: want', 'without the last look a target rewound right before the removal loses the tree (T-1281)'),
)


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
    ('HOST-GONE', "and landed_and_gone(top, o['path'], o['branch'], b):"
     + '  # HOST-GONE', 'and True:  # HOST-GONE', case_host_removed_unmerged, 'host removed unmerged',
     'without the ancestor test a removed host tree with unmerged work no longer holds the integration tree open'),
    ('DISPOSABLE-FOLDER', "if os.path.basename(rel.rstrip('/')) in DISPOSABLE:" + '  # DISPOSABLE-FOLDER', 'if False:  # DISPOSABLE-FOLDER',
     case_ignored_disposable, "('!!', 'node_modules/a.js')", 'without the folder test an ignored node_modules at the top is listed file by file (T-1317)'),
)


RESERVED_MUTANTS = (
    ('RESERVED-OPEN', 'area_refused(ctx, lanes, held_claims(ctx, lanes), area, ask=True)', 'area_refused(ctx, lanes, held_claims(ctx, lanes), area)',
     lambda s, b: case_reserved(s, b, ('rebase',)), 'reserved open', 'without preflight evidence an automatic claim misses a rebase'),
    ('RESERVED-EMPTY', 'if not empty_finished(ctx, d):', 'if True:', case_reserved_empty, 'reserved empty done',
     'without local ticket status a finished lane with no commit gets no advice'),
    ('RESERVED-FILE', 'refused += handover_lines(ctx, lanes, holders, ask=True)', 'pass',
     lambda s, b: case_reserved(s, b, ('ancestor',)), 'reserved file', 'without the hint a file refusal gives no close command'),
    ('RESERVED-AREA', 'refused += handover_lines(ctx, lanes, holders, ask=True)', 'refused += handover_lines(ctx, lanes, holders)',
     lambda s, b: case_reserved(s, b, ('squash',)), 'reserved area', 'without merge evidence an area refusal misses the squash'),
    ('RESERVED-RELEASE', "released = drop_claims(ctx, d['path']) if retire is None else []", 'released = []',
     lambda s, b: case_reserved(s, b, ('ancestor',)), 'reserved close', 'without release a named close leaves the claims behind'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
    @cases(40)
    def reserved():
        need('reserved', case_reserved(script, base), 'sweep keeps claimed files and refusals show the named close (T-1532)')

    @cases(40)
    def reserved_mutants():
        each_mutant(RESERVED_MUTANTS)

    @cases(10)
    def reserved_empty():
        need('reserved empty', case_reserved_empty(script, base), 'only a clean empty lane on a done ticket gets close advice (T-1532)')

    @cases(10)
    def reserved_finish():
        need('reserved finish', case_reserved_finish(script, base), 'finish releases the files (T-1532)')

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

    @cases(1)
    def ignored_disposable():
        need('ignored disposable', case_ignored_disposable(script, base),
             'an ignored folder named in DISPOSABLE is not walked or listed, at the top or deeper; everything else is listed as before (T-1317)')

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
