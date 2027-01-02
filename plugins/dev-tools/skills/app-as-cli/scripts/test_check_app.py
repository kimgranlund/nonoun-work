#!/usr/bin/env python3
"""Checks check_app.py on its two example apps and on small changes to them.

Run: python3 -B test_check_app.py [checker]
Any further argument is ignored: check.sh names the example files so that `--changed` runs this when one changes.
"""
import copy
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.abspath(sys.argv[1]) if sys.argv[1:] else os.path.join(HERE, 'check_app.py')
SOUND = os.path.join(HERE, '..', 'examples', 'sound', 'app.json')
FAULTY = os.path.join(HERE, '..', 'examples', 'faulty', 'app.json')
spec = importlib.util.spec_from_file_location('check_app', SCRIPT)
check_app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_app)

LIMITS = '''not checked:
  Whether the commands and surfaces in the input are the ones the app has.
  Undo after other lines, redo, and any state but the one the setup makes.
  What the digest leaves out, and whether each run starts a fresh session.
  Writes under another spelling (an alias, a built name), and files that writes.files does not match.
  Whether any reason, protection or effect in the input is true, beyond the reads that were run.
  Every other part of app-as-cli: permissions, replay, dry runs, addressing.
'''


def main(*argv):
    out, err = io.StringIO(), io.StringIO()
    return check_app.main(list(argv), out, err), out.getvalue(), err.getvalue()


def load(path=SOUND):
    with open(path, encoding='utf-8') as fh:
        return dict(json.load(fh), path=os.path.abspath(path))


def answers(*lines, after=''):
    """A runner that prints these lines whatever it is given."""
    return [sys.executable, '-S', '-c', f'import sys; print({chr(10).join(lines)!r}); {after}']


def good(digest):
    return json.dumps({'ok': True, 'digest': digest})


