#!/usr/bin/env python3
"""loosened.py: the signs that a lane loosens a check, as far as a script can see them (T-1297). A person approves such a change
(docs/planning/sdlc/write-areas.md#protected-files); lanes.py finish calls signs() with `write_areas: on`.

  loosened.py signs <base> <commit or tree>   one line per sign between the two; exit 1 when there is one
  loosened.py replay [<n>]                    the last n (default 120) `Merge lane/...` merges HEAD holds, each from its merge base to its
                                              lane: one line per merge with a sign, then how many merges each sign stops
  loosened.py selftest

The list is closed. Each sign compares a file with what it was before, a renamed file under its old name; a file new in the lane has none.
  a fewer cases   a test file, or a script with its own cases, has fewer of them; a deleted file has none left
  b more skipped  it has more skipped cases and no more running ones
  c job gone      a `job` line of check.sh is gone: no line has its name, and none runs its command
  d job moved     a `job` line went from fast to full
  e config        in .sdlc/config: write_areas: or land_gate: changed or gone, max_writers: raised (default 4), a shared_paths: entry added

What a case is (cases()): in Python a function named test* or case*, a row of a table named *CASES or *MUTANTS, and in a script with a
selftest also each labelled call of LABELS; in JavaScript and TypeScript a test( or it( call; in Go a func Test; in shell a bats @test or
a line that starts with one of LABELS. Any other language has no cases here. A raised limit, a widened list, a refusal turned into a
warning, a weaker case under the same name: only the verifier sees those, and reports them under `## Loosened checks`.
"""
import ast, os, re, subprocess, sys, tempfile, types
from pathlib import Path

LABELS = r'(?:\w+_)?(?:expect|check|case|ok|need|mutant|refused|control|want\w*)'
TEST_NAME = re.compile(r'(?:^|/)(?:tests?|__tests__)/|(?:^|[/_.-])(?:self)?(?:test|spec)s?[_.-]')
SELFTEST = re.compile(r'self[-_]?test')
SKIPS = {'skip', 'skipif', 'skipIf', 'skipUnless', 'skipTest', 'SkipTest', 'xfail', 'expectedFailure'}
JS = re.compile(r'(?m)^\s*(?:await\s+)?(?:(?:test|it|xtest|xit)(?:\.\w+)*\(|%s\(\s*[\'"`])' % LABELS)
JS_SKIP = re.compile(r'(?m)^\s*(?:await\s+)?(?:(?:test|it|describe|suite)\.(?:\w+\.)*(?:skip|todo|fixme)|xit|xtest|xdescribe)\b|\bt\.skip\(|[{,]\s*skip:\s*(?!false)')
GO, GO_SKIP = re.compile(r'(?m)^func (?:Test|Fuzz)\w*\('), re.compile(r'\bt\.Skip(?:f|Now)?\(')
SH = re.compile(r'(?m)^\s*(?:@test|%s|is|run)\s+[^\s)]' % LABELS)
SH_SKIP = re.compile(r'(?m)^\s*skip(?:\s|$)')
OTHERS = {'.go': (GO, GO_SKIP), '.sh': (SH, SH_SKIP), '.bats': (SH, SH_SKIP),
          **{x: (JS, JS_SKIP) for x in ('.js', '.cjs', '.mjs', '.jsx', '.ts', '.cts', '.mts', '.tsx')}}
JOB = re.compile(r'(?m)^(?:[^#\n]*?[ \t;&|])?job[ \t]+(fast|full)[ \t]+(\S+)[ \t]+([^\n]*?)(?:;[ \t]*fi)?[ \t]*$')
CONFIG = '.sdlc/config'
APPROVED = 'loosened check approved: '  # a line of the skips.md in the ticket's records dir, which tickets.py close copies into the ## Outcome


def dotted(n):
    """`a.b.c` of an attribute chain or a name, else ''."""
    if isinstance(n, ast.Attribute):
        return f'{dotted(n.value)}.{n.attr}'
    return n.id if isinstance(n, ast.Name) else ''


