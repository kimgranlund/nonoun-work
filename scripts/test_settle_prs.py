#!/usr/bin/env python3
"""Exercise settlement offline, including interruption after a successful write."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import signal
import sys
import tempfile
import threading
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
        state = self.root / '.sdlc'
        state.mkdir()
        (state / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n')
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
            (folder / 'handoff.md').write_text(f'---\nid: {ticket}\nissue: {n+10}\n'
                                              f'title: Test {n}\nstatus: ready\nsize: L2\ntype: bug\n'
                                              'priority: P2\ncreated: 2026-12-01\ndepends: []\n---\n')
            self.items[f'pulls/{n}'] = dict(title=ticket + ': work', state='closed', head={'sha':head},
                                            base={'ref':'main'}, labels=[{'name':'next:claude'}])
            self.items[f'issues/{n+10}'] = dict(title=ticket + ': task', state='open', labels=[])
            self.threads[n] = [request(10, head), request(11, head), request(12, self.head),
                               dict(request(13, head), updated_at='2026-12-02T01:00:00Z')]

    def run_command(self, *args):
        if args[0] == 'gh':
            return self.gh(*args[1:])
        self.fail(f'unexpected command: {args}')

    def close(self, root, folder, *, reason, batch):
        self.assertIs(threading.current_thread(), threading.main_thread())
        self.assertEqual(root, self.root / '.sdlc')
        n = int(folder.split('-')[0]) - 1000
        self.assertIn(self.rows[n-1]['head'], reason)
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

    def invoke(self, go=True, real_roadmap=False):
        self.file.write_text(json.dumps(self.rows))
        output = io.StringIO()
        argv = ['settle-prs.py',str(self.file)] + (['--go'] if go else [])
        refresh = app.tickets.write_roadmap if real_roadmap else None
        with patch.object(app, 'ROOT', self.root), patch.object(app, 'run', self.run_command), \
                patch.object(app.tickets, 'cmd_close', self.close), \
                patch.object(app.tickets, 'write_roadmap', wraps=refresh) as self.roadmap, \
                patch.object(sys, 'argv', argv), contextlib.redirect_stdout(output):
            code = app.main()
        self.assertEqual(len(output.getvalue().splitlines()), len(self.rows))
        return code, output.getvalue()

    def test_unnumbered_open_only(self):
        self.items['pulls/1']['title'] = 'Plain title'
        self.items['pulls/2']['title'] = 'Also plain'
        self.items['issues/12']['state'] = 'closed'
        self.items['pulls/3']['title'] = 'T-1001: wrong ticket'
        code, text = self.invoke()
        self.assertEqual(code, 1)
        self.assertIn('ticket must be open', text)
        self.assertIn('ticket does not match', text)
        self.assertEqual(self.writes, [('comment', 1), ('remove next:claude', 1), ('ticket', 1)])

    def test_ambiguous_title_and_bad_mapping(self):
        self.items['pulls/1']['title'] = 'T-1001 and T-1002'
        self.items['pulls/2']['title'] = 'No number'
        self.items['issues/12']['title'] = 'T-1003: another task'
        self.items['pulls/3']['title'] = 'No number'
        self.items['issues/13']['pull_request'] = {}
        code, text = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(text.count('issue does not match'), 2)
        self.assertEqual(self.writes, [])

    def test_concurrent_reads_one_writer(self):
        first_reads = threading.Barrier(4, timeout=5)
        gh = self.gh

        def overlap(command, path, *args):
            if '/compare/' in path:
                first_reads.wait()
            return gh(command, path, *args)

        ticket_set = app.tickets.ticket_set

        def load_records(*args):
            first_reads.wait()
            return ticket_set(*args)

        self.gh = overlap
        with patch.object(app.tickets, 'ticket_set', side_effect=load_records) as load:
            code, text = self.invoke()
        self.assertEqual(code, 0, text)
        self.assertEqual(load.call_count, 1)
        self.roadmap.assert_called_once()
        self.assertEqual([n for kind, n in self.writes if kind == 'ticket'], [1, 2, 3])
        self.assertEqual([line[:2] for line in text.splitlines()], ['#1', '#2', '#3'])

    def test_head_moves_while_waiting_for_close(self):
        close, write = self.close, self.write
        labelled = threading.Event()

        def on_write(kind, n):
            write(kind, n)
            if (kind, n) == ('remove next:claude', 2):
                labelled.set()

        def moving(*args, **kwargs):
            close(*args, **kwargs)
            self.assertTrue(labelled.wait(5))
            self.items['pulls/2']['head']['sha'] = 'f'*40

        self.close, self.write = moving, on_write
        code, text = self.invoke()
        self.assertEqual(code, 1)
        self.assertIn('stopped before close ticket', text)
        self.assertNotIn(('ticket', 2), self.writes)
        self.assertIn(('ticket', 3), self.writes)

    def test_repeat_ticket(self):
        self.rows[1]['ticket'] = 'T-1001'
        self.items['pulls/2']['title'] = 'T-1001: second PR'
        self.items['issues/11']['labels'] = [{'name':'next:claude'}]
        code, text = self.invoke()
        self.assertEqual(code, 0, text)
        self.assertEqual(self.writes.count(('ticket', 1)), 1)
        self.assertIn(('comment', 2), self.writes)

    def test_preflight_failure(self):
        with patch.object(app.tickets, 'problems', return_value=['broken ticket']):
            code, text = self.invoke()
        self.assertEqual(code, 1)
        self.assertEqual(text.count('broken ticket'), 3)
        self.assertFalse(any(kind == 'ticket' for kind, _ in self.writes))
        self.roadmap.assert_not_called()

    def test_guard_read_is_fresh_and_used_once(self):
        ready = threading.Event()
        pages = threading.Barrier(2, timeout=5)

        class Store(app.ticket_issues.Store):
            version = 1

            def api(self, method, path, body=None):
                if path.startswith('/issues?'):
                    if self.version > 1:
                        pages.wait()
                    if path.endswith('page=1'):
                        return [dict(version=self.version)] * app.ticket_issues.PAGE
                    return []
                if threading.current_thread() is not threading.main_thread():
                    ready.set()
                return int(path.split('/')[-1]), self.version

        store = Store('repos/test/repo', str(self.root))
        records = app.tickets.load(self.root / 'docs/work')

        def checked(name):
            self.assertEqual(name, 'close ticket')
            self.assertTrue(ready.wait(5))

        def issue_reads(*args, **kwargs):
            self.assertEqual(store.get(12), (12, 1))
            self.assertEqual(store.get(11), (11, 1))
            store.version = 2
            self.assertEqual(store.get(11), (11, 2))
            store.version = 3
            self.assertEqual(store.get(11), (11, 3))
            store._lists.clear()  # The real store invalidates its lists on every write.

        def refresh(root, local, merged):
            self.assertIsNotNone(merged)
            self.assertEqual(store.issues('all')[0]['version'], 3)

        with patch.object(app, 'ROOT', self.root), \
                patch.object(app.tickets, 'config_ticket_store', return_value='github'), \
                patch.object(app.tickets, 'issue_store', return_value=store), \
                patch.object(app.tickets, 'ticket_set', return_value=records), \
                patch.object(app.tickets, 'cmd_close', side_effect=issue_reads) as command, \
                patch.object(app.tickets, 'write_roadmap', side_effect=refresh) as roadmap, \
                app.ticket_writer() as close:
            close('1001-case', 'checked', 11, checked)
            self.assertNotIn('api', vars(store))

            def moved(name):
                raise ValueError('moved')

            with self.assertRaisesRegex(ValueError, 'moved'):
                close('1002-case', 'checked', 12, moved)
            self.assertNotIn('api', vars(store))
            command.assert_called_once()
        self.assertNotIn('api', vars(store))
        roadmap.assert_called_once()

    def test_retry_roadmap_after_failure(self):
        self.rows = self.rows[:1]
        self.items['pulls/1']['title'] = 'Plain title'
        work = self.root / 'docs/work'
        roadmap = work / 'ROADMAP.md'
        roadmap.write_text('| T-1001 | still open |\n')
        close = self.close

        def archive(root, folder, **kwargs):
            close(root, folder, **kwargs)
            handoff = work / folder / 'handoff.md'
            handoff.write_text(handoff.read_text().replace('status: ready', 'status: done'))
            handoff.parent.rename(work / ('.' + folder))
            store._lists.clear()

        self.close = archive
        store = app.ticket_issues.Store('repos/test/repo', str(self.root))
        store._lists[app.ticket_issues.TICKET_LABEL, 'all'] = []
        with patch.object(app.tickets, 'config_ticket_store', return_value='github'), \
                patch.object(app.tickets, 'issue_store', return_value=store), \
                patch.object(app.tickets, 'ticket_set', side_effect=lambda root, td: app.tickets.load(td)), \
                patch.object(store, 'api', side_effect=app.ticket_issues.GhError('offline')), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as exit:
            self.invoke(real_roadmap=True)
        self.assertEqual(exit.exception.code, 1)
        self.roadmap.assert_not_called()
        writes = list(self.writes)
        code, text = self.invoke(real_roadmap=True)
        self.assertEqual(code, 0, text)
        self.assertIn('refresh roadmap', text)
        self.roadmap.assert_called_once()
        roadmap.unlink()
        self.assertEqual(self.invoke(real_roadmap=True)[0], 0)
        self.roadmap.assert_called_once()
        self.assertIn('Closed: 1 done', roadmap.read_text())
        self.assertEqual(self.invoke(real_roadmap=True)[0], 0)
        self.roadmap.assert_not_called()
        self.assertEqual(self.writes, writes)

    def test_stop_after_close_before_stack(self):
        self.rows = self.rows[:1]
        self.items['pulls/1'].update(title='Plain title', state='open', base={'ref':'topic'})
        gh = self.gh

        def stop_after_close(command, path, *args):
            if path.endswith('/pulls/1') and not args and ('ticket', 1) in self.writes:
                signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
            return gh(command, path, *args)

        with patch.object(self, 'gh', stop_after_close), self.assertRaisesRegex(SystemExit, 'interrupted'):
            self.invoke()
        self.roadmap.assert_called_once()
        self.assertNotIn(('stack', 1), self.writes)
        self.assertEqual(self.invoke()[0], 0)
        self.assertEqual(self.writes, [('comment', 1), ('remove next:claude', 1), ('ticket', 1), ('stack', 1)])

    def test_verdict_matches_messages_cli(self):
        self.rows = self.rows[:1]
        self.assertEqual(self.invoke()[0], 0)
        head = self.rows[0]['head']
        form = app.run(sys.executable, '-B', app.SDLC / 'messages.py', 'form', '--kind', 'verdict',
                       '--project', 'nonoun-work', '--tool', 'nonoun-author', '--commit', head,
                       '--answers', '11', '--verdict', 'pass', '--wanted', 'nothing', '--wanted-from', 'nobody')
        self.assertEqual(self.threads[1][-1]['body'],
                         form.rstrip() + f'\n\nT-1001: Checked the full file.\n\nCommit {head} is in main.')

    def test_batch_restart(self):
        self.items['pulls/2'].update(title='No number', state='open', base={'ref':'topic'})
        close = self.close

        def interrupt(*args, **kwargs):
            if ('ticket', 1) in self.writes:
                signal.getsignal(signal.SIGTERM)(signal.SIGTERM, None)
            close(*args, **kwargs)

        previous = signal.getsignal(signal.SIGTERM)
        with patch.object(self, 'close', interrupt), self.assertRaisesRegex(SystemExit, 'interrupted'):
            self.invoke()
        self.assertIs(signal.getsignal(signal.SIGTERM), previous)
        self.assertIn(('ticket', 2), self.writes)
        self.roadmap.assert_called_once()
        self.assertNotIn(('ticket', 3), self.writes)
        self.assertNotIn(('stack', 2), self.writes)
        code, text = self.invoke()
        self.assertEqual(code, 0, text)
        self.assertIn(('stack', 2), self.writes)
        for n in [1, 2, 3]:
            self.assertEqual(self.writes.count(('comment', n)), 1)
            self.assertEqual(self.writes.count(('ticket', n)), 1)

        self.rows[1]['sentence'] = 'A different reason.'
        code, text = self.invoke()
        self.assertEqual(code, 1)
        self.assertIn('previous verdict differs', text)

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
