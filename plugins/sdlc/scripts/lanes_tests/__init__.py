"""The selftest of lanes.py, one file per area (T-1304); fixtures.py holds what several areas use.

`lanes.py selftest` calls run_tests(). Each area registers its cases in its own register_selftest. A new case goes there, with a table of
planted faults in the same file: a text swap on a marked line, which stands once in lanes.py and the lane_*.py modules together. The three mutants_<n> cases run the rows of MUTANTS, MUTANTS_2 and MUTANTS_3 of every area. A case function
stands in the file of its area; a registered case that checks several areas imports the others. Each case_* function has to be called from a
registered case, or `lanes.py selftest`, with --list too, fails (T-1315). The tests import the module `lanes`, a second
copy beside the running __main__, so run_tests() is here too: it catches the LaneError they raise.
"""
import ast, contextlib, importlib, io, os, sys, tempfile, time, types
import lanes, shards
from lanes import err, git, HERE, LaneError, Path

# every file here but fixtures.py is an area, so no list names them and none can be left out
AREAS = [importlib.import_module(f'lanes_tests.{p.stem}') for p in sorted(Path(__file__).parent.glob('[a-z]*.py')) if p.stem != 'fixtures']


def run_tests(spec=None, listing=False):
    script = HERE / 'lanes.py'
    src = {p.name: p.read_text() for p in (script, *sorted(HERE.glob('lane_*.py')))}
    # T-1732: weights estimate seconds from each isolated case's Python and other program starts,
    # calibrated against two runs of all ten shards. Machine load varied during the individual runs.
    cases = shards.Cases('lanes', spec)  # T-0860: check.sh runs them as `selftest --shard i/n` pool jobs
    if listing:
        run_selftest(script, src, None, cases)
        return cases.list()
    saved = dict(os.environ)
    with tempfile.TemporaryDirectory() as t:
        base = Path(os.path.realpath(t))
        (base / 'bin').mkdir()
        gh = base / 'bin' / 'gh'
        # a cloud-thread gh (T-0998): only `gh api` REST answers; `gh pr`, `gh issue` and `gh api graphql` get 403
        gh.write_text('#!/bin/sh\nif [ "$1" != api ] || [ "$2" = graphql ]; then echo "HTTP 403: GraphQL" >&2; exit 1; fi\n'
                      'for a; do q=$a; done; s=${q#*state=}; b=$(printf %s "${q##*:}" | tr / _)\n'  # a folder answers per branch and state (T-1254)
                      'if [ -f "$LANES_STUB_GH/$b.${s%%&*}" ]; then cat "$LANES_STUB_GH/$b.${s%%&*}"; exit; fi\n'
                      'if [ -n "$LANES_STUB_GH" ] && [ -f "$LANES_STUB_GH" ]; then cat "$LANES_STUB_GH"; else echo "[]"; fi\n')
        gh.chmod(0o755)
        # Short-lived repositories never need background maintenance after commits and merges.
        (base / 'gitconfig').write_text('[maintenance]\n\tauto = false\n')
        for k in list(os.environ):
            if k.startswith('GIT_') or k in ('SDLC_RUN_ID', 'LANES_STUB_GH'):
                del os.environ[k]
        ts = f'@{int(time.time() - 3 * 86400)} +0000'
        os.environ.update(GIT_CONFIG_GLOBAL=str(base / 'gitconfig'), GIT_CONFIG_NOSYSTEM='1', XDG_CONFIG_HOME=str(base / 'xdg'), GIT_AUTHOR_NAME='lanes selftest',
                          GIT_AUTHOR_EMAIL='lanes@selftest', GIT_COMMITTER_NAME='lanes selftest', GIT_COMMITTER_EMAIL='lanes@selftest',
                          GIT_AUTHOR_DATE=ts, GIT_COMMITTER_DATE=ts, SDLC_GATE_DIR=str(base / 'gate-state'), PATH=f'{base / "bin"}{os.pathsep}{os.environ.get("PATH", "")}',
                          PYTHONPATH=os.pathsep.join(x for x in (str(HERE), os.environ.get('PYTHONPATH')) if x))
        old_cwd = os.getcwd()
        try:
            sentinel = base / 'sentinel'
            sentinel.mkdir()
            for c in (['init', '-q', '-b', 'main'], ['commit', '-q', '--allow-empty', '-m', 'sentinel']):
                r = git(sentinel, *c)
                if r.returncode:
                    print(f'FAIL: isolation: cannot make the sentinel repo: {err(r)}')
                    return 1
            os.chdir(str(sentinel))  # a cwd-relative leak in any case lands here, never in the real repository
            before = sentinel_state(sentinel)
            run_selftest(script, src, base, cases)
            try:
                ran = cases.run()
            except LaneError as e:
                print(f'FAIL: fixture: {e}')
                sys.exit(1)
            fails = []
            d = state_diff(before, sentinel_state(sentinel))
            if d:
                fails.append(d)
            git(sentinel, 'update-ref', 'refs/heads/leak', 'HEAD')
            if not state_diff(before, sentinel_state(sentinel)):
                fails.append('a planted refs/heads/leak was not caught')
            git(sentinel, 'update-ref', '-d', 'refs/heads/leak')
            git(sentinel, 'worktree', 'add', '-q', '--detach', str(base / 'planted-wt'))
            if not state_diff(before, sentinel_state(sentinel)):
                fails.append('a planted worktree was not caught')
            if fails:
                print('FAIL: isolation: ' + ' | '.join(fails))
                return 1
            print('ok: isolation: the sentinel repo is unchanged; a planted ref and a planted worktree are both caught')
            print(cases.tail(ran) if cases.named else 'ok: lanes.py selftest')
            return 0
        finally:
            os.chdir(old_cwd)
            os.environ.clear()
            os.environ.update(saved)


