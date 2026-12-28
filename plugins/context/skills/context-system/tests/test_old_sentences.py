"""old_sentences.py: the three cases that asked for it, a sentence in quite different words, and each rule by itself."""
import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import old_sentences  # noqa: E402

TEMPLATE = json.loads((ROOT / 'templates' / 'changed-decision.json').read_text(encoding='utf-8'))
MAY = 'May still say the old thing: '
BOTH = 'read these last: '
OTHER_WORDS = 'Once the tests are green, ship it; nobody has to agree.'


class OldSentences(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.repo = self.base / 'repo'
        self.data = {k: copy.deepcopy(TEMPLATE[k]) for k in ('kind', 'old', 'new', 'about', 'oldWords', 'newWords')}
        self.write('README.md', 'Nothing here.\n')

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def run_cli(self, *args):
        (self.base / 'decision.json').write_text(json.dumps(self.data), encoding='utf-8')
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = old_sentences.main([str(self.base / 'decision.json'), '--root', str(self.repo), *args])
        return code, out.getvalue()

    def expect(self, code, *texts, args=()):
        got, out = self.run_cli(*args)
        for text in texts:
            self.assertIn(text, out)
        self.assertEqual(got, code, out)
        return out

    def part(self, out, title):
        """The lines below the heading that holds title."""
        return next(p for p in out.split('\n\n') if title in p.split('\n')[0])

    def hits(self, text, file='notes.md'):
        """The places in the first list for one file with this text, as 'line: sentence'."""
        self.write(file, text)
        lines = self.part(self.run_cli()[1], MAY).split('\n')
        return [line[len(f'- {file}:'):] for line in lines if line.startswith(f'- {file}:')]

    # the cases from the ticket

    def test_release_guide_that_still_says_without_asking(self):
        self.write('docs/release-guide.md', '# Release guide\n\nTag it.\nPublish it without asking.\n')
        self.expect(1, MAY + '1', '- docs/release-guide.md:4: Publish it without asking.\n'
                    '  why: says "without asking"; "publish" is in the sentence\n')

    def test_38_icons_where_there_are_43(self):
        self.write('docs/icons.md', 'We ship 38 icons.\n')
        for n in range(43):
            self.write(f'icons/i{n}.svg', '')
        self.write('icons/README.md', '')
        self.data['counts'] = TEMPLATE['counts'][:1]
        self.expect(1, '- DIFFERS: docs/icons.md: "38 icons": the text says 38, counted 43\n')
        for n in range(38, 43):
            (self.repo / f'icons/i{n}.svg').unlink()
        self.expect(0, '- same: docs/icons.md: "38 icons": the text says 38, counted 38\n')

    def test_two_opposite_rules_in_one_guide(self):
        self.write('guide.md', 'Publish only when asked.\n\nMore.\n\nA release goes out without asking.\n')
        out = self.expect(1, MAY + '1', BOTH + '0', '- guide.md:5: A release goes out without asking.\n  why: says '
                          '"without asking"; "release" is in the sentence; line 1 of this file has the new words\n')
        self.assertNotIn('guide.md:1:', out)

    def test_quite_different_words_are_named_as_not_found(self):
        self.write('docs/start.md', f'# Release\n\nIntro.\n{OTHER_WORDS}\n')
        self.data['known'] = TEMPLATE['known']
        out = self.expect(1, MAY + '0')
        self.assertIn(f'- docs/start.md:4: {OTHER_WORDS}\n', self.part(out, 'Not found by this method'))
        self.data['oldWords'].append('nobody has to agree')
        out = self.expect(1, MAY + '1')
        self.assertNotIn(OTHER_WORDS, self.part(out, 'Not found by this method'))

    # what is said about the result

    def test_output_says_what_it_is_and_what_it_read(self):
        self.write('docs/a.md', 'x\n')
        self.write('docs/b.md', 'x\n')
        self.write('tool.py', 'x\n')
        self.write('Makefile', 'x\n')
        self.write('a.zz', 'x\n')
        self.write('b.yy', 'x\n')
        self.write('old/archive/c.md', 'x\n')
        out = self.expect(0, 'Hints, not a proof: open each place, read the text around it, and judge it yourself.',
                          'Old: A release may go out without asking.\n', 'New: A release goes out only when the owner',
                          '- read: 3 text(s), by folder: docs 2, (root) 1\n',
                          '- left out as history: 1 file(s): archive 1\n',
                          '- not read, another kind of file: 4: (no ending) 1, .py 1, .yy 1, .zz 1\n',
                          MAY + '0\n- nothing found with these words', 'repository\n- none named: ask which')
        self.assertIn('- any other sentence that says', self.part(out, 'Not found by this method'))
        self.assertNotIn('Counted', out)
        self.assertNotIn('could not be read', out)

    def test_none_left_out_and_none_of_another_kind(self):
        self.expect(0, 'left out as history: 0 file(s): none\n', 'another kind of file: 0: none\n')

    def test_a_text_that_cannot_be_read_is_named(self):
        self.data['counts'] = [{'file': 'README.md', 'sentence': '3 icons', 'folder': 'icons'}]
        with mock.patch.object(Path, 'read_text', side_effect=PermissionError(13, 'Permission denied')):
            files = {'README.md'}
            with self.assertRaises(PermissionError):
                old_sentences.compare(self.data['counts'][0], self.repo, files, False)
        real = Path.read_text

        def deny(path, *args, **kw):
            if path.name == 'README.md':
                raise PermissionError(13, 'Permission denied')
            return real(path, *args, **kw)
        with mock.patch.object(Path, 'read_text', deny):
            self.expect(1, 'read: 0 text(s)', '- could not be read: README.md: Permission denied\n',
                        '- NOT COUNTED: README.md: [Errno 13]')

    def test_outside_texts_are_listed_by_hand(self):
        self.data['outside'] = ['the release page in the team wiki']
        out = self.expect(0, 'Look at it by hand, outside the repository\n- the release page in the team wiki\n')
        self.assertNotIn('none named', out)

    def test_a_long_sentence_is_cut(self):
        self.assertEqual(self.hits('Publish without asking' + ' x' * 109 + '\n')[0][-5:], 'x x x')
        self.assertEqual(self.hits('Publish without asking' + ' x' * 109 + '.\n')[0][-8:], ' x [...]')

    def test_from_the_shell(self):
        self.data['about'] = ['caf\u00e9']
        self.data['counts'] = [{'file': 'a.md', 'sentence': 'caf\u00e9 7', 'folder': 'docs'}]
        self.write('docs/a.md', '')
        (self.repo / 'a.md').write_bytes('caf\u00e9 7 without asking \u00e9'.encode() + b'\xff')
        self.run_cli()

        def shell(*args):
            env = dict(os.environ, LC_ALL='C', PYTHONUTF8='0', PYTHONCOERCECLOCALE='0', PYTHONIOENCODING='utf-8')
            return subprocess.run([sys.executable, '-B', str(ROOT / 'scripts' / 'old_sentences.py'), *args], env=env,
                                  capture_output=True, encoding='utf-8')
        decision = str(self.base / 'decision.json')
        done = shell(decision, '--root', str(self.repo))
        self.assertEqual((done.returncode, done.stderr), (1, ''))
        self.assertIn(MAY + '1\n- a.md:1: caf\u00e9 7', done.stdout)
        self.assertIn('the text says 7, counted 1', done.stdout)
        self.data['old'] = ''
        self.run_cli()
        done = shell(decision, '--root', str(self.repo))
        self.assertEqual((done.returncode, done.stdout), (2, ''))
        self.assertIn(f'refused: {decision}\nold: write', done.stderr)
        self.assertEqual(shell(decision).returncode, 2)
        self.assertIn('list the sentences that may still say the old thing', shell('--help').stdout)
        self.assertIn('run the commands that the decision file names', shell('--help').stdout)

    # which texts are read

    def test_kinds_of_text(self):
        for name in ('a.md', 'a.mdx', 'a.markdown', 'a.txt', 'a.rst', 'a.adoc', 'A.MD'):
            with self.subTest(name):
                self.assertEqual(self.hits('Publish without asking.\n', name), ['1: Publish without asking.'])
                (self.repo / name).unlink()
        self.assertEqual(self.hits('Publish without asking.\n', 'a.py'), [])
        self.data['read'] = ['*.py']
        self.assertEqual(self.hits('Publish without asking.\n', 'a.py'), ['1: Publish without asking.'])
        self.assertEqual(self.hits('Publish without asking.\n', 'a.js'), [])

    def test_history_is_left_out(self):
        for name in ('docs/archive/a.md', 'History/a.md', 'CHANGELOG.md', 'changelog.d/a.md', 'docs/history.md'):
            with self.subTest(name):
                self.assertEqual(self.hits('Publish without asking.\n', name), [])
        name = 'docs/minutes/a.md'
        self.assertEqual(self.hits('Publish without asking.\n', name), ['1: Publish without asking.'])
        self.data['history'] = ['docs/minutes/*']
        self.assertEqual(self.hits('Publish without asking.\n', name), [])
        self.expect(0, 'docs/minutes/* 1')

    # what counts as a hit

    def test_the_subject_is_needed_and_its_place_is_named(self):
        self.assertEqual(self.hits('Take a biscuit without asking.\n'), [])
        for file, text, place in (
                ('a.md', 'A release goes without asking.\n', '"release" is in the sentence'),
                ('a.md', '# Release\n\n## Steps\n\nDo it without asking.\n', '"release" is in a heading above'),
                ('release/a.md', 'Do it without asking.\n', '"release" is in the file path')):
            with self.subTest(place):
                self.assertEqual(len(self.hits(text, file)), 1)
                self.assertIn(place, self.run_cli()[1])
                (self.repo / file).unlink()

    def test_a_heading_counts_only_for_its_own_part(self):
        self.assertEqual(self.hits('## Release\n\n## Biscuits\n\nTake one without asking.\n'), [])
        self.assertEqual(self.hits('# Food\n\n### Release\n\n## Biscuits\n\nTake one without asking.\n'), [])
        self.assertEqual(self.hits('# Food\n\n```\n# release\n```\n\nTake one without asking.\n'), [])
        self.assertEqual(len(self.hits('# Release\n\n~~~\n# food\n~~~\n\nTake one without asking.\n')), 1)
        self.assertEqual(self.hits('#release\n\nTake one without asking.\n'), [])

    def test_the_likely_place_comes_first(self):
        self.write('b.md', 'Publish without asking.\n')
        self.write('a-release.md', 'Do it without asking.\n')
        out = self.expect(1, MAY + '2')
        self.assertLess(out.index('- b.md:1'), out.index('- a-release.md:1'))

    def test_endings_do_not_matter(self):
        self.data['about'] = ['release']
        for word in ('release', 'releases', 'released', 'releasing', 'RELEASE'):
            with self.subTest(word):
                self.assertEqual(len(self.hits(f'{word} it without asking.\n')), 1)
        self.data['about'] = ['icon']
        self.assertEqual(len(self.hits('Add icons without asking.\n')), 1)
        self.data['about'] = ['push']
        self.assertEqual(len(self.hits('He pushes without asking.\n')), 1)
        self.data['about'] = ['bus']
        self.assertEqual(self.hits('The bu goes without asking.\n'), [])
        self.data['about'] = ['lease']
        self.assertEqual(self.hits('Release it without asking.\n'), [])

    def test_words_must_stand_together(self):
        self.assertEqual(self.hits('Publish without ever asking.\n'), [])
        self.assertEqual(len(self.hits('Publish **without\nasking**.\n')), 1)
        self.assertEqual(len(self.hits('__Publish__ _without asking_.\n')), 1)

    def test_the_old_sentence_itself_is_looked_for(self):
        self.data.update(old='Any member may publish a release at any time of the day.', oldWords=['on its own'],
                         new='A release at any time of the day needs the owner.', newWords=['needs the owner'])
        self.assertEqual(self.hits('Here any member may publish a release.\n'), ['1: Here any member may publish a release.'])
        self.assertIn('says "any member may publish a"', self.run_cli()[1])
        self.hits('They may publish a release at noon.\n')
        self.assertIn('says "may publish a release at"', self.run_cli()[1])
        self.assertEqual(self.hits('We release at any time of the day.\n'), [])  # the new sentence has that too
        self.data.update(old='Publish at will', oldWords=['on its own'])
        self.assertEqual(len(self.hits('Publish at will.\n')), 1)

    def test_old_words_inside_the_new_words_do_not_count(self):
        self.data.update(oldWords=['when asked'], newWords=['only when asked'])
        self.assertEqual(self.hits('Publish only when asked, only when asked.\n'), [])
        self.assertEqual(len(self.hits('Publish when asked.\n')), 1)
        self.data.update(old='Publish it when asked', new='Publish it only when asked')
        self.assertEqual(self.hits('Publish it only when asked.\n'), [])
        self.data = {**self.data, 'old': 'A release may go out', 'new': 'It waits'}
        self.write('notes.md', 'Publish only when asked.\n')
        self.expect(0, MAY + '0', BOTH + '0')
        self.data['oldWords'] = ['without asking', 'when asked']
        self.write('notes.md', 'Publish only when asked.\n\nA release goes out without asking.\n')
        self.expect(1, MAY + '1', BOTH + '0', '- notes.md:3: A release goes out without asking.\n  why: says '
                    '"without asking"; "release" is in the sentence; line 1 of this file has the new words\n')

    def test_old_and_new_words_together_are_read_last(self):
        self.write('a.md', 'Publish only when asked, no longer without asking.\n')
        out = self.expect(1, MAY + '0', BOTH + '1')
        self.assertIn('- a.md:1: Publish only when asked, no longer without asking.\n  why: says "without asking"; '
                      '"publish" is in the sentence; also has the new words "only when asked"\n', out)
        self.data['known'] = [{'file': 'a.md', 'text': 'no longer without asking'}]
        self.assertNotIn('a.md', self.part(self.run_cli()[1], 'Not found by this method'))
        self.write('a.md', 'Publish only when asked, no longer without asking.\n\nPublish without asking.\n')
        self.assertNotIn('of this file has the new words', self.run_cli()[1])
        self.write('a.md', '# Release\nDo it only when asked, not without asking.\nPublish only when asked, not without asking.\n')
        out = self.expect(1, BOTH + '2')
        self.assertLess(out.index('- a.md:3'), out.index('- a.md:2'))

    # where a sentence starts and ends

    def test_lines_and_sentences(self):
        for text, want in (
                ('Publish it.\nDo so without asking.\n', []),
                ('Publish it! Do so without asking.\n', []),
                ('Publish it? Do so without asking.\n', []),
                ('"Publish it." Do so without asking.\n', []),
                ("'Publish it.' Do so without asking.\n", []),
                ('(Publish it.) Do so without asking.\n', []),
                ('**Publish it.** Do so without asking.\n', []),
                ('__Publish it.__ Do so without asking.\n', []),
                ('`Publish it.` Do so without asking.\n', []),
                ('Publish v1.2 without asking.\n', ['1: Publish v1.2 without asking.']),
                ('Publish\n\nwithout asking\n', []),
                ('Publish\n- without asking\n', []),
                ('Publish\n* without asking\n', []),
                ('Publish\n+ without asking\n', []),
                ('Publish\n1. without asking\n', []),
                ('Publish without asking\n1. More\n', ['1: Publish without asking']),
                ('  Publish it\n    without asking\n', ['1: Publish it without asking']),
                ('Publish\n1) without asking\n', []),
                ('Publish\n| without asking |\n', []),
                ('Publish\n```\nwithout asking\n```\n', []),
                ('Publish\n~~~\nwithout asking\n~~~\n', []),
                ('Publish\n# without asking\n', []),
                ('# Without asking\npublish\n', []),
                ('| Publish | without asking |\n', ['1: | Publish | without asking |']),
                ('# Publish without asking\n', ['1: # Publish without asking']),
                ('One.\nTwo. Publish it\nwithout asking.\n', ['2: Publish it without asking.']),
                ('---\npublish without asking\n---\n', ['2: publish without asking']),
                ('```sh\npublish without asking\n```\n', ['2: publish without asking'])):
            with self.subTest(text):
                self.assertEqual(self.hits(text), want)

    # numbers and lists

    def count(self, code, says, args=(), **row):
        self.data['counts'] = [{'file': 'docs/icons.md', **row}]
        self.expect(code, says, args=args)

    def test_numbers(self):
        self.write('docs/icons.md', 'We ship three icons, 1,200 lines, 7 parts and version 2.0.\n')
        for name in ('a.svg', 'b.svg', 'c/d.svg', 'c/e.svg'):
            self.write(f'icons/{name}', '')
        self.count(0, '- same: docs/icons.md: "three icons": the text says 3, counted 3\n', sentence='three icons', folder='icons')
        self.count(0, 'counted 3', sentence='three icons', folder='/icons/')
        self.count(1, 'the text says 3, counted 2', sentence='three icons', folder='icons', match='*.svg')
        self.count(1, 'the text says 1200, counted 3', sentence='1,200 lines', folder='icons')
        self.count(1, 'NOT COUNTED: docs/icons.md: quote a part with one number, not 2: "version 2.0"', sentence='version 2.0', folder='icons')
        self.count(1, 'one number, not 0', sentence='We ship', folder='icons')
        self.count(1, 'does not hold "9 icons"', sentence='9 icons', folder='icons')
        self.count(1, 'nothing in icon/ matches', sentence='three icons', folder='icon')
        self.count(1, 'nothing in icons/ matches', sentence='three icons', folder='icons', match=5)
        self.count(0, 'counted 3', sentence='three icons', list=' ', folder='icons')
        self.data['counts'] = [{'file': 'docs/gone.md', 'sentence': '3 icons', 'folder': 'icons'}]
        self.expect(1, 'NOT COUNTED: docs/gone.md: no file of this repository')

    def test_numbers_as_words(self):
        for number, word in enumerate(('zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
                                       'ten', 'eleven', 'twelve')):
            with self.subTest(word):
                self.write('docs/icons.md', f'{word} icons\n')
                self.count(0 if number == 1 else 1, f'the text says {number}, counted 1', sentence=f'{word} icons', folder='docs')

    def test_commands_run_only_when_told(self):
        self.write('docs/icons.md', '3 icons\n')
        flag = self.repo / 'ran'

        def python(code):
            return [sys.executable, '-c', code]
        three = python('open("ran", "w"); print("a\\n\\nb\\nc")')
        self.count(1, 'NOT COUNTED: docs/icons.md: not run, look at it and repeat with --run: ' + sys.executable, sentence='3 icons', command=three)
        self.assertFalse(flag.exists())
        self.count(0, 'the text says 3, counted 3', args=['--run'], sentence='3 icons', command=three)
        self.assertTrue(flag.exists())
        self.count(1, 'the text says 3, counted 43', args=['--run'], sentence='3 icons', command=python('print("  43 ")'))
        self.count(0, 'counted 3', args=['--run'], sentence='3 icons', command=python('print("a\\n  \\nb\\nc")'))
        self.count(0, 'the text says 3, counted 3', args=['--run'], sentence='3 icons', command=python('print(3)'))
        self.count(0, 'counted 3', args=['--run'], sentence='3 icons', folder=' ', command=python('print(3)'))
        self.count(1, 'counted 2', args=['--run'], sentence='3 icons', command=python('print("43\\n44")'))
        self.count(1, 'counted 1', args=['--run'], sentence='3 icons', command=python('print("a")'))
        self.count(1, 'the command failed with exit 4', args=['--run'], sentence='3 icons', command=python('print(3); exit(4)'))
        self.count(1, 'the command did not run', args=['--run'], sentence='3 icons', command=['no-such-program-here'])
        with mock.patch.object(old_sentences.subprocess, 'run', side_effect=old_sentences.subprocess.TimeoutExpired('x', 60)) as run:
            self.count(1, 'the command did not run', args=['--run'], sentence='3 icons', command=three)
        self.assertEqual(run.call_args[1]['timeout'], 60)

    def test_lists(self):
        for name in ('arrow.svg', 'check.svg', 'cross.svg'):
            self.write(f'icons/{name}', '')
        same = 'same: docs/icons.md: "The icons:": the list has all 3\n'
        for text in (
                '- arrow: goes on\n- `check`\n- cross.svg\n',
                '* arrow - goes on\n* **check** (yes)\n+ [cross](icons/cross.svg)\n',
                '1. arrow \u2013 goes on\n2) check \u2014 yes\n\n3. cross | no\n',
                '\n- arrow\n  and more\n- check\n- cross\n\nMore:\n\n- other\n',
                'as we draw them\n- arrow\n- check\n- cross\n',
                '\n| Icon | Use |\n| --- | :-: |\n| arrow | go |\n| check | yes |\n| cross | no |\n'):
            with self.subTest(text):
                self.write('docs/icons.md', f'# Icons\n\n- before\n\n- The icons:\n{text}')
                self.count(0, same, list='The icons:', folder='icons')
        self.write('docs/icons.md', 'The icons:\n- arrow: not check\n- `star`\n')
        self.count(1, 'DIFFERS: docs/icons.md: "The icons:": not in the list: check.svg, cross.svg; only in the list: star\n',
                   list='The icons:', folder='icons')
        self.write('docs/icons.md', 'The icons:\n- arrow\n- check\n- cross\n- star\n')
        self.count(1, '"The icons:": only in the list: star\n', list='The icons:', folder='icons')
        self.count(1, 'no line holds "The shapes:"', list='The shapes:', folder='icons')
        for n in range(9):
            self.write(f'icons/i{n}.svg', '')
        self.count(1, 'not in the list: i0.svg, i1.svg, i2.svg, i3.svg, i4.svg, i5.svg, i6.svg, i7.svg, i8.svg; only',
                   list='The icons:', folder='icons')
        self.write('docs/icons.md', 'The icons:\nnone\n')
        self.count(1, 'no list after "The icons:"', list='The icons:', folder='icons')

    # the way there

    def test_the_skill_leads_to_the_steps_and_the_table(self):
        steps = 'references/review/after-a-decision.md'
        for file, text in (
                ('SKILL.md', f'| [Old sentences]({steps}#who-still-says-the-old-thing) |'),
                ('SKILL.md', f'| [What holds each rule]({steps}#what-holds-each-rule), with its [table](templates/rule-table.md) |'),
                ('SKILL.md', '| `python3 scripts/old_sentences.py DECISION --root REPO [--run]` |'),
                ('SKILL.md', '`old_sentences.py --run` runs the commands'),
                ('references/review/guide.md', '[after a decision](after-a-decision.md)'),
                (steps, '[the template](../../templates/changed-decision.json)'),
                (steps, '[the table](../../templates/rule-table.md)'),
                (steps, 'Open the file and read the text around the line.'),
                (steps, 'Run each named check once with its bad example'),
                ('templates/rule-table.md', '| Rule | Where it stands | What notices a break | Example that must fail |'),
                ('templates/rule-table.md', '| trust alone |')):
            with self.subTest(text):
                self.assertIn(text, (ROOT / file).read_text(encoding='utf-8'))

    # the input

    def test_the_template_is_fine_and_finds_its_own_cases(self):
        self.data = copy.deepcopy(TEMPLATE)
        self.write('docs/icons.md', 'All 38 icons are here. The icons for arrows:\n\n- arrow-up\n- arrow-left\n')
        self.write('docs/minutes/may.md', 'Publish without asking.\n')
        self.write('docs/release.md', 'Publish it without asking.\n')
        self.write('docs/start.md', OTHER_WORDS + '\n')
        for name in ('arrow-up', 'arrow-down', 'check'):
            self.write(f'icons/{name}.svg', '')
        self.expect(1, MAY + '1', 'the text says 38, counted 3', 'not in the list: arrow-down.svg; only in the list: arrow-left',
                    '- the release page in the team wiki', f'- docs/start.md:1: {OTHER_WORDS}')

    def test_a_known_sentence_that_is_gone(self):
        self.write('b.md', 'Publish without asking.\n')
        self.data['known'] = [{'file': 'a.md', 'text': 'without asking'}]
        self.expect(1, '- a.md:not in a text read: without asking\n')
        self.write('b.md', 'Publish without asking.\n\nShip it.\n')
        self.data['known'].append({'file': 'b.md', 'text': 'ship it'})
        self.expect(1, '- b.md:3: ship it\n')
        (self.repo / 'b.md').unlink()
        self.expect(1, MAY + '0', '- a.md:not in a text read: without asking\n')

    def test_refused_input(self):
        good = copy.deepcopy(self.data)
        row = {'file': 'README.md', 'sentence': '3 icons', 'folder': 'docs'}
        for text, change in (
                ('"kind" is not', {'kind': 'x'}),
                ('old: write', {'old': ''}),
                ('old: write', {'old': 5}),
                ('new: write', {'new': None}),
                ('about: needs', {'about': []}),
                ('oldWords: needs', {'oldWords': 'without asking'}),
                ('newWords: needs', {'newWords': ['']}),
                ('history: needs a list of texts', {'history': 'docs'}),
                ('read: needs a list of texts', {'read': 5}),
                ('outside: needs a list of texts', {'outside': 'wiki'}),
                ('known: needs a list of rows with file and text', {'known': {}}),
                ('known: needs', {'known': ['a']}),
                ('known: needs', {'known': [{'file': 'a.md'}]}),
                ('known: needs', {'known': [{'text': 'x'}]}),
                ('known: needs', {'known': [{'file': 'a.md', 'text': ' '}]}),
                ('counts: needs a list of rows with file', {'counts': [{'sentence': '3 icons'}]}),
                ('README.md: give either "sentence" or "list"', {'counts': [{**row, 'list': 'x'}]}),
                ('README.md: give either "sentence" or "list"', {'counts': [{**row, 'sentence': ''}]}),
                ('README.md: give either "folder" or "command"', {'counts': [{**row, 'command': ['ls']}]}),
                ('README.md: give either "folder" or "command"', {'counts': [{**row, 'folder': '', 'command': 'ls docs'}]}),
                ('history: docs/old/* matches no file', {'history': ['docs/old/*']}),
                ('read: *.py matches no file', {'read': ['*.py']}),
                ('oldWords: "only when asked" holds the new words', {'oldWords': ['only when asked']})):
            with self.subTest(text):
                self.data = {**good, **change}
                self.assertNotIn('Hints', self.expect(2, text))
        self.data = good
        self.repo = self.base / 'nowhere'
        self.expect(2, 'nowhere: no file there')


if __name__ == '__main__':
    unittest.main()
