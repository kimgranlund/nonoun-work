#!/usr/bin/env python3
"""Run all Python jobs with deprecations as errors, using this interpreter.

Run once per supported endpoint. --list prints the inventory. Give job names
for a partial run. No third-party warning exemptions: a dependency warning
can also mean our caller needs changing. As in the plugin gate, install
PyYAML and Pillow with FreeType. Explicit picture runs fail on missing Pillow.
"""
import argparse
import ast
import os
from pathlib import Path
import re
import runpy
import shlex
import site
import subprocess
import sys
import tempfile
import venv
import warnings

ROOT = Path(__file__).resolve().parents[1]
SDLC = ROOT / 'plugins/sdlc'
CATEGORIES = (DeprecationWarning, PendingDeprecationWarning, FutureWarning)


def inventory():
    # Keep the shard arguments, fixture paths and working directories of the gates.
    check = (SDLC / 'scripts/check.sh').read_text()
    for name, command in re.findall(r'\bjob (?:fast|full) (\S+) python3 ([^;\n]+)', check):
        yield name, ROOT, [word.replace('$root', str(SDLC)) for word in shlex.split(command)]

    registry = runpy.run_path(str(ROOT / 'scripts/plugin-tests.py'))
    errors = registry['check'](str(ROOT))
    if errors:
        raise SystemExit('\n'.join(errors))
    for test in registry['load'](str(ROOT))[0]:
        if test['run'][0] == 'python3':
            yield test['name'], ROOT, ['scripts/plugin-tests.py', 'run', test['name']]

    design = (ROOT / 'scripts/check-design.sh').read_text()
    for skill, folder, command in re.findall(r'^([^|\n]+)\|([^|\n]+)\|python3 (.+)$', design, re.M):
        cwd = ROOT if skill == '@repo' else ROOT / 'plugins/design/skills' / skill
        yield f'design-{skill}-{shlex.split(command)[-1]}', cwd / folder, shlex.split(command)


def jobs():
    result = {}
    covered = set()
    for name, cwd, args in inventory():
        if name in result:
            raise SystemExit(f'duplicate job: {name}')
        result[name] = cwd, args
        covered.update((cwd / arg).resolve() for arg in args if arg.endswith('.py'))
    # Repository unit tests can exist before they enter check.sh.
    for path in sorted((ROOT / 'scripts').glob('*.py')):
        if re.fullmatch(r'test(?:[_-].+)?\.py|.+_test\.py', path.name) and path not in covered:
            result[path.stem] = ROOT, ['-B', str(path)]
    return result


def source_paths():
    files = subprocess.check_output(['git', 'ls-files', '-co', '--exclude-standard', '-z',
                                     '--', 'plugins/*.py', 'scripts/*.py'], cwd=ROOT)
    return sorted(set(os.fsdecode(files).split('\0')) - {''})


LIMITS = {'split': (2, 'maxsplit'), 'sub': (3, 'count'), 'subn': (3, 'count')}


def needs_walk(source):
    # A whole-tree walk is expensive. Skip only calls we can parse directly
    # and prove safe. Fall back to the whole file for any ambiguous match.
    # Parenthesized expressions allow comments on either side of the dot.
    gap = rb'(?:[)\s\\]|#[^\n]*\n)*'
    for match in re.finditer(rb'\bre' + gap + rb'\.' + gap + rb'(split|subn?)\b', source):
        limit, _ = LIMITS[match[1].decode()]
        start = match.start()
        for close in re.compile(rb'\)').finditer(source, start, start + 512):
            try:
                call = ast.parse(source[start:close.end()], mode='eval').body
            except SyntaxError:
                continue
            if not isinstance(call, ast.Call) or len(call.args) > limit:
                return True
            break
        else:
            return True
    return False


def outdated_calls(path, source):
    if not needs_walk(source):
        return
    for node in ast.walk(ast.parse(source, filename=path)):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        owner, name = node.func.value, node.func.attr
        if isinstance(owner, ast.Name) and owner.id == 're' and name in LIMITS:
            limit, keyword = LIMITS[name]
            if len(node.args) > limit:
                yield f'{path}:{node.lineno}: pass {keyword} and flags by name to re.{name}'