class Examples(unittest.TestCase):
    maxDiff = None

    def test_the_sound_app_passes(self):
        self.assertEqual(main(SOUND), (0, '''reach: pass (5 commands on 2 surfaces)
undo: pass (3 commands run and undone, 1 reads run, 1 not covered by undo)
writes: pass (1 write calls in 2 files)
words: 0 to read, this list does not fail (3 argument names)
result: pass
''' + LIMITS + '''  The reason why chat leaves out list.export: a chat has no folder to write to
  list.export was not run. Its protection: refuse
''', ''))

    def test_the_faulty_app_fails_by_name(self):
        self.assertEqual(main(FAULTY), (1, '''reach: FAIL (3 commands on 2 surfaces)
  chat: card.remove is missing and no reason is written
undo: FAIL (3 commands run and undone, 0 reads run, 0 not covered by undo)
  card.remove: undo does not bring the digest back
writes: FAIL (1 write calls in 2 files)
  board.py:18: write_text outside the places it is allowed
words: 1 to read, this list does not fail (2 argument names)
  position: another meaning: "the place, counted from 0" in card.add; "the place, counted from 1" in card.move
result: FAIL
''' + LIMITS, ''))

    def test_the_command_line(self):
        for argv, code in (([SOUND], 0), ([FAULTY], 1), (['--prove', SOUND], 0)):
            done = subprocess.run([sys.executable, '-B', SCRIPT, *argv], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual((done.returncode, done.stderr), (code, b''))
        done = subprocess.run([sys.executable, '-B', SCRIPT, 'app.json'], cwd=os.path.dirname(SOUND),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)  # from the app's own folder
        self.assertEqual((done.returncode, done.stderr), (0, b''))

    def test_usage(self):
        for argv in ([], ['--prove'], [SOUND, FAULTY], ['--proof', SOUND], ['--help']):
            code, out, err = main(*argv)
            self.assertEqual((code, out), (2, ''), argv)
            self.assertIn('Usage: check_app.py <app.json>', err)

    def test_stale_target_command_from_the_skill_folder(self):
        with open(os.path.join(HERE, '..', 'references', 'language.md'), encoding='utf-8') as fh:
            command = re.search(r'`python3 -B ([^`]*stale_target_proof.py)`', fh.read())
        self.assertIsNotNone(command)
        subprocess.run([sys.executable, '-B', command[1]], cwd=os.path.dirname(HERE), check=True,
                       stdout=subprocess.PIPE, timeout=15)

    def test_door_cases_on_the_sample_runner(self):
        with open(os.path.join(HERE, '..', 'references', 'the-doors.md'), encoding='utf-8') as fh:
            section = fh.read().split('## One case file through every door', 1)[1]
        block = re.search(r'```json(.*?)```', section, re.S)
        self.assertIsNotNone(block)
        cases = json.loads(block[1])
        self.assertEqual([case['ok'] for case in cases], [True, True, False])
        self.assertEqual([case['count'] for case in cases], [1, 0, 0])
        # Undo after the refusal must still undo the removal.
        lines = [case['line'] for case in cases] + ['undo']
        done = subprocess.run(load()['runner']['command'], cwd=os.path.dirname(SOUND), text=True,
                              input='\n'.join(lines) + '\n', capture_output=True, check=True, timeout=10)
        start, added, removed, refused, undone = map(json.loads, done.stdout.splitlines())
        self.assertTrue(start['ok'] and added['ok'])
        self.assertNotEqual(start['digest'], added['digest'])
        self.assertEqual(removed, start)
        self.assertEqual(refused, {'ok': False, 'error': cases[-1]['error']})
        self.assertEqual(undone, added)

    def test_the_input_in_the_reference_is_accepted(self):
        with open(os.path.join(HERE, '..', 'references', 'checker.md'), encoding='utf-8') as fh:
            block = re.search(r'```json\n(.*?)```', fh.read(), re.S).group(1)
        with tempfile.TemporaryDirectory(prefix='check-app-') as folder:
            path = os.path.join(folder, 'app.json')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(block)
            app = check_app.read_input(path)
        self.assertEqual(check_app.check_reach(app)[0], [])
        self.assertEqual(check_app.check_words(app)[0], [])


class Help(unittest.TestCase):
    names = 'item.add item.rename item.remove item.list list.export'

    def invoke(self, code, *args):
        done = subprocess.run([sys.executable, '-B', SCRIPT, *args], input='provided\n',
                              capture_output=True, encoding='utf-8', timeout=10)
        self.assertEqual(done.returncode, code, (done.stdout, done.stderr))
        if code != 2:
            self.assertEqual(done.stderr, '')
            self.assertIn('result: ' + ('FAIL' if code else 'pass'), done.stdout)
        return done.stdout

    def finding(self, expected, program):
        out = self.invoke(1, SOUND, '--cli', sys.executable, '-S', '-c', program)
        self.assertIn('help: FAIL', out)
        self.assertIn('  --help ' + expected, out)

    def test_only_on_request(self):
        self.assertIn('help: not run', self.invoke(0, SOUND))
        self.assertIn('help: not run', self.invoke(0, '--prove', SOUND))
        self.invoke(2, SOUND, '--cli')
        self.invoke(2, '--prove', SOUND, '--cli', sys.executable)

    def test_one_call_in_an_empty_folder_with_literal_arguments(self):
        with tempfile.TemporaryDirectory() as top:
            record = os.path.join(top, 'calls')
            program = """import json, os, sys
with open(sys.argv[1], 'a') as f:
    print(json.dumps((os.getcwd(), os.listdir(), sys.argv[2:])), file=f)
print(%r)
""" % self.names
            args = ['two words', 'one;two', '--prove']
            out = self.invoke(0, SOUND, '--cli', sys.executable, '-S', '-c', program, record, *args)
            self.assertIn('help: pass', out)
            with open(record) as calls:
                folder, files, received = json.load(calls)
            self.assertEqual(files, [])
            self.assertEqual(received, args + ['--help'])
            self.assertFalse(os.path.exists(folder))

    def test_status(self):
        self.finding('exited with status 4', f'print({self.names!r}); raise SystemExit(4)')
        self.assertIn('--help could not run', self.invoke(1, SOUND, '--cli', 'no-such-program-here'))

    def test_outputs(self):
        self.finding('was empty', 'print("  ")')
        self.finding('wrote only to standard error', f'import sys; print({self.names!r}, file=sys.stderr)')
        self.finding('exceeded 1 MiB', f'print({self.names!r}, " " * 1048576)')

    def test_colored_help(self):
        colored = ' '.join(f'\x1b[36m{name}\x1b[0m' for name in self.names.split())
        out = self.invoke(0, SOUND, '--cli', sys.executable, '-S', '-c', f'print({colored!r})')
        self.assertIn('help: pass', out)
        self.finding('was empty', r'print("\x1b[1;36m  \x1b[0m")')

    def test_every_name_on_stdout(self):
        for other in ('', 'list.exports', 'listXexport', 'list.export.csv', 'my-list.export'):
            with self.subTest(other=other):
                text = self.names.replace('list.export', other)
                self.finding('does not name list.export', f'import sys; print({text!r}); print("list.export", file=sys.stderr)')

    def test_input_timeout_and_writes(self):
        self.finding('exited with status 1', f'print({self.names!r}); input()')
        self.finding('took more than 3 seconds', f'import time; print({self.names!r}); time.sleep(15)')
        self.finding('left files or folders behind', f'open(".cache", "w").close(); print({self.names!r})')


class Input(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='check-app-')
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, 'app.json')

    def given(self, text):
        with open(self.path, 'w', encoding='utf-8') as fh:
            fh.write(text)
        return main(self.path)

    def refused(self, change, message):
        app = load()
        change(app)
        self.assertEqual(self.given(json.dumps(app)), (2, '', f'refused: {message}\n'))

    def accepted(self, change):
        app = load()
        change(app)
        with open(self.path, 'w', encoding='utf-8') as fh:
            json.dump(app, fh)
        check_app.read_input(self.path)

    def test_a_file_that_is_no_input(self):
        code, out, err = main(self.path)
        self.assertEqual((code, out), (2, ''))
        self.assertIn('app.json: cannot be read as JSON: ', err)
        self.assertIn('app.json: cannot be read as JSON: ', self.given('{')[2])
        self.assertEqual(self.given('[]'),
                         (2, '', f'refused: {self.path}: needs an object with commands, surfaces, runner and writes\n'))

    def test_top_fields(self):
        objects = 'needs a list of objects that is not empty; '
        self.refused(lambda a: a.pop('commands'), f'commands: {objects}it is missing')
        self.refused(lambda a: a.update(commands=[]), f'commands: {objects}found []')
        self.refused(lambda a: a.update(commands={}), f'commands: {objects}found {{}}')
        self.refused(lambda a: a.update(commands=['x']), f'commands: {objects}found ["x"]')
        self.refused(lambda a: a.pop('surfaces'), f'surfaces: {objects}it is missing')
        self.refused(lambda a: a.update(surfaces=[]), f'surfaces: {objects}found []')
        self.refused(lambda a: a.pop('runner'), 'runner: needs an object; it is missing')
        self.refused(lambda a: a.update(runner='x'), 'runner: needs an object; found "x"')
        self.refused(lambda a: a.pop('writes'), 'writes: needs an object; it is missing')

    def test_commands(self):
        def change(**fields):
            return lambda a: a['commands'][1].update(fields)

        def drop(field):
            return lambda a: a['commands'][1].pop(field)

        at, text = 'commands[1].', 'needs one line of text; '
        self.refused(drop('name'), f'{at}name: {text}it is missing')
        self.refused(change(name=3), f'{at}name: {text}found 3')
        self.refused(change(name=['x' * 90]), f'{at}name: {text}found ["' + 'x' * 78)
        self.refused(change(name=' '), f'{at}name: {text}found " "')
        self.refused(change(name='item.add'), f'{at}name: item.add is there twice')
        self.refused(drop('example'), f'{at}example: {text}it is missing')
        self.refused(change(example='a\nb'), f'{at}example: {text}found "a\\nb"')
        self.refused(change(example='a\n'), f'{at}example: {text}found "a\\n"')
        effects = 'effect: needs one of read, view, edit, file, external; '
        self.refused(drop('effect'), f'{at}{effects}it is missing')
        self.refused(change(effect='write'), f'{at}{effects}found "write"')
        self.refused(drop('undo'), f'{at}undo: needs true or false; it is missing')
        self.refused(change(undo='yes'), f'{at}undo: needs true or false; found "yes"')
        self.refused(change(protection='hope'), f'{at}protection: needs one of ask, refuse, copy; found "hope"')
        texts = 'needs a list of texts that is not empty; '
        self.refused(change(setup='item.add'), f'{at}setup: {texts}found "item.add"')
        self.refused(change(setup=[]), f'{at}setup: {texts}found []')
        self.refused(change(setup=['a', 1]), f'{at}setup: {texts}found ["a", 1]')
        for effect in ('read', 'view', 'edit', 'file', 'external'):
            self.accepted(change(effect=effect))
        for protection in ('ask', 'refuse', 'copy', None):
            self.accepted(change(protection=protection, setup=None))

    def test_arguments(self):
        def change(value):
            return lambda a: a['commands'][0].update(input=value)

        at = 'commands[0].input'
        self.refused(lambda a: a['commands'][0].pop('input'), f'{at}: needs an object; it is missing')
        self.refused(change({}), f'{at}.properties: needs an object; it is missing')
        self.refused(change({'properties': {'id': 'string'}}), f'{at}.properties.id: needs an object; found "string"')
        types = f'{at}.properties.id.type: needs a type or a list of types; '
        self.refused(change({'properties': {'id': {}}}), f'{types}it is missing')
        self.refused(change({'properties': {'id': {'type': []}}}), f'{types}found []')
        self.accepted(change({'properties': {'id': {'type': ['string', 'null']}}}))
        self.refused(change({'properties': {'id': {'type': 'string', 'description': 1}}}),
                     f'{at}.properties.id.description: needs text; found 1')

    def test_surfaces(self):
        def change(**fields):
            return lambda a: a['surfaces'][1].update(fields)

        at = 'surfaces[1].'
        self.refused(change(name=''), f'{at}name: needs one line of text; found ""')
        self.refused(change(commands=[]), f'{at}commands: needs a list of texts that is not empty; found []')
        self.refused(change(left_out=['list.export']), f'{at}left_out: needs an object; found ["list.export"]')
        self.refused(change(left_out={'list.export': True}),
                     f'{at}left_out.list.export: needs a reason as text; found true')

    def test_the_runner(self):
        def change(**fields):
            return lambda a: a['runner'].update(fields)

        self.refused(change(command='run'), 'runner.command: needs a list of texts that is not empty; found "run"')
        self.refused(change(undo=None), 'runner.undo: needs one line of text; it is missing')
        seconds = 'runner.timeout: needs seconds from 1 to 3600; '
        self.refused(change(timeout='9'), f'{seconds}found "9"')
        self.refused(change(timeout=True), f'{seconds}found true')
        self.refused(change(timeout=0), f'{seconds}found 0')
        self.refused(change(timeout=3601), f'{seconds}found 3601')
        for timeout in (1, 2.5, 3600, None):
            self.accepted(change(timeout=timeout))

    def test_the_writes(self):
        def change(**fields):
            return lambda a: a['writes'].update(fields)

        self.refused(change(calls=[]), 'writes.calls: needs a list of texts that is not empty; found []')
        self.refused(change(files=[]), 'writes.files: needs a list of texts that is not empty; found []')
        self.refused(change(allowed=None), 'writes.allowed: needs a list of objects; it is missing')
        self.refused(change(allowed=['store.py']), 'writes.allowed: needs a list of objects; found ["store.py"]')
        self.refused(change(allowed=[{'reason': 'x'}]), 'writes.allowed[0].path: needs one line of text; it is missing')
        self.refused(change(allowed=[{'path': 'store.py', 'reason': ' '}]),
                     'writes.allowed[0].reason: needs one line of text; found " "')
        self.accepted(change(allowed=[]))


