#!/usr/bin/env python3
"""Checks path_mentions.py on a small repository that is built for each run, and on single files.

Run: python3 -B scripts/test_path_mentions.py from the skill folder. Needs git. No network.
Each kind has one mention in the repository. test_each_kind_is_red_alone removes the rules one at a time.
"""
import contextlib
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import path_mentions as pm  # noqa: E402

SCRIPT = os.path.join(HERE, 'path_mentions.py')
for name in [name for name in os.environ if name.startswith('GIT_')]:
    del os.environ[name]
os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@example.com',
                  GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@example.com')

FILES = {
    'src/legacy/report.ts': "import { rows } from './table'\n",
    'src/legacy/table.ts': 'export const rows = []\n',
    'src/legacy/notes.md': 'Notes.\n',
    'src/app.ts': "import { report } from './legacy/report'\n",
    'tools/pack.sh': '#!/bin/sh\ncp src/legacy/table.ts out/\n',
    'AGENTS.md': '# Rules\n\nEdit `src/legacy/notes.md` by hand.\n',
    '.claude/settings.json': '{\n  "permissions": {\n    "deny": [\n      "Edit(src/leg*/**)"\n    ]\n  }\n}\n',
    '.gitignore': '.env\n/build/\n*.tmp\nnode_modules/\n',
    'tsconfig.json': '{\n  "include": ["src/**/*.ts"]\n}\n',
    'CHANGELOG.md': '- `src/legacy/table.ts` is faster\n',
    'README.md': 'See https://github.com/o/r/blob/main/src/legacy/notes.md.\n',
    'docs/words.md': 'This part is legacy.\n',
    'logo.png': 'a\0b src/legacy/notes.md\n',
}
# One mention of every kind in FILES and in the ignored file .env. The names are written out, never read from the script.
KINDS = {
    'file outside Git': '    .env:1  src/legacy/report.ts  -> src/legacy/report.ts',
    'old record': '    CHANGELOG.md:1  src/legacy/table.ts  -> src/legacy/table.ts',
    'public address': '    README.md:1  https://github.com/o/r/blob/main/src/legacy/notes.md  -> src/legacy/notes.md',
    'rule that forbids or ignores': '    .claude/settings.json:4  src/leg*/**  -> src/legacy/notes.md and 2 more',
    'search pattern': '    tsconfig.json:2  src/**/*.ts  -> src/legacy/report.ts and 1 more',
    'text for agents (and people)': '    AGENTS.md:3  src/legacy/notes.md  -> src/legacy/notes.md',
    'import': '    src/app.ts:1  ./legacy/report  -> src/legacy/report.ts',
    'path in settings or scripts': '    tools/pack.sh:2  src/legacy/table.ts  -> src/legacy/table.ts',
}
NOTICED = {
    'file outside Git': 'nothing here.',
    'old record': 'nothing, and nothing has to.',
    'public address': 'nothing here.',
    'rule that forbids or ignores': 'nothing.',
    'search pattern': 'nothing, as a rule.',
    'text for agents (and people)': 'a check of links or paths in these files, if there is one. Otherwise nothing.',
    'import': 'the build, the type check or a test that loads the file.',
    'path in settings or scripts': 'the command or page that uses it, when somebody runs or opens it. Until then nothing.',
}


