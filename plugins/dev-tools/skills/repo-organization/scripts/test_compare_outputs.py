#!/usr/bin/env python3
"""Checks compare_outputs.py on a small repository that is built for each run.

Run: python3 -B scripts/test_compare_outputs.py from the skill folder. Needs git. No network.
"""
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compare_outputs as co  # noqa: E402
import path_mentions as pm  # noqa: E402
from test_path_mentions import commit, git, put, snapshot  # noqa: E402

SCRIPT = os.path.join(HERE, 'compare_outputs.py')
FILES = {
    '.gitignore': 'dist/\n',
    'src/legacy/logo.svg': '<svg/>\n',
    'src/legacy/notes.md': '[logo](logo.svg)\n',
    'docs/guide.md': 'See ![the logo](../src/legacy/logo.svg "Logo") and [gone](gone.md).\n',
}
BUILD = {'index.html': '<img src="logo.svg">', 'logo.svg': '<svg/>', 'pages/about.html': 'About'}
HEADINGS = ('DIFFERS BETWEEN BUILDS OF THE SAME STATE, so nothing is proved about the content of these files', 'MISSING', 'ADDED', 'CHANGED',
            'ACCEPTED', 'ACCEPTED, BUT NO LONGER TRUE: take the line out or find out why')


def run(module, *args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = module.main(list(args))
    return code, out.getvalue(), err.getvalue()


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def mark(text):
    """The mark of a file with this text, worked out as compare_outputs.py documents it: the hash of its hash."""
    return sha(sha(text))[:12]


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='compare-outputs-')
        self.addCleanup(folder.cleanup)
        self.tmp = os.path.realpath(folder.name)
        self.repo, self.record = os.path.join(self.tmp, 'repo'), os.path.join(self.tmp, 'record')
        os.mkdir(self.repo)
        git(self.repo, 'init', '-q', '-b', 'main')
        for name, text in FILES.items():
            put(self.repo, name, text)
        self.first = commit(self.repo)

    def build(self, changes=None, folder='dist'):
        """A build into a new folder: BUILD with changes, where None takes a file away. Returns the folder's name."""
        self.count = getattr(self, 'count', 0) + 1
        name = f'{folder}/{self.count}'
        for file, text in {**BUILD, **(changes or {})}.items():
            if text is not None:
                put(self.repo, f'{name}/{file}', text)
        return name

    def store(self, role, *args):
        code, out, err = run(co, 'store', '--repo', self.repo, '--to', self.record, '--as', role, *args)
        self.assertEqual((code, err), (0, ''))
        return out

    def stops(self, message, *args):
        code, out, err = run(co, *args)
        self.assertEqual((code, out), (2, ''))
        self.assertIn(message, err)

    def store_stops(self, message, role, *args, to=None):
        self.stops(message, 'store', '--repo', self.repo, '--to', to or self.record, '--as', role, *args)

    def sides(self, *before, after):
        """Store builds before, then a commit, then the builds after."""
        for changes in before:
            self.store('before', 'site=' + self.build(changes))
        put(self.repo, 'src/new.txt', self.record)
        self.second = commit(self.repo)
        for changes in after:
            self.store('after', 'site=' + self.build(changes))

    def accept(self, *rows):
        with open(os.path.join(self.record, 'accepted.txt'), 'a') as fh:
            fh.write('\n'.join(rows))

    def compare(self):
        """(exit code, {heading: its lines}, the whole output)"""
        code, out, err = run(co, 'compare', self.record)
        self.assertEqual(err, '')
        found = {}
        for block in out.split('\n\n'):
            head, *rows = block.split('\n')
            for heading in HEADINGS:
                if head.startswith(heading + ': ') and head[len(heading) + 2].isdigit():
                    found[heading] = [head[len(heading) + 2:], *(row for row in rows if row)]
        self.assertEqual(list(found), list(HEADINGS))
        return code, [found[heading] for heading in HEADINGS], out


