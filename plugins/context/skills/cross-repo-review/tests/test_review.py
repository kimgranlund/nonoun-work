"""python3 -B -m unittest discover -s tests   Each planted fault must fail for its own reason."""
import contextlib
import copy
import io
import json
import re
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
        self.assertEqual(out, 'PASS: 2 captures, 4 records, 0 problems, 0 notes\n')

    def test_commands_in_steps(self):
        self.finding = None
        self.assertEqual(self.run_tool('check')[0], 0)
        draft = self.dir / 'draft.md'
        draft.write_text('Use one word for rules.')
        paths = {'REVIEW': str(self.dir), 'DRAFT': str(draft)}
        steps = (HERE.parent / 'SKILL.md').read_text().split('## Steps')[1].split('## Rules')[0]
        commands = re.findall(r'`review\.py ([^`]+)`', steps)
        self.assertEqual([c.split()[0] for c in commands], ['pin', 'check', 'table', 'check', 'names'])
        for command in commands:
            with self.subTest(command=command):
                args = [paths.get(word, word) for word in command.split()]
                result = subprocess.run([sys.executable, '-B', 'scripts/review.py', *args],
                                        cwd=HERE.parent, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.dir / 'table.md').is_file())

    def test_quotes(self):
        cases = [({'quote': 'this stands nowhere'}, 'is not in docs/api.md'), ({'ref': 'docs/api.md:40'}, 'is at line 3 of docs/api.md, not 40'),
                 ({'ref': 'docs/none.md:3'}, 'no file docs/none.md'), ({'ref': 'commit:deadbeef'}, 'not in the history'),
                 ({'ref': 'docs/api.md'}, 'must be path:line'), ({'quote': 'shall'}, 'under 8 characters'), ({'quote': 'without a key.\n- The server'}, 'must stand on one line')]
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

    def test_a_name_that_looks_like_a_hash_is_no_commit(self):
        repo = self.make({'a.md': 'ordinary'})
        self.git(repo, 'tag', '-a', 'badc0ffe', '-m', 'Only the tag says this')
        self.git(repo, 'branch', 'deadbea7')
        one = tool.Repo({'name': 'x', 'path': str(repo), 'visibility': 'public', 'commit': self.git(repo, 'rev-parse', 'HEAD')})
        for ref in ('badc0ffe', 'deadbea7', self.git(repo, 'rev-parse', 'badc0ffe')):
            for quote in ('Only the tag says this', 'Start with a word'):
                with self.subTest(ref=ref, quote=quote):
                    self.assertIn('not in the history', tool.quote_problem(one, {'ref': 'commit:' + ref, 'quote': quote}))

    def test_one_commit_cited_twice_is_one_place(self):
        head = self.heads['meadow']
        self.finding['evidence'] = [{'repo': 'meadow', 'ref': 'commit:' + h, 'quote': 'Start meadow with its first rules'} for h in (head, head[:9])]
        self.fails('contradictory needs evidence of both rules')

    def test_web_address_is_named_as_unchecked(self):
        self.record()['evidence'][0]['ref'] = 'https://example.com/issues/1'
        code, out = self.run_tool('check')
        self.assertEqual(code, 0, out)
        self.assertIn('not checked here, open it yourself: https://example.com/issues/1', out)

    def test_searches(self):
        cases = [({'pattern': r'\bshall\b'}, 'said to be absent, but "\\bshall\\b" is at docs/api.md:3'),
                 ({'control': 'nothinglikeit'}, 'the search proves nothing'), ({'pattern': '('}, 'search pattern "("'), ({'pattern': 'a{99999999999}'}, 'search pattern'),
                 ({'control': 'x*'}, 'fits almost anything'), ({'control': '.'}, 'fits almost anything'), ({'control': r'\w+'}, 'fits almost anything'), ({'control': '[a-zA-Z]'}, 'fits almost anything'), ({'control': '(?:one|.)'}, 'fits almost anything')]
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
                 ({'evidence': [self.finding['evidence'][0], {**self.finding['evidence'][0], 'ref': 'docs/rules.md:4'}]}, 'contradictory needs evidence of both rules'),
                 ({'verdict': 'harmless', 'advice': 'keep', 'evidence': []}, 'harmless needs evidence of the difference'), ({'questions': []}, 'names no question'),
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

    def test_pin_comes_before_the_questions(self):
        template = json.loads((HERE.parent / 'templates/review.json').read_text())
        for entry, name in zip(template['repos'], ('harbor', 'meadow')):
            entry.update(path=str(self.repos[name]), ref='HEAD')
        (self.dir / 'review.json').write_text(json.dumps(template))
        script = [sys.executable, '-B', str(HERE.parent / 'scripts/review.py')]
        done = subprocess.run([*script, 'pin', str(self.dir)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([r['commit'] for r in json.loads((self.dir / 'review.json').read_text())['repos']], [self.heads['harbor'], self.heads['meadow']])
        done = subprocess.run([*script, 'check', str(self.dir)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertIn('questions.json', done.stderr)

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
        self.review['private_terms'] = ['Blue Whale', 'C++']
        cases = [('Two projects differ. Meadow uses shall.', None), ('As in Harbor, use dots.', 'names "harbor"'), ('The blue whale app does.', 'names "Blue Whale"'),
                 ('It says: A command MUST have a dotted name, area first.', 'quotes a private repository, harbor docs/rules.md:3'),
                 ('It says: A rule MUST use the word MUST.', None), ('See /Users/someone/work.', 'has the home folder /Users/someone'),
                 ('The HarborClient class.', 'names "harbor"'), ('call harbor_api now', 'names "harbor"'), ('let myHarbor = 1', 'names "harbor"'), ('A blue-whale app.', 'names "Blue Whale"'),
                 ('A Blue\n        Whale app.', 'names "Blue Whale"'), ('const HARBORAPI', 'names "harbor"'), ('HTTPHarbor', 'names "harbor"'),
                 ('In C:\\\\Users\\\\someone\\\\x.', 'has the home folder'), ('Only plain C here.', None), ('It uses C++ a lot.', 'names "C++"'), ('It harbors doubts.', None), ('At ' + self.heads['harbor'][:9] + '.', 'has a commit'),
                 ('> a command must have a\n> dotted name, area first.', 'quotes a private repository')]
        for words, reason in cases:
            with self.subTest(words):
                text.write_text('First line.\n' + words + '\n')
                code, out = self.run_tool('names', text)
                self.assertEqual(code, 1 if reason else 0, out)
                self.assertIn(f'public.md:2: {reason}' if reason else 'Read the text for that yourself', out)

    def test_names_needs_the_private_capture(self):
        self.captures.pop('harbor')
        (self.dir / 'public.md').write_text('Nothing private here.')
        code, out = self.run_tool('names', self.dir / 'public.md')
        self.assertEqual(code, 1, out)
        self.assertIn('no capture, so its quotes cannot be compared', out)

    def test_names_finds_the_owner_but_never_prints_a_token(self):
        repo = self.make({'a.md': 'text'}, 'owned')
        self.git(repo, 'remote', 'add', 'origin', 'https://user:TOK123@example.com/top-group/acme-secret/owned-app.git')
        self.captures['harbor'] = {'repo': 'harbor', 'commit': self.git(repo, 'rev-parse', 'HEAD'), 'records': [
            {'question': q['id'], 'answer': 'unclear', 'label': 'x', 'claim': 'x', 'needs': 'x'} for q in PACK['questions']]}
        self.review['repos'][0].update(path=str(repo), commit=self.captures['harbor']['commit'])
        (self.dir / 'public.md').write_text('See example.com/acme-secret/x.')
        code, out = self.run_tool('names', self.dir / 'public.md')
        self.assertEqual(code, 1, out)
        self.assertIn('names "acme-secret"', out)
        self.assertIn('names "example.com"', out)
        self.assertNotIn('TOK123', out)

    def test_names_does_not_trust_a_faulty_capture(self):
        self.captures['harbor'] = {'repo': 'meadow', 'commit': self.heads['meadow'], 'records': []}
        (self.dir / 'public.md').write_text('Text.')
        code, out = self.run_tool('names', self.dir / 'public.md')
        self.assertEqual(code, 2, out)
        self.assertIn('holds the answers of meadow', out)

    def test_names_with_broken_evidence_is_unreadable(self):
        self.captures['harbor']['records'][0]['evidence'] = [{'ref': 'a:1'}]
        (self.dir / 'public.md').write_text('Text.')
        self.assertEqual(self.run_tool('names', self.dir / 'public.md')[0], 2)

    def git(self, repo, *args):
        config = ['-c', 'user.name=Test', '-c', 'user.email=test@example.com', '-c', 'protocol.file.allow=always']
        return subprocess.check_output(['git', '-C', str(repo), *config, *args], text=True, stderr=subprocess.DEVNULL).strip()

    def make(self, files, name='extra'):
        """A repository of its own for one test; bytes and text, committed."""
        root = self.dir / 'repos' / name
        root.mkdir(parents=True)
        self.git(root, 'init', '-q', '-b', 'main')
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(text if isinstance(text, bytes) else text.encode())
        self.git(root, 'add', '-A')
        self.git(root, 'commit', '-qm', 'Start')
        return root

    def search(self, repo, **item):
        entry = {'name': 'extra', 'path': str(repo), 'visibility': 'public', 'commit': self.git(repo, 'rev-parse', 'HEAD')}
        return tool.search_problems(tool.Repo(entry), {'paths': [], 'control': 'ordinary', **item})

    def test_capture_under_another_name(self):
        self.captures['meadow'] = copy.deepcopy(self.captures['harbor'])
        self.finding = None
        self.fails('meadow.json: holds the answers of harbor')

    def test_absence_is_not_fooled(self):
        repo = self.make({'docs/a.md': 'ordinary\n', 'src/x.md': 'ordinary glossary\n', 'crlf.md': 'ordinary\r\nis retired\r\n',
                          'bom.md': b'\xef\xbb\xbflexicon ordinary', 'latin.md': 'Gr\u00f6\u00dfe'.encode('latin-1')})
        for item in ({'pattern': 'glossary', 'paths': ['docs', '.']}, {'pattern': 'glossary', 'paths': ['docs', '']}, {'pattern': 'glossary', 'paths': ['./src']},
                     {'pattern': 'retired$'}, {'pattern': '^lexicon'}):
            with self.subTest(item):
                self.assertIn('said to be absent', self.search(repo, **item)[0][0])
        self.assertEqual(self.search(repo, pattern='nowhere'), ([], ['latin.md']))

    def test_a_path_is_taken_exactly(self):
        repo = self.make({' notes.md': 'ordinary glossary', 'notes.md': 'ordinary', 'end ': 'ordinary lexicon', 'end': 'ordinary'})
        self.assertIn('said to be absent', self.search(repo, pattern='glossary', paths=[' notes.md'])[0][0])
        self.assertIn('said to be absent', self.search(repo, pattern='lexicon', paths=['end '])[0][0])
        self.assertIn('holds no file', self.search(repo, pattern='glossary', paths=['notes.md '])[0][0])
        self.assertEqual(self.search(repo, pattern='glossary', paths=['notes.md']), ([], []))

    def test_links_and_submodules_count_as_names(self):
        repo, other = self.make({'AGENTS.md': 'ordinary'}), self.make({'b.md': 'hidden word'}, 'other')
        (repo / 'CLAUDE.md').symlink_to('AGENTS.md')
        self.git(repo, 'submodule', 'add', '-q', str(other), 'part')
        self.git(repo, 'add', '-A')
        self.git(repo, 'commit', '-qm', 'More')
        for name in ('CLAUDE', 'part'):
            self.assertIn('said to be absent', self.search(repo, pattern=name, control='AGENTS', **{'in': 'names'})[0][0])
        self.assertEqual(sorted(self.search(repo, pattern='hidden word')[1]), ['CLAUDE.md', 'part'])

    def test_only_the_named_repository_is_read(self):
        repo = self.make({'inner/a.md': 'ordinary'})
        self.review['repos'][1]['path'] = str(repo / 'inner')
        self.fails('is a folder inside', code=2)
        self.review['repos'][1]['path'] = str(self.repos['meadow'])
        script = [sys.executable, '-B', str(HERE.parent / 'scripts/review.py'), 'check', str(self.dir)]
        self.run_tool('check')
        done = subprocess.run(script, env={'PATH': __import__('os').environ['PATH'], 'GIT_DIR': str(repo / '.git')}, capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_bare_clone_and_replaced_text(self):
        repo = self.make({'a.md': 'the true sentence\n'})
        bare = self.dir / 'bare.git'
        self.git(self.dir, 'clone', '-q', '--bare', str(repo), str(bare))
        true, false = self.git(repo, 'rev-parse', 'HEAD:a.md'), subprocess.check_output(['git', '-C', str(repo), 'hash-object', '-w', '--stdin'], input='the false sentence\n', text=True).strip()
        self.git(repo, 'replace', true, false)
        for path in (repo, bare):
            one = tool.Repo({'name': 'x', 'path': str(path), 'visibility': 'public', 'commit': self.git(repo, 'rev-parse', 'HEAD')})
            self.assertIsNone(one.problem())
            self.assertEqual(tool.quote_problem(one, {'ref': 'a.md:1', 'quote': 'the true sentence'}), '')

    def partial_clone(self, filter_spec):
        repo = self.make({'a.md': 'ordinary'})
        self.git(repo, 'config', 'uploadpack.allowFilter', 'true')
        part = self.dir / 'part'
        self.git(self.dir, 'clone', '-q', '--no-checkout', '--filter=' + filter_spec, repo.as_uri(), str(part))
        return part

    def missing(self, repo):
        objects = self.git(repo, 'rev-list', '--objects', '--missing=print', 'HEAD')
        return [row for row in objects.splitlines() if row.startswith('?')]

    def test_missing_objects_are_not_fetched(self):
        part = self.partial_clone('blob:none')
        before = self.missing(part)
        self.assertEqual(len(before), 1)
        with self.assertRaisesRegex(tool.Unreadable, 'extra: the content of a.md is not in this clone. Fetch it yourself'):
            self.search(part, pattern='nowhere')
        self.assertEqual(self.missing(part), before)

    def check_partial(self, filter_spec):
        part = self.partial_clone(filter_spec)
        before = self.missing(part)
        self.assertEqual(len(before), 1)
        commit = self.git(part, 'rev-parse', 'HEAD')
        self.review['repos'][1].update(path=str(part), commit=commit)
        self.captures['meadow'].update(commit=commit)
        self.record()['evidence'] = [{'ref': 'a.md:1', 'quote': 'ordinary'}]
        code, out = self.run_tool('check')
        self.assertEqual(self.missing(part), before)
        self.assertEqual(code, 2, out)
        return out

    def test_check_leaves_missing_blob_alone(self):
        out = self.check_partial('blob:none')
        self.assertIn('meadow: the content of a.md is not in this clone. Fetch it yourself', out)

    def test_check_leaves_missing_tree_alone(self):
        out = self.check_partial('tree:0')
        self.assertIn('meadow: cannot read the file list', out)
        self.assertIn('use a complete clone', out)

    def test_review_folder_inside_a_repository(self):
        self.git(self.dir, 'init', '-q')
        self.review['repos'][1]['path'] = str(self.dir)
        self.fails('the review folder is inside meadow', code=2)

    def test_review_folder_in_an_ignored_place(self):
        repo, outer = self.make({'.gitignore': 'drafts/\n', 'a.md': 'ordinary'}), self.dir
        self.dir = repo / 'drafts/review'
        self.addCleanup(setattr, self, 'dir', outer)
        self.dir.mkdir(parents=True)
        self.review['repos'][1].update(path=str(repo))
        self.review['repos'][1].pop('commit')
        self.assertEqual(self.run_tool('pin')[0], 0)

    def test_one_folder_under_two_names(self):
        self.review['repos'][1]['path'] = self.review['repos'][0]['path']
        self.fails('two entries have the same path', code=2)

    def test_folder_of_worktrees_and_accents(self):
        repo, home = self.make({'a.md': 'ordinary cafe\u0301\n'}), self.dir / 'home'
        home.mkdir()
        self.git(self.dir, 'clone', '-q', '--bare', str(repo), str(home / '.bare'))
        (home / '.git').write_text('gitdir: ./.bare\n')
        self.assertIn('said to be absent', self.search(home, pattern='caf\u00e9')[0][0])
        one = tool.Repo({'name': 'x', 'path': str(home), 'visibility': 'public', 'commit': self.git(repo, 'rev-parse', 'HEAD')})
        self.assertIsNone(one.problem())

    def test_broken_forms_are_problems_not_crashes(self):
        good = self.finding
        self.finding = {**good, 'questions': [['WORD-01']]}
        self.assertIn('no question', self.run_tool('check')[1])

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
