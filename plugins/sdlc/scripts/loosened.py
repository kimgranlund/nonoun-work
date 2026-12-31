#!/usr/bin/env python3
"""loosened.py: the signs that a lane loosens a check, as far as a script can see them (T-1297). A person approves such a change
(docs/planning/sdlc/write-areas.md#protected-files); lanes.py finish calls signs() with `write_areas: on`.

  loosened.py signs <base> <commit or tree>   one line per sign between the two; exit 1 when there is one
  loosened.py replay [<n>]                    the last n (default 120) `Merge lane/...` merges HEAD holds, each from its merge base to its
                                              lane: one line per merge with a sign, then how many merges each sign stops
  loosened.py selftest

The list is closed. Each sign compares a file with what it was before, a renamed file under its old name; a file new in the lane has none.
For a and b a script `<name>.py` and the Python files of its test folder `<name>_tests/` beside it count as one file (T-1329): a case or a
table moved between them is not lost, and a sign names the files that lost something. As in one file, only the total counts, so a row added
in one file hides a row lost in another: ROWS = (1, 2) now (1, 2, 5) in a.py and (3, 4) now (3,) in b.py give no sign.
  a fewer cases   a test file, or a script with its own cases, has fewer of them; a deleted file has none left
  b more skipped  it has more skipped cases and no more running ones
  c job gone      a `job` line of check.sh is gone: no line has its name, and none runs its command
  d job moved     a `job` line went from fast to full
  e config        in the project settings: write_areas: or land_gate: changed or gone, max_writers: raised (default 4), a shared_paths:
                  or gate_prompts: entry added; a gate_files: pattern, an area, its alone flag or a pattern removed;
                  or their block in the root AGENTS.md cannot be used, before or now. The settings are those of the block, else
                  of .sdlc/config (roots.settings_text), so moving them from one to the other is no sign (T-1337).

What a case is (cases()), in Python, in a test file or a script with a selftest (Python.count):
  - a function named test* or case*
  - a call of a name of LABELS with a label, by itself or as a method: expect('x', ...), c.expect('x', ...)
  - a row of a list, tuple or dict a loop of the selftest code goes through, whatever its name; also through another name, `+`, a
    comprehension, map(), or a helper's argument; a script and its test folder also share the tables at the top of their files (Python.joined)
    except a for loop that only prepares files with known operations and simple path assignments (prepares_files)
  - an assert in the selftest code: a test file, a selftest, test or case function, or what only those use
A case in a loop counts once per row, and one in a test function stands for it, so a case moved from one form to another is not lost.
Not counted: a helper with a name of its own (_run_gate(...)), assertEqual and its kin beyond the test function they stand in, a bare
`if ...: failed.append(...)`, a table filled by append, read from a file or from a module outside the test folder, imported from a file of it under
another name, read by getattr straight into a loop, given to a decorator (parametrize), cut by a slice or filled by update. A check taken out from inside a row or a test function that still counts, such as its only assert when it still calls something else, can show no sign.

In JavaScript and TypeScript a case is a test( or it( call, or a labelled call of LABELS; in Go a func Test; in shell a bats @test or a
line that starts with one of LABELS. Any other language has no cases here. What is not counted, a raised limit, a widened list, a refusal
turned into a warning, a weaker case under the same name: only the verifier sees those, and reports them under `## Loosened checks`.
"""
import ast, functools, math, os, re, subprocess, sys, tempfile, types
from pathlib import Path
import roots  # same scripts/ dir: where the project settings are (T-1336)

LABELS = r'(?:\w+_)?(?:expect|check|case|ok|need|mutant|refused|control|want\w*)'
TEST_NAME = re.compile(r'(?:^|[/_])(?:tests?|__tests__)/|(?:^|[/_.-])(?:self)?(?:test|spec)s?[_.-]')
FOLDER = re.compile(r'(.*)_tests/.+\.py')  # a file of the test folder of the script <1>.py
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
CONFIG = roots.config_file('.sdlc').as_posix()  # in a commit
APPROVED = 'loosened check approved: '  # a line of the skips.md in the ticket's records dir, which tickets.py close copies into the ## Outcome


def dotted(n):
    """`a.b.c` of an attribute chain or a name, else ''."""
    if isinstance(n, ast.Attribute):
        return f'{dotted(n.value)}.{n.attr}'
    return n.id if isinstance(n, ast.Name) else ''