def py_cases(path, text):
    try:
        nodes = list(ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError):  # a file that no longer parses runs no case
        return 0, 0
    if not TEST_NAME.search(path) and not any(isinstance(n, ast.FunctionDef) and SELFTEST.search(n.name) for n in nodes):
        return 0, 0
    total = skipped = 0
    for n in nodes:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            total += bool(re.match(r'(?:test|case)(?![a-z])', n.name))
            skipped += sum(isinstance(d, ast.Name) and d.id in SKIPS for d in (getattr(x, 'func', x) for x in n.decorator_list))
        elif isinstance(n, ast.Assign) and isinstance(n.value, (ast.Tuple, ast.List)):
            total += len(n.value.elts) * any(re.search(r'(?i)(?:cases|mutants)$', dotted(t)) for t in n.targets)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and re.fullmatch(LABELS, n.func.id):
            total += any(isinstance(a, (ast.JoinedStr, ast.Constant, ast.BinOp)) for a in n.args[:2])
        elif isinstance(n, ast.Attribute) and n.attr in SKIPS:
            skipped += n.attr in ('skipTest', 'SkipTest') or bool(re.match(r'(?:pytest|unittest|mark)\.', dotted(n)))
    return total, skipped


def cases(path, text):
    """(cases, skipped cases) a file holds; (0, 0) for one that is no test, or in a language this script does not read."""
    ext = os.path.splitext(path)[1]
    if ext == '.py':
        return py_cases(path, text)
    if ext not in OTHERS or not TEST_NAME.search(path) and not SELFTEST.search(text):
        return 0, 0
    return tuple(len(x.findall(text)) for x in OTHERS[ext])


def jobs(text):
    """{name: (tier, command)} of the job lines of a check.sh."""
    return {name: (tier, cmd) for tier, name, cmd in JOB.findall(text)}


def config(text):
    """({key: value}, max_writers, shared paths) of the .sdlc/config text, read as lanes.config reads it: the last line of a key wins,
    a max_writers: that is no positive number is 4, and every shared_paths: line counts."""
    vals, shared = {}, []
    for k, v in re.findall(r'(?m)^[ \t]*(write_areas|land_gate|max_writers|shared_paths)[ \t]*:[ \t]*(.*?)[ \t]*$', text):
        if k == 'shared_paths':
            shared += [x for x in re.split(r'[\s,]+', v) if x]
        else:
            vals[k] = v
    top = vals.get('max_writers', '')
    return vals, int(top) if re.fullmatch(r'0*[1-9]\d*', top) else 4, shared


def compare(path, old, new, now):
    """[(sign, line)] of one file: old its text before, new its text now ('' for a deleted one), now its present path."""
    out = []
    (all0, skip0), (all1, skip1) = cases(path, old), cases(now, new)
    if all1 < all0:
        out.append(('a', f'{now}: fewer test cases ({all0}, now {all1})'))
    if skip1 > skip0 and all1 - skip1 <= all0 - skip0:
        out.append(('b', f'{now}: more skipped test cases ({skip0}, now {skip1})'))
    if os.path.basename(path) == 'check.sh':
        has = jobs(new)
        tiers = {cmd: tier for tier, cmd in has.values()}
        for name, (tier, cmd) in jobs(old).items():
            t = has[name][0] if name in has else tiers.get(cmd)
            if t is None:
                out.append(('c', f'{now}: the job {name} is gone'))
            elif (tier, t) == ('fast', 'full'):
                out.append(('d', f'{now}: the job {name} moved from fast to full'))
    if path == CONFIG:
        (v0, top0, shared0), (v1, top1, shared1) = config(old), config(new if now == path else '')
        out += [('e', f'{path}: {k}: {v0[k]} ' + (f'is now {v1[k]}' if k in v1 else 'is gone'))
                for k in ('write_areas', 'land_gate') if k in v0 and v1.get(k) != v0[k]]
        if top1 > top0:
            out.append(('e', f'{path}: max_writers: raised from {top0} to {top1}'))
        out += [('e', f'{path}: shared_paths: {x} added') for x in dict.fromkeys(shared1) if x not in shared0]
    return out


