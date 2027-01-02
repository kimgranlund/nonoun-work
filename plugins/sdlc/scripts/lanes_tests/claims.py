"""The lanes.py cases of path claims and write areas (T-0874, T-1286)."""
import argparse, json, os, re, subprocess, sys
import tickets
from lanes import Path
from lanes_tests.fixtures import FIN_ENV, Fixture, area_fixture, area_open, area_ticket, as_agent, cli, finish_fixture, fixed, load_script, replace, ticket_file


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


def case_claim_roots(script, base):
    """T-1614: change each setting, leaving the writer where Git registered it."""
    fails = []
    for key in ('lanes_root', 'worktree_root'):
        t = Fixture(base, script, 'claim-roots')
        old = f'{key}: ../first root\n'
        t.write({'.sdlc/config': old})
        a, tree, _ = t.open('first', None, '--kind', 'live')
        rc, o = t.lanes('claim', a, 'one.py', 'two.py')
        if rc:
            return [f'claim setup: {o}']
        t.write({'.sdlc/config': f'{key}: ../second\n'})
        b, other, _ = t.open('second', None, '--kind', 'live')
        rc, o = t.lanes('claim', b, 'one.py', cwd=other)
        if rc != 1 or f'claimed own by {a}' not in o:
            fails.append(f'claim root {key}: second writer got {rc}: {o}')
            continue
        t.write({'two.py': 'work'}, cwd=other)
        rc, o = t.lanes('claims', 'check', cwd=other)
        if rc != 1 or f'owned by {a}: two.py' not in o:
            fails.append(f'claim check {key}: {rc}: {o}')
        if key == 'lanes_root':
            rc, o = t.lanes('claim', '--release', a, 'two.py')
            if rc or f'released {a} two.py' not in o:
                fails.append(f'claim release {key}: {rc}: {o}')
        rc, o = t.lanes('close', a, '--force', cwd=tree) if key == 'worktree_root' else t.lanes('close', a)
        if rc or tree.exists() or f'released {a} one.py' not in o:
            fails.append(f'claim close {key}: {rc}: {o}')
            continue
        t.write({'.sdlc/config': old})
        t.open('first', None, '--kind', 'live')
        if t.lanes('owners', '--json') != (0, '[]') or t.lanes('claim', b, 'one.py', 'two.py')[0]:
            fails.append(f'claim return {key}: a reopened lane recovered old claims')
    return fails


def case_claim_registration(script, base):
    """A registered lane can be the caller's own checkout of a bare repository
    or a legacy lane without a .lane.json file."""
    fails = []
    for kind in ('bare', 'worktree-config', 'legacy', 'fallback'):
        t = Fixture(base, script, 'claim-' + kind)
        old = t.dir / 'old'
        if kind in ('bare', 'worktree-config'):
            bare, main = t.dir / 'kit.git', t.dir / 'main'
            t.g('clone', '-q', '--bare', str(t.top), str(bare))
            if kind == 'worktree-config':
                t.g('config', 'extensions.worktreeConfig', 'true', cwd=bare)
                t.g('config', '--worktree', 'core.bare', 'true', cwd=bare)
                t.g('config', '--local', '--unset', 'core.bare', cwd=bare)
            t.g('worktree', 'add', '-q', str(main), 'main', cwd=bare)
            t.top = main
        t.write({'.sdlc/config': f'worktree_root: {old}\n'})
        if kind == 'fallback':
            t.write({'.worktrees/claims.json': '{}'})
            (t.dir / 'new').mkdir()
            (t.dir / 'new' / 'claims.json').write_text('{}')
        if kind != 'legacy':
            a, tree, _ = t.open('first', None, '--kind', 'live')
        else:
            a, tree = 'first', old / 'first'
            (old / 'logs').mkdir(parents=True)
            (old / 'merge.lock').touch()
            t.g('worktree', 'add', '-q', '-b', a, str(tree), 'main')
        if t.lanes('claim', a, 'same.py')[0]:
            return [f'claim {kind}: setup failed']
        t.write({'.sdlc/config': f'worktree_root: {t.dir}/new\n'})
        b, _, _ = t.open('second', None, '--kind', 'live')
        if kind == 'worktree-config':
            rc, out = t.lanes('probe', 'third', '--agent', 'codex', '--json', cwd=tree)
            probe = json.loads(out) if not rc else {}
            if (probe.get('action'), probe.get('base'), probe.get('into')) != ('open', 'main', 'main'):
                fails.append(f'probe from a linked checkout: {rc}: {out}')
        code, rows = t.lanes('owners', '--json', cwd=tree)
        rc, o = t.lanes('claim', b, 'same.py', cwd=tree)
        if code or [(h['lane'], h['glob']) for h in json.loads(rows)] != [(a, 'same.py')] or rc != 1 or f'claimed own by {a}' not in o:
            fails.append(f'claim {kind}: want the first owner alone, got {rows} and {rc}: {o}')
    return fails


def case_host_claim_root(script, base):
    """A host record stays in the old root. Git still lists the claimed path."""
    t = Fixture(base, script, 'host-claim')
    t.write({'.sdlc/config': 'worktree_root: ../old\n'})
    host, branch = 'agent-first', 'worktree-agent-first'
    tree = t.top / '.claude' / 'worktrees' / host
    load_script(script).host_record(host, branch, 'main', [], cwd=str(t.top))
    t.g('worktree', 'add', '-q', '-b', branch, str(tree), 'main')
    if t.lanes('claim', host, 'same.py')[0]:
        return ['host claim setup failed']
    t.write({'.sdlc/config': 'worktree_root: ../new\n'})
    b, _, _ = t.open('second', None, '--kind', 'live')
    code, rows = t.lanes('owners', '--json')
    rc, o = t.lanes('claim', b, 'same.py')
    if code or [(h['lane'], h['glob']) for h in json.loads(rows)] != [(host, 'same.py')] or rc != 1 or f'claimed own by {host}' not in o:
        return [f'host claim lost: want the first owner alone, got {rows} and {rc}: {o}']
    if t.lanes('claim', host, 'another.py')[0] != 2:
        return ['host claim: a tree without a visible lane record acquired a new claim']
    t.g('worktree', 'remove', str(tree))
    if t.lanes('owners', '--json') != (0, '[]') or t.lanes('claim', b, 'same.py')[0]:
        return ['host claim: removing the registered tree did not free the path']
    return []