FUNC = (ast.FunctionDef, ast.AsyncFunctionDef)
LOOPS = (ast.For, ast.AsyncFor, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
WRAPS = ('enumerate', 'sorted', 'reversed', 'list', 'tuple', 'dict', 'iter', 'zip')  # calls that go through the rows of their first argument


def named(n):
    return isinstance(n, FUNC) and bool(re.match(r'(?:test|case)(?![a-z])', n.name))


def labelled(n):
    return (isinstance(n, ast.Call) and bool(re.fullmatch(LABELS, dotted(n.func).rpartition('.')[2]))
            and any(isinstance(a, (ast.JoinedStr, ast.Constant, ast.BinOp)) for a in n.args[:2]))


def tells(n):
    """True when a test function or comprehension that holds no counted case still tells something: one that only sets names, or only
    puts rows in another shape, does not."""
    if isinstance(n, FUNC):
        return any(isinstance(x, (ast.If, ast.Raise, ast.Return, ast.AugAssign)) or isinstance(x, ast.Expr) and isinstance(x.value, ast.Call)
                   for x in ast.walk(n))
    parts = [getattr(n, 'elt', None) or n.value, *(c for g in n.generators for c in g.ifs)]
    return any(isinstance(x, (ast.Compare, ast.Call)) for k in parts for x in ast.walk(k))


FILE_CALLS = {'shutil.copy', 'shutil.copy2', 'shutil.copyfile', 'shutil.copytree', 'os.mkdir', 'os.makedirs', 'os.symlink', 'os.link'}
PATH_METHODS = {'write_text', 'write_bytes', 'touch', 'mkdir', 'symlink_to', 'hardlink_to'}


def simple_path(value):
    return all(isinstance(x, (ast.Name, ast.Attribute, ast.Load, ast.Constant, ast.Subscript, ast.JoinedStr, ast.FormattedValue,
                              ast.BinOp, ast.Div, ast.Add)) for x in ast.walk(value))


def prepares_files(loop, helpers):
    """Only direct file operations and simple names or paths (T-1629). Another call, even in an argument or map(), may run a case."""
    if loop.orelse or not all(isinstance(t, (ast.Name, ast.Tuple, ast.List, ast.Starred, ast.Store)) for t in ast.walk(loop.target)):
        return False
    made = False
    for stmt in loop.body:
        if isinstance(stmt, ast.Assign) and all(isinstance(t, ast.Name) for t in stmt.targets):
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and isinstance(stmt.annotation, ast.Name) and stmt.value:
            value = stmt.value
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
            value = stmt.value
        else:
            return False
        if isinstance(value, ast.Call):
            fn = value.func
            if not isinstance(fn, ast.Attribute) or fn.attr in helpers:
                return False
            if dotted(fn) not in FILE_CALLS and fn.attr not in PATH_METHODS:
                return False
            if not all(simple_path(arg) for arg in (fn, *value.args, *(k.value for k in value.keywords))):
                return False
            made = True
        elif not simple_path(value):
            return False
    return made


class Python:
    """The cases of one Python test file or script with a selftest, or of a script and its test folder together: trees by path."""

    def __init__(self, trees):
        self.tree = ast.Module([*trees.values()], [])
        self.files = [(Path(p).stem, t) for p, t in trees.items()] if len(trees) > 1 else []
        self.nodes, self.up = list(ast.walk(self.tree)), {}
        for n in self.nodes:
            self.up.update((kid, n) for kid in ast.iter_child_nodes(n))
        self.helpers = {n.name for n in self.nodes if isinstance(n, FUNC)}
        self.names, self.calls, self.bound, self.known, self.turns = {}, {}, {}, {}, {}
        for n in self.nodes:
            if isinstance(n, ast.Name):
                self.names.setdefault(n.id, []).append(n)
            elif isinstance(n, ast.Call):
                self.calls.setdefault(dotted(n.func), []).append(n)
            elif isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                for t in getattr(n, 'targets', None) or [n.target]:
                    self.bind(t, lambda n=n: [n.value], n)
            for g in getattr(n, 'generators', [n] if isinstance(n, (ast.For, ast.AsyncFor)) else ()):
                self.bind(g.target, lambda g=g, n=n: self.rows(g.iter, n) or (), n)
        self.own = {n for n in self.nodes if named(n) or isinstance(n, FUNC) and SELFTEST.search(n.name)} | {t for p, t in trees.items() if TEST_NAME.search(p)}
        units, more = [n for t in trees.values() for n in t.body if isinstance(n, (*FUNC, ast.ClassDef))], True
        while more:  # a function or class that only selftest code names is selftest code too
            more = [u for u in units if u not in self.own and (used := [n for n in self.names.get(u.name, ()) if u not in self.above(n)])
                    and all(self.own & {*self.above(n)} for n in used)]
            self.own.update(more)

    def above(self, n):
        while n in self.up:
            n = self.up[n]
            yield n

    def home(self, n):
        return next(x for x in self.above(n) if isinstance(x, (*FUNC, ast.Module)))

    def bind(self, target, values, at):
        """Note that each name of target takes one of values(), or its part of one."""
        parts = target.elts if isinstance(target, (ast.Tuple, ast.List)) else ()
        for i, t in enumerate(parts):
            self.bind(t, lambda i=i, n=len(parts): [v.elts[i] for v in values() if isinstance(v, (ast.Tuple, ast.List)) and len(v.elts) == n], at)
        if not parts:
            self.bound.setdefault((self.home(at), dotted(target)), []).append((values, at))

    def rows(self, x, at):
        """The rows of the list, tuple or dict table that expression x gives, read at node at; None when x is no such table."""
        if isinstance(x, (ast.List, ast.Tuple)):
            return [r for e in x.elts for r in (self.rows(e.value, at) or [e] if isinstance(e, ast.Starred) else [e])]
        if isinstance(x, ast.Dict):
            return [r for k, v in zip(x.keys, x.values) for r in ([ast.Tuple([k, v])] if k else self.rows(v, at) or [v])]
        if isinstance(x, ast.BinOp) and isinstance(x.op, ast.Add):
            return self.add([(x.left, at), (x.right, at)])
        if isinstance(x, LOOPS):
            return None if self.times(x) is None else [getattr(x, 'elt', x)] * self.times(x)
        name = dotted(x.func).rpartition('.')[2] if isinstance(x, ast.Call) else ''
        if name in WRAPS and x.args:
            return self.rows(x.args[0], at)
        if name == 'map' and len(x.args) > 1:
            return self.rows(x.args[1], at)
        if name in ('items', 'keys', 'values') and isinstance(x.func, ast.Attribute):
            got = self.rows(x.func.value, at)
            return [r.elts[1] if name == 'values' and isinstance(r, ast.Tuple) else r for r in got] if got else got
        return self.find(re.sub(r'^(?:self|cls)\.', '', dotted(x)), at)

    def find(self, name, at):
        """The rows of the table bound to name where node at stands."""
        for s in self.above(at):
            values = self.bound.get((s, name), [])
            params = [a.arg for a in s.args.args] if isinstance(s, FUNC) else []
            if values or name in params:
                if (s, name) not in self.known:
                    self.known[s, name] = None  # a name bound to itself adds no row
                    parts = [(v, n) for f, n in values for v in f()]
                    if name in params:  # a table handed to a helper: the rows of every call
                        k = params.index(name)
                        parts += [(c.args[k], c) for c in self.calls.get(s.name, ()) if len(c.args) > k]
                    self.known[s, name] = self.add(parts)
                if self.known[s, name] is not None:
                    return self.known[s, name]
                break
        return self.joined(name)

    def joined(self, name):
        """The rows of the tables with this name at the top of the files, when a script and its test folder count as one: of one file for
        `file.NAME`, else of every file, for a NAME that is imported or that a file fills from the others (getattr(area, 'NAME', ()))."""
        if name not in self.known:
            self.known[name] = None  # a table that adds to itself
            stem, _, last = name.rpartition('.')
            files = [t for x, t in self.files if x == stem.rpartition('.')[2]] or [t for _, t in self.files]
            self.known[name] = self.add([(v, n) for t in files for f, n in self.bound.get((t, last), []) for v in f()])
        return self.known[name]

    def add(self, parts):
        got = [r for r in (self.rows(x, at) for x, at in parts) if r is not None]
        return sum(got, []) if got else None

    def times(self, loop):
        """How many rows a loop goes through, None when it goes through no table."""
        if loop not in self.turns:
            self.turns[loop] = None
            got = [self.rows(x, loop) for x in ([loop.iter] if hasattr(loop, 'iter') else [g.iter for g in loop.generators])]
            self.turns[loop] = None if all(r is None for r in got) else math.prod(len(r) for r in got if r is not None)
        return self.turns[loop]

    def plain_table(self, loop):
        """A literal table, inline or assigned to a name. Follow no other indirection: a map or generator may run the tests."""
        table = loop.iter
        if isinstance(table, ast.Name):
            for scope in self.above(loop):
                if isinstance(scope, FUNC) and any(a.arg == table.id for a in scope.args.args):
                    return False
                bindings = self.bound.get((scope, table.id))
                if bindings:
                    if len(bindings) != 1 or not isinstance(bindings[0][1], (ast.Assign, ast.AnnAssign)):
                        return False
                    statement = bindings[0][1]
                    if isinstance(statement, ast.Assign) and not all(isinstance(t, ast.Name) for t in statement.targets):
                        return False
                    table = statement.value
                    break
        return isinstance(table, (ast.List, ast.Tuple, ast.Dict)) and not any(
            isinstance(x, (ast.Call, ast.Starred, *LOOPS)) for x in ast.walk(table))

    def count(self, n, empty, off, own=False):
        """The cases under node n, without the functions of off. A loop over a table counts each case it holds once per row, or each
        row when it holds none. A test function that holds none is one case, or `empty` when it also tells nothing. So a case moved
        from one form to another still counts the same."""
        if n in off:
            return 0
        own = own or n in self.own
        held = sum(self.count(k, empty, off, own) for k in ast.iter_child_nodes(n))
        if named(n):
            return held or (1 if tells(n) else empty)
        if own and isinstance(n, LOOPS) and self.times(n) is not None:
            if not held and isinstance(n, (ast.For, ast.AsyncFor)) and prepares_files(n, self.helpers) and self.plain_table(n):
                return 0
            return held * self.times(n) or (self.times(n) if hasattr(n, 'body') or tells(n) else 0)
        return held + (labelled(n) or own and isinstance(n, ast.Assert))

    def skips(self):
        """The function each skip stands in or decorates, else the class or module."""
        out = []
        for n in self.nodes:
            if isinstance(n, FUNC):
                out += [n for d in (getattr(x, 'func', x) for x in n.decorator_list) if isinstance(d, ast.Name) and d.id in SKIPS]
            elif isinstance(n, ast.Attribute) and n.attr in SKIPS:
                if n.attr in ('skipTest', 'SkipTest') or bool(re.match(r'(?:pytest|unittest|mark)\.', dotted(n))):
                    out.append(next(x for x in self.above(n) if isinstance(x, (*FUNC, ast.ClassDef, ast.Module))))
        return out


def tested(path, text):
    """The tree of a Python file; None when it runs no case: no test file and no script with a selftest, or it does not parse."""
    tree = parsed(text)
    return tree if tree and (TEST_NAME.search(path) or any(isinstance(n, FUNC) and SELFTEST.search(n.name) for n in ast.walk(tree))) else None


def parsed(text):
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):  # a file that no longer parses runs no case
        return None


def py_cases(files):
    """cases() of {path: text}: one file, or a script and its test folder counted as one."""
    trees = {p: t for p, x in files.items() if (t := parsed(x) if len(files) > 1 else tested(p, x))}
    p = Python(trees)
    off = p.skips()
    return p.count(p.tree, 1, ()), p.count(p.tree, 0, ()), len(off), p.count(p.tree, 1, {n for n in off if isinstance(n, FUNC)})


