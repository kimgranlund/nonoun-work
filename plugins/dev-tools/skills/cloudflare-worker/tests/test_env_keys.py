"""python3 -B -m unittest discover -s tests   The keys below are made up."""
import os
import pty
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts/env_keys.py'
OLD, NEW = 'cfat_OLDvalue-11112222', 'cfat_NEWvalue+3333/4444=='


class EnvKeys(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.dir = Path(home.name)
        subprocess.run(['git', 'init', '-q', str(self.dir)], check=True)
        (self.dir / '.gitignore').write_text('.env*\n')

    def file(self, text, name='.env'):
        path = self.dir / name
        path.write_bytes(text.encode() if isinstance(text, str) else text)
        path.chmod(0o600)
        return path

    def run_tool(self, *args):
        done = subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        self.assertNotIn('Traceback', done.stderr)
        for piece in ('OLDvalue', 'NEWvalue', '1111', '3333'):
            self.assertNotIn(piece, done.stdout + done.stderr)
        return done.returncode, done.stdout + done.stderr

    def type_in(self, typed, *args):
        """Run `set` in a terminal of its own and type a value."""
        pid, terminal = pty.fork()
        if not pid:
            os.execv(sys.executable, [sys.executable, '-B', str(SCRIPT), 'set', *map(str, args)])
        out = b''
        try:
            while b'(hidden): ' not in out:
                out += os.read(terminal, 1024)
            os.write(terminal, typed.encode() + b'\n')
            while True:
                piece = os.read(terminal, 1024)
                if not piece:
                    break
                out += piece
        except OSError:
            pass
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
        os.close(terminal)
        self.assertNotIn(b'NEWvalue', out)
        self.assertNotIn(b'OLDvalue', out)
        return code, out.decode()

    def test_list_names_and_same_values(self):
        one = self.file(f'# keys\nA_TOKEN={OLD}\nEMPTY=\nNOTE= # later\n')
        two = self.file(f'export B_TOKEN="{OLD}"  # copied\nC_TOKEN=\'{NEW}\'\n', '.env.two')
        code, out = self.run_tool('list', one, two)
        self.assertEqual(code, 0, out)
        for line in (f'{one}: A_TOKEN: set, the same value as B_TOKEN in {two}', f'{one}: EMPTY: empty', f'{one}: NOTE: empty',
                     f'{two}: B_TOKEN: set, the same value as A_TOKEN in {one}', f'{two}: C_TOKEN: set'):
            self.assertIn(line, out.splitlines())

    def test_list_says_what_to_repair(self):
        path = self.file(f'A= {OLD}\nB ={OLD}\nB={OLD}\n{OLD}\n')
        path.chmod(0o644)
        code, out = self.run_tool('list', path)
        self.assertEqual(code, 1)
        for part in (':1: a space beside "=" of A', ':2: a space beside "=" of B', ':3: B is there twice, first in line 2', ':4: not NAME=value', 'other users'):
            self.assertIn(part, out)

    def test_unreadable_files_show_nothing(self):
        code, out = self.run_tool('list', self.file(b'A=OLDvalue\xff\xfe\n'))
        self.assertEqual(code, 2)
        self.assertNotIn('position', out)
        self.assertEqual(self.run_tool('list', self.dir / 'none')[0], 2)

    def test_set_replaces_one_line_only(self):
        path = self.file(f'# first\r\nA=one two # x\r\nexport KEY= {OLD}\r\nZ=last')
        code, out = self.type_in(NEW, path, 'KEY')
        self.assertEqual(code, 0, out)
        self.assertIn('KEY: replaced', out)
        self.assertEqual(path.read_bytes().decode(), f'# first\r\nA=one two # x\r\nexport KEY={NEW}\r\nZ=last')
        self.assertEqual(self.type_in(NEW, path, 'MORE')[0], 0)
        self.assertTrue(path.read_text().endswith(f'Z=last\nMORE={NEW}\n'))

    def test_set_makes_a_file_for_the_user_alone(self):
        path = self.dir / '.env.new'
        self.assertEqual(self.type_in(NEW, path, 'KEY')[0], 0)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_set_follows_a_link(self):
        path = self.file('KEY=x\n')
        link = self.dir / '.env.link'
        link.symlink_to(path)
        self.assertEqual(self.type_in(NEW, link, 'KEY')[0], 0)
        self.assertTrue(link.is_symlink())
        self.assertEqual(path.read_text(), f'KEY={NEW}\n')

    def test_set_refuses_and_changes_nothing(self):
        path = self.file(f'KEY={OLD}\nTWO=1\nTWO=2\n')
        before = path.read_bytes()
        for typed, name in (('', 'KEY'), ('two words', 'KEY'), ('a"b', 'KEY'), ('$(id)', 'KEY'), (NEW, 'TWO')):
            with self.subTest(typed=typed, name=name):
                self.assertEqual(self.type_in(typed, path, name)[0], 2)
                self.assertEqual(path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ['.env', '.git', '.gitignore'])

    def test_set_needs_a_person(self):
        code, out = self.run_tool('set', self.file('KEY=x\n'), 'KEY')
        self.assertEqual(code, 2)
        self.assertIn('Give this command to the user', out)

    def test_a_key_given_as_the_name_is_not_repeated(self):
        self.assertEqual(self.run_tool('set', self.file('KEY=x\n'), NEW)[0], 2)

    def test_set_refuses_what_git_would_commit(self):
        for name, add, why in (('keys.txt', False, 'does not ignore'), ('.env.old', True, 'tracks this file')):
            path = self.file('KEY=x\n', name)
            if add:
                subprocess.run(['git', '-C', str(self.dir), 'add', '-f', name], check=True)
            pid, terminal = pty.fork()
            if not pid:
                os.execv(sys.executable, [sys.executable, '-B', str(SCRIPT), 'set', str(path), 'KEY'])
            out = b''
            try:
                while piece := os.read(terminal, 1024):
                    out += piece
            except OSError:
                pass
            self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]), 2)
            os.close(terminal)
            self.assertIn(why, out.decode())
            self.assertEqual(path.read_text(), 'KEY=x\n')


if __name__ == '__main__':
    unittest.main()
