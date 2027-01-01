#!/usr/bin/env python3
"""Check a trusted working tree in a disposable copy before handing it over."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tokenize

ROOT = Path(__file__).resolve().parents[1]
DOCS = 'python3 plugins/sdlc/scripts/docs_check.py --base '
SKILLS = 'plugins/design/skills/'
PEERS = 'node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs'
BROWSER_LIST = 'bash scripts/check-design-browser.sh --list'
# Timings in plugins/design/AGENTS.md, Checks. The @repo stub suite is outside
# this command's scope, as are the rows that launch Chrome with no arguments.
SLOW = {('ui-colors', 'node scripts/check.mjs'),
        ('ui-frameworks', 'python3 scripts/verify-kit.py commands')}
CHROME = {'node scripts/check-emit-browser.mjs', 'node scripts/check-narrow-panel.mjs',
          'node scripts/check-review-patterns.mjs'}


TEMP_KEYS = ('TMPDIR', 'TEMP', 'TMP')


def temp_root():
    # tempfile.gettempdir() probes candidates by creating a file. Screen them
    # first, including symlinks, and give Git and the checks the same safe path.
    for candidate in [os.getenv(key) for key in TEMP_KEYS] + ['/tmp', '/var/tmp']:
        if candidate:
            folder = Path(candidate).resolve()
            if (not folder.is_relative_to(ROOT) and folder.is_dir()
                    and os.access(folder, os.W_OK | os.X_OK)):
                return folder
    raise ValueError('set TMPDIR to a writable folder outside the checkout')


def environment():
    # A calling hook can export a worktree or index which overrides cwd.
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(dict.fromkeys(TEMP_KEYS, str(temp_root())))
    return env


def git(root, *args):
    return subprocess.check_output(['git', '--no-optional-locks', *args], cwd=root, env=environment())


def paths(root, *args):
    return {os.fsdecode(p) for p in git(root, *args).split(b'\0') if p}


def snapshot(root, dest):
    # Keep HEAD and history for changelog.py. Copy the actual bytes and modes,
    # including new files, without hard links to the builder's working files.
    git(root, 'clone', '-q', '--shared', '--no-checkout', str(root), str(dest))
    git(dest, 'read-tree', 'HEAD')
    for name in paths(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard'):
        src = root / name
        if src.is_symlink() or not src.resolve().is_relative_to(root):
            raise ValueError(f'cannot isolate link: {name}')
        if src.is_file():
            target = dest / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, target)
    git(dest, 'add', '-A')


@dataclass(frozen=True)
class Check:
    command: str
    repair: str
    folder: str = '.'
    slow: bool = False
    sources: tuple = ()
    mac: bool = False

    def display(self):
        if self.folder == '.':
            command = self.command
        else:
            command = f'(cd {shlex.quote(self.folder)} && {self.command})'
        return ('Mac simulation: ' if self.mac else '') + command


def needs_unittest(path):
    """A comment or fixture mentioning __main__ does not start the tests."""
    try:
        body = ast.parse(path.read_bytes(), filename=str(path)).body
    except SyntaxError:
        return False  # The syntax check and direct execution report the error.
    imported = False
    for node in body:
        if isinstance(node, ast.Import):
            imported |= any(alias.name == 'unittest' for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported |= node.module == 'unittest'
        if isinstance(node, ast.If) and ast.unparse(node.test) in (
                "__name__ == '__main__'", "'__main__' == __name__"):
            statements = node.body
        else:
            statements = [node]
        for statement in statements:
            if (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Call)
                    and ast.unparse(statement.value.func) == 'unittest.main'):
                return False
    return imported


def mac_tests(root, sources):
    for name in sources:
        path = Path(name)
        if (path.parts[0] not in ('scripts', 'plugins')
                or not {'scripts', 'tests'}.intersection(path.parts[:-1])
                or {'fixtures', 'templates'}.intersection(path.parts[:-1])
                or not re.fullmatch(r'test(?:[-_].*)?|.+_test', path.stem)):
            continue
        # Some unittest files have no main block. Run just that module, without
        # discovering its neighbours. Other tests are executable examples.
        if needs_unittest(root / path):
            command = 'python3 -m unittest ' + shlex.quote(path.name)
            folder = str(path.parent)
        else:
            command = 'python3 ' + shlex.quote(name)
            folder = '.'
        yield Check(command, 'check the test under the simulated Mac settings', folder, mac=True)


def select(root, changed, base='HEAD'):
    if not changed:
        return
    sources = tuple(sorted(p for p in changed if p.lower().endswith('.py') and (root / p).is_file()))
    if sources:
        yield Check(f'{shlex.quote(python_reader())} -I -S scripts/check-handover.py --python-syntax',
                    'use syntax supported by Python 3.9', sources=sources)
        if sys.platform.startswith('linux'):
            yield from mac_tests(root, sources)
    # Packaging looks for conflict markers across the entire tree.
    yield Check('python3 scripts/check-packaging.py',
                'fix the named file; shorten oversized guides by moving detail into references/')
    # Any deleted file can break a document link. --no-renames includes the old name too.
    if any(p.lower().endswith('.md') or p.startswith(('docs/', '.sdlc/')) or
           p == 'plugins/sdlc/scripts/docs_check.py' or not (root / p).is_file() for p in changed):
        yield Check(DOCS + base, 'correct the named document or link')
    if any('/changelog.d/' in '/' + p or Path(p).name in ('CHANGELOG.md', 'changelog.py') for p in changed):
        yield Check('python3 plugins/sdlc/scripts/changelog.py check', 'correct the named changelog entry')
    if any(p.startswith('plugins/sdlc/') for p in changed):
        # 26s idle, over a third of the quick timeout (T-1577).
        yield Check('python3 plugins/sdlc/scripts/check.py plugins/sdlc',
                    'fix the reported rule violations and keep selftest tables out of normal functions.',
                    slow=True)
    if 'plugins/sdlc/scripts/onboard.py' in changed:
        yield Check('python3 plugins/sdlc/scripts/onboard.py selftest --gate legacy-bytes '
                    '--gate legacy-docs-contract --gate legacy-hint',
                    'restore the frozen 1.0.21 ROOT_AGENTS_TEMPLATE and edit WORK_RECORDS '
                    'for typed projects only. Keep LEGACY_BYTES unchanged')
    spelling = json.loads((root / 'scripts/spelling.json').read_text())
    prefixes = tuple(folder + '/' for folder in spelling['roots'])
    if changed & {'scripts/check_spelling.py', 'scripts/spelling.json'} or any(
            p.startswith(prefixes) for p in changed):
        yield Check('python3 scripts/check_spelling.py', 'apply the suggested spellings')
    skills = {p[len(SKILLS):].split('/')[0] for p in changed if p.startswith(SKILLS)}
    if skills or any(p.startswith(('plugins/dev-tools/skills/chrome-extension/',
                                   'plugins/dev-tools/skills/browser-extension-verify/')) for p in changed):
        yield Check(PEERS + ' --check', PEERS)
    if skills or 'scripts/check-design-browser.sh' in changed:
        yield Check(BROWSER_LIST, 'classify each named helper in scripts/check-design-browser.sh')
    if not skills:
        return
    if 'ui-colors' in skills:
        yield Check('python3 scripts/check-handover.py --request-keys',
                    'add the missing row to plugins/design/skills/ui-colors/references/system.md under Request keys')
    # Read the gate's headless commands as data. Never run the gate or evaluate shell code.
    source = (root / 'scripts/check-design.sh').read_text()
    table = re.search(r"^CHECKS='([^']+)'$", source, re.M)
    if not table:
        raise ValueError('cannot read CHECKS in scripts/check-design.sh')
    for row in table[1].splitlines():
        skill, folder, command = row.split('|')
        if skill in skills and command not in CHROME and not skill.startswith('@'):
            if Path(folder).is_absolute() or '..' in Path(folder).parts:
                raise ValueError(f'unsafe check directory for {skill}: {folder}')
            yield Check(command, 'correct the reported mismatch and rerun',
                        str(Path(SKILLS, skill, folder)), (skill, command) in SLOW)


def python_reader():
    if sys.version_info[:2] == (3, 9):
        return sys.executable
    candidates = [shutil.which('python3.9'), shutil.which('python3')]
    if sys.platform == 'darwin':
        candidates.append('/usr/bin/python3')
    probe = 'import sys; sys.exit(sys.version_info[:2] != (3, 9))'
    for candidate in filter(None, candidates):
        try:
            if os.path.samefile(candidate, sys.executable):
                continue
            if not subprocess.run([candidate, '-I', '-S', '-c', probe], timeout=5).returncode:
                return candidate
        except (OSError, subprocess.TimeoutExpired):
            continue
    return sys.executable


def check_subscripts(source, tree):
    # feature_version accepts previous[key := value]. Parentheses make it
    # legal on 3.9, but the AST drops them. Inspect the final brackets only.
    for node in ast.walk(tree):
        if not isinstance(node, ast.Subscript):
            continue
        elements = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
        if not any(isinstance(item, ast.NamedExpr) for item in elements):
            continue
        segment = ast.get_source_segment(source, node)
        depth = 0
        for token in reversed(list(tokenize.generate_tokens(io.StringIO(segment).readline))):
            if token.string in (']', ')', '}'):
                depth += 1
            elif token.string in ('[', '(', '{'):
                depth -= 1
                if not depth:
                    break
            elif depth == 1 and token.string == ':=':
                line = node.lineno + token.start[0] - 1
                raise SyntaxError('parenthesize := in a subscript', (None, line, None, None))


def fallback_syntax(source, name):
    try:
        tree = ast.parse(source, name, feature_version=(3, 9))
    except SyntaxError as error:
        # The grammar can point past a block, even at the next statement.
        # Find the first offending keyword in source order on the host AST.
        if error.msg.startswith('Pattern matching'):
            error.lineno = min(node.lineno for node in ast.walk(ast.parse(source, name))
                               if isinstance(node, ast.Match))
        elif error.msg.startswith('Exception groups'):
            error.lineno = min(node.handlers[0].lineno for node in ast.walk(ast.parse(source, name))
                               if isinstance(node, ast.TryStar))
        raise
    check_subscripts(source, tree)


def python_syntax():
    native = sys.version_info[:2] == (3, 9)
    print('Python 3.9 syntax:', 'Python 3.9 compiler' if native else
          'ast.parse feature_version=(3, 9) with subscript check (best effort)')
    failed = False
    for name in json.load(sys.stdin):
        try:
            with tokenize.open(name) as stream:
                source = stream.read()
            if not native:
                fallback_syntax(source, name)
            compile(source, name, 'exec')
        except SyntaxError as error:
            print(f'{name}:{error.lineno or 1}: {error.msg}')
            failed = True
        except ValueError as error:
            print(f'{name}:1: {error}')
            failed = True
    return int(failed)


def request_keys():
    # The key closure case in ui-colors/scripts/check.mjs has no standalone
    # switch. Compare the same KEYS literal and first column without rendering.
    home = ROOT / SKILLS / 'ui-colors'
    source = (home / 'scripts/system.mjs').read_text()
    keys = ast.literal_eval(re.search(r'const KEYS = (\[[^\]]*\])', source)[1])
    section = (home / 'references/system.md').read_text().partition(
        '\n## Request keys')[2].partition('\n## ')[0]
    rows = {key for line in section.splitlines() if line.startswith('| `')
            for key in re.findall(r'`([\w.]+)`', line.split('|')[1])}
    missing = set(keys) - rows
    for key in sorted(missing):
        print(f'request key {key} has no row in system.md')
    return int(bool(missing))


def mac_environment(folder, env):
    """Imitate two observed differences only, inside one disposable folder."""
    if os.pathsep in str(folder):
        raise OSError('Mac simulation needs a temporary folder without the PATH separator')
    home = folder / 'home'
    home.mkdir()
    env.update(HOME=str(home), GIT_ALLOW_PROTOCOL='file')
    tmp = folder / 'tmp'
    tmp.mkdir()
    env.update(dict.fromkeys(TEMP_KEYS, str(tmp)))
    # #1311: Apple's Python writes bytecode under HOME/Library/Caches. A
    # subprocess may set its own HOME, so resolve it at interpreter startup.
    env.pop('PYTHONDONTWRITEBYTECODE', None)
    env.pop('PYTHONPYCACHEPREFIX', None)
    env['PYTHONPATH'] = os.pathsep.join(filter(None, (str(folder), env.get('PYTHONPATH'))))
    (folder / 'sitecustomize.py').write_text("""import os, sys