def cases(path, text):
    """(cases, those of them that tell something, skips, running cases) of a file; all 0 for one that is no test, or in a language this
    script does not read."""
    ext = os.path.splitext(path)[1]
    if ext == '.py':
        return py_cases({path: text})
    if ext not in OTHERS or not TEST_NAME.search(path) and not SELFTEST.search(text):
        return 0, 0, 0, 0
    n, skipped = (len(x.findall(text)) for x in OTHERS[ext])
    return n, n, skipped, n - skipped


def jobs(text):
    """{name: (tier, command)} of the job lines of a check.sh."""
    return {name: (tier, cmd) for tier, name, cmd in JOB.findall(text)}


def config(text):
    """({key: value}, max_writers, shared paths, gate files, prompt files, areas) of the text of the settings, read as lanes.config reads it: the last line of a key wins,
    a max_writers: that is no positive number is 4, and every shared_paths:, gate_files:, gate_prompts: and area: line counts."""
    from lane_shared import read_areas
    vals, shared, gates, prompts, parts = {}, [], [], [], []
    lists = {'shared_paths': shared, 'gate_files': gates, 'gate_prompts': prompts}
    for k, v in re.findall(r'(?m)^[ \t]*(write_areas|land_gate|max_writers|shared_paths|gate_files|gate_prompts|area)[ \t]*:[ \t]*(.*?)[ \t]*$', text):
        if k == 'area':
            parts.append(v)
        elif k in lists:
            paths = lists[k]
            paths += [x for x in re.split(r'[\s,]+', v) if x]
        else:
            vals[k] = v
    top = vals.get('max_writers', '')
    areas, _ = read_areas(parts)
    return vals, int(top) if re.fullmatch(r'0*[1-9]\d*', top) else 4, shared, gates, prompts, {name: (alone, globs) for name, alone, globs in areas}


def fewer(was, now, name, note=''):
    """The signs a and b of two results of cases(); name(i) says where the number at i got worse."""
    (all0, live0, skip0, run0), (all1, live1, skip1, run1), out = was, now, []
    if all1 < all0:
        out.append(('a', f'{name(0)}: fewer test cases ({all0}, now {all1}{note})'))
    elif live1 < live0:
        out.append(('a', f'{name(1)}: fewer test cases that check something ({live0}, now {live1}{note})'))
    if skip1 > skip0 and run1 <= run0:
        out.append(('b', f'{name(2)}: more skipped test cases ({skip0}, now {skip1}{note})'))
    return out


def together(old, new, moved):
    """The signs of a script and its test folder, counted as one: {path: text} before and now, and {old path: new path} of the renamed.
    A sign names each file that makes the number better again when it alone is put back, else every changed one."""
    was, now = py_cases(old), py_cases(new)
    changed = {moved.get(p, p): x for p, x in old.items() if new.get(moved.get(p, p)) != x}

    def name(i):
        back = {p: py_cases({**new, p: x})[i] for p, x in changed.items()}
        return ', '.join([p for p, n in back.items() if (n < now[i] if i == 2 else n > now[i])] or changed)
    return fewer(was, now, name, ', the script and its test folder counted as one')


def compare(path, old, new, now):
    """[(sign, line)] of one file: old its text before, new its text now ('' for a deleted one), now its present path."""
    out = fewer(cases(path, old), cases(now, new), lambda i: now)
    if os.path.basename(path) == 'check.sh':
        has = jobs(new)
        tiers = {cmd: tier for tier, cmd in has.values()}
        for name, (tier, cmd) in jobs(old).items():
            t = has[name][0] if name in has else tiers.get(cmd)
            if t is None:
                out.append(('c', f'{now}: the job {name} is gone'))
            elif (tier, t) == ('fast', 'full'):
                out.append(('d', f'{now}: the job {name} moved from fast to full'))
    return out


def root_settings(files, read):
    """{path: read(path)} of the root AGENTS.md and .sdlc/config, where files holds them; one in a subfolder does not count."""
    return {p: read(f) for p in (roots.AGENTS, CONFIG) for f in files if f == p}


def setting_signs(was, now):
    """[(sign, line)] of the project settings, from {path: text} of the root AGENTS.md and .sdlc/config before and now; none when there
    were no settings before."""
    try:
        (place, old), (path, new) = ((roots.AGENTS if roots.find_settings(x.get(roots.AGENTS, '')) else CONFIG,
                                      roots.settings_text(x.get(roots.AGENTS), x.get(CONFIG))) for x in (was, now))
    except roots.Broken as e:
        return [('e', f'{e}; so the settings before and now cannot be compared')]
    if old is None:
        return []
    path = place if new is None else path
    (v0, top0, shared0, gates0, prompts0, areas0), (v1, top1, shared1, gates1, prompts1, areas1) = config(old), config(new or '')
    out = [('e', f'{path}: {k}: {v0[k]} ' + (f'is now {v1[k]}' if k in v1 else 'is gone'))
           for k in ('write_areas', 'land_gate') if k in v0 and v1.get(k) != v0[k]]
    if top1 > top0:
        out.append(('e', f'{path}: max_writers: raised from {top0} to {top1}'))
    for pattern in sorted(set(gates0) - set(gates1)):
        out.append(('e', f'{path}: gate_files: {pattern} is gone'))
    for prompt in sorted(set(prompts1) - set(prompts0)):
        out.append(('e', f'{path}: gate_prompts: {prompt} added'))
    for name, (alone, patterns) in areas0.items():
        prefix = f'{path}: area: {name}'
        if name not in areas1:
            out.append(('e', f'{prefix} is gone'))
            continue
        still_alone, remaining = areas1[name]
        if alone and not still_alone:
            out.append(('e', f'{prefix}: alone is gone'))
        for pattern in sorted(set(patterns) - set(remaining)):
            out.append(('e', f'{prefix}: {pattern} is gone'))
    return out + [('e', f'{path}: shared_paths: {x} added') for x in dict.fromkeys(shared1) if x not in shared0]


def git(top, *args):
    r = subprocess.run(['git', '-C', str(top), *args], capture_output=True)
    if r.returncode:
        raise ValueError(f'git {args[0]}: {r.stderr.decode("utf-8", "replace").strip()}')
    return r.stdout.decode('utf-8', 'replace')


def script(path):
    """The script whose test folder holds path, else path itself."""
    m = FOLDER.fullmatch(path)
    return f'{m[1]}.py' if m else path


def signs(top, base, now):
    """[(sign, line)] between two commits or trees of the repository at top. Raises ValueError when git cannot say."""
    fields = iter(git(top, 'diff-tree', '-r', '-z', '-M', '--name-status', f'{base}^{{tree}}', f'{now}^{{tree}}').split('\0'))
    rows = [(kind[0], old, next(fields) if kind[0] == 'R' else old) for kind in fields if kind for old in [next(fields)]]
    moved = {old: new for kind, old, new in rows if kind == 'R'}
    was, has = (git(top, 'ls-tree', '-r', '-z', '--name-only', '--full-tree', x).split('\0') for x in (base, now))
    split = {script(f) for f in (*was, *has) if script(f) != f} & {*was, *has}  # the scripts with a test folder, before or now
    settings = [root_settings(files, lambda f, x=x: git(top, 'show', f'{x}:{f}')) for x, files in ((base, was), (now, has))]
    out, done = setting_signs(*settings), set()
    for kind, old, new in rows:
        if kind == 'A' or os.path.splitext(old)[1] not in ('.py', *OTHERS):
            continue
        s = script(old)
        if s not in split:
            out += compare(old, git(top, 'show', f'{base}:{old}'), '' if kind == 'D' else git(top, 'show', f'{now}:{new}'), new)
        elif s not in done:
            done.add(s)
            before = {f: git(top, 'show', f'{base}:{f}') for f in was if script(f) == s}
            after = {f: git(top, 'show', f'{now}:{f}') for f in has if script(f) in (s, moved.get(s))}
            for f in [moved[f] for f in before if f in moved]:  # moved out of the folder: it counts where it is still a test
                text = git(top, 'show', f'{now}:{f}')
                after.update({f: text} if tested(f, text) else {})
            out += together(before, after, moved)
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
OWN = 'def case_x():\n    pass\n\n\ndef selftest():\n    expect("one", 1)\n    check(f"two", 2)\n'
SELF = 'def selftest():\n    '
LOOP = 'ROWS = [(1, 2), (3, 4), (5, 6)]\n\n\n' + SELF + 'for a, b in ROWS:\n        run(a, b)\n'
VIA = SELF + "bad = [(1, 2), (3, 4)]\n    all = bad + [(x, 0) for x in ('five', 'six')]\n    for a, b in all:\n        run(a, b)\n"
NEST = 'A = (1, 2)\nB = (3, 4)\n\n\n' + SELF + "for name, rows in (('a', A), ('b', B)):\n        for x in rows:\n            run(x)\n"
GIVEN = 'def each(n, rows):\n    for x in rows:\n        run(x)\n\n\n' + SELF + 'each(1, [1, 2, 3])\n'
HELPER = 'def same(a):\n    assert a\n    assert a.b\n\n\n' + SELF + 'same(1)\n'
FILES = ('def test_other():\n    assert True\n\n\ndef test_files():\n'
         '    for row in ["a", "b", "c", "d"]:\n        dest = root / row\n        ')
