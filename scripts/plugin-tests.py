#!/usr/bin/env python3
"""The test commands of the plugins that have no gate of their own, as jobs of check.sh (T-1350).

Usage:
  plugin-tests.py check               fail on a test script that nothing starts, and on a mistake in a list
  plugin-tests.py run <name>          run one command in its folder
  plugin-tests.py queue <dir> <n>     write each command as a job file for check_pool.py, numbered after <n>; print how many
  plugin-tests.py selftest

Two kinds of list hold the commands, in one format:
  scripts/plugin-tests.json                            the commands of this repository, slowest first
  plugins/<plugin>/skills/<skill>/plugin-tests.json    a skill's own commands; no other file changes for them

  tests         [{"name": the job, "dir": its folder, "run": [the command, word by word],
                  "files": [the files and folders it reads], "starts": [test scripts the command starts itself]}]
                Paths are relative to "dir". In a skill's list "dir" is the skill folder and is left out, and "files"
                may be left out for the whole folder. "starts" is optional.
  not_started   {test script: the reason that no job starts it}
  check_sh      [{"job": a job of check.sh, "tests": [the test scripts it starts]}], in scripts/plugin-tests.json only
Paths of not_started and check_sh are relative to the repository, or to the skill folder in a skill's list.

What counts as a test script, in the plugins context, dev-tools, brand-design, rsi and code-projects:
  - a script named test.*, test_*, test-*, *.test.*, *_test.*, *.spec.*, *_proof.* or *-selftest.*, a check.mjs (a skill's own
    check), or a verify.mjs or verify-*.mjs (a browser check);
  - a script that takes the word selftest as an argument: its code holds "selftest" or "--selftest" in quotes, or --selftest.
A script ends in .py, .sh, .mjs, .cjs, .js, .ts or .tsx. A file in a folder named fixtures is data and never counts.

What counts as started: "run" names the script (for one that takes selftest, with that word too), or has a pattern that
matches it (`scripts/*.test.mjs`; `**/` is any folder), or ends in `-m unittest discover -s <folder>` and the script is a
test*.py right in that folder, or "starts" names it. Any other form counts as not started.
"""
import fnmatch
import glob
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGINS = ('context', 'dev-tools', 'brand-design', 'rsi', 'code-projects')
LIST = 'scripts/plugin-tests.json'
SCRIPT = 'scripts/plugin-tests.py'
PICTURES = 'product-metadata-pictures-if-pillow'
SKILL_LIST = 'plugin-tests.json'
CHECK_SH = 'plugins/sdlc/scripts/check.sh'
SUFFIX = r'\.(?:py|sh|mjs|cjs|js|ts|tsx)'
TEST_NAME = re.compile(r'(?:test(?:[-_.].+)?|.+[-_.](?:test|spec|proof|selftest))' + SUFFIX + r'|check\.mjs|verify(?:-.+)?\.mjs')
SELFTEST = re.compile(r'''["'](?:--)?self-?test["']|--self-?test\b''')
JOB = re.compile(r'\bjob (?:fast|full) (\S+) ')


def words(value):
    return isinstance(value, list) and bool(value) and all(isinstance(v, str) and v for v in value)


def matches(pattern, path):
    """A path pattern: `*` stays in one folder, `**/` is any number of folders."""
    parts = [{'**/': '(?:.*/)?', '*': '[^/]*'}.get(p) or re.escape(p) for p in re.split(r'(\*\*/|\*)', pattern)]
    return re.fullmatch(''.join(parts), path) is not None


