"""Offline looks using paged REST replies and a read-only gh stand-in."""
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location('look', Path(__file__).with_name('coordination-look.py'))
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)
NOW = '2026-12-30T12:00:00Z'
HEAD = 'a' * 40


def comment(number, body, time=NOW):
    return dict(id=number, user={'login': 'shared'}, author_association='OWNER',
                body=body, created_at=time, updated_at=time)


def issue(n, *labels):
    return dict(number=n, title=f'work {n}', labels=[dict(name=name) for name in labels])


def form(n, target, head=HEAD, answer=None):
    kind = 'review-request' if answer is None else 'verdict'
    extra = '' if answer is None else f'answers: {answer}\nverdict: fail\n'
    return comment(n, f"""```pr-message
kind: {kind}
project: nonoun-work
tool: codex
commit: {head}
{extra}wanted: check
wanted-from: {target}
```""")


class Look(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.board, self.issues, self.pulls = [], [], []
        self.data = {'issues/824/comments': self.board, 'issues': self.issues, 'pulls': self.pulls}
        self.calls = []

    def gh(self, args, **kwargs):
        self.calls.append(args)
        for path, rows in self.data.items():
            query = '?state=open&per_page=100' if path in ('issues', 'pulls') else '?per_page=100'
            if args == ['gh', 'api', '--paginate', 'repos/{owner}/{repo}/' + path + query]:
                if rows is None:
                    raise subprocess.CalledProcessError(1, args)
                text = '\n'.join(json.dumps([row]) for row in rows) or '[]'
                return subprocess.CompletedProcess(args, 0, text)
        self.fail(f'unexpected or writing call: {args}')

    def run_look(self, code, side='codex', *flags, free=(0, 0)):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(app, 'ROOT', self.root), patch.object(app, 'datetime', wraps=datetime) as clock, \
                patch.object(sys, 'argv', ['look', '--as', side, *flags]), \
                patch.object(subprocess, 'run', self.gh), redirect_stdout(out), redirect_stderr(err):
            clock.now.return_value = app.timestamp(NOW)
            clock.min = datetime.min
            self.assertEqual(app.main(), code, err.getvalue())
        self.error = err.getvalue()
        text = out.getvalue()
        if code == 2:
            return text
        codex, claude = free
        footer = 'Fewer than three free tickets for codex.\n' if codex < 3 else ''
        footer += f'Free tickets: codex {codex}, claude {claude}.\n'
        self.assertTrue(text.endswith(footer), text)
        body = text[:-len(footer)]
        self.assertNotIn('Fewer than three', body)
        return body

    def test_quiet_reads_only(self):
        self.assertEqual(self.run_look(0), 'No news. Open for codex: 0.\n')
        self.assertEqual(len(self.calls), 3)

    def test_repeat_and_return(self):
        self.issues.append(issue(1, 'next:codex'))
        self.run_look(10)
        quiet = self.run_look(0).splitlines()
        self.assertEqual(quiet, ['No news. Open for codex: 1.', 'Unchanged queue entries: 1.'])
        self.assertEqual(self.run_look(0, 'codex', '--all').splitlines(),
                         ['No news. Open for codex: 1.', 'next:codex #1 "work 1"'])
        self.issues.clear()
        self.run_look(0)
        self.issues.append(issue(1, 'next:codex'))
        self.assertIn('NEW next:codex #1', self.run_look(10))

    def test_new_comment_same_second(self):
        self.board.append(comment(1, 'claude: first'))
        self.run_look(10)
        self.board.append(comment(2, 'claude: second'))
        self.assertEqual(self.run_look(10), f'NEW #824 data from "shared" {NOW} "claude: second"\n')
        self.run_look(0)

    def test_new_item(self):
        self.issues.append(issue(1, 'next:codex'))
        self.run_look(10)
        self.issues.append(issue(2, 'next:codex'))
        self.assertEqual(self.run_look(10).splitlines(),
                         ['NEW next:codex #2 "work 2"', 'Unchanged queue entries: 1.'])
        self.issues.append(issue(3, 'next:codex'))
        self.assertEqual(self.run_look(10, 'codex', '--all').splitlines(),
                         ['next:codex #1 "work 1"', 'next:codex #2 "work 2"', 'NEW next:codex #3 "work 3"'])
        self.issues.reverse()
        self.run_look(0)

    def test_overlapping_pages(self):
        # An insertion can push the last row of one page onto the next.
        labels = ('ticket', 'status:ready', 'agent:codex', 'next:codex')
        self.issues.extend([issue(3, *labels), issue(2, *labels), issue(2, *labels)])
        self.pulls.extend([dict(number=1, head=dict(sha='b' * 40)), dict(number=1, head=dict(sha=HEAD))])
        self.data['issues/1/comments'] = [form(11, 'codex')]
        self.assertEqual(self.run_look(10, free=(2, 0)).splitlines(),
                         ['NEW next:codex #3 "work 3"', 'NEW next:codex #2 "work 2"',
                          f'NEW review PR #1 {HEAD} requested by "shared" (comment 11)'])
        self.assertEqual(len(self.calls), 4)  # One thread read despite the overlapping pull pages.
        self.assertEqual(self.run_look(0, free=(2, 0)).splitlines(),
                         ['No news. Open for codex: 3.', 'Unchanged queue entries: 3.'])

    def test_free_tickets(self):
        self.issues.extend(issue(n, 'ticket', 'status:ready', 'agent:codex', 'next:codex') for n in range(1, 4))
        self.issues.extend([
            issue(4, 'ticket', 'status:ready', 'agent:claude', 'next:claude'),
            issue(5, 'ticket', 'status:ready', 'agent:claude', 'next:codex'),
            issue(6, 'ticket', 'status:ready', 'agent:codex', 'next:codex', 'next:kim'),
            issue(7, 'ticket', 'status:ready', 'agent:codex', 'agent:claude', 'next:codex'),
            issue(8, 'ticket', 'status:claimed', 'agent:codex', 'next:codex'),
            issue(9, 'status:ready', 'agent:codex', 'next:codex'),
            dict(issue(10, 'ticket', 'status:ready', 'agent:codex', 'next:codex'), pull_request={})])
        self.run_look(10, free=(3, 1))
        self.board.extend([comment(1, 'codex: taking T-0001 (#1)'),
                           comment(2, 'nonoun-author: taking T-0004 (#4)')])
        self.run_look(10, free=(2, 0))
        self.run_look(0, free=(2, 0))
        self.run_look(10, 'claude', '--since', NOW, free=(2, 0))
        self.board.append(comment(3, 'codex: T-0001 (#1) released, branch work'))
        self.run_look(0, free=(3, 0))

    def test_bad_state(self):
        state = self.root / '.sdlc/coordination-look-codex.json'
        state.parent.mkdir()
        for data in (b'\xff', b'{', b'{}', json.dumps(dict(time=NOW, seen=[], queue=[42])).encode()):
            state.write_bytes(data)
            self.assertEqual(self.run_look(2), '')
            self.assertIn(state.name, self.error)
            self.assertIn('--since', self.error)
            self.run_look(0, 'codex', '--since', NOW)
            self.assertEqual(state.read_bytes(), data)

    def test_new_review_head(self):
        self.pulls.append(dict(number=1, head=dict(sha=HEAD)))
        self.data['issues/1/comments'] = [form(1, 'codex')]
        self.run_look(10)
        self.assertEqual(self.run_look(0).splitlines(),
                         ['No news. Open for codex: 1.', 'Unchanged queue entries: 1.'])
        self.assertIn(f'review PR #1 {HEAD}', self.run_look(0, 'codex', '--all'))
        new = 'b' * 40
        self.pulls[0]['head']['sha'] = new
        self.data['issues/1/comments'].append(form(2, 'codex', new))
        self.assertEqual(self.run_look(10).splitlines(),
                         [f'NEW review PR #1 {new} requested by "shared" (comment {n})' for n in (1, 2)])
        self.assertIn('Open for codex: 2.', self.run_look(0))
        self.data['issues/1/comments'].append(form(3, 'nobody', new, answer=1))
        self.assertIn('Open for codex: 1.', self.run_look(0))

    def test_review_taken(self):
        self.pulls.append(dict(number=1, head=dict(sha=HEAD)))
        rows = self.data['issues/1/comments'] = [form(11, 'claude')]
        request = f'review PR #1 {HEAD} requested by "shared" (comment 11)'
        self.assertEqual(self.run_look(10, 'claude').splitlines(), ['NEW ' + request])
        rows.append(comment(12, f"""```pr-message
kind: taking
project: nonoun-work
tool: nonoun-author
commit: {HEAD}
answers: 11
wanted: wait for verdict
wanted-from: codex
```"""))
        taken = request + ' taken by "nonoun-author" (comment 12)'
        self.assertEqual(self.run_look(10, 'claude').splitlines(), ['NEW ' + taken])
        self.assertEqual(self.run_look(0, 'claude').splitlines(),
                         ['No news. Open for claude: 1.', 'Unchanged queue entries: 1.'])
        self.assertEqual(self.run_look(0, 'claude', '--all').splitlines(), ['No news. Open for claude: 1.', taken])
        rows.append(form(13, 'codex', answer=11))
        self.assertEqual(self.run_look(0, 'claude', '--all').splitlines(), ['No news. Open for claude: 0.'])

    def test_reissued_review(self):
        self.pulls.append(dict(number=1, head=dict(sha=HEAD)))
        rows = self.data['issues/1/comments'] = [form(11, 'codex')]
        first = f'review PR #1 {HEAD} requested by "shared" (comment 11)'
        second = f'review PR #1 {HEAD} requested by "shared" (comment 12)'
        self.assertEqual(self.run_look(10).splitlines(), ['NEW ' + first])
        rows.append(form(12, 'codex'))
        self.assertEqual(self.run_look(10).splitlines(), ['NEW ' + second, 'Unchanged queue entries: 1.'])
        self.assertEqual(self.run_look(0, 'codex', '--all').splitlines(),
                         ['No news. Open for codex: 2.', first, second])
        rows.append(form(13, 'nobody', answer=12))
        self.assertEqual(self.run_look(0).splitlines(),
                         ['No news. Open for codex: 1.', 'Unchanged queue entries: 1.'])
        self.assertEqual(self.run_look(0, 'codex', '--all').splitlines(), ['No news. Open for codex: 1.', first])

    def test_new_fault(self):
        self.issues.append(issue(1, 'next:kim'))
        self.run_look(10)
        self.issues.append(issue(2, 'agent:claude'))
        self.assertIn('NEW label fault #2', self.run_look(10))
        self.assertIn('Open for codex: 0.', self.run_look(0))

    def test_since_ignores_snapshot(self):
        self.issues.append(issue(1, 'next:codex'))
        self.run_look(10)
        state = self.root / '.sdlc/coordination-look-codex.json'
        before = state.read_bytes()
        self.board.append(comment(1, 'claude: at cutoff'))
        self.issues.append(issue(2, 'next:codex'))
        self.assertEqual(self.run_look(10, 'codex', '--since', NOW).splitlines(),
                         ['NEW next:codex #1 "work 1"', 'NEW next:codex #2 "work 2"'])
        self.assertEqual(state.read_bytes(), before)

    def test_old_state_and_failed_refresh(self):
        state = self.root / '.sdlc/coordination-look-codex.json'
        state.parent.mkdir()
        state.write_text(json.dumps(dict(time=NOW, seen=[1])))
        self.board.append(comment(1, 'claude: already seen'))
        self.issues.append(issue(1, 'next:codex'))
        self.assertEqual(self.run_look(10), 'NEW next:codex #1 "work 1"\n')
        before = state.read_bytes()
        self.issues.append(issue(2, 'next:codex'))
        self.data['pulls'] = None
        self.assertEqual(self.run_look(2), '')
        self.assertEqual(state.read_bytes(), before)
        self.data['pulls'] = []
        self.assertIn('NEW next:codex #2', self.run_look(10))

    def test_incomplete_comments(self):
        self.board.extend([comment(1, 'claude: new'), {'body': 'missing fields'}])
        self.assertEqual(self.run_look(2), '')
        self.assertFalse((self.root / '.sdlc').exists())

    def test_labels(self):
        self.issues.extend([issue(1, 'next:codex'), issue(2, 'next:claude'), issue(3, 'next:kim'),
                            issue(4, 'next:claude', 'next:kim'), issue(5, 'agent:codex'), issue(6),
                            dict(issue(7, 'next:codex'), pull_request={})])
        out = self.run_look(10)
        for part in ('next:codex #1', 'waiting for maintainer #3', 'label fault #4', 'label fault #5'):
            self.assertIn(part, out)
        for part in ('#2', '#6', '#7'):
            self.assertNotIn(part, out)

    def test_review(self):
        for n, rows in enumerate([
                [form(1, 'nonoun-author'), form(2, 'nobody', 'b' * 40, 1)],
                [form(1, 'claude'), form(2, 'nobody', answer=1)],
                [form(1, 'codex for nonoun-work')],
                [form(1, 'claude', 'b' * 40), form(2, 'nobody', 'b' * 40, 1)],
                [form(1, 'claude'), dict(form(2, 'nobody', answer=1), updated_at='2026-12-30T12:00:01Z')]],
                start=1):
            self.pulls.append(dict(number=n, head=dict(sha=HEAD)))
            self.data[f'issues/{n}/comments'] = rows
        self.assertEqual(self.run_look(10, 'claude').splitlines(),
                         [f'NEW review PR #{n} {HEAD} requested by "shared" (comment 1)' for n in (1, 4, 5)])
        self.data['issues/4/comments'].append(form(3, 'nobody', HEAD, 1))
        self.assertNotIn('review PR #4 ', self.run_look(0, 'claude', '--all'))
        self.assertEqual(self.run_look(10), f'NEW review PR #3 {HEAD} requested by "shared" (comment 1)\n')

    def test_data(self):
        self.board.append(comment(1, 'nonoun-author to codex: "\n\x1b[31m\r\u202e\u2028' + 'å' * 650 + 'tail'))
        line, = self.run_look(10).splitlines()
        self.assertTrue(line.startswith('NEW #824 data from "shared" '))
        body = json.loads(line.split(' ', 6)[6])
        self.assertEqual(len(body), 600)
        self.assertTrue(body.isprintable())
        self.assertNotIn('tail', body)

    def test_sides_time_and_failure(self):
        self.board.extend([comment(1, 'claude: old', '2026-12-30T11:00:00Z'),
                           comment(2, 'codex: own'), comment(3, 'nonoun-author: recent')])
        out = self.run_look(10, 'codex', '--since', '2026-12-30T12:00:00+01:00')
        self.assertIn('recent', out)
        self.assertNotIn('old', out)
        self.assertNotIn('own', out)
        self.assertFalse((self.root / '.sdlc').exists())
        self.assertIn('old', self.run_look(10))
        state = self.root / '.sdlc/coordination-look-codex.json'
        before = state.read_bytes()
        self.run_look(0)
        self.assertIn('own', self.run_look(10, 'claude'))
        self.board.append(comment(4, 'claude: late'))
        self.run_look(10, 'codex', '--since', '2026-01-01T00:00:00Z')
        self.data['pulls'] = None
        self.assertEqual(self.run_look(2), '')
        self.assertEqual(state.read_bytes(), before)
        self.data['pulls'] = []
        self.assertIn('late', self.run_look(10))
        self.run_look(0)


if __name__ == '__main__':
    unittest.main()