def sentinel_state(repo):
    return [git(repo, 'worktree', 'list', '--porcelain').stdout, git(repo, 'for-each-ref').stdout]


def state_diff(a, b):
    """'' when the two snapshots match, else the changed lines marked - and +."""
    la, lb = (set(''.join(x).splitlines()) for x in (a, b))
    return '; '.join([f'-{l}' for l in sorted(la - lb)] + [f'+{l}' for l in sorted(lb - la)])


# the names dispatch.py, fanout.py, solo_run.py, tickets.py, wtroot.py and migrate-worktrees.sh take from lanes (T-1305); most are read only when the command runs
PASSED_ON = """Ctx DISPOSABLE LaneError NODE_MODULES RECORD add_exclude carry_records close_lane config copy_newer copy_record cwd_user discover family
    has_ref host_record in_use landed landed_and_gone lane_states move_blocked moved_by open_lane out patch_landed pin pin_review port_of read_json
    ready_state resolve_into root_blocked runtime_records samepath snapshot still_open sweep tool_files under write_record""".split()


def in_a_ring(texts):
    """The modules of texts ({name: source}) that import each other in a ring, or import one that does. An import inside a function counts."""
    uses = {}
    for name, text in texts.items():
        nodes = list(ast.walk(ast.parse(text)))
        uses[name] = {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names} | {n.module for n in nodes if isinstance(n, ast.ImportFrom)}
    while free := [m for m in uses if not uses[m] & set(uses)]:
        for m in free:
            del uses[m]
    return sorted(uses)


def case_layout(script, base):
    """The command fixture must reuse only stable layout answers, never refs or failures."""
    from lanes_tests.fixtures import Fixture, reuse_layout
    import wtroot
    t, seen, fails = Fixture(base, script, 'layout'), [], []

    def probe(cwd, *args):
        seen.append(args)
        return wtroot._git(cwd, *args)

    read = reuse_layout(probe, t.top)
    bare = ('config', '--bool', 'core.bare')
    if [read(t.top, *bare) for _ in range(2)] != ['false', 'false'] or seen != [bare]:
        fails.append(f'repeated layout query: {seen}')
    os.environ['GIT_DIR'] = str(t.dir / 'origin.git')
    try:
        if read(t.top, *bare) != 'true':
            fails.append('stale layout after a Git environment change')
    finally:
        del os.environ['GIT_DIR']
    t.g('config', 'core.bare', 'true')
    if read(t.top, *bare) != 'true':
        fails.append('stale config after core.bare changed')
    t.g('config', 'core.bare', 'false')
    before = read(t.top, 'rev-parse', 'refs/heads/main')
    t.commit('move')
    if not before or read(t.top, 'rev-parse', 'refs/heads/main') == before:
        fails.append('stale branch after a commit')
    replies = iter(('', 'false'))
    retry = reuse_layout(lambda *_: next(replies), t.top)
    if retry(t.top, *bare) or retry(t.top, *bare) != 'false':
        fails.append('failed layout query was not retried')
    return fails


def case_modules(src):
    """T-1305: the lane_*.py modules import one way, and lanes.py loads each, passes on its names and shows its part of the usage text."""
    texts = {n[:-len('.py')]: text for n, text in src.items()}
    fails = [f'modules that import in a ring: {ring}' for ring in [in_a_ring(texts)] if ring]
    for late in ('import lane_view', 'from lane_view import check', 'import lanes'):
        if 'lane_shared' not in in_a_ring({**texts, 'lane_shared': f'{texts["lane_shared"]}\n\ndef late():\n    {late}\n'}):
            fails.append(f'a planted `{late}` in a function of lane_shared.py was not caught')
    if sorted(m.__name__ for m in lanes.MODULES) != sorted(set(texts) - {'lanes'}):
        fails.append(f'MODULES of lanes.py is not every lane_*.py file: {[m.__name__ for m in lanes.MODULES]}')
    fails += [f'lanes.py does not pass on {n}' for n in PASSED_ON if not hasattr(lanes, n)]
    return fails + [f'the usage text lacks the part {k!r} of {m.__name__}' for m in lanes.MODULES for k, text in {**m.USAGE, **m.HELP}.items()
                    if text not in lanes.__doc__]


