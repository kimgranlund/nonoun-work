#!/usr/bin/env python3
"""Compare what a repository delivers before and after a move: which files are there, with which bytes.

Usage: compare_outputs.py store --to RECORD --as before|after [--repo DIR] [--list NAME=FILE]... [NAME=PATH]...
       compare_outputs.py uses --to RECORD --mentions FILE
       compare_outputs.py compare RECORD

RECORD is a folder outside the repository. It keeps everything of one comparison: before-1.json, before-2.json, after-1.json
(one list for each stored build, with its commit), accepted.txt and uses.txt. No list is ever overwritten.

store builds nothing. NAME=PATH is a folder or file that a build made, from the top of the repository, under a name of your
own that stays the same when the place moves. The same NAME can hold several paths. Without any NAME=PATH it stores the files of
the repository and the links in its documents. --list adds a list that the project prints itself, such as its collected tests:
a JSON object of names and values, or one entry on each line.
uses copies the places from the output of path_mentions.py that no build notices to uses.txt, each as `not tried`.
compare only reads and prints. Lines of accepted.txt, each with its reason:
  changed 0123456789ab site/index.html -- the reason   (the start of the line as compare prints it, also missing, added, varies)
  moved src/old -> src/new -- the reason               (paths of the repository, for its files, links and the list `tests`)
Lines of uses.txt: `not tried: use`, `tried: use -- how, and what came out`, `cannot try: use -- why`.
Exit 0 when every difference is accepted, 1 when one is not or an accepted line no longer applies, 2 when an input cannot be used.
Uses that were not tried do not change the exit code; the result names them.
Standard library only; runs on Python 3.9.
"""
import argparse
import hashlib
import json
import os
import posixpath
import re
import sys
from collections import Counter
from urllib.parse import unquote

from path_mentions import DOC, NO_FOLDER, Stop, edits, few, git, names, parents

ACCEPTED = re.compile(r'(missing|added|changed|varies) ([0-9a-f]{12}|-) (.+?) -- (.*\S)')
MOVED = re.compile(r'moved (.+?)/? -> (.+?)/? -- (.*\S)')
USE = re.compile(r'(not tried|tried|cannot try): (.+?)(?: -- (.*\S))?')
LINK = re.compile(r'''\]\(\s*(?:<([^>\n]+)>|([^)\s]+))|\[[^\]\n]+\]: *(\S+)|(?:href|src)\s*=\s*["']([^"'\n]+)''')
ELSEWHERE = re.compile(r'[\w+.-]+:|//')
# How a path stands in the entries of the lists that hold paths of the repository: (what is in front of it, what follows).
PLACES = {'files': (r'(^)', r'(?=/|$)'), 'links': (r'(^| > )', r'(?=/| > |$)'), 'tests': (r'(^|[^\w./-])', r'(?![\w.-])')}


def one_line(text):
    """A name as it stands in the lists and in accepted.txt, where a line ends the entry and ` -- ` ends the name."""
    return text.replace('\n', '\\n').replace(' -- ', ' \\-- ')


def text_of(path):
    with open(path, encoding='utf-8', errors='surrogateescape', newline='') as fh:  # a name can hold a carriage return
        return fh.read()


def value(path):
    if os.path.isfile(path):
        with open(path, 'rb') as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    return 'link to ' + os.readlink(path) if os.path.islink(path) else 'no file'


def mark(text):
    return hashlib.sha256(text.encode('utf-8', 'surrogateescape')).hexdigest()[:12]


def built(name, path):
    """{NAME/path in the folder: hash} of a folder, or the one entry of a file."""
    def fail(error):
        raise error
    if not os.path.isdir(path):
        return {f'{name}/{os.path.basename(path)}': value(path)} if os.path.isfile(path) else {}
    found = {}
    for folder, dirs, files in os.walk(path, onerror=fail):
        for item in files + [d for d in dirs if os.path.islink(os.path.join(folder, d))]:
            place = os.path.join(folder, item)
            found[f'{name}/{os.path.relpath(place, path)}'] = value(place)
    return found