class Builds(Case):
    def test_the_same_files_pass(self):
        self.sides({}, {}, after=[{}])
        code, rows, out = self.compare()
        self.assertEqual((code, rows), (0, [['0']] * 6))
        self.assertTrue(out.startswith(f'BEFORE  {self.first}, 2 stored: 3 in site each\nAFTER   {self.second}, 1 stored: 3 in site\n\n'), out)
        self.assertIn('\nCOUNT  3 before, 3 after\n', out)
        self.assertTrue(out.endswith('\nRESULT  the same, apart from 0 accepted lines\n'), out)
        self.assertNotIn('second one', out)

    def test_single_build_report(self):
        self.sides({}, after=[{}])
        self.assertEqual(self.compare()[2].split('\n\n', 1)[0],
                         f'BEFORE  {self.first}, 1 stored: 3 in site\nAFTER   {self.second}, 1 stored: 3 in site')

    def test_before_counts_and_states(self):
        self.sides({}, {'logo.svg': None}, after=[{}])
        self.assertTrue(self.compare()[2].startswith(
            f'BEFORE  before-1.json: {self.first}, 3 in site\n        before-2.json: {self.first}, 2 in site\n'))
        # Store refuses mixed states. Exercise compare with two existing records of equal size.
        shutil.copyfile(os.path.join(self.record, 'after-1.json'), os.path.join(self.record, 'before-2.json'))
        self.assertTrue(self.compare()[2].startswith(
            f'BEFORE  before-1.json: {self.first}, 3 in site\n        before-2.json: {self.second}, 3 in site\n'))

        shutil.copyfile(os.path.join(self.record, 'after-1.json'), os.path.join(self.record, 'before-1.json'))
        put(self.record, 'before-2.json', json.dumps({**co.lists(self.record, 'before')[1], 'edits': 'edits:abc', 'uncommitted': 1}))
        out = self.compare()[2]
        self.assertIn('before-2.json: ' + self.second + ' with 1 uncommitted files (edits:abc)', out)
        self.assertNotIn('Both are the same state', out)

    def test_a_missing_file_fails_although_the_count_is_right(self):
        self.sides({}, {}, after=[{'logo.svg': None, 'mark.svg': '<svg/>'}])
        code, rows, out = self.compare()
        name = mark('<svg/>')
        self.assertEqual((code, rows), (1, [['0'], ['1, 0 of them accepted', f'  missing {name} site/logo.svg'],
                                            ['1, 0 of them accepted', f'  added {name} site/mark.svg'], ['0'], ['0'], ['0']]))
        self.assertIn('\nCOUNT  3 before, 3 after: the same number, but not the same names\n', out)
        self.assertTrue(out.endswith('\nRESULT  2 differences that nobody accepted, 0 accepted lines that are no longer true\n'
                                     '  To accept one, copy its line to accepted.txt and add ` -- ` and the reason.\n'), out)

    def test_missing_added_and_changed_alone(self):
        self.sides({}, after=[{}])
        for changes, row, count in (({'logo.svg': None}, f'missing {mark("<svg/>")} site/logo.svg', 2), ({'a b.txt': 'x'}, f'added {mark("x")} site/a b.txt', 4),
                                    ({'pages/about.html': 'Us'}, f'changed {mark("Us")} site/pages/about.html', 3)):
            with self.subTest(row):
                put(self.repo, 'src/new.txt', row)
                commit(self.repo)
                self.store('after', 'site=' + self.build(changes))
                code, rows, out = self.compare()
                self.assertEqual(code, 1)
                found = [line for block in rows for line in block[1:] if 'Only one build' not in line]
                more = [f'      was {sha("About")[:16]}, is {sha("Us")[:16]}'] if count == 3 else []
                self.assertEqual(found, ['  ' + row, *more])
                self.assertIn(f'\nCOUNT  3 before, {count} after\n', out)

    def test_a_file_that_changes_with_each_build(self):
        self.sides({'stamp.txt': '1'}, {'stamp.txt': '2'}, after=[{'stamp.txt': '3'}])
        code, rows, out = self.compare()
        self.assertEqual((code, rows), (1, [['1, 0 of them accepted', '  varies - site/stamp.txt'], ['0'], ['0'], ['0'], ['0'], ['0']]))
        self.assertLess(out.index('site/stamp.txt'), out.index('\nMISSING'))
        self.assertIn('\nRESULT  1 differences', out)
        self.assertTrue(out.endswith('\n  nothing is proved about the content of: site/stamp.txt\n'), out)
        self.accept('varies - site/stamp.txt -- the time of the build')
        code, rows, out = self.compare()
        self.assertEqual((code, rows[0], rows[4]), (0, ['1, 1 of them accepted'], ['1', '  varies - site/stamp.txt -- the time of the build']))
        self.assertTrue(out.endswith('\nRESULT  the same, apart from 1 accepted lines\n  nothing is proved about the content of: site/stamp.txt\n'), out)

    def test_new_file_with_different_content(self):
        self.sides({}, after=[{'new.txt': '1'}, {'new.txt': '2'}])
        self.accept(f'added {mark("1")} site/new.txt -- expected output')
        code, rows, out = self.compare()
        self.assertEqual((code, rows[2]), (1, ['1, 1 of them accepted']))
        self.assertIn('  varies - site/new.txt', rows[0])
        self.assertIn('nothing is proved about the content of: site/new.txt', out)

    def test_new_file_in_only_one_build(self):
        self.sides({}, after=[{'sometimes.txt': '1'}, {}])
        code, rows, out = self.compare()
        self.assertIn('  varies - site/sometimes.txt', rows[0])
        self.assertIn(f'AFTER   after-1.json: {self.second}, 4 in site\n        after-2.json: {self.second}, 3 in site\n', out)
        self.assertIn('COUNT  3 before, 4 after', out)

    def test_builds_after_the_move_that_differ(self):
        self.sides({}, after=[{}, {'logo.svg': 'other'}, {'pages/about.html': None}])
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[0][1:2], rows[1:]), (1, ['  varies - site/logo.svg'], [
            ['1, 0 of them accepted', f'  missing {mark("About")} site/pages/about.html'], *[['0']] * 4]))

    def test_a_file_missing_from_one_build_after_the_move_is_missing(self):
        for lost in ([{}, {'logo.svg': None}], [{'logo.svg': None}, {}]):
            with self.subTest(lost):
                self.record += '+'
                self.sides({}, {}, after=lost)
                self.accept('varies - site/logo.svg -- changes with each build')
                code, rows, out = self.compare()
                self.assertEqual((code, rows), (1, [['0'], ['1, 0 of them accepted', f'  missing {mark("<svg/>")} site/logo.svg'], ['0'], ['0'], ['0'],
                                                    ['1', '  varies - site/logo.svg -- changes with each build']]))
                self.assertIn('\nCOUNT  3 before, 2 after\n', out)

    def test_a_file_that_varies_and_is_gone_is_missing(self):
        self.sides({'stamp.txt': '1'}, {'stamp.txt': '2'}, {}, after=[{}])
        code, rows, _ = self.compare()
        self.assertEqual((code, rows), (1, [['0'], ['1, 0 of them accepted', f'  missing {mark("1")} site/stamp.txt'], ['0'], ['0'], ['0'], ['0']]))

    def test_one_build_says_that_nobody_knows_what_changes(self):
        self.sides({}, after=[{}])
        self.assertEqual(self.compare()[1][0], [
            '0', '  Only one build from before the move is stored. Nobody knows which files change with each build: store a second one.'])

    def test_accepted_with_a_reason(self):
        self.sides({}, {}, after=[{'logo.svg': None, 'new.svg': 'n', 'index.html': 'i'}])
        rows = [f'missing {mark("<svg/>")} site/logo.svg -- not used', f'added {mark("n")} site/new.svg -- a new name -- and shorter',
                f'changed {mark("i")} site/index.html -- names the new file']
        self.accept('  ' + rows[0], rows[1], '', '  ', '# a comment', rows[2])
        code, found, out = self.compare()
        self.assertEqual((code, found), (0, [['0'], *[['1, 1 of them accepted']] * 3, ['3', *('  ' + row for row in rows)], ['0']]))
        self.assertIn('RESULT  the same, apart from 3 accepted lines', out)

    def test_an_exception_that_no_longer_applies(self):
        self.sides({}, {}, after=[{}])
        row = f'changed {mark("i")} site/index.html -- names the new file'
        self.accept(row)
        code, rows, out = self.compare()
        self.assertEqual((code, rows), (1, [*[['0']] * 5, ['1', '  ' + row]]))
        self.assertIn('RESULT  0 differences that nobody accepted, 1 accepted lines that are no longer true\n', out)
        self.assertNotIn('To accept one', out)

    def test_an_exception_holds_for_one_content_only(self):
        self.sides({}, {}, after=[{'index.html': 'third'}])
        self.accept(f'changed {mark("i")} site/index.html -- names the new file')
        code, rows, _ = self.compare()
        self.assertEqual((code, len(rows[3]), len(rows[5])), (1, 3, 2))

    def test_a_line_without_a_reason_stops(self):
        self.sides({}, after=[{'index.html': 'i'}])
        for row in (f'changed {mark("i")} site/index.html', f'changed {mark("i")} site/index.html -- ', 'changed site/index.html -- why', 'other - a -- why',
                    'moved a -> b', 'moved a -- why'):
            with self.subTest(row):
                with open(os.path.join(self.record, 'accepted.txt'), 'w') as fh:
                    fh.write('\n' + row)
                self.stops('accepted.txt, line 2: write `changed 0123456789ab name -- reason` or `moved old -> new -- reason`: ' + row.strip(), 'compare', self.record)

    def test_all_of_one_comparison_stays_in_one_folder(self):
        self.sides({}, {}, after=[{}])
        self.accept('# mine')
        self.store('after', 'site=' + self.build())
        self.assertEqual(sorted(os.listdir(self.record)), ['accepted.txt', 'after-1.json', 'after-2.json', 'before-1.json', 'before-2.json'])
        for name, head in (('before-1.json', self.first), ('after-1.json', self.second)):
            with open(os.path.join(self.record, name)) as fh:
                text = fh.read()
            data = json.loads(text)
            self.assertEqual(text, json.dumps(data, indent=1, sort_keys=True))
            self.assertEqual((data['commit'], data['uncommitted'], data['entries']['site/pages/about.html']), (head, 0, sha('About')))
        with open(os.path.join(self.record, 'accepted.txt')) as fh:
            self.assertEqual(fh.read(), f'\n# before {self.first}, after {self.second}\n# mine\n# before {self.first}, after {self.second}\n')

    def test_a_later_state_after_the_move_replaces_no_list(self):
        self.sides({}, {}, after=[{'logo.svg': None}])
        put(self.repo, 'src/new.txt', 'repaired')
        third = commit(self.repo)
        self.store('after', 'site=' + self.build())
        code, rows, out = self.compare()
        self.assertEqual((code, rows), (0, [['0']] * 6))
        self.assertIn(f'\nAFTER   {third}, 1 stored: 3 in site\n  not compared: 1 earlier lists of another state after the move\n', out)
        self.store('after', 'site=' + self.build())
        self.assertIn(', 2 stored: 3 in site each\n  not compared: 1 earlier', self.compare()[2])

        self.store('after', 'site=' + self.build({'logo.svg': None}))
        self.assertIn(f'AFTER   after-2.json: {third}, 3 in site\n        after-3.json: {third}, 3 in site\n'
                      f'        after-4.json: {third}, 2 in site\n', self.compare()[2])

    def test_the_same_state_on_both_sides_is_named(self):
        self.store('before', 'site=' + self.build())
        self.store('after', 'site=' + self.build())
        self.assertIn('\n  Both are the same state. This shows whether a build repeats, and nothing about a move.\n', self.compare()[2])
        put(self.repo, 'docs/guide.md', 'Changed.\n')
        self.store('after', 'site=' + self.build())
        out = self.compare()[2]
        self.assertNotIn('Both are the same state', out)
        self.assertIn(f'\nAFTER   {self.first} with 1 uncommitted files, 1 stored', out)

    def test_compare_writes_nothing(self):
        self.sides({}, {}, after=[{'index.html': 'i'}])
        before = snapshot(self.tmp)
        done = subprocess.run([sys.executable, '-B', SCRIPT, 'compare', self.record], stdout=subprocess.PIPE)
        self.assertEqual((done.returncode, done.stdout.decode()), (1, self.compare()[2]))
        self.assertEqual(snapshot(self.tmp), before)

    def test_what_was_not_looked_at(self):
        self.sides({}, after=[{}])
        text = self.compare()[2].split('\nNOT LOOKED AT\n')[1]
        self.assertNotIn('Links other than', text)
        for line in ('Whether a page or program works', 'were not named to `store`', 'Whether a build started empty', 'Permissions and dates', 'in a submodule.\n\nRESULT'):
            with self.subTest(line):
                self.assertIn(line, text)