def read_list(root, rel):
    """(tests, {script: reason}, check_sh rows, errors) of one list; the paths come back relative to the repository."""
    own = rel != LIST
    home = posixpath.dirname(rel) if own else ''
    tests, left, rows, errors = [], {}, [], []

    def at(folder, path):
        return posixpath.normpath(posixpath.join(folder, path))

    def bad(what):
        errors.append(f'{rel}: {what}')

    try:
        with open(os.path.join(root, rel), encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        bad(f'cannot be read: {exc}')
        return tests, left, rows, errors
    known = {'tests', 'not_started'} | (set() if own else {'check_sh'})
    if not isinstance(data, dict) or set(data) - known:
        bad(f'must be an object with {", ".join(sorted(known))} and nothing else')
        return tests, left, rows, errors
    entries, reasons, by_check_sh = data.get('tests', []), data.get('not_started', {}), data.get('check_sh', [])
    if not (isinstance(entries, list) and isinstance(reasons, dict) and isinstance(by_check_sh, list)):
        bad('tests and check_sh are lists, not_started is an object')
        return tests, left, rows, errors
    if not entries and not reasons:
        bad('names no test')
    for entry in entries:
        entry = dict({'dir': '.', 'files': ['.']} if own else {}, **entry) if isinstance(entry, dict) else {}
        name = entry.get('name')
        if not isinstance(name, str) or not re.fullmatch(r'[\w.-]+', name):
            bad(f'a test needs a name of letters, digits, `.`, `_` and `-`: {name!r}')
        elif set(entry) - {'name', 'dir', 'run', 'files', 'starts'} or (own and entry['dir'] != '.'):
            bad(f'{name}: only name, run, files, starts{"" if own else " and dir"} are allowed')
        elif not (words([entry.get('dir')]) and words(entry.get('run')) and words(entry.get('files'))
                  and words(entry.get('starts', ['none']))):
            bad(f'{name}: dir is a folder; run, files and starts are lists of words that are not empty')
        else:
            folder = at(home, entry['dir'])
            tests.append({'name': name, 'list': rel, 'dir': folder, 'run': entry['run'],
                          'files': [at(folder, f) for f in entry['files']],
                          'starts': [at(folder, f) for f in entry.get('starts', [])]})
    for path, reason in reasons.items():
        if not isinstance(reason, str) or not reason.strip():
            bad(f'{path}: not_started needs a reason')
        left[at(home, path)] = rel
    for row in by_check_sh:
        if not (isinstance(row, dict) and words([row.get('job')]) and words(row.get('tests'))):
            bad(f'check_sh needs a job and its tests: {row}')
        else:
            rows.append(row)
    return tests, left, rows, errors


def load(root):
    """read_list for the repository's list and every skill's list, joined."""
    lists = sorted(p.replace(os.sep, '/') for p in glob.glob(os.path.join(glob.escape(root), 'plugins/*/skills/*', SKILL_LIST)))
    tests, left, rows, errors = read_list(root, LIST)
    for path in lists:
        more = read_list(root, posixpath.relpath(path, root.replace(os.sep, '/')))
        tests += more[0]
        left.update(more[1])
        errors += more[3]
    return tests, left, rows, errors


def test_scripts(root):
    """{path: True when only its selftest argument makes it a test} for every test script of PLUGINS."""
    listed = subprocess.run(['git', '-C', root, 'ls-files', '-co', '--exclude-standard', '-z', '--',
                             *('plugins/' + p for p in PLUGINS)], stdout=subprocess.PIPE, check=True).stdout
    found = {}
    for path in sorted(set(os.fsdecode(listed).split('\0')) - {''}):
        folders, base = path.split('/')[:-1], posixpath.basename(path)
        if 'fixtures' in folders or not re.search(SUFFIX + '$', base) or not os.path.isfile(os.path.join(root, path)):
            continue
        if TEST_NAME.fullmatch(base):
            found[path] = False
        else:
            with open(os.path.join(root, path), encoding='utf-8', errors='replace') as fh:
                if SELFTEST.search(fh.read()):
                    found[path] = True
    return found


def starts(test, path, takes_selftest=False):
    """Does this command start the test script at path? The forms are in the module text."""
    if path in test['starts']:
        return True
    run, rel = test['run'], posixpath.relpath(path, test['dir'])
    if run[-5:-1] == ['-m', 'unittest', 'discover', '-s']:
        return (posixpath.dirname(rel) or '.') == run[-1] and fnmatch.fnmatchcase(posixpath.basename(rel), 'test*.py')
    if takes_selftest and not {'selftest', '--selftest', 'self-test', '--self-test'} & set(run):
        return False
    return any(matches(word, rel) for word in run[1:])


def check(root):
    tests, left, rows, errors = load(root)
    with open(os.path.join(root, CHECK_SH), encoding='utf-8') as fh:
        jobs = JOB.findall(fh.read())
    seen = set(jobs)
    found = test_scripts(root)
    started = set()
    for test in tests:
        where = f'{test["list"]}: {test["name"]}'
        if test['name'] in seen:
            errors.append(f'{where}: another job has this name')
        seen.add(test['name'])
        errors += [f'{where}: no such file: {f}' for f in test['files'] if not os.path.exists(os.path.join(root, f))]
        errors += [f'{where}: starts names no test script: {f}' for f in test['starts'] if f not in found]
        if not any(starts(test, path) for path in found):
            errors.append(f'{where}: the command names no test script')
        started |= {path for path, takes_selftest in found.items() if starts(test, path, takes_selftest)}
    for row in rows:
        if row['job'] not in jobs:
            errors.append(f'{LIST}: check.sh has no job {row["job"]}')
        for pattern in row['tests']:
            hits = {path for path in found if matches(pattern, path)}
            if not hits:
                errors.append(f'{LIST}: {row["job"]}: no test script matches {pattern}')
            started |= hits
    errors += [f'{rel}: not_started names no test script: {path}' for path, rel in left.items() if path not in found]
    errors += [f'{path}: no job starts this test script. Add its command to {LIST} or to a {SKILL_LIST} in the skill folder, '
               'or name it under not_started with the reason' for path in found if path not in started and path not in left]
    return errors


def names(root):
    return [test['name'] for test in load(root)[0]]


def pick(root, paths):
    """The jobs that changed paths start: check_select.py asks this for check.sh --changed and --rerun."""
    tests = load(root)[0]
    if {LIST, SCRIPT} & set(paths):
        return {test['name'] for test in tests} | {'plugin-tests'}
    chosen = set()
    for path in paths:
        chosen |= {test['name'] for test in tests
                   if starts(test, path) or any(f == path or path.startswith(f + '/') for f in test['files'])}
        # Any script of these plugins can become, or stop being, a test script.
        if posixpath.basename(path) == SKILL_LIST or (
                re.search(SUFFIX + '$', path) and path.startswith(tuple(f'plugins/{p}/' for p in PLUGINS))):
            chosen.add('plugin-tests')
    return chosen


def queue(root, folder, number):
    tests = load(root)[0]  # a mistake in a list is red in the check job
    for i, test in enumerate(tests, number + 1):
        with open(os.path.join(folder, f'{i:03d}'), 'wb') as fh:
            for field in (test['name'], 'python3', os.path.join(root, SCRIPT), 'run', test['name']):
                fh.write(os.fsencode(field) + b'\0')
    print(len(tests))
    return 0


def pictures(command, paths):
    """An explicit interpreter must actually run the suite, even where discovery would skip it."""
    probe = 'import platform, PIL; print("Python", platform.python_version(), "with Pillow", PIL.__version__)'
    failed = False
    for python in paths.split(os.pathsep):
        try:
            if not os.path.isabs(python):
                raise ValueError('expected a full path')
            version = subprocess.check_output([python, '-B', '-c', probe], text=True).strip()
            if not re.fullmatch(r'Python [0-9][\w.+-]* with Pillow [0-9][\w.+-]*', version):
                raise ValueError('could not read Python and Pillow versions')
            print(f'picture tests: {version}', flush=True)
            result = subprocess.run([python, *command[1:]], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, errors='replace')
            print(result.stdout, end='', flush=True)
            result.check_returncode()
            if re.search(r'^NOT RUN:', result.stdout, re.M):
                raise ValueError('requested picture tests were skipped')
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f'picture tests failed for {python!r}: {exc}', file=sys.stderr)
            failed = True
    return int(failed)


