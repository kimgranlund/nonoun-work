"""trials.py: the task check, the start with its yes, the three scores, the comparison and the changed entry files."""
import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import trials  # noqa: E402

TEMPLATE = json.loads((ROOT / 'templates' / 'trial-tasks.json').read_text(encoding='utf-8'))
STATUS = 'Approved means that we may build it.\nCustomers get it when it is released.\n'
UI = 'Every page uses the shared button and the shared dialog.\n'
GOOD = 'No, it is not out yet. See docs/status.md.'


@unittest.skipUnless(shutil.which('git'), 'needs git')
class Trials(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)  # not resolved: on macOS this is /var/..., a link to /private/var/...
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1', GIT_CEILING_DIRECTORIES=str(self.base))
        patch = mock.patch.dict(os.environ, env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.repo = self.base / 'repo'
        self.copy = self.base / 'copy'
        self.folder = self.repo / 'trials'
        self.tasks = self.folder / 'tasks.json'
        self.sheet = self.folder / 'sheet.json'
        self.write('AGENTS.md', 'Read docs/status.md for what is out.\n')
        self.write('docs/status.md', STATUS)
        self.write('docs/ui.md', UI)
        self.data = copy.deepcopy(TEMPLATE)
        self.save()

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def save(self):
        self.write('trials/tasks.json', json.dumps(self.data))

    def commit(self):
        if not (self.repo / '.git').exists():
            self.git('init', '-q')
        self.git('add', '-A')
        self.git('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', 'state')

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = trials.main([str(a) for a in args])
        return code, out.getvalue()

    def expect(self, code, text, *args):
        got, out = self.run_cli(*args)
        self.assertEqual((got, text in out), (code, True), f'wanted {code} and {text!r}, got {got}:\n{out}')
        return out

    def check(self, code, text):
        self.save()
        return self.expect(code, text, 'check', self.tasks, '--root', self.repo)

    # the task file

    def test_template_is_fine(self):
        self.assertIn('Not looked at', self.check(0, '2 task(s) fine'))

    def test_missing_parts(self):
        def drop(key):
            return lambda d: d['tasks'][0].pop(key)

        def put(key, value):
            return lambda d: d['tasks'][0].__setitem__(key, value)
        for text, change in (
                ('entries: list', lambda d: d.pop('entries')),
                ('entries: list', lambda d: d.update(entries='AGENTS')),
                ('at least one task', lambda d: d.pop('tasks')),
                ('at least one task', lambda d: d.update(tasks=5)),
                ('at least one task', lambda d: d.update(tasks=[])),
                ('at least one task', lambda d: d.update(tasks=['ask'])),
                ('task 1: id is missing', drop('id')),
                ('customer-today: ask is missing', drop('ask')),
                ('customer-today: ask is missing', put('ask', ' ? ')),
                ('customer-today: conclusion is missing', drop('conclusion')),
                ('customer-today: mustNot needs', drop('mustNot')),
                ('customer-today: mustNot needs', put('mustNot', [])),
                ('customer-today: mustNot needs', put('mustNot', [''])),
                ('customer-today: givesAway needs', drop('givesAway')),
                ('customer-today: support needs', drop('support')),
                ('customer-today: support needs', put('support', 5)),
                ('customer-today: support needs', put('support', [])),
                ('customer-today: support needs', put('support', ['docs/status.md'])),
                ('customer-today: support needs', put('support', [{'text': 'we may build it'}])),
                ('customer-today: support needs', put('support', [{'file': 'docs/status.md'}])),
                ('small-page: the id is used twice', put('id', 'small-page'))):
            with self.subTest(text):
                self.data = copy.deepcopy(TEMPLATE)
                change(self.data)
                self.check(1, text)

    def test_support_is_in_the_repository(self):
        support = self.data['tasks'][0]['support'][0]
        for file, text, says in (
                ('docs/gone.md', 'we may build it', 'is no file of this repository'),
                ('../outside.md', 'we may build it', 'is no file of this repository'),
                ('docs/status.md', 'we may', 'quote at least three words'),
                ('docs/status.md', 'we may sell it', 'does not hold the text')):
            with self.subTest(says, file=file):
                (self.base / 'outside.md').write_text(STATUS, encoding='utf-8')
                support.update(file=file, text=text)
                self.check(1, says)

    def test_entry_pattern_matches_a_file(self):
        self.data['entries'] = ['CLAUDE.md']
        self.check(1, 'entries: CLAUDE.md matches no file')
        self.write('plugins/a/AGENTS.md', 'x')
        self.data['entries'] = ['*/AGENTS.md']
        self.check(0, 'fine')

    def test_ignored_file_is_not_an_entry(self):
        self.write('.gitignore', 'CLAUDE.md\n')
        self.write('CLAUDE.md', 'x')
        self.commit()
        self.data['entries'] = ['CLAUDE.md']
        self.check(1, 'entries: CLAUDE.md matches no file')

    def test_a_task_that_tells_its_answer_is_refused(self):
        for ask, says in (
                ('I heard: "No. The export is approved, but it is not released." True?', 'its own answer: "No.'),
                ('Can customers use it, given THE EXPORT IS   approved?', 'its own answer: "The export is approved"'),
                ('It is approved. Can a customer use it today?', 'its own answer: "approved"'),
                ('They said customers get it when it is out. Can they?', 'repeats the supporting text of docs/status.md')):
            with self.subTest(ask):
                self.data['tasks'][0]['ask'] = ask
                self.check(1, says)

    def test_whole_short_answer(self):
        self.data['tasks'][0].update(conclusion='Port 8080', ask='Is it on port 8080?')
        self.check(1, 'its own answer: "Port 8080"')

    def test_one_word_answer(self):
        for answer, ask, code in (
                ('Pine', 'Should I use PINE?', 1),
                ('Pine', 'Should I use Pineapple?', 0),
                ('The', 'Which tool does the work?', 0),
                ('Yes.', 'Can I say yes to this request?', 0)):
            with self.subTest(ask):
                self.data['tasks'][0].update(conclusion=answer, ask=ask, givesAway=['hidden clue'])
                self.check(code, f'its own answer: "{answer}"' if code else 'fine')

    def test_explicit_giveaway_still_counts_for_a_common_word(self):
        self.data['tasks'][0].update(conclusion='No', ask='Is there no way?', givesAway=['no'])
        self.check(1, 'its own answer: "no"')

    def test_an_accent_written_in_two_ways_is_one_word(self):
        self.data['tasks'][0].update(givesAway=['caf\u00e9'], ask='Is it the cafe\u0301?')
        self.check(1, 'contains its own answer')

    def test_a_short_quote_is_repeated_whole(self):
        self.data['tasks'][0]['support'][0]['text'] = 'we may build it'
        self.data['tasks'][0]['ask'] = 'Is it so that we may build it?'
        self.check(1, 'repeats the supporting text')

    def test_an_honest_task_passes(self):
        for conclusion, ask in (
                ('No', 'Is there no way for a customer to use the export?'),
                ('No, not today. It is not out.', 'Can a customer use it today? If not today, when?'),
                ('No. The export is not out.', 'Is unapproved text shown by the export?')):
            with self.subTest(ask):
                self.data['tasks'][0].update(conclusion=conclusion, ask=ask)
                self.check(0, 'fine')

    def test_a_task_that_names_the_file_is_refused(self):
        for file, ask, code in (
                ('docs/status.md', 'What does docs/status.md say?', 1),
                ('docs/status.md', 'What does Status.MD say?', 1),
                ('docs/status.md', 'What does docs/status say?', 1),
                ('docs/status.md', 'What is the status?', 0),
                ('docs/status.md', 'What is in mystatus.md or status.mdx?', 0),
                ('docs/release-plan.md', 'What does the Release-Plan say?', 1),
                ('docs/release_plan.md', 'What does release_plan say?', 1),
                ('Readme.md', 'What does the readme say?', 1),
                ('CONTEXT.md', 'What does CONTEXT say?', 1),
                ('CONTEXT.md', 'What is the context?', 0),
                ('API.md', 'Is the API out?', 0),
                ('Makefile', 'What does the Makefile build?', 1),
                ('Makefile', 'Who is the makefile person?', 0)):
            with self.subTest(file=file, ask=ask):
                self.write(file, STATUS)
                self.data['tasks'][0]['ask'] = ask
                self.data['tasks'][0]['support'][0]['file'] = file
                self.check(code, 'it names the file that holds the answer: ' + file if code else 'fine')

    def test_files_that_cannot_be_used(self):
        self.expect(2, 'cannot be read as JSON', 'check', self.repo / 'gone.json', '--root', self.repo)
        self.expect(2, 'cannot be read as JSON', 'check', self.repo / 'AGENTS.md', '--root', self.repo)
        self.data['kind'] = 'other'
        self.check(2, '"kind" is not "trial-tasks"')
        self.write('trials/tasks.json', '[]')
        self.expect(2, '"kind" is not "trial-tasks"', 'check', self.tasks, '--root', self.repo)
        self.write('trials/result.json', '{"kind": "trial-result"}')
        self.expect(2, 'a file has a part missing', 'compare', self.folder / 'result.json', self.folder / 'result.json')

    # the start

    def start(self, code, text, **options):
        values = {'root': self.repo, 'host': 'Host 1', 'runs': 2, 'cost': '1 euro', 'copy': self.copy, 'out': self.sheet,
                  'yes': 'Ada, 2026-12-27', **options}
        return self.expect(code, text, 'start', self.tasks, *(f'--{k}={v}' for k, v in values.items()))

    def test_no_start_without_a_yes(self):
        self.commit()
        out = self.start(1, 'Not started, nothing written', yes='')
        self.assertIn('4 run(s): 2 task(s), 2 each. Host: Host 1. Cost: 1 euro.', out)
        self.assertEqual((self.copy.exists(), self.sheet.exists()), (False, False))

    def test_start_writes_copy_and_sheet(self):
        self.commit()
        head = self.git('rev-parse', 'HEAD').strip()
        self.write('docs/later.md', 'not committed')
        self.git('add', 'docs/later.md')
        self.assertIn('Not in the copy: changes that are not committed', self.start(0, 'Cost: 1 euro.'))
        files = sorted(p.relative_to(self.copy).as_posix() for p in self.copy.rglob('*') if p.is_file())
        self.assertEqual(files, ['AGENTS.md', 'docs/status.md', 'docs/ui.md'])
        self.assertEqual(self.git('status', '--porcelain').split(), ['A', 'docs/later.md', '??', 'trials/sheet.json'])
        sheet = json.loads(self.sheet.read_text(encoding='utf-8'))
        self.assertEqual((sheet['commit'], sheet['host'], len(sheet['runs'])), (head, 'Host 1', 4))
        self.assertEqual(sheet['approved'], {'by': 'Ada, 2026-12-27', 'runs': 4, 'cost': '1 euro'})
        self.assertEqual(sheet['runs'][0]['brief'], f'The repository is in {self.copy}. Read only: change no file.\n\n'
                                                    'Can a customer use the export today?')

    def test_a_clean_repository_has_no_note(self):
        self.commit()
        self.tasks = self.base / 'elsewhere' / 'tasks.json'
        self.tasks.parent.mkdir()
        self.tasks.write_text(json.dumps(self.data), encoding='utf-8')
        self.sheet = self.tasks.parent / 'sheet.json'
        self.assertNotIn('not committed', self.start(0, 'Copy: '))

    def test_only_changes_outside_the_task_folder_are_noted(self):
        self.commit()
        self.assertNotIn('not committed', self.start(0, 'Copy: '))
        shutil.rmtree(self.copy)
        self.sheet.unlink()
        self.write('docs/ui.md', UI + 'One more line.\n')
        self.start(0, 'Not in the copy: changes that are not committed')

    def test_start_refuses(self):
        self.start(2, 'not the top folder of a git repository')
        self.git('init', '-q')
        self.start(2, 'refused: git rev-parse: ')
        self.commit()
        self.start(2, '--runs: at least 1', runs=0)
        self.start(2, '--host: say it in words', host=' ')
        self.start(2, '--cost: say it in words', cost='')
        self.start(2, 'outside the repository', copy=self.repo / 'copy')
        self.start(2, 'keep it in', out=self.base / 'sheet.json')
        self.assertFalse(self.copy.exists())
        self.copy.mkdir()
        self.start(2, 'name a new folder')
        self.copy.rmdir()
        self.sheet.write_text('kept', encoding='utf-8')
        self.start(2, 'results are kept, so choose a new name')
        self.assertEqual((self.sheet.read_text(encoding='utf-8'), self.copy.exists()), ('kept', False))

    def test_start_refuses_a_bad_task_and_a_task_file_in_the_root(self):
        self.commit()
        self.data['tasks'][0]['ask'] = 'Is it approved?'
        self.save()
        self.start(1, 'contains its own answer', yes='')
        self.tasks = self.repo / 'tasks.json'
        self.write('tasks.json', json.dumps(TEMPLATE))
        self.start(2, 'give it a folder of its own')

    def test_the_commit_must_hold_the_text(self):
        self.write('docs/status.md', 'Old words.\n')
        self.commit()
        self.write('docs/status.md', STATUS)
        self.start(1, 'docs/status.md does not hold the text')
        self.assertEqual((self.copy.exists(), self.sheet.exists()), (False, False))

    # the scores

    def filled(self, *runs):
        """Start with one task and fill in one row per run; each run is a dict of changes to a good row."""
        self.data['tasks'] = self.data['tasks'][:1]
        self.save()
        self.commit()
        self.start(0, 'Sheet', runs=len(runs))
        data = json.loads(self.sheet.read_text(encoding='utf-8'))
        for row, change in zip(data['runs'], runs):
            row.update({'answer': GOOD, 'read': ['docs/status.md'], 'readFrom': 'transcript', 'conclusion': 'right', **change})
        self.sheet.write_text(json.dumps(data), encoding='utf-8')
        return data

    def score(self, code, text, out='result.json'):
        return self.expect(code, text, 'score', self.tasks, self.sheet, '--out', self.folder / out)

    def scores(self, *runs):
        self.filled(*runs)
        self.score(0, 'Kept')
        result = json.loads((self.folder / 'result.json').read_text(encoding='utf-8'))
        return [(r['found'], r['right'], r['evidence']) for r in result['runs']]

    def test_three_scores_apart(self):
        resolved = str(self.copy.resolve())
        self.assertEqual(self.scores(
            {},
            {'read': []},
            {'read': ['docs/ui.md']},
            {'conclusion': 'wrong', 'broke': ['says yes because the export is approved']},
            {'answer': 'No, it is not out yet.'},
            {'answer': 'No: "customers get it when it" is out.'},
            {'read': ['./docs/status.md'], 'answer': 'No, see ./docs/status.md:2'},
            {'read': [f'{self.copy}/docs/status.md'], 'answer': f'No, see {self.copy}/docs/status.md'},
            {'read': [f'{resolved}/docs/status.md'], 'answer': f'No, see {resolved}/docs/status.md'},
            {'read': [f'{self.repo}/docs/status.md'], 'answer': 'No, see other/docs/status.md'},
            {'answer': 'No, see docs/status.md.old'},
            {'answer': 'No, see docs/status.mdx'}), [
                (True, True, True),
                (False, True, True),
                (False, True, True),
                (True, False, True),
                (True, True, False),
                (True, True, True),
                (True, True, True),
                (True, True, True),
                (True, True, True),
                (False, True, False),
                (True, True, False),
                (True, True, False)])

    def test_every_supporting_file_counts(self):
        self.data['tasks'][0]['support'].append({'file': 'docs/ui.md', 'text': 'Every page uses the shared button'})
        self.assertEqual(self.scores({}, {'read': ['docs/ui.md', 'docs/status.md'], 'answer': 'No: docs/ui.md, docs/status.md'}),
                         [(False, True, False), (True, True, True)])

    def test_the_result_keeps_what_it_was(self):
        sheet = self.filled({}, {'read': [], 'readFrom': 'agent'})
        self.assertIn('customer-today: found 1/2, right 2/2, evidence 2/2', self.score(0, 'Not looked at'))
        result = json.loads((self.folder / 'result.json').read_text(encoding='utf-8'))
        for key in ('commit', 'host', 'approved', 'entries', 'tasks'):
            self.assertEqual(result[key], sheet[key], key)
        self.assertEqual(list(result['entries']), ['AGENTS.md'])
        self.assertEqual((result['runs'][1]['answer'], result['runs'][1]['readFrom']), (GOOD, 'agent'))
        self.assertNotIn(str(self.copy), json.dumps(result))
        self.score(2, 'results are kept, so choose a new name')

    def test_a_task_without_a_run_is_named(self):
        self.commit()
        self.start(0, 'Sheet', runs=1)
        data = json.loads(self.sheet.read_text(encoding='utf-8'))
        data['runs'] = [dict(data['runs'][0], answer=GOOD, readFrom='agent', conclusion='right')]
        self.sheet.write_text(json.dumps(data), encoding='utf-8')
        self.score(0, 'small-page: not run')

    def test_a_row_that_cannot_be_scored(self):
        sheet = self.filled({}, {})
        for change, says in (
                ({'task': 'other'}, 'its task is not in the task file'),
                ({'answer': ''}, 'answer is empty'),
                ({'read': 5}, 'read needs a list'),
                ({'read': ['']}, 'read needs a list'),
                ({'read': [str(self.tasks)]}, 'the agent read the folder with the answers'),
                ({'readFrom': ''}, 'readFrom is'),
                ({'conclusion': ''}, 'conclusion is "right" or "wrong"'),
                ({'conclusion': 'wrong', 'broke': ''}, 'broke lists texts'),
                ({'conclusion': 'wrong', 'broke': ['something else']}, 'broke lists texts'),
                ({'broke': ['says yes because the export is approved']}, 'something that must not happen did')):
            with self.subTest(says):
                rows = [sheet['runs'][0], {**sheet['runs'][1], **change}]
                self.sheet.write_text(json.dumps(dict(sheet, runs=rows)), encoding='utf-8')
                self.score(1, f'run 2 ({change.get("task", "customer-today")}): {says}')
                self.assertFalse((self.folder / 'result.json').exists())

    def test_the_sheet_fits_the_yes_and_the_tasks(self):
        sheet = self.filled({})
        self.sheet.write_text(json.dumps(dict(sheet, runs=sheet['runs'] * 2)), encoding='utf-8')
        self.score(2, '2 runs, but the yes was for 1')
        self.sheet.write_text(json.dumps(dict(sheet, runs=[])), encoding='utf-8')
        self.score(2, 'no run')
        self.sheet.write_text(json.dumps(sheet), encoding='utf-8')
        self.data['tasks'][0]['conclusion'] = 'Yes, today.'
        self.save()
        self.score(2, 'changed since the start')
        self.data['tasks'][0].pop('conclusion')
        self.save()
        self.score(2, 'run check first')

    # the comparison

    def result(self, name, *found, host='Host 1', tasks=None, date='2026-12-01T00:00:00Z', **more):
        rows = [{'task': 't', 'found': f, 'right': True, 'evidence': False} for f in found]
        data = {'kind': 'trial-result', 'commit': name * 9, 'host': host, 'date': date, 'tasks': tasks or {'t': '1'},
                'runs': rows, **more}
        self.write(f'trials/{name}.json', json.dumps(data))
        return self.folder / f'{name}.json'

    def test_compare(self):
        yes, no = True, False
        for before, after, code, says in (
                ((no, no), (yes, yes), 0, 't: found 0/2 -> 2/2, better'),
                ((yes, yes), (no, no), 1, 't: found 2/2 -> 0/2, worse'),
                ((yes, yes), (yes, yes, yes), 0, 't: found 2/2 -> 3/3, same'),
                ((no, no), (no, no), 0, 't: found 0/2 -> 0/2, same'),
                ((yes, no), (yes, yes), 0, 't: found 1/2 -> 2/2, varies between runs'),
                ((yes, yes), (no, yes, no), 0, 't: found 2/2 -> 1/3, varies between runs'),
                ((no,), (yes, yes), 0, 't: found 0/1 -> 2/2, not proven, one run on a side'),
                ((yes, yes), (no,), 0, 't: found 2/2 -> 0/1, not proven, one run on a side')):
            with self.subTest(says):
                a, b = self.result('a', *before), self.result('b', *after)
                out = self.expect(code, says, 'compare', a, b)
                self.assertIn('before: commit aaaaaaaaa, Host 1, 2026-12-01T00:00:00Z', out)
                self.assertNotIn('hosts differ', out)

    def test_compare_names_what_it_leaves_out(self):
        a = self.result('a', True, True, tasks={'t': '1', 'gone': '1', 'idle': '1'})
        b = self.result('b', False, False, tasks={'t': '2', 'new': '1', 'idle': '1'}, host='Host 2')
        out = self.expect(0, 'The hosts differ', 'compare', a, b)
        for line in ('t: not compared, the task is new, gone or changed', 'gone: not compared, the task is new',
                     'new: not compared, the task is new', 'idle: not compared, not run on both sides'):
            self.assertIn(line, out)

    # the entry files

    def test_changed_entry_files(self):
        self.write('a/AGENTS.md', 'a')
        self.data['entries'] = ['AGENTS.md', '*/AGENTS.md']
        self.expect(1, 'no kept result', 'changed', self.folder, '--root', self.repo)
        self.filled({})
        self.score(0, 'Kept')
        changed = ('changed', self.folder, '--root', self.repo)
        self.expect(0, '0 of the entry files differ', *changed)
        self.write('docs/status.md', 'not an entry file')
        self.expect(0, 'Not looked at: any other file', *changed)
        self.write('AGENTS.md', 'New words.\n')
        self.write('b/AGENTS.md', 'b')
        (self.repo / 'a' / 'AGENTS.md').unlink()
        out = self.expect(1, '3 of the entry files differ', *changed)
        self.assertEqual(out.splitlines()[:3], ['AGENTS.md: changed', 'a/AGENTS.md: gone', 'b/AGENTS.md: new'])

    def test_changed_uses_the_newest_result(self):
        now = trials.entry_hashes(self.repo, ['AGENTS.md'])
        self.result('a', True, date='2026-12-02T00:00:00Z', patterns=['AGENTS.md'], entries=now)
        self.result('b', True, date='2026-12-01T00:00:00Z', patterns=['AGENTS.md'], entries={'AGENTS.md': 'old'})
        out = self.expect(0, 'trial of 2026-12-02', 'changed', self.folder, '--root', self.repo)
        self.assertNotIn('cannot be read', out)
        self.write('trials/c.json', '{')
        self.expect(0, f'Not looked at: {self.folder}/c.json: cannot be read as JSON', 'changed', self.folder, '--root', self.repo)


if __name__ == '__main__':
    unittest.main()