class Store(Case):
    def test_the_record_lies_outside_what_gets_cleaned(self):
        out = self.build()
        os.symlink(self.repo, os.path.join(self.tmp, 'link'))
        put(self.tmp, 'far/x.txt', 'x')
        os.symlink(f'{self.tmp}/far', f'{self.tmp}/way')
        for to, folder in ((self.repo, self.repo), (f'{self.repo}/docs/record', self.repo), (f'{self.tmp}/link/record', self.repo),
                           (f'{self.tmp}/far/record', f'{self.tmp}/far')):
            with self.subTest(to):
                self.store_stops(f'--to {to}: lies in {folder}, where', 'before', f'site={out}', f'far={self.tmp}/way', to=to)
        self.store('before', f'far={self.tmp}/far')
        self.record = self.repo + '-record'
        self.store('before', f'far={self.tmp}/far')

    def test_a_list_from_before_the_move_is_never_replaced(self):
        self.store('before', 'site=' + self.build())
        put(self.repo, 'docs/guide.md', 'Changed.\n')
        self.store_stops(f'are of another state, {self.first}. This is {self.first} with 1 uncommitted files. A list from', 'before', 'site=' + self.build())
        self.assertEqual(os.listdir(self.record), ['before-1.json'])

    def test_after_needs_before(self):
        self.store_stops(f'{self.record}: no list from before the move', 'after', 'site=' + self.build())
        self.assertFalse(os.path.exists(self.record))
        self.stops(f'{self.record}: needs a list from before the move and one from after it', 'compare', self.record)
        self.store('before', 'site=' + self.build())
        self.stops(f'{self.record}: needs a list from before the move and one from after it', 'compare', self.record)
        self.store('after', 'site=' + self.build())
        os.remove(os.path.join(self.record, 'before-1.json'))
        self.stops(f'{self.record}: needs a list from before the move and one from after it', 'compare', self.record)

    def test_what_a_build_made_is_no_uncommitted_change(self):
        put(self.repo, 'made/ui.html', '1')
        put(self.repo, 'made/ui.html.txt', '1')
        commit(self.repo)
        put(self.repo, 'made/ui.html', '2')
        put(self.repo, 'out/new.txt', '2')
        self.assertNotIn('uncommitted', self.store('before', 'ui=made/ui.html', 'out=out'))
        put(self.repo, 'made/ui.html', '3')
        self.store('before', 'ui=made/ui.html', 'out=out')
        put(self.repo, 'made/ui.html.txt', '2')
        self.record += '2'
        self.assertIn(' with 1 uncommitted files, ', self.store('before', 'ui=made/ui.html', 'out=out'))
        put(self.repo, 'made/ui.html.txt', '3')
        self.store_stops('of another state', 'before', 'ui=made/ui.html', 'out=out')

    def test_a_name_can_hold_several_places_and_stays_when_they_move(self):
        self.store('before', 'ui=docs/guide.md', 'ui=src/legacy/logo.svg', 'x=src')
        git(self.repo, 'mv', 'docs', 'handbook')
        commit(self.repo)
        out = self.store('after', 'ui=handbook/guide.md', 'ui=src/legacy/logo.svg', 'x=src')
        self.assertTrue(out.endswith(', 2 in ui, 2 in x\n'), out)
        self.assertEqual(self.compare()[0], 0)
        self.store_stops('ui/guide.md: two different files have this name.', 'after', 'ui=handbook/guide.md', f'ui={self.build({"guide.md": "x"})}')

    def test_inputs_that_cannot_be_used(self):
        out = self.build()
        os.mkdir(os.path.join(self.repo, 'empty'))
        put(self.tmp, 'empty.txt', '\n \n')
        for message, *args in (
                (f'{self.repo}/empty: nothing there', 'site=empty'), (f'{self.repo}/no: nothing there', 'site=no'),
                (f'{self.tmp}/empty.txt: nothing there', f'site={out}', '--list', f'tests={self.tmp}/empty.txt'),
                ('No such file', f'site={out}', '--list', f'tests={self.tmp}/no.txt'),
                ('dist: write it as NAME=PATH', 'dist'), ('site=: write it as', 'site='), ('a/b=dist: write it as', 'a/b=dist'), ('=dist: write it', '=dist'),
                ('files: the script uses this name itself', f'files={out}'), ('links: the script uses this name itself', f'links={out}')):
            with self.subTest(message):
                self.store_stops(message, 'before', *args)
        os.mkdir(self.record)
        put(self.record, 'before-1.json', '{')
        self.stops('compare_outputs: ', 'compare', self.record)

    def test_links_and_folders_in_a_build(self):
        out = self.build()
        for name, target in (('logo', 'logo.svg'), ('about', 'pages'), ('dead', 'no/such')):
            os.symlink(target, os.path.join(self.repo, out, name))
        os.mkfifo(os.path.join(self.repo, out, 'pipe'))
        self.store('before', 'site=' + out)
        with open(os.path.join(self.record, 'before-1.json')) as fh:
            found = json.load(fh)['entries']
        self.assertEqual(found.pop('site/pipe'), 'no file')
        self.assertEqual({name: found['site/' + name] for name in ('logo', 'about', 'dead')},
                         {'logo': sha('<svg/>'), 'about': 'link to pages', 'dead': 'link to no/such'})
        self.assertEqual(len(found), 6)

    def test_a_folder_that_cannot_be_read_stops(self):
        out = self.build()
        os.chmod(os.path.join(self.repo, out, 'pages'), 0)
        self.addCleanup(os.chmod, os.path.join(self.repo, out, 'pages'), 0o755)
        if os.access(os.path.join(self.repo, out, 'pages'), os.R_OK):
            self.skipTest('this user can read everything')
        self.store_stops('Permission denied', 'before', 'site=' + out)

    def test_strange_names(self):
        for name in ('two\nlines', 'a -- b', 'caf\u00e9', 'Icon\r'):
            put(self.repo, f'odd/{name}', '1')
        self.store('before', 'odd=odd')
        for name in ('two\nlines', 'a -- b', 'caf\u00e9', 'Icon\r'):
            put(self.repo, f'odd/{name}', '2')
        self.store('after', 'odd=odd')
        rows = [f'changed {mark("2")} odd/{name}' for name in ('Icon\r', 'a \\-- b', 'caf\u00e9', 'two\\nlines')]
        self.assertEqual(self.compare()[1][3][1::2], ['  ' + row for row in rows])
        self.accept(*(row + ' -- why' for row in rows))
        self.assertEqual(self.compare()[0], 0)