class Reach(unittest.TestCase):
    def finds(self, chat, *expected):
        app = load()
        app['surfaces'][1].update(chat)
        self.assertEqual(check_app.check_reach(app)[0], list(expected))

    def test_reach(self):
        most = ['item.add', 'item.rename', 'item.remove', 'item.list']
        self.finds({'left_out': None}, 'chat: list.export is missing and no reason is written')
        self.finds({'left_out': {'list.export': ' '}}, 'chat: list.export is missing and no reason is written')
        self.finds({'commands': most + ['list.export']}, 'chat: a reason is written for list.export, which is there')
        self.finds({'left_out': {'list.export': 'x', 'list.exprot': 'x'}},
                   'chat: a reason is written for list.exprot, which is no command')
        self.finds({'commands': most + ['item.zap']}, 'chat: item.zap is there and not in commands')


class Undo(unittest.TestCase):
    def finds(self, *expected, at=1, runner=None, **fields):
        """One command of the sound app, changed, gives exactly these findings."""
        app = load()
        app['commands'] = [dict(app['commands'][at], **fields)]
        app['runner'].update(runner or {})
        self.assertEqual(check_app.check_undo(app)[0], list(expected))

    def test_the_example(self):
        self.finds()
        self.finds('item.rename: `item.rename id=z text=x` was refused: no item z', example='item.rename id=z text=x')
        self.finds('item.rename: `item.rename id=a text=Bread` was refused: no item a', setup=None)
        self.finds('item.rename: its example changes nothing', example='item.rename id=a text=Milk')
        self.finds('item.rename: `redo` was refused: no command redo', runner={'undo': 'redo'})
        self.finds('item.rename: undo does not bring the digest back', runner={'undo': 'item.list'})

    def test_a_command_that_undo_does_not_cover(self):
        none = 'no command has undo: true, so no undo was run'
        missing = 'item.rename: undo does not cover it and no protection is named: ask, refuse or copy'
        self.finds(missing, none, undo=False)
        for effect in ('edit', 'file', 'external'):
            self.finds(missing, none, undo=False, effect=effect)
        for protection in ('ask', 'refuse', 'copy'):  # and it is not run: this example would be refused
            self.finds(none, undo=False, protection=protection, example='no.such')

    def test_a_read(self):
        none = 'no command has undo: true, so no undo was run'
        self.finds(none, at=3)
        self.finds(none, at=3, effect='view')
        for effect in ('read', 'view'):
            self.finds(f'item.rename: its effect is {effect}, and its example changes the document', none,
                       undo=False, effect=effect)
        self.finds('item.list: `no.such` was refused: no command no.such', none, at=3, example='no.such')

    def answered(self, expected, *lines, after='', **runner):
        """item.add, which sends two lines, with a runner that prints these answers; the finding holds `expected`."""
        app = load()
        app['commands'] = app['commands'][:1]
        app['runner'].update(dict(command=answers(*lines, after=after)), **runner)
        found = check_app.check_undo(app)[0]
        self.assertEqual(len(found), 1 if expected else 0, found)
        self.assertIn(expected, ''.join(found))

    def test_the_answers_of_the_runner(self):
        a, b = good('a'), good('b')
        self.answered('', a, b, a)
        self.answered('`undo`: the digest is empty', a, b, good(''))
        self.answered('`(start)`: the digest is empty', good(' '), b, a)
        self.answered('the digest is empty', a, '{"ok": true}', a)
        self.answered('the digest is empty', a, '{"ok": true, "digest": 7}', a)
        self.answered('was refused: no', a, '{"ok": false, "error": "no", "digest": "b"}', a)
        self.answered("the runner answered 'hello', which is no result", 'hello', a, b, a)
        self.answered("answered '" + 'x' * 80 + "', which is no result", 'x' * 90, b, a)
        self.answered('which is no result', '', after=r'sys.stdout.flush(); sys.stdout.buffer.write(b"\xff\n")')
        self.answered('which is no result', a, '[]', a)
        self.answered('which is no result', a, '{"ok": "false", "digest": "b"}', a)
        self.answered('which is no result', a, '{"digest": "b"}', a)
        self.answered('the runner gave 2 answers, and 3 were due (exit 0, last error line: none)', a, b)
        self.answered('the runner gave 4 answers, and 3 were due', a, b, a, a)
        self.answered('the runner took every line and then failed (exit 3', a, b, a, after='sys.exit(3)')
        self.answered("(exit 1, last error line: boom)", '', after='sys.exit("first\\nboom")')

    def test_a_runner_that_does_not_run(self):
        self.answered('the runner did not start: ', command=['no-such-program-here'])
        self.answered('the runner took more than 1 seconds', timeout=1, after='import time; sys.stdout.close(); time.sleep(9)')


