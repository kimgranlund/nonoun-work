#!/usr/bin/env python3
"""Compare and replace keys in local env files without showing one.

Usage:
  env_keys.py list FILE...        names, and which hold the same value
  env_keys.py set FILE NAME       replace or add NAME; asks for the value in a prompt that hides it

It reads plain lines, NAME=value, and never prints a value, a part of one, its length or a hash. What it can't read for
sure is named by its line number only, because a piece of a key can look like a name. `set` needs a person at a terminal,
refuses a file with such lines, and refuses a file that Git would commit.
A kill -9 or a power cut in the middle of `set` can leave a draft beside the file, named like it with a dot and letters.
Exit 0: done. 1: list found something to look at. 2: could not read, or refused. macOS and Linux, Python 3.9 or later.
"""
import argparse
import os
import re
import select
import signal
import stat
import subprocess
import sys
import tempfile
import termios

BREAK = re.compile(r'(\r\n|\n|\r)')  # not splitlines, which also breaks at signs that may stand inside a value
LINE = re.compile(r'(\s*(?:export\s+)?)([A-Za-z_][A-Za-z0-9_]*)(\s*=[^\S\r\n]*)(.*)', re.S)
RUNS = re.compile(r'[\s;&|<>()`$\\]')
KEY = re.compile(r'[A-Za-z0-9_.+/=:@~-]+')
MOST = 1_000_000


class Refused(Exception):
    pass


class Quiet(argparse.ArgumentParser):
    def error(self, message):
        """The usual message repeats what was typed, and that may be the key."""
        self.exit(2, 'wrong arguments, not repeated here. See --help\n')


def read(path, which):
    """The text of a plain file. `which` stands for the name, because the name may be a key typed in the wrong place."""
    try:
        seen = os.stat(path)
        if not stat.S_ISREG(seen.st_mode) or seen.st_size > MOST:
            raise Refused(f'{which} is no plain file, or too large')
        with open(path, 'rb') as file:
            return file.read().decode('utf-8')
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise Refused(f'{which} cannot be read ({type(error).__name__})')


def divide(sign, rest):
    """What follows a name, as sign, value and tail (spaces and a comment). None when it is no plain value."""
    if rest[:1] in ('"', "'"):
        end = rest.find(rest[0], 1) + 1
        value, tail = rest[:end], rest[end:]
        return (sign, value, tail) if end and (not tail.strip() or re.match(r'\s+#', tail)) else None
    if rest[:1] == '#':
        bare = sign.rstrip()
        return (bare, '', sign[len(bare):] + rest) if bare != sign else None
    comment = re.search(r'\s#', rest)
    value = (rest[:comment.start()] if comment else rest).rstrip()
    return None if re.search('["\']', value) else (sign, value, rest[len(value):])


def goes_on(part):
    """Whether a shell would read the next line as a part of this one. Better once too often than a piece of a key shown."""
    if part[:1] == "'" and part.count("'") == 2:
        return False
    return (part.endswith('\\') or any(part.count(sign) % 2 for sign in '"\'`')
            or part.count('(') != part.count(')') or part.count('{') != part.count('}'))


