"""The lanes.py cases of path claims and write areas (T-0874, T-1286)."""
import argparse, json, os, re, subprocess, sys
import tickets
from lanes import Path
from lanes_tests.fixtures import FIN_ENV, Fixture, area_fixture, area_open, area_ticket, as_agent, finish_fixture, fixed, load_script, replace, ticket_file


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
        replace(mod, flock=flock_)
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
    replace(mod, write_claims=broken)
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


MUTANTS_3 = (
    ('CLAIM-OWNER', "if mode == 'own' or h['mode'] != 'append':" + '  # CLAIM-OWNER', 'if False:  # CLAIM-OWNER',
     case_claims, 'claim owner', 'without the owner check a lane claims a path another open lane owns'),
    ('CLAIMS-READY', 'owned, append = claim_lines(ctx, lanes, d)' + '  # CLAIMS-READY', 'owned, append = [], []  # CLAIMS-READY',
     case_claims_check, 'claims ready', 'without the claims check ready pins a lane changing a path another lane owns'),
)


def register_selftest(script, base, cases, need, each_mutant):
    """Register the cases of this area on cases."""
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

    @cases(179)
    def area_mutants():
        each_mutant(AREA_MUTANTS)
