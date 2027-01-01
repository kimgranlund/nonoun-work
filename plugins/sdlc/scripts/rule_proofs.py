#!/usr/bin/env python3
"""Run a named test after individual rule removals in a disposable source copy.

From the repository root: rule_proofs.py BASE [--seconds 120] [--file PATH ...] [--lines FIRST-LAST] -- COMMAND [ARG ...]
The copy contains tracked and nonignored untracked files. Use a repeatable command with relative paths.
Each removal gets three times the baseline, rounded up to at least two seconds, within the total budget.
A surviving change is a lead to inspect, not proof that a test is missing. No shell is implied.
"""
import argparse
import ast
import difflib
import json
import math
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time


def python_edits(source):
    """Offsets in UTF-8 bytes, as used by ast. Replace one node at a time."""
    starts = [0]
    for line in source.splitlines(True):
        starts.append(starts[-1] + len(line))

    def start(n):
        return starts[n.lineno - 1] + n.col_offset

    def end(n):
        return starts[n.end_lineno - 1] + n.end_col_offset

    def drop(nodes, kind):
        for i, item in enumerate(nodes):
            if i + 1 < len(nodes):
                yield start(item), start(nodes[i + 1]), b'', kind
            elif i:
                yield end(nodes[i - 1]), end(item), b'', kind

    for node in ast.walk(ast.parse(source.decode())):
        if isinstance(node, (ast.If, ast.IfExp, ast.While, ast.Assert)):
            for value in (b'False', b'True') if not isinstance(node, ast.While) else (b'False',):
                yield start(node.test), end(node.test), value, 'condition'
        if isinstance(node, ast.comprehension):
            for test in node.ifs:
                yield start(test), end(test), b'True', 'condition'
        if isinstance(node, ast.BoolOp):
            for omitted in node.values:
                joiner = b' and ' if isinstance(node.op, ast.And) else b' or '
                rest = joiner.join(b'(' + source[start(x):end(x)] + b')' for x in node.values if x is not omitted)
                yield start(node), end(node), b'(' + rest + b')', 'operand'
        if isinstance(node, ast.BinOp):
            for keep in (node.left, node.right):
                yield start(node), end(node), b'(' + source[start(keep):end(keep)] + b')', 'operand'
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            yield start(node), start(node.operand), b'', 'negation'
        if isinstance(node, ast.Call):
            if node.args:
                arg = node.args[0]
                yield start(node), end(node), b'(' + source[start(arg):end(arg)] + b')', 'wrapper'
            if isinstance(node.func, ast.Attribute):
                receiver = node.func.value
                yield start(node), end(node), b'(' + source[start(receiver):end(receiver)] + b')', 'method'
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)) and isinstance(getattr(node, 'ctx', ast.Load()), ast.Load):
            if len(node.elts) == 1:
                empty = b'[]' if isinstance(node, ast.List) else b'()' if isinstance(node, ast.Tuple) else b'set()'
                yield start(node), end(node), empty, 'entry'
            else:
                yield from drop(node.elts, 'entry')


# Node ships Acorn. Convert JavaScript UTF-16 positions to bytes before handing spans to Python.
JS = r"""
const acorn = require('internal/deps/acorn/acorn/dist/acorn');
const src = require('fs').readFileSync(0, 'utf8');
const edits = [];
function emit(a,b,text,kind) {
  edits.push([Buffer.byteLength(src.slice(0,a)), Buffer.byteLength(src.slice(0,b)), text, kind]);
}
function keep(node, child, kind) {
  emit(node.start, node.end, '(' + src.slice(child.start, child.end) + ')', kind);
}
function walk(n) {
  if (!n || !n.type) return;
  if (n.test && ['IfStatement','ConditionalExpression','WhileStatement','DoWhileStatement','ForStatement'].includes(n.type)) {
    emit(n.test.start,n.test.end,'false','condition');
    if (['IfStatement','ConditionalExpression'].includes(n.type)) emit(n.test.start,n.test.end,'true','condition');
  }
  if (n.type === 'LogicalExpression' || n.type === 'BinaryExpression') {
    keep(n,n.left,'operand');
    keep(n,n.right,'operand');
  }
  if (n.type === 'UnaryExpression' && n.operator === '!') keep(n,n.argument,'negation');
  if (n.type === 'CallExpression' && n.arguments.length) keep(n,n.arguments[0],'wrapper');
  if (n.type === 'CallExpression' && n.callee.type === 'MemberExpression') keep(n,n.callee.object,'method');
  if (n.type === 'ArrayExpression') {
    const items = n.elements.filter(Boolean);
    items.forEach((x,i) => {
      const last = i === items.length - 1;
      emit(last && i ? items[i-1].end : x.start,last ? x.end : items[i+1].start,'','entry');
    });
  }
  for (const child of Object.values(n)) Array.isArray(child) ? child.forEach(walk) : walk(child);
}
walk(acorn.parse(src,{ecmaVersion:'latest',sourceType:'module',allowHashBang:true}));
console.log(JSON.stringify(edits));
"""