def git(top, *args):
    r = subprocess.run(['git', '-C', str(top), *args], capture_output=True)
    if r.returncode:
        raise ValueError(f'git {args[0]}: {r.stderr.decode("utf-8", "replace").strip()}')
    return r.stdout.decode('utf-8', 'replace')


def signs(top, base, now):
    """[(sign, line)] between two commits or trees of the repository at top. Raises ValueError when git cannot say."""
    rows, out = iter(git(top, 'diff-tree', '-r', '-z', '-M', '--name-status', f'{base}^{{tree}}', f'{now}^{{tree}}').split('\0')), []
    for kind in rows:
        if not kind:
            break
        old = next(rows)
        new = next(rows) if kind[0] == 'R' else old
        read = os.path.splitext(old)[1] in ('.py', *OTHERS) or old == CONFIG
        if kind[0] != 'A' and read:
            out += compare(old, git(top, 'show', f'{base}:{old}'), '' if kind[0] == 'D' else git(top, 'show', f'{now}:{new}'), new)
    return out


def keep(skips, approved, lines):
    """Write the approval ("<who: why>") and the lines it covers into the skips.md, in place of those of an earlier finish; with no
    lines only take those out."""
    old = skips.read_text(encoding='utf-8') if skips.is_file() else ''
    new = ''.join(x + '\n' for x in old.splitlines() if not x.startswith(APPROVED)) + ''.join(f'{APPROVED}{approved}: {x}\n' for x in lines)
    if new != old:
        skips.parent.mkdir(parents=True, exist_ok=True)
        skips.write_text(new, encoding='utf-8')


def kept(skips):
    """The approval lines of a skips.md, for the ticket's ## Outcome."""
    return [x for x in skips.read_text(encoding='utf-8').splitlines() if x.startswith(APPROVED)] if skips.is_file() else []


def replay(top, n):
    """The lines of `replay`: what each sign stops over the last n lane merges HEAD holds."""
    hits, out = {}, []
    rows = git(top, 'log', '--merges', f'-{n}', '--grep=^Merge lane/', '--format=%H %P %s').splitlines()
    for row in rows:
        sha, into, lane, subject = row.split(' ', 3)
        for sign, line in signs(top, git(top, 'merge-base', into, lane).strip(), lane):
            hits.setdefault(sign, set()).add(sha)
            out.append(f'{sha[:9]} {subject}: {sign} {line}')
    return out + [f'replay: {len(rows)} merges; ' + ', '.join(f'{s} stops {len(hits.get(s, ()))}' for s in 'abcde')
                  + f'; {len(set().union(*hits.values()))} stopped in total']


# ---- selftest ----