class Command(Case):
    # Not UTF-8. A computer without this locale takes C, which is not UTF-8 either.
    OLD = {**os.environ, 'LC_ALL': 'en_US.ISO8859-1', 'PYTHONCOERCECLOCALE': '0', 'PYTHONUTF8': '0'}

    def test_help_opens_with_what_the_command_does(self):
        done = subprocess.run([sys.executable, '-B', SCRIPT, '--help'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        text = ' '.join(done.stdout.decode().split())
        self.assertEqual((done.returncode, done.stderr), (0, b''))
        self.assertIn('Compare what a repository delivers before and after a move: which files are there, with which bytes.', text)
        self.assertNotIn('RECORD is a folder outside', text)

    def test_any_text_in_any_locale(self):
        def call(*args):
            done = subprocess.run([sys.executable, '-B', SCRIPT, *args], cwd=self.repo, env=self.OLD, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(done.stderr, b'')
            return done.returncode, done.stdout
        name = 'caf\u00e9 '.encode() + b'\xe9'  # the second one is no UTF-8
        path = os.path.join(self.tmp, 'list.txt')
        for role, text in (('before', b'a'), ('after', b'a\n' + name)):
            with open(path, 'wb') as fh:
                fh.write(text)
            self.assertEqual(call('store', '--to', self.record, '--as', role, '--list', f'routes={path}')[0], 0)
        row = b'added ' + sha('1 times')[:12].encode() + b' routes/' + name
        code, out = call('compare', self.record)
        self.assertEqual((code, b'\n  ' + row + b'\n' in out), (1, True))
        with open(os.path.join(self.record, 'accepted.txt'), 'ab') as fh:
            fh.write(row + b' -- why')
        with open(path, 'wb') as fh:
            fh.write(b'MENTIONS OF x\n\nsearch pattern: 1\n  a break\n    a:1  ' + name + b'\n\nWHO ELSE IS THERE\n')
        self.assertEqual(call('uses', '--to', self.record, '--mentions', path)[0], 0)
        code, out = call('compare', self.record)
        self.assertEqual((code, out.endswith(b'\n  not tried: search pattern: a  ' + name + b'\n')), (0, True))

    def test_what_a_command_needs(self):
        for text, *args in (('required: command',), ('required: --to', 'store', '--as', 'before'), ('required: --as', 'store', '--to', 'x'),
                            ("invalid choice: 'x'", 'store', '--to', 'x', '--as', 'x'), ('required: --to', 'uses', '--mentions', 'x'),
                            ('required: --mentions', 'uses', '--to', 'x'), ('required: RECORD', 'compare')):
            with self.subTest(args):
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
                    co.main(args)
                self.assertEqual(stop.exception.code, 2)
                self.assertIn(text, err.getvalue())


class WithoutABuild(Case):
    def setUp(self):
        super().setUp()
        self.tests = os.path.join(self.tmp, 'tests.txt')

    def collect(self, *rows):
        with open(self.tests, 'w') as fh:
            fh.write('\n'.join(rows))
        return '--list', f'tests={self.tests}'

    def move(self, repair=True):
        git(self.repo, 'mv', 'src/legacy', 'src/old')
        if repair:
            put(self.repo, 'docs/guide.md', FILES['docs/guide.md'].replace('src/legacy', 'src/old'))
        commit(self.repo)

    def test_no_build_walkthrough(self):
        skill = Path(HERE).parent
        guide = (skill / 'references/before-and-after.md').read_text(encoding='utf-8')
        section = guide.split('## Without a build\n')[1].split('\n## ')[0]
        steps = re.findall(r'```sh\n(.*?)```', section, re.S)
        self.assertEqual(len(steps), 2, 'need both baseline and comparison commands')
        before, after = steps
        move = re.search(r'^moved .+$', section, re.M)[0]

        def example(commands, expected=0):
            done = subprocess.run(['sh', '-ec', commands], cwd=skill, capture_output=True, text=True,
                                  env={**os.environ, 'HOME': self.tmp, 'PYTHONDONTWRITEBYTECODE': '1'})
            self.assertEqual(done.returncode, expected, done.stdout + done.stderr)
            return done.stdout

        root = Path(self.tmp) / 'moves'
        root.mkdir()
        scans = re.findall(r'python3 scripts/path_mentions.py [^`\n]+', (skill / 'SKILL.md').read_text(encoding='utf-8'))
        self.assertEqual(len(scans), 2)
        shutil.copytree(self.repo, root / 'repo')
        example(scans[0])
        first = (root / 'first.txt').read_bytes()
        self.assertIn('as in the first run', example(scans[1]))
        self.assertEqual((root / 'first.txt').read_bytes(), first)
        shutil.copytree(self.repo, root / 'before')
        copy = shutil.copytree(self.repo, root / 'after')
        example(before)
        git(copy, 'mv', 'src/legacy', 'src/reports')
        accepted = root / '2/accepted.txt'
        accepted.write_text(move + '\n')
        self.assertIn('links/docs/guide.md > src/legacy/logo.svg', example(after, 1))
        put(copy, 'docs/guide.md', FILES['docs/guide.md'].replace('src/legacy', 'src/reports'))
        result = example(after, 1)
        self.assertIn('MISSING: 0', result)
        self.assertIn('ADDED: 0', result)
        row = re.search(r'changed [0-9a-f]+ files/docs/guide.md', result)[0]
        with accepted.open('a') as fh:
            fh.write(row + ' -- updated relative path\n')
        self.assertIn('CHANGED: 1, 1 of them accepted', example(after))

    def test_a_move_with_its_links_repaired(self):
        rows = 'src/legacy/a.test.js > adds', 'src/legacy/a.test.js > adds', 'other/src/legacy/b.test.js', 'src/legacyx.js', 'run src/legacy/a.js'
        put(self.repo, 'src/legacyx.md', '[me](legacyx.md)')
        commit(self.repo)
        out = self.store('before', *self.collect(*rows, ''))
        self.assertTrue(out.endswith(', 5 in files, 4 in links, 4 in tests\n'), out)
        self.move()
        self.store('after', *self.collect(*(row.replace('src/legacy/a', 'src/old/a') for row in rows)))
        code, found, out = self.compare()
        self.assertEqual((code, found[1][0][0], found[2][0][0], found[3][0][0]), (1, '6', '6', '1'))
        self.accept('moved src/legacy/ -> src/old/ -- approved')
        code, found, out = self.compare()
        text = FILES['docs/guide.md'].replace('src/legacy', 'src/old')
        self.assertEqual((code, found[1:5]), (1, [['0'], ['0'], ['1, 0 of them accepted', f'  changed {mark(text)} files/docs/guide.md',
                                              f'      was {sha(FILES["docs/guide.md"])[:16]}, is {sha(text)[:16]}'],
                                              ['1', '  moved src/legacy -> src/old -- approved']]))
        self.accept('', f'changed {mark(text)} files/docs/guide.md -- the link to the logo')
        self.assertEqual(self.compare()[0], 0)
        self.assertIn('\n  Links other than [text](path), [name]: path, href and src in Markdown and HTML', out)

    def test_a_document_that_moves(self):
        put(self.repo, 'docs/c++.md', 'x')
        commit(self.repo)
        self.store('before')
        git(self.repo, 'mv', 'docs/c++.md', 'docs/cpp.md')
        git(self.repo, 'mv', 'docs/guide.md', 'docs/start.md')
        commit(self.repo)
        self.store('after')
        self.accept('moved docs/guide.md -> docs/start.md -- approved', 'moved docs/c++.md -> docs/cpp.md -- approved')
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[0]), (0, ['0']))  # no word about a second build

    def test_a_link_that_nobody_repaired(self):
        self.store('before')
        self.move(repair=False)
        self.store('after')
        self.accept('moved src/legacy -> src/old -- approved')
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[1][1:], rows[2][1:], rows[3]), (
            1, [f'  missing {sha("there")[:12]} links/docs/guide.md > src/old/logo.svg'],
            [f'  added {sha("leads nowhere")[:12]} links/docs/guide.md > src/legacy/logo.svg'], ['0']))

    def test_the_longest_move_counts_and_one_that_names_nothing_is_red(self):
        self.store('before')
        git(self.repo, 'mv', 'src/legacy/logo.svg', 'docs/logo.svg')
        git(self.repo, 'mv', 'src/legacy', 'src/old')
        put(self.repo, 'src/old/notes.md', '[logo](/docs/logo.svg)\n')
        put(self.repo, 'docs/guide.md', '[logo](logo.svg) [gone](gone.md)')
        commit(self.repo)
        self.store('after')
        self.accept('moved src/legacy -> src/old -- approved', 'moved src/legacy/logo.svg -> docs/logo.svg -- approved', 'moved lib -> pkg -- approved')
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[1], rows[2], rows[3][0][0], rows[4][0]), (1, ['0'], ['0'], '2', '2'))
        self.assertEqual(rows[5], ['1', '  moved lib -> pkg -- approved'])

    def test_a_move_onto_another_file_stops(self):
        self.store('before')
        self.move()
        self.store('after')
        self.accept('moved src/legacy/logo.svg -> src/legacy/notes.md -- wrong')
        self.stops('accepted.txt: the moves lead two entries to one name, files/src/legacy/notes.md', 'compare', self.record)

    def test_a_move_leaves_built_files_and_other_lists_alone(self):
        self.collect('src/legacy/a.js')
        put(self.tmp, 'after.txt', 'src/old/a.js')
        self.store('before', 'site=' + self.build({'src/legacy/a.js': 'a'}), '--list', f'routes={self.tests}', '--list', f'tests={self.tests}')
        self.move()
        self.store('after', 'site=' + self.build({'src/legacy/a.js': 'a'}), '--list', f'routes={self.tests}', '--list', f'tests={self.tmp}/after.txt')
        self.accept('moved src/legacy -> src/old -- approved')
        self.assertEqual(self.compare()[0], 0)

    def test_a_collected_test_is_gone(self):
        self.store('before', *self.collect('a.test.js > one', 'a.test.js > two', 'a.test.js > two'))
        put(self.repo, 'src/new.txt', 'x')
        commit(self.repo)
        self.store('after', *self.collect('a.test.js > two', 'b.test.js > one'))
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[1][1:], rows[3][2]), (1, [f'  missing {sha("1 times")[:12]} tests/a.test.js > one'], '      was 2 times, is 1 times'))
        self.assertEqual([row.split(' ', 4)[-1] for row in rows[2][1:]], ['files/src/new.txt', 'tests/b.test.js > one'])

    def test_a_list_from_windows(self):
        for role, text in (('before', b'one\r\ntwo\r\n'), ('after', b'one\ntwo\n')):
            with open(self.tests, 'wb') as fh:
                fh.write(text)
            self.store(role, '--list', f'tests={self.tests}')
        self.assertEqual(self.compare()[0], 0)

    def test_a_list_of_names_and_values(self):
        self.store('before', *self.collect('{"index.html": "aa", "n": 3}'))
        self.store('after', *self.collect('{"index.html": "ab",', '"n": 4}'))
        code, rows, _ = self.compare()
        self.assertEqual((code, rows[3][1:]), (1, [f'  changed {sha("ab")[:12]} tests/index.html', '      was aa, is ab',
                                                f'  changed {sha("4")[:12]} tests/n', '      was 3, is 4']))
        self.assertIn(', 1 in tests\n', self.store('after', *self.collect('["a"]')))

    def test_the_links_it_reads(self):
        put(self.repo, 'docs/a b.txt', 'x')
        text = ('[a](../src/legacy) [b](<a b.txt>) [c]( c%20d.txt#top ) [d](/docs/guide.md?x=1) [f](..) [g](../../far)\n'
                '[h]: guide.md "Title"\n  [i]: no.md\n<a href="i.html"><img alt="k.png" src = \'j.png\'> [z](#top) [y](https://e.com/a.md) [x](mailto:me) [w](//e.com/x) [v](?q)\n')
        want = {'src/legacy': 'there', 'docs/a b.txt': 'there', 'docs/c d.txt': 'leads nowhere', 'docs/guide.md': 'there', '.': 'there', '../far': 'leads nowhere',
                'docs/no.md': 'leads nowhere', 'docs/i.html': 'leads nowhere', 'docs/j.png': 'leads nowhere'}
        for name in ('docs/x.md', 'docs/x.HTML', 'docs/x.htm', 'docs/x.mdx', 'docs/x.txt'):
            put(self.repo, name, text)
        with open(os.path.join(self.repo, 'docs/x.md'), 'ab') as fh:
            fh.write(b'caf\xe9')
        os.symlink('no.md', os.path.join(self.repo, 'docs/dead.md'))
        self.store('before')
        with open(os.path.join(self.record, 'before-1.json')) as fh:
            found = json.load(fh)['entries']
        for name in ('docs/x.md', 'docs/x.HTML', 'docs/x.htm', 'docs/x.mdx'):
            with self.subTest(name):
                self.assertEqual({key.split(' > ')[1]: item for key, item in found.items() if key.startswith(f'links/{name} > ')}, want)
        self.assertFalse([key for key in found if key.startswith('links/docs/x.txt')])
        self.assertEqual(found['files/docs/dead.md'], 'link to no.md')

    def test_files_as_they_are_on_disk(self):
        code, out, err = run(co, 'store', '--repo', os.path.join(self.repo, 'docs'), '--to', self.record, '--as', 'before')  # from a folder inside
        self.assertEqual((code, err), (0, ''))
        os.rename(os.path.join(self.repo, 'src/legacy'), os.path.join(self.repo, 'src/old'))
        put(self.repo, 'dist/x.txt', 'ignored')
        self.store('after')
        _, rows, out = self.compare()
        self.assertEqual([row.split(' ')[4] for row in rows[2][1:] if 'files/' in row], ['files/src/old/logo.svg', 'files/src/old/notes.md'])
        self.assertEqual([row.split(' ')[4] for row in rows[1][1:] if 'files/' in row], ['files/src/legacy/logo.svg', 'files/src/legacy/notes.md'])
        self.assertNotIn('dist/x.txt', out)