def printed(name, path):
    """The entries of a list that the project prints itself."""
    text = text_of(path)
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if isinstance(data, dict):
        return {f'{name}/{key}': str(item) for key, item in data.items()}
    return {f'{name}/{line}': f'{n} times' for line, n in Counter(line for line in re.split('\r?\n', text) if line.strip()).items()}


def source(top):
    """The files of the repository as they are on disk, and where each link of a document leads."""
    files = {name for name in names(top, 'ls-files', '-z', '-c', '-o', '--exclude-standard') if os.path.lexists(os.path.join(top, name))}
    there = files | {folder or '.' for name in files for folder in parents(name)}
    found = {f'files/{name}': value(os.path.join(top, name)) for name in files}
    for name in files:
        path = os.path.join(top, name)
        if not name.lower().endswith((*DOC, '.html', '.htm')) or not os.path.isfile(path):
            continue
        for link in (next(filter(None, groups)) for groups in LINK.findall(text_of(path))):
            target = unquote(re.split('[?#]', link)[0])
            if target and not ELSEWHERE.match(link):
                target = posixpath.normpath(target.lstrip('/') if target.startswith('/') else posixpath.join(posixpath.dirname(name), target))
                found[f'links/{name} > {target}'] = 'there' if target in there else 'leads nowhere'
    return found


def lists(record, role):
    """The stored lists of one side, the first one first."""
    found = []
    while os.path.exists(os.path.join(record, f'{role}-{len(found) + 1}.json')):
        with open(os.path.join(record, f'{role}-{len(found) + 1}.json')) as fh:
            found.append(json.load(fh))
    return found


def state(stored):
    return stored['commit'], stored['edits']


def pair(text):
    name, _, path = text.partition('=')
    if not path or not re.fullmatch(r'[\w.-]+', name):
        raise Stop(f'{text}: write it as NAME=PATH, with letters, digits, dots and dashes in NAME')
    return name, path


def store(args):
    top = git(args.repo, 'rev-parse', '--show-toplevel').rstrip('\n')
    commit = git(top, 'rev-parse', '--verify', 'HEAD^{commit}').strip()
    record = os.path.realpath(args.to)
    outputs = [(name, os.path.join(top, path)) for name, path in map(pair, args.paths)]
    for folder in [top, *(os.path.realpath(path) for _, path in outputs)]:
        if (record + os.sep).startswith(folder + os.sep):
            raise Stop(f'--to {args.to}: lies in {folder}, where a build or a cleaning can delete it. Choose a folder outside.')
    parts = [(path, name, built(name, path)) for name, path in outputs]
    parts += [(path, name, printed(name, path)) for name, path in map(pair, args.list)]
    if not outputs:
        parts.append((top, 'files', source(top)))
    entries = {}
    for path, name, found in parts:
        if not found:
            raise Stop(f'{path}: nothing there, so there is nothing to compare')
        if name in ('files', 'links') and path != top:
            raise Stop(f'{name}: the script uses this name itself, choose another')
        for key, item in found.items():
            if entries.setdefault(one_line(key), item) != item:
                raise Stop(f'{key}: two different files have this name. Give one of them another NAME.')
    changed = [row[3:] for row in names(top, 'status', '--porcelain', '-z', '--untracked-files=all', '--no-renames')]
    made = [os.path.relpath(path, top) for _, path in outputs]
    changed = [name for name in changed if not any((name + '/').startswith(path + '/') for path in made)]
    new = {'commit': commit, 'uncommitted': len(changed), 'edits': edits(top, changed)[1] if changed else 'edits:none', 'entries': entries}
    before = lists(record, 'before')
    if args.role == 'before' and before and state(before[0]) != state(new):
        raise Stop(f'the lists in {record} are of another state, {told(before[0])}. This is {told(new)}. '
                   'A list from before the move is never replaced: use a new folder.')
    if args.role == 'after' and not before:
        raise Stop(f'{record}: no list from before the move')
    os.makedirs(record, exist_ok=True)
    path = os.path.join(record, f'{args.role}-{len(lists(record, args.role)) + 1}.json')
    with open(path, 'x') as fh:
        json.dump(new, fh, indent=1, sort_keys=True)
    if args.role == 'after':
        with open(os.path.join(record, 'accepted.txt'), 'a') as fh:
            fh.write(f'\n# before {before[0]["commit"]}, after {commit}\n')
    print(f'{path}: {told(new)}, {inside(entries)}')
    return 0