PY2 = 'def test_a():\n    pass\n\n\ndef test_b():\n    pass\n'
OWN = 'MUTANTS = (1, 2)\n\n\ndef case_x():\n    pass\n\n\ndef selftest():\n    expect("one", 1)\n    check(f"two", 2)\n'
JS2 = "test('a', () => {})\n  it('b', () => {})\n"
SH2 = '# selftest\ncheck one\nwant_rc 2\n'
SHJ = 'job() { # job <fast|full>\n}\njob full big python3 big.py\njob fast small python3 small.py\nif [ -f x ]; then job fast repo python3 repo.py; fi\n'
CFG = 'write_areas: on\nland_gate: make test\nmax_writers: 2\nshared_paths: a/** b/**\n'
CASES = (  # name, path, text before, text now, the signs
    ('a python', 'x/test_x.py', PY2, PY2[:28], 'a'),
    ('a same count', 'x/test_x.py', PY2, PY2.replace('test_b', 'test_c').replace('pass', 'assert 1'), ''),
    ('a more', 'x/test_x.py', PY2, PY2 + PY2.replace('test_', 'test_n'), ''),
    ('a helper gone', 'x/test_x.py', PY2 + 'def tested():\n    pass\n', PY2, ''),
    ('a no longer parses', 'x/test_x.py', PY2, PY2 + '(', 'a'),
    ('a table row', 'tool.py', OWN, OWN.replace('(1, 2)', '(1,)'), 'a'),
    ('a case function', 'tool.py', OWN, OWN.replace('case_x', 'helper'), 'a'),
    ('a labelled call', 'tool.py', OWN, OWN.replace('    check(f"two", 2)\n', ''), 'a'),
    ('a no test', 'app.py', PY2 + 'check("x", 1)\n', '', ''),
    ('a js', 'web/a.test.mjs', JS2, JS2[:22], 'a'),
    ('a js label', 'web/check.mjs', '// selftest\ncheck("x", 1)\n', '// selftest\n', 'a'),
    ('a js no test', 'web/a.mjs', JS2, '', ''),
    ('a go', 'p/a_test.go', 'func TestA(t *testing.T) {\n}\n', '', 'a'),
    ('a shell', 'run.sh', SH2, SH2.replace('want_rc 2\n', ''), 'a'),
    ('a bats', 'test/a.bats', '@test "a" {\n}\n', '\n', 'a'),
    ('b decorator', 'test_x.py', PY2, '@pytest.mark.skip\n' + PY2, 'b'),
    ('b imported decorator', 'test_x.py', PY2, '@skipIf(1, "x")\n' + PY2, 'b'),
    ('b in the body', 'test_x.py', PY2, PY2.replace('pass', 'self.skipTest("x")', 1), 'b'),
    ('b skipped beside a new one', 'test_x.py', PY2, '@unittest.skip("x")\n' + PY2 + 'def test_c():\n    pass\n', 'b'),
    ('b skipped beside two new ones', 'test_x.py', PY2, '@unittest.skip("x")\n' + PY2 + PY2.replace('test_', 'test_n'), ''),
    ('b no skip', 'test_x.py', PY2, PY2.replace('pass', 'a.skip()'), ''),
    ('b fewer skipped', 'test_x.py', '@pytest.mark.skip\n' + PY2, PY2, ''),
    ('b js', 'a.test.ts', JS2, JS2.replace('test(', 'test.skip('), 'b'),
    ('b js in the body', 'a.test.ts', JS2, JS2.replace('{}', '{ t.skip() }', 1), 'b'),
    ('b js option', 'a.test.ts', JS2, JS2.replace("'a', ", "'a', { skip: true }, "), 'b'),
    ('b go', 'a_test.go', 'func TestA(t *testing.T) {\n}\n', 'func TestA(t *testing.T) {\n\tt.Skip()\n}\n', 'b'),
    ('b bats', 'a.test.bats', '@test "a" {\n}\n', '@test "a" {\n  skip\n}\n', 'b'),
    ('c job', 'p/check.sh', SHJ, SHJ.replace('job full big python3 big.py\n', ''), 'c'),
    ('c job after then', 'p/check.sh', SHJ, SHJ.replace('job fast repo python3 repo.py', 'true'), 'c'),
    ('c commented out', 'p/check.sh', SHJ, SHJ.replace('job fast small', '# job fast small'), 'c'),
    ('c another file', 'p/build.sh', SHJ, '', ''),
    ('c new name', 'p/check.sh', SHJ, SHJ.replace(' small python3', ' little python3'), ''),
    ('c added', 'p/check.sh', SHJ, SHJ + 'job full more python3 more.py\n', ''),
    ('d tier', 'p/check.sh', SHJ, SHJ.replace('fast small', 'full small'), 'd'),
    ('d other way', 'p/check.sh', SHJ, SHJ.replace('full big', 'fast big'), ''),
    ('e setting off', CONFIG, CFG, CFG.replace('write_areas: on', 'write_areas: off'), 'e'),
    ('e setting gone', CONFIG, CFG, CFG.replace('write_areas', '# write_areas'), 'e'),
    ('e gate', CONFIG, CFG, CFG.replace('make test', 'none'), 'e'),
    ('e gate gone', CONFIG, CFG, CFG.replace('land_gate: make test\n', ''), 'e'),
    ('e gate added', CONFIG, 'max_writers: 2\n', 'max_writers: 2\nland_gate: make\nwrite_areas: on\n', ''),
    ('e writers', CONFIG, CFG, CFG.replace('writers: 2', 'writers: 3'), 'e'),
    ('e writers gone', CONFIG, CFG, CFG.replace('max_writers: 2\n', ''), 'e'),
    ('e writers from none', CONFIG, 'land_gate: x\n', 'land_gate: x\nmax_writers: 5\n', 'e'),
    ('e writers lowered', CONFIG, 'land_gate: x\n', 'land_gate: x\nmax_writers: 3\n', ''),
    ('e shared', CONFIG, CFG, CFG + 'shared_paths: c/**\n', 'e'),
    ('e shared gone', CONFIG, CFG, CFG.replace(' b/**', ''), ''),
    ('e another key', CONFIG, CFG, CFG + 'lane_ports: 1-2\n', ''),
    ('e another file', 'sub/.sdlc/config', CFG, '', ''),
)
MUTANTS = (  # the rule removed, its text, the text without it, a case that then fails
    ('fewer cases', 'if all1 < all0:', 'if False:', 'a python'),
    ('a helper is no case', '(?![a-z])', '', 'a helper gone'),
    ('a file that does not parse', "return 0, 0\n    if not TEST_NAME.search(path) and not any(", "return 9, 0\n    if not TEST_NAME.search(path) and not any(", 'a no longer parses'),
    ('a table row', "total += len(n.value.elts) *", "total += 0 *", 'a table row'),
    ('a case function', "(?:test|case)(?!", "(?:test)(?!", 'a case function'),
    ('a labelled call', "total += any(isinstance(a, (ast.J", "total += 0 and any(isinstance(a, (ast.J", 'a labelled call'),
    ('only a python test', "        return 0, 0\n    total", "        pass\n    total", 'a no test'),
    ('only a test', "or not TEST_NAME.search(path) and not SELFTEST.search(text)", "", 'a js no test'),
    ('a script with a selftest', " and not SELFTEST.search(text)", "", 'a shell'),
    ('a js label', "|%s\\(\\s*[\\'\"`])' % LABELS", "|%s\\(\\s*@@)' % LABELS", 'a js label'),
    ('go', "{'.go': (GO, GO_SKIP), ", "{", 'a go'),
    ('bats', "(?:@test|", "(?:", 'a bats'),
    ('more skipped', 'if skip1 > skip0 and', 'if False and', 'b decorator'),
    ('no more running ones', ' and all1 - skip1 <= all0 - skip0', '', 'b skipped beside two new ones'),
    ('an imported skip', 'isinstance(d, ast.Name) and d.id in SKIPS', 'False', 'b imported decorator'),
    ('a skip in the body', "n.attr in ('skipTest', 'SkipTest') or ", '', 'b in the body'),
    ('only a test skip', "bool(re.match(r'(?:pytest|unittest|mark)\\.', dotted(n)))", 'True', 'b no skip'),
    ('js skip in the body', "|\\bt\\.skip\\(", '', 'b js in the body'),
    ('js skip option', "|[{,]\\s*skip:\\s*(?!false)", '', 'b js option'),
    ('go skip', "\\bt\\.Skip(?:f|Now)?\\(", '@@', 'b go'),
    ('bats skip', "^\\s*skip(?:\\s|$)", '@@', 'b bats'),
    ('only check.sh', "if os.path.basename(path) == 'check.sh':", "if path.endswith('.sh'):", 'c another file'),
    ('a job after then', '(?:[^#\\n]*?[ \\t;&|])?job', 'job', 'c job after then'),
    ('a comment is no job', '[^#\\n]*?[ ', '[^\\n]*?[ ', 'c commented out'),
    ('a job gone', 'if t is None:', 'if False:', 'c job'),
    ('a job with a new name', 'else tiers.get(cmd)', 'else None', 'c new name'),
    ('a job moved', "elif (tier, t) == ('fast', 'full'):", 'elif False:', 'd tier'),
    ('a job made fast', "elif (tier, t) == ('fast', 'full'):", 'elif tier != t:', 'd other way'),
    ('only the config', 'if path == CONFIG:', 'if path.endswith(CONFIG):', 'e another file'),
    ('the setting', "for k in ('write_areas', 'land_gate')", "for k in ('land_gate',)", 'e setting off'),
    ('the gate', "for k in ('write_areas', 'land_gate')", "for k in ('write_areas',)", 'e gate gone'),
    ('a line added', 'if k in v0 and v1.get(k) != v0[k]]', 'if v1.get(k) != v0.get(k)]', 'e gate added'),
    ('writers', 'if top1 > top0:', 'if False:', 'e writers'),
    ('writers lowered', 'if top1 > top0:', 'if top1 != top0:', 'e writers lowered'),
    ('writers default', 'else 4, shared', 'else 0, shared', 'e writers gone'),
    ('shared paths', 'for x in dict.fromkeys(shared1) if x not in shared0]', 'for x in ()]', 'e shared'),
    ('a deleted file', "if kind[0] == 'D' else", "if False else", 'git'),
    ('a renamed file', "'-M', ", "'--no-renames', ", 'git'),
    ('a new file', "if kind[0] != 'A' and read:", 'if read:', 'git'),
    ('a moved config', "config(new if now == path else '')", 'config(new)', 'git'),
    ('an earlier approval goes', 'if not x.startswith(APPROVED)', '', 'keep'),
    ('the replay counts a merge once', '.add(sha)', '.add(line)', 'replay'),
)