def check_calls():
    for source, expected in (
        (b"re.split('a,b', text, 1)", True),
        (b"result = (re  # use split\n          .split('x', 'xx', 1))", True),
        (b"result = (re.  # use split\n          split('x', 'xx', 1))", True),
        (b"@decorate((re.split)('a,b', text, 1))\ndef sample(): pass", True),
        (b"re.sub('a', '', text, 2)", True),
        (b"re.subn('a', '', text, 2)", True),
        (b"re.split('a,b', text, maxsplit=1)", False),
        (b"re.sub('a', '', text, count=2)", False),
    ):
        if any(outdated_calls('control.py', source)) != expected:
            raise SystemExit(f'positional argument control failed: {source!r}')
    errors = [error for path in source_paths()
              for error in outdated_calls(path, (ROOT / path).read_bytes())]
    if errors:
        raise SystemExit('\n'.join(errors))


def sources():
    # Bytecode caches can hide compile-time warnings (e.g. invalid escapes).
    paths = source_paths()
    with warnings.catch_warnings():
        for category in (*CATEGORIES, SyntaxWarning):
            warnings.simplefilter('error', category)
        for path in paths:
            compile((ROOT / path).read_bytes(), path, 'exec')
    print(f'Compiled {len(paths)} sources', flush=True)


def environment(folder):
    # -I and -E ignore PYTHONWARNINGS, including in nested sys.executable
    # calls. Use the same Python with a temporary site hook, never edit an
    # installed interpreter. No pip, downloads or package copies.
    venv.EnvBuilder(system_site_packages=True, symlinks=True).create(folder)
    python = folder / 'bin/python3'
    lib = Path(subprocess.check_output([python, '-c', 'import site; print(site.getsitepackages()[0])'],
                                       text=True).strip())
    if folder not in lib.parents:
        raise SystemExit('expected a temporary site-packages directory')
    options = ['error::' + category.__name__ for category in CATEGORIES]
    hook = ['import sys, warnings', f'sys.warnoptions.extend({options!r})']
    hook.extend(f'warnings.simplefilter("error", {category.__name__})' for category in CATEGORIES)
    # Include dependencies of a caller already running in a virtual environment.
    extra = site.getsitepackages() if sys.prefix != sys.base_prefix else []
    (lib / 'warnings_check.pth').write_text('\n'.join([*extra, '; '.join(hook), '']))
    return dict(os.environ, PATH=str(python.parent) + os.pathsep + os.environ['PATH'],
                PYTHONWARNINGS=','.join(options), PICTURE_PYTHONS=str(python))


def selftest(env):
    for flags in ([], ['-E'], ['-I']):
        for category in CATEGORIES:
            probe = f'import warnings; warnings.warn("planted", {category.__name__})'
            result = subprocess.run(['python3', *flags, '-c', probe], env=env, capture_output=True, text=True)
            if result.returncode != 1 or f'{category.__name__}: planted' not in result.stderr:
                raise SystemExit(f'warning control failed {flags}: {result.stderr}')
    print('Warning controls passed, including -I and -E', flush=True)


def checked_environment(tmp):
    env = environment(Path(tmp).resolve() / 'env')
    selftest(env)
    return env


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--quick', action='store_true', help='run warning controls and check re calls only')
    parser.add_argument('--list', action='store_true')
    parser.add_argument('names', nargs='*', help='job names or selftest (default: all)')
    args = parser.parse_args()
    if args.quick:
        if args.names or args.list:
            parser.error('use --quick alone')
        check_calls()
        with tempfile.TemporaryDirectory() as tmp:
            # Exercise a linked temporary directory even on hosts without one.
            link = Path(tmp) / 'link'
            link.symlink_to(Path(tmp).absolute(), target_is_directory=True)
            env = checked_environment(link)
            if Path(env['PICTURE_PYTHONS']).parents[2] != Path(tmp).resolve():
                raise SystemExit('expected a resolved temporary directory')
        return 0
    tests = jobs()
    print(f'Python {sys.version.split()[0]}, {len(tests)} jobs, no third-party warning exemptions')
    if args.list:
        for name, (cwd, command) in tests.items():
            print(name, cwd.relative_to(ROOT), 'python3', shlex.join(command))
        return 0
    unknown = set(args.names) - tests.keys() - {'selftest'}
    if unknown:
        parser.error(f'unknown jobs: {sorted(unknown)}')
    sources()
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        env = checked_environment(tmp)
        for name in args.names or tests:
            if name == 'selftest':
                continue
            cwd, command = tests[name]
            print(f'== {name}', flush=True)
            if subprocess.run(['python3', *command], cwd=cwd, env=env).returncode:
                failed.append(name)
    print('Partial run' if args.names else 'Full run', 'failed jobs:', failed)
    return int(bool(failed))


if __name__ == '__main__':
    sys.exit(main())