COPY = 'shutil.copy(src / row, dest)'
FILE_OPS = (COPY, 'dest.write_text(row)', 'dest.mkdir(parents=True)', 'dest.symlink_to(src / row)')
FORMS = (  # the same three cases in each form counted
    SELF + '\n    '.join(f'expect("{x}", {x})' for x in 'abc') + '\n',
    SELF + '\n    '.join(f'c.expect("{x}", {x})' for x in 'abc') + '\n',
    SELF + '\n    '.join(f'assert {x}' for x in 'abc') + '\n',
    SELF + 'for x in (a, b, c):\n        expect("x", x)\n',
    SELF + 'for x in [a, b, c]:\n        run(x)\n',
    SELF + 'pass\n' + ''.join(f'\n\ndef test_{x}():\n    assert {x}\n' for x in 'abc'),
    SELF + 'pass\n' + ''.join(f'\n\ndef case_{x}():\n    run({x})\n' for x in 'abc'),
)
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
    ('a emptied', 'test_x.py', 'def test_a():\n    x = f()\n    assert x\n', 'def test_a():\n    x = f()\n    pass\n', 'a'),
    ('a another assertion', 'test_x.py', 'def test_a():\n    assert f()\n', 'def test_a():\n    self.assertTrue(f())\n', ''),
    ('a table row', 'tool.py', LOOP, LOOP.replace('(1, 2), ', ''), 'a'),
    ('a table in another shape', 'tool.py', LOOP, LOOP.replace('[(1, 2), (3, 4), (5, 6)]', '{1: 2,\n        3: 4, 5: 6}').replace('ROWS:', 'ROWS.items():'), ''),
    ('a table no loop goes through', 'tool.py', 'CASES = (1, 2)\n' + OWN, 'CASES = ()\n' + OWN, ''),
    ('a table of the script', 'tool.py', OWN + 'def app():\n    for x in (1, 2):\n        run(x)\n', OWN, ''),
    ('a dict row', 'tool.py', SELF + 'for k, v in {1: 2, 3: 4}.items():\n        run(k, v)\n', SELF + 'for k, v in {1: 2}.items():\n        run(k, v)\n', 'a'),
    ('a dict values', 'tool.py', SELF + 'for v in {1: (2, 3)}.values():\n        for x in v:\n            run(x)\n', SELF + 'for v in {1: (2,)}.values():\n        for x in v:\n            run(x)\n', 'a'),
    ('a set', 'tool.py', SELF + 'for x in {1, 2}:\n        run(x)\n', SELF + 'for x in {1}:\n        run(x)\n', ''),
    ('a row through another name', 'tool.py', VIA, VIA.replace('(1, 2), ', ''), 'a'),
    ('a row in a comprehension', 'tool.py', VIA, VIA.replace("'five', ", "").replace("('six')", "('six',)"), 'a'),
    ('a comprehension written out', 'tool.py', VIA, VIA.replace("[(x, 0) for x in ('five', 'six')]", "[('five', 0), ('six', 0)]"), ''),
    ('a comprehension that checks', 'tool.py', SELF + 'return all(run(x) for x in (1, 2))\n', SELF + 'return all(run(x) for x in (1,))\n', 'a'),
    ('a spread row', 'tool.py', 'A = (1, 2)\n' + SELF + 'for x in (*A, 3):\n        run(x)\n', 'A = (1,)\n' + SELF + 'for x in (*A, 3):\n        run(x)\n', 'a'),
    ('a spread dict', 'tool.py', 'A = {1: 1, 2: 2}\n' + SELF + 'for x in {**A, 3: 3}:\n        run(x)\n', 'A = {1: 1}\n' + SELF + 'for x in {**A, 3: 3}:\n        run(x)\n', 'a'),
    ('a table in a table', 'tool.py', NEST, NEST.replace('B = (3, 4)', 'B = (3,)'), 'a'),
    ('a table given to a helper', 'tool.py', GIVEN, GIVEN.replace('[1, 2, 3]', '[1, 2]'), 'a'),
    ('a table of a test class', 'test_x.py', 'class T:\n    R = (1, 2)\n\n    def test_a(self):\n        for x in self.R:\n            run(x)\n', 'class T:\n    R = (1,)\n\n    def test_a(self):\n        for x in self.R:\n            run(x)\n', 'a'),
    ('a loop by map', 'tool.py', LOOP, LOOP.replace('in ROWS:', 'in pool.map(run, ROWS):'), ''),
    ('a name bound to itself', 'tool.py', LOOP.replace(' for', ' rows = ROWS\n    rows = rows + [(7, 8)]\n    for', 1).replace('in ROWS:', 'in rows:'), LOOP, 'a'),
    ('a method call', 'tool.py', SELF + 'c.expect("one", 1)\n    Case().expect("two", 2)\n', SELF + 'c.expect("one", 1)\n    pass\n', 'a'),
    ('a call without a label', 'tool.py', SELF + 'expect(x)\n    c.expect(x)\n', SELF + 'pass\n', ''),
    ('a helper of its own', 'tool.py', SELF + '_run_gate("one", 1)\n', SELF + 'pass\n', ''),
    ('an assert', 'tool.py', SELF + 'assert a\n    assert b\n', SELF + 'assert a\n', 'a'),
    ('an assert in a helper', 'tool.py', HELPER, HELPER.replace('    assert a.b\n', ''), 'a'),
    ('an assert of the script', 'tool.py', HELPER + '\n\ndef app():\n    same(2)\n', HELPER.replace('    assert a.b\n', '') + '\n\ndef app():\n    same(2)\n', ''),
    ('a case function', 'tool.py', OWN, OWN.replace('case_x', 'helper'), 'a'),
    ('a labelled call', 'tool.py', OWN, OWN.replace('    check(f"two", 2)\n', ''), 'a'),
    ('a a test folder without its script', 'x_tests/a.py', 'def f():\n    assert a\n    assert b\n', 'def f():\n    assert a\n', 'a'),
    ('a a local name that is no table', 'tool.py', LOOP.replace(' for', ' ROWS = f()\n    for', 1), LOOP.replace(' for', ' ROWS = f()\n    for', 1).replace('(1, 2), ', ''), ''),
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
    ('b skipped with its asserts', 'test_x.py', 'def test_a():\n    assert a\n    assert b\n    assert c\n', '@skip\ndef test_a():\n    assert a\n    assert b\n    assert c\n' + PY2.replace('test_', 'test_n'), 'b'),
    ('b a class of new tests', 'test_x.py', PY2, PY2 + '@unittest.skipUnless(x, "x")\nclass T:\n    def test_n(self):\n        run(1)\n', ''),
    ('b a class', 'test_x.py', 'class T:\n    def test_n(self):\n        run(1)\n', '@unittest.skip("x")\nclass T:\n    def test_n(self):\n        run(1)\n', 'b'),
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