def git_case(m, tmp):
    """Deleted, renamed and new files, and the replay, in a repository of its own."""
    top = Path(tmp)
    for k in [k for k in os.environ if k.startswith('GIT_')]:
        del os.environ[k]

    def commit(files, msg='x'):
        for f, text in files.items():
            (top / f).parent.mkdir(parents=True, exist_ok=True)
            (top / f).unlink() if text is None else (top / f).write_text(text)
        run('add', '-A')
        run('commit', '-q', '--allow-empty', '-m', msg)
        return git(top, 'rev-parse', 'HEAD').strip()

    def run(*a):
        git(top, '-c', 'user.name=t', '-c', 'user.email=t@t', *a)
    run('init', '-q', '-b', 'main')
    base = commit({'test_gone.py': PY2, 'test_old.py': PY2 + '# a long enough line to stay alike\n' * 5, 'keep.txt': 'x\n', CONFIG: CFG})
    run('checkout', '-q', '-b', 'lane')
    now = commit({'test_old.py': None, 'test_moved.py': PY2 + '# a long enough line to stay alike\n' * 5, 'keep.txt': 'y\n',
                  'test_new.py': '@pytest.mark.skip\ndef test_n():\n    pass\n', 'p/check.sh': SHJ, 'img.bin': '\0'})
    got = {'git clean': m.signs(top, base, now)}
    now = commit({'test_gone.py': None, CONFIG: None, 'config.old': CFG})
    got['git'] = m.signs(top, base, now)
    run('checkout', '-q', 'main')
    run('merge', '-q', '--no-ff', '-m', 'Merge lane/T-1-x: T-1', 'lane')
    got['replay'] = m.replay(top, 5)[-1]
    return got


