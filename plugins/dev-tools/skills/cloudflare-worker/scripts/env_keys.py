#!/usr/bin/env python3
"""Compare and replace keys in local env files without showing one.

Usage:
  env_keys.py list FILE...        names, whether each is set, and which hold the same value
  env_keys.py set FILE NAME       replace or add NAME; asks for the value in a prompt that hides it

It never prints a value, a part of one, its length or a hash. `set` needs a person at a terminal.
Exit 0: done. 1: list found something to repair. 2: could not read, or refused. Python 3.9 or later, no packages.
"""
import argparse
import getpass
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

LINE = re.compile(r'^\s*(?:export\s+)?([A-Za-z_]\w*)(\s*)=(\s*)(.*?)\s*$')
SAFE = re.compile(r'[A-Za-z0-9_.+/=:@~-]+')


class Refused(Exception):
    pass


def read(path):
    try:
        return Path(path).read_bytes().decode('utf-8')
    except FileNotFoundError:
        raise Refused(f'{path}: no such file')
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(f'{path}: cannot be read ({type(error).__name__})')  # the error's own text names a byte and its place


def value_of(raw):
    """The value as a program reads it: without quotes, and without a comment behind it."""
    quoted = re.match(r'''(["'])(.*?)\1\s*(?:#.*)?$''', raw)
    return quoted[2] if quoted else re.sub(r'(?:^|\s+)#.*$', '', raw)


def entries(path):
    """Name, value and problems of each line. A line that is none is counted, never quoted."""
    found, odd = [], []
    for number, line in enumerate(read(path).splitlines(), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        part = LINE.match(line)
        if not part:
            odd.append(number)
            continue
        value = value_of(part[4])
        found.append((part[1], value, number, bool(value and (part[2] or part[3]))))
    return found, odd


def show(paths):
    places, repair = {}, []
    everything = []
    for path in paths:
        found, odd = entries(path)
        seen = {}
        for name, value, number, spaced in found:
            everything.append((path, name, value))
            if value:
                places.setdefault(value, []).append(f'{name} in {path}')
            if spaced:
                repair.append(f'{path}:{number}: a space beside "=" of {name}. A shell that sources this file runs the value as a command and prints it')
            if name in seen:
                repair.append(f'{path}:{number}: {name} is there twice, first in line {seen[name]}')
            seen.setdefault(name, number)
        repair += [f'{path}:{n}: not NAME=value' for n in odd]
        if stat.S_IMODE(os.stat(path).st_mode) & 0o077:
            repair.append(f'{path}: other users of this computer can open it. Run: chmod 600 on it')
    for path, name, value in everything:
        same = [p for p in places.get(value, []) if p != f'{name} in {path}']
        print(f'{path}: {name}: {"set" if value else "empty"}' + (f', the same value as {", ".join(same)}' if same else ''))
    for line in repair:
        print('repair: ' + line)
    return 1 if repair else 0


def guarded(path):
    """Refuse a file that Git tracks or would add."""
    folder, name = os.path.split(os.path.realpath(path))
    def git(*args):
        return subprocess.run(['git', '-C', folder, *args], capture_output=True).returncode
    try:
        if git('rev-parse', '--is-inside-work-tree'):
            return
        if git('ls-files', '--error-unmatch', '--', name) == 0:
            raise Refused(f'{path}: Git tracks this file, so a key in it would be committed')
        if git('check-ignore', '-q', '--', name):
            raise Refused(f'{path}: Git does not ignore this file. Add it to .gitignore first')
    except FileNotFoundError:
        raise Refused('git is not installed, so nobody can tell whether the file would be committed')


def put(path, name, value):
    """Write one line anew and leave every other byte as it is."""
    if not SAFE.fullmatch(value):
        raise Refused('nothing changed: the value is empty, or holds a space, a line break, a quote or another sign that no key has')
    real, exists = os.path.realpath(path), os.path.exists(path)
    lines = read(real).splitlines(keepends=True) if exists else []
    at = [i for i, line in enumerate(lines) if (LINE.match(line) or [None, None])[1] == name]
    if len(at) > 1:
        raise Refused(f'{path}: {name} is there {len(at)} times. Remove all but one first')
    if at:
        old = lines[at[0]]
        end = old[len(old.rstrip('\r\n')):]
        start = 'export ' if re.match(r'\s*export\s', old) else ''
        lines[at[0]] = f'{start}{name}={value}{end}'
    else:
        if lines and not lines[-1].endswith(('\n', '\r')):
            lines[-1] += '\n'
        lines.append(f'{name}={value}\n')
    # mkstemp makes the file for this user alone, and a stop half way leaves the old one whole.
    handle, draft = tempfile.mkstemp(dir=os.path.dirname(real), prefix='.env-')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(''.join(lines).encode())
        os.replace(draft, real)
    except BaseException:
        os.unlink(draft)
        raise
    return 'replaced' if at else 'added'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list').add_argument('files', nargs='+')
    one = commands.add_parser('set')
    one.add_argument('file')
    one.add_argument('name')
    args = parser.parse_args()
    try:
        if args.command == 'list':
            return show(args.files)
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', args.name):
            raise Refused('this is no name for a setting, such as CLOUDFLARE_API_TOKEN')  # it may be the key itself, so not repeated
        if not sys.stdin.isatty():
            raise Refused('set asks a person in a terminal. Give this command to the user')
        guarded(args.file)
        print(f'{args.name}: {put(args.file, args.name, getpass.getpass(f"{args.name} (hidden): ").strip())} in {args.file}')
        return 0
    except Refused as error:
        print(error, file=sys.stderr)
        return 2
    except OSError as error:
        print(f'nothing changed: {error.strerror}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