def javascript_edits(source):
    result = subprocess.run(['node', '--expose-internals', '-e', JS], input=source, stdout=subprocess.PIPE, check=True)
    for start, end, replacement, kind in json.loads(result.stdout):
        yield start, end, replacement.encode(), kind


def removals(path, source, previous):
    lines = source.splitlines()
    changed = set()
    for tag, _, _, i, j in difflib.SequenceMatcher(None, previous.splitlines(), lines, autojunk=False).get_opcodes():
        if tag != 'equal':
            changed.update(range(i + 1, j + 1))
    edits = python_edits if path.suffix == '.py' else javascript_edits
    for a, b, value, kind in dict.fromkeys(edits(source)):
        line = 1 + source.count(b'\n', 0, a)
        if changed.isdisjoint(range(line, line + source.count(b'\n', a, b) + 1)) or source[a:b] == value:
            continue
        yield line, kind, a, b, value


def git(*args):
    return subprocess.check_output(['git', *args])


def snapshot(root, base, files):
    base = git('rev-parse', '--verify', '--end-of-options', base + '^{commit}').decode().strip()
    names = git('ls-files', '-co', '--exclude-standard', '-z').split(b'\0')
    changed = set(git('diff', '--no-renames', '--name-only', '-z', base, '--').split(b'\0'))
    changed.update(git('ls-files', '-o', '--exclude-standard', '-z').split(b'\0'))
    old = set(git('ls-tree', '-rz', '--name-only', base).split(b'\0'))
    for raw in names:
        if not raw:
            continue
        path = Path(os.fsdecode(raw))
        if path.is_symlink() or not path.is_file():
            continue
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
        if raw not in changed or (files and path not in files) or path.suffix not in ('.py', '.js', '.mjs', '.cjs'):
            continue
        source = dest.read_bytes()
        previous = git('show', f'{base}:{path}') if raw in old else b''
        for change in removals(path, source, previous):
            yield path, source, change