def values():
    """One more case per name and file ending the script takes, in the form of CASES."""
    for x in sorted(SKIPS):
        yield f'b python {x}', 'test_x.py', PY2, PY2.replace('pass', f'unittest.{x}("x")', 1), 'b'
    for x in ('expect', 'check', 'case', 'ok', 'need', 'mutant', 'refused', 'control', 'want', 'want_rc', 'warn_mutant'):
        yield f'a python {x}', 'tool.py', OWN + f'    {x}("three", 3)\n', OWN, 'a'
        yield f'a shell {x}', 'x-selftest.sh', f'{x} one\n', '\n', 'a'
    for x in ('is', 'run'):
        yield f'a shell {x}', 'x-selftest.sh', f'{x} one\n', '\n', 'a'
    for x in ('js', 'cjs', 'mjs', 'jsx', 'ts', 'cts', 'mts', 'tsx'):
        yield f'a .{x}', f'__tests__/a.{x}', JS2, '', 'a'
    for x in ('test.skip', 'it.skip', 'test.todo', 'it.fixme', 'xit', 'xtest', 'test.concurrent.skip'):
        yield f'b js {x}', 'a.spec.js', JS2, JS2.replace('test(', x + '('), 'b'
    for x in ('describe.skip', 'suite.skip', 'xdescribe'):
        yield f'b js {x}', 'a.spec.js', JS2, x + "('all', () => {\n" + JS2 + '})\n', 'b'


