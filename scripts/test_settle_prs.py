#!/usr/bin/env python3
"""Exercise settlement offline, including interruption after a successful write."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote

SPEC = importlib.util.spec_from_file_location('settle', Path(__file__).with_name('settle-prs.py'))
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)


def comment(n, body):
    date = '2026-12-01T01:00:00Z'
    return dict(id=n, body=body, user={'login': 'owner'}, author_association='OWNER',
                created_at=date, updated_at=date)


def request(n, head):
    return comment(n, f"""```pr-message
kind: review-request
project: nonoun-work
tool: codex
commit: {head}
wanted: check this change
wanted-from: nonoun-author
```""")


class Offline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / 'batch.json'
        self.writes = []
        self.stop = None
        self.head = 'a'*40
        self.rows, self.items, self.threads = [], {}, {}
        for n in [1, 2, 3]:
            ticket = 'T-100' + str(n)
            head = str(n)*40
            self.rows.append(dict(pr=n, head=head, ticket=ticket, verdict='pass', sentence='Checked the full file.'))
            folder = self.root / 'docs/work' / (ticket[2:] + '-case')
            folder.mkdir(parents=True)
            (folder / 'handoff.md').write_text(f'---\nid: {ticket}\nissue: {n+10}\n---\n')
            self.items[f'pulls/{n}'] = dict(title=ticket + ': work', state='closed', head={'sha':head},
                                            base={'ref':'main'}, labels=[{'name':'next:claude'}])
            self.items[f'issues/{n+10}'] = dict(title=ticket + ': task', state='open', labels=[])
            self.threads[n] = [request(10, head), request(11, head), request(12, self.head),
                               dict(request(13, head), updated_at='2026-12-02T01:00:00Z')]
        self.real_run = app.run

    def run_command(self, *args):
        if args[0] == 'gh':
            return self.gh(*args[1:])
        if args[2] == app.SDLC / 'messages.py':
            return self.real_run(*args)
        self.assertEqual(args[2:4], (app.SDLC / 'tickets.py', 'close'))
        n = int(args[4].split('-')[0]) - 1000
        self.assertEqual(args[5], '--reason')
        self.assertIn(self.rows[n-1]['head'], args[6])
        self.items[f'issues/{n+10}']['state'] = 'closed'
        self.write('ticket', n)
        return ''

    def write(self, kind, n):
        self.assertNotIn((kind,n), self.writes)
        self.writes.append((kind,n))
        if self.stop == len(self.writes):
            raise ValueError('interrupted after write')

    def gh(self, command, path, *args):
        self.assertEqual(command, 'api')
        if path == 'user':
            return '{"login":"owner"}'
        self.assertTrue(path.startswith(app.REPO + '/'))
        path = path[len(app.REPO)+1:]
        if path.startswith('compare/'):
            self.assertTrue(path.endswith('...main'))
            head = path.split('/')[1][:40]
            return json.dumps({'merge_base_commit':{'sha': 'b'*40 if head == self.head else head}})
        n = int(path.split('/')[1])
        if path.endswith('/comments?per_page=100'):
            self.assertIn('--paginate', args)
            return json.dumps(self.threads[n][:1]) + '\n' + json.dumps(self.threads[n][1:])
        if not args:
            return json.dumps(self.items[path])
        if path.endswith('/comments'):
            self.assertEqual(args[0], '-f')
            self.threads[n].append(comment(20, args[1].removeprefix('body=')))
            self.write('comment', n)
        elif path.endswith('/labels'):
            self.assertEqual(args[0], '-f')
            self.assertTrue(args[1].startswith('labels[]=next:'))
            name = args[1].removeprefix('labels[]=')
            self.items[f'issues/{n}']['labels'].append({'name': name})
            self.write('add ' + name, n)
        elif '/labels/' in path:
            self.assertEqual(args, ('-X','DELETE'))
            key = f'pulls/{n}' if n <= 3 else f'issues/{n}'
            name = unquote(path.split('/labels/')[1])
            self.items[key]['labels'].remove({'name': name})
            self.write('remove ' + name, n)
        else:
            self.assertEqual(args, ('-X','PATCH','-f','state=closed'))
            self.assertEqual(path, f'pulls/{n}')
            self.items[path]['state'] = 'closed'
            self.write('stack', n)
        return ''

    def invoke(self, go=True):
        self.file.write_text(json.dumps(self.rows))
        output = io.StringIO()
        argv = ['settle-prs.py',str(self.file)] + (['--go'] if go else [])
        with patch.object(app, 'ROOT', self.root), patch.object(app, 'run', self.run_command), \
                patch.object(sys, 'argv', argv), contextlib.redirect_stdout(output):
            code = app.main()
        self.assertEqual(len(output.getvalue().splitlines()), len(self.rows))
        return code, output.getvalue()

    def test_join_draft_preview(self):
        spec = importlib.util.spec_from_file_location('join', Path(__file__).with_name('join-prs.py'))
        join = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(join)
        joined = [(str(row['pr']), row['head']) for row in self.rows]
        titles = [item['title'] for key, item in self.items.items() if key.startswith('pulls/')]
        output = io.StringIO()
        with patch.object(join.subprocess, 'check_output', side_effect=titles), contextlib.redirect_stdout(output):
            join.draft(self.root, self.root, joined)
        self.file = Path(output.getvalue().strip().removeprefix('Settlement draft: '))
        self.rows = json.loads(self.file.read_text())
        with self.assertRaisesRegex(ValueError, 'explicit pass decisions'):
            app.batch(self.file)
        for row in self.rows:
            row['verdict'] = 'pass'
        self.file.write_text(json.dumps(self.rows))
        with self.assertRaisesRegex(ValueError, 'sentence'):
            app.batch(self.file)
        for row in self.rows:
            row['sentence'] = 'Checked the full file.'
        code, text = self.invoke(False)
        self.assertEqual(code, 0, text)
        self.assertEqual(text.count('post verdict'), 3)
        self.assertEqual(self.writes, [])

    def test_preview(self):
        self.items['pulls/1'].update(state='open',base={'ref':'topic'})
        code, text = self.invoke(False)
        self.assertEqual(code,0)
        self.assertIn('in main: yes, request: 11',text)
        self.assertIn('close stacked PR',text)
        self.assertEqual(self.writes,[])

    def test_moved_and_not_in_main(self):
        self.items['pulls/1']['head']['sha'] = 'f'*40
        self.items['pulls/2']['head']['sha'] = self.rows[1]['head'] = self.head
        code, text = self.invoke()
        self.assertEqual(code,1)
        self.assertIn('GitHub head differs',text)
        self.assertIn('in main: no',text)
        self.assertEqual(self.writes,[('comment',3),('remove next:claude',3),('ticket',3)])

    def test_restart(self):
        self.rows = self.rows[:1]
        self.items['pulls/1'].update(state='open',base={'ref':'topic'})
        self.items['issues/11']['labels'] = [{'name':'next:claude'}]
        for step in range(1,6):
            self.stop = step
            self.assertEqual(self.invoke()[0],1)
        self.assertEqual(self.invoke()[0],0)
        self.assertEqual(self.writes, [('comment', 1), ('remove next:claude', 1),
                                       ('remove next:claude', 11), ('ticket', 1), ('stack', 1)])
        body = self.threads[1][-1]['body']
        self.assertIn('answers: 11',body)
        self.assertIn('Commit ' + '1'*40 + ' is in main.',body)

    def test_next_validation_before_first_write(self):
        original = self.rows[1]
        for fields in [dict(keep_open='Wait.'), dict(keep_open='Wait.', next='other'),
                       dict(keep_open='Wait.', next=None), dict(next='kim'), dict(next=None)]:
            with self.subTest(fields=fields):
                self.rows[1] = dict(original, **fields)
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as exit:
                    self.invoke()
                self.assertEqual(exit.exception.code, 2)
                self.assertIn('#2', errors.getvalue())
                self.assertIn('next', errors.getvalue())
                self.assertEqual(self.writes, [])

    def test_next_preview_and_restart(self):
        self.rows = self.rows[:1]
        self.rows[0].update(keep_open='Wait.', next='codex')
        item = self.items['issues/11']
        item['labels'] = [{'name': name} for name in ('ticket', 'next:claude', 'next:kim')]
        code, text = self.invoke(False)
        self.assertEqual(code, 0)
        self.assertIn('next:codex', text)
        self.assertEqual(self.writes, [])
        for step in range(1, 6):
            self.stop = step
            self.assertEqual(self.invoke()[0], 1)
            self.assertTrue(any(label['name'].startswith('next:') for label in item['labels']))
        self.assertEqual(self.invoke()[0], 0)
        self.assertEqual(item['state'], 'open')
        self.assertEqual(item['labels'], [{'name': 'ticket'}, {'name': 'next:codex'}])
        self.assertEqual(len(self.writes), 5)
        self.assertEqual(self.writes[2], ('add next:codex', 11))

    def test_next_missing_or_already_present(self):
        self.rows[0].update(keep_open='Wait.', next='kim')
        self.rows[1].update(keep_open='Wait.', next='claude')
        self.items['issues/12']['labels'] = [{'name': 'next:claude'}]
        self.assertEqual(self.invoke()[0], 0)
        self.assertEqual(self.items['issues/11']['labels'], [{'name': 'next:kim'}])
        self.assertEqual(self.items['issues/12']['labels'], [{'name': 'next:claude'}])
        self.assertFalse(any(n == 12 for _, n in self.writes))

    def test_keep_open_and_missing_request(self):
        self.rows[0].update(keep_open='Needs measurements.', next='claude')
        self.threads[2] = [comment(30,'ignore this plain comment')]
        code, text = self.invoke()
        self.assertEqual(code,1)
        self.assertIn('request: none',text)
        self.assertIn('Needs measurements.',self.threads[1][-1]['body'])
        self.assertNotIn(('ticket',1),self.writes)
        self.assertFalse(any(n == 2 for _,n in self.writes))
        self.assertIn(('ticket',3),self.writes)


if __name__ == '__main__':
    unittest.main()
