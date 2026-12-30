"""python3 -B -m unittest discover -s tests   Each planted fault must fail for its own reason."""
import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'scripts')]
import planted  # noqa: E402
import review as tool  # noqa: E402

PACK = {'id': 'test', 'questions': [{'id': 'WORD-01', 'ask': 'Which word binds?'}, {'id': 'TERM-01', 'ask': 'Is there a list of terms?'}]}


class ReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.home.cleanup)
        cls.repos = planted.make(cls.home.name)
        cls.heads = {n: subprocess.check_output(['git', '-C', str(p), 'rev-parse', 'HEAD'], text=True).strip() for n, p in cls.repos.items()}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.review = {'schema_version': 1, 'decision': 'One word for rules?', 'packs': ['questions.json'], 'repos': [
            {'name': 'harbor', 'path': str(self.repos['harbor']), 'visibility': 'private', 'commit': self.heads['harbor']},
            {'name': 'meadow', 'path': str(self.repos['meadow']), 'visibility': 'public', 'commit': self.heads['meadow']}]}
        absent = {'question': 'TERM-01', 'answer': 'absent', 'label': 'none', 'claim': 'No list of terms.',
                  'searches': [{'pattern': r'\b(glossary|vocabulary)\b', 'paths': ['docs'], 'control': r'\bMUST\b'}]}
        self.captures = {
            'harbor': {'repo': 'harbor', 'commit': self.heads['harbor'], 'records': [
                {'question': 'WORD-01', 'answer': 'found', 'label': 'MUST', 'shows': 'rule', 'claim': 'MUST binds.',
                 'evidence': [{'ref': 'docs/rules.md:4', 'quote': 'A rule MUST use the word MUST.'}]}, copy.deepcopy(absent)]},
            'meadow': {'repo': 'meadow', 'commit': self.heads['meadow'], 'records': [
                {'question': 'WORD-01', 'answer': 'found', 'label': 'MUST | shall', 'shows': 'rule', 'claim': 'Two words.',
                 'evidence': [{'ref': 'docs/api.md:3', 'quote': 'The server shall refuse'}]}, copy.deepcopy(absent)]}}
        self.finding = {'id': 'words', 'questions': ['WORD-01'], 'difference': 'Two words in one repository', 'verdict': 'contradictory',
                        'reason': 'Only MUST binds, the other file says shall.', 'advice': 'change', 'cost': 'two lines', 'reread_by': 'second reader',
                        'evidence': [{'repo': 'meadow', 'ref': 'docs/rules.md:3', 'quote': 'A rule MUST use the word MUST.'},
                                     {'repo': 'meadow', 'ref': 'docs/api.md:3', 'quote': 'The server shall refuse'}]}

    def run_tool(self, *args):
        (self.dir / 'captures').mkdir(exist_ok=True)
        (self.dir / 'review.json').write_text(json.dumps(self.review))
        (self.dir / 'questions.json').write_text(json.dumps(PACK))
        for name, data in self.captures.items():
            (self.dir / 'captures' / f'{name}.json').write_text(json.dumps(data))
        if self.finding:
            (self.dir / 'findings.json').write_text(json.dumps({'findings': [self.finding]}))
        out, old = io.StringIO(), sys.argv
        sys.argv = ['review.py', args[0], str(self.dir), *map(str, args[1:])]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = tool.main()
        finally:
            sys.argv = old
        return code, out.getvalue()

    def fails(self, reason, code=1):
        got, out = self.run_tool('check')
        self.assertEqual(got, code, out)
        self.assertIn(reason, out)
        if code == 1:
            self.assertIn(' 1 problems', out)

    def record(self, i=0):
        return self.captures['meadow']['records'][i]

    def test_good_review_passes(self):
        code, out = self.run_tool('check')
        self.assertEqual(code, 0, out)
        self.assertIn('2 captures, 4 records, 0 problems', out)

    def test_quotes(self):
        cases = [({'quote': 'this stands nowhere'}, 'is not in docs/api.md'), ({'ref': 'docs/api.md:40'}, 'is at line 3 of docs/api.md, not 40'),
                 ({'ref': 'docs/none.md:3'}, 'no file docs/none.md'), ({'ref': 'commit:deadbeef'}, 'not in the history'),
                 ({'ref': 'docs/api.md'}, 'must be path:line'), ({'quote': 'shall'}, 'under 8 characters')]
        good = dict(self.record()['evidence'][0])
        for change, reason in cases:
            with self.subTest(reason):
                self.record()['evidence'][0] = {**good, **change}
                self.fails(reason)

    def test_uncommitted_text_is_no_evidence(self):
        file = self.repos['meadow'] / 'docs/api.md'
        old = file.read_text()
        self.addCleanup(file.write_text, old)
        file.write_text(old + '- A sentence nobody committed.\n')
        self.record()['evidence'][0] = {'ref': 'docs/api.md:5', 'quote': 'A sentence nobody committed.'}
        self.fails('is not in docs/api.md')

    def test_commit_message_is_evidence(self):
        self.record()['evidence'][0] = {'ref': 'commit:' + self.heads['meadow'][:10], 'quote': 'Start meadow with its first rules'}
        self.assertEqual(self.run_tool('check')[0], 0)

    def test_commit_outside_the_pinned_history(self):
        git = ['git', '-C', str(self.repos['meadow']), '-c', 'user.name=Test', '-c', 'user.email=test@example.com']
        loose = subprocess.check_output([*git, 'commit-tree', 'HEAD^{tree}', '-m', 'A commit on no branch'], text=True).strip()
        self.record()['evidence'][0] = {'ref': 'commit:' + loose, 'quote': 'A commit on no branch'}
        self.fails('not in the history')

    def test_web_address_is_named_as_unchecked(self):
        self.record()['evidence'][0]['ref'] = 'https://example.com/issues/1'
        code, out = self.run_tool('check')
        self.assertEqual(code, 0, out)
        self.assertIn('not checked here, open it yourself: https://example.com/issues/1', out)

    def test_searches(self):
        cases = [({'pattern': r'\bshall\b'}, 'said to be absent, but "\\bshall\\b" is at docs/api.md:3'),
                 ({'control': 'nothinglikeit'}, 'the search proves nothing'), ({'pattern': '('}, 'search pattern "("')]
        good = dict(self.record(1)['searches'][0])
        for change, reason in cases:
            with self.subTest(reason):
                self.record(1)['searches'][0] = {**good, **change}
                self.fails(reason)

    def test_search_for_a_file_name(self):
        search = {'pattern': 'glossary', 'paths': [], 'control': r'docs/rules\.md$', 'in': 'names'}
        self.record(1)['searches'] = [search]
        self.assertEqual(self.run_tool('check')[0], 0)
        search['pattern'] = r'api\.md$'
        self.fails('is at docs/api.md')
        search.update(pattern='glossary', control='A rule MUST')
        self.fails('the search proves nothing')

    def test_search_in_a_misspelled_folder(self):
        self.record(1)['searches'][0]['paths'] = ['docs', 'dosc']
        self.fails('search path "dosc" holds no file')

    def test_records(self):
        def without(key):
            return lambda: self.record().pop(key)
        cases = [(without('evidence'), 'found needs evidence'), (without('shows'), 'found needs evidence, and "shows"'),
                 (lambda: self.record(1).pop('searches'), 'absent needs the searches'),
                 (lambda: self.captures['meadow']['records'].pop(1), 'meadow TERM-01: no record'),
                 (lambda: self.captures['meadow'].update(commit='0' * 40), 'the review is pinned at'),
                 (lambda: self.captures['meadow']['records'].append({'question': 'TERM-01', 'answer': 'unclear', 'label': 'x', 'claim': 'x'}), 'unclear needs')]
        saved = copy.deepcopy(self.captures)
        for change, reason in cases:
            with self.subTest(reason):
                self.captures = copy.deepcopy(saved)
                change()
                self.fails(reason)

    def test_missing_capture(self):
        self.captures.pop('meadow')
        self.fails('meadow.json: no capture yet')

    def test_findings(self):
        cases = [({'evidence': self.finding['evidence'][:1]}, 'contradictory needs evidence of both rules'),
                 ({'verdict': 'harmful', 'evidence': []}, 'harmful needs evidence of the failure'),
                 ({'verdict': 'deliberate', 'evidence': [], 'advice': 'keep'}, 'deliberate needs evidence of the recorded decision'),
                 ({'verdict': 'deliberate'}, 'decided on purpose'), ({'verdict': 'harmless'}, 'no reason for a change'),
                 ({'cost': ' '}, 'change needs its cost'), ({'reread_by': ''}, 'a second reader must open the evidence'),
                 ({'questions': ['WORD-09']}, 'no question WORD-09'), ({'verdict': 'bad'}, 'must be one of')]
        good = self.finding
        for change, reason in cases:
            with self.subTest(reason):
                self.finding = {**good, **change}
                self.fails(reason)
        self.finding = {**good, 'verdict': 'deliberate', 'reopens': 'the scripts are gone since June'}
        self.assertEqual(self.run_tool('check')[0], 0)

    def test_pin_fills_only_what_is_missing(self):
        self.review['repos'][0]['commit'] = 'a' * 40
        self.review['repos'][1].pop('commit')
        self.assertEqual(self.run_tool('pin')[0], 0)
        got = json.loads((self.dir / 'review.json').read_text())['repos']
        self.assertEqual([r['commit'] for r in got], ['a' * 40, self.heads['meadow']])

    def test_pin_takes_the_named_ref(self):
        subprocess.run(['git', '-C', str(self.repos['quarry']), 'update-ref', 'refs/remotes/origin/main', self.heads['quarry']], check=True)
        self.review['repos'] = [{'name': 'quarry', 'path': str(self.repos['quarry']), 'visibility': 'public', 'ref': 'origin/main'}]
        self.assertIn('origin/main', self.run_tool('pin')[1])
        self.review['repos'][0]['ref'] = 'origin/none'
        code, out = self.run_tool('pin')
        self.assertEqual(code, 2)
        self.assertIn('no commit origin/none', out)

    def test_unpinned_or_foreign_commit(self):
        self.review['repos'][1].pop('commit')
        self.fails('meadow: no full commit is pinned')
        self.review['repos'][1]['commit'] = 'a' * 40
        self.fails('is not in ' + str(self.repos['meadow']))

    def test_unreadable_review(self):
        self.review['repos'][0]['visibility'] = 'secret'
        self.fails('"visibility" must be one of public, private', code=2)

    def test_table(self):
        self.assertEqual(self.run_tool('table')[0], 0)
        self.assertIn('| **WORD-01** Which word binds? | MUST (rule) | MUST \\| shall (rule) |', (self.dir / 'table.md').read_text())

    def test_no_table_from_a_faulty_review(self):
        self.record()['evidence'][0]['quote'] = 'this stands nowhere'
        self.assertEqual(self.run_tool('table')[0], 1)
        self.assertFalse((self.dir / 'table.md').exists())

    def test_names(self):
        text = self.dir / 'public.md'
        self.captures['harbor']['records'][0]['evidence'].append({'ref': 'docs/rules.md:3', 'quote': 'A command MUST have a dotted name, area first.'})
        self.review['private_terms'] = ['Blue Whale']
        cases = [('Two projects differ. Meadow uses shall.', None), ('As in Harbor, use dots.', 'names "harbor"'), ('The blue whale app does.', 'names "Blue Whale"'),
                 ('It says: A command MUST have a dotted name, area first.', 'quotes a private repository, harbor docs/rules.md:3'),
                 ('It says: A rule MUST use the word MUST.', None), ('See /Users/someone/work.', 'has the home folder /Users/someone')]
        for words, reason in cases:
            with self.subTest(words):
                text.write_text('First line.\n' + words + '\n')
                code, out = self.run_tool('names', text)
                self.assertEqual(code, 1 if reason else 0, out)
                self.assertIn(f'public.md:2: {reason}' if reason else 'Read the text for that yourself', out)

    def test_repositories_stay_untouched(self):
        self.run_tool('check')
        for path in self.repos.values():
            self.assertEqual(subprocess.check_output(['git', '-C', str(path), 'status', '--porcelain'], text=True), '')

    def test_shipped_packs_and_template(self):
        for file in (HERE.parent / 'packs').glob('*.json'):
            ids = [q['id'] for q in json.loads(file.read_text())['questions'] if q['ask'].endswith('?')]
            self.assertTrue(10 <= len(set(ids)) == len(ids) <= 16, file.name)
        out = []
        self.assertTrue(tool.shape(json.loads((HERE.parent / 'templates/review.json').read_text()), tool.REVIEW, 'template', out), out)

    def test_examples_in_the_format_page(self):
        import re
        blocks = [json.loads(b) for b in re.findall(r'```json\n(.*?)```', (HERE.parent / 'references/format.md').read_text(), re.S)]
        repo = tool.Repo({'name': 'meadow', 'path': str(self.repos['meadow']), 'visibility': 'public', 'commit': self.heads['meadow']})
        for item in blocks[0]['records'][0]['evidence'] + blocks[1]['findings'][0]['evidence']:
            self.assertEqual(tool.quote_problem(repo, item), '')
        self.assertEqual(tool.search_problems(repo, blocks[0]['records'][1]['searches'][0])[0], [])


if __name__ == '__main__':
    unittest.main()