def told(stored):
    return stored['commit'] + (f' with {stored["uncommitted"]} uncommitted files' if stored['uncommitted'] else '')


def inside(entries):
    return ', '.join(f'{n} in {name}' for name, n in sorted(Counter(key.split('/')[0] for key in entries).items()))


def lines(record, name):
    """(number, line) of a file that people write, without empty lines and comments."""
    for n, line in enumerate(text_of(os.path.join(record, name)).split('\n'), 1):
        if line.strip() and not line.startswith('#'):
            yield f'{name}, line {n}', line.strip()


def accepted(record):
    """({(kind, mark, name): reason}, {old path: (new path, reason)})"""
    rows, moves = {}, {}
    for place, line in lines(record, 'accepted.txt'):
        row, move = ACCEPTED.fullmatch(line), MOVED.fullmatch(line)
        if move:
            moves[move[1]] = move[2], move[3]
        elif row:
            rows[row[1], row[2], row[3]] = row[4]
        else:
            raise Stop(f'{place}: write `changed 0123456789ab name -- reason` or `moved old -> new -- reason`: {line}')
    return rows, moves


def follow(entries, moves, used):
    """The entries as they are called after the accepted moves. used collects the moves that name something."""
    def new(match):
        used.add(match[2])
        return match[1] + moves[match[2]][0]
    found = {}
    for key, item in entries.items():
        name, _, rest = key.partition('/')
        if moves and name in PLACES:
            front, end = PLACES[name]
            rest = re.sub(front + '(' + '|'.join(re.escape(old) for old in sorted(moves, reverse=True)) + ')' + end, new, rest)
        if f'{name}/{rest}' in found:
            raise Stop(f'accepted.txt: the moves lead two entries to one name, {name}/{rest}')
        found[f'{name}/{rest}'] = item
    return found


def differences(before, after):
    """{kind: {name: (value before, value after)}} of the lists of both sides. A new file may be both added and variable.

    A file that one build after the move lacks is missing, whatever the other builds hold."""
    def side(builds):
        whole = {key: item for build in reversed(builds) for key, item in build.items()}
        return whole, {key for key in whole if any(build.get(key) != whole[key] for build in builds)}
    (old, loose), (new, loose_too) = side(before), side(after)
    both, varies = old.keys() & set.intersection(*map(set, after)), loose | loose_too
    added = new.keys() - old
    kinds = {'varies': (both | added) & varies, 'missing': old.keys() - both, 'added': added,
             'changed': {key for key in both - varies if old[key] != new[key]}}
    return {kind: {key: (old.get(key), new.get(key)) for key in sorted(keys)} for kind, keys in kinds.items()}, len(old), both | added