class Writes(unittest.TestCase):
    def finds(self, files, writes, *expected, folder='app'):
        with tempfile.TemporaryDirectory(prefix='check-app-') as top:
            for name, text in files.items():
                path = os.path.join(top, folder, name)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'wb') as fh:
                    fh.write(text)
            app = {'path': os.path.join(top, folder, 'app.json'),
                   'writes': dict({'calls': ['db.save'], 'files': ['**/*.js'], 'allowed': []}, **writes)}
            self.assertEqual(check_app.check_writes(app)[0], list(expected))

    STORE = {'path': 'src/store.js', 'reason': 'x'}
    NOWHERE = 'this write call is found nowhere in writes.files; is it a typing error?'

    def test_places(self):
        out = 'db.save outside the places it is allowed'
        files = {'src/store.js': b'db.save(1)\n', 'src/deep/b.js': b'\n\ndb.save(1)\n', 'a.js': b'\xff db.save(1)'}
        self.finds(files, {'allowed': [self.STORE]}, f'a.js:1: {out}', f'src/deep/b.js:3: {out}')
        self.finds(files, {'allowed': [{'path': '**/*.js', 'reason': 'x'}]})
        self.finds(files, {'files': ['src/*.js'], 'allowed': [self.STORE]})
        self.finds(files, {'files': ['**'], 'allowed': [{'path': '**/*.js', 'reason': 'x'}]})  # folders match too
        self.finds({'store.js': b'db.save(1)'}, {'allowed': [{'path': '*.js', 'reason': 'x'}]}, folder='app[1]')

    def test_names_and_patterns(self):
        files = {'src/store.js': b'mydb.save(1); db.saved; $db.save; db.save$; dbXsave(1)\n'}
        self.finds(files, {'allowed': [self.STORE]}, f'db.save: {self.NOWHERE}')
        self.finds({'src/store.js': b'x.write(1)'}, {'calls': ['.write('], 'allowed': [self.STORE]})
        self.finds({'src/store.js': b'db.save(1)'}, {'files': ['**/*.js', '*.ts'], 'allowed': [self.STORE]},
                   '*.ts: this pattern of writes.files matches no file')
        # The input holds every name, so it is not searched.
        self.finds({'src/store.js': b'', 'app.json': b'db.save'}, {'files': ['**/*.js*']}, f'db.save: {self.NOWHERE}')