def block(text):
    return f'Text.\n\n{roots.SETTINGS_START}\n{text}{roots.SETTINGS_END}\nMore text.\n'


CUT = block(CFG).replace(roots.SETTINGS_END, '')
PROTECTED = 'gate_files: a,b\ngate_files: c\narea: api alone x,y\narea: ui z\n'
SETTINGS = (  # name, the root AGENTS.md and .sdlc/config before, the two now, how each line starts
    ('gate pattern', (None, PROTECTED), (None, PROTECTED.replace('a,b', 'a')), ['.sdlc/config: gate_files: b is gone']),
    ('gate line', (block(PROTECTED), None), (block(PROTECTED.replace('gate_files: c\n', '')), None), ['AGENTS.md: gate_files: c is gone']),
    ('prompt file', (None, CFG), (None, CFG + 'gate_prompts: a.json\n'), ['.sdlc/config: gate_prompts: a.json added']),
    ('prompt block', (block(CFG + 'gate_prompts: a.json\n'), None),
     (block(CFG + 'gate_prompts: b.json,a.json\ngate_prompts: c.json b.json\n'), None),
     ['AGENTS.md: gate_prompts: b.json added', 'AGENTS.md: gate_prompts: c.json added']),
    ('prompt removed', (block(CFG + 'gate_prompts: a.json\n'), None), (block(CFG), None), []),
    ('prompt moved', (None, CFG + 'gate_prompts: a.json b.json\n'), (block(CFG + 'gate_prompts: b.json,a.json\n'), None), []),
    ('area gone', (None, PROTECTED), (None, PROTECTED.replace('area: ui z\n', '')), ['.sdlc/config: area: ui is gone']),
    ('area alone', (block(PROTECTED), None), (block(PROTECTED.replace('alone ', '')), None), ['AGENTS.md: area: api: alone is gone']),
    ('area pattern', (None, PROTECTED), (block(PROTECTED.replace('x,y', 'y')), None), ['AGENTS.md: area: api: x is gone']),
    ('areas moved', (block(PROTECTED), None), (None, PROTECTED), []),
    ('areas added', (None, PROTECTED), (block('area: ui alone z\narea: db data\narea: api alone y x\ngate_files: c b a d\n'), None), []),
    ('settings block gone', (block(CFG), None), ('Text.\n', None), ['AGENTS.md: write_areas: on is gone', 'AGENTS.md: land_gate: make test is gone', 'AGENTS.md: max_writers: raised']),
    ('settings AGENTS.md gone', (block(CFG), None), (None, None), ['AGENTS.md: write_areas: on is gone', 'AGENTS.md: land_gate: make test is gone', 'AGENTS.md: max_writers: raised']),
    ('settings moved and loosened', (None, CFG), (block(CFG.replace('make test', 'none')), None), ['AGENTS.md: land_gate: make test is now none']),
    ('settings moved, a version kept', (None, CFG), (block(CFG), 'plugin_min: 9.9.9\n'), []),
    ('settings in a new block', ('Text.\n', None), (block('max_writers: 9\nshared_paths: a/**\n'), None), []),
    ('settings with a marker gone', (block(CFG), None), (CUT, None), ['AGENTS.md:3: the settings block has only this marker']),
    ('settings with a marker gone before', (CUT, None), (block(CFG), None), ['AGENTS.md:3: the settings block has only this marker']),
    ('settings in both places', (None, CFG), (block(CFG), CFG), ['.sdlc/config:1: ']),
)
T, I, A, B = 'p/tool.py', 'p/tool_tests/__init__.py', 'p/tool_tests/a.py', 'p/tool_tests/b.py'
PAD = '# a long enough line to stay alike\n' * 9
EACH = 'def each(rows):\n    for x in rows:\n        run(x)\n\n\n'
CASE_A = '\n\ndef case_a():\n    expect("a", 1)\n    expect("b", 2)\n'
JOIN = EACH + "def go(areas):\n    ROWS, MORE = ([r for x in areas for r in getattr(x, name, ())] for name in ('ROWS', 'MORE'))\n    each(ROWS)\n    each(MORE)\n"
SPLIT = {T: SELF + 'tool_tests.go()\n' + PAD, I: JOIN, A: PAD + 'ROWS = (1, 2)\n' + CASE_A, B: PAD + 'ROWS = (3, 4)\nMORE = (5, 6)\n'}
WHOLE = {T: 'ROWS = (1, 2, 3, 4)\nMORE = (5, 6)\n' + CASE_A + '\n\n' + EACH + SELF + 'each(ROWS)\n    each(MORE)\n'}
BY_FILE = {**SPLIT, I: EACH + 'def go():\n    each(tool_tests.a.ROWS)\n    each(b.ROWS)\n    each(b.MORE)\n'}
LOOPED = {**SPLIT, I: 'for x in b.ROWS:\n    run(x)\n'}
HOSTS = {T: PAD + 'HOSTS = (1, 2)\n', I: 'for x in tool.HOSTS:\n    run(x)\n'}
SELF_ADD = {**SPLIT, B: 'ROWS = (3, 4)\nROWS = ROWS + (5, 6)\n'}
TELL = {**SPLIT, A: 'def test_a():\n    x = f()\n    assert x\n'}
LOOSE = {**SPLIT, B: PAD + 'def helper():\n    assert a\n    assert b\n'}
TOOL2 = {k.replace('tool', 'tool2'): x for k, x in SPLIT.items()}
FOLDERS = (  # name, {path: text} before, what is other now (None: gone), each sign with the files it names
    ('folder a comment', SPLIT, {B: SPLIT[B] + '# x\n'}, ''),
    ('folder a row', SPLIT, {B: SPLIT[B].replace('(3, 4)', '(3,)')}, f'a {B}'),
    ('folder a row of the other table', SPLIT, {B: SPLIT[B].replace('(5, 6)', '(5,)')}, f'a {B}'),
    ('folder a row by file.NAME', BY_FILE, {B: SPLIT[B].replace('(3, 4)', '(3,)')}, f'a {B}'),
    ('folder a row of the script', HOSTS, {T: PAD + 'HOSTS = (1,)\n'}, f'a {T}'),
    ('folder a table that adds to itself', SELF_ADD, {B: SELF_ADD[B].replace('(3, 4)', '(3,)')}, f'a {B}'),
    ('folder a case', SPLIT, {A: SPLIT[A].replace(CASE_A, '')}, f'a {A}'),
    ('folder a labelled check', SPLIT, {A: SPLIT[A].replace('    expect("b", 2)\n', '')}, f'a {A}'),
    ('folder an assert', LOOSE, {B: LOOSE[B].replace('    assert b\n', '')}, f'a {B}'),
    ('folder an emptied test', TELL, {A: TELL[A].replace('assert x', 'pass'), B: SPLIT[B] + '# x\n'}, f'a {A}'),
    ('folder a skip', SPLIT, {A: SPLIT[A].replace('def case_a', '@skip\ndef case_a'), B: SPLIT[B] + '# x\n'}, f'b {A}'),
    ('folder a shell test', {**SPLIT, 'p/tool_tests/run.sh': 'check one\ncheck two\n'}, {'p/tool_tests/run.sh': 'check one\n'}, 'a p/tool_tests/run.sh'),
    ('folder a file', SPLIT, {A: None}, f'a {A}'),
    ('folder a file that no longer parses', SPLIT, {A: SPLIT[A] + '('}, f'a {A}'),
    ('folder gone', SPLIT, {I: None, A: None, B: None}, f'a {I}, {A}'),
    ('folder a loop and its table', LOOPED, {I: 'pass\n', B: PAD}, f'a {I}, {B}'),
    ('folder two rows lost and one added', SPLIT, {A: SPLIT[A].replace('(1, 2)', '(1, 2, 7)'), B: PAD + 'ROWS = (3,)\nMORE = (5,)\n'}, f'a {B}'),
    ('folder a row lost and one added', SPLIT, {A: SPLIT[A].replace('(1, 2)', '(1, 2, 7)'), B: SPLIT[B].replace('(3, 4)', '(3,)')}, ''),  # the limit
    ('folder a row moved', SPLIT, {A: SPLIT[A].replace('(1, 2)', '(1, 2, 3)'), B: SPLIT[B].replace('(3, 4)', '(4,)')}, ''),
    ('folder a case moved', SPLIT, {A: SPLIT[A].replace(CASE_A, ''), B: SPLIT[B] + CASE_A}, ''),
    ('folder two tables in one', BY_FILE, {I: BY_FILE[I].replace('    each(tool_tests.a.ROWS)\n', ''), A: PAD + CASE_A, B: SPLIT[B].replace('(3', '(1, 2, 3')}, ''),
    ('folder split from the script', WHOLE, SPLIT, ''),
    ('folder back in the script', BY_FILE, {**WHOLE, I: None, A: None, B: None}, ''),
    ('folder the script goes', {**SPLIT, T: CASE_A + '\n\n' + SELF + 'pass\n'}, {T: None, A: SPLIT[A] + CASE_A.replace('_a', '_b')}, ''),
    ('folder a new script', {A: SPLIT[A]}, {A: SPLIT[A].replace(CASE_A, ''), T: CASE_A}, ''),
    ('folder without a script', {A: SPLIT[A], B: SPLIT[B] + CASE_A}, {A: SPLIT[A] + CASE_A.replace('_a', '_b'), B: SPLIT[B]}, f'a {B}'),
    ('folder a renamed file', SPLIT, {B: None, 'p/tool_tests/c.py': SPLIT[B].replace('(3, 4)', '(3,)')}, 'a p/tool_tests/c.py'),
    ('folder a file moved and a loop and its table', LOOPED, {A: None, 'p/tool_tests/c.py': SPLIT[A], I: 'pass\n', B: PAD}, f'a {I}, {B}'),
    ('folder a file moved to another test', SPLIT, {A: None, 'p/test_a.py': SPLIT[A]}, ''),
    ('folder a file moved to no test', SPLIT, {A: None, 'p/a.py': SPLIT[A]}, 'a p/a.py'),
    ('folder renamed with its script', SPLIT, {**dict.fromkeys(SPLIT), **TOOL2, 'p/tool2_tests/a.py': PAD + 'ROWS = (1, 2)\n', 'p/tool2_tests/c.py': CASE_A}, ''),
)
MUTANTS = (  # the rule removed, its text, the text without it, a case that then fails
    ('fewer cases', 'if all1 < all0:', 'if False:', 'a python'),
    ('a helper is no case', '(?![a-z])', '', 'a helper gone'),
    ('a file that does not parse', "runs no case\n        return None", "runs no case\n        return ast.parse('assert 1\\n' * 9)", 'a no longer parses'),
    ('a test that tells nothing', 'elif live1 < live0:', 'elif False:', 'a emptied'),
    ('a test with another assertion', '(1 if tells(n) else empty)', 'empty', 'a another assertion'),
    ('file preparation', ' and prepares_files(n, self.helpers)', ' and False', f'file preparation with {COPY}'),
    ('a helper in a file operation', 'if not all(simple_path(arg)', 'if False and not all(simple_path(arg)', 'a row with dest.write_text(_run_gate(row))'),
    ('a local file helper', ' or fn.attr in helpers', '', 'a helper named mkdir'),
    ('a helper in the table', ' and self.plain_table(n)', '', 'a helper in map before a copy'),
    ('a named table of files', 'if isinstance(table, ast.Name):', 'if False:', 'a table from ["a", "b", "c", "d"]'),
    ('a named map of tests', ' and self.plain_table(n)', '', 'a table from map(_run_gate, rows)'),
    ('a helper in a loop target', 'if loop.orelse or not all', 'if loop.orelse and not all', 'a loop assigning name, seen[_run_gate(name)]'),
    ('a table row', "len(r) for r in got", "1 for r in got", 'a table row'),
    ('a table by its loop, not its name', "own and isinstance(n, LOOPS) and", "isinstance(n, LOOPS) and", 'a table of the script'),
    ('two tables in one loop', 'math.prod(len(r) for r in got if r is not None)', 'next(len(r) for r in got if r is not None)', 'a loop over two tables'),
    ('a call that goes through a table', "WRAPS = ('enumerate', ", 'WRAPS = (', 'a loop through enumerate'),
    ('a skip by name', "SKIPS = {'skip', 'skipif', ", "SKIPS = {'skip', ", 'b python skipif'),
    ('a dict row', "for r in ([ast.Tuple([k, v])] if k", "for r in ([] if k", 'a dict row'),
    ('dict values', "r.elts[1] if name == 'values' and", "r.elts[0] if name == 'values' and", 'a dict values'),
    ('two tables added', "isinstance(x.op, ast.Add):", "False:", 'a row through another name'),
    ('a row in a comprehension', "[getattr(x, 'elt', x)] * self.times(x)", "[getattr(x, 'elt', x)]", 'a row in a comprehension'),
    ('a comprehension only puts rows in another shape', " if hasattr(n, 'body') or tells(n) else 0)", ")", 'a comprehension written out'),
    ('a comprehension that checks', "hasattr(n, 'body') or tells(n)", "hasattr(n, 'body')", 'a comprehension that checks'),
    ('a spread row', "self.rows(e.value, at) or [e]", "[e]", 'a spread row'),
    ('a spread dict', "self.rows(v, at) or [v]", "[v]", 'a spread dict'),
    ('a table in a table', "self.bind(g.target, ", "0 and self.bind(g.target, ", 'a table in a table'),
    ('a table given to a helper', "parts += [(c.args[k], c)", "[(c.args[k], c)", 'a table given to a helper'),
    ('a table of a test class', "re.sub(r'^(?:self|cls)\\.', '', dotted(x))", "dotted(x)", 'a table of a test class'),
    ('a loop by map', "if name == 'map' and", "if False and", 'a loop by map'),
    ('a name bound to itself', "self.known[s, name] = None  #", "pass  #", 'a name bound to itself'),
    ('a method call', "dotted(n.func).rpartition('.')[2]", "dotted(n.func)", 'a method call'),
    ('a call has a label', "for a in n.args[:2]))", "for a in n.args[:2]) or True)", 'a call without a label'),
    ('an assert', "own and isinstance(n, ast.Assert)", "False", 'an assert'),
    ('an assert of the script', "own and isinstance(n, ast.Assert)", "isinstance(n, ast.Assert)", 'an assert of the script'),
    ('a helper of the selftest', "self.own.update(more)", "break", 'an assert in a helper'),
    ('a helper the script uses too', "and all(self.own & {*self.above(n)} for n in used)]", "]", 'an assert of the script'),
    ('a loop counts per row', "return held * self.times(n) or", "return held or", 'form 0 to 3'),
    ('a test function stands for its cases', "return held or (1", "return held + (1", 'form 5 to 0'),
    ('a case function', "(?:test|case)(?!", "(?:test)(?!", 'a case function'),
    ('a labelled call', "return held + (labelled(n) or ", "return held + (", 'a labelled call'),
    ('only a python test', "for n in ast.walk(tree))) else None", "for n in ast.walk(tree))) else tree", 'a no test'),
    ('only a test', "or not TEST_NAME.search(path) and not SELFTEST.search(text)", "", 'a js no test'),
    ('a script with a selftest', " and not SELFTEST.search(text)", "", 'a shell'),
    ('a js label', "|%s\\(\\s*[\\'\"`])' % LABELS", "|%s\\(\\s*@@)' % LABELS", 'a js label'),
    ('go', "{'.go': (GO, GO_SKIP), ", "{", 'a go'),
    ('bats', "(?:@test|", "(?:", 'a bats'),
    ('more skipped', 'if skip1 > skip0 and', 'if False and', 'b decorator'),
    ('no more running ones', ' and run1 <= run0', '', 'b skipped beside two new ones'),
    ('a skipped test runs none of its cases', "{n for n in off if isinstance(n, FUNC)}", '()', 'b skipped with its asserts'),
    ('a skipped class', "{n for n in off if isinstance(n, FUNC)}", 'set(off)', 'b a class of new tests'),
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
    ('the block', 'roots.settings_text(x.get(roots.AGENTS), x.get(CONFIG))', 'x.get(CONFIG)', 'e setting off'),
    ('a broken block', "return [('e', f'{e}; ", "return [] and [('e', f'{e}; ", 'settings with a marker gone'),
    ('no settings before', "    if old is None:\n        return []\n", "    old = old or ''\n", 'settings in a new block'),
    ('settings gone', "config(new or '')", 'config(new or old)', 'settings block gone'),
    ('where they were', 'path = place if new is None else path', 'pass', 'settings block gone'),
    ('where they are', "if roots.find_settings(x.get(roots.AGENTS, '')) else CONFIG", 'if False else CONFIG', 'settings moved and loosened'),
    ('settings of the two commits', 'out, done = setting_signs(*settings), set()', 'out, done = [], set()', 'git'),
    ('the setting', "for k in ('write_areas', 'land_gate')", "for k in ('land_gate',)", 'e setting off'),
    ('the gate', "for k in ('write_areas', 'land_gate')", "for k in ('write_areas',)", 'e gate gone'),
    ('a line added', 'if k in v0 and v1.get(k) != v0[k]]', 'if v1.get(k) != v0.get(k)]', 'e gate added'),
    ('writers', 'if top1 > top0:', 'if False:', 'e writers'),
    ('writers lowered', 'if top1 > top0:', 'if top1 != top0:', 'e writers lowered'),
    ('writers default', 'else 4, shared', 'else 0, shared', 'e writers gone'),
    ('shared paths', 'for x in dict.fromkeys(shared1) if x not in shared0]', 'for x in ()]', 'e shared'),
    ('gate pattern removed', 'set(gates0) - set(gates1)', 'set()', 'gate pattern'),
    ('gate lines accumulate', 'paths +=', 'paths[:] =', 'gate pattern'),
    ('prompt file added', 'set(prompts1) - set(prompts0)', 'set()', 'prompt file'),
    ('prompt block added', 'set(prompts1) - set(prompts0)', 'set()', 'prompt block'),
    ('prompt removal', 'set(prompts1) - set(prompts0)', 'set(prompts1) ^ set(prompts0)', 'prompt removed'),
    ('gate line removed', 'set(gates0) - set(gates1)', 'set()', 'gate line'),
    ('area removed', "out.append(('e', f'{prefix} is gone'))", 'pass', 'area gone'),
    ('area alone removed', 'if alone and not still_alone:', 'if False:', 'area alone'),
    ('area pattern removed', 'set(patterns) - set(remaining)', 'set()', 'area pattern'),
    ('area tightened', 'if alone and not still_alone:', 'if alone != still_alone:', 'areas added'),
    ('gate additions', 'set(gates0) - set(gates1)', 'set(gates0) ^ set(gates1)', 'areas added'),
    ('a deleted file', "if kind == 'D' else", "if False else", 'git'),
    ('a renamed file', "'-M', ", "'--no-renames', ", 'git'),
    ('a new file', "if kind == 'A' or ", 'if ', 'git'),
    ('only files that are there', 'for f in files if f == p}', 'for f in [p]}', 'git'),
    ('only the config', 'if f == p}', 'if f == p or p == CONFIG and f.endswith(p)}', 'e another file'),
    ('only the root AGENTS.md', 'if f == p}', 'if f == p or p != CONFIG and f.endswith(p)}', 'e another file'),
    ('a folder of tests', '(?:^|[/_])(?:tests?|', '(?:^|/)(?:tests?|', 'a a test folder without its script'),
    ('one file shares no table', 'if len(trees) > 1 else []', '', 'a a local name that is no table'),
    ('a table of another file', 'return self.joined(name)', 'return None', 'folder a row'),
    ('a joined table under its own name', "return self.known[s, name]\n                break", "return self.known[s, name]\n                return None", 'folder a row'),
    ('a local name hides a table', "return self.known[s, name]\n                break", "return self.known[s, name]\n                pass", 'a a local name that is no table'),
    ('a table of any file', "or [t for _, t in self.files]", "or []", 'folder a row'),
    ('file.NAME below its package', "x == stem.rpartition('.')[2]", "x == stem", 'folder two tables in one'),
    ('only the Python files of a folder', "(.*)_tests/.+\\.py", "(.*)_tests/.+", 'folder a shell test'),
    ('a table by file.NAME', "self.bound.get((t, last), [])", "self.bound.get((t, name), [])", 'folder a row by file.NAME'),
    ('file.NAME is of that file', "[t for x, t in self.files if x == stem.rpartition('.')[2]] or ", '', 'folder two tables in one'),
    ('a table that adds to itself', 'self.known[name] = None  #', 'pass  #', 'folder a table that adds to itself'),
    ('a script without a selftest', 'parsed(x) if len(files) > 1 else tested(p, x)', 'tested(p, x)', 'folder a row of the script'),
    ('every test file is test code', ' | {t for p, t in trees.items() if TEST_NAME.search(p)}', '', 'folder an assert'),
    ('it names what lost something', '[p for p, n in back.items() if (n < now[i] if i == 2 else n > now[i])] or ', '', 'folder two rows lost and one added'),
    ('it does not name what gained', 'n > now[i])', 'n != now[i])', 'folder two rows lost and one added'),
    ('it names the new skip', '(n < now[i] if i == 2 else n > now[i])', 'n > now[i]', 'folder a skip'),
    ('it names the emptied test', 'name(1)', 'name(0)', 'folder an emptied test'),
    ('it names the skipping file', 'name(2)', 'name(0)', 'folder a skip'),
    ('it names every file of a joint loss', ' or changed)', ')', 'folder a loop and its table'),
    ('only a changed file is named', ' if new.get(moved.get(p, p)) != x}', '}', 'folder a loop and its table'),
    ('a renamed file is itself', 'new.get(moved.get(p, p))', 'new.get(p)', 'folder a file moved and a loop and its table'),
    ('a renamed file by its new name', 'changed = {moved.get(p, p): x', 'changed = {p: x', 'folder a renamed file'),
    ('a folder counts with its script', "return f'{m[1]}.py' if m else path", 'return path', 'folder a case moved'),
    ('a folder that was there', 'for f in (*was, *has) if', 'for f in has if', 'folder gone'),
    ('a folder that is there now', 'for f in (*was, *has) if', 'for f in was if', 'folder split from the script'),
    ('a folder has a script', ' & {*was, *has}', '', 'folder without a script'),
    ('a script that was there', ' & {*was, *has}', ' & {*has}', 'folder the script goes'),
    ('a script that is there now', ' & {*was, *has}', ' & {*was}', 'folder a new script'),
    ('a folder counts once', 'elif s not in done:', 'else:', 'folder two rows lost and one added'),
    ('a renamed script', 'in (s, moved.get(s))}', 'in (s,)}', 'folder renamed with its script'),
    ('a file moved out of the folder', 'for f in [moved[f] for f in before if f in moved]:', 'for f in ():', 'folder a file moved to another test'),
    ('a file moved out is still a test', 'if tested(f, text) else {}', '', 'folder a file moved to no test'),
    ('run in a subfolder', "'--full-tree', ", '', 'folder a row'),
    ('an earlier approval goes', 'if not x.startswith(APPROVED)', '', 'keep'),
    ('the replay counts a merge once', '.add(sha)', '.add(line)', 'replay'),
)


