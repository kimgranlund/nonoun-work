#!/usr/bin/env python3
"""List the places that name a path, sorted by kind, and who else works there. For a move, before it is made.

Usage: path_mentions.py [--repo DIR] [--also PATH]... [--records GLOB]... [--since FILE] [--limit N] PATH...

PATH is a file or folder that will move, from the top of the repository. The script only reads and prints. It writes no
file, takes no Git lock and fetches nothing. To compare later, save the output outside the repository and pass that file
with --since: the second part then says which branch or worktree moved on.

A line reads `place:lines  the text found there  -> the moved path`. A `?` in front marks a place the script is not sure
of, with the reason behind it. A pattern counts when it matches a moved path, whether or not it contains the name.
The plain text of a path to move counts whatever stands around it, with `?` where the script cannot take it apart. Only names
that the files of one moved folder use for each other are counted and not listed.
Exit 0 when the list is complete, however long it is; 2 when an input cannot be used.
Standard library only; runs on Python 3.9.
"""
import argparse
import functools
import hashlib
import os
import posixpath
import re
import subprocess
import sys
from collections import namedtuple
from urllib.parse import unquote, urlsplit

Mention = namedtuple('Mention', 'place line text target doubt git record url rule glob module doc')
# The first kind that fits takes the mention: (title, what would notice a break, the rule).
KINDS = [
    ('file outside Git', 'nothing here. No commit repairs it, and every checkout has its own.', lambda m: not m.git),
    ('old record', 'nothing, and nothing has to. It tells what was true then: leave it.', lambda m: m.record),
    ('public address', 'nothing here. A link from outside dies unseen: keep the address or redirect it.', lambda m: m.url),
    ('rule that forbids or ignores', 'nothing. A rule that matches no file is no error.', lambda m: m.rule),
    ('search pattern', 'nothing, as a rule. Most tools accept a pattern that matches no file.', lambda m: m.glob and not m.doc),
    ('text for agents (and people)', 'a check of links or paths in these files, if there is one. Otherwise nothing.', lambda m: m.doc),
    ('import', 'the build, the type check or a test that loads the file.', lambda m: m.module),
    ('path in settings or scripts', 'the command or page that uses it, when somebody runs or opens it. Until then nothing.', lambda m: True),
]
DOC = ('.md', '.mdx', '.mdc', '.rst', '.adoc', '.cursorrules')
RECORD = re.compile(r'(?:changelog|changes|history|releases|archives?|adrs?|decisions)(?:\.\w+)?|.*\d{4}-\d\d-\d\d.*', re.I)
IGNORE_FILE = re.compile(r'\.\w*ignore|CODEOWNERS|\.gitattributes')
FORBIDS = re.compile(r'ignor|exclud|deny|forbid|protect|skip|allow|read-?only', re.I)
KEY = re.compile(r'''([A-Za-z][\w.-]*)["']?\s*[:=(]|--([\w-]+)["']?,?\s*["']?$''')
OPENER = re.compile(r'''([\w.-]+)["']?\s*[:=(]\s*[\[{(|>]?\s*$''')
URL = re.compile(r'''https?://[^\s"'`<>()\[\]{}|\\]+''')
# Keep the brackets, colon and parentheses of a format field inside its path token.
FIELD = r'\{\w*(?:\.\w+|\[\w+\])*(?:![rsa])?(?::[\w.]+)?\}'
PERCENT = r'(?<!%)%(?:\(\w+\))?[sd]'
TOKEN = re.compile(r'''(?:\$\{[^{}\s]*\}|\{[\w.,*/-]*\}|\{[\w.]*[!:\[][\w.\[\]!:]*\}|%\(\w+\)[sd]|[^\s"'`<>()|;,={}:#\\])+''')
EMPHASIS = re.compile(r'([*_]{1,3})([^*_/].*?)\1')
VARIABLE = re.compile(r'\$\{[^}]*\}|\$\w+|' + FIELD + '|' + PERCENT)
DATE = re.compile(r'%(?:Y|y|m|H|M|S)')
MAGIC = re.compile(r'[*?\[]|\{[^{}]*,[^{}]*\}')
QUOTED_IMPORT = re.compile(r'''(?:\bfrom|\bimport|\brequire(?:_relative)?|\binclude|@use)\s*\(?\s*["'<]([^"'<>\n]+)["'>]''')
FROM_IMPORT = re.compile(r'^[ \t]*from[ \t]+([.\w]+)[ \t]+import[ \t]+(\([^)]*\)|[^\n]+)', re.M)
PLAIN_IMPORT = re.compile(r'^[ \t]*import[ \t]+([\w., \t]+)', re.M)
REGEX = re.compile(r'''\^([^\s"'`,]+/[^\s"'`,]*)''')
HEAVY = ('node_modules', '.venv', 'venv', '__pycache__', '.git')
MAX_BYTES = 1_000_000
MAX_STARS = 6
AT_RUN_TIME = 'put together at run time'
NO_FOLDER = 'names no folder, so it can match after the move too'
THE_END = 'fits the end of the path'
IN_FRONT = 'something may stand in front of it'
PLAIN = 'only a plain search finds it here'
LONGER = 'only a plain search finds it here, in a longer name or path'
QUIET = 'still exists, without a change to the paths now'
APART = 'still exists, but shares no commit with this one now'
SEEN = re.compile(r'  (branch|worktree) +([0-9a-f]{40,64})  (\S+)  (.*?)(?:  \| .*)?')