def uses(args):
    if not lists(args.to, 'before'):
        raise Stop(f'{args.to}: no list from before the move')
    text = text_of(args.mentions)
    if not text.startswith('MENTIONS OF ') or '\nWHO ELSE IS THERE' not in text:
        raise Stop(f'--mentions {args.mentions}: not the output of path_mentions.py')
    if 'more rows not shown' in text:
        raise Stop(f'--mentions {args.mentions}: rows are left out. Run path_mentions.py with --limit 0.')
    found, loose = {}, 0
    for block in text.split('\nWHO ELSE IS THERE')[0].rstrip('\n').split('\n\n')[1:]:
        kind = block.split(': ')[0]
        for row in block.split('\n')[2:] if kind not in ('import', 'old record') else ():
            match = re.fullmatch(r'  [ ?] (.+?):\d[\d,]*(?: and \d+ more lines)?  (.*)', row)
            if not match:
                raise Stop(f'--mentions {args.mentions}: cannot read this row: {row}')
            if match[2].endswith(f'({NO_FOLDER})'):
                loose += 1
            else:
                found.setdefault((kind, match[1]), []).append(match[2])
    new = [f'{kind}: {place}  {rows[0]}' + (f' and {len(rows) - 1} more' if rows[1:] else '') for (kind, place), rows in found.items()]
    known = {use for items in (tried(args.to) or {}).values() for use, _ in items}
    new = [line for line in map(one_line, new) if line not in known]
    with open(os.path.join(args.to, 'uses.txt'), 'a', encoding='utf-8', errors='surrogateescape') as fh:
        fh.write(''.join(f'\nnot tried: {line}' for line in new) + '\n')
    print(f'{len(new)} uses added to {os.path.join(args.to, "uses.txt")}\n'
          f'  left out: {loose} rows with a pattern such as `*.md`, which names no folder and can match after the move too')
    return 0


def tried(record):
    """{tried, not tried, cannot try: [(use, note)]}, or None without a list."""
    if not os.path.exists(os.path.join(record, 'uses.txt')):
        return None
    found = {'tried': [], 'cannot try': [], 'not tried': []}
    for place, line in lines(record, 'uses.txt'):
        use = USE.fullmatch(line)
        if not use or (use[1] != 'not tried' and not use[3]):
            raise Stop(f'{place}: write `not tried: use`, `tried: use -- how, and what came out` or `cannot try: use -- why`: {line}')
        found[use[1]].append((use[2], use[3]))
    return found


def describe(role, numbered):
    label = role.upper().ljust(8)
    summaries = [(number, state(item), told(item), inside(item['entries'])) for number, item in numbered]
    if len({row[1:] for row in summaries}) == 1:
        _, _, revision, counts = summaries[0]
        each = ' each' if len(summaries) > 1 else ''
        print(f'{label}{revision}, {len(summaries)} stored: {counts}{each}')
        return
    for number, (_, changes), revision, counts in summaries:
        if changes != 'edits:none':
            revision += f' ({changes})'
        print(f'{label}{role}-{number}.json: {revision}, {counts}')
        label = ' ' * 8