folder = os.path.dirname(__file__)
home = os.path.realpath(os.environ.get('HOME', ''))
if not sys.dont_write_bytecode:
    if home.startswith(folder + os.sep):
        sys.pycache_prefix = os.path.join(home, 'Library', 'Caches', 'Python')
        if home != os.path.join(folder, 'home'):
            open(os.path.join(folder, 'cache-used'), 'a').close()
    else:
        sys.dont_write_bytecode = True
        open(os.path.join(folder, 'outside-home'), 'a').close()
open(os.path.join(folder, 'startup'), 'a').close()
""")
    # #1313: bare mktemp -d ignores TMPDIR. Keep its output in our own
    # scratch space even if the test fails before it can remove the result.
    real = shutil.which('mktemp')
    if not real:
        raise FileNotFoundError('mktemp')
    wrapper = folder / 'mktemp'
    wrapper.write_text(
        '#!/bin/sh\n'
        'if [ "$#" = 1 ] && [ "$1" = -d ]; then\n'
        f'    : > {shlex.quote(str(folder / "mktemp-used"))}\n'
        f'    set -- -d {shlex.quote(str(folder / "mac.XXXXXXXXXX"))}\n'
        'fi\n'
        f'exec {shlex.quote(real)} "$@"\n')
    wrapper.chmod(0o700)
    env['PATH'] = str(folder) + os.pathsep + env.get('PATH', os.defpath)
    if shutil.which('mktemp', path=env['PATH']) != str(wrapper):
        raise OSError('Mac simulation cannot execute mktemp in the temporary folder')


def run(root, check, slow):
    if check.slow and not slow:
        return 2, 'not checked (slow check, use --slow)'
    env = dict(environment(), PYTHONDONTWRITEBYTECODE='1',
               AGENT_CONTRACTS=str(root / 'plugins/context/skills/agent-contracts'))
    if check.mac:
        try:
            with tempfile.TemporaryDirectory(dir=temp_root()) as tmp:
                folder = Path(tmp)
                mac_environment(folder, env)
                status, message = execute(root, check, slow, env)
                if status != 2 and not (folder / 'startup').exists():
                    return 2, 'not checked (Mac simulation needs Python sitecustomize)'
                if (folder / 'outside-home').exists():
                    return 2, 'not checked (Mac simulation needs HOME inside its temporary folder)'
                if status == 1:
                    if (folder / 'cache-used').exists():
                        message += '. Check for Python bytecode under the new HOME/Library/Caches (#1311)'
                    if (folder / 'mktemp-used').exists():
                        message += '. Use the path printed by mktemp -d, which ignores TMPDIR (#1313)'
                return status, message
        except OSError as error:
            return 2, f'not checked ({error})'
    return execute(root, check, slow, env)


def execute(root, check, slow, env):
    try:
        # Close the pipes without Popen.__exit__ waiting on a child we could not stop.
        child = subprocess.Popen(shlex.split(check.command), cwd=root / check.folder, env=env,
                                 start_new_session=True, stdin=subprocess.PIPE if check.sources else None,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 text=True, errors='replace')
        try:
            output = child.communicate(json.dumps(check.sources) if check.sources else None,
                                       timeout=None if slow else 60)[0]
        except subprocess.TimeoutExpired:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except PermissionError:
                if child.poll() is None:
                    child.kill()
                    child.wait()
                    raise
            child.communicate()
            return 2, 'not checked (timed out at 60s, use --slow)'
        finally:
            child.stdout.close()
            if child.stdin is not None:
                child.stdin.close()
    except OSError as error:
        return 2, f'not checked ({error})'
    skipped = re.search(r'^skip: .+', output, re.M)
    if skipped and not child.returncode:
        return 2, 'not checked (' + skipped[0] + ')'
    if not child.returncode:
        if check.sources:
            return 0, 'ok ' + output.strip()
        if check.command.startswith(DOCS):
            details = [line for line in output.splitlines() if line.startswith('warning ') or ' older warnings' in line]
            return 0, '\n'.join(['ok', *details])
        return 0, 'ok'
    lines = output.strip().splitlines()
    if check.command == BROWSER_LIST:
        lines = [line for line in lines if line.startswith('FAIL')] or lines
    elif not check.sources and len(lines) > 15 and not check.command.startswith(('python3 scripts/check-', PEERS, DOCS)):
        lines = lines[:5] + ['...'] + lines[-10:]
    return 1, f'FAIL {" | ".join(lines)}; repair: {check.repair}'


def report(root, check, slow):
    start = time.monotonic()
    status, message = run(root, check, slow)
    print(f'{time.monotonic() - start:.2f}s {check.display()}  {message}', flush=True)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', nargs='?', default='origin/main')
    parser.add_argument('--slow', action='store_true', help='include slow checks and lift the 60s limit')
    parser.add_argument('--request-keys', action='store_true', help='check only the ui-colors request table')
    parser.add_argument('--python-syntax', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.python_syntax:
        return python_syntax()
    if args.request_keys:
        return request_keys()
    try:
        # The disposable clone need not have the caller's remote refs.
        base = git(ROOT, 'rev-parse', '--verify', '--end-of-options', args.base + '^{commit}').decode().strip()
        changed = paths(ROOT, 'diff', '--name-only', '-z', '--no-renames', base, '--')
        changed |= paths(ROOT, 'ls-files', '-z', '--others', '--exclude-standard')
        try:
            ancestor = git(ROOT, 'merge-base', base, 'HEAD').decode().strip()
        except subprocess.CalledProcessError:
            raise ValueError(f'cannot find a common ancestor of {args.base} and HEAD')
        if ancestor != base:
            print(f'document warning base: common ancestor of {args.base} and HEAD at {ancestor}', flush=True)
        checks = list(select(ROOT, changed, ancestor))
        if any(c.mac for c in checks):
            print('Mac simulation on Linux, no proof for a Mac.', flush=True)
        if not checks:
            print('nothing to check')
            return 0
        with tempfile.TemporaryDirectory(dir=temp_root()) as tmp:
            root = Path(tmp) / 'repo'
            snapshot(ROOT, root)
            with ThreadPoolExecutor(max_workers=4) as pool:
                statuses = list(pool.map(lambda c: report(root, c, args.slow), checks))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f'not checked: {error}')
        statuses = [2]
    print(f'{statuses.count(0)} passed, {statuses.count(1)} failed, {statuses.count(2)} not checked'
          + (', result not complete' if 2 in statuses else ''))
    return max(statuses)


if __name__ == '__main__':
    raise SystemExit(main())