class Words(unittest.TestCase):
    def lists(self, first, second, *expected):
        app = {'commands': [{'name': 'a', 'input': {'properties': {'at': first}}},
                            {'name': 'b', 'input': {'properties': {'at': second}}}]}
        self.assertEqual(check_app.check_words(app)[0], list(expected))

    def test_words(self):
        from_0, from_1 = {'type': 'integer', 'description': 'from 0'}, {'type': 'integer', 'description': 'from 1'}
        self.lists(from_0, from_0)
        self.lists(from_0, from_1, 'at: another meaning: "from 0" in a; "from 1" in b')
        self.lists(from_0, {'type': 'string', 'description': 'from  0 '}, 'at: another type: "integer" in a; "string" in b')
        self.lists(from_0, {'type': 'integer'})  # no stated meaning is no other meaning
        self.lists({'type': ['null', 'string']}, {'type': ['string', 'null']})
        self.lists({'type': ['string']}, {'type': 'string'})

    def test_words_never_fail(self):
        app = load()
        app['commands'][1]['input']['properties']['id']['type'] = 'integer'
        out = io.StringIO()
        self.assertEqual(check_app.report(app, out), 0)
        self.assertIn('words: 1 to read, this list does not fail (3 argument names)\n  id: another type: ', out.getvalue())