def unreached(registered, texts):
    """The case_* functions of texts ({path: source}) that no function of registered calls, itself or through others. A table such as
    MUTANTS is not followed: a row runs its case against a broken copy only (T-1315)."""
    seen, todo = set(), list(registered)
    while todo:
        fn = todo.pop()
        if fn not in seen:
            seen.add(fn)
            codes = [fn.__code__]
            for code in codes:  # grows while it is read: the functions defined inside
                codes += [c for c in code.co_consts if isinstance(c, types.CodeType)]
                todo += [v for v in map(fn.__globals__.get, code.co_names) if isinstance(v, types.FunctionType)]
    called = {(fn.__code__.co_filename, fn.__name__) for fn in seen}
    return [f'{os.path.basename(path)}:{n.name}' for path, text in texts.items() for n in ast.parse(text).body
            if isinstance(n, ast.FunctionDef) and n.name.startswith('case_') and (path, n.name) not in called]


PLANTED = '''
def case_direct(): pass
def case_nested(): pass
def case_table(): pass
def spare(): pass
def case_orphan(): pass
def helper():
    def inner():
        case_nested()
TABLE = (case_table,)
def registered():
    case_direct()
    helper()
    return TABLE
'''


def case_reach(script, src):
    """T-1315: unreached() on a planted file, and the cases registered with no area, as with that loop gone, stop."""
    made = {}
    exec(compile(PLANTED, 'planted.py', 'exec'), made)
    got = unreached([made['registered']], {'planted.py': PLANTED, 'other.py': 'def case_direct(): pass\n'})
    want = ['planted.py:case_table', 'planted.py:case_orphan', 'other.py:case_direct']
    fails = [] if got == want else [f'the planted files: want {want}, got {got}']
    areas, said, stopped = AREAS[:], io.StringIO(), False
    AREAS.clear()
    try:
        with contextlib.redirect_stderr(said):
            run_selftest(script, src, None, shards.Cases('lanes'))
    except SystemExit:
        stopped = True
    finally:
        AREAS[:] = areas
    if not stopped or 'FAIL: reach: no listed case calls ' not in said.getvalue():
        fails.append(f'with no area registered nothing stopped: {said.getvalue()[-300:]!r}')
    return fails


def run_selftest(script, src, base, cases):
    """Register the selftest cases on cases (shards.Cases, T-0860); run_tests() runs them inside its sentinel check."""
    def need(label, fails, okline):
        if fails:
            print(f'FAIL: {label}: ' + ' | '.join(fails))
            sys.exit(1)
        print(f'ok: {label}: {okline}')

    def each_mutant(rows):
        for marker, line, repl, case, tell, why in rows:
            held = [n for n, text in src.items() for _ in range(text.count(line))]
            if len(held) != 1:
                need(f'mutant {marker}', [f'the marked line is in the scripts {len(held)} times, want 1: {held}'], '')
            mdir = base / f'mutant-{marker}'
            mdir.mkdir()
            mutant = mdir / 'lanes.py'
            for n, text in src.items():  # a copy of each, so that none is taken from the real folder
                (mdir / n).write_text(text.replace(line, repl))
            got = case(mutant, base)
            need(f'mutant {marker}', [] if any(tell in g for g in got) else [f'the mutant must fail its case with {tell!r}, got {got}'],
                 why)

    for area in AREAS:
        area.register_selftest(script, base, cases, need, each_mutant)
    # an area without rows for one of the three has no such table
    MUTANTS, MUTANTS_2, MUTANTS_3 = ([row for area in AREAS for row in getattr(area, name, ())] for name in ('MUTANTS', 'MUTANTS_2', 'MUTANTS_3'))

    @cases(1)
    def modules():
        need('layout', case_layout(script, base), 'only successful, stable repository layout queries are reused within one command')
        need('modules', case_modules(src), 'the lane_*.py modules import one way; lanes.py loads each, passes on the names other scripts take and shows every '
             'part of the usage text (T-1305)')
        need('reach', case_reach(script, src), 'a case_* function that no registered case calls stops the selftest (T-1315)')

    @cases(204)
    def mutants_1():
        each_mutant(MUTANTS)

    @cases(210)
    def mutants_2():
        each_mutant(MUTANTS_2)

    @cases(194)
    def mutants_3():
        each_mutant(MUTANTS_3)

    lost = unreached([fn for _, _, fn in cases.items], {str(p): p.read_text() for p in sorted(Path(__file__).parent.glob('*.py'))})
    if lost:  # shards.py shows only the end of stderr
        print(f'FAIL: reach: no listed case calls {len(lost)} case function(s): {", ".join(lost[:4])}', file=sys.stderr)
        sys.exit(1)