def test(root, command, deadline):
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(PWD=str(root), PYTHONDONTWRITEBYTECODE='1')
    # Reap explicitly. Popen.__exit__ would also wait after a denied child kill.
    child = subprocess.Popen(command, cwd=root, env=env, start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        return child.wait(timeout=max(0, deadline - time.monotonic())) == 0
    except subprocess.TimeoutExpired:
        return None
    finally:
        # A command can exit while its helpers still own locks or servers.
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass  # the command was the last member
        except PermissionError:
            if child.poll() is None:
                child.kill()
                child.wait()
                raise
        child.wait()


def removal_limit(baseline_seconds):
    return max(2, math.ceil(3 * baseline_seconds))


def run(args, command):
    with tempfile.TemporaryDirectory(prefix='rule-proofs-') as tmp:
        root = Path(tmp)
        changes = [row for row in snapshot(root, args.base, args.file)
                   if args.lines is None or row[2][0] in args.lines]
        deadline = time.monotonic() + args.seconds
        if args.file and any(f.is_absolute() or '..' in f.parts or not (root / f).is_file() for f in args.file):
            raise ValueError('--file needs a repository-relative source file in the copy')
        started = time.monotonic()
        baseline = test(root, command, deadline)
        if baseline is not True:
            print(f'rule proofs: baseline {"failed" if baseline is False else "timed out"}, {len(changes)} not tried')
            return 2
        limit = removal_limit(time.monotonic() - started)
        done = green = stopped = 0
        for path, source, (line, kind, a, b, value) in changes:
            if time.monotonic() >= deadline:
                break
            target = root / path
            target.write_bytes(source[:a] + value + source[b:])
            start = time.monotonic()
            until = min(deadline, start + limit)
            passed = test(root, command, until)
            target.write_bytes(source)
            if passed is None:
                stopped += 1
                print(f'{path}:{line} {kind}: no result, stopped after {until - start:.3g} seconds', flush=True)
                continue
            done += 1
            if passed:
                green += 1
                snippet = ' '.join(source[a:b].decode().split())
                print(f'green {path}:{line} {kind} {snippet} -> {value.decode() or "(removed)"}', flush=True)
        left = len(changes) - done - stopped
        incomplete = f'{stopped} stopped, ' if stopped else ''
        scope = f' ({args.file[0]}:{args.lines.start}-{args.lines.stop - 1})' if args.lines else ''
        print(f'rule proofs{scope}: {done} tried, {green} stayed green, {incomplete}{left} not tried' + (' (time limit)' if left else ''))
        return 1 if stopped or left else 0


def main(argv):
    if argv == ['selftest']:
        return selftest()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('--seconds', type=float, default=120)
    parser.add_argument('--file', type=Path, action='append')
    parser.add_argument('--lines', metavar='FIRST-LAST', help='only removals starting in this inclusive range of one --file')
    if '--' not in argv or argv[-1] == '--':
        parser.error('supply -- COMMAND [ARG ...]')
    i = argv.index('--')
    args = parser.parse_args(argv[:i])
    if args.lines is not None:
        try:
            first, last = map(int, args.lines.split('-'))
            if len(args.file or []) != 1 or not 1 <= first <= last:
                raise ValueError
        except ValueError:
            parser.error('--lines requires one --file and a positive FIRST-LAST range')
        args.lines = range(first, last + 1)
    if not math.isfinite(args.seconds) or args.seconds <= 0:
        parser.error('--seconds must be positive and finite')
    try:
        if git('rev-parse', '--show-prefix').strip():
            parser.error('run from the repository root')
        return run(args, argv[i + 1:])
    except (OSError, SyntaxError, subprocess.CalledProcessError, ValueError) as exc:
        parser.exit(2, f'rule proofs: {exc}\n')


def selftest():
    """Use the CLI on one tracked edit and one untracked file. Only the marker is covered."""
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        subprocess.run(['git', 'init', '-q'], cwd=repo, check=True)
        py = repo / 'rules.py'
        js = repo / 'rules.js'
        py.write_text('if old: keep()\n', encoding='utf8')
        subprocess.run(['git', 'add', '.'], cwd=repo, check=True)
        subprocess.run(['git', '-c', 'user.name=test', '-c', 'user.email=test@example.org', '-c', 'commit.gpgsign=false',
                        'commit', '-qm', 'base'], cwd=repo, check=True)
        py.write_text('if old: keep()\nif a and b: ok = wrap(x, opts)\nitems = ["é", "marker"]\n', encoding='utf8')
        js.write_text('if (a && b) ok = wrap(x, opts);\nconst items = ["😃", "marker"];\n', encoding='utf8')
        before = [p.read_bytes() for p in (py, js)]
        cmd = [sys.executable, str(Path(__file__).resolve()), 'HEAD']

        def probe(code, *flags):
            return subprocess.run([*cmd, *flags, '--', sys.executable, '-c', code], cwd=repo, capture_output=True, text=True)

        p = probe('from pathlib import Path as P; P("side").touch(); '
                  'assert all("marker" in P(f).read_text(encoding="utf8") for f in ("rules.py", "rules.js"))')
        assert p.returncode == 0, (p.stdout, p.stderr)
        for path, line in [('rules.py', 2), ('rules.js', 1)]:
            for kind in ('condition', 'operand', 'wrapper'):
                assert f'green {path}:{line} {kind} ' in p.stdout, p.stdout
            assert f'green {path}:{line+1} entry ' in p.stdout, p.stdout
        assert 'marker' not in p.stdout and 'rules.py:1' not in p.stdout, p.stdout
        assert not (repo / 'side').exists() and before == [p.read_bytes() for p in (py, js)]
        assert p.stdout.endswith('rule proofs: 14 tried, 12 stayed green, 0 not tried\n'), p.stdout
        p = probe('pass', '--file', 'rules.py', '--lines', '3-3')
        assert p.returncode == 0 and 'rules.py:3-3' in p.stdout and '2 tried, 2 stayed green' in p.stdout, p.stdout
        p = probe('pass', '--file', 'missing.py')
        assert p.returncode == 2 and '--file' in p.stderr
        p = probe('raise SystemExit(1)')
        assert p.returncode == 2 and 'baseline failed, 14 not tried' in p.stdout, p.stdout
        p = probe('import time; time.sleep(5)', '--seconds', '0.05')
        assert p.returncode == 2 and 'timed out, 14 not tried' in p.stdout, p.stdout
        p = probe('from pathlib import Path; import time; time.sleep(0 if "if a and b:" in Path("rules.py").read_text() else 5)',
                  '--file', 'rules.py', '--seconds', '1')
        assert p.returncode == 1 and '1 stopped, 6 not tried (time limit)' in p.stdout, p.stdout
        assert 0 < float(p.stdout.split("stopped after ")[1].split()[0]) <= 1, p.stdout
        # Each helper locks a distinct file outside the copy and reports readiness before
        # its parent can exit. The lock also works on hosts that reap orphans slowly.
        import fcntl

        def released(name):
            with (repo / name).open() as locked:
                until = time.monotonic() + 1
                while True:
                    try:
                        fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        return
                    except BlockingIOError:
                        assert time.monotonic() < until, f'{name}: helper survived'
                        time.sleep(0.01)

        helper = ('import fcntl, signal, sys, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); '
                  'f = open(sys.argv[1], "w"); fcntl.flock(f, fcntl.LOCK_EX); print("ready", flush=True); time.sleep(15)')
        start = f'''from pathlib import Path
import os, signal, subprocess, sys, time
def spawn(name):
    child = subprocess.Popen([sys.executable, "-c", {helper!r}, str(Path({str(repo)!r}) / name)], stdout=subprocess.PIPE)
    assert child.stdout.readline().strip() == b"ready"
'''
        py.write_text('finish = True\nwhile True:\n    if finish: break\nitems = [1, 2]\n', encoding='utf8')
        p = probe(start + '''
import rules
spawn("baseline" if len(rules.items) == 2 else "green" if 2 in rules.items else "red")
assert 2 in rules.items
''', '--file', 'rules.py', '--lines', '4-4')
        assert p.returncode == 0 and '2 tried, 1 stayed green, 0 not tried' in p.stdout, p.stdout
        for name in ('baseline', 'green', 'red'):
            released(name)
        p = probe(start + '''
spawn("interrupted")
os.kill(os.getppid(), signal.SIGINT)
time.sleep(5)
''', '--file', 'rules.py')
        assert p.returncode != 0 and 'KeyboardInterrupt' in p.stderr, p.stderr
        released('interrupted')
        p = probe(start + '''
if "if False:" in Path("rules.py").read_text():
    spawn("stopped")
import rules
assert 2 in rules.items
''', '--file', 'rules.py', '--lines', '3-4', '--seconds', '7')
        assert p.returncode == 1 and 'green rules.py:4 entry' in p.stdout, p.stdout
        assert 'rules.py:3 condition: no result, stopped after 2 seconds' in p.stdout, p.stdout
        assert '3 tried, 2 stayed green, 1 stopped, 0 not tried' in p.stdout, p.stdout
        released('stopped')
        assert removal_limit(0.01) == 2 and removal_limit(1.2) == 4
        py.write_text('if old: keep()\nname = [text.strip(),]\n', encoding='utf8')
        js.write_text('const name = [text.trim()];\n', encoding='utf8')
        p = probe('pass')
        assert p.returncode == 0 and p.stdout.count(' method ') == 2 and p.stdout.count(' entry ') == 2, p.stdout
    print('rule_proofs selftest: PASS')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