class Uses(Case):
    def setUp(self):
        super().setUp()
        self.sides({}, {}, after=[{}])
        self.path = os.path.join(self.record, 'uses.txt')
        shutil.rmtree(os.path.join(self.repo, 'dist'))  # or the map lists the built pages too

    def write(self, *rows):
        with open(self.path, 'w') as fh:
            fh.write('\n'.join(rows))

    def test_without_a_list(self):
        self.assertIn('\nUSES THAT NO BUILD COVERS: no list. That does not say that there are none.\n', self.compare()[2])

    def test_the_result_names_what_was_not_tried(self):
        self.write('not tried: the feed reader', 'tried: the start page -- opened it, all pictures there', '# mine', '',
                   'cannot try: the store page -- needs a login; the owner opens it after the release', 'not tried: the printer -- is away')
        code, _, out = self.compare()
        self.assertEqual(code, 0)
        self.assertIn('\nUSES THAT NO BUILD COVERS: 1 tried, 1 cannot try, 2 not tried\n  tried: the start page -- opened it, all pictures there\n'
                      '  cannot try: the store page -- needs a login; the owner opens it after the release\n\nNOT LOOKED AT\n', out)
        self.assertTrue(out.endswith('accepted lines\n  not tried: the feed reader\n  not tried: the printer\n'), out)

    def test_a_line_that_says_too_little_stops(self):
        for row in ('tried: the start page', 'cannot try: the store page', 'works: the start page -- yes', 'tried:', 'the start page'):
            with self.subTest(row):
                self.write('not tried: x', row)
                self.stops('uses.txt, line 2: write `not tried: use`, `tried: use -- how, and what came out` or `cannot try: use -- why`: ' + row, 'compare', self.record)

    def mentions(self, *args):
        code, out, _ = run(pm, '--repo', self.repo, *args, 'src/legacy')
        self.assertEqual(code, 0)
        put(self.tmp, 'first.txt', out)
        return os.path.join(self.tmp, 'first.txt')

    def added(self, n):
        return (f'{n} uses added to {self.path}\n'
                '  left out: 1 rows with a pattern such as `*.md`, which names no folder and can match after the move too\n')

    def test_from_the_map_of_mentions(self):
        put(self.repo, 'run.sh', 'cp src/legacy/logo.svg src/legacy/notes.md out\n' + 'ls src/legacy -- all\n' * 9)
        put(self.repo, 'all.sh', 'ls *.md\n')
        put(self.repo, 'a.js', "import './src/legacy/logo.svg'\n")
        put(self.repo, 'CHANGELOG.md', 'src/legacy\n')
        put(self.repo, 'b -- c.sh', 'ls src/legacy -- all\n')
        commit(self.repo)
        first = self.mentions('--limit', '0')
        self.assertEqual(run(co, 'uses', '--to', self.record, '--mentions', first)[0], 0)  # without a list so far
        self.write('tried: the start page -- opened it')
        code, out, err = run(co, 'uses', '--to', self.record, '--mentions', first)
        self.assertEqual((code, out, err), (0, self.added(3), ''))
        want = ['tried: the start page -- opened it',
                'not tried: text for agents (and people): docs/guide.md  ../src/legacy/logo.svg  -> src/legacy/logo.svg',
                'not tried: path in settings or scripts: b \\-- c.sh  src/legacy  -> src/legacy',
                'not tried: path in settings or scripts: run.sh  src/legacy  -> src/legacy and 2 more']
        with open(self.path) as fh:
            text = fh.read()
        self.assertEqual([row for row in text.split('\n') if row], want)
        self.assertTrue(text.endswith('\n'))  # so that a line added by hand stands alone
        want[2] = want[2].replace('not tried', 'tried') + ' -- ran it'
        self.write(*want)
        put(self.repo, 'c.sh', 'ls src/legacy\n')
        self.assertEqual(run(co, 'uses', '--to', self.record, '--mentions', self.mentions('--limit', '0'))[1], self.added(1))
        out = self.compare()[2]
        self.assertIn('BUILD COVERS: 2 tried, 0 cannot try, 3 not tried\n', out)

    def test_an_output_that_cannot_be_used(self):
        for i in range(3):
            put(self.repo, f'{i}.sh', 'ls src/legacy\n')
        first = self.mentions('--limit', '1')
        self.stops('rows are left out. Run path_mentions.py with --limit 0.', 'uses', '--to', self.record, '--mentions', first)
        for text in ('hello\n', 'MENTIONS OF x\n', 'x\nWHO ELSE IS THERE\n'):
            put(self.tmp, 'first.txt', text)
            self.stops(f'--mentions {first}: not the output of path_mentions.py', 'uses', '--to', self.record, '--mentions', first)
        put(self.tmp, 'first.txt', 'MENTIONS OF x\n\nsearch pattern: 1\n  a break\n  no row\n\nWHO ELSE IS THERE\n')
        self.stops('cannot read this row:   no row', 'uses', '--to', self.record, '--mentions', first)
        self.stops(f'{self.tmp}: no list from before the move', 'uses', '--to', self.tmp, '--mentions', first)


if __name__ == '__main__':
    unittest.main()
