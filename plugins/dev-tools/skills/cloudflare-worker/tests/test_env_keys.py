"""python3 -B -m unittest discover -s tests   The keys below are made up."""
import os
import pty
import signal
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts/env_keys.py'
OLD, NEW = 'cfat_OLDvalue-1111+2222', 'cfat_NEWvalue+3333/4444=='


class EnvKeys(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.dir = Path(home.name)
        self.git('init', '-q')
        (self.dir / '.gitignore').write_text('.env*\n')

    def git(self, *args):
        subprocess.run(['git', '-C', str(self.dir), *args], check=True, capture_output=True)

    def file(self, text, name='.env'):
        path = self.dir / name
        path.write_bytes(text.encode() if isinstance(text, str) else text)
        path.chmod(0o600)
        return path

    def clean(self, out):
        for piece in ('OLDvalue', 'NEWvalue', '1111', '3333', 'QUJD', 'Traceback'):
            self.assertNotIn(piece, out)
        return out

    def run_tool(self, *args):
        done = subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10)
        return done.returncode, self.clean(done.stdout + done.stderr)

    def type_in(self, typed, path, name, env=None):
        """Run `set` in a terminal of its own. It types only when asked."""
        pid, terminal = pty.fork()
        if not pid:
            signal.signal(signal.SIGINT, signal.SIG_DFL)  # a job started in the background ignores Ctrl+C
            signal.alarm(20)
            os.execve(sys.executable, [sys.executable, '-B', str(SCRIPT), 'set', str(path), name], {**os.environ, **(env or {})})
        out, asked = b'', False
        try:
            while piece := os.read(terminal, 1024):
                out += piece
                if b'one line): ' in out and not asked:
                    asked = True
                    os.write(terminal, typed if isinstance(typed, bytes) else typed.encode() + b'\n')
        except OSError:
            pass
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
        os.close(terminal)
        return code, self.clean(out.decode('utf-8', 'replace')), asked

    def refuses(self, path, name='KEY', why='', env=None, asked=False, typed=NEW):
        before = path.read_bytes()
        code, out, was_asked = self.type_in(typed, path, name, env)
        self.assertEqual((code, was_asked), (2, asked), out)
        self.assertIn(why, out)
        self.assertEqual(path.read_bytes(), before)

    def test_list_names_and_same_values(self):
        one = self.file(f'# keys\nA_TOKEN={OLD}\n')
        two = self.file(f'export B_TOKEN="{OLD}"  # copied\nC_TOKEN=\'{NEW}\'\n', '.env.two')
        code, out = self.run_tool('list', one, two)
        self.assertEqual((code, out), (0, f'file 1: {one}\n  A_TOKEN: set, the same value as B_TOKEN in file 2\nfile 2: {two}\n'
                                          '  B_TOKEN: set, the same value as A_TOKEN in file 1\n  C_TOKEN: set\n'))

    def test_a_piece_of_a_key_is_never_a_name(self):
        for text, line in (('K="-----BEGIN\nQUJDREVGRw==\n-----END"\nQUJDX=1\n', 'line 1 may go on'), ('QUJDREVGRw==\n', 'line 1: no plain'),
                           ('QUJDREVGRw=\n', 'line 1: nothing is set'), ('QUJDREVGRw=\'\'\n', 'line 1: nothing is set'), ('QUJD REVG\n', 'line 1: no plain')):
            with self.subTest(text):
                code, out = self.run_tool('list', self.file(text))
                self.assertEqual(code, 1)
                self.assertIn(line, out)

    def test_nothing_is_read_after_a_line_that_goes_on(self):
        for text in ('K=abc\\', "K=$'-----BEGIN", 'K=ab"c', 'K=`x', 'K="`x"', 'K=$(x', 'K=${x', 'K="a"\\', 'loose "words', "K=don't"):
            with self.subTest(text):
                code, out = self.run_tool('list', self.file(text + '\nQUJDpart=more\n'))
                self.assertEqual(code, 1)
                self.assertIn('line 1 may go on', out)
                self.refuses(self.file('KEY=1\n' + text + '\nQUJDpart=more\n'), why='line 2 is no plain')

    def test_signs_in_single_quotes_end_nothing(self):
        path = self.file("P='ab(c`{\\'\nKEY=1\n")
        self.assertEqual(self.run_tool('list', path)[0], 0)
        self.assertEqual(self.type_in(NEW, path, 'KEY')[0], 0)

    def test_a_value_quoted_in_part_is_not_plain(self):
        self.refuses(self.file('KEY=a"b"c\n'), why='line 1 is no plain')

    def test_long_lines_are_read_at_once(self):
        self.assertEqual(self.run_tool('list', self.file('K=a' + ' ' * 200_000 + 'b"\n'))[0], 1)

    def test_list_says_what_a_shell_would_run(self):
        for text in (f'K= {OLD}', f'K ={OLD}', f'K=one {OLD}', f'K=a;{OLD}', f'K=$({OLD})', f'K="$({OLD})"', f'K="`{OLD}`"'):
            with self.subTest(text):
                code, out = self.run_tool('list', self.file(text))
                self.assertEqual(code, 1)
                self.assertIn('line 1: a shell that sources this', out)
        self.assertEqual(self.run_tool('list', self.file("K='$(x) y'\nL=\"a b\"  # c\nM=ab # c d\n"))[0], 0)

    def test_list_names_doubles_and_open_files(self):
        path = self.file('B=1x\nB=2x\n')
        path.chmod(0o644)
        out = self.run_tool('list', path)[1]
        self.assertIn('line 2: B is there twice, first in line 1', out)
        self.assertIn('other users', out)

    def test_unreadable_files_show_nothing(self):
        out = self.run_tool('list', self.file(b'A=OLDvalue\xff\xfe\n'))[1]
        self.assertNotIn('position', out)
        os.mkfifo(self.dir / 'pipe')
        for path in (self.dir / '.env', self.dir / 'pipe', self.dir / NEW, self.dir):
            self.assertEqual(self.run_tool('list', path)[0], 2)

    def test_wrong_arguments_are_not_repeated(self):
        path = self.file('KEY=x\n')
        for args in ((NEW,), ('set', path, 'KEY', NEW), ('list',), ('set', path, 'KEY', '--' + NEW)):
            self.assertEqual(self.run_tool(*args)[0], 2)
        self.refuses(path, NEW, 'not repeated')
        self.refuses(path, 'cfatOLDvalue', 'not repeated')
        self.assertEqual(self.type_in(NEW, self.dir / NEW.replace('/', ''), 'KEY')[0], 2)

    def test_set_replaces_one_value_only(self):
        path = self.file(f'# first\r\nA=one\u2028two\x0cx # y\r\n  export KEY= {OLD}  # mine\r\nZ=last')
        code, out, _ = self.type_in(NEW, path, 'KEY')
        self.assertEqual(code, 0, out)
        self.assertIn('KEY: replaced', out)
        self.assertEqual(path.read_bytes().decode(), f'# first\r\nA=one\u2028two\x0cx # y\r\n  export KEY={NEW}  # mine\r\nZ=last')
        self.type_in(NEW, path, 'MORE')
        self.assertTrue(path.read_bytes().endswith(f'\r\nZ=last\nMORE={NEW}\n'.encode()))
        self.type_in(NEW, path, 'LAST')
        self.assertTrue(path.read_bytes().endswith(f'\nMORE={NEW}\nLAST={NEW}\n'.encode()))

    def test_set_fills_an_empty_one(self):
        path = self.file('KEY=\nB=""\nC=  # fill in\n')
        for name in ('KEY', 'B', 'C'):
            self.type_in(NEW, path, name)
        self.assertEqual(path.read_text(), f'KEY={NEW}\nB={NEW}\nC={NEW}  # fill in\n')

    def test_set_makes_a_file_for_the_user_alone(self):
        path = self.dir / '.env.new'
        self.assertEqual(self.type_in(NEW, path, 'KEY')[0], 0)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(path.read_text(), f'KEY={NEW}\n')

    def test_set_follows_a_link(self):
        path, link = self.file('KEY=x\n'), self.dir / '.env.link'
        link.symlink_to(path)
        self.assertEqual(self.type_in(NEW, link, 'KEY')[0], 0)
        self.assertTrue(link.is_symlink())
        self.assertEqual(path.read_text(), f'KEY={NEW}\n')

    def test_set_refuses_a_file_it_cannot_read_for_sure(self):
        for text in (f'KEY="-----BEGIN\n{OLD}\n-----END"\n', 'P="-----BEGIN\nKEY=1\n-----END"\nKEY=2\n', 'KEY=1\nloose words\n', '\ufeffKEY=1\n', 'KEY=1\nQUJDREVGRw==\n'):
            with self.subTest(text):
                self.refuses(self.file(text), why='no plain NAME=value')
        self.refuses(self.file('KEY=1\nKEY=2\n'), why='more than once')
        path = self.file('KEY=1\n')
        path.chmod(0o400)
        self.refuses(path, why='read-only')
        path.chmod(0o600)
        os.link(path, self.dir / '.env.hard')
        self.refuses(path, why='second name')

    def test_set_refuses_a_value_that_is_no_key(self):
        path = self.file(f'KEY={OLD}\n')
        for typed in ('', 'two words', 'a"b', '$(id)', b'\x03', b'\x04', b'\xff\xfe\n', b'cfat_\nNEWvalue\n', b'cfat_\nNEWvalue'):
            with self.subTest(typed):
                self.refuses(path, typed=typed, asked=True, why='nothing changed')
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ['.env', '.git', '.gitignore'])

    def patched(self, path, lines):
        """Run `set` with a prompt that answers by itself, and with `lines` put in first."""
        code = ('import os, signal, sys\nfrom pathlib import Path\nsys.path.insert(0, sys.argv.pop(1))\nimport env_keys as e\n'
                'class Terminal:\n    isatty = lambda self: True\nsys.stdin, path = Terminal(), Path(sys.argv[2])\n'
                'signal.signal(signal.SIGINT, signal.default_int_handler)\n' + lines + '\nsys.exit(e.main())')
        done = subprocess.run([sys.executable, '-B', '-c', code, str(SCRIPT.parent), 'set', str(path), 'KEY'], capture_output=True, text=True, timeout=10)
        return done.returncode, done.stdout + done.stderr

    def test_set_keeps_what_somebody_else_wrote(self):
        for path in (self.file('KEY=1\n'), self.dir / '.env.new'):
            code, out = self.patched(path, 'e.ask = lambda _: path.write_text("OTHER=2\\n") and "x"')
            self.assertEqual(code, 2, out)
            self.assertIn('somebody else', out)
            self.assertEqual(path.read_text(), 'OTHER=2\n')

    def test_a_late_stop_does_not_deny_the_change(self):
        path = self.file('KEY=1\n')
        code, out = self.patched(path, 'e.ask, real = lambda _: "x", os.replace\ne.os.replace = lambda *a: (real(*a), os.kill(os.getpid(), signal.SIGINT))')
        self.assertEqual((code, out), (0, 'KEY: replaced\n'))
        self.assertEqual(path.read_text(), 'KEY=x\n')

    def test_a_stop_while_writing_leaves_no_draft(self):
        path = self.file('KEY=1\n')
        for name in ('SIGINT', 'SIGTERM', 'SIGHUP', 'SIGQUIT'):
            path.write_text('KEY=1\n')
            self.patched(path, f'e.ask, real = lambda _: "x", os.replace\ne.os.replace = lambda *a: (os.kill(os.getpid(), signal.{name}), real(*a))')
            self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ['.env', '.git', '.gitignore'])

    def test_set_needs_a_person(self):
        code, out = self.run_tool('set', self.file('KEY=x\n'), 'KEY')
        self.assertEqual(code, 2)
        self.assertIn('Give this command to the user', out)

    def test_set_refuses_what_git_would_commit(self):
        self.refuses(self.file('KEY=x\n', 'keys.txt'), why='does not ignore')
        self.assertEqual(self.type_in(NEW, self.dir / '.other', 'KEY')[0], 2)
        self.assertFalse((self.dir / '.other').exists())
        path = self.file('KEY=x\n')
        self.git('add', '-f', '.env')
        self.refuses(path, why='tracks this file')
        if (self.dir / '.ENV').exists():
            self.refuses(self.dir / '.ENV', why='tracks this file')

    def test_set_refuses_when_git_cannot_say(self):
        path = self.file('KEY=x\n', 'keys.txt')
        self.refuses(path, why='does not ignore', env={'GIT_DIR': '/nowhere'})
        (self.dir / '.git/config').write_text('[broken')
        self.refuses(path, why='could not say')

    def test_set_works_outside_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'keys.txt'
            path.write_text('KEY=x\n')
            self.assertEqual(self.type_in(NEW, path, 'KEY')[0], 0)
            self.assertEqual(path.read_text(), f'KEY={NEW}\n')
            self.assertEqual(self.type_in(NEW, Path(folder) / 'new.txt', 'KEY')[0], 2)
            self.assertFalse((Path(folder) / 'new.txt').exists())


if __name__ == '__main__':
    unittest.main()