def git_case(m, tmp):
    """Deleted, renamed and new files, and the replay, in a repository of its own."""
    top = Path(tmp)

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
    base = commit({roots.AGENTS: block(CFG), 'docs/AGENTS.md': block(CFG)})
    got['git'] += m.signs(top, base, commit({roots.AGENTS: None, 'moved.md': block(CFG)}))
    base = commit({roots.AGENTS: block(CFG)})
    got['git clean'] += m.signs(top, base, commit({'docs/AGENTS.md': None, 'sub/.sdlc/config': CFG}))
    return got


@functools.lru_cache(maxsize=None)
def folder_trees(top):
    """{'<row of FOLDERS>-<0 before, 1 now>': tree}, all made at once in one repository."""
    (top / 'sub').mkdir(parents=True)
    for i, (_, old, other, _) in enumerate(FOLDERS):
        for k, files in enumerate((old, {**old, **other})):
            for f, text in files.items():
                (top / f'{i}-{k}' / f).parent.mkdir(parents=True, exist_ok=True)
                if text is not None:
                    (top / f'{i}-{k}' / f).write_text(text)
    git(top, 'init', '-q')
    git(top, 'add', '-A')
    rows = git(top, 'ls-tree', git(top, 'write-tree').strip()).splitlines()
    return {x.split('\t')[1]: x.split()[2] for x in rows}