def compare(args):
    before, after = lists(args.record, 'before'), lists(args.record, 'after')
    if not before or not after:
        raise Stop(f'{args.record}: needs a list from before the move and one from after it')
    same = [(i, stored) for i, stored in enumerate(after, 1) if state(stored) == state(after[-1])]
    (rows, moves), used, found_uses = accepted(args.record), set(), tried(args.record)
    kinds, n_old, after_names = differences([follow(stored['entries'], moves, used) for stored in before], [stored['entries'] for _, stored in same])
    describe('before', enumerate(before, 1))
    describe('after', same)
    if len(after) > len(same):
        print(f'  not compared: {len(after) - len(same)} earlier lists of another state after the move')
    if all(state(item) == state(after[-1]) for item in before):
        print('  Both are the same state. This shows whether a build repeats, and nothing about a move.')
    open_rows, taken = 0, []
    whole = any(key.startswith('files/') for key in before[0]['entries'])  # the repository itself, not a build
    for kind, title in (('varies', 'DIFFERS BETWEEN BUILDS OF THE SAME STATE, so nothing is proved about the content of these files'),
                        ('missing', 'MISSING'), ('added', 'ADDED'), ('changed', 'CHANGED')):
        shown = []
        for key, (old, new) in kinds[kind].items():
            row = kind, '-' if kind == 'varies' else mark(old if kind == 'missing' else new), key
            reason = rows.pop(row, None)
            if reason:
                taken.append(' '.join(row) + ' -- ' + reason)
            else:
                shown.append(' '.join(row) + (f'\n      was {old[:16]}, is {new[:16]}' if kind == 'changed' else ''))
        open_rows += len(shown)
        print(f'\n{title}: {len(kinds[kind])}' + (f', {len(kinds[kind]) - len(shown)} of them accepted' if kinds[kind] else ''))
        print(''.join(f'  {line}\n' for line in shown), end='')
        if kind == 'varies' and not before[1:] and not whole:
            print('  Only one build from before the move is stored. Nobody knows which files change with each build: store a second one.')
    taken += [f'moved {old} -> {new} -- {reason}' for old, (new, reason) in moves.items() if old in used]
    stale = [' '.join(row) + ' -- ' + reason for row, reason in rows.items()]
    stale += [f'moved {old} -> {new} -- {reason}' for old, (new, reason) in moves.items() if old not in used]
    for title, items in (('ACCEPTED', taken), ('ACCEPTED, BUT NO LONGER TRUE: take the line out or find out why', stale)):
        print(f'\n{title}: {len(items)}')
        print(''.join(f'  {line}\n' for line in items), end='')
    n_new = len(after_names)
    other = n_old == n_new and kinds['missing']
    print(f'\nCOUNT  {n_old} before, {n_new} after' + (': the same number, but not the same names' if other else ''))
    print('\nUSES THAT NO BUILD COVERS: ' + ('no list. That does not say that there are none.' if found_uses is None else
                                            ', '.join(f'{len(items)} {word}' for word, items in found_uses.items())))
    for word in ('tried', 'cannot try') if found_uses else ():
        print(''.join(f'  {word}: {use} -- {note}\n' for use, note in found_uses[word]), end='')
    print('''
NOT LOOKED AT
  Whether a page or program works with these files: open it. Files in places that were not named to `store`.
  Whether a build started empty: a file left over from an earlier build hides that the new one no longer makes it.
  Permissions and dates of files, and what lies behind a link to a folder or in a submodule.''')
    if whole:
        print('  Links other than [text](path), [name]: path, href and src in Markdown and HTML, and links to a heading or another site.')
    good = not open_rows and not stale
    print('\nRESULT  ' + (f'the same, apart from {len(taken)} accepted lines' if good else
                          f'{open_rows} differences that nobody accepted, {len(stale)} accepted lines that are no longer true'))
    if open_rows:
        print('  To accept one, copy its line to accepted.txt and add ` -- ` and the reason.')
    if kinds['varies']:
        print(f'  nothing is proved about the content of: {few(kinds["varies"])}')
    for use, _ in found_uses['not tried'] if found_uses else ():
        print(f'  not tried: {use}')
    return 0 if good else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('store', help='store the list of one build, or of the files and links of the repository')
    one.add_argument('paths', nargs='*', metavar='NAME=PATH', help='a folder or file that a build made; repeatable')
    one.add_argument('--to', required=True, metavar='RECORD', help='a folder outside the repository that keeps this comparison')
    one.add_argument('--as', required=True, dest='role', choices=('before', 'after'))
    one.add_argument('--repo', default='.', help='a folder of the repository that was built (default: this one)')
    one.add_argument('--list', action='append', default=[], metavar='NAME=FILE', help='a list that the project prints itself; repeatable')
    one.set_defaults(run=store)
    two = commands.add_parser('uses', help='list the uses that no build notices')
    two.add_argument('--to', required=True, metavar='RECORD')
    two.add_argument('--mentions', required=True, metavar='FILE', help='the output of path_mentions.py --limit 0')
    two.set_defaults(run=uses)
    three = commands.add_parser('compare', help='compare the stored lists')
    three.add_argument('record', metavar='RECORD')
    three.set_defaults(run=compare)
    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (Stop, OSError, ValueError) as exc:
        print(f'compare_outputs: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='surrogateescape')  # names print as they are, in any locale
    sys.exit(main())