def problems(m, tmp, only=None):
    """{case: why} of the cases that fail with module m; only: the one case a mutant is for."""
    bad = {}
    for name, path, old, new, want in (*CASES, *values()):
        if only in (None, name):
            try:
                got = ''.join(sorted({s for s, _ in m.compare(path, old, new, path)}))
            except KeyError as e:
                got = f'KeyError {e}'
            if got != want:
                bad[name] = f'want {want or "no sign"}, got {got or "none"}'
    if only not in (None, 'git', 'replay', 'keep'):
        return bad
    try:
        got = git_case(m, tmp)
    except ValueError as e:
        return {'git': str(e)}
    if got['git clean'] or [x.split(' ')[0] + s for s, x in got['git']] != [CONFIG + ':e'] * 3 + ['test_gone.py:a']:
        bad['git'] = f'want no sign for the new and renamed files, then three for the config and one for the deleted test, got {got}'
    if got['replay'] != 'replay: 1 merges; a stops 1, b stops 0, c stops 0, d stops 0, e stops 1; 1 stopped in total':
        bad['replay'] = got['replay']
    f = Path(tmp) / 'r' / 'skips.md'
    m.keep(f, 'me: why', [])
    none = f.exists() or m.kept(f)
    f.parent.mkdir(exist_ok=True)
    f.write_text('## Lane\n' + APPROVED + 'old: x: y\n')
    m.keep(f, 'me: why', ['a.py: b'])
    if none or f.read_text() != f'## Lane\n{APPROVED}me: why: a.py: b\n' or m.kept(f) != [APPROVED + 'me: why: a.py: b']:
        bad['keep'] = f'with no line {none}, got {f.read_text()!r}'
    return bad


def selftest():
    code, rest = Path(__file__).read_text(encoding='utf-8').split('# ---- selftest ----\n', 1)
    failed = []
    with tempfile.TemporaryDirectory(prefix='loosened-selftest-') as tmp:
        def run(m, n, only=None):
            d = Path(tmp) / str(n)
            d.mkdir()
            try:
                return problems(m, d, only)
            except Exception as e:  # noqa: BLE001 - a mutant may fail in any way
                return {'crash': f'{type(e).__name__}: {e}'}
        got = run(sys.modules[__name__], 'real')
        failed += [f'{k}: {v}' for k, v in got.items()]
        for i, (rule, old, new, name) in enumerate(MUTANTS):
            m = types.ModuleType('loosened_mutant')
            m.__file__ = __file__
            if code.count(old) != 1:
                failed.append(f'rule {rule}: its text stands in {code.count(old)} places')
                continue
            exec(compile(code.replace(old, new) + '# ---- selftest ----\n' + rest, 'mutant', 'exec'), m.__dict__)
            why = run(m, i, name).get(name)
            print(f'red: without "{rule}": {name}: {why}' if why else f'FAIL: without "{rule}" the case {name} still passes')
            failed += [] if why else [rule]
    for x in failed:
        print(f'FAIL: {x}')
    print('loosened.py selftest: ' + (f'{len(failed)} failed' if failed else f'ok ({len(CASES) + len(list(values())) + 3} cases, {len(MUTANTS)} rules)'))
    return 1 if failed else 0


def main(argv):
    if argv == ['selftest']:
        return selftest()
    try:
        if argv[:1] == ['signs'] and len(argv) == 3:
            got = signs('.', *argv[1:])
            print('\n'.join(f'{s} {x}' for s, x in got) or 'no sign')
            return 1 if got else 0
        if argv[:1] == ['replay'] and (len(argv) == 1 or len(argv) == 2 and argv[1].isdigit()):
            print('\n'.join(replay('.', argv[1] if argv[1:] else 120)))
            return 0
    except ValueError as e:
        print(f'loosened.py: {e}', file=sys.stderr)
        return 2
    print('usage: loosened.py signs <base> <commit or tree> | replay [<n>] | selftest', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