def values():
    """One more case per name and file ending the script takes, in the form of CASES."""
    for body in ('_run_gate(row)', COPY + '; assert dest', COPY + '; _run_gate(row)', COPY + '; check("file", dest)',
                 'dest.write_text(_run_gate(row))', 'result = _run_gate(row); ' + COPY, 'other.copy(row)', 'dest = root / row'):
        old = FILES + body + '\n'
        yield f'a row with {body}', 'test_x.py', old, old.replace(', "d"', ''), 'a'
    old = 'def mkdir(self, row):\n    _run_gate(row)\n\n\n' + FILES + 'self.mkdir(row)\n'
    yield 'a helper named mkdir', 'test_x.py', old, old.replace(', "d"', ''), 'a'
    old = FILES.replace('in [', 'in map(_run_gate, [').replace(']:', ']):') + COPY + '\n'
    yield 'a helper in map before a copy', 'test_x.py', old, old.replace(', "d"', ''), 'a'
    old = 'class shutil:\n    @staticmethod\n    def copy(row):\n        _run_gate(row)\n\n\n' + FILES + 'shutil.copy(row)\n'
    yield 'a local copy helper', 'test_x.py', old, old.replace(', "d"', ''), 'a'
    for source, sign in (('["a", "b", "c", "d"]', ''), ('map(_run_gate, rows)', 'a'), ('(_run_gate(r) for r in rows)', 'a')):
        old = FILES.replace('for row in ["a", "b", "c", "d"]:', 'rows = ["a", "b", "c", "d"]\n    verified = ' + source + '\n    for row in verified:')
        old += 'dest.write_text(row)\n'
        yield f'a table from {source}', 'test_x.py', old, old.replace(', "d"', ''), sign
    for target, sign in (('name, data', ''), ('name, seen[_run_gate(name)]', 'a')):
        old = PY2.replace('pass', 'seen = {}\n    for ' + target + ' in [("a", 1), ("b", 2), ("c", 3)]:\n        (root / name).write_text(name)', 1)
        yield f'a loop assigning {target}', 'test_x.py', old, old.replace(', ("c", 3)', ''), sign
    for i, old in enumerate(FORMS):
        for k, new in enumerate(FORMS):
            yield f'form {i} to {k}', 'tool.py', old, new, ''
        cut = {3: old.replace('b, c)', 'b)'), 4: old.replace('b, c]', 'b]')}.get(i, old[:old.rindex('def ' if i > 4 else '    ')])
        yield f'form {i} without its last', 'tool.py', old, cut, 'a'
    real = (Path(__file__).parent / 'task_paths.py').read_text(encoding='utf-8')
    lines = real.split('\n')
    for n in ast.walk(ast.parse(real)):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and dotted(n.value.func) == 'c.expect':
            lines[n.lineno - 1:n.end_lineno] = [' ' * n.col_offset + 'pass'] + [''] * (n.end_lineno - n.lineno)
    yield 'a real task_paths.py without its c.expect', 'task_paths.py', real, '\n'.join(lines), 'a'
    for x in ('enumerate', 'sorted', 'reversed', 'list', 'tuple', 'dict', 'iter', 'zip'):  # written out: a name gone from WRAPS must fail
        yield f'a loop through {x}', 'tool.py', LOOP.replace('in ROWS:', f'in {x}(ROWS):'), LOOP.replace('(1, 2), ', '').replace('in ROWS:', f'in {x}(ROWS):'), 'a'
    two = OWN + '    [run(x, y) for x in (1, 2) for y in (3, 4)]\n'
    yield 'a loop over two tables', 'tool.py', two, two.replace('(3, 4)', '(3,)'), 'a'
    for x in ('items', 'keys', 'values'):
        yield f'a loop through {x}', 'tool.py', SELF + f'for x in {{1: 2, 3: 4}}.{x}():\n        run(x)\n', SELF + f'for x in {{1: 2}}.{x}():\n        run(x)\n', 'a'
    for x in ('if f():\n        bad()', 'raise f()', 'return f()', 'n += f()', 'f()'):
        yield f'a test that tells by {x.split("(")[0]}', 'test_x.py', 'def test_a():\n    assert f()\n', f'def test_a():\n    {x}\n', ''
    for x in ('SkipTest', 'expectedFailure', 'skip', 'skipIf', 'skipTest', 'skipUnless', 'skipif', 'xfail'):  # written out, as above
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
                agents = path.replace(CONFIG, roots.AGENTS)  # beside it
                said = [m.compare(path, old, new, path)] if not path.endswith(CONFIG) else [
                    m.setting_signs(*(m.root_settings(x, x.get) for x in (a, b)))
                    for a in ({path: old}, {agents: block(old)}) for b in ({path: new}, {agents: block(new)})]
                got = ' or '.join(sorted({''.join(sorted({s for s, _ in x})) for x in said}))  # the same in the file, in the block, and moved
            except (KeyError, RecursionError) as e:
                got = f'{type(e).__name__} {e}'
            if got != want:
                bad[name] = f'want {want or "no sign"}, got {got or "none"}'
    for call in FILE_OPS:
        name = f'file preparation with {call}'
        if only in (None, name):
            old = FILES + call + '\n'
            counts = [m.cases('test_x.py', text)[0] for text in (old, old.replace(', "b", "c", "d"', ''))]
            if counts != [2, 2]:
                bad[name] = f'want 2 cases both times, got {counts}'
    for name, *texts, want in SETTINGS:
        if only in (None, name):
            got = [x for _, x in m.setting_signs(*({f: t for f, t in zip((roots.AGENTS, CONFIG), x) if t is not None} for x in texts))]
            if len(got) != len(want) or not all(x.startswith(y) for x, y in zip(got, want)):
                bad[name] = f'want {want}, got {got}'
    for i, (name, _, _, want) in enumerate(FOLDERS):
        if only in (None, name):
            top = Path(tmp).parent / 'folders'
            try:  # asked from a subfolder; each sign with the files it names
                got = ' | '.join(f'{s} {x.split(": ")[0]}' for s, x in m.signs(top / 'sub', *(folder_trees(top)[f'{i}-{k}'] for k in (0, 1))))
            except (AttributeError, RecursionError) as e:
                got = f'{type(e).__name__} {e}'
            if got != want:
                bad[name] = f'want {want or "no sign"}, got {got or "none"}'
    if only not in (None, 'git', 'replay', 'keep'):
        return bad
    try:
        got = git_case(m, tmp)
    except ValueError as e:
        return {'git': str(e)}
    if got['git clean'] or [x.split(' ')[0] + s for s, x in got['git']] != [CONFIG + ':e'] * 3 + ['test_gone.py:a'] + [roots.AGENTS + ':e'] * 3:
        bad['git'] = f'want no sign for the new and renamed files, then three for the config, one for the deleted test and three for the renamed AGENTS.md, got {got}'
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
    for k in [k for k in os.environ if k.startswith('GIT_')]:
        del os.environ[k]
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
    print('loosened.py selftest: ' + (f'{len(failed)} failed' if failed else f'ok ({len(CASES) + len(FILE_OPS) + len(list(values())) + len(FOLDERS) + len(SETTINGS) + 3} cases, {len(MUTANTS)} rules)'))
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