class Limits(unittest.TestCase):
    def test_the_end_of_the_report(self):
        app = load()
        app['commands'][4].pop('protection')
        del app['commands'][0]['input']['properties']['id']['description']
        app['commands'][0]['input']['properties']['text']['description'] = ' '
        app['commands'][3]['effect'] = 'view'
        out = io.StringIO()
        self.assertEqual(check_app.report(app, out), 1)
        self.assertTrue(out.getvalue().endswith(LIMITS + '''  The reason why chat leaves out list.export: a chat has no folder to write to
  The meaning of id, text in item.add: none is stated.
  list.export was not run. Its protection: none
'''), out.getvalue())


class Prove(unittest.TestCase):
    maxDiff = None
    REACH = '''reach: a command that no surface has: red: shell: planted.fault is missing and no reason is written
reach: a reason for a command that does not exist: red: shell: a reason is written for planted.fault, which is no command
'''
    UNDO = '''undo: a command with neither undo nor protection: red: planted.fault: undo does not cover it and no protection is named: ask, refuse or copy
undo: an example that is no command: red: item.add: `planted.fault` was refused: no command planted.fault
undo: an undo line that does not undo: red: item.add: undo does not bring the digest back
undo: an edit that is declared a read: red: item.add: its effect is read, and its example changes the document
'''
    REST = '''writes: no place where a write is allowed: red: store.py:13: write_text outside the places it is allowed
writes: a write call with a typing error: red: planted.fault: this write call is found nowhere in writes.files; is it a typing error?
words: one argument name with two types: red: planted: another type: "string" in planted.fault; "integer" in planted.fault
'''
    END = 'not checked:\n  The app itself: run this again without --prove.\n'

    def test_each_plant_turns_its_check_red(self):
        self.assertEqual(main('--prove', SOUND), (0, self.REACH + self.UNDO + self.REST + 'result: pass\n' + self.END, ''))

    def test_a_check_that_stays_green_fails(self):
        for name, plants in (('reach', 2), ('undo', 4), ('writes', 2), ('words', 1)):
            for finding in ([], ['red already']):
                kept = check_app.CHECKS[name]
                check_app.CHECKS[name] = lambda app: (finding, '')
                try:
                    code, out, _ = main('--prove', SOUND)
                finally:
                    check_app.CHECKS[name] = kept
                self.assertEqual(code, 1, name)
                self.assertEqual(out.count(': STAYS GREEN: no new finding names this fault\n'), plants, name)
                self.assertTrue(out.endswith('result: FAIL\n' + self.END))

    def test_a_finding_that_was_there_before_does_not_count(self):
        code, out = self.prove(lambda a: a['writes'].update(allowed=[]))
        self.assertEqual(code, 1)
        self.assertEqual(out.count('STAYS GREEN'), 1)
        self.assertIn('writes: no place where a write is allowed: STAYS GREEN', out)

    def test_a_plant_is_red_for_its_own_fault_only(self):
        """Without the finding of one rule, its plant stays green and no other one does."""
        for check, rule, fault in (
                ('reach', 'planted.fault is missing and no reason', 'a command that no surface has'),
                ('reach', 'which is no command', 'a reason for a command that does not exist'),
                ('undo', 'no protection is named', 'a command with neither undo nor protection'),
                ('undo', 'was refused', 'an example that is no command'),
                ('undo', 'does not bring the digest back', 'an undo line that does not undo'),
                ('undo', 'changes the document', 'an edit that is declared a read'),
                ('writes', 'outside the places', 'no place where a write is allowed'),
                ('writes', 'found nowhere', 'a write call with a typing error'),
                ('words', 'another type', 'one argument name with two types')):
            kept, count = check_app.CHECKS[check], iter(range(99))
            # Another finding, a new one each time, stands in for the one that the rule would give.
            check_app.CHECKS[check] = lambda app: (
                [f'other finding {next(count)}' if rule in finding else finding for finding in kept(app)[0]], '')
            try:
                # The first surface has a reason of its own, and no read is there.
                code, out = self.prove(lambda a: (a['surfaces'].reverse(), a['commands'].pop(3)))
            finally:
                check_app.CHECKS[check] = kept
            self.assertEqual(code, 1, fault)
            green = [line for line in out.splitlines() if 'STAYS GREEN' in line]
            self.assertEqual(green, [f'{check}: {fault}: STAYS GREEN: no new finding names this fault'])

    def test_a_planted_reason_keeps_the_others(self):
        app = load()
        app['surfaces'].reverse()
        found = [check_app.check_reach(planted)[0] for check, fault, own, base, copies in check_app.plants(app)
                 if fault == 'a reason for a command that does not exist' for planted in copies]
        self.assertEqual(found, [['chat: a reason is written for planted.fault, which is no command']])

    def prove(self, change):
        app, out = load(), io.StringIO()
        change(app)
        before = copy.deepcopy(app)
        code = check_app.prove(app, out)
        self.assertEqual(app, before)  # the plants go into a copy
        return code, out.getvalue()

    def test_a_runner_that_does_not_read_its_lines_stays_green(self):
        runner = {'command': answers(good('a'), good('b'), good('a'))}
        app = load()
        app['commands'] = app['commands'][:1]
        app['runner'].update(runner)
        self.assertEqual(check_app.check_undo(app)[0], [])  # the check alone is fooled
        code, out = self.prove(lambda a: a['runner'].update(runner))
        self.assertEqual(code, 1)
        self.assertIn('undo: an example that is no command: STAYS GREEN', out)
        self.assertIn('undo: an undo line that does not undo: STAYS GREEN', out)

    def test_only_one_command_is_run(self):
        ran, kept = [], check_app.session
        check_app.session = lambda app, lines: ran.extend(lines) or kept(app, lines)
        try:
            self.prove(lambda a: None)
        finally:
            check_app.session = kept
        self.assertIn('item.add id=a text=Milk', ran)
        self.assertNotIn('item.rename id=a text=Bread', ran)

    def test_an_app_without_a_read(self):
        code, out = self.prove(lambda a: a['commands'].pop(3))
        self.assertEqual(code, 0)
        self.assertIn('undo: an undo line that does not undo: red: item.add: undo does not bring the digest back', out)

    def test_an_app_with_one_edit_and_a_read(self):
        code, out = self.prove(lambda a: a.update(commands=[a['commands'][0], a['commands'][3]]))
        self.assertEqual(code, 0)
        self.assertIn('undo: an undo line that does not undo: red: item.add: undo does not bring the digest back', out)

    def test_an_app_without_undo(self):
        code, out = self.prove(lambda a: a.update(commands=a['commands'][3:]))
        self.assertEqual(code, 1)
        self.assertIn('undo: STAYS GREEN: no command has undo: true, so no fault can be planted in one\n', out)
        self.assertNotIn('an example that is no command', out)


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])