def run(root, name):
    for test in load(root)[0]:
        if test['name'] == name:
            os.chdir(os.path.join(root, test['dir']))
            if name == PICTURES and 'PICTURE_PYTHONS' in os.environ:
                return pictures(test['run'], os.environ['PICTURE_PYTHONS'])
            print('+ cd %s && %s' % (test['dir'], ' '.join(test['run'])), flush=True)
            os.execvp(test['run'][0], test['run'])
    print(f'plugin-tests.py: no test command {name}', file=sys.stderr)
    return 2


def selftest():
    failed = []

    def expect(name, ok, got=None):
        print(f'{"ok" if ok else "FAIL"}: {name}' + ('' if ok else f' (got {got})'))
        if not ok:
            failed.append(name)

    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.realpath(tmp)

        def put(rel, text):
            path = os.path.join(root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(text if isinstance(text, str) else json.dumps(text))

        def drop(rel):
            os.remove(os.path.join(root, rel))

        def red(name, needle, count=1):
            errors = check(root)
            expect(name, len(errors) == count and all(needle in e for e in errors), errors)

        def green(name):
            errors = check(root)
            expect(name, errors == [], errors)

        tool = {'name': 'tool', 'dir': 'plugins/rsi', 'run': ['python3', 'scripts/tool.py', 'selftest'],
                'files': ['scripts/tool.py', 'data']}
        suite = {'name': 'suite', 'dir': 'plugins/context/skills/a', 'files': ['.', '../b/peer.py'],
                 'run': ['python3', '-B', '-m', 'unittest', 'discover', '-s', 'tests']}
        node = {'name': 'node', 'dir': 'plugins/dev-tools/skills/n', 'run': ['node', '--test', 'scripts/*.test.mjs'],
                'files': ['scripts']}
        good = {'tests': [tool, suite, node],
                'not_started': {'plugins/dev-tools/skills/n/scripts/verify.mjs': 'needs a browser'},
                'check_sh': [{'job': 'gateway', 'tests': ['plugins/dev-tools/skills/g/**/*.test.ts']}]}

        def repo_list(**changes):
            put(LIST, dict(good, **changes))

        subprocess.run(['git', 'init', '-q', root], check=True)
        put('.gitignore', '__pycache__/\n')
        put(CHECK_SH, 'job() { :; }\njob full slow x\nif true; then job fast gateway bash; fi\n')
        put('plugins/rsi/scripts/tool.py', 'import sys\nif sys.argv[1:] == ["selftest"]:\n    sys.exit(0)\n')
        put('plugins/rsi/data/d.json', '{}')
        put('plugins/context/skills/a/tests/test_a.py', 'import unittest\n')
        put('plugins/context/skills/b/peer.py', '')
        put('plugins/dev-tools/skills/n/scripts/n.test.mjs', '')
        put('plugins/dev-tools/skills/n/scripts/verify.mjs', '')
        put('plugins/dev-tools/skills/g/tests/deep/g.test.ts', '')
        repo_list()
        green('every test script is started or has a reason')

        # A new test script in each plugin and of each kind, one at a time: red. What is no test script: green.
        for rel, text in (('plugins/context/skills/a/scripts/test_new.py', ''), ('plugins/dev-tools/skills/n/new.test.mjs', ''),
                          ('plugins/brand-design/scripts/test.py', ''), ('plugins/rsi/hooks/test-new.sh', ''),
                          ('plugins/code-projects/new_test.py', ''), ('plugins/rsi/new.spec.ts', ''),
                          ('plugins/rsi/new_proof.py', ''), ('plugins/rsi/new-selftest.sh', ''), ('plugins/rsi/new.test.tsx', ''),
                          ('plugins/rsi/new.test.js', ''), ('plugins/rsi/new.test.cjs', ''),
                          ('plugins/brand-design/skills/v/scripts/check.mjs', ''), ('plugins/dev-tools/skills/n/verify-popup.mjs', ''),
                          ('plugins/rsi/hooks/new.py', 'if sys.argv[1] == "selftest": pass\n'),
                          ('plugins/rsi/hooks/new.py', "parser.add_argument('--selftest')\n"),
                          ('plugins/rsi/hooks/new.py', "if arg == 'self-test': pass\n"),
                          ('plugins/rsi/hooks/new.sh', 'case $1 in --selftest) ;; esac\n')):
            put(rel, text)
            red(f'red: {rel} {text.strip()}', rel + ': no job starts this test script')
            drop(rel)
        for rel, text in (('plugins/rsi/scripts/check.py', ''), ('plugins/rsi/scripts/testing.py', ''), ('plugins/rsi/latest.py', ''),
                          ('plugins/rsi/test_notes.md', ''), ('plugins/rsi/notes.md', 'run it with "selftest"\n'), ('plugins/rsi/scripts/fixtures/x/test_x.py', ''),
                          ('plugins/rsi/scripts/new.py', '# no selftest here\n'), ('plugins/design/scripts/test_x.py', ''),
                          ('plugins/rsi/__pycache__/test_x.py', '')):
            put(rel, text)
            green(f'green: {rel} is no test script of these plugins')
            drop(rel)

        put('plugins/rsi/test_old.py', '')
        subprocess.run(['git', '-C', root, 'add', '-A'], check=True)
        drop('plugins/rsi/test_old.py')
        green('a test script that git still tracks and that is gone')

        # A later test that a command finds by itself needs no edit (T-1385: context-system/tests/test_trials.py).
        put('plugins/context/skills/a/tests/test_trials.py', '')
        put('plugins/dev-tools/skills/n/scripts/later.test.mjs', '')
        put('plugins/dev-tools/skills/g/later.test.ts', '')
        green('a later test that discover, a pattern or a job of check.sh finds needs no edit')
        for rel in ('plugins/context/skills/a/tests/test_trials.py', 'plugins/dev-tools/skills/n/scripts/later.test.mjs',
                    'plugins/dev-tools/skills/g/later.test.ts'):
            drop(rel)
        for rel in ('plugins/context/skills/a/tests/deep/test_x.py', 'plugins/context/skills/a/tests/x_test.py',
                    'plugins/dev-tools/skills/n/scripts/deep/x.test.mjs'):
            put(rel, '')
            red(f'red: {rel} is outside what the command finds', rel + ': no job starts')
            drop(rel)
        put('plugins/context/skills/a/test_top.py', '')
        repo_list(tests=[tool, suite, node, dict(suite, name='top', run=['python3', '-m', 'unittest', 'discover', '-s', '.'])])
        green('discover -s . finds the tests right in the folder')
        drop('plugins/context/skills/a/test_top.py')

        # Mistakes in a list.
        repo_list(tests=[dict(tool, run=['python3', 'scripts/tool.py', 'acc']), suite, node])
        red('a script that takes selftest is not started without that word', 'plugins/rsi/scripts/tool.py: no job starts')
        repo_list(tests=good['tests'] + [dict(tool, name='odd', run=['python3', 'scripts/other.py', 'selftest'])])
        red('a command that names no test script', 'odd: the command names no test script')
        put('plugins/rsi/scripts/_t/test_in.py', '')
        repo_list(tests=[dict(tool, starts=['scripts/_t/test_in.py']), suite, node])
        green('starts names a test that the command starts itself')
        drop('plugins/rsi/scripts/_t/test_in.py')
        red('starts names a file that is gone', 'starts names no test script: plugins/rsi/scripts/_t/test_in.py')
        repo_list(tests=[dict(tool, files=['scripts/gone.py']), suite, node])
        red('files names a file that is gone', 'tool: no such file: plugins/rsi/scripts/gone.py')
        repo_list(tests=[tool, suite, node, dict(tool)])
        red('two commands with one name', 'tool: another job has this name')
        repo_list(tests=[dict(tool, name='slow'), suite, node])
        red('the name of a job of check.sh', 'slow: another job has this name')
        repo_list(not_started=dict(good['not_started'], **{'plugins/rsi/test_gone.py': 'x'}))
        red('a reason for a script that is gone', 'not_started names no test script: plugins/rsi/test_gone.py')
        for reason in ('', '  ', None):
            repo_list(not_started={'plugins/dev-tools/skills/n/scripts/verify.mjs': reason})
            red(f'the reason {reason!r}', 'not_started needs a reason')
        repo_list(check_sh=[{'job': 'gone', 'tests': ['plugins/dev-tools/skills/g/**/*.test.ts']}])
        red('a job that check.sh does not have', 'check.sh has no job gone')
        repo_list(check_sh=good['check_sh'] + [{'job': 'gateway', 'tests': ['plugins/rsi/*.test.ts']}])
        red('a check_sh pattern without a test', 'gateway: no test script matches plugins/rsi/*.test.ts')
        for row in ('gateway', {'tests': ['x']}, {'job': 'gateway'}):
            repo_list(check_sh=good['check_sh'] + [row])
            red(f'the check_sh row {row}', 'check_sh needs a job and its tests')
        for name in (None, '', 'a b', 'a/b', 7):
            repo_list(tests=good['tests'] + [dict(tool, name=name)])
            red(f'the name {name!r}', 'a test needs a name')
        repo_list(tests=good['tests'] + ['tool'])
        red('a test that is no object', 'a test needs a name')
        for change in ({'dir': None}, {'dir': ''}, {'run': None}, {'run': []}, {'run': 'make test'}, {'run': ['make', 7]}, {'run': ['make', '']},
                       {'files': None}, {'files': []}, {'starts': []}):
            repo_list(tests=good['tests'] + [dict(tool, name='odd', **change)])
            red(f'a test with {change}', 'odd: dir is a folder; run, files and starts are lists')
        repo_list(tests=good['tests'] + [dict(tool, name='odd', file=['x'])])
        red('an unknown key in a test', 'odd: only name, run, files, starts and dir are allowed')
        repo_list(test=[])
        errors = check(root)
        expect('an unknown key in the list', any('and nothing else' in e for e in errors), errors)
        for part in ({'tests': {}}, {'not_started': []}, {'check_sh': {}}):
            repo_list(**part)
            errors = check(root)
            expect(f'a list with {part}', any('tests and check_sh are lists' in e for e in errors), errors)
        drop(LIST)
        errors = check(root)
        expect('no list', any('cannot be read' in e for e in errors), errors)
        repo_list()

        # A skill's own list: no other file changes.
        own, home = 'plugins/dev-tools/skills/planted/plugin-tests.json', 'plugins/dev-tools/skills/planted/'
        put(home + 'scripts/planted.py', 'import sys\nsys.exit(0)\n')
        put(home + 'scripts/test_planted.py', 'import subprocess, sys\nsys.exit(subprocess.call([sys.executable, "scripts/planted.py"]))\n')
        put(home + 'scripts/verify.mjs', '')
        red('a planted skill without a list', home, 2)
        mine = {'tests': [{'name': 'planted', 'run': ['python3', 'scripts/test_planted.py']}],
                'not_started': {'scripts/verify.mjs': 'needs a browser'}}
        put(own, mine)
        green('a planted skill with its own list')
        for text, needle in (('', 'cannot be read'), ('{', 'cannot be read'), ('{}', 'names no test'), ('[]', 'and nothing else'),
                             ({'tests': []}, 'names no test'), (dict(mine, check_sh=[]), 'and nothing else'),
                             ({'tests': [dict(mine['tests'][0], dir='..')]}, 'planted: only name, run, files, starts are allowed')):
            put(own, text)
            errors = check(root)
            expect(f'a skill list with {text!r}', any(e.startswith(own) and needle in e for e in errors), errors)
            expect(f'a skill list with {text!r} keeps the other jobs', names(root) == ['tool', 'suite', 'node'], names(root))
        put(own, {'not_started': {'scripts/verify.mjs': 'needs a browser', 'scripts/test_planted.py': 'needs a key'}})
        green('a skill list with reasons only')
        put(own, mine)

        with open(os.path.abspath(__file__), encoding='utf-8') as fh:
            put(SCRIPT, fh.read())

        def runs(name, **env):
            settings = os.environ.copy()
            settings.pop('PICTURE_PYTHONS', None)
            done = subprocess.run([sys.executable, os.path.join(root, SCRIPT), 'run', name], cwd='/', stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, universal_newlines=True, env={**settings, **env})
            return done.returncode, done.stdout

        expect('run: the command runs in its folder', runs('planted')[0] == 0, runs('planted'))
        put(home + 'scripts/planted.py', 'import sys\nsys.exit(3)\n')
        expect('run: a fault in the tested script is red', runs('planted')[0] == 3, runs('planted'))
        expect('run: an unknown name is red', runs('nothing') == (2, 'plugin-tests.py: no test command nothing\n'), runs('nothing'))
        jobs = os.path.join(root, 'jobs')
        os.makedirs(jobs)
        queue(root, jobs, 7)
        with open(os.path.join(jobs, '011'), 'rb') as fh:
            last = fh.read().decode()
        expect('queue: one job file for each command, numbered after the last', sorted(os.listdir(jobs)) == ['008', '009', '010', '011']
               and last == '\0'.join(['planted', 'python3', os.path.join(root, 'scripts/plugin-tests.py'), 'run', 'planted', '']), last)

        # What a changed path starts.
        for path, want in (('plugins/rsi/scripts/tool.py', {'tool', 'plugin-tests'}), ('plugins/rsi/data/d.json', {'tool'}),
                           ('plugins/rsi/data/deep/gone.json', {'tool'}), ('plugins/rsi/data-2/d.json', set()),
                           ('plugins/context/skills/a/SKILL.md', {'suite'}), ('plugins/context/skills/b/peer.py', {'suite', 'plugin-tests'}),
                           ('plugins/context/skills/b/SKILL.md', set()), ('plugins/brand-design/new.py', {'plugin-tests'}),
                           ('plugins/code-projects/new.sh', {'plugin-tests'}), ('plugins/dev-tools/new.ts', {'plugin-tests'}),
                           ('plugins/design/new.py', set()), ('plugins/rsi/README.md', set()), ('README.md', set()),
                           ('docs/test_x.py', set()), (home + 'SKILL.md', {'planted'}), (own, {'planted', 'plugin-tests'}),
                           ('plugins/design/skills/x/plugin-tests.json', {'plugin-tests'}),
                           ('scripts/plugin-tests.json', {'tool', 'suite', 'node', 'planted', 'plugin-tests'}),
                           ('scripts/plugin-tests.py', {'tool', 'suite', 'node', 'planted', 'plugin-tests'})):
            got = pick(root, [path])
            expect(f'a changed {path} starts {sorted(want)}', got == want, sorted(got))
        repo_list(tests=[tool, dict(suite, files=['../b/peer.py']), node])
        got = pick(root, ['plugins/context/skills/a/tests/test_a.py'])
        expect('a changed test starts its job when files leaves it out', got == {'suite', 'plugin-tests'}, sorted(got))

        # Exercise the CLI without asking the host to install Pillow.
        import platform
        import runpy
        import shlex

        put(own, {'tests': [{'name': PICTURES, 'run': ['python3', '-B', 'picture.py']}]})
        put(home + 'picture.py', 'print("NOT RUN: no Pillow")')
        rc, skipped = runs(PICTURES)
        expect('pictures: unset keeps the optional python3 job', rc == 0 and 'python3 -B picture.py' in skipped
               and 'NOT RUN: no Pillow' in skipped, skipped)
        expect('pictures: other jobs ignore the setting', runs('tool', PICTURE_PYTHONS='bad')[0] == 0)
        put(home + 'picture.py', 'import PIL\nprint("suite", PIL.__version__)\n')
        programs = []
        for version in ('11.0', '12.0', None):
            folder = f'python {version}'
            if version:
                put(folder + '/PIL.py', f'__version__ = "{version}"\n')
            put(folder + '/python', '#!/bin/sh\nexport PYTHONPATH="$(dirname "$0")"\n'
                f'exec {shlex.quote(sys.executable)} -S "$@"\n')
            path = os.path.join(root, folder, 'python')
            os.chmod(path, 0o755)
            programs.append(path)
        both = os.pathsep.join(programs[:2])
        rc, output = runs(PICTURES, PICTURE_PYTHONS=both)
        versions = [f'Python {platform.python_version()} with Pillow {v}' for v in ('11.0', '12.0')]
        expect('pictures: each Python runs in order and reports both versions', rc == 0 and output.splitlines() ==
               [f'picture tests: {versions[0]}', 'suite 11.0', f'picture tests: {versions[1]}', 'suite 12.0'], output)
        for bad in ('python3', '', os.path.join(root, 'missing'), programs[-1]):
            rc, error = runs(PICTURES, PICTURE_PYTHONS=os.pathsep.join([bad, programs[0]]))
            expect(f'pictures: {bad!r} fails and the next still runs',
                   rc != 0 and repr(bad) in error and 'suite 11.0' in error and 'NOT RUN:' not in error, error)
        for body in ('print("NOT RUN: unsuitable Pillow")', 'raise SystemExit(1)'):
            put(home + 'picture.py', body)
            rc, error = runs(PICTURES, PICTURE_PYTHONS=programs[0])
            expect(f'pictures: {body} fails a requested run', rc != 0 and programs[0] in error, error)
        expect('pictures: a change still selects the job', PICTURES in pick(root, [home + 'picture.py']))

        # check_select.py also runs this selftest in a miniature checkout without the release tools.
        report = os.path.join(ROOT, 'scripts/fill-release-report.py')
        if os.path.isfile(report):
            local = runpy.run_path(report)['local']
            head = 'a' * 40
            summary = ''.join(f'release report: {row}, 1s, commit {head}\n' for row in (
                'full check ok, 2 jobs, tier full', 'design gate ok, 1 checks',
                'browser suite ok, 1 checks, 1 ran, 0 reused'))
            pool = f'== {PICTURES}: ok\n{output}== other: ok\npicture tests: unrelated\ncheck: 2 jobs ok in 1s\n'
            end = f'release check: full check ok, 2 jobs, 1s, commit {head}\n'
            row = local(pool + end + summary, head)[2]
            expect('report: both version pairs from the picture job only', ', '.join(versions) in row and root not in row, row)
            row = local(pool + end + 'node: v22\nnothing to check\n' + end + summary, head)[2]
            expect('report: a resume without pictures claims no versions', 'Pillow' not in row, row)

    print('plugin-tests selftest: ' + (f'FAIL: {len(failed)} cases' if failed else 'PASS'))
    return 1 if failed else 0


def main(argv):
    if argv == ['check']:
        errors = check(ROOT)
        for error in errors:
            print('FAIL:', error)
        if not errors:
            print(f'PASS: {len(names(ROOT))} test commands; every test script is started or has a reason')
        return 1 if errors else 0
    if len(argv) == 2 and argv[0] == 'run':
        return run(ROOT, argv[1])
    if len(argv) == 3 and argv[0] == 'queue':
        return queue(ROOT, argv[1], int(argv[2]))
    if argv == ['selftest']:
        return selftest()
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