def literal(pattern):
    """Does a pattern hold a letter or digit of its own? `*`, `**args` and `[a-z]*` are something else in most files."""
    return re.search(r'\w', re.sub(r'\[[^\]]*\]|\*\*\w+', '', pattern))


class Stop(Exception):
    """An input that cannot be used."""


def git(folder, *args):
    done = subprocess.run(['git', '--literal-pathspecs', '--no-optional-locks', '-c', 'core.fsmonitor=false', '-C', folder, *args],
                          env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode:
        raise Stop(os.fsdecode(done.stderr).strip().split('\n')[0])
    return os.fsdecode(done.stdout)


def names(folder, *args):
    return [name for name in git(folder, *args).split('\0') if name]


def parents(path):
    """The folders above a path, the nearest first, the top ('') last."""
    while path:
        path = posixpath.dirname(path)
        yield path


@functools.lru_cache(None)
def translate(pattern):
    """A glob as a regular expression: `*` stays in one folder, `**` does not."""
    out, i = '', 0
    while i < len(pattern):
        rest = pattern[i:]
        group = re.match(r'\{([^{}]*)\}', rest)
        some = re.match(r'\[([!^]?)((?:\w-\w|[\w.])+-?)\]', rest)
        if rest.startswith('**/'):
            out, i = out + '(?:.*/)?', i + 3
        elif rest.startswith('**'):
            out, i = out + '.*', i + 2
        elif rest[0] == '*':
            out, i = out + '[^/]*', i + 1
        elif rest[0] == '?':
            out, i = out + '[^/]', i + 1
        elif group:
            out, i = out + '(?:' + '|'.join(translate(part) for part in group[1].split(',')) + ')', i + group.end()
        elif some:
            out, i = out + '[' + ('^' if some[1] else '') + some[2] + ']', i + some.end()
        else:
            out, i = out + re.escape(rest[0]), i + 1
    return out


def from_regex(text):
    """The glob that says the same as a simple regular expression after its `^`, or None."""
    text = re.sub(r'\\+([./-])', r'\1', text)
    text = re.sub(r'\.[*+]', '**', text)
    text = re.sub(r'\((?:\?:)?([^()]*)\)', lambda m: '{' + m[1].replace('|', ',') + '}', text)
    text = text[:-1] if text.endswith('$') else text + '**'
    return None if re.search(r'[\\+?^|()\[\]$]', text) else text


class Move:
    """The paths that will move, and what a text in some file says about them."""

    def __init__(self, top, roots, files):
        self.top, self.roots, self.cache, self.unresolved = top, roots, {}, set()
        self.files = set(files)
        for root in roots:
            for folder, dirs, inside in os.walk(os.path.join(top, root)):
                dirs[:] = [d for d in dirs if d not in HEAVY]
                self.files |= {posixpath.relpath(posixpath.join(folder, name), top) for name in inside}
        self.folders = {folder for path in self.files for folder in parents(path)}
        moving = {path for path in self.files if self.moves(path)}
        self.all = moving | {f for f in self.folders if self.moves(f)} | set(roots)
        self.above = {folder for root in roots for folder in parents(root)} - {''}
        self.others = {posixpath.basename(p) for p in (self.files | self.folders) - self.all}
        self.width, self.plain = max(map(len, self.all)), re.compile('|'.join(map(re.escape, roots)))
        self.stems, self.ends, self.stem_ends, self.odd = {}, {}, {}, {}
        for path in sorted(self.files - moving) + sorted(moving):  # a moved file wins over a neighbour with the same stem
            stem = posixpath.splitext(path)[0]
            self.stems[stem] = path
            if posixpath.basename(stem) in ('index', '__init__'):
                self.stems[posixpath.dirname(stem)] = path
        for path in sorted(self.all, reverse=True):
            for table, name in ((self.ends, path), (self.stem_ends, posixpath.splitext(path)[0])):
                parts = name.split('/')
                for i in range(len(parts)):
                    if i < len(parts) - 1 or path in moving or path in roots:
                        table['/'.join(parts[i:])] = path
            for text in (path, posixpath.basename(path)):
                if TOKEN.fullmatch(text) is None:
                    self.odd[text] = path

    def moves(self, path):
        return any(path == root or path.startswith(root + '/') for root in self.roots)

    def root(self, path):
        return next((r for r in self.roots if path == r or path.startswith(r + '/')), None)

    def exists(self, path, module):
        if path in self.files:
            return path
        if module and (path in self.stems or posixpath.splitext(path)[0] in self.stems):
            return self.stems.get(path) or self.stems[posixpath.splitext(path)[0]]
        return path if path in self.folders else None

    def path(self, text, folder, module=False, gone=True):
        """(moved path, doubt, the folder it was found from) for a path text in a file of folder, or None."""
        if text.startswith(self.top + '/'):
            text = text[len(self.top):]
        text = text.lstrip('@')
        bare, bases = '/' not in text, [folder, *parents(folder)]
        if text.startswith('/'):
            text, bases = text.lstrip('/'), ['']
        word = 'a common word' if not module and re.fullmatch('[A-Za-z]+', text) else ''
        other = None
        for base in bases:
            found = self.exists(posixpath.normpath(posixpath.join(base, text)), module)
            if found and self.moves(found):
                return found, word or (f'{other} fits too' if other else ''), base
            other = other or found
        for base in bases if gone else ():  # not there now, but it would be in a moved folder: an old name, or what a build makes
            found = posixpath.normpath(posixpath.join(base, text))
            if self.moves(found) and not self.moves(base):
                return found, '', base
        end = '/'.join(part for part in text.split('/') if part not in ('', '.', '..', '~'))
        found = self.ends.get(end) or (module and self.stem_ends.get(end))
        if other or not found:
            return None
        if not bare or module:
            return found, THE_END, None
        return found, word or ('other files have this name' if posixpath.basename(found) in self.others else ''), None

    @functools.lru_cache(None)
    def fits(self, pattern, above):
        try:
            rule = re.compile(translate(pattern))
        except re.error:
            return []
        return sorted(place for place in (self.all | self.above if above else self.all) if rule.fullmatch(place))

    def glob(self, text, bases, above=False):
        """The same for a pattern. With above, a folder that holds a moved path counts too: a rule on it covers the path."""
        parts = [part for part in text.split('/') if part not in ('', '.')]
        if len(re.findall(r'\*+', text)) > MAX_STARS:
            self.unresolved.add(text)
            return None
        named = text.startswith('/') or any(part != '..' and not MAGIC.search(part) for part in parts[:-1])
        tries = [(base, posixpath.normpath(posixpath.join(base, *parts)), '' if named else NO_FOLDER) for base in bases]
        if not above:
            tries.append((None, '**/' + '/'.join(parts), THE_END if named else NO_FOLDER))
        for base, pattern, doubt in tries:
            fixed = pattern.split('/')
            fixed = '/'.join(fixed[:next((i for i, part in enumerate(fixed) if MAGIC.search(part)), len(fixed))])
            if fixed and fixed not in self.above and not self.moves(fixed):
                continue  # for speed only: nothing that moves lies there
            found = self.fits(pattern, above)
            if found:
                return found[0] + (f' and {len(found) - 1} more' if found[1:] else ''), doubt, base
            if self.moves(fixed) and not self.moves(base or ''):
                return fixed, '', base
        return None

    def word(self, text, folder, doc):
        """(the bare word, what it says) for one word of a file: a pattern, a path, or a path with a variable in it."""
        key = text, folder, doc
        if key not in self.cache:
            text = text.rstrip('.')
            while text.startswith('[') and (text.endswith(']') or text.count('[') > text.count(']')):
                text = text[1:]  # a list or a link, not the class of a pattern
            text = text.rstrip(']') if text.count(']') > text.count('[') else text
            strong = EMPHASIS.fullmatch(text) if doc else None
            text = strong[2] if strong else text
            text = unquote(text) if '%' in text else text
            # %d in a date like %Y-%m-%d is a day, not a placeholder for a path.
            fixed = VARIABLE.sub(lambda m: m[0] if m[0] == '%d' and DATE.search(text) else '*', text)
            if fixed != text:
                parts = fixed.split('/')
                while parts and '*' in parts[0]:
                    parts.pop(0)
                rest = '/'.join(parts)
                hit = None
                if literal(rest):
                    hit = self.glob(rest, [folder, *parents(folder)]) if '*' in rest else self.path('/' + rest, '')
                hit = hit and (hit[0], AT_RUN_TIME, hit[2])
            elif MAGIC.search(text):
                hit = self.glob(text.lstrip('!'), [folder, *parents(folder)]) if literal(text) else None
            else:
                # A bare name counts for a file and for a path that moves, not for a folder inside: such names are too common.
                hit = self.path(text.lstrip('!'), folder) if '/' in text or text.lstrip('!@') in self.ends else None
            self.cache[key] = text, self.in_front(text, hit)
        return self.cache[key]

    @functools.lru_cache(None)
    def wide(self, word, folder):
        """What a word says inside a rule, where a folder above the moved paths counts too."""
        if word.strip('./') in self.above or (MAGIC.search(word) and literal(word)):
            return self.in_front(word, self.glob(word.lstrip('!'), [folder, *parents(folder)], above=True))
        return None

    def in_front(self, text, hit):
        """The same hit, with a doubt when the text starts with /: code may put a part in front, as in `$(pwd)/src` or ROOT + "/src"."""
        if hit and text.lstrip('!').startswith('/') and not text.startswith(self.top + '/'):
            return hit[0], hit[1] or IN_FRONT, hit[2]
        return hit

    def longest(self, line, start, end):
        """The longest moved path whose text starts at this place, where a path to move stands from start to end."""
        ends = [i for i in range(end, start + self.width + 1) if line[start:i] in self.all and not re.match(r'\w', line[i:i + 1])]
        return line[start:max(ends, default=end)]

    def address(self, url):
        parts = [part for part in unquote(urlsplit(url).path).split('/') if part]
        if any('/'.join(parts[i:]) in self.files - self.all for i in range(len(parts) - 1)):
            return None  # the address of another file of this repository
        for i in range(len(parts)):
            end, last = '/'.join(parts[i:]), i == len(parts) - 1
            if end in self.all and not last:
                return end, '', ''
            found = self.ends.get(end) or self.stem_ends.get(end) or (end if self.moves(end) else None)
            if found and (not last or '.' in end):
                return found, 'may be the address of this path', ''
        return None


def forbids(lines, n, start):
    """Does the text at this place stand under a name such as `deny` or `exclude`, on its line or on the lines it hangs from?"""
    line = lines[n]
    before = line[max(0, start - 2000):start]  # far enough, and a long line stays fast
    before = before[max(before.rfind(']'), before.rfind('}')) + 1:]
    if any(FORBIDS.search(a or b) for a, b in KEY.findall(before)):
        return True

    def depth(line):
        return len(line) - len(line.lstrip())
    limit, item = depth(line), line.lstrip().startswith('- ')
    for line in map(lines.__getitem__, range(n - 1, -1, -1) if limit or item else ()):  # nothing stands above the first column
        here = depth(line)
        if not line.strip() or here > limit or (here == limit and (not item or line.lstrip().startswith('- '))):
            continue
        limit, item = here, False
        opener = OPENER.search(line)
        if opener and FORBIDS.search(opener[1]):
            return True
    return False


def imports(text):
    """(line number, path, its text, is it surely a path) of each import: a quoted path, or a dotted module as a path."""
    def module(name):
        dots = len(name) - len(name.lstrip('.'))
        return '../' * (dots - 1) + name.lstrip('.').replace('.', '/')

    def line(match):
        return text.count('\n', 0, match.start(1))
    for match in QUOTED_IMPORT.finditer(text):
        yield line(match), match[1], match[1], True
    for match in FROM_IMPORT.finditer(text):
        yield line(match), module(match[1]), match[1], True
        for name in re.findall(r'(\w+)(?:[ \t]+as[ \t]+\w+)?', re.sub(r'#.*', '', match[2])):
            yield line(match), posixpath.join(module(match[1]), name), name, False  # a module or a name in one
    for match in PLAIN_IMPORT.finditer(text):
        for name in match[1].split(','):
            if name.strip():
                yield line(match), module(name.split()[0]), name.split()[0], True


def mentions(move, place, inside, text, in_git, records):
    """Yield the mentions in one file. inside is its path from the top, or None when it stands outside the repository."""
    base = posixpath.basename(place)
    folder = posixpath.dirname(inside or '')
    doc = base.endswith(DOC)
    parts = (inside or '').split('/')
    record = any(re.fullmatch(translate(r), inside or '') for r in records) or (doc and any(RECORD.fullmatch(p) for p in parts))
    ignores = IGNORE_FILE.fullmatch(base) or place.endswith('.git/info/exclude')
    lines, seen, listed = text.split('\n'), {}, {}  # listed: {line: [(start, end) of each place that is listed]}

    def found(n, word, hit, spans, start=None, **flags):
        if hit is None:
            return None
        listed.setdefault(n, []).extend(spans)
        key = n, hit[0], together(word, hit)
        if key in seen and (hit[1] or not seen[key]):
            return None  # once per line, but a certain place still shows after a doubtful one
        seen[key] = hit[1]
        if key[2]:
            return 'together'
        if start is not None and not doc:
            flags['rule'] = forbids(lines, n, start)
        return Mention(place, n + 1, word, hit[0], hit[1], in_git, record, *(flags.get(f, False) for f in ('url', 'rule', 'glob', 'module')), doc)

    def together(word, hit):
        """A file and its neighbour in one moved folder keep their relative path. The path from the top changes."""
        root = move.root(inside or '')
        if not root or root != move.root(hit[0]):
            return False
        if hit[2] is not None and move.moves(hit[2]):
            return True
        return (hit[2] is None or inside == root) and not re.search(r'(?<![\w.-])' + re.escape(root) + r'(?![\w-])', word)

    def everywhere(n, word):
        return [match.span() for match in re.finditer(re.escape(word), lines[n])]

    def rules():
        top = '' if base == 'CODEOWNERS' else folder
        for n, line in enumerate(lines):
            if line.strip():
                rule = (line.split()[0] if base in ('CODEOWNERS', '.gitattributes') else line.strip()).lstrip('!')
                hit = move.glob(rule if '/' in rule.rstrip('/') else '**/' + rule, [top], above=True)
                yield found(n, rule, hit, everywhere(n, rule), rule=True)

    def words():
        for n, word, written, sure in imports(text):
            hit = move.path(word.split('?')[0], folder, module=True, gone=sure)
            if hit:
                for start, end in ('""', "''", '<>'):  # read once
                    lines[n] = lines[n].replace(start + word + end, ' ' * (len(word) + 2))
                yield found(n, word, hit, everywhere(n, written), module=True)
        for n, line in enumerate(lines):
            for match in URL.finditer(line):
                try:
                    url = urlsplit(match[0].rstrip('.,'))
                except ValueError:  # no address: its host has characters that no host can have
                    continue
                hit = move.address(match[0].rstrip('.,'))
                yield found(n, f'{url.scheme}://{url.hostname}{url.path}', hit, [match.span()], url=True)
            for name, path in move.odd.items():
                if name in line:
                    start = line.index(name)
                    doubt = IN_FRONT if re.match(r'[\w/]', line[start - 1:start]) else ''
                    yield found(n, name, (path, doubt, ''), everywhere(n, name), start)
                    line = line.replace(name, ' ' * len(name))
            for match in REGEX.finditer(line):
                rule = from_regex(match[1])
                hit = move.glob(rule, ['']) if rule and re.search(r'\w', rule) else None
                yield found(n, match[0], hit, [match.span()], match.start(), glob=True)
            line = REGEX.sub(lambda m: ' ' * len(m[0]), line)
            for match in TOKEN.finditer(line):
                word, hit = move.word(match[0], folder, doc)
                if MAGIC.search(word) and line[match.start() - 1:match.start()] == '\\':
                    continue  # `\s*`, a bit of a regular expression
                if hit is None:
                    hit = None if doc else move.wide(word, folder)
                    if hit is None or not forbids(lines, n, match.start()):
                        continue
                yield found(n, word, hit, [match.span()], match.start(), glob=hit[1] != AT_RUN_TIME and bool(MAGIC.search(word)))

    def marks(line, spans):
        marked = bytearray(len(line))
        for start, end in spans:
            marked[start:end] = b'x' * (end - start)
        return marked

    yield from rules() if ignores else words()
    # The net: the plain text of a moved path in a place that nothing above has listed, whatever stands around it.
    for n, line in enumerate(lines) if move.plain.search(text) else ():
        places = [match.span() for match in move.plain.finditer(line)]
        done = marks(line, listed.get(n, ())) if places else b''
        for start, end in places:
            if not done[start]:
                path = move.longest(line, start, end)
                url, glob = (bool(marks(line, (m.span() for m in form.finditer(line)))[start]) for form in (URL, REGEX))
                longer = re.match(r'[\w/.-]', line[start - 1:start]) or re.match(r'[\w-]', line[start + len(path):][:1])
                yield found(n, path, (path, LONGER if longer else PLAIN, ''), [], None if ignores else start, url=url, glob=glob, rule=ignores)


def walk(path, unread):
    """The files under a folder, without heavy folders and other repositories."""
    def left_out(folder):
        if os.path.basename(folder) in HEAVY or os.path.lexists(os.path.join(folder, '.git')):
            unread.setdefault('folders left out', []).append(folder)
            return True
        return False
    if not os.path.isdir(path) or os.path.islink(path):
        yield path
    elif not left_out(path):
        for folder, dirs, files in os.walk(path):
            dirs[:] = [name for name in sorted(dirs) if not left_out(os.path.join(folder, name))]
            yield from (os.path.join(folder, name) for name in sorted(files))


def read(path, unread):
    """The text of a file (of a link: where it points), or None with a note in unread."""
    why = None
    try:
        if os.path.islink(path):
            return os.readlink(path)
        if not os.path.isfile(path):
            why = 'files that are missing or cannot be read'  # a pipe would block here
        elif os.path.getsize(path) > MAX_BYTES:
            why = 'files over 1 MB'
        else:
            with open(path, 'rb') as fh:
                data = fh.read()
            why = 'binary files' if b'\0' in data else None
    except OSError:
        why = 'files that are missing or cannot be read'
    if why:
        unread.setdefault(why, []).append(path)
        return None
    return data.decode('utf-8', 'replace')


def collect(top, move, tracked, loose, also, records, unread):
    """({title: mentions}, the number left out because both ends move together)"""
    common = os.path.join(top, git(top, 'rev-parse', '--git-common-dir').strip())
    ignored = names(top, 'ls-files', '-z', '-o', '-i', '--exclude-standard', '--directory')
    outside = [os.path.join(top, name) for name in [*loose, *ignored]]
    hooks = os.path.join(common, 'hooks')
    outside += [os.path.join(hooks, name) for name in sorted(os.listdir(hooks) if os.path.isdir(hooks) else []) if not name.endswith('.sample')]
    outside += [path for path in [os.path.join(common, 'info', 'exclude')] if os.path.exists(path)]
    sources = [(os.path.join(top, name), True) for name in tracked]
    sources += [(path, False) for start in outside + also for path in walk(start.rstrip('/'), unread)]
    lists, together, done = {title: [] for title, _, _ in KINDS}, 0, set()
    for path, in_git in sources:
        text = None if path in done else read(path, unread)
        done.add(path)
        if text is None:
            continue
        inside = os.path.relpath(path, top)
        inside = None if inside.startswith(('../', '.git/')) else inside
        for mention in mentions(move, inside or path, inside, text, in_git, records):
            if mention == 'together':
                together += 1
            elif mention:
                for title, _, fits in KINDS:
                    if fits(mention):
                        lists[title].append(mention)
                        break
    return lists, together


def show_mentions(lists, limit):
    for title, notices, _ in KINDS:
        rows, unsure = {}, sum(bool(m.doubt) for m in lists[title])
        for m in lists[title]:
            rows.setdefault((bool(m.doubt), m.place, m.text, m.target, m.doubt), []).append(m.line)
        print(f'\n{title}: {len(lists[title])}' + (f', {unsure} of them not sure' if unsure else '') + f'\n  a break is noticed by: {notices}')
        order = sorted(rows)
        shown = order[:limit] if limit > 0 else order
        for key in shown:
            unsure, place, text, target, doubt = key
            at = ','.join(map(str, rows[key][:8])) + (f' and {len(rows[key]) - 8} more lines' if rows[key][8:] else '')
            print(f'  {"?" if unsure else " "} {place}:{at}  {text}  -> {target}' + (f'  ({doubt})' if unsure else ''))
        if len(shown) < len(order):
            print(f'    {len(order) - len(shown)} more rows not shown: --limit 0 shows all')


def few(items):
    items = list(items)
    return ', '.join(items[:5]) + (f' and {len(items) - 5} more' if items[5:] else '')


def edits(folder, roots):
    """(the changed files under the paths, a word that changes when they do)"""
    rows = names(folder, 'status', '--porcelain', '-z', '--untracked-files=all', '--no-renames', '--', *roots)
    state = hashlib.sha256()
    for row in rows:
        state.update(os.fsencode(row))
        path = os.path.join(folder, row[3:])
        if os.path.isfile(path):
            with open(path, 'rb') as fh:
                state.update(hashlib.sha256(fh.read()).digest())
    return [row[3:] for row in rows], 'edits:' + (state.hexdigest()[:12] if rows else 'none')


def show_others(top, head, roots, first, unread):
    """Branches and worktrees that touch the paths, each with its commit; with first, what changed since that run."""
    touched, apart = {}, set()

    def commits(tip, name):
        if tip not in touched:
            try:  # against the commit both sides share; a renamed file shows both names
                touched[tip] = names(top, 'diff', '--name-only', '-z', '--no-renames', f'{head}...{tip}', '--', *roots)
            except Stop:
                apart.add(tip)
                unread.setdefault('branches and worktrees that share no commit with this one', []).append(name)
                touched[tip] = []
        return touched[tip]

    rows, still = [], {}  # still: {(branch or worktree, name): why it has no row}
    for block in git(top, 'worktree', 'list', '--porcelain').split('\n\n'):
        fields = dict(line.partition(' ')[::2] for line in block.split('\n') if line)
        folder, tip = fields.get('worktree'), fields.get('HEAD')
        if not folder or not tip:
            continue
        here = os.path.realpath(folder) == os.path.realpath(top)
        try:
            changed, state = edits(folder, roots)
        except Stop:
            unread.setdefault('worktrees that are missing or cannot be read', []).append(folder)
            still['worktree', folder] = 'is still registered, but its folder is missing or cannot be read'
            continue
        done = commits(tip, folder)
        if here or changed or done:
            rows.append(('worktree', tip, state, folder, ('this checkout, ' if here else '') + fields.get('branch', 'no branch')
                         .replace('refs/heads/', 'on branch ', 1), changed, done))
        else:
            still['worktree', folder] = APART if tip in apart else QUIET
    for line in git(top, 'for-each-ref', '--format=%(objectname) %(refname) %(symref)', 'refs/heads', 'refs/remotes').splitlines():
        tip, ref, alias = line.split(' ', 2)
        name = ref.split('/', 2)[2]
        if alias:
            continue
        done = commits(tip, name)
        if done:
            rows.append(('branch', tip, 'edits:none', name, 'from a remote, as of the last fetch' if ref.startswith('refs/remotes/') else '', [], done))
        else:
            still['branch', name] = APART if tip in apart else QUIET
    print(f'\nWHO ELSE IS THERE, compared with {head[:12]}')
    left = dict(first or {})
    for what, tip, state, name, note, changed, done in rows:
        old = left.pop((what, name), None)
        news = ''
        if first is not None:
            news = ('new since the first run' if old is None else f'moved on since the first run, from {old[0][:12]}' if old[0] != tip
                    else 'its edits changed since the first run' if old[1] != state else 'as in the first run')
        print(f'  {what:8} {tip}  {state}  {name}' + (f'  | {news}' if news else ''))
        for label, files in ((note, None), ('commits touch', done), ('not committed', changed)):
            if label and (files or files is None):
                print(f'      {label}' + (f': {few(files)}' if files else ''))
    for (what, name), old in left.items():
        print(f'  {what} {name}: was here in the first run, on {old[0][:12]}, and {still.get((what, name), "does not exist any more")}')
    quiet = [what for (what, _), why in still.items() if why == QUIET]
    print(f'  Without a change there: {quiet.count("worktree")} worktrees, {quiet.count("branch")} branches. That does not say that the\n'
          '  paths are unused or that nobody works there. Ask before you move them.')


def show_unread(top, unread, together, move):
    print('\nNOT READ')
    for why, items in unread.items():
        print(f'  {why}: {len(items)} ({few(os.path.relpath(i, top) if i.startswith(top + "/") else i for i in items)})')
    if move.unresolved:
        print(f'  patterns with more than {MAX_STARS} wildcards: {len(move.unresolved)} ({few(sorted(move.unresolved))})')
    if together:
        print(f'  not listed: {together} places where files of one moved folder name each other without the path from the top. They move together.')
    print('''  Paths that code puts together at run time: only the written part is seen. It is marked `?` when it starts with / or has
  a variable in it. The whole path from the top, as in join(ROOT, "src/old"), looks like any other path and is not marked.
  Of smaller parts, as in join("src", "old"), only the end of a moved path is seen, such as the name of a file. Others are missing.
  Regular expressions, except simple ones that start with ^ and the plain text of a moved path. Imports, except quoted
  paths and dotted modules.
  Places that name only a folder above the moved paths, except rules: a script that walks it reads the moved files too.
  A folder inside the moved paths that is named without the folder above it.
  Relative paths in the moved files that lead out of their folder: they break when the depth changes.
  Files in other branches, stashes, open pull requests that were not fetched, other computers, running sessions, and
  everything outside this repository that --also does not name.''')


def earlier(path, heading):
    """{(branch or worktree, name): (commit, state of the edits)} of the output of an earlier run."""
    try:
        with open(path, encoding='utf-8') as fh:
            lines = fh.read().split('\n')
    except (OSError, UnicodeDecodeError) as exc:
        raise Stop(f'--since {path}: {exc}')
    if heading not in lines:
        raise Stop(f'--since {path}: not the output of a run for the same paths')
    return {(m[1], m[4]): (m[2], m[3]) for m in map(SEEN.fullmatch, lines) if m}


def inside(top, path):
    """A path from the top of the repository. An absolute one may lead there through a link, as /tmp does on macOS."""
    path = os.path.normpath(path)
    if os.path.isabs(path):
        path = os.path.relpath(os.path.join(os.path.realpath(os.path.dirname(path)), os.path.basename(path)), top)
    return path.replace(os.sep, '/')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('paths', nargs='+', metavar='PATH', help='a file or folder that will move, from the top of the repository')
    parser.add_argument('--repo', default='.', help='a folder of the repository (default: this one)')
    parser.add_argument('--also', action='append', default=[], metavar='PATH', help='a file or folder outside Git to read too; repeatable')
    parser.add_argument('--records', action='append', default=[], metavar='GLOB', help='files that are old records in this project; repeatable')
    parser.add_argument('--since', metavar='FILE', help='the saved output of an earlier run for the same paths')
    parser.add_argument('--limit', type=int, default=40, help='rows per kind (default 40, 0 for all)')
    args = parser.parse_args(argv)
    try:
        top = git(args.repo, 'rev-parse', '--show-toplevel').rstrip('\n')
        head = git(top, 'rev-parse', '--verify', 'HEAD^{commit}').strip()  # stops here in a repository without a commit
        unread, tracked = {}, []
        for row in names(top, 'ls-files', '-s', '-z'):
            mode, name = row.split(' ', 1)[0], row.split('\t', 1)[1]
            if mode == '160000':
                unread.setdefault('submodules', []).append(name)
            else:
                tracked.append(name)
        loose = names(top, 'ls-files', '-z', '-o', '--exclude-standard')
        roots = sorted({inside(top, path) for path in args.paths})
        for root in roots:
            if root == '.' or root.startswith('..') or not (
                    os.path.lexists(os.path.join(top, root)) or any(t == root or t.startswith(root + '/') for t in tracked)):
                raise Stop(f'{root}: no such file or folder in {top}')
        for path in args.also:
            if not os.path.exists(path):
                raise Stop(f'--also {path}: no such file or folder')
        heading = 'MENTIONS OF ' + ', '.join(roots)
        first = earlier(args.since, heading) if args.since else None
        move = Move(top, roots, [name for name in tracked + loose if not name.endswith('/')])  # a / ends another repository
        lists, together = collect(top, move, tracked, loose, [os.path.abspath(p) for p in args.also], args.records, unread)
        print(heading)
        show_mentions(lists, args.limit)
        show_others(top, head, roots, first, unread)
        show_unread(top, unread, together, move)
    except Stop as exc:
        print(f'path_mentions: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='surrogateescape')  # names print as they are, in any locale
    sys.exit(main())