def parse(text):
    """Rows of [start, name, sign, value, tail, line break]. A row that is no plain setting has None as its name."""
    parts = BREAK.split(text)
    rows, odd = [], []
    for i in range(0, len(parts), 2):
        line, end = parts[i], parts[i + 1] if i + 1 < len(parts) else ''
        rows.append([line, None, '', '', '', end])
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        whole = LINE.fullmatch(line)
        plain = whole and divide(whole[3], whole[4])
        if goes_on(plain[1] if plain else line):
            return rows, [*odd, (i // 2 + 1, False)], i // 2 + 1  # what follows may be the key itself
        if plain:
            rows[-1] = [whole[1], whole[2], *plain, end]
        # "ABCD==" is the last line of many keys, and "ABCD=" may be one too.
        if not plain or not plain[1].strip('=\'"'):
            odd.append((i // 2 + 1, bool(plain) and not plain[1].startswith('=')))
    return rows, odd, None


def show(paths):
    places, notes, lines = {}, [], []
    for at, path in enumerate(paths, 1):
        which = f'file {at}'
        rows, odd, stopped = parse(read(path, which).lstrip('\ufeff'))
        lines.append(f'{which}: {path}')
        doubtful, seen = dict(odd), {}
        for number, (_, name, sign, value, _, _) in enumerate(rows, 1):
            if name is None or number in doubtful:
                continue
            bare = value[1:-1] if value[:1] in ('"', "'") else value
            places.setdefault(bare, []).append((which, name))
            lines.append((which, name, bare))
            if sign != '=' or (RUNS.search(value) if value == bare else value[0] == '"' and re.search(r'[`$\\]', bare)):
                notes.append(f'{which}, line {number}: a shell that sources this would run or change a part of it, and may print it')
            if name in seen:
                notes.append(f'{which}, line {number}: {name} is there twice, first in line {seen[name]}')
            seen.setdefault(name, number)
        for number, empty in odd:
            notes.append(f'{which}, line {number}: ' + ('nothing is set here' if empty else 'no plain NAME=value'))
        if stopped:
            notes.append(f'{which}: line {stopped} may go on in the next one, so the rest was not read')
        if stat.S_IMODE(os.stat(path).st_mode) & 0o077:
            notes.append(f'{which}: other users of this computer can open it. chmod 600 closes it')
    for line in lines:
        if isinstance(line, tuple):
            which, name, bare = line
            same = [f'{n} in {w}' for w, n in places[bare] if (w, n) != (which, name)]
            line = f'  {name}: set' + (f', the same value as {", ".join(same)}' if same else '')
        print(line)
    for note in notes:
        print('look: ' + note)
    return 1 if notes else 0


def as_stored(path):
    """The path in the letters that the disk holds: .ENV and .env can be one file, and Git compares letters."""
    path, tail = os.path.realpath(path), []
    while path != os.path.dirname(path):
        folder, name = os.path.split(path)
        try:
            if os.path.lexists(path):
                name = next((n for n in os.listdir(folder) if n == name), None) or next(
                    n for n in os.listdir(folder) if n.lower() == name.lower() and os.path.samefile(os.path.join(folder, n), path))
        except (OSError, StopIteration):
            pass
        tail.insert(0, name)
        path = folder
    return os.path.join(path, *tail)


def guard(real):
    """Refuse a file that Git tracks or would add, and refuse when Git can't say."""
    folder, name = os.path.split(real)
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}

    def git(*args):
        return subprocess.run(['git', '-C', folder, *args], capture_output=True, env={**env, 'LC_ALL': 'C'})
    above, inside = folder, False
    while True:
        inside = inside or os.path.lexists(os.path.join(above, '.git'))
        if above == os.path.dirname(above):
            break
        above = os.path.dirname(above)
    try:
        asked = git('rev-parse', '--is-inside-work-tree')
        if asked.returncode and not inside and b'not a git repository' in asked.stderr:
            return
        if asked.stdout.strip() != b'true':
            raise Refused('Git could not say whether this file would be committed, so nothing changed')
        tracked, ignored = git('--literal-pathspecs', 'ls-files', '-z', '--', name), git('check-ignore', '-q', '--no-index', '--', './' + name)
    except FileNotFoundError:
        raise Refused('git is not installed, so nobody can say whether this file would be committed')
    if tracked.returncode or tracked.stdout:
        raise Refused('Git tracks this file, so a key in it would be committed')
    if ignored.returncode:
        raise Refused('Git does not ignore this file. Add it to .gitignore first')


def prepare(path, name):
    """Every reason to refuse, looked at before the user types anything."""
    if not re.fullmatch(r'[A-Z][A-Z0-9_]*', name):
        raise Refused('NAME must be capitals, digits and _, such as CLOUDFLARE_API_TOKEN. What you typed is not repeated here')
    real = as_stored(path)
    if not os.path.lexists(real):
        if not os.path.basename(real).startswith('.') or not os.path.isdir(os.path.dirname(real)):
            raise Refused('this file is not there. A new one needs a name such as .env, in a folder that exists')
        guard(real)
        return real, [], None
    text = read(real, 'the file')
    if os.stat(real).st_nlink > 1 or not os.access(real, os.W_OK):
        raise Refused('the file is read-only, or has a second name on the disk (a hard link)')
    guard(real)
    rows, odd, _ = parse(text)
    hard = [number for number, empty in odd if not empty]
    if hard:
        raise Refused(f'line {hard[0]} is no plain NAME=value, or may go on in the next line. Change the file by hand')
    if sum(row[1] == name for row in rows) > 1:
        raise Refused(f'{name} is there more than once. Remove all but one first')
    return real, rows, text


def ask(prompt):
    """One hidden line. Unlike getpass, it notices when a second one was pasted, which would leave half a key in the file."""
    terminal = os.open('/dev/tty', os.O_RDWR | os.O_NOCTTY)
    try:
        before = termios.tcgetattr(terminal)
        hidden = list(before)
        hidden[3] &= ~termios.ECHO
        try:
            termios.tcsetattr(terminal, termios.TCSAFLUSH, hidden)
            os.write(terminal, prompt.encode())
            line = os.read(terminal, 65536)
            hidden[3] &= ~termios.ICANON  # else a second line without an Enter stays unseen
            termios.tcsetattr(terminal, termios.TCSANOW, hidden)
            more = select.select([terminal], [], [], 0.3)[0]
        finally:
            termios.tcsetattr(terminal, termios.TCSAFLUSH, before)
            os.write(terminal, b'\n')
    finally:
        os.close(terminal)
    if more:
        raise Refused('nothing changed: that was more than one line')
    return line.decode().strip()


def put(real, rows, before, name, value):
    if not KEY.fullmatch(value):
        raise Refused('nothing changed: the value is empty, or holds a space, a quote or another sign that no key has')
    old = next((row for row in rows if row[1] == name), None)
    if old:
        old[2], old[3] = '=', value
    else:
        if rows and rows[-1][0] + (rows[-1][1] or ''):
            rows[-1][5] = '\n'
        rows.append(['', name, '=', value, '', '\n'])
    text = ''.join(''.join(part or '' for part in row) for row in rows)
    # mkstemp makes the file for this user alone. No signal may stop it between the draft and the file.
    held = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT})
    try:
        if os.path.lexists(real) if before is None else read(real, 'the file') != before:
            raise Refused('nothing changed: somebody else wrote the file in the meantime')
        handle, draft = tempfile.mkstemp(dir=os.path.dirname(real), prefix=os.path.basename(real) + '.')
        try:
            with os.fdopen(handle, 'wb') as out:
                out.write(text.encode())
            os.replace(draft, real)
            signal.signal(signal.SIGINT, signal.SIG_IGN)  # from here on "nothing changed" would be wrong
        except BaseException:
            os.unlink(draft)
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, held)
    return 'replaced' if old else 'added'


def main():
    parser = Quiet(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True, parser_class=Quiet)
    commands.add_parser('list').add_argument('files', nargs='+')
    one = commands.add_parser('set')
    one.add_argument('file')
    one.add_argument('name')
    args = parser.parse_args()
    try:
        if args.command == 'list':
            return show(args.files)
        if not sys.stdin.isatty():
            raise Refused('set asks a person in a terminal. Give this command to the user')
        ready = prepare(args.file, args.name)
        print(f'{args.name}: {put(*ready, args.name, ask(f"{args.name} (hidden, one line): "))}')
        return 0
    except Refused as error:
        print(error, file=sys.stderr)
    except (KeyboardInterrupt, EOFError, UnicodeError):
        print('\nnothing changed', file=sys.stderr)
    except OSError as error:
        print(f'nothing changed: {error.strerror}', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main())