def case_claim_root_race(script, base):
    """T-1614: a new file cannot hide the old one. Two writers reach the first
    update together. Then race an automatic open against a different root lock."""
    t = Fixture(base, script, 'claim-root-race')
    t.write({'.sdlc/config': 'lanes_root: ../old\n'})
    a, tree, _ = t.open('first', None, '--kind', 'live')
    if t.lanes('claim', a, 'old.py')[0]:
        return ['claim race setup failed']
    t.write({'.sdlc/config': 'lanes_root: ../new\n'})
    b, other, _ = t.open('second', None, '--kind', 'live')
    old = tree.parent / 'claims.json'
    (other.parent / 'claims.json').write_text('{}')
    before = old.read_text()
    old.write_text('{')
    rc, o = t.lanes('claim', b, 'old.py')
    old.write_text(before)
    if rc != 1 or str(old) not in o:
        return [f'claim damaged: want a stop naming the old file, got {rc}: {o}']
    expected = {('old.py', a)}
    for files, codes in [(('a.py', 'b.py'), [0, 0]), (('both.py', 'both.py'), [0, 1])]:
        ps = [subprocess.Popen([sys.executable, str(script), 'claim', name, f], cwd=cwd,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
              for name, f, cwd in zip((a, b), files, (tree, other))]
        said = [p.communicate(timeout=60)[0] for p in ps]
        expected.update((f, name) for p, name, f in zip(ps, (a, b), files) if p.returncode == 0)
        rc, o = t.lanes('owners', '--json')
        if sorted(p.returncode for p in ps) != codes or rc or {(r['glob'], r['lane']) for r in json.loads(o)} != expected:
            return [f'claim race: want {codes} and {expected}, got {said}: {o}']

    # A checkout hook runs after open checked claims and before it writes them.
    t = area_fixture(script, base, 'claim-root-open', 'worktree_root: ../before')
    a, _, _ = t.open('first', None, '--kind', 'live')
    area_ticket(t, 1, '- Files: `src/a.py`')
    hook = t.top / '.git' / 'hooks' / 'post-checkout'
    hook.write_text(f'#!{sys.executable}\nimport os, sys\nos.chdir({str(t.top)!r})\n'
                    'with open(".sdlc/config", "w") as f: f.write("write_areas: on\\nworktree_root: ../after\\n")\n'
                    f'os.execl(sys.executable, sys.executable, {str(script)!r}, "claim", {a!r}, "src/a.py")\n')
    hook.chmod(0o755)
    rc, o = area_open(t, 1)
    code, owners = t.lanes('owners', '--json')
    if rc != 1 or f'claimed own by {a}' not in o or code or [(r['lane'], r['glob']) for r in json.loads(owners)] != [(a, 'src/a.py')] \
            or t.ok('rev-parse', '-q', '--verify', 'refs/heads/lane/T-0001-n1'):
        return [f'claim late open: want first writer alone and automatic open undone, got {rc}: {o}, {owners}']
    return []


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
    ctx = argparse.Namespace(top=str(top), cfg=dict(max_writers=1, write_areas=True, shared_paths=[], areas=[], area_faults=[]))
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
    """T-1532: sweep keeps a finished ticket's automatic claims and a live lane's manual claims."""
    t, fails, env = area_fixture(script, base, 'area-sweep'), [], as_agent()
    area_ticket(t, 1, '- Files: `src/a.py`')
    lanes = [t.open('n1', 'T-0001', '--kind', 'solo'), t.open('talk', None, '--kind', 'live')]
    t.lanes('claim', 'talk', 'lib/x.py')
    for i, (_, tree, b) in enumerate(lanes):
        t.work(tree, {('src/a.py', 'lib/x.py')[i]: 'done\n'})
        t.merge(b)
    area_ticket(t, 1, '- Files: `src/a.py`', status='done', claimed=False)
    leaf, tree, _ = lanes[0]
    t.g('worktree', 'lock', str(tree))
    fixed(t, fails, 'area sweep locked', 'sweep', want=0, tell=f'When finished, run lanes.py close {leaf}', env=env)
    t.g('worktree', 'unlock', str(tree))
    rc, o = t.lanes('sweep', '--apply', env=env)
    if rc or any(not tree.exists() or f'lanes.py close {leaf}' not in o for leaf, tree, _ in lanes):
        fails.append(f'area sweep: want both claimed lanes kept with close commands, got {rc}: {o}')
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


def case_areas_config(script, base):
    """T-1320, in process: what an `area:` line may say, and that nothing reads it without `write_areas: on`."""
    mod, fails = load_script(script), []
    top = Path(base) / f'areas-config-{Fixture.n}-{Path(script).parent.name}'
    (top / '.sdlc').mkdir(parents=True)

    def read(*lines):
        # Only the area parser is under test. This folder has no Git repository to discover.
        (top / '.sdlc' / 'config').write_text('lanes_root: lanes\n' + '\n'.join(lines) + '\n')
        cfg = mod.config(top)
        return cfg['areas'], cfg['area_faults']
    got = read('write_areas: on', 'area: contracts alone api/schema/** db/migrations/', '# area: old x/**', '  area: design-system tokens/**, ui/**,', 'area: solo alone.txt')
    if got != ([('contracts', True, ['api/schema/**', 'db/migrations']), ('design-system', False, ['tokens/**', 'ui/**']), ('solo', False, ['alone.txt'])], []):
        fails.append(f'areas config: got {got}')
    for line, why in (('contracts alone', 'names no path'), ('contracts', 'names no path'), ('', 'names no area'), ('alone api/**', 'names no area'),
                      ('api/** db/**', 'names no area'), ('app lib/**', 'the name app is used twice'), ('x /etc/x', '/etc/x is no path inside'),
                      ('x a/** ../y', '../y is no path inside')):
        areas, faults = read('write_areas: on', 'area: app src/**', f'area: {line}')
        if areas != [('app', False, ['src/**'])] or len(faults) != 1 or f'`area: {line}`: ' not in faults[0] or why not in faults[0]:
            fails.append(f'areas config {line!r}: want one fault that says {why!r}, got {areas} {faults}')
        for off in ('write_areas: off', '# none'):
            if read(off, 'area: app src/**', f'area: {line}') != ([], []):
                fails.append(f'areas config off {line!r}: want no area read with {off}')
    return fails


def case_areas_match(script, base):
    """T-1320, in process: the areas that a lane's claims write in: the first line that matches a path, never a shared one."""
    mod, fails = load_script(script), []
    top = Path(base) / f'areas-match-{Fixture.n}-{Path(script).parent.name}'
    (top / 'api' / 'schema').mkdir(parents=True)
    areas = [('contracts', True, ['api/schema/**', 'db']), ('tooling', True, ['*.lock', 'api/ci.yml']), ('app', False, ['api/**', 'src/**']),
             ('all-schema', False, ['api/schema/*.sql'])]
    ctx = argparse.Namespace(top=str(top), cfg=dict(shared_paths=['api/log/**', 'db/seed.sql'], areas=areas, area_faults=[]))
    for claims, want in (({'api/schema/a.sql': 'own'}, ['contracts']), ({'api/schema': 'own'}, ['contracts']), ({'db/new/x.sql': 'own'}, ['contracts']),
                         ({'api/ci.yml': 'own'}, ['tooling']), ({'api/x.py': 'own'}, ['app']), ({'api/**': 'own'}, ['contracts', 'tooling', 'app']),
                         ({'src/a.py': 'own', 'npm.lock': 'own'}, ['tooling', 'app']), ({'docs/x.md': 'own'}, []), ({'api/schema/a.sql': 'append'}, []),
                         ({'api/log/x.md': 'own'}, []), ({'db/seed.sql': 'own'}, []),
                         ({'api/**': 'own', 'api/schema/**': 'append'}, ['tooling', 'app']), ({'**': 'own'}, ['contracts', 'tooling', 'app']), ({}, [])):
        got = mod.areas_of(ctx, claims)
        if got != want:
            fails.append(f'areas match {claims}: want {want}, got {got}')
    return fails


AREA_LINES = ('area: contracts alone api/schema/** db/**', 'area: tooling alone ci/**', 'area: app api/** src/**', 'shared_paths: db/log.md', 'max_writers: 9')


def areas_fixture(script, base, label):
    """An area_fixture with AREA_LINES, and opened(n, *want, no=()) and refused(label, n, area, lane) for the tickets of the case."""
    t, fails = area_fixture(script, base, label, *AREA_LINES), []

    def opened(n, *want, no=()):
        rc, o = area_open(t, n)
        if rc or any(x not in o.splitlines() for x in want) or any(x in o for x in no):
            fails.append(f'areas opened {n}: want {want} and not {no}, got {rc}: {o}')

    def refused(what, n, area, lane, cmds=('open',)):
        for cmd in cmds:
            fixed(t, fails, f'areas alone, {what}, {cmd}', cmd, f'n{n}', '--ticket', f'T-{n:04d}', '--kind', 'solo',
                  tell=f'area refused: {area} takes one writer at a time, and lane {lane} writes there')

    def shown():
        return {r['lane']: r.get('areas') for r in json.loads(t.lanes('list', '--json')[1])}
    return t, fails, opened, refused, shown


def case_areas_open(script, base):
    """T-1320: open and probe refuse a second writer lane in an area marked alone, by area and lane, also when the files differ; an area
    without the mark goes by files, a Shared: and a shared_paths: path count in none; open and list name the areas."""
    t, fails, opened, refused, shown = areas_fixture(script, base, 'parts-open')
    area_ticket(t, 1, '- Files: `api/schema/a.sql`')
    area_ticket(t, 2, '- Files: `db/b.sql`')
    area_ticket(t, 3, '- Files: `src/a.py`', '- Shared: `api/schema/index.md`')
    area_ticket(t, 4, '- Files: `src/b.py`, `api/c.py`, `db/log.md`')
    area_ticket(t, 5, '- Files: `docs/other.md`')
    area_ticket(t, 6, '- Files: `ci/x`, `lib/x.py`, `src/c.py`')
    opened(1, 'areas: contracts', no=('crosses areas',))
    refused('files differ', 2, 'contracts', 'T-0001-n1', ('open', 'probe'))
    opened(3, 'areas: app', no=('crosses areas',))
    opened(4, 'areas: app', no=('crosses areas',))
    opened(5, 'areas: none, so it goes by files')
    opened(6, 'areas: tooling, app', 'crosses areas: T-0006 writes in 2 areas: one writer is fine for a small ticket')
    text = t.lanes('list')[1].splitlines()
    if shown() != {'T-0001-n1': ['contracts'], 'T-0003-n3': ['app'], 'T-0004-n4': ['app'], 'T-0005-n5': [], 'T-0006-n6': ['tooling', 'app']} or \
            not any('T-0001-n1' in x and x.endswith('  areas: contracts') for x in text) or any('T-0005-n5' in x and 'areas:' in x for x in text):
        fails.append(f'areas list: got {shown()}: {text}')
    return fails


def case_areas_claim(script, base):
    """T-1320: lanes.py claim refuses a further file in an area marked alone where another lane writes; the lane's own claims, an append
    claim and what the lane holds as append do not count, and an integration lane is no writer, as the holder or as the one that asks."""
    t, fails, opened, _, shown = areas_fixture(script, base, 'parts-claim')
    area_ticket(t, 1, '- Files: `api/schema/a.sql`')
    area_ticket(t, 2, '- Files: `src/a.py`')
    opened(1)
    opened(2)
    fixed(t, fails, 'areas claim', 'claim', 'T-0002-n2', 'db/c.sql', tell='area refused: contracts takes one writer at a time, and lane T-0001-n1 writes there')
    wave, _, _ = t.open('wave/1', None, '--kind', 'integration')
    for what, lane, *a in (('own', 'T-0001-n1', 'api/schema/b.sql'), ('append', 'T-0002-n2', 'api/schema/more.md', '--append'), ('by files', 'T-0002-n2', 'api/x.py'),
                           ('shared', 'T-0002-n2', 'db/log.md'), ('append held', 'T-0002-n2', 'db/**', '--append'), ('append held', 'T-0002-n2', 'db*/x.sql'),
                           ('integration holds', wave, 'ci/a'), ('integration holds', 'T-0002-n2', 'ci/b'), ('integration asks', wave, 'ci/c')):
        rc, o = t.lanes('claim', lane, *a)
        if rc:
            fails.append(f'areas claim {what}: want {lane} to claim {a}, got {rc}: {o}')
    if shown()[wave] != []:
        fails.append(f'areas claim integration holds: want no areas in list for {wave}, got {shown()}')
    return fails


def case_areas_landed(script, base):
    """T-1320: a lane holds its area with no commit yet, before its merge, with new work after it, and while its target is not made; it
    holds none once into has all of its work, or once it is closed."""
    t, fails, opened, refused, shown = areas_fixture(script, base, 'parts-landed')
    for n, path in ((1, 'db/a.sql'), (2, 'db/b.sql'), (3, 'db/c.sql'), (4, 'ci/a'), (5, 'ci/b'), (6, 'db/d.sql')):
        area_ticket(t, n, f'- Files: `{path}`')
    opened(1)
    tree = t.tree('T-0001-n1')
    b = t.g('branch', '--show-current', cwd=tree)
    t.commit('main moves', {'keep.txt': 'more\n'})
    t.g('merge', '-q', '--ff-only', 'main', cwd=tree)
    refused('no commit yet', 2, 'contracts', 'T-0001-n1')
    t.work(tree, {'db/a.sql': 'x\n'})
    refused('not merged', 2, 'contracts', 'T-0001-n1')
    t.merge(b)
    t.write({'db/a.sql': 'y\n'}, cwd=tree)
    refused('new work', 2, 'contracts', 'T-0001-n1')
    t.g('checkout', '-q', '--', '.', cwd=tree)
    opened(2)
    if shown() != {'T-0001-n1': [], 'T-0002-n2': ['contracts']}:
        fails.append(f'areas landed: want list to show no area for the landed lane, got {shown()}')
    refused('before the close', 3, 'contracts', 'T-0002-n2')
    t.ok('worktree', 'unlock', str(t.tree('T-0002-n2')))
    rc, o = t.lanes('close', 'T-0002-n2', '--discard')
    if rc:
        fails.append(f'areas closed: the close failed: {rc}: {o}')
    opened(3)
    if fails:
        return fails  # a lane the next steps work in did not open
    t.work(t.tree('T-0003-n3'), {'db/c.sql': 'x\n'})
    refused('before the fast-forward', 6, 'contracts', 'T-0003-n3')
    t.g('merge', '-q', '--ff-only', t.g('branch', '--show-current', cwd=t.tree('T-0003-n3')))
    opened(6)
    rc, o = area_open(t, 4, '--into', 'later')
    if rc:
        fails.append(f'areas into: want a lane into a branch made later, got {rc}: {o}')
    refused('target not made', 5, 'tooling', 'T-0004-n4')
    return fails


def case_areas_forward(script, base):
    """T-1320, in process: after a fast-forward has_landed tells a lane whose own commits are in main from one that has none, by the
    reflog of its branch; without a reflog the lane has not landed, unless a merge commit shows its changes."""
    t, fails, mod = Fixture(base, script, 'forward'), [], load_script(script)
    t.write({'.git/info/exclude': '.lane.json\n'})

    def row(name, want, *steps):
        """One lane on branch name, the steps run in its tree or in main, then the question."""
        tree = t.dir / name
        t.g('worktree', 'add', '-q', '-b', name, str(tree), 'main')
        sha = t.g('rev-parse', 'main')

        def do(step):
            if step == 'commit':
                t.commit('work', {f'{name}.txt': 'x\n'}, cwd=tree)
            elif step == 'main moves':
                t.commit('main moves', {f'main-{name}.txt': f'{len(t.g("log", "--format=%h"))}\n'})
            elif step == 'main has it':
                t.g('merge', '-q', '--ff-only', name)
            elif step == 'main merges':
                t.merge(name)
            elif step == 'expire':
                t.g('reflog', 'expire', '--expire=all', f'refs/heads/{name}')
            else:
                t.g(*step.split(), cwd=tree)
        for step in steps:
            do(step)
        d = dict(lane=name, path=str(tree), branch=name, into='main', base_sha=sha, exists=True, tickets=[], kind='live', owner='record')
        got = mod.has_landed(mod.Ctx(str(t.top)), d)
        if got != want:
            fails.append(f'areas forward {name}: want {"landed" if want else "not landed"}, got {got}')
    t.g('checkout', '-q', '-b', 'side')
    t.commit('side', {'side.txt': 'x\n'}, days=5)
    t.g('checkout', '-q', 'main')
    patch = t.dir / 'side.patch'
    patch.write_text(t.g('format-patch', '-1', 'side', '--stdout') + '\n')
    row('plain', True, 'commit', 'main has it')
    row('main-moved-on', True, 'commit', 'main has it', 'main moves')
    row('took-main-in', True, 'commit', 'main moves', 'merge -q --no-edit main', 'main has it')
    row('amended', True, 'commit', 'commit -q --amend -m again', 'main has it')
    row('picked', True, 'cherry-pick side', 'main has it')
    row('reverted', True, 'revert --no-edit HEAD', 'main has it')
    row('mailed', True, f'am -q {patch}', 'main has it')
    row('rebased', True, 'commit', 'main moves', 'rebase -q main', 'main has it')
    row('pulled-rebased', True, 'commit', 'main moves', 'pull -q --rebase . main', 'main has it')
    row('merged-no-reflog', True, 'commit', 'expire', 'main merges')
    row('empty', False)
    row('empty-forwarded', False, 'main moves', 'merge -q --ff-only main')
    row('empty-pulled', False, 'main moves', 'pull -q --ff-only . main')
    row('empty-rebased', False, 'main moves', 'rebase -q main')
    row('empty-reset', False, 'main moves', 'reset -q --hard main')
    row('taken-back', False, 'commit', 'main moves', 'reset -q --hard main')
    row('no-reflog', False, 'commit', 'expire', 'main has it')
    return fails


def case_areas_cross(script, base):
    """T-1320, in process: write_area, whose lines open prints, says once that a ticket crosses areas, and suggests a split from size L3
    up; a lane with no ticket gets no line."""
    t, fails, _, _, _ = areas_fixture(script, base, 'parts-cross')
    mod = load_script(script)
    ctx = mod.Ctx(str(t.top))

    def said(*ids, kind='solo'):
        return [x for x in mod.write_area(ctx, kind, ids, t.top / '.sdlc', 'HEAD')['lines'] if 'areas: ' in x and not x.startswith('write areas: ')]
    for n, size, split in ((1, 'L1', False), (2, 'L2', False), (3, 'L3', True), (4, 'L4', True), (5, 'L5', True)):
        area_ticket(t, n, '- Files: `api/schema/a.sql`, `src/a.py`')
        p = t.top / '.sdlc' / f'{n:04d}-t' / 'handoff.md'
        p.write_text(p.read_text().replace('size: L1', f'size: {size}'))
        want = f'crosses areas: T-{n:04d} writes in 2 areas: ' + (
            f'T-{n:04d} is {size}, so consider splitting it by area and landing contracts first, then the design system, app code and content'
            if split else 'one writer is fine for a small ticket')
        if said(f'T-{n:04d}') != ['areas: contracts, app', want]:
            fails.append(f'areas cross {size}: want {want!r}, got {said(f"T-{n:04d}")}')
    if said(kind='live'):
        fails.append(f'areas cross live: want no area named for a lane with no ticket, got {said(kind="live")}')
    return fails


def case_list_bad_area(script, base):
    """T-1539: list keeps stdout for the rows, including JSON, and gives open's diagnostic even without a row."""
    t, fails = area_fixture(script, base, 'list-bad-area'), []
    cfg = t.top / '.sdlc' / 'config'

    def run(*args):
        result = cli(script, args, t.top, dict(os.environ), t.top, timeout=30, raw=True)
        if result is not None:
            return result
        r = subprocess.run([sys.executable, str(script), *args], cwd=t.top, capture_output=True, timeout=30)
        return r.returncode, r.stdout, r.stderr

    bad = 'area: src alone\n'
    cfg.write_text('write_areas: on\n' + bad)
    rc, _, error = run('open', 'talk', '--kind', 'live')
    if rc != 1 or b'it names no path' not in error:
        return [f'list bad area: expected open to refuse the missing path, got {rc}: {error!r}']
    for args, out in (((), b''), (('--json',), b'[]\n')):
        got = run('list', *args)
        if got != (0, out, error):
            fails.append(f'list bad area empty {args}: expected only the warning {error!r}, got {got}')

    good = 'write_areas: on\narea: app src/**\n'
    cfg.write_text(good)
    area_ticket(t, 1, '- Files: `src/a.py`')
    if area_open(t, 1)[0]:
        return fails + ['list bad area: valid area did not open']
    for mode, settings, warning in (('on', good, error), ('off', 'write_areas: off\n', b'')):
        cfg.write_text(settings)
        for args in ((), ('--json',)):
            rc, out, err = run('list', *args)
            if rc or err or b'T-0001-n1' not in out:
                fails.append(f'list valid area {mode} {args}: got {rc}, {out!r}, {err!r}')
            cfg.write_text(settings + bad)
            got = run('list', *args)
            if got != (0, out, warning):
                fails.append(f'list bad area {mode} {args}: expected unchanged rows and {warning!r}, got {got}')
            cfg.write_text(settings)
    return fails


def case_areas_bad(script, base):
    """T-1320: a bad area: line stops open, probe and claim with the line and changes nothing; with write_areas: off, or without an
    area: line, no command says a word of areas."""
    t, fails, _, _, _ = areas_fixture(script, base, 'parts-bad')
    t.lanes('open', 'talk', '--kind', 'live')
    for n in (7, 8, 9):
        area_ticket(t, n, f'- Files: `lib/x{n}.py`, `src/x{n}.py`')
    cfg = t.top / '.sdlc' / 'config'
    good = cfg.read_text()
    for line in ('area: broken alone', 'area: app lib/**'):
        cfg.write_text(good + line + '\n')
        for a in (('open', 'n7', '--ticket', 'T-0007', '--kind', 'solo'), ('probe', 'n7', '--ticket', 'T-0007', '--kind', 'solo'),
                  ('open', 'wave/2', '--kind', 'integration'), ('claim', 'talk', 'lib/x.py')):
            fixed(t, fails, f'areas bad line {a[0]} {a[1]}', *a, tell=f'bad line in .sdlc/config: `{line}`: ')
    for n, text in ((9, 'write_areas: on\n'), (7, good.replace('write_areas: on', 'write_areas: off') + 'area: broken\n'),
                    (8, good.replace('write_areas: on', '') + 'area: broken\n')):
        cfg.write_text(text)
        rc, o = area_open(t, n)
        rc2, o2 = t.lanes('claim', 'talk', f'ci/{n}')
        rows = json.loads(t.lanes('list', '--json')[1])
        if rc or rc2 or 'areas:' in o or 'area' in o2 or any('areas' in r for r in rows) or 'areas:' in t.lanes('list')[1]:
            fails.append(f'areas off {n}: want nothing said of areas, got {rc}: {o} | {rc2}: {o2} | {rows}')
    return fails


FORWARD_MUTANTS = (  # T-1320: the lines of made_here, a case apart so that no shard waits for one long case
    ('AREAS-PATHS', "did = lane_paths(ctx, d) or made_here(", 'did = made_here(', case_areas_forward,
     'areas forward merged-no-reflog', 'without its changes a merged lane with no reflog keeps its area (T-1320)'),
    ('AREAS-KEPT', "if own and git(ctx.top, 'merge-base', '--is-ancestor', sha, ref).returncode == 0:" + '  # AREAS-KEPT', 'if own:  # AREAS-KEPT', case_areas_forward,
     'areas forward taken-back', 'without the test a commit that was taken back counts as landed (T-1320)'),
    ('AREAS-MADE-ANY', 'if own and git(', 'if git(', case_areas_forward,
     'areas forward empty-forwarded', "without the test main's commits count as the lane's (T-1320)"),
    ('AREAS-ONTO', 'own = onto[1] != sha if onto else re.match(', 'own = re.match(', case_areas_forward,
     'areas forward rebased', 'without it a rebased lane keeps its area (T-1320)'),
    ('AREAS-ONTO-SAME', 'own = onto[1] != sha if onto else', 'own = True if onto else', case_areas_forward,
     'areas forward empty-rebased', 'without it a rebase with no commit counts as work (T-1320)'),
    ('AREAS-ONTO-PULL', "r'.*\\(finish\\): refs", "r'rebase \\(finish\\): refs", case_areas_forward,
     'areas forward pulled-rebased', 'without it a lane rebased by git pull keeps its area (T-1320)'),
    ('AREAS-COMMIT', 'r\'(commit|commit \\(amend\\)|', 'r\'(commit \\(amend\\)|', case_areas_forward,
     'areas forward plain', 'without the message a plain commit does not count (T-1320)'),
    ('AREAS-AMEND', 'commit|commit \\(amend\\)|', 'commit|', case_areas_forward,
     'areas forward amended', 'without the message an amended commit does not count (T-1320)'),
    ('AREAS-PICK', '|cherry-pick|revert|am)', '|revert|am)', case_areas_forward,
     'areas forward picked', 'without the message a picked commit does not count (T-1320)'),
    ('AREAS-REVERT', '|cherry-pick|revert|am)', '|cherry-pick|am)', case_areas_forward,
     'areas forward reverted', 'without the message a revert does not count (T-1320)'),
    ('AREAS-MAIL', '|cherry-pick|revert|am)', '|cherry-pick|revert)', case_areas_forward,
     'areas forward mailed', 'without the message a commit from a patch does not count (T-1320)'),
)


AREAS_MUTANTS = (  # T-1320
    ('AREAS-MARK', "alone = globs[:1] == ['alone']" + '  # AREAS-MARK', 'alone = False  # AREAS-MARK', case_areas_config,
     'areas config', 'without it the word alone is read as a path (T-1320)'),
    ('AREAS-NAME-ALONE', "name == 'alone' or not re.fullmatch(", 'not re.fullmatch(', case_areas_config,
     "areas config 'alone api/**'", 'without it a line that lacks its name makes an area called alone (T-1320)'),
    ('AREAS-NAME', "name == 'alone' or not re.fullmatch(r'[\\w-]+', name)", "name == 'alone'", case_areas_config,
     "areas config 'api/** db/**'", 'without it the first path is taken for the name (T-1320)'),
    ('AREAS-TWICE', 'if name in [a[0] for a in areas]', 'if False', case_areas_config, "areas config 'app lib/**'", 'without it a name stands twice (T-1320)'),
    ('AREAS-NO-PATH', "'it names no path' if not globs", "'it names no path' if False", case_areas_config,
     "areas config 'contracts alone'", 'without it an area with no path is read (T-1320)'),
    ('AREAS-OUTSIDE', 'for g in globs if claim_path(g) is None', 'for g in globs if False', case_areas_config,
     "areas config 'x /etc/x'", 'without it a path outside the repository is read as none (T-1320)'),
    ('AREAS-ON', "read_areas(parts if vals.get('write_areas') == 'on' else ())" + '  # AREAS-ON', 'read_areas(parts)  # AREAS-ON', case_areas_config,
     'areas config off', 'without it the lines are read with write_areas: off (T-1320)'),
    ('AREAS-FIRST', 'own = [g for g in own if not within(ctx, g, taken)]' + '  # AREAS-FIRST', 'pass  # AREAS-FIRST', case_areas_match,
     "areas match {'api/schema/a.sql': 'own'}", 'without it a path belongs to every area that matches it (T-1320)'),
    ('AREAS-LEFT', 'left = [x for x in globs if not within(ctx, x, taken)]' + '  # AREAS-LEFT', 'left = globs  # AREAS-LEFT', case_areas_match,
     "areas match {'**': 'own'}", 'without it a folder counts in an area an earlier line covers (T-1320)'),
    ('AREAS-TAKEN-SHARED', "taken = ctx.cfg['shared_paths'] + [", 'taken = [', case_areas_match,
     "areas match {'api/log/x.md': 'own'}", 'without it a shared path counts in an area (T-1320)'),
    ('AREAS-TAKEN-APPEND', "+ [g for g, mode in claims.items() if mode != 'own']", '+ []', case_areas_match,
     "'api/schema/**': 'append'}", "without it the lane's own Shared: path counts in an area (T-1320)"),
    ('AREAS-ALONE', 'alone = [name for name, only, _ in config_areas(ctx) if only]' + '  # AREAS-ALONE', 'alone = [name for name, only, _ in config_areas(ctx)]  # AREAS-ALONE',
     case_areas_open, 'areas opened 4', 'without the mark every area takes one writer (T-1320)'),
    ('AREAS-OPEN', "res += areas_refused(ctx, lanes, claims, area['want'], holders)" + '  # AREAS-OPEN', 'pass  # AREAS-OPEN', case_areas_open,
     'areas alone, files differ, open', 'without it a second writer opens in an area marked alone (T-1320)'),
    ('AREAS-SAY', "if ids and ctx.cfg['areas']:" + '  # AREAS-SAY', 'if False:  # AREAS-SAY', case_areas_open,
     'areas opened 1', 'without it open does not name the areas (T-1320)'),
    ('AREAS-SAY-NONE', "if ids and ctx.cfg['areas']:" + '  # AREAS-SAY', 'if ids:  # AREAS-SAY', case_areas_bad,
     'areas off 9', 'without the test open speaks of areas where no area: line is (T-1320)'),
    ('LIST-AREAS-NONE', "held = read_claims(ctx) if ctx.cfg['areas'] else None" + '  # LIST-AREAS', 'held = read_claims(ctx)  # LIST-AREAS', case_areas_bad,
     'areas off 9', 'without the test list rows carry areas where no area: line is (T-1320)'),
    ('LIST-AREAS', "held = read_claims(ctx) if ctx.cfg['areas'] else None" + '  # LIST-AREAS', 'held = None  # LIST-AREAS', case_areas_open,
     'areas list', 'without it list shows no areas (T-1320)'),
    ('AREAS-CLAIM', "refused += areas_refused(ctx, [x for x in lanes if not samepath(x['path'], me)], claims, {**shared, **want}, holders)" + '  # AREAS-CLAIM', 'pass  # AREAS-CLAIM',
     case_areas_claim, 'areas claim: want exit 1', 'without it a further file brings a second writer into the area (T-1320)'),
    ('AREAS-ITSELF', "[x for x in lanes if not samepath(x['path'], me)]", 'lanes', case_areas_claim,
     'areas claim own', 'without it a lane is refused by its own claim (T-1320)'),
    ('AREAS-SHARED', "if mode == 'append'}" + '  # AREAS-SHARED', 'if False}  # AREAS-SHARED', case_areas_claim,
     'areas claim append held', 'without it a path the lane only adds to counts at its next claim (T-1320)'),
    ('AREAS-CLAIMANT', 'if open_writers([d]):' + '  # AREAS-CLAIMANT', 'if True:  # AREAS-CLAIMANT', case_areas_claim,
     'areas claim integration asks', 'without it an integration lane is refused as a writer (T-1320)'),
    ('AREAS-WRITER', 'if open_writers([d]) else []' + '  # AREAS-WRITER', 'if True else []  # AREAS-WRITER', case_areas_claim,
     'areas claim integration holds', 'without it an integration lane holds an area (T-1320)'),
    ('AREAS-SAME', 'for a in lane_areas(ctx, claims, d) if a in mine]', 'for a in lane_areas(ctx, claims, d)]', case_areas_claim,
     'areas claim integration holds', 'without it a writer in one area keeps others out of every one marked alone (T-1320)'),
    ('AREAS-COMMA', "v.strip(' \\t,')", "v.strip(' \\t')", case_areas_config, 'areas config: got', 'without it a comma at the end is a bad path (T-1320)'),
    ('AREAS-LANDED', 'return [] if got and has_landed(ctx, d) else got' + '  # AREAS-LANDED', 'return got  # AREAS-LANDED', case_areas_landed,
     'areas opened 2', 'without it a landed lane keeps its area until it is closed (T-1320)'),
    ('AREAS-INTO', 'if ref is None:' + '  # AREAS-INTO', 'if False:  # AREAS-INTO', case_areas_landed,
     'areas alone, target not made', 'without it a lane into a branch made later breaks every open (T-1320)'),
    ('AREAS-MERGED', "ref).returncode == 0" + '  # AREAS-MERGED', 'ref).returncode in (0, 1)  # AREAS-MERGED', case_areas_landed,
     'areas alone, not merged', 'without it a lane with a commit loses its area before it lands (T-1320)'),
    ('AREAS-CLEAN', "clean = out(d['path'], 'status', '--porcelain') == ''" + '  # AREAS-CLEAN', 'clean = True  # AREAS-CLEAN', case_areas_landed,
     'areas alone, new work', 'without it a lane that goes on after its merge loses its area (T-1320)'),
    ('AREAS-DID', "did = lane_paths(ctx, d) or made_here(ctx, d['branch'], ref)" + '  # AREAS-DID', 'did = True  # AREAS-DID', case_areas_landed,
     'areas alone, no commit yet', 'without it a lane just opened counts as landed (T-1320)'),
    ('AREAS-MADE', "did = lane_paths(ctx, d) or made_here(ctx, d['branch'], ref)" + '  # AREAS-DID', 'did = lane_paths(ctx, d)  # AREAS-DID', case_areas_landed,
     'areas opened 6', 'without the reflog a lane landed by fast-forward keeps its area (T-1320)'),
    ('LIST-SAY', "(f'  areas: {", '(f\'  parts: {', case_areas_open, 'areas list', 'without it the text of list shows no areas (T-1320)'),
    ('AREAS-SIZE', "if size in ('L3', 'L4', 'L5'):" + '  # AREAS-SIZE', 'if False:  # AREAS-SIZE', case_areas_cross,
     'areas cross L3', 'without it no large ticket is told to split (T-1320)'),
    ('AREAS-CROSS', 'if len(names) > 1:' + '  # AREAS-CROSS', 'if False:  # AREAS-CROSS', case_areas_cross,
     'areas cross L1', 'without it nothing says that a ticket crosses areas (T-1320)'),
    ('AREAS-IDS', "if ids and ctx.cfg['areas']:" + '  # AREAS-SAY', "if ctx.cfg['areas']:  # AREAS-SAY", case_areas_cross,
     'areas cross live', 'without it a lane with no ticket is said to write in none (T-1320)'),
    ('AREAS-FAULT', "if ctx.cfg['area_faults']:" + '  # AREAS-FAULT', 'if False:  # AREAS-FAULT', case_areas_bad,
     'areas bad line open n7', 'without it a bad line is dropped with no word (T-1320)'),
    ('AREAS-BAD', 'config_areas(ctx)' + '  # AREAS-BAD', 'pass  # AREAS-BAD', case_areas_bad,
     'areas bad line open wave/2', 'without it an integration lane opens on a bad line (T-1320)'),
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
    ('AREA-READ', "if d is None:" + '  # AREA-READ', 'if d is None: continue\n        if False:  # AREA-READ', case_area_claim,
     'area unreadable', 'without it a broken claims.json reads as no claim (T-1286)'),
    ('AREA-FIRST', 'refused = area_refused(ctx, lanes, held_claims(ctx, lanes), area, ask=True)' + '  # AREA-FIRST', 'refused = []  # AREA-FIRST', case_area_store,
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
    ('AREA-SWEEP', 'why = path_claims(ctx, d)' + '  # PATH-CLAIM', "why = None if ctx.cfg['write_areas'] and d['tickets'] else path_claims(ctx, d)",
     case_area_sweep, 'area sweep', 'the former ticket exception takes a lane that still reserves files (T-1532)'),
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
    @cases(11)
    def claim_roots():
        need('claim roots', case_claim_roots(script, base),
             'both root settings preserve claims across a change and drop them on release and close (T-1614)')
        need('claim root race', case_claim_root_race(script, base),
             'two processes preserve distinct claims, refuse collisions and recheck automatic open across roots (T-1614)')

    @cases(11)
    def claim_registration():
        need('claim registration', case_claim_registration(script, base),
             'the calling tree of a bare clone and a registered legacy lane retain ownership (T-1614)')

    @cases(2)
    def host_claim_root():
        need('host claim root', case_host_claim_root(script, base),
             'a registered host keeps its earlier claim without authority to acquire a new one (T-1614)')

    @cases(9)
    def claim_root_mutants():
        each_mutant((
            ('CLAIM-ROOTS', 'for w in ctx.wts:  # CLAIM-ROOTS', 'for w in ():', case_claim_roots,
             'claim root lanes_root', 'without registered worktrees a new root hides an open claim (T-1614)'),
            ('CLAIM-REGISTERED', "alive = {os.path.realpath(d['path']) for d in lanes}  # CLAIM-REGISTERED",
             "alive = {os.path.realpath(d['path']) for d in lanes if d['owner']}", case_host_claim_root,
             'host claim lost', 'filtering on the visible owner drops a registered host claim (T-1614)'),
            ('CLAIM-RECHECK', 'if current != claims:  # CLAIM-RECHECK', 'if False:', case_claim_root_race,
             'claim late open', 'without the final check a concurrent open can take an owned file (T-1614)'),
        ))

    @cases(19)
    def claims():
        need('claims', case_claims(script, base),
             'a second own claim is refused naming the owner, two append claims hold, --overlap and status show claims, '
             'close releases them (T-0874)')
        need('claims check', case_claims_check(script, base),
             'claims check refuses an owned path, warns on an append one and passes its own; ready, finish and finish '
             '--no-ticket stop with nothing pinned, committed or merged; released, ready pins and finish lands (T-0875)')

    @cases(45)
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
        need('area sweep', case_area_sweep(script, base), 'a finished ticket and a live lane keep their claimed paths (T-1532)')
        need('area off', case_area_off(script, base), 'without the setting, or from fanout.py, nothing is claimed or refused (T-1286)')

    @cases(71)
    def area_mutants():
        each_mutant(AREA_MUTANTS)

    @cases(35)
    def areas():
        need('areas config', case_areas_config(script, base), 'an area: line has a name, alone when marked and paths; each bad line is named (T-1320)')
        need('areas match', case_areas_match(script, base), 'a path belongs to the first line that matches it, a shared one to none (T-1320)')
        need('areas open', case_areas_open(script, base),
             'open and probe refuse a second writer in an area marked alone, by name; open and list show the areas (T-1320)')
        need('areas claim', case_areas_claim(script, base), 'a further file in an area marked alone is refused; append claims and integration lanes do not count (T-1320)')
        need('areas landed', case_areas_landed(script, base), 'a lane holds its area until main has its work or it is closed (T-1320)')
        need('areas forward', case_areas_forward(script, base),
             'after a fast-forward the reflog tells a lane with commits of its own from one that only took main in; without one it holds on (T-1320)')
        need('areas cross', case_areas_cross(script, base), 'a ticket that crosses areas opens with one line, with a split from L3 up (T-1320)')
        need('areas bad', case_areas_bad(script, base), 'a bad line opens nothing; without the setting or a line nothing is said of areas (T-1320)')

    @cases(4)
    def list_bad_area():
        need('list bad area', case_list_bad_area(script, base), 'list reports bad area lines on stderr and keeps the rows (T-1539)')

    @cases(7)
    def list_bad_area_mutants():
        each_mutant((
            ('LIST-FAULT', 'config_areas(ctx)  # LIST-FAULT', 'pass', case_list_bad_area,
             'list bad area empty', 'without the reader list hides bad settings (T-1539)'),
            ('LIST-STDERR', 'file=sys.stderr)  # LIST-STDERR', 'file=sys.stdout)', case_list_bad_area,
             "list bad area empty ('--json',)", 'on stdout the warning breaks JSON (T-1539)'),
        ))

    @cases(123)
    def areas_mutants():
        each_mutant(AREAS_MUTANTS)

    @cases(66)
    def forward_mutants():
        each_mutant(FORWARD_MUTANTS)
