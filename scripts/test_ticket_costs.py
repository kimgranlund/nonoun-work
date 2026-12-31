"""Black-box cases for the read-only ticket report. All records are synthetic."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name('ticket-costs.py')
BEFORE = '2026-01-01T23:59:59Z'
AFTER = '2026-01-02T00:00:00Z'


class Report(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / '.sdlc'
        self.state.mkdir()
        (self.state / 'config').write_text('work_root: docs/work\n')
        self.task = self.make(1)

    def make(self, n, legacy=False):
        key = f'{n:04d}-example'
        home = self.root / 'docs/work' / ('.' + key)
        home.mkdir(parents=True)
        (home / 'handoff.md').write_text(
            f'---\nid: T-{n:04d}\nsize: L2 # ticket\n---\n## Acceptance criteria\n'
            '- [x] first\n- [ ] second\n## Outcome\n- [x] extra\n')
        if legacy:
            return home
        folder = self.state / 'runtime/tasks' / key
        folder.mkdir(parents=True)
        return folder

    def add(self, folder, role, stamp=AFTER, **fields):
        with (folder / 'runs.jsonl').open('a') as file:
            print(json.dumps(dict(role=role, ts=stamp, **fields)), file=file)

    def verify(self, folder, n, verdict='pass', reason='None', stamp=AFTER, **fields):
        name = f'verifier-L2-{n}.md'
        (folder / name).write_text(f'## Verdict\n{verdict}\n## For the next attempt\n{reason}\n## Notes\nSECRET\n')
        self.add(folder, 'verifier', stamp, file=name, **fields)

    def call(self, *options, status=0):
        p = subprocess.run([sys.executable, str(SCRIPT), str(self.root), *options],
                           text=True, capture_output=True, timeout=10)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertNotIn('SECRET', p.stdout + p.stderr)
        self.assertNotIn(str(self.root), p.stdout + p.stderr)
        return p.stdout

    def data(self, *options):
        return json.loads(self.call('--json', *options))

    def test_hosts_steps_repeats(self):
        step = self.task / 'step-1.superseded-2'
        step.mkdir()
        self.add(self.task, 'planner', cost_usd=100)
        self.add(step, 'builder', backend='codex', duration_ms=900, cost_usd=0,
                 usage=dict(input_tokens=100, output_tokens=20, cached_input_tokens=50))
        self.add(self.task, 'solo', backend='claude', duration_ms=300, cost_usd=1.25, cost_estimated=True,
                 usage=dict(input_tokens=10, output_tokens=20, cache_read_input_tokens=30, cache_creation_input_tokens=5))
        self.verify(self.task, 2, duration_ms=100, usage=dict(total_tokens=42), cost_usd=1)
        self.verify(step, 1, 'fail', 'Missing rule proof for bad input ' + 'example ' * 20,
                    BEFORE, duration_ms=200, cost_usd=.5, usage=dict(input_tokens=1, output_tokens=2))
        row, = self.data()['tickets']
        self.assertEqual((row['ticket'], row['size'], row['criteria']), ('T-0001', 'L2', 2))
        self.assertEqual((row['builders'], row['checks'], row['verdicts']), (2, 2, ['fail', 'pass']))
        self.assertEqual(row['build'], dict(ms=1200, tokens=185, usd=1.25, estimated=True))
        self.assertEqual(row['check'], dict(ms=300, tokens=45, usd=1.5, estimated=False))
        self.assertEqual(row['first_failure']['reason'].split(), 'Missing rule proof for bad input'.split() + ['example'] * 9)
        self.assertIn('rule proof missing: yes', self.call())

    def test_legacy_verifier(self):
        self.add(self.task, 'verifier', level='L2')
        (self.task / 'verifier-L2.md').write_text('## Verdict\nfail\n## For the next attempt\nMissing rule proof\n')
        self.verify(self.task, 2)
        report = self.data()
        row, = report['tickets']
        self.assertEqual(row['verdicts'], ['fail', 'pass'])
        self.assertEqual(row['first_failure']['rule_proof_missing'], 'yes')
        self.assertEqual(report['unreadable'], 0)

    def test_failed_attempt(self):
        self.add(self.task, 'builder', attempt_id='ok', duration_ms=300, cost_usd=1)
        for aid, status in [('ok', 'completed'), ('lost', 'failed')]:
            (self.task / f'{aid}.attempt.json').write_text(json.dumps(dict(
                role='builder', attempt_id=aid, status=status, started_at=AFTER, finished_at='2026-01-02T00:00:30Z')))
        row, = self.data()['tickets']
        self.assertEqual(row['builders'], 2)
        self.assertEqual(row['build']['ms'], 30300)
        self.assertIsNone(row['build']['usd'])

    def test_path_before_reason(self):
        self.verify(self.task, 1, 'fail', 'src/parser.py:45 missing rule proof')
        self.verify(self.make(2), 1, 'fail', '/SECRET/parser.py:45 missing rule proof')
        for row in self.data()['tickets']:
            self.assertEqual(row['first_failure'], dict(reason='missing rule proof', rule_proof_missing='yes'))

    def test_resumed(self):
        old = self.task / 'verifier-L2-fail-1.md'
        old.write_text('## Verdict\nfail\n## For the next attempt\nRule proofs present but parsing fails\n')
        self.verify(self.task, 2, earlier_fails=[dict(file=old.name, ts=BEFORE)], cost_usd=2)
        self.verify(self.task, 3, 'fail', 'Missing rule proof', cost_usd=0)
        row, = self.data()['tickets']
        self.assertEqual(row['verdicts'], ['fail', 'pass', 'fail'])
        self.assertEqual(row['first_failure']['rule_proof_missing'], 'no')
        self.assertEqual(row['check']['usd'], 2)

    def test_nested_records(self):
        deep = '{"role":"builder","status":"completed","extra":' + '[' * 600 + '0' + ']' * 600 + '}'
        (self.task / 'runs.jsonl').write_text(deep + '\n')
        (self.task / 'deep.attempt.json').write_text(deep)
        self.add(self.task, 'builder')
        report = self.data()
        self.assertEqual(report['unreadable'], 2)
        self.assertEqual(report['tickets'][0]['builders'], 1)

    def test_interruption_damage_unknown(self):
        self.add(self.task, 'builder', cost_usd=2, attempt_id='a')
        self.verify(self.task, 1, 'fail', 'Bad input', cost_usd=1)
        self.verify(self.task, 2, cost_usd=None)
        for aid in ('a', 'b'):
            (self.task / f'{aid}.attempt.json').write_text(json.dumps(dict(
                role='builder', attempt_id=aid, status='interrupted', started_at=BEFORE, finished_at=AFTER)))
        (self.task / 'bad.attempt.json').write_text('{')
        with (self.task / 'runs.jsonl').open('ab') as f:
            f.write(b'[]\n\xff\n{')
        report = self.data()
        row, = report['tickets']
        self.assertEqual(report['unreadable'], 4)
        self.assertEqual(row['builders'], 2)
        self.assertIsNone(row['build']['usd'])
        self.assertIsNone(row['check']['usd'])
        self.assertEqual(row['first_failure']['rule_proof_missing'], 'unknown')
        self.assertIn('Unreadable records: 4', self.call())
        self.assertIn('unknown/unknown/unknown', self.call())

    def test_split_and_since(self):
        env = dict(os.environ, GIT_AUTHOR_DATE=AFTER, GIT_COMMITTER_DATE=AFTER,
                   GIT_AUTHOR_NAME='Example', GIT_AUTHOR_EMAIL='example@example.invalid',
                   GIT_COMMITTER_NAME='Example', GIT_COMMITTER_EMAIL='example@example.invalid')
        for args in (['init', '-q'], ['commit', '-qm', 'example', '--allow-empty'], ['tag', 'v1']):
            subprocess.run(['git', *args], cwd=self.root, env=env, check=True)
        self.add(self.task, 'solo', BEFORE)
        self.verify(self.task, 1)
        self.add(self.make(2, legacy=True), 'builder')
        other = self.make(3)
        for i in range(3):
            self.verify(other, i)
        self.add(self.make(4), 'solo', None)
        groups = self.data('--split', 'v1')['groups']
        self.assertEqual(groups['before'], dict(tickets=1, median=1, range=[1, 1]))
        self.assertEqual(groups['since'], dict(tickets=2, median=1.5, range=[0, 3]))
        self.assertEqual(groups['undated']['tickets'], 1)
        self.assertIn('since tickets: 2 median checks: 1.5 range: 0-3', self.call('--split', 'v1'))
        for value in ('v1', '2026-01-02'):
            self.assertEqual([r['ticket'] for r in self.data('--since', value)['tickets']], ['T-0002', 'T-0003'])
        self.call('--split', 'v1~1', status=2)

    def test_linked_tree(self):
        with tempfile.TemporaryDirectory() as other:
            state = Path(other) / '.sdlc'
            state.mkdir()
            (state / 'runtime').symlink_to(self.state / 'runtime')
            self.verify(self.task, 1, 'fail', 'SECRET')
            p = subprocess.run([sys.executable, str(SCRIPT), other], capture_output=True, text=True)
            self.assertEqual(p.returncode, 2)
            self.assertNotIn('SECRET', p.stdout + p.stderr)
            self.assertNotIn(str(self.root), p.stdout + p.stderr)

    def test_private_and_read_only(self):
        (self.task / 'verifier-L2.md').symlink_to(self.root / 'SECRET')
        (self.root / 'SECRET').write_text('## Verdict\nfail\n## For the next attempt\nSECRET')
        self.add(self.task, 'verifier', file='verifier-L2.md', prompt='SECRET')
        self.add(self.task, 'verifier', file=str(self.root / 'SECRET'))
        self.verify(self.task, 2, 'fail', 'Parsing failed at /outside/SECRET')
        self.verify(self.make(2), 1, 'fail', 'Bad syntax. Prompt: SECRET')
        self.verify(self.make(3), 1, 'fail', 'Bad syntax. Prompt:/outside SECRET')

        def snapshot():
            return {p: p.stat().st_mtime_ns for p in self.root.rglob('*')}
        before = snapshot()
        self.assertIn('Parsing failed', self.call())
        self.assertEqual(self.data()['unreadable'], 2)
        self.call('--since', '/outside/SECRET', status=2)
        self.assertEqual(before, snapshot())


if __name__ == '__main__':
    unittest.main()