def put(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as fh:
        fh.write(text.encode())


def git(root, *args):
    return subprocess.run(['git', '-C', root, *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True).stdout.decode().strip()


def commit(root, message='x'):
    git(root, 'add', '-A')
    git(root, 'commit', '-q', '-m', message)
    return git(root, 'rev-parse', 'HEAD')


def run(root, *args):
    """(exit code, output, errors) of the script as a function, so that a test can take a rule away."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = pm.main(['--repo', root, *args])
    return code, out.getvalue(), err.getvalue()


def part(out, title):
    """The rows under one kind."""
    block = out.split('\n' + title + ': ', 1)[1].split('\n\n', 1)[0]
    return block.split('\n')[2:]


def snapshot(root):
    """Every file and folder under root, .git included, with its bytes and its time."""
    state = {}
    for folder, dirs, files in os.walk(root):
        for name in dirs + files:
            path = os.path.join(folder, name)
            info = os.lstat(path)
            data = b''
            if name in files and os.path.isfile(path):
                with open(path, 'rb') as fh:
                    data = fh.read()
            state[path] = info.st_mtime_ns, hashlib.sha256(data).hexdigest()
    return state


# Forms with and without a recognised variable, one file each: {file: (text, the moved path in it)}. A plain search finds all.
FORMS = {
    'dotted.py': ('p = f"{self.root}/src/legacy/table.ts"', 'src/legacy/table.ts'),
    'percent.py': ('p = "%s/src/legacy/table.ts" % root', 'src/legacy/table.ts'),
    'flag.mk': ('cc -Isrc/legacy main.c', 'src/legacy'),
    'curly.md': ('See \u201csrc/legacy/notes.md\u201d.', 'src/legacy/notes.md'),
    'dots.md': ('See \u2026src/legacy/notes.md\u2026', 'src/legacy/notes.md'),
    'named.py': ('p = "%(root)s/src/legacy/table.ts" % names', 'src/legacy/table.ts'),
    'struck.md': ('~~src/legacy/notes.md~~', 'src/legacy/notes.md'),
    'angle.md': ('\u00absrc/legacy/notes.md\u00bb', 'src/legacy/notes.md'),
    'sed.sh': ('sed s+src/legacy+src/new+ x', 'src/legacy'),
    'remote.sh': ('scp host:/srv/app/src/legacy/table.ts .', 'src/legacy/table.ts'),
    'file.txt': ('file:///home/me/src/legacy/table.ts', 'src/legacy/table.ts'),
    'query.txt': ('https://example.com/edit?path=app/src/legacy/table.ts', 'src/legacy/table.ts'),
    'longer.txt': ('src/legacyx/a', 'src/legacy'),
    'digits.yml': (r'files: ^src/legacy/\d+$', 'src/legacy'),
    'sub/.gitignore': ('# src/legacy/table.ts', 'src/legacy/table.ts'),
}


class Repo(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='path-mentions-')
        self.addCleanup(folder.cleanup)
        self.tmp = os.path.realpath(folder.name)
        self.repo = os.path.join(self.tmp, 'repo')
        os.mkdir(self.repo)
        git(self.repo, 'init', '-q', '-b', 'main')
        for name, text in FILES.items():
            put(self.repo, name, text)
        self.head = commit(self.repo)
        put(self.repo, '.env', 'REPORT=src/legacy/report.ts\nTOKEN=secret-value\n')

    def show(self, *args):
        code, out, err = run(self.repo, *args)
        self.assertEqual((code, err), (0, ''))
        return out

    def stops(self, message, *args):
        code, out, err = run(self.repo, *args)
        self.assertEqual((code, out), (2, ''))
        self.assertIn(message, err)

    def others(self, out):
        return out.split('\nWHO ELSE IS THERE', 1)[1].split('\n\nNOT READ', 1)[0]


class Kinds(Repo):
    def test_one_mention_of_every_kind(self):
        out = self.show('src/legacy')
        self.assertEqual(out.split('\n')[0], 'MENTIONS OF src/legacy')
        for title, row in KINDS.items():
            with self.subTest(title):
                rows = part(out, title)
                self.assertIn(row, rows)
                unsure = ', 1 of them not sure' if title == 'text for agents (and people)' else ''
                self.assertIn(f'\n{title}: {len(rows)}{unsure}\n  a break is noticed by: {NOTICED[title]}', out)

    def test_each_kind_is_red_alone(self):
        whole = pm.KINDS
        self.addCleanup(setattr, pm, 'KINDS', whole)
        self.assertEqual([kind[0] for kind in whole], list(KINDS))
        for gone in KINDS:
            with self.subTest(gone):
                pm.KINDS = [kind for kind in whole if kind[0] != gone]
                out = self.show('src/legacy')
                self.assertNotIn(f'\n{gone}: ', out)
                for title, row in KINDS.items():
                    if title != gone:
                        self.assertIn(row, part(out, title))

    def test_a_common_word_is_unsure_and_comes_last(self):
        put(self.repo, 'docs/words.md', 'This part is legacy.\nIt is in src/legacy now.\n')
        rows = part(self.show('src/legacy'), 'text for agents (and people)')
        self.assertEqual(rows, [KINDS['text for agents (and people)'], '    docs/words.md:2  src/legacy  -> src/legacy',
                                '  ? docs/words.md:1  legacy  -> src/legacy  (a common word)'])

    def test_the_output_ends_with_what_was_not_read(self):
        put(self.repo, 'big.json', '"src/legacy" ' * 80000)
        os.remove(os.path.join(self.repo, 'docs/words.md'))
        put(self.repo, 'many.txt', 'a*b*c*d*e*f*g*h\n')
        end = self.show('src/legacy').split('\nNOT READ\n')[1]
        for line in ('  binary files: 1 (logo.png)\n', '  files over 1 MB: 1 (big.json)\n',
                     '  files that are missing or cannot be read: 1 (docs/words.md)\n',
                     '  patterns with more than 6 wildcards: 1 (a*b*c*d*e*f*g*h)\n',
                     '  not listed: 1 places where files of one moved folder name each other without the path from the top.',
                     'Paths that code puts together at run time', 'It is marked `?` when it starts with / or has', 'join(ROOT, "src/old")',
                     'as in join("src", "old"), only the end of a moved path is seen', 'Regular expressions, except', 'only a folder above', 'A folder inside the moved paths',
                     'lead out of their folder', 'Files in other branches, stashes', 'running sessions', '--also does not name.\n'):
            with self.subTest(line):
                self.assertIn(line, end)
        self.assertTrue(end.endswith('everything outside this repository that --also does not name.\n'))

    def test_nothing_that_a_plain_search_finds_is_missing(self):
        for name, (text, _) in FORMS.items():
            put(self.repo, name, text + '\n')
        put(self.repo, 'src/legacy/table.ts', '// src/legacy/table.ts\n')
        put(self.repo, 'words.txt', 'a docstring\nx/docs/words.md\ndocs\n')
        commit(self.repo)
        for root in ('src/legacy', 'src/legacy/table.ts', 'src', 'docs'):
            rows = [line for line in self.show('--limit', '0', root).split('\n') if '  -> ' in line]
            places = {(row[4:].split(':')[0], n) for row in rows for n in row[4:].split(':')[1].split('  ')[0].split(',')}
            grep = {tuple(line.split(':')[:2]) for line in git(self.repo, 'grep', '-I', '-n', '-F', root).split('\n')}
            with self.subTest(root):
                self.assertEqual(grep - places, set())
        out = self.show('--limit', '0', 'src/legacy')
        prefixes = {'dotted.py': '{self.root}', 'percent.py': '%s', 'named.py': '%(root)s'}
        for name, (_, path) in FORMS.items():
            with self.subTest(name):
                if name in prefixes:
                    self.assertIn(f'  ? {name}:1  {prefixes[name]}/{path}  -> {path}  (put together at run time)', out.splitlines())
                    continue
                self.assertRegex(out, rf'(?m)^  \? {name}:1  {path}  -> {path}  \(only a plain search finds it here(, in a longer name or path)?\)$')

    def test_an_empty_note_is_left_out(self):
        git(self.repo, 'rm', '-q', 'logo.png')
        for folder in ('hooks', 'info'):
            shutil.rmtree(os.path.join(self.repo, '.git', folder))
        end = self.show('src/legacy/notes.md').split('\nNOT READ\n')[1]
        self.assertTrue(end.startswith('  Paths that code puts together'), end)

    def test_limit(self):
        for i in range(45):
            put(self.repo, f'a{i:02}.sh', 'cat src/legacy/notes.md\n')
        put(self.repo, 'b.sh', 'cat src/legacy/notes.md\n' * 10)
        commit(self.repo)
        title = 'path in settings or scripts'
        rows = part(self.show('src/legacy'), title)
        self.assertEqual((len(rows), rows[-1]), (41, '    7 more rows not shown: --limit 0 shows all'))
        self.assertEqual(part(self.show('--limit', '2', 'src/legacy'), title)[2:], ['    45 more rows not shown: --limit 0 shows all'])
        for all_rows in ('0', '-1'):
            rows = part(self.show('--limit', all_rows, 'src/legacy'), title)
            self.assertEqual(len(rows), 47)
            self.assertIn('    b.sh:1,2,3,4,5,6,7,8 and 2 more lines  src/legacy/notes.md  -> src/legacy/notes.md', rows)

    def test_it_writes_nothing(self):
        other = os.path.join(self.tmp, 'other')
        git(self.repo, 'worktree', 'add', '-q', '-b', 'lane', other)
        put(other, 'src/legacy/notes.md', 'More.\n')
        put(self.tmp, 'monitor', f'#!/bin/sh\ntouch {self.tmp}/started\n')
        os.chmod(os.path.join(self.tmp, 'monitor'), 0o755)
        git(self.repo, 'config', 'core.fsmonitor', os.path.join(self.tmp, 'monitor'))
        os.utime(os.path.join(self.repo, 'src/app.ts'), (1, 1))  # a plain `git status` would refresh the index for this
        before = snapshot(self.tmp)
        done = subprocess.run([sys.executable, '-B', SCRIPT, '--repo', self.repo, 'src/legacy'], stdout=subprocess.PIPE, cwd=self.repo)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(snapshot(self.tmp), before)
        git(self.repo, 'status')
        self.assertNotEqual(snapshot(self.tmp), before)  # the control: this check sees a refreshed index


class Sources(Repo):
    OUTSIDE = 'file outside Git'

    def test_local_clones_without_fetch(self):
        os.unlink(os.path.join(self.repo, '.env'))  # the ignored fixture is absent in a clone
        git(self.repo, 'config', 'uploadpack.allowFilter', 'true')
        put(self.repo, 'src/legacy/report.ts', 'new contents\n')
        commit(self.repo)
        put(self.repo, 'tools/run.py', 'src/{self.name}/report.ts\n')
        commit(self.repo)
        original = self.show('src/legacy')
        self.assertIn('? tools/run.py:1  src/{self.name}/report.ts  -> src/legacy/report.ts  (put together at run time)', original)
        for option in ('--depth=1', '--filter=blob:none'):
            with self.subTest(option=option):
                folder = os.path.join(self.tmp, option[2:])
                git(self.tmp, 'clone', '-q', option, 'file://' + self.repo, folder)
                if option.startswith('--depth'):
                    self.assertEqual(git(folder, 'rev-parse', '--is-shallow-repository'), 'true')
                else:
                    self.assertIn('\n?', git(folder, 'rev-list', '--objects', '--missing=print', 'HEAD'))
                trace = os.path.join(folder, '.git', 'trace')
                result = subprocess.run([sys.executable, SCRIPT, '--repo', folder, 'src/legacy'],
                                        env=dict(os.environ, GIT_TRACE=trace), capture_output=True, text=True)
                self.assertEqual((result.returncode, result.stderr), (0, ''))
                self.assertEqual(result.stdout.split('\nWHO ELSE IS THERE')[0], original.split('\nWHO ELSE IS THERE')[0])
                with open(trace) as f:
                    self.assertNotIn('git fetch', f.read())

    def test_files_that_git_ignores_or_does_not_know(self):
        name = 'src/legacy/notes.md'
        for path in ('build/deep/out.map', 'node_modules/x.js', 'build/node_modules/x.js', 'build/.venv/x.py', 'build/venv/x.py', 'build/__pycache__/x.txt',
                     'build/copy/keep.txt', 'loose.txt', '.git/hooks/pre-commit', '.git/hooks/x.sample'):
            put(self.repo, path, name + '\n')
        os.makedirs(os.path.join(self.repo, 'build/copy/.git'))
        put(self.repo, '.git/info/exclude', '# src/legacy\nsrc/leg*/\n')
        git(self.repo, 'config', 'core.excludesFile', os.devnull)
        out = self.show('src/legacy')
        rows = part(out, self.OUTSIDE)
        self.assertEqual(sorted(rows), sorted([
            KINDS[self.OUTSIDE], f'    build/deep/out.map:1  {name}  -> {name}', f'    loose.txt:1  {name}  -> {name}',
            f'    {self.repo}/.git/hooks/pre-commit:1  {name}  -> {name}',
            f'  ? {self.repo}/.git/info/exclude:1  src/legacy  -> src/legacy  (only a plain search finds it here)',
            f'    {self.repo}/.git/info/exclude:2  src/leg*/  -> src/legacy']))
        self.assertIn('  folders left out: 6 (build/.venv, build/__pycache__, build/copy, build/node_modules, build/venv and 1 more)\n', out)

    def test_no_more_than_the_path_is_printed(self):
        put(self.repo, '.env', 'A=https://me:secret-value@example.com/src/legacy/notes.md?key=secret-value\nsrc/legacy secret-value\n')
        out = self.show('src/legacy')
        self.assertIn('    .env:1  https://example.com/src/legacy/notes.md  -> src/legacy/notes.md', part(out, self.OUTSIDE))
        self.assertNotIn('secret-value', out)

    def test_also_reads_a_file_and_a_folder_elsewhere(self):
        put(self.tmp, 'cron/daily', f'sh {self.repo}/src/legacy/notes.md\n')
        put(self.tmp, 'one.txt', 'src/legacy/notes.md\n')
        for also in ('cron', 'one.txt'):
            self.assertNotIn(f'{self.tmp}/{also}', self.show('src/legacy'))
        out = self.show('--also', os.path.join(self.tmp, 'cron'), '--also', os.path.join(self.tmp, 'one.txt'), 'src/legacy')
        rows = part(out, self.OUTSIDE)
        self.assertIn(f'    {self.tmp}/cron/daily:1  {self.repo}/src/legacy/notes.md  -> src/legacy/notes.md', rows)
        self.assertIn(f'    {self.tmp}/one.txt:1  src/legacy/notes.md  -> src/legacy/notes.md', rows)
        self.stops('--also /no/such/file: no such file or folder', '--also', '/no/such/file', 'src/legacy')

    def test_a_tracked_file_named_by_also_stays_in_git(self):
        out = self.show('--also', os.path.join(self.repo, 'tools'), 'src/legacy')
        self.assertEqual(part(out, self.OUTSIDE), [KINDS[self.OUTSIDE]])
        done = subprocess.run([sys.executable, '-B', SCRIPT, '--also', 'tools', 'src/legacy'], cwd=self.repo, stdout=subprocess.PIPE)
        self.assertEqual(done.stdout.decode(), out)

    def test_another_repository_in_the_folder(self):
        os.mkdir(os.path.join(self.repo, 'src/legacy/copy'))
        git(os.path.join(self.repo, 'src/legacy/copy'), 'init', '-q')
        put(self.repo, 'use.sh', 'ls / ./ //\n')
        out = self.show('src/legacy')
        self.assertEqual(part(out, self.OUTSIDE), [KINDS[self.OUTSIDE]])
        self.assertIn('  folders left out: 1 (src/legacy/copy)\n', out)

    def test_a_link_counts_by_where_it_points(self):
        os.symlink('../src/legacy/notes.md', os.path.join(self.repo, 'docs/link'))
        git(self.repo, 'add', '-A')
        self.assertIn('    docs/link:1  ../src/legacy/notes.md  -> src/legacy/notes.md',
                      part(self.show('src/legacy'), 'path in settings or scripts'))

    def test_a_link_to_a_folder_is_not_followed(self):
        put(self.tmp, 'far/x.txt', 'src/legacy\n')
        os.symlink(os.path.join(self.tmp, 'far'), os.path.join(self.repo, 'far'))
        self.assertEqual(part(self.show('src/legacy'), self.OUTSIDE), [KINDS[self.OUTSIDE]])

    def test_a_text_in_another_encoding(self):
        with open(os.path.join(self.repo, 'old.txt'), 'wb') as fh:
            fh.write(b'caf\xe9 src/legacy/notes.md\n')
        self.assertIn('    old.txt:1  src/legacy/notes.md  -> src/legacy/notes.md', part(self.show('src/legacy'), self.OUTSIDE))

    def test_a_pipe_does_not_block(self):
        os.mkdir(os.path.join(self.repo, 'build'))
        os.mkfifo(os.path.join(self.repo, 'build/pipe'))
        done = subprocess.run([sys.executable, '-B', SCRIPT, 'src/legacy'], cwd=self.repo, stdout=subprocess.PIPE, timeout=60)
        self.assertIn(b'cannot be read: 1 (build/pipe)', done.stdout)

    def test_a_submodule_is_named_and_not_read(self):
        git(self.repo, 'update-index', '--add', '--cacheinfo', f'160000,{self.head},vendor/lib')
        out = self.show('src/legacy')
        self.assertIn('  submodules: 1 (vendor/lib)\n', out)
        self.assertNotIn('cannot be read', out)

    def test_untracked_and_ignored_files_move_along(self):
        put(self.repo, 'src/legacy/new.ts', '')
        put(self.repo, 'src/legacy/left.tmp', '')
        put(self.repo, 'src/legacy/node_modules/one.js', '')
        put(self.repo, 'src/legacy/copy/.git/two.js', '')
        put(self.repo, 'use.sh', 'cat new.ts left.tmp one.js two.js\n')
        rows = part(self.show('src/legacy'), self.OUTSIDE)
        self.assertIn('    use.sh:1  new.ts  -> src/legacy/new.ts', rows)
        self.assertIn('    use.sh:1  left.tmp  -> src/legacy/left.tmp', rows)
        self.assertEqual([row for row in rows if '.js' in row], [])

    def test_records_of_the_project(self):
        put(self.repo, 'work/7/run.json', '"src/legacy/notes.md"\n')
        commit(self.repo)
        row = '    work/7/run.json:1  src/legacy/notes.md  -> src/legacy/notes.md'
        self.assertIn(row, part(self.show('src/legacy'), 'path in settings or scripts'))
        self.assertIn(row, part(self.show('--records', 'work/**', 'src/legacy'), 'old record'))

    def test_inputs(self):
        for path in ('src/legcay', '.', '..', '../repo', 'src/leg'):
            with self.subTest(path):
                self.stops('no such file or folder in ' + self.repo, path)
        whole = self.show('src/legacy')
        for path in ('src/legacy/', './src/legacy', os.path.join(self.repo, 'src/legacy')):
            with self.subTest(path):
                self.assertEqual(self.show(path), whole)
        link = os.path.join(self.tmp, 'link')
        os.symlink(self.repo, link)
        self.assertEqual(self.show(os.path.join(link, 'src/legacy')), whole)
        self.assertEqual(run(os.path.join(self.repo, 'docs'), 'src/legacy')[1], whole)
        put(self.repo, 'build/x.js', '')
        self.assertIn('    .gitignore:2  /build/  -> build', self.show('build'))  # Git does not know this folder
        shutil.rmtree(os.path.join(self.repo, 'src/legacy'))  # moved already, and Git still tracks it
        self.assertIn(KINDS['import'], part(self.show('src/legacy'), 'import'))
        self.assertIn(KINDS['import'], self.show('src/legacy/report.ts'))

    def test_folders_that_are_no_repository_or_have_no_commit(self):
        empty = os.path.join(self.tmp, 'empty')
        os.mkdir(empty)
        self.assertEqual(run(empty, 'x')[:2], (2, ''))
        git(empty, 'init', '-q')
        put(empty, 'x', '')
        self.assertEqual(run(empty, 'x')[:2], (2, ''))

    def test_names_print_in_any_locale(self):
        put(self.repo, 'docs/caf\u00e9.sh', 'src/legacy/notes.md\n')
        git(self.repo, 'add', '-A')
        done = subprocess.run([sys.executable, '-B', SCRIPT, 'src/legacy'], cwd=self.repo, stdout=subprocess.PIPE,
                              env=dict(os.environ, PYTHONIOENCODING='ascii'))
        self.assertEqual(done.returncode, 0)
        blob = git(self.repo, 'rev-parse', 'HEAD:src/legacy/notes.md').encode()
        subprocess.run(['git', '-C', self.repo, 'update-index', '--index-info'], input=b'100644 ' + blob + b'\tbad\xff.txt\n', check=True)
        odd = subprocess.run([sys.executable, '-B', SCRIPT, 'src/legacy'], cwd=self.repo, stdout=subprocess.PIPE)
        self.assertIn(b'cannot be read: 1 (bad\xff.txt)\n', odd.stdout)
        self.assertRegex(done.stdout.decode(), 'docs/cafe?.{1,2}\\.sh:1  src/legacy/notes.md')


class Others(Repo):
    def setUp(self):
        super().setUp()
        self.lane = os.path.join(self.tmp, 'lane')
        git(self.repo, 'worktree', 'add', '-q', '-b', 'lane', self.lane)
        self.first = os.path.join(self.tmp, 'first.txt')

    def save(self, *paths):
        out = self.show(*(paths or ('src/legacy',)))
        put(self.tmp, 'first.txt', out)
        return out

    def test_nobody_there_is_not_unused(self):
        text = self.others(self.show('src/legacy'))
        self.assertEqual(text, f''', compared with {self.head[:12]}
  worktree {self.head}  edits:none  {self.repo}
      this checkout, on branch main
  Without a change there: 1 worktrees, 2 branches. That does not say that the
  paths are unused or that nobody works there. Ask before you move them.''')

    def test_branches_worktrees_and_changed_files(self):
        git(self.lane, 'mv', 'src/legacy/table.ts', 'src/table.ts')  # a file that leaves the folder still counts
        tip = commit(self.lane)
        put(self.lane, 'src/legacy/new.ts', '')
        put(self.lane, 'elsewhere.txt', '')
        put(self.repo, 'src/legacy/notes.md', 'Mine.\n')
        git(self.repo, 'branch', 'apart', git(self.repo, 'commit-tree', '-m', 'apart', self.head + '^{tree}'))
        git(self.repo, 'update-ref', 'refs/remotes/origin/lane', tip)
        git(self.repo, 'symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/lane')
        git(self.repo, 'worktree', 'add', '-q', '--detach', os.path.join(self.tmp, 'loose'), tip)
        gone = os.path.join(self.tmp, 'gone')
        git(self.repo, 'worktree', 'add', '-q', '-b', 'gone', gone)
        shutil.rmtree(gone)
        out = self.show('src/legacy')
        text = self.others(out)
        for rows in (f'  worktree {self.head}  edits:', f'  {self.repo}\n      this checkout, on branch main\n      not committed: src/legacy/notes.md\n',
                     f'  {self.lane}\n      on branch lane\n      commits touch: src/legacy/table.ts\n      not committed: src/legacy/new.ts\n',
                     f'  worktree {tip}  edits:none  {self.tmp}/loose\n      no branch\n      commits touch: src/legacy/table.ts\n',
                     f'  branch   {tip}  edits:none  lane\n      commits touch: src/legacy/table.ts\n',
                     f'  branch   {tip}  edits:none  origin/lane\n      from a remote, as of the last fetch\n      commits touch: src/legacy/table.ts\n',
                     '  Without a change there: 0 worktrees, 2 branches.'):  # not the branch that cannot be compared
            with self.subTest(rows):
                self.assertIn(rows, text)
        self.assertNotIn('elsewhere', text)
        self.assertNotIn('origin/HEAD', text)
        end = out.split('\nNOT READ\n')[1]
        self.assertIn('  branches and worktrees that share no commit with this one: 1 (apart)\n', end)
        self.assertIn(f'  worktrees that are missing or cannot be read: 1 ({gone})\n', end)

    def test_what_main_has_and_the_lane_does_not_is_not_the_lane_s_work(self):
        put(self.repo, 'src/legacy/notes.md', 'Newer.\n')
        commit(self.repo)
        self.assertIn('Without a change there: 1 worktrees, 2 branches.', self.others(self.show('src/legacy')))

    def test_a_name_with_brackets_is_a_name(self):
        put(self.repo, 'src/a*/x.ts', '')
        commit(self.repo)
        put(self.repo, 'src/ab/y.ts', '')
        self.assertIn(f'edits:none  {self.repo}\n', self.others(self.show('src/a*')))

    def test_a_worktree_with_nothing_but_uncommitted_work(self):
        put(self.lane, 'src/legacy/sub/new.ts', '')
        git(self.lane, 'mv', 'src/legacy/table.ts', 'src/legacy/rows.ts')
        self.assertIn(f'  {self.lane}\n      on branch lane\n      not committed: src/legacy/rows.ts, src/legacy/table.ts, src/legacy/sub/new.ts\n',
                      self.others(self.show('src/legacy')))

    def test_a_file_renamed_in_the_folder_shows_both_names(self):
        git(self.lane, 'mv', 'src/legacy/table.ts', 'src/legacy/rows.ts')
        commit(self.lane)
        self.assertIn('      commits touch: src/legacy/rows.ts, src/legacy/table.ts\n', self.others(self.show('src/legacy')))

    def test_another_file_deleted_is_another_edit(self):
        os.remove(os.path.join(self.repo, 'src/legacy/notes.md'))
        self.save()
        git(self.repo, 'checkout', '-q', '.')
        os.remove(os.path.join(self.repo, 'src/legacy/table.ts'))
        self.assertIn('  | its edits changed since the first run\n', self.others(self.show('--since', self.first, 'src/legacy')))

    def test_a_bare_repository_beside_its_worktrees(self):
        bare = os.path.join(self.tmp, 'bare.git')
        git(self.tmp, 'clone', '-q', '--bare', self.repo, bare)
        tree = os.path.join(self.tmp, 'tree')
        git(bare, 'worktree', 'add', '-q', tree, 'main')
        code, out, err = run(tree, 'src/legacy')
        self.assertEqual((code, err), (0, ''))
        self.assertNotIn('worktrees that are missing', out)
        self.assertIn('Without a change there: 0 worktrees', out)

    def test_the_second_run_says_what_moved_on(self):
        put(self.lane, 'src/legacy/notes.md', 'Lane.\n')
        old = commit(self.lane)
        for name in ('still', 'left'):
            git(self.repo, 'branch', name, old)
        self.assertNotIn('  | ', self.save())
        text = self.others(self.show('--since', self.first, 'src/legacy'))
        self.assertEqual(text.count('  | as in the first run\n'), 5)
        put(self.lane, 'src/legacy/notes.md', 'Lane again.\n')
        new = commit(self.lane)
        git(self.repo, 'branch', '-q', '-D', 'left')
        git(self.repo, 'branch', 'fresh', new)
        put(self.repo, 'src/legacy/notes.md', 'Mine.\n')
        out = self.show('--since', self.first, 'src/legacy')
        text = self.others(out)
        for row in (f'  {self.repo}  | its edits changed since the first run\n',
                    f'  worktree {new}  edits:none  {self.lane}  | moved on since the first run, from {old[:12]}\n',
                    f'  branch   {new}  edits:none  lane  | moved on since the first run, from {old[:12]}\n',
                    f'  branch   {new}  edits:none  fresh  | new since the first run\n',
                    f'  branch   {old}  edits:none  still  | as in the first run\n',
                    f'  branch left: was here in the first run, on {old[:12]}, and does not exist any more\n'):
            with self.subTest(row):
                self.assertIn(row, text)
        put(self.tmp, 'first.txt', out)  # the output of a second run serves as the first of the next
        put(self.repo, 'src/legacy/notes.md', 'Mine again.\n')
        text = self.others(self.show('--since', self.first, 'src/legacy'))
        self.assertIn(f'  {self.repo}  | its edits changed since the first run\n', text)
        self.assertEqual(text.count('as in the first run'), 4)

    def test_what_the_first_run_showed_and_the_second_does_not(self):
        put(self.lane, 'src/legacy/notes.md', 'Lane.\n')
        old = commit(self.lane)
        gone, loose = os.path.join(self.tmp, 'gone'), os.path.join(self.tmp, 'loose')
        for folder in (gone, loose):
            git(self.repo, 'worktree', 'add', '-q', '--detach', folder, old)
        for name in ('stays', 'orphan', 'removed'):
            git(self.repo, 'branch', name, old)
        self.save()
        git(self.lane, 'reset', '-q', '--hard', self.head)
        git(self.repo, 'branch', '-q', '-f', 'stays', self.head)
        git(self.repo, 'branch', '-q', '-f', 'orphan', git(self.repo, 'commit-tree', '-m', 'apart', self.head + '^{tree}'))
        git(self.repo, 'branch', '-q', '-D', 'removed')
        git(self.repo, 'worktree', 'remove', loose)
        shutil.rmtree(gone)
        text = self.others(self.show('--since', self.first, 'src/legacy'))
        was = f'was here in the first run, on {old[:12]}, and '
        quiet = 'still exists, without a change to the paths now\n'
        for row in (f'  worktree {self.lane}: {was}{quiet}', f'  branch lane: {was}{quiet}', f'  branch stays: {was}{quiet}',
                    f'  branch orphan: {was}still exists, but shares no commit with this one now\n',
                    f'  worktree {gone}: {was}is still registered, but its folder is missing or cannot be read\n',
                    f'  branch removed: {was}does not exist any more\n', f'  worktree {loose}: {was}does not exist any more\n',
                    '  Without a change there: 1 worktrees, 3 branches.'):
            with self.subTest(row):
                self.assertIn(row, text)
        git(self.lane, 'reset', '-q', '--hard', 'orphan')
        text = self.others(self.show('--since', self.first, 'src/legacy'))
        self.assertIn(f'  worktree {self.lane}: {was}still exists, but shares no commit with this one now\n', text)

    def test_a_first_run_that_does_not_fit(self):
        self.save('src/app.ts')
        self.stops('not the output of a run for the same paths', '--since', self.first, 'src/legacy')
        self.stops('No such file', '--since', os.path.join(self.tmp, 'none.txt'), 'src/legacy')
        with open(self.first, 'wb') as fh:
            fh.write(b'\xff')
        self.stops('--since', '--since', self.first, 'src/legacy')


KNOWN = ['src/legacy/report.ts', 'src/legacy/table.py', 'src/legacy/index.js', 'src/legacy/style.css', 'src/legacy/deep/notes.md',
         'src/legacy/a b.txt', 'src/app.ts', 'src/style.css', 'docs/guide.md', 'web/public/files/price-list.pdf', 'web/app.js', 'pkg/__init__.py',
         'pkg/part.py', 'pkg/part.snap', 'pkg/old/__init__.py', 'pkg/old/thing.py', 'README.md', 'web/README.md', 'web/src/legacy/other.ts',
         'web/deep/webhook.js', 'web/deep/my-web.js']


class Texts(unittest.TestCase):
    """Single files, without a repository."""

    def say(self, place, text, *roots, records=()):
        """[(kind, line, text, moved path, doubt)], or 'together', for one file."""
        move = pm.Move('/no/repo', sorted(roots or ('src/legacy',)), KNOWN)
        rows = []
        for m in pm.mentions(move, place, place, text, True, records):
            if m == 'together':
                rows.append(m)
            elif m:
                rows.append((next(k[0] for k in pm.KINDS if k[2](m)), m.line, m.text, m.target, m.doubt))
        return rows

    def one(self, place, text, kind, target, doubt='', roots=()):
        rows = self.say(place, text, *roots)
        self.assertEqual([(r[0], r[3], r[4]) for r in rows], [(kind, target, doubt)], (place, text))

    def test_imports(self):
        report, end = 'src/legacy/report.ts', 'fits the end of the path'
        for place, text, target, doubt in (
                ('src/app.ts', "import { a } from './legacy/report'", report, ''),
                ('src/app.ts', "import {\n  a,\n} from './legacy/report'", report, ''),
                ('src/app.ts', "export * from './legacy/report.js'", report, ''),
                ('src/app.ts', "import './legacy/report?worker'", report, ''),
                ('src/app.ts', "const a = await import('./legacy/report')", report, ''),
                ('src/app.ts', "const a = require('./legacy/report')", report, ''),
                ('src/app.ts', "import a from './legacy'", 'src/legacy/index.js', ''),
                ('web/app.js', "import a from '@/legacy/report'", report, end),
                ('src/a.rb', "require_relative 'legacy/report'", report, ''),
                ('src/a.c', '#include "legacy/report.ts"', report, ''),
                ('src/a.c', '#include <legacy/report.ts>', report, ''),
                ('src/a.c', '#include <legacy/report>', report, ''),
                ('src/a.scss', '@use "legacy/style";', 'src/legacy/style.css', ''),
                ('src/a.css', '@import "legacy/style.css";', 'src/legacy/style.css', ''),
                ('src/a.py', 'from legacy.table import x', 'src/legacy/table.py', ''),
                ('src/a.py', 'from legacy import table as t', 'src/legacy/table.py', ''),
                ('src/a.py', 'from .legacy import (\n    table,  # rows\n)', 'src/legacy/table.py', ''),
                ('src/a.py', 'import os, legacy.table as t', 'src/legacy/table.py', ''),
                ('web/x/a.py', 'from ...src.legacy import table', 'src/legacy/table.py', ''),
                ('tests/a.py', 'import legacy.table', 'src/legacy/table.py', end),
                ('tests/a.py', 'import table', 'src/legacy/table.py', end)):
            with self.subTest(text):
                rows = [r for r in self.say(place, text) if r[4] != 'a common word' and (r[3] == target or r[3] != 'src/legacy/index.js')]
                self.assertEqual([(r[0], r[3], r[4]) for r in rows], [('import', target, doubt)])
        for text in ('import pkg.old', 'import old'):
            self.one('pkg/a.py', text, 'import', 'pkg/old/__init__.py', roots=['pkg/old/__init__.py'])
        self.one('pkg/old/a.py', 'from ..thing import x', 'import', 'pkg/old/thing.py', end, roots=['pkg/old/thing.py'])
        for text in ('from pkg import (\n    a,  # part\n)', 'from pkg import a as part', 'import os,'):
            self.assertEqual(self.say('a.py', text, 'pkg/part.py'), [])
        self.one('a.py', 'import pkg.part', 'import', 'pkg/part.py', roots=['pkg/part.py'])  # not part.snap beside it
        self.assertEqual(self.say('src/app.ts', "import a from 'lodash'\nimport b from './style'"), [])
        self.one('docs/guide.md', "import { a } from '../src/legacy/report.ts'", 'text for agents (and people)', 'src/legacy/report.ts')

    def test_a_line_number_of_an_import_over_several_lines(self):
        self.assertEqual(self.say('src/app.ts', "\nimport {\n  a,\n} from './legacy/report'")[0][1], 4)

    def test_paths_are_followed_from_the_file_up(self):
        kind, notes = 'path in settings or scripts', 'src/legacy/deep/notes.md'
        for place, text, target, doubt in (
                ('src/run.sh', 'cat legacy/deep/notes.md', notes, ''),
                ('src/run.sh', 'cat ./legacy/deep/notes.md', notes, ''),
                ('docs/run.sh', 'cat ../src/legacy/deep/notes.md', notes, ''),
                ('src/x/run.sh', 'cat legacy/deep/notes.md', notes, ''),
                ('docs/run.sh', 'cat /src/legacy/deep/notes.md', notes, 'something may stand in front of it'),
                ('docs/run.sh', 'cat /no/repo/src/legacy/deep/notes.md', notes, ''),
                ('docs/run.sh', 'cat src/legacy/gone.txt', 'src/legacy/gone.txt', ''),
                ('src/run.sh', 'cat legacy/gone.txt', 'src/legacy/gone.txt', ''),
                ('docs/run.sh', 'cd src/legacy/', 'src/legacy', ''),
                ('docs/run.sh', 'cd src/legacy/deep', 'src/legacy/deep', ''),
                ('docs/run.sh', 'cat src/legacy/deep/notes.md:12', notes, ''),
                ('docs/run.sh', 'cat src/legacy/deep/notes.md#part.', notes, ''),
                ('docs/run.yml', 'files: [src/legacy/deep/notes.md]', notes, ''),
                ('docs/run.yml', 'files: [src/legacy/deep/notes.md, x]', notes, ''),
                ('docs/run.yml', '- "!src/legacy/deep/notes.md"', notes, ''),
                ('docs/run.sh', 'cat src/legacy/deep/notes%2Emd', notes, ''),
                ('docs/run.sh', 'cat --file=src/legacy/deep/notes.md', notes, ''),
                ('docs/run.ps1', 'cat "src/legacy/a b.txt"', 'src/legacy/a b.txt', ''),
                ('docs/run.ps1', 'cat "a b.txt"', 'src/legacy/a b.txt', ''),
                ('src/run.sh', 'cat /legacy/report.ts', 'src/legacy/report.ts', 'fits the end of the path'),
                ('docs/run.sh', 'cat ~/legacy/report.ts', 'src/legacy/report.ts', 'fits the end of the path'),
                ('docs/run.sh', 'cat ${ROOT:-.}/src/legacy/report.ts', 'src/legacy/report.ts', 'put together at run time'),
                ('docs/run.sh', 'cat deep/notes.md', notes, 'fits the end of the path'),
                ('docs/run.sh', 'cat ../../deep/notes.md', notes, 'fits the end of the path'),
                ('docs/run.sh', 'cat report.ts', 'src/legacy/report.ts', ''),
                ('docs/run.sh', 'cat style.css', 'src/legacy/style.css', 'other files have this name'),
                ('src/legacy.sh', 'legacy', 'src/legacy', 'a common word'),
                ('web/run.sh', 'cat src/legacy/report.ts', 'src/legacy/report.ts', ''),
                ('web/run.sh', 'cd src/legacy', 'src/legacy', 'web/src/legacy fits too'),
                ('docs/run.sh', 'cat ${ROOT}/src/legacy/report.ts', 'src/legacy/report.ts', 'put together at run time'),
                ('docs/run.sh', 'cat $ROOT/src/legacy/report.ts', 'src/legacy/report.ts', 'put together at run time'),
                ('docs/run.py', 'f"{root}/src/legacy/report.ts"', 'src/legacy/report.ts', 'put together at run time'),
                ('docs/run.py', 'f"src/legacy/{name}.ts"', 'src/legacy/report.ts', 'put together at run time')):
            with self.subTest(text):
                self.one(place, text, kind, target, doubt)
        for place, text in (('src/run.sh', 'cat style.css'), ('docs/run.sh', 'cat src/app.ts deep'), ('docs/run.py', 'f"{name}.ts"'), ('docs/run.py', 'f"x/{root}/{name}"'), ('docs/run.py', 'f"/{name}"'),
                            ('docs/run.sh', 'cd src'), ('docs/run.sh', '/ ./ .. . //')):
            with self.subTest(text):
                self.assertEqual(self.say(place, text), [])

    def test_something_may_stand_in_front(self):
        report, doubt = 'src/legacy/report.ts', 'something may stand in front of it'
        for text in ('cat $(pwd)/src/legacy/report.ts', 'cat $(ROOT)/src/legacy/report.ts', 'run: ${{ github.workspace }}/src/legacy/report.ts',
                     'ROOT + "/src/legacy/report.ts"', '- "!/src/legacy/report.ts"', '/src/legacy/report.ts'):
            with self.subTest(text):
                self.one('docs/run.sh', text, 'path in settings or scripts', report, doubt)
        self.one('docs/run.sh', 'f"{cfg[0]}/src/legacy/report.ts"', 'path in settings or scripts', report, 'put together at run time')
        self.one('AGENTS.md', '`$(pwd)/src/legacy/report.ts`', 'text for agents (and people)', report, doubt)
        self.one('docs/a.sh', 'ls $(pwd)/src/leg*/report.ts', 'search pattern', report, doubt)
        self.one('docs/a.json', '"exclude": ["/pkg/ol*"]', 'rule that forbids or ignores', 'pkg/old', doubt, roots=['pkg/old/thing.py'])
        self.one('docs/run.sh', '/legacy', 'path in settings or scripts', 'src/legacy', 'fits the end of the path')
        spaced = 'src/legacy/a b.txt'
        for text, target, why in (('"$(pwd)/src/legacy/a b.txt"', spaced, doubt), ('"data b.txt"', spaced, doubt), ('"a b.txt"', spaced, '')):
            with self.subTest(text):
                self.one('docs/run.sh', text, 'path in settings or scripts', target, why)

    def test_runtime_path_parts(self):
        for variable in ('{self.name}', '{x[0]}', '{x!r}', '{x:03d}', '%s', '%d', '%(name)s'):
            with self.subTest(variable=variable):
                self.one('tools/run.py', f'src/{variable}/report.ts', 'path in settings or scripts',
                         'src/legacy/report.ts', 'put together at run time')

    def test_percent_literals(self):
        for name in ('50%', '%20', '%Y-%m-%d', '%%s'):
            with self.subTest(name=name):
                self.assertEqual(self.say('tools/run.py', f'src/{name}/report.ts'), [])
        self.assertEqual(self.say('README.md', 'https://example.org/src/%20/absent.ts'), [])
        for prefix in ('%d-%m-%Y', '%%s'):
            self.one('tools/run.py', prefix + '/src/legacy/report.ts', 'path in settings or scripts',
                     'src/legacy/report.ts', 'only a plain search finds it here, in a longer name or path')

    def test_paths_that_code_joins(self):
        kind, report = 'path in settings or scripts', 'src/legacy/report.ts'
        self.one('docs/a.py', 'join(ROOT, "src/legacy")', kind, 'src/legacy')
        self.one('docs/a.py', 'join("src", "legacy")', kind, 'src/legacy', 'a common word')
        self.one('docs/a.py', 'join(SRC, "legacy/report.ts")', kind, report, 'fits the end of the path')
        self.one('docs/a.py', 'join(LEGACY, "report.ts")', kind, report)
        self.assertEqual(self.say('docs/a.py', 'join(LEGACY, "deep")'), [])

    def test_the_net(self):
        plain, longer = 'only a plain search finds it here', 'only a plain search finds it here, in a longer name or path'
        kind, rule, report = 'path in settings or scripts', 'rule that forbids or ignores', 'src/legacy/report.ts'
        for place, text, what, target, doubt in (
                ('a.sh', '\u201csrc/legacy/report.ts\u201d', kind, report, plain),
                ('a.sh', '\u201csrc/legacy/deep/notes.md\u201d', kind, 'src/legacy/deep/notes.md', plain),
                ('a.sh', '\u201csrc/legacy/report.tsx\u201d', kind, 'src/legacy', plain),
                ('a.sh', '+src/legacy/gone.ts+', kind, 'src/legacy', plain),
                ('a.sh', '+src/legacyx+', kind, 'src/legacy', longer),
                ('a.sh', '+src/legacy-x+', kind, 'src/legacy', longer),
                ('a.sh', '-Isrc/legacy', kind, 'src/legacy', longer),
                ('a.sh', '+a-src/legacy+', kind, 'src/legacy', longer),
                ('a.sh', '+a.src/legacy+', kind, 'src/legacy', longer),
                ('a.sh', '+x/src/legacy+', kind, 'src/legacy', longer),
                ('a.json', '"deny": ["+src/legacy+"]', rule, 'src/legacy', plain),
                ('AGENTS.md', 'exclude: +src/legacy+', 'text for agents (and people)', 'src/legacy', plain),
                ('CHANGELOG.md', '+src/legacy+', 'old record', 'src/legacy', plain),
                ('.gitignore', '# src/legacy', rule, 'src/legacy', plain),
                ('.gitignore', 'x/src/legacy', rule, 'src/legacy', longer),
                ('CODEOWNERS', '/docs +src/legacy+', rule, 'src/legacy', plain),
                ('a.yml', 'https://example.com/?a=+src/legacy+', 'public address', 'src/legacy', plain),
                ('a.yml', r'files: ^src/legacy/\d+$', 'search pattern', 'src/legacy', plain)):
            with self.subTest(place + ' ' + text):
                self.one(place, text, what, target, doubt)
        rows = self.say('a.sh', 'cat src/legacy/report.ts +src/legacy/style.css+ +src/legacy/style.css+ +src/legacy/report.ts+')
        self.assertEqual([(r[3], r[4]) for r in rows], [(report, ''), ('src/legacy/style.css', plain)])
        self.assertEqual([(r[0], r[3]) for r in self.say('a.sh', 'https://example.com/src/x +src/legacy+')], [(kind, 'src/legacy')])
        self.assertEqual([(r[0], r[3]) for r in self.say('a.sh', '^lib/x$ +src/legacy+')], [(kind, 'src/legacy')])
        self.assertEqual([r[3] for r in self.say('a.sh', 'cat "src/legacy/a b.txt2"')], ['src/legacy/a b.txt'])
        for text in ('import pkg.old.thing', 'from pkg.old.thing import x'):  # an import that is listed is not listed again for its first word
            self.one('a.py', text, 'import', 'pkg/old/thing.py', roots=['pkg'])
        self.assertEqual([r[3] for r in self.say('a.sh', '+pkg/old+pkg/part.py+', 'pkg/old', 'pkg/part.py')], ['pkg/old', 'pkg/part.py'])

    def test_backslashes(self):
        kind = 'path in settings or scripts'
        self.assertEqual(self.say('run.bat', r'type src\legacy\report.ts'),
                         [(kind, 1, 'legacy', 'src/legacy', 'a common word'), (kind, 1, 'report.ts', 'src/legacy/report.ts', '')])

    def test_a_long_line_stays_fast(self):
        rows = self.say('a.json', '{"exclude": ["' + 'src/legacy/report.ts", "' * 20000 + 'src/legacy/style.css"]}')
        self.assertEqual([(r[0], r[3]) for r in rows],
                         [('rule that forbids or ignores', 'src/legacy/report.ts'), ('path in settings or scripts', 'src/legacy/style.css')])

    def test_a_single_file_that_moves(self):
        self.one('web/run.sh', 'cat README.md', 'path in settings or scripts', 'README.md', 'web/README.md fits too', roots=['README.md'])
        self.assertEqual(self.say('docs/run.sh', 'cat guide.md README.md', 'web/README.md'), [])

    def test_texts_for_agents(self):
        for place in ('AGENTS.md', 'a.mdx', 'a.mdc', 'a.rst', 'a.adoc', '.cursorrules'):
            for text in ('src/legacy/report.ts', '**src/legacy/report.ts**', '_src/legacy/report.ts_', '@src/legacy/report.ts', '@report.ts',
                         'See src/legacy/report.ts.', "import { a } from '/src/legacy/report'", '^src/leg.*/report',
                         '[text](src/legacy/report.ts)', '`src/legacy/report.ts`', '"exclude": ["src/legacy/report.ts"]'):
                with self.subTest(place + ' ' + text):
                    self.one(place, text, 'text for agents (and people)', 'src/legacy/report.ts')
        self.one('AGENTS.md', 'Never edit `src/leg*/*.ts`.', 'text for agents (and people)', 'src/legacy/report.ts')

    def test_old_records(self):
        for place in ('CHANGELOG.md', 'docs/changelog/7.md', 'changes.rst', 'History.md', 'releases/v1.md', 'archive/a.md', 'archives/a.md',
                      'docs/adr/1.md', 'adrs/1.md', 'docs/decisions/1.md', 'changelog.d/7.md', 'docs/2026-01-31-move.md', 'notes/2026-01-31/a.md'):
            with self.subTest(place):
                self.one(place, 'src/legacy/report.ts', 'old record', 'src/legacy/report.ts')
        for place, kind in (('docs/exchanges.md', 'text for agents (and people)'), ('db/2026-01-31-move.sql', 'path in settings or scripts'),
                            ('archive/run.sh', 'path in settings or scripts')):
            with self.subTest(place):
                self.one(place, 'src/legacy/report.ts', kind, 'src/legacy/report.ts')

    def test_public_addresses(self):
        price, maybe = 'web/public/files/price-list.pdf', 'may be the address of this path'
        for text, target, doubt in (
                ('https://github.com/o/r/blob/main/web/public/files/price-list.pdf', price, ''),
                ('http://github.com/o/r/tree/main/web/public', 'web/public', ''),
                ('<https://example.com/files/price-list.pdf>.', price, maybe),
                ('https://example.com/files/price-list.pdf?v=2#top', price, maybe),
                ('https://example.com/files/price%2Dlist.pdf', price, maybe),
                ('https://example.com/files/price-list', price, maybe),
                ('https://example.com/price-list.pdf,', price, maybe),
                ('https://github.com/o/r/tree/old/web/public/gone', 'web/public/gone', maybe)):
            with self.subTest(text):
                self.one('config.yml', text, 'public address', target, doubt, roots=['web/public'])
        for text in ('https://example.com/public', 'https://github.com/o/r/blob/main/web/app.js', 'https://web/', 'https://example.com',
                     'https://ex\u2100mple.com/files/price-list.pdf'):
            with self.subTest(text):
                self.assertEqual(self.say('config.yml', text, 'web/public', 'web/README.md'), [])
        self.one('config.yml', 'https://github.com/o/r/blob/main/web/README.md', 'public address', 'README.md',
                 'only a plain search finds it here, in a longer name or path', roots=['README.md'])
        self.one('config.yml', 'https://example.com/README.md', 'public address', 'README.md', maybe, roots=['README.md'])

    def test_patterns(self):
        report, free = 'src/legacy/report.ts', 'names no folder, so it can match after the move too'
        for place, text, target, doubt in (
                ('a.json', '"src/**/*.ts"', report, ''),
                ('a.json', '"src/*/repor?.ts"', report, ''),
                ('a.json', '"src/legacy/repor?.ts"', report, ''),
                ('a.json', '"src/legacy/[r]eport.ts"', report, ''),
                ('a.json', '"src/legacy/report.t[s]"', report, ''),
                ('a.json', '"*report*"', report, free),
                ('a.json', '"[q-r]eport.ts"', report, free),
                ('src/x/a.json', '"../*/report.ts"', report, free),
                ('a.json', '"src/*/[q-r]eport.ts"', report, ''),
                ('a.json', '"src/*/[!a-b]eport.ts"', report, ''),
                ('a.json', '"src/*/[^a-b]eport.ts"', report, ''),
                ('a.json', '"src/{old,legacy}/report.{js,ts}"', report, ''),
                ('a.json', '"src/*"', 'src/legacy', ''),
                ('a.json', '"!src/*/report.ts"', report, ''),
                ('a.json', '"src/legacy/*.gone"', 'src/legacy', ''),
                ('src/a.json', '"*/report.ts"', report, free),
                ('src/a.json', '"../src/*/report.ts"', report, ''),
                ('src/x/a.json', '"legacy/repor*"', report, ''),
                ('docs/a.json', '"legacy/repor*"', report, 'fits the end of the path'),
                ('a.json', '"**/repor*.ts"', report, free),
                ('a.json', '"rep*.ts"', report, free),
                ('a.json', '"./rep*.ts"', report, free),
                ('a.yml', 'files: ^src/legacy/', 'src/legacy/a b.txt and 6 more', ''),
                ('a.yml', r'files: ^src/.*/repo.+\.ts$', report, ''),
                ('a.yml', r'files: ^src\/legacy\/report', report, ''),
                ('a.yml', 'files: ^src/(old|legacy)/report', report, ''),
                ('a.yml', 'files: ^src/(?:old|legacy)/report', report, '')):
            with self.subTest(text):
                self.one(place, text, 'search pattern', target, doubt)
        for text in ('"src/*.ts"', 'a = b * c ** d', '/** x */', 'f(**deep)', '[a-z]*', r'/^\/\//', r'\style*', 'skip = a * b', '"src/*/[z-a]eport.ts"', '"lib/**"',
                     'files: ^src/[a-z]+/report', '"src/*/repor?"'):
            with self.subTest(text):
                self.assertEqual(self.say('a.json', text), [])
        self.assertEqual(self.say('src/a.json', '"legacy/*/no.md"'), [('search pattern', 1, 'legacy/*/no.md', 'src/legacy', '')])

    def test_rules_in_settings(self):
        rule = 'rule that forbids or ignores'
        for name in ('ignore', 'ignorePatterns', 'testPathIgnorePatterns', 'exclude', 'excluded', 'deny', 'forbidden', 'protected', 'skip',
                     'allow', 'readonly', 'read-only'):
            with self.subTest(name):
                self.one('a.json', f'"{name}": ["src/legacy/report.ts"]', rule, 'src/legacy/report.ts')
        for text in ('"deny": [\n  "Edit(src/legacy/report.ts)"\n]', '"deny": {\n  "x": [\n    "src/legacy/report.ts"\n  ]\n}',
                     'exclude:\n- a\n- src/legacy/report.ts', 'exclude:\n  - a\n\n  - src/legacy/report.ts', 'exclude: |\n  src/legacy/report.ts',
                     'exclude: >\n  src/legacy/report.ts',
                     'IGNORE = (\n    "src/legacy/report.ts",\n)', 'tool --exclude src/legacy/report.ts', "['--exclude', 'src/legacy/report.ts']",
                     'tool --exclude=src/legacy/report.ts', 'exclude("src/legacy/report.ts")', 'exclude: ^src/legacy/report',
                     '"deny": ["x"], "allow": ["src/legacy/report.ts"]'):
            with self.subTest(text):
                self.one('a.cfg', text, rule, 'src/legacy/report.ts')
        self.one('a.cfg', 'exclude = "src/legacy/a b.txt"', rule, 'src/legacy/a b.txt')
        for text in ('"include": ["src/legacy/report.ts"]', '"deny": ["x"], "files": ["src/legacy/report.ts"]', '"deny": {}, "y": "src/legacy/report.ts"',
                     'exclude:\n  - a\nfiles:\n  - src/legacy/report.ts', '"a": {\n  "deny": [\n    "x"\n  ],\n  "files": [\n    "src/legacy/report.ts"\n  ]\n}',
                     'exclude:\nsrc/legacy/report.ts', 'x:\n  deny:\n  - a\n  files:\n  - src/legacy/report.ts',
                     'def skip_it(x):\n    return "src/legacy/report.ts"'):
            with self.subTest(text):
                self.one('a.cfg', text, 'path in settings or scripts', 'src/legacy/report.ts')

    def test_a_rule_on_a_folder_above(self):
        rule, free = 'rule that forbids or ignores', 'names no folder, so it can match after the move too'
        self.one('a.json', '"exclude": ["pkg/ol*"]', rule, 'pkg/old', roots=['pkg/old/thing.py'])
        self.one('a.json', '"exclude": ["!pkg/ol*"]', rule, 'pkg/old', roots=['pkg/old/thing.py'])
        self.one('a.json', '"exclude": ["pkg/old"]', rule, 'pkg/old', roots=['pkg/old/thing.py'])
        self.one('a.json', '"exclude": ["./pkg/"]', rule, 'pkg', free, roots=['pkg/old/thing.py'])
        self.assertEqual(self.say('a.json', '"include": ["pkg/ol*", "pkg/old"]', 'pkg/old/thing.py'), [])
        self.assertEqual(self.say('AGENTS.md', 'exclude: pkg/ol* pkg/old', 'pkg/old/thing.py'), [])

    def test_ignore_files(self):
        rule, free = 'rule that forbids or ignores', 'names no folder, so it can match after the move too'
        for place in ('.gitignore', '.dockerignore', '.eslintignore', '.ignore', 'CODEOWNERS', '.github/CODEOWNERS', '.gitattributes'):
            with self.subTest(place):
                self.one(place, '/src/leg*/deep/' + ('' if 'ignore' in place else ' @owner'), rule, 'src/legacy/deep')
        for place, text, target, doubt in (
                ('.gitignore', 'legacy', 'src/legacy', free), ('.gitignore', 'deep/', 'src/legacy/deep', free),
                ('.gitignore', '*.css', 'src/legacy/style.css', free), ('.gitignore', 'src/', 'src', free), ('.gitignore', '/src', 'src', ''),
                ('.gitignore', '*', 'src and 8 more', free),
                ('.gitignore', '!src/legacy/*.css', 'src/legacy/style.css', ''), ('.gitignore', '/src/legacy/out/', 'src/legacy/out', ''),
                ('.gitignore', 'src/legacy/a b.txt', 'src/legacy/a b.txt', ''), ('src/.gitignore', '/legacy', 'src/legacy', '')):
            with self.subTest(text):
                self.one(place, text, rule, target, doubt)
        for place, text in (('.gitignore', ''), ('.gitignore', '/legacy'),
                            ('.gitignore', 'legacy/deep')):
            with self.subTest(place + ' ' + text):
                self.assertEqual(self.say(place, text), [])

    def test_neighbours_that_move_together(self):
        for text in ("import './report'", 'cat report.ts', 'cat deep/notes.md', 'cat *.css', 'cat ./*.css', 'cat notes.md'):
            with self.subTest(text):
                self.assertEqual(self.say('src/legacy/run.sh', text), ['together'])
        self.assertEqual(self.say('src/legacy/run.sh', 'cat no/such.txt no/*.txt'), [])
        self.one('src/legacy/run.sh', 'cat legacy/report.ts', 'path in settings or scripts', 'src/legacy/report.ts')
        self.assertEqual(self.say('src/legacy/run.sh', 'cat src/legacy/report.ts'),
                         [('path in settings or scripts', 1, 'src/legacy/report.ts', 'src/legacy/report.ts', '')])
        self.assertEqual(self.say('src/legacy/run.sh', 'cat report.ts src/legacy/report.ts')[1:],
                         [('path in settings or scripts', 1, 'src/legacy/report.ts', 'src/legacy/report.ts', '')])
        self.assertEqual(self.say('src/app.ts', 'app.ts', 'src/app.ts'), ['together'])
        self.assertEqual(self.say('web/public/run.sh', 'cat webhook.js my-web.js', 'web'), ['together', 'together'])
        # The path from the top changes, also in the file that moves.
        self.one('src/app.ts', 'src/app.ts', 'path in settings or scripts', 'src/app.ts', roots=['src/app.ts'])
        self.one('README.md', 'README.md', 'text for agents (and people)', 'README.md', roots=['README.md'])
        self.one('src/app.ts', 'https://github.com/o/r/blob/main/src/app.ts', 'public address', 'src/app.ts',
                 roots=['src/app.ts'])
        self.one('src/legacy/run.sh', 'cat ~/src/legacy/report.ts', 'path in settings or scripts', 'src/legacy/report.ts', 'fits the end of the path')
        self.one('pkg/part.py', 'cat old/thing.py', 'path in settings or scripts', 'pkg/old/thing.py', roots=['pkg/part.py', 'pkg/old'])
        self.assertEqual(self.say('src/legacy/run.sh', 'https://github.com/o/r/blob/main/src/legacy/report.ts')[0][0], 'public address')

    def test_once_per_line_but_a_certain_place_after_a_doubtful_one(self):
        kind = 'path in settings or scripts'
        self.assertEqual(self.say('run.sh', 'legacy src/legacy src/legacy/ legacy'),
                         [(kind, 1, 'legacy', 'src/legacy', 'a common word'), (kind, 1, 'src/legacy', 'src/legacy', '')])


if __name__ == '__main__':
    unittest.main()
