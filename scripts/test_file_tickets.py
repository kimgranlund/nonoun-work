#!/usr/bin/env python3
"""Whole-command filing with the ticket store's REST stand-in in a fresh Git repository."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'plugins/sdlc/scripts'))
import ticket_issues as ti

COMMAND = [sys.executable, '-B', HERE / 'file-tickets.py']
# A lost reply after the stand-in has durably changed its state.
FAKE = ti.FAKE_GH.replace('def out(value):', '''def out(value):
    if os.environ.get("STOP") == method + " " + rest:
        die("interrupted after " + method + " " + rest)
''')


class Filing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        self.env = dict(os.environ, FAKE_GH_DIR=tmp.name, PATH=tmp.name + os.pathsep + os.environ['PATH'])
        for key in list(self.env):
            if key.startswith('GIT_'):
                del self.env[key]
        gh = self.base / 'gh'
        gh.write_text(FAKE)
        gh.chmod(0o755)
        self.git('init', '-q')
        (self.repo / 'AGENTS.md').write_text("""# Project
<!-- sdlc:settings:start -->
ticket_folders: numbered
work_root: docs/work
ticket_store: github
<!-- sdlc:settings:end -->
""")
        self.work = self.repo / 'docs/work'
        self.work.mkdir(parents=True)
        self.batch = self.base / 'tickets.json'
        self.issues = self.base / 'issues.json'
        self.calls = self.base / 'calls.log'
        self.row, = json.loads(subprocess.check_output(COMMAND + ['--example'], cwd=self.repo, env=self.env))
        self.other = dict(self.row, slug='second', owner='claude', type='feature', size='L2', shared=[])

    def git(self, *args):
        return subprocess.check_output(['git', *args], env=self.env, cwd=self.repo)

    def file(self, *rows, go=False, stop='', error=''):
        self.batch.write_text(json.dumps(rows))
        run = subprocess.run(COMMAND + [self.batch] + (['--go'] if go else []),
                             cwd=self.repo, env=dict(self.env, STOP=stop), capture_output=True, text=True)
        if error or stop:
            self.assertNotEqual(run.returncode, 0)
            self.assertIn(error or 'interrupted after ' + stop, run.stderr)
        else:
            self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def test_validate_every_row_first(self):
        missing = self.other.copy()
        missing.pop('context')
        for bad, why in [(missing, 'context'), (dict(self.other, extra=True), 'extra'),
                         (dict(self.other, owner='team'), 'owner'), (self.row, 'duplicate'),
                         (dict(self.other, files=['../x']), 'path'), (dict(self.other, criteria=[]), 'criteria')]:
            self.file(self.row, bad, go=True, error=why)
        self.assertFalse(self.calls.exists())
        self.assertEqual(list(self.work.iterdir()), [])

    def test_preview_and_apply(self):
        before = self.git('status', '--porcelain')
        out = self.file(self.row, self.other)
        self.assertIn('keep-report', out)
        self.assertIn('second', out)
        self.assertEqual(out.count('steps.py lint passed'), 2)
        self.assertIn('docs_check.py passed', out)
        self.assertEqual(before, self.git('status', '--porcelain'))
        self.assertEqual(self.git('for-each-ref'), b'')
        self.assertTrue(all(json.loads(x)[2] == 'GET' for x in self.calls.read_text().splitlines()))
        # Lose the second local ticket's first readback after the first is complete.
        self.file(self.row, self.other, go=True, stop='GET /issues/2')
        self.assertEqual(len(list(self.work.glob('*/handoff.md'))), 2)
        out = self.file(self.row, self.other, go=True)
        self.assertEqual(len(json.loads(self.issues.read_text())), 2)
        self.assertIn("git commit", out.splitlines()[-1])
        self.assertTrue(out.splitlines()[-1].endswith('git push'))
        self.assertEqual(self.git('for-each-ref', 'refs/heads'), b'')
        self.assertEqual(self.git('ls-files'), b'')
        for i, (item, row) in enumerate(zip(json.loads(self.issues.read_text()), [self.row, self.other]), 1):
            self.assertIn(f'T-{i:04d} #{i}', out)
            labels = ti.label_names(item)
            for k in ('agent:', 'next:'):
                self.assertEqual([s for s in labels if s.startswith(k)], [k + row['owner']])
            self.assertIn('status:ready', labels)
            path = self.work / f"{i:04d}-{row['slug']}" / 'handoff.md'
            self.assertEqual(path.read_text(), ti.local_text(item['body'], i))
            self.assertIn(row['criteria'][1], path.read_text())
            self.assertIn(row['title'], (self.work / 'ROADMAP.md').read_text())
        out = self.file(dict(self.row, slug='third'))
        self.assertIn('scripts/report.py on #2', out)
        self.assertNotIn('on #1', out)

    def test_batch_reads(self):
        rows = [self.row, self.other, dict(self.row, slug='third')]
        self.file(*rows, go=True)
        calls = [json.loads(line) for line in self.calls.read_text().splitlines()]
        # One list for preview, a fresh list after each filing, including the final roadmap.
        self.assertEqual(sum('/issues?labels=ticket' in c[3] for c in calls), 4)
        self.assertEqual(sum(c[3].endswith('/git/ref/heads/main') for c in calls), 1)
        for n in range(1, 4):
            self.assertEqual([c[2] for c in calls if c[3].endswith(f'/issues/{n}')], ['GET'])

    def test_resume_after_first(self):
        rows = [self.row, self.other, dict(self.row, slug='third')]
        self.file(*rows, go=True, stop='GET /issues/1')
        issue, = json.loads(self.issues.read_text())
        self.assertIn('status:ready', ti.label_names(issue))
        self.assertNotIn('\nissue:', issue['body'])
        self.file(dict(self.row, owner='claude'), go=True, error='already assigned')
        self.file(*rows, go=True)
        issues = json.loads(self.issues.read_text())
        self.assertEqual([ti.slug_of(i['body']) for i in issues], [r['slug'] for r in rows])
        self.assertTrue(all('status:ready' in ti.label_names(i) for i in issues))

    def test_failed_head_prevents_writes(self):
        (self.base / 'fail-head').touch()
        self.file(self.row, go=True, error='Bad Gateway')
        self.assertFalse(self.issues.exists())
        self.assertFalse((self.base / 'refs.json').exists())
        self.assertEqual(list(self.work.iterdir()), [])

    def test_last_page_conflict(self):
        self.file(self.row, go=True)
        issue, = json.loads(self.issues.read_text())
        prs = [dict(number=n, labels=[dict(name='ticket')], state='open', pull_request={'url': 'pr'})
               for n in range(2, ti.PAGE + 2)]
        self.issues.write_text(json.dumps(prs + [issue]))
        self.file(dict(self.row, title='Changed'), go=True, error='different ticket')
        self.assertEqual(json.loads(self.issues.read_text()), prs + [issue])

    def test_resume_mixed_line_endings(self):
        row = dict(self.row, context='First line\r\nSecond line.', goal='One\rTwo',
                   do='Do\r\nthis', non_goals='Leave\rthat', criteria=['Keep\r\nboth.'])
        for _ in range(2):
            self.assertIn('T-0001 #1', self.file(row, go=True))
        issue, = json.loads(self.issues.read_text())
        self.assertNotIn('\r', issue['body'])
        self.assertIn('First line\nSecond line.', issue['body'])
        self.assertIn('One\nTwo', issue['body'])
        path, = self.work.glob('*/handoff.md')
        self.assertEqual(path.read_bytes(), ti.local_text(issue['body'], 1).encode())

    def test_failed_checks_prevent_writes(self):
        self.file(self.row, dict(self.other, context='Read .sdlc/absent.md.'), go=True, error='steps.py failed')
        (self.repo / 'docs/stray.md').write_text('# Documents\n[broken](missing.md)\n')
        self.file(self.row, go=True, error='docs_check.py failed')
        self.assertFalse(self.issues.exists())
        self.assertFalse((self.base / 'refs.json').exists())

    def test_resume_each_write(self):
        for step in ('POST /git/refs', 'POST /issues'):
            self.file(self.row, go=True, stop=step)
        issues = json.loads(self.issues.read_text())
        self.assertEqual(len(issues), 1)
        issues[0]['labels'] += [{'name': x} for x in ('agent:claude', 'next:claude', 'next:kim', 'keep')]
        self.issues.write_text(json.dumps(issues))
        (self.base / 'fail-patch').touch()
        self.file(self.row, go=True, error='patch refused')
        self.assertEqual(len(list(self.work.glob('*/handoff.md'))), 1)
        (self.base / 'fail-patch').unlink()
        self.file(self.row, go=True, stop='PATCH /issues/1')
        self.file(self.row, go=True)
        issue, = json.loads(self.issues.read_text())
        labels = ti.label_names(issue)
        self.assertIn('keep', labels)
        self.assertEqual(sorted(x for x in labels if x.startswith(('agent:', 'next:'))),
                         ['agent:codex', 'next:codex'])
        self.assertEqual(len(list(self.work.glob('*/handoff.md'))), 1)
        self.file(dict(self.row, goal='changed input'), go=True, error='different ticket')
        self.file(dict(self.row, owner='claude'), go=True, error='already assigned')
        self.assertEqual([issue], json.loads(self.issues.read_text()))


if __name__ == '__main__':
    unittest.main()
