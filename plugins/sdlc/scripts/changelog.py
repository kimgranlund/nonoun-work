#!/usr/bin/env python3
"""One changelog file per change, joined at the release (T-1272).

Usage:
  changelog.py add <ticket or slug> --group <group> [--changelog PATH] <text>   write one entry (text `-`: from stdin)
  changelog.py check                                                            list the pending entries, check each file
  changelog.py join <changelog>=<version>... [--date YYYY-MM-DD]                put every pending entry in its version
  changelog.py selftest
  Each command but selftest takes [--root DIR], default the git top level of the current folder.

Opt-in: the line `changelog: fragments` in the project settings. Without it check prints `off` and exits 0, and add and join
refuse. Exit 0 ok, 1 a refusal or a finding (nothing written), 2 usage.

An entry file is changelog.d/<ticket or slug>.md beside the CHANGELOG.md it belongs to, so two branches never edit one
file. It holds `### <group>` headings (Added, Changed, Deprecated, Removed, Fixed, Security) and `- ` bullets; a longer
entry indents its next lines by two spaces. A relative link starts with `../`, as it resolves from the entry file; join
drops that step. add on an existing file adds the entry to it. An entry written straight under Unreleased stays valid.

join takes the version of every changelog that has pending entries (CHANGELOG.md=1.0.83 plugins/x/CHANGELOG.md=0.4.0).
It checks everything before it writes, opens `## [<version>] - <date>` below Unreleased unless that section is there
already, adds the entries under their groups in order of file name (T-9 before T-10), prints each one, and removes the
files. What stands in the changelog keeps its bytes and its place, Unreleased included; join counts the entries still
there. An entry whose text is already in the group is not repeated, so a second run changes nothing.

check fails on a malformed entry file, and on a leftover: a file that was there when the newest version section was
written (in that commit, or now while the section is not committed yet) and was not joined. An entry that a later merge
brings in is pending for the next release. A shallow clone cannot tell the two apart; check says so and skips that rule.

Stdlib only, Python 3.9.
"""
import argparse
import collections
import contextlib
import datetime
import io
import os
import re
import subprocess
import sys
import tempfile
import types

import roots  # same scripts/ dir: the project settings (T-1336)

FOLDER = 'changelog.d'
CHANGELOG = 'CHANGELOG.md'
GROUPS = ('Added', 'Changed', 'Deprecated', 'Removed', 'Fixed', 'Security')
CONFIG_RE = re.compile(r'\s*changelog\s*:\s*([^#]*?)\s*(?:#.*)?')
NAME_RE = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')
VERSION_RE = re.compile(r'\d[0-9A-Za-z.+-]*')
UNRELEASED_RE = re.compile(r'## (\[?)unreleased\]?\s*', re.I)
SECTION_RE = re.compile(r'(## \[?(\d[^\]\s]*)\]?)(?:\s.*)?')
FOOTER_RE = re.compile(r'\s*|\[[^\]]+\]:\s.*')  # a blank line or a link definition
CODE_RE = re.compile(r'(`+[^`]*`+)')
INNER_LINK_RE = re.compile(r'\]\((?!\.\./|[A-Za-z][A-Za-z0-9+.-]*:|#|/)([^)]*)\)')

Entry = collections.namedtuple('Entry', 'group lines')  # lines: the bullet and its continuation lines


class Fail(Exception):
    """A refusal: one message per line on stderr, exit 1, nothing written."""


def git(top, *args):
    return subprocess.run(['git', '-C', top] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          encoding='utf-8', errors='replace')


def read(path):
    with open(path, encoding='utf-8', newline='') as fh:
        return fh.read()


def write(path, text):
    """Replace path whole, keeping its mode; a reader never sees half a file."""
    fd, tmp = tempfile.mkstemp(prefix='.changelog-', dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)
        os.chmod(tmp, os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def enabled(top):
    """True with `changelog: fragments` in <top>/.sdlc/config, False with no such line; any other value refuses."""
    text = roots.read_config(os.path.join(top, '.sdlc'))
    vals = [m.group(1) for m in map(CONFIG_RE.fullmatch, (text or '').splitlines()) if m]
    for v in vals:
        if v != 'fragments':
            raise Fail('.sdlc/config: changelog: %s is not supported; the one value is changelog: fragments' % v)
    return bool(vals)


def place(top):
    return roots.place(os.path.join(top, '.sdlc'))


def need_enabled(top):
    if not enabled(top):
        raise Fail('this repository keeps no changelog.d/ entries; add the line `changelog: fragments` to ' + place(top))


# ---- entry files -------------------------------------------------------------------------------------------

def outside_code(text, fn):
    """text with fn applied outside its inline code spans."""
    return ''.join(p if i % 2 else fn(p) for i, p in enumerate(CODE_RE.split(text)))


def parse_entries(text):
    """([Entry] in file order, [problem]) of an entry file's text."""
    entries, bad, group, open_, filled = [], [], None, False, True
    for n, line in enumerate(text.replace('\r\n', '\n').split('\n'), 1):
        line = line.rstrip()
        if line.startswith('### '):
            if not filled:
                bad.append('group %s has no entry' % group)
            group, open_, filled = line[4:].strip(), False, False
            if group not in GROUPS:
                bad.append('line %d: unknown group %s; use one of %s' % (n, group, ', '.join(GROUPS)))
        elif line == '-' or line.startswith('- '):
            open_ = filled = True
            if group is None:
                bad.append('line %d: an entry before its `### <group>` heading' % n)
            if not line[1:].strip():
                bad.append('line %d: an entry with no text' % n)
            entries.append(Entry(group, [line]))
        elif not line:
            if open_:
                entries[-1].lines.append('')
        elif open_ and line.startswith('  '):
            entries[-1].lines.append(line)
        else:
            bad.append('line %d: text outside an entry (`- text`, next lines indented by two spaces): %s' % (n, line[:60]))
    if not filled:
        bad.append('group %s has no entry' % group)
    if not entries and not bad:
        bad.append('no entry in the file')
    for e in entries:
        while not e.lines[-1]:
            e.lines.pop()
        outside_code('\n'.join(e.lines), lambda s: bad.extend(
            'link %s: start it with ../, it resolves from the entry file' % t for t in INNER_LINK_RE.findall(s)) or s)
    return entries, bad


def render(entries):
    """The text of an entry file: the groups in their fixed order, the entries of each in the order given."""
    parts = []
    for g in GROUPS:
        lines = [line for e in entries if e.group == g for line in e.lines]
        if lines:
            parts.append('### %s\n\n%s\n' % (g, '\n'.join(lines)))
    return '\n'.join(parts)


def order_key(rel):
    """File names in number order: T-9 before T-10; the name itself settles T-01 against T-1."""
    name = os.path.basename(rel)
    return [int(p) if i % 2 else p for i, p in enumerate(re.split(r'(\d+)', name))], name


def pending(top):
    """{changelog path: [entry file path]} of the tracked and untracked files in every changelog.d/, in join order."""
    r = git(top, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', ':(glob)**/%s/**' % FOLDER)
    if r.returncode:
        raise Fail('not a git repository: %s' % top)
    found = {}
    for rel in sorted(set(p for p in r.stdout.split('\0') if p)):
        if not os.path.lexists(os.path.join(top, rel)) or os.path.basename(rel) == '.gitkeep':
            continue
        parts = rel.split('/')
        home = '/'.join(parts[:parts.index(FOLDER)] + [CHANGELOG])
        found.setdefault(home, []).append(rel)
    return {home: sorted(rels, key=order_key) for home, rels in sorted(found.items())}


def load(top, rel):
    """([Entry], [problem]) of one entry file, each problem naming it."""
    path, name = os.path.join(top, rel), os.path.basename(rel)
    if (os.path.basename(os.path.dirname(rel)) != FOLDER or not name.endswith('.md') or not NAME_RE.fullmatch(name)
            or os.path.islink(path) or not os.path.isfile(path)):
        return [], ['%s: not an entry file; %s/ holds only <ticket or slug>.md files' % (rel, FOLDER)]
    try:
        entries, bad = parse_entries(read(path))
    except UnicodeDecodeError:
        return [], ['%s: not UTF-8 text' % rel]
    return entries, ['%s: %s' % (rel, b) for b in bad]


# ---- the changelog -----------------------------------------------------------------------------------------

def headings(lines, mark):
    """The indexes of the lines that start with mark, outside fenced blocks."""
    out, fence = [], None
    for i, line in enumerate(lines):
        m = re.match(r' {0,3}(```+|~~~+)', line)
        if m and fence is None:
            fence = m.group(1)
        elif m and m.group(1).startswith(fence) and not line.strip().strip(fence[0]):
            fence = None
        elif fence is None and line.startswith(mark):
            out.append(i)
    return out


def section_end(lines, start):
    """The index after the last content line of the `## ` section at start: no trailing blanks or link definitions."""
    end = next((i for i in headings(lines, '## ') if i > start), len(lines))
    while end > start + 1 and FOOTER_RE.fullmatch(lines[end - 1].rstrip()):
        end -= 1
    return end


def unreleased(lines, rel):
    """The index of the one Unreleased heading; refuses with none or several."""
    at = [i for i in headings(lines, '## ') if UNRELEASED_RE.fullmatch(lines[i].rstrip())]
    if len(at) != 1:
        raise Fail('%s: %s `## [Unreleased]` section; it needs exactly one' % (rel, 'no' if not at else 'more than one'))
    return at[0]


def newest(lines):
    """(heading up to the version, version, index) of the first version section, or None."""
    for i in headings(lines, '## '):
        m = SECTION_RE.fullmatch(lines[i].rstrip())
        if m:
            return m.group(1), m.group(2), i
    return None


def changelog_lines(top, rel):
    """The lines of a changelog with an Unreleased section; refuses without the file or the section."""
    path = os.path.join(top, rel)
    if not os.path.isfile(path):
        raise Fail('%s: no such changelog' % rel)
    lines = read(path).split('\n')
    unreleased(lines, rel)
    return lines


def groups_of(lines, start):
    """[(name, index of the heading, index after its last content line)] of the section at start."""
    end = section_end(lines, start)
    at = [i for i in headings(lines, '### ') if start < i < end]
    out = []
    for i, nxt in zip(at, at[1:] + [end]):
        while nxt > i + 1 and not lines[nxt - 1].strip():
            nxt -= 1
        out.append((lines[i][4:].strip(), i, nxt))
    return out


def standing(lines, start, group=None):
    """The entries (their text) that stand in the section at start, in every group or in one."""
    out = []
    for name, i, end in groups_of(lines, start):
        if group in (None, name):
            for line in lines[i + 1:end]:
                line = line.rstrip()
                if line.startswith('- '):
                    out.append(line)
                elif out and line:
                    out[-1] += '\n' + line
    return out


def insert(lines, entries, version, date, rel):
    """lines with entries under their groups in the version's section, and the entries that were not there yet."""
    eol = '\r' if lines[unreleased(lines, rel)].endswith('\r') else ''
    lines, added = list(lines), []
    top = newest(lines)
    if top is None or top[1] != version:
        for i in headings(lines, '## '):
            m = SECTION_RE.fullmatch(lines[i].rstrip())
            if m and m.group(2) == version:
                raise Fail('%s: %s is not the newest version section (%s is)' % (rel, version, top[1]))
        u = unreleased(lines, rel)
        bracket = UNRELEASED_RE.fullmatch(lines[u].rstrip()).group(1)
        head = '## %s%s%s - %s' % (bracket, version, ']' if bracket else '', date)
        end = section_end(lines, u)
        lines[end:end] = [eol, head + eol]
        if newest(lines)[1] != version:
            raise Fail('%s: Unreleased stands below a version section; move it to the top' % rel)
    for e in entries:
        start = newest(lines)[2]
        text = '\n'.join(line for line in e.lines if line)
        if text in standing(lines, start, e.group):
            continue
        added.append(e)
        body = [line + eol for line in e.lines]
        groups = groups_of(lines, start)
        same = [g for g in groups if g[0] == e.group]
        if same:
            _, at, end = same[0]
            lines[end:end] = ([eol] if end == at + 1 else []) + body
            continue
        rank = GROUPS.index(e.group)
        later = [at for name, at, _ in groups if name in GROUPS and GROUPS.index(name) > rank]
        new = ['### ' + e.group + eol, eol] + body
        if later:
            lines[later[0]:later[0]] = new + [eol]
        else:
            end = section_end(lines, start)
            lines[end:end] = [eol] + new
    if lines[-1].strip():
        lines.append('')
    return lines, added


# ---- commands ----------------------------------------------------------------------------------------------

def first_line(e):
    line = e.lines[0][2:]
    return '%s: %s' % (e.group, line if len(line) <= 100 else line[:97] + '...')


def add(top, name, group, text, home=CHANGELOG):
    need_enabled(top)
    name = name[:-3] if name.endswith('.md') else name
    home = os.path.relpath(os.path.join(top, home), top).replace(os.sep, '/')
    if not NAME_RE.fullmatch(name):
        raise Fail('%r is not a ticket or slug; use letters, digits, dot, dash and underscore' % name)
    if os.path.basename(home) != CHANGELOG or home.startswith('../'):
        raise Fail('%s: not a %s of this repository' % (home, CHANGELOG))
    changelog_lines(top, home)
    lines = [line.rstrip() for line in text.strip().splitlines()]
    if lines and lines[0].startswith('- '):
        lines = [lines[0][2:]] + [line[2:] if line.startswith('  ') else line for line in lines[1:]]
    entry = '\n'.join(['- ' + (lines[0].strip() if lines else '')] + ['  ' + line if line else '' for line in lines[1:]])
    new, bad = parse_entries('### %s\n\n%s\n' % (group, entry))
    if bad:
        raise Fail('\n'.join(bad))
    rel = '/'.join(home.split('/')[:-1] + [FOLDER, name + '.md'])
    path = os.path.join(top, rel)
    old = []
    if os.path.lexists(path):
        old, bad = load(top, rel)
        if bad:
            raise Fail('\n'.join(bad))
    if new[0] in old:
        return ['unchanged %s: the entry is there' % rel]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write(path, render(old + new))
    return ['wrote %s (%s)' % (rel, group)]


def leftovers(top, home, rels):
    """({entry file} that the newest version section should have taken, the version, a note or None). See the docstring."""
    top_section = newest(changelog_lines(top, home))
    before = git(top, 'show', 'HEAD:' + home)
    if top_section is None or before.returncode:  # no release yet, or a changelog that no commit holds
        return set(), None, None
    mark, version, _ = top_section
    was = newest(before.stdout.split('\n'))
    if was is None or was[1] != version:
        return set(rels), version, None  # the release is being written: join has not run, or ran before this file
    if git(top, 'rev-parse', '--is-shallow-repository').stdout.strip() == 'true':
        return set(), version, 'note: shallow clone, leftover entries of %s are not checked' % home
    release = git(top, 'log', '-1', '--format=%H', '-S' + mark, '--', home).stdout.strip()
    held = set(git(top, 'ls-tree', '-r', '-z', '--name-only', release, '--', *rels).stdout.split('\0'))
    return {r for r in rels if r in held and not git(
        top, 'log', '-1', '--format=%H', '--diff-filter=D', release + '..HEAD', '--', r).stdout.strip()}, version, None


def check(top):
    """([line to print], [problem])."""
    if not enabled(top):
        return ['changelog: off (no `changelog: fragments` line in %s)' % place(top)], []
    out, bad, count = [], [], 0
    for home, rels in pending(top).items():
        try:
            left, version, note = leftovers(top, home, rels)
        except Fail as e:
            bad.append(str(e))
            left, version, note = set(), None, None
        out += [note] if note else []
        for rel in rels:
            entries, problems = load(top, rel)
            bad += problems
            count += len(entries)
            if rel in left:
                bad.append('%s: left over from %s; join it, or when that version is out move its text under Unreleased '
                           'in %s' % (rel, version, home))
            out += ['pending %s: %s' % (rel, first_line(e)) for e in entries]
    return out + ['changelog: %d pending entries' % count], bad


def joined_text(e):
    """The entry as it stands in the changelog: a relative link drops the step out of changelog.d/."""
    return Entry(e.group, outside_code('\n'.join(e.lines), lambda s: s.replace('](../', '](')).split('\n'))


def join(top, versions, date):
    """Join every pending entry; versions is {changelog path: version}. Everything is checked before the first write."""
    need_enabled(top)
    found, bad, plan, out = pending(top), [], [], []
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
        bad.append('--date %s is not YYYY-MM-DD' % date)
    for home, version in versions.items():
        if not VERSION_RE.fullmatch(version):
            bad.append('%s=%s: not a version' % (home, version))
    bad += ['%s has pending entries and no version; add %s=<version>' % (h, h) for h in found if h not in versions]
    for home in versions:
        entries = []
        for rel in found.get(home, []):
            got, problems = load(top, rel)
            bad += problems
            entries += [(rel, joined_text(e)) for e in got]
        try:
            lines = changelog_lines(top, home)
            if entries and not bad:
                new, added = insert(lines, [e for _, e in entries], versions[home], date, home)
                plan.append((home, '\n'.join(lines), '\n'.join(new)))
                for rel, e in entries:
                    there = not any(e is a for a in added)
                    out.append('%s %s -> %s %s, %s' % ('already in place' if there else 'joined', rel, home,
                                                       versions[home], first_line(e)))
            elif not entries:
                out.append('nothing to join for %s' % home)
            count = len(standing(lines, unreleased(lines, home)))
            if count:
                out.append('note: entries under Unreleased in %s: %d, left there' % (home, count))
        except Fail as e:
            bad.append(str(e))
    if bad:
        raise Fail('\n'.join(bad))
    files = [(rel, read(os.path.join(top, rel))) for home in versions for rel in found.get(home, [])]
    try:
        for home, _, new in plan:
            write(os.path.join(top, home), new)
        for rel, _ in files:
            os.unlink(os.path.join(top, rel))
    except BaseException:
        for rel, text in [(home, old) for home, old, _ in plan] + files:
            path = os.path.join(top, rel)
            if not os.path.exists(path) or read(path) != text:
                write(path, text)
        raise
    for rel in {os.path.dirname(rel) for rel, _ in files}:
        if not os.listdir(os.path.join(top, rel)):
            os.rmdir(os.path.join(top, rel))
    return out


# ---- selftest ----------------------------------------------------------------------------------------------

BASE = '# Changelog\n\n## [Unreleased]\n\n### Fixed\n\n- standing entry\n\n## [1.0.0] - 2026-01-01\n\n### Maintenance\n\n- old\n'


class Repo:
    """A throwaway repository that opted in, with BASE as its changelog."""

    def __init__(self, tmp, m, config='changelog: fragments\n', base=BASE):
        self.top, self.m = os.path.realpath(tempfile.mkdtemp(dir=tmp)), m
        self.git('init', '-q', '-b', 'main')
        self.put('.sdlc/config', config)
        self.put('CHANGELOG.md', base)
        self.commit('base')

    def git(self, *args, ok=True):
        env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t',
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        r = subprocess.run(['git', '-C', self.top] + list(args), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if ok and r.returncode:
            raise RuntimeError('git %s: %s' % (args, r.stdout.decode()))
        return r.returncode

    def commit(self, msg):
        self.git('add', '-A')
        self.git('commit', '-qm', msg)

    def put(self, rel, text):
        path = os.path.join(self.top, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            fh.write(text)

    def text(self, rel='CHANGELOG.md'):
        return self.m.read(os.path.join(self.top, rel))

    def tree(self):
        """{path: text} of the working tree."""
        out = {}
        for base, dirs, files in os.walk(self.top):
            dirs[:] = [d for d in dirs if d != '.git']
            out.update({os.path.relpath(os.path.join(base, f), self.top): self.text(os.path.join(base, f)) for f in files})
        return out

    def add(self, name, group='Added', text='x', **kw):
        return self.m.add(self.top, name, group, text, **kw)

    def join(self, version='1.1.0', **more):
        return self.m.join(self.top, dict({'CHANGELOG.md': version}, **more), '2026-02-02')

    def bad(self):
        return '\n'.join(self.m.check(self.top)[1])

    def refuses(self, fn, want):
        """fn refuses with want in its message and the tree keeps every byte."""
        before = self.tree()
        try:
            fn()
        except self.m.Fail as e:
            assert want in str(e), 'refused with another message: %s' % e
            assert self.tree() == before, 'the refusal changed the tree'
            return
        raise AssertionError('not refused (%s)' % want)


def case_opt_in(tmp, m):
    r = Repo(tmp, m, config='work_root: docs/work\n')
    r.put('changelog.d/broken.md', 'broken\n')
    r.refuses(lambda: r.add('T-1'), 'changelog: fragments')
    r.refuses(r.join, 'changelog: fragments')
    assert m.check(r.top)[1] == [], 'check finds something in a repository that did not opt in'


def case_config_value(tmp, m):
    r = Repo(tmp, m, config='changelog: files\n')
    r.refuses(lambda: r.add('T-1'), 'changelog: files is not supported')


def case_add(tmp, m):
    r = Repo(tmp, m)
    r.add('T-7', 'Fixed', 'one\ntwo')
    r.add('T-7.md', 'Added', '- three')
    assert r.text('changelog.d/T-7.md') == '### Added\n\n- three\n\n### Fixed\n\n- one\n  two\n', r.text('changelog.d/T-7.md')
    before = r.tree()
    assert 'unchanged' in r.add('T-7', 'Added', 'three')[0] and r.tree() == before, 'a repeated add wrote'
    lines, bad = m.check(r.top)
    assert not bad and any('T-7.md: Fixed: one' in x for x in lines), (lines, bad)


def case_name(tmp, m):
    r = Repo(tmp, m)
    r.refuses(lambda: r.add('../T-1'), 'not a ticket or slug')


def case_unknown_group(tmp, m):
    r = Repo(tmp, m)
    r.refuses(lambda: r.add('T-1', 'Improved'), 'unknown group Improved')


def case_unknown_group_file(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Improved\n\n- x\n')
    assert 'unknown group Improved' in r.bad(), r.bad()
    r.refuses(r.join, 'unknown group Improved')


def case_empty_text(tmp, m):
    r = Repo(tmp, m)
    r.refuses(lambda: r.add('T-1', text='  \n'), 'no text')
    r.put('changelog.d/T-1.md', '### Added\n\n-\n')
    r.refuses(r.join, 'no text')


def case_empty_group(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n### Fixed\n\n- x\n')
    r.refuses(r.join, 'group Added has no entry')
    r.put('changelog.d/T-1.md', '### Fixed\n\n- x\n\n### Removed\n')
    r.refuses(r.join, 'group Removed has no entry')


def case_empty_file(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '\n')
    r.refuses(r.join, 'no entry in the file')


def case_stray_text(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n- x\n<<<<<<< HEAD\n')
    r.refuses(r.join, 'text outside an entry')


def case_no_group(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '- x\n')
    r.refuses(r.join, 'before its')


def case_foreign_file(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.put('changelog.d/notes.txt', 'x\n')
    r.refuses(r.join, 'notes.txt: not an entry file')


def case_links(tmp, m):
    r = Repo(tmp, m)
    r.refuses(lambda: r.add('T-1', text='see [a](docs/a.md)'), 'start it with ../')
    r.add('T-1', text='see [a](../docs/a.md), [w](https://x.y/z) and `[c](../d)`')
    r.join()
    assert '- see [a](docs/a.md), [w](https://x.y/z) and `[c](../d)`\n' in r.text(), r.text()


def case_no_unreleased(tmp, m):
    r = Repo(tmp, m, base='# Changelog\n\n```\n## [Unreleased]\n```\n\n## [1.0.0]\n')
    r.refuses(lambda: r.add('T-1'), 'no `## [Unreleased]`')
    r.put('changelog.d/T-1.md', '### Added\n\n- x\n')
    r.refuses(r.join, 'no `## [Unreleased]`')
    assert 'no `## [Unreleased]`' in r.bad(), r.bad()


def case_join(tmp, m):
    r = Repo(tmp, m)
    for name, group, text in (('T-10', 'Added', 'ten'), ('T-9', 'Added', 'nine'), ('b-slug', 'Fixed', 'slug\nmore'),
                              ('T-9', 'Security', 'safe')):
        r.add(name, group, text)
    out = r.join()
    want = BASE.replace('## [1.0.0]', '## [1.1.0] - 2026-02-02\n\n### Added\n\n- nine\n- ten\n\n### Fixed\n\n- slug\n  more\n\n'
                        '### Security\n\n- safe\n\n## [1.0.0]')
    assert r.text() == want, r.text()
    assert not os.path.exists(os.path.join(r.top, 'changelog.d')), 'the joined files are still there'
    assert sum(x.startswith('joined ') for x in out) == 4 and any('under Unreleased in CHANGELOG.md: 1' in x for x in out), out
    before = r.tree()
    r.join()
    assert r.tree() == before, 'a second join changed the tree'


def case_join_into_section(tmp, m):
    base = BASE.replace('## [1.0.0]', '## [1.1.0] - 2026-01-31\n\nReport: x\n\n### Changed\n\n- c\n\n### Upgrade\n\n- u\n\n## [1.0.0]')
    r = Repo(tmp, m, base=base)
    r.add('T-1', 'Changed', 'c2')
    r.add('T-1', 'Added', 'a')
    r.add('T-1', 'Fixed', 'f')
    r.join()
    want = base.replace('### Changed\n\n- c\n', '### Added\n\n- a\n\n### Changed\n\n- c\n- c2\n').replace(
        '- u\n', '- u\n\n### Fixed\n\n- f\n')
    assert r.text() == want, r.text()


def case_repeat_after_crash(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1', text='once\n\nsecond part')
    held = r.text('changelog.d/T-1.md')
    r.join()
    before = r.text()
    r.put('changelog.d/T-1.md', held)  # the changelog was written, the entry file was not removed
    assert 'already in place' in r.join()[0] and r.text() == before, r.text()


def case_rollback(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.add('T-2')
    before, real = r.tree(), os.unlink

    def unlink(path, *a, **kw):
        if str(path).endswith('T-2.md'):
            raise OSError('planted')
        return real(path, *a, **kw)
    os.unlink = unlink
    try:
        r.join()
        raise AssertionError('the planted error did not surface')
    except OSError:
        pass
    finally:
        os.unlink = real
    assert r.tree() == before, 'a failed join left a half-joined tree'


def case_failed_write(tmp, m):
    """The new text cannot be put in place: join says so, and leaves the tree and no temporary file."""
    r = Repo(tmp, m)
    r.add('T-1')
    before, real = r.tree(), os.replace

    def replace(src, dst, *a, **kw):
        if str(dst).endswith('CHANGELOG.md'):
            raise OSError('planted')
        return real(src, dst, *a, **kw)
    os.replace = replace
    try:
        r.join()
        raise AssertionError('the planted error did not surface')
    except OSError:
        pass
    finally:
        os.replace = real
    assert r.tree() == before, 'a failed write changed the tree'


def case_folder_in_place(tmp, m):
    r = Repo(tmp, m)
    os.makedirs(os.path.join(r.top, 'changelog.d/T-1.md'))
    r.refuses(lambda: r.add('T-1'), 'T-1.md: not an entry file')


def case_old_version(tmp, m):
    r = Repo(tmp, m, base=BASE + '\n## [0.9.0] - 2025-12-01\n')
    r.add('T-1')
    r.refuses(lambda: r.join('0.9.0'), 'not the newest version section')
    r.refuses(lambda: r.join('next'), 'not a version')


def case_unreleased_first(tmp, m):
    r = Repo(tmp, m, base='# C\n\n## [1.0.0]\n\n## [Unreleased]\n')
    r.add('T-1')
    r.refuses(r.join, 'Unreleased stands below a version section')


def case_every_changelog(tmp, m):
    r = Repo(tmp, m)
    r.put('plugins/p/CHANGELOG.md', '# P\n\n## [Unreleased]\n')
    r.add('T-1', text='root')
    r.add('T-1', text='plugin', home='plugins/p/CHANGELOG.md')
    r.refuses(r.join, 'plugins/p/CHANGELOG.md has pending entries and no version')
    r.join(**{'plugins/p/CHANGELOG.md': '0.2.0'})
    assert r.text('plugins/p/CHANGELOG.md') == '# P\n\n## [Unreleased]\n\n## [0.2.0] - 2026-02-02\n\n### Added\n\n- plugin\n', \
        r.text('plugins/p/CHANGELOG.md')


def case_bytes(tmp, m):
    foot = '\n[Unreleased]: https://x.y/compare\n'
    r = Repo(tmp, m, base='# C\n\n## [Unreleased]\n' + foot)
    r.add('T-1')
    r.join()
    assert r.text() == '# C\n\n## [Unreleased]\n\n## [1.1.0] - 2026-02-02\n\n### Added\n\n- x\n' + foot, r.text()
    r = Repo(tmp, m, base=BASE.replace('\n', '\r\n'))
    r.add('T-1')
    r.join()
    assert '\n' not in r.text().replace('\r\n', ''), 'a CRLF changelog got mixed line ends'


def case_merge(tmp, m):
    """Criterion 3: two branches, either order; the control edits CHANGELOG.md on both and conflicts."""
    results = []
    for order in (('a', 'b'), ('b', 'a')):
        r = Repo(tmp, m)
        for branch in 'ab':
            r.git('checkout', '-qb', branch, 'main')
            r.add('T-' + branch, text='entry ' + branch)
            r.commit(branch)
        r.git('checkout', '-q', 'main')
        for branch in order:
            assert r.git('merge', '-q', '--no-edit', branch, ok=False) == 0, 'merge of %s conflicts' % branch
        r.join()
        results.append(r.text())
    assert results[0] == results[1] and '- entry a\n- entry b\n' in results[0], results
    r = Repo(tmp, m)
    for branch in 'ab':
        r.git('checkout', '-qb', branch, 'main')
        r.put('CHANGELOG.md', BASE.replace('- standing entry\n', '- standing entry\n- entry %s\n' % branch))
        r.commit(branch)
    assert r.git('merge', '-q', '--no-edit', 'a', ok=False) != 0, 'control: two edits of CHANGELOG.md merged cleanly'


def case_leftover_uncommitted(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.commit('entry')
    assert r.bad() == '', r.bad()
    r.put('CHANGELOG.md', BASE.replace('## [1.0.0]', '## [1.1.0] - 2026-02-02\n\n## [1.0.0]'))
    assert 'T-1.md: left over from 1.1.0' in r.bad(), r.bad()
    r.join()
    assert r.bad() == '', r.bad()


def case_leftover_committed(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.put('CHANGELOG.md', BASE.replace('## [1.0.0]', '## [1.1.0] - 2026-02-02\n\n## [1.0.0]'))
    r.commit('release that joined nothing')
    r.put('other', 'x')
    r.commit('later')
    assert 'T-1.md: left over from 1.1.0' in r.bad(), r.bad()


def release_with_late_lane(tmp, m):
    """A repository whose lane opened before the release and lands after it."""
    r = Repo(tmp, m)
    r.git('checkout', '-qb', 'lane')
    r.add('T-2')
    r.commit('lane')
    r.git('checkout', '-q', 'main')
    r.add('T-1')
    r.commit('entry')
    r.join()
    r.commit('release')
    r.git('merge', '-q', '--no-edit', 'lane')
    return r


def case_late_lane(tmp, m):
    r = release_with_late_lane(tmp, m)
    lines, bad = m.check(r.top)
    assert not bad and any('T-2.md' in x for x in lines), (lines, bad)


def case_same_name_again(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.put('CHANGELOG.md', BASE.replace('## [1.0.0]', '## [1.1.0] - 2026-02-02\n\n## [1.0.0]'))
    r.commit('release section')
    r.join()
    r.commit('joined')
    r.add('T-1', text='a second change of the ticket')
    r.commit('next')
    assert r.bad() == '', r.bad()


def case_shallow(tmp, m):
    r = release_with_late_lane(tmp, m)
    clone = os.path.join(r.top, 'clone')
    r.git('clone', '-q', '--depth', '1', 'file://' + r.top, clone)
    lines, bad = m.check(clone)
    assert not bad and any('shallow clone' in x for x in lines), (lines, bad)


def case_foreign_home(tmp, m):
    r = Repo(tmp, m)
    r.put('docs/notes.md', BASE)
    r.refuses(lambda: r.add('T-1', home='docs/notes.md'), 'docs/notes.md: not a CHANGELOG.md of this repository')


def case_outside_home(tmp, m):
    r = Repo(tmp, m)
    r.put('../CHANGELOG.md', BASE)
    for home in ('../CHANGELOG.md', os.path.join(os.path.dirname(r.top), 'CHANGELOG.md')):
        r.refuses(lambda: r.add('T-1', home=home), '../CHANGELOG.md: not a CHANGELOG.md of this repository')


def case_missing_changelog(tmp, m):
    r = Repo(tmp, m)
    r.refuses(lambda: r.add('T-1', home='plugins/p/CHANGELOG.md'), 'plugins/p/CHANGELOG.md: no such changelog')
    r.put('plugins/p/changelog.d/T-1.md', '### Added\n\n- x\n')
    r.refuses(lambda: r.join(**{'plugins/p/CHANGELOG.md': '0.2.0'}), 'plugins/p/CHANGELOG.md: no such changelog')


def case_two_unreleased(tmp, m):
    r = Repo(tmp, m, base=BASE + '\n## [Unreleased]\n')
    r.refuses(lambda: r.add('T-1'), 'more than one `## [Unreleased]`')
    r.put('changelog.d/T-1.md', '### Added\n\n- x\n')
    r.refuses(r.join, 'more than one `## [Unreleased]`')


def case_subfolder(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/sub/T-1.md', '### Added\n\n- x\n')
    r.refuses(r.join, 'changelog.d/sub/T-1.md: not an entry file')


def case_symlink(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n- x\n')
    os.symlink('T-1.md', os.path.join(r.top, 'changelog.d/T-2.md'))
    r.refuses(r.join, 'T-2.md: not an entry file')


def case_not_text(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '')
    with open(os.path.join(r.top, 'changelog.d/T-1.md'), 'wb') as fh:
        fh.write(b'### Added\n\n- \xff\n')
    assert 'T-1.md: not UTF-8 text' in r.bad(), r.bad()


def case_gitkeep(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/.gitkeep', '')
    r.add('T-1')
    assert r.bad() == '', r.bad()
    r.join()
    assert os.listdir(os.path.join(r.top, 'changelog.d')) == ['.gitkeep'], 'join removed .gitkeep or left the entry'


def case_date(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    r.refuses(lambda: m.join(r.top, {'CHANGELOG.md': '1.1.0'}, 'today'), '--date today is not YYYY-MM-DD')


def case_join_arguments(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1')
    before = r.tree()
    for versions, want in ((['CHANGELOG.md'], 'takes <changelog>=<version>'),
                           (['CHANGELOG.md=1.1.0', './CHANGELOG.md=1.2.0'], 'is named twice')):
        err, code = io.StringIO(), None
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            try:
                m.main(['join'] + versions + ['--root', r.top])
            except SystemExit as e:
                code = e.code
        assert code == 2 and want in err.getvalue() and r.tree() == before, (code, err.getvalue())


def case_no_config(tmp, m):
    r = Repo(tmp, m)
    os.unlink(os.path.join(r.top, '.sdlc/config'))
    assert m.check(r.top) == (['changelog: off (no `changelog: fragments` line in .sdlc/config)'], []), m.check(r.top)
    r.refuses(lambda: r.add('T-1'), 'changelog: fragments')
    r.refuses(r.join, 'changelog: fragments')


def case_add_to_broken_file(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n- x\nby hand\n')
    r.refuses(lambda: r.add('T-1', text='y'), 'T-1.md: line 4: text outside an entry')


def case_file_name(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/my notes.md', '### Added\n\n- x\n')
    assert 'my notes.md: not an entry file' in r.bad(), r.bad()
    r.refuses(r.join, 'my notes.md: not an entry file')


def case_ignored_file(tmp, m):
    r = Repo(tmp, m)
    r.put('.gitignore', '*.swp\n')
    r.put('changelog.d/.T-1.md.swp', 'x')
    assert m.check(r.top) == (['changelog: 0 pending entries'], []), m.check(r.top)


def case_new_changelog(tmp, m):
    """A changelog that no commit holds has no release that could have left a file; one with no version neither."""
    r = Repo(tmp, m)
    r.put('plugins/p/CHANGELOG.md', BASE)
    r.add('T-1', home='plugins/p/CHANGELOG.md')
    assert r.bad() == '', r.bad()
    r.put('plugins/p/CHANGELOG.md', '# P\n\n## [Unreleased]\n')
    r.commit('no version yet')
    assert r.bad() == '', r.bad()


def case_first_release(tmp, m):
    r = Repo(tmp, m, base='# C\n\n## [Unreleased]\n')
    r.add('T-1')
    r.commit('entry')
    r.put('CHANGELOG.md', '# C\n\n## [Unreleased]\n\n## [0.1.0] - 2026-02-02\n')
    assert 'T-1.md: left over from 0.1.0' in r.bad(), r.bad()


def case_plain_headings(tmp, m):
    """Headings without brackets, an empty group, and no line end at the end of the file."""
    r = Repo(tmp, m, base='# C\n\n## Unreleased')
    r.add('T-1')
    r.join()
    want = '# C\n\n## Unreleased\n\n## 1.1.0 - 2026-02-02\n\n### Added\n\n- x\n'
    assert r.text() == want, r.text()
    r.put('CHANGELOG.md', want.replace('\n- x\n', ''))
    r.add('T-1')
    r.join()
    assert r.text() == want, r.text()


def case_same_text_in_another_group(tmp, m):
    r = Repo(tmp, m, base=BASE.replace('## [1.0.0]', '## [1.1.0]\n\n### Fixed\n\n- x\n\n## [1.0.0]'))
    r.add('T-1', 'Added', 'x')
    assert r.join()[0].startswith('joined ') and '### Added\n\n- x\n' in r.text(), r.text()


def case_fences(tmp, m):
    """A shorter fence, another kind of fence or a fence line with text does not end a fenced block."""
    for inner in ('```', '~~~~', '```` text'):
        r = Repo(tmp, m, base='# C\n\n````\n%s\n## [Unreleased]\n````\n\n## [Unreleased]\n' % inner)
        r.add('T-1')
        r.join()
        assert r.text().endswith('````\n\n## [Unreleased]\n\n## [1.1.0] - 2026-02-02\n\n### Added\n\n- x\n'), r.text()


def case_text_given_as_a_bullet(tmp, m):
    r = Repo(tmp, m)
    r.add('T-1', text='- one\n  two\n\nthree')
    assert r.text('changelog.d/T-1.md') == '### Added\n\n- one\n  two\n\n  three\n', r.text('changelog.d/T-1.md')


def case_blank_lines(tmp, m):
    """A blank line before the first entry belongs to no entry."""
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n- one\n\n### Fixed\n\n- two\n')
    entries, bad = m.load(r.top, 'changelog.d/T-1.md')
    assert not bad and [e.lines for e in entries] == [['- one'], ['- two']], (entries, bad)


def case_indented_before_entry(tmp, m):
    r = Repo(tmp, m)
    r.put('changelog.d/T-1.md', '### Added\n\n  indented\n- x\n')
    assert 'T-1.md: line 3: text outside an entry' in r.bad(), r.bad()


def case_prose_in_a_group(tmp, m):
    """A sentence above the entries of a standing group is no entry and stays."""
    r = Repo(tmp, m, base=BASE.replace('- standing entry', 'A sentence.\n\n- standing entry'))
    r.add('T-1')
    out = r.join()
    assert 'note: entries under Unreleased in CHANGELOG.md: 1, left there' in out and 'A sentence.' in r.text(), out


def case_mode(tmp, m):
    r = Repo(tmp, m)
    path = os.path.join(r.top, 'CHANGELOG.md')
    os.chmod(path, 0o664)
    r.add('T-1')
    r.join()
    assert os.stat(path).st_mode & 0o777 == 0o664, 'join changed the mode of the changelog'


def case_messages(tmp, m):
    r = Repo(tmp, m, base='# C\n\n## [Unreleased]\n')
    long = 'w' * 150
    r.add('T-1', text=long)
    out = r.join()
    assert out == ['joined changelog.d/T-1.md -> CHANGELOG.md 1.1.0, Added: %s...' % long[:97]], out
    assert r.join() == ['nothing to join for CHANGELOG.md'], r.join()


def case_commands(tmp, m):
    """The three commands end to end, from inside the repository or with --root, and outside one."""
    r = Repo(tmp, m)

    def run(*args, **kw):
        out, err, stdin, cwd = io.StringIO(), io.StringIO(), sys.stdin, os.getcwd()
        sys.stdin = io.StringIO(kw.get('stdin', ''))
        os.chdir(kw.get('cwd', cwd))
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                return m.main(list(args)), out.getvalue(), err.getvalue()
        finally:
            sys.stdin = stdin
            os.chdir(cwd)
    assert run('add', 'T-1', '--group', 'Added', '-', '--root', r.top, stdin='from stdin') == (
        0, 'wrote changelog.d/T-1.md (Added)\n', '')
    assert run('add', 'T-2', '--group', 'Added', 'an argument', cwd=os.path.join(r.top, '.sdlc'))[0] == 0
    assert run('check', '--root', r.top) == (0, 'pending changelog.d/T-1.md: Added: from stdin\n'
                                             'pending changelog.d/T-2.md: Added: an argument\nchangelog: 2 pending entries\n', '')
    r.put('changelog.d/no.txt', 'x')
    code, _, err = run('check', '--root', r.top)
    assert code == 1 and err.startswith('changelog: changelog.d/no.txt: not an entry file'), (code, err)
    code, out, err = run('join', 'CHANGELOG.md=1.1.0', '--root', r.top)
    assert code == 1 and not out and err.startswith('changelog: refused: changelog.d/no.txt'), (code, out, err)
    os.unlink(os.path.join(r.top, 'changelog.d/no.txt'))
    assert run('join', 'CHANGELOG.md=1.1.0', '--root', r.top)[0] == 0 and '- from stdin\n- an argument\n' in r.text(), r.text()
    outside = os.path.realpath(tempfile.mkdtemp(dir=tmp))
    code, out, err = run('check', '--root', outside)
    assert code == 1 and not out and err == 'changelog: not a git repository: %s\n' % outside, (code, out, err)
    code, _, err = run('check', cwd=outside)
    assert code == 1 and err == 'changelog: not a git repository: %s\n' % outside, (code, err)
    try:
        m.pending(outside)
        raise AssertionError('pending read a folder that is no repository')
    except m.Fail:
        pass


CASES = [(k[5:], v) for k, v in list(globals().items()) if k.startswith('case_')]

# One row per rule: the rule, the case that holds it, and the edit that removes the rule from this file.
MUTANTS = (
    ('without the config line add and join refuse', 'opt_in', '    if not enabled(top):\n        raise Fail(', '    if False:\n        raise Fail('),
    ('without the config line check is off', 'opt_in', "    if not enabled(top):\n        return ['changelog: off", "    if False:\n        return ['changelog: off"),
    ('another config value is refused', 'config_value', "if v != 'fragments':", 'if False:'),
    ('add to an existing file keeps its entries', 'add', 'render(old + new)', 'render(new)'),
    ('a repeated add writes nothing', 'add', 'if new[0] in old:', 'if False:'),
    ('a name is a ticket or slug', 'name', 'if not NAME_RE.fullmatch(name):', 'if False:'),
    ('add refuses an unknown group', 'unknown_group', '            if group not in GROUPS:', '            if False:'),
    ('a file with an unknown group is refused', 'unknown_group_file', '            if group not in GROUPS:', '            if False:'),
    ('an empty text is refused', 'empty_text', 'if not line[1:].strip():', 'if False:'),
    ('a group without an entry is refused', 'empty_group', "        if line.startswith('### '):\n            if not filled:", "        if line.startswith('### '):\n            if False:"),
    ('a last group without an entry is refused', 'empty_group', "    if not filled:\n        bad", "    if False:\n        bad"),
    ('a file without an entry is refused', 'empty_file', 'if not entries and not bad:', 'if False:'),
    ('text outside an entry is refused', 'stray_text', "            bad.append('line %d: text outside", "            str('line %d: text outside"),
    ('an entry before a group is refused', 'no_group', 'if group is None:', 'if False:'),
    ('another file in changelog.d/ is refused', 'foreign_file', "or not name.endswith('.md') or", 'or'),
    ('a link starts with ../', 'links', 'lambda s: bad.extend(', 'lambda s: [].extend('),
    ('join drops the ../ step of a link', 'links', "s.replace('](../', '](')", 's'),
    ('a changelog needs one Unreleased section', 'no_unreleased', 'if len(at) != 1:', 'if False:'),
    ('a heading in a fenced block is no section', 'no_unreleased', 'elif fence is None and line', 'elif line'),
    ('entries join in order of file name', 'join', 'sorted(rels, key=order_key)', 'sorted(rels)'),
    ('join removes the files', 'join', '            os.unlink(os.path.join(top, rel))', '            pass'),
    ('join prints what it joined', 'join', "'already in place' if there else 'joined'", "'already in place'"),
    ('join counts what stands under Unreleased', 'join', '            if count:', '            if False:'),
    ('join uses the section and the group that stand', 'join_into_section', '        if same:', '        if False:'),
    ('a new group takes its place in the order', 'join_into_section', '        if later:', '        if False:'),
    ('an entry already in place is not repeated', 'repeat_after_crash', '        if text in standing(lines, start, e.group):', '        if False:'),
    ('a failed write is an error', 'failed_write', '        os.unlink(tmp)\n        raise\n', '        os.unlink(tmp)\n'),
    ('a failed write leaves no temporary file', 'failed_write', '        os.unlink(tmp)\n        raise\n', '        raise\n'),
    ('a folder in place of an entry file is refused', 'folder_in_place', ' or not os.path.isfile(path)', ''),
    ('an absolute path is judged as a path of this repository', 'outside_home', "os.path.relpath(os.path.join(top, home), top)", 'home'),
    ('a failed write restores every file', 'rollback', '            if not os.path.exists(path) or read(path) != text:', '            if False:'),
    ('join refuses an older version section', 'old_version', 'if m and m.group(2) == version:', 'if False:'),
    ('join refuses what is not a version', 'old_version', 'if not VERSION_RE.fullmatch(version):', 'if False:'),
    ('Unreleased stands above the versions', 'unreleased_first', '        if newest(lines)[1] != version:', '        if False:'),
    ('every changelog with entries needs a version', 'every_changelog', 'for h in found if h not in versions]', 'for h in ()]'),
    ('link definitions stay at the end', 'bytes', 'and FOOTER_RE.fullmatch(lines[end - 1].rstrip())', 'and not lines[end - 1].strip()'),
    ('line ends stay as they are', 'bytes', "eol = '\\r' if", "eol = '' if"),
    ('entry files merge, one per change', 'merge', "[FOLDER, name + '.md']", "[FOLDER, 'all.md']"),
    ('a file left while the release is written fails', 'leftover_uncommitted', 'return set(rels), version, None', 'return set(), version, None'),
    ('a file left by a committed release fails', 'leftover_committed', '            if rel in left:', '            if False:'),
    ('an entry that lands after the release is pending', 'late_lane', 'if r in held and not', 'if not'),
    ('a name used again after a join is pending', 'same_name_again', "'--diff-filter=D'", "'--diff-filter=X'"),
    ('add takes only a CHANGELOG.md', 'foreign_home', 'if os.path.basename(home) != CHANGELOG or', 'if'),
    ('add takes only a changelog of this repository', 'outside_home', " or home.startswith('../')", ''),
    ('a changelog that does not exist is refused', 'missing_changelog', '    if not os.path.isfile(path):\n        raise Fail(', '    if False:\n        raise Fail('),
    ('a second Unreleased section is refused', 'two_unreleased', 'if len(at) != 1:', 'if not at:'),
    ('an entry file in a subfolder is refused', 'subfolder', 'if (os.path.basename(os.path.dirname(rel)) != FOLDER or', 'if ('),
    ('a symlinked entry file is refused', 'symlink', '\n            or os.path.islink(path)', ''),
    ('an entry file that is not text is named', 'not_text', '    except UnicodeDecodeError:', '    except ZeroDivisionError:'),
    ('.gitkeep is no entry file', 'gitkeep', " or os.path.basename(rel) == '.gitkeep'", ''),
    ('--date is a date', 'date', "if not re.fullmatch(r'\\d{4}-\\d{2}-\\d{2}', date):", 'if False:'),
    ('a repository without a config file is off', 'no_config', "(text or '').splitlines()", 'text.splitlines()'),
    ('add refuses to extend a broken file', 'add_to_broken_file', "        if bad:\n            raise Fail('\\n'.join(bad))\n    if new", '        if False:\n            pass\n    if new'),
    ('the name of an entry file is a ticket or slug', 'file_name', ' or not NAME_RE.fullmatch(name)\n', '\n'),
    ('a file Git ignores is not pending', 'ignored_file', "'--exclude-standard', ", ''),
    ('a changelog that no commit holds has no leftovers', 'new_changelog', 'if top_section is None or before.returncode:', 'if top_section is None:'),
    ('a changelog with no version has no leftovers', 'new_changelog', 'if top_section is None or before.returncode:', 'if before.returncode:'),
    ('a file left by the first release fails', 'first_release', 'if was is None or', 'if was is not None and'),
    ('a new heading follows the style of Unreleased', 'plain_headings', "']' if bracket else ''", "']'"),
    ('the same text in another group is another entry', 'same_text_in_another_group', 'if group in (None, name):', 'if True:'),
    ('only a matching fence ends a fenced block', 'fences', 'm.group(1).startswith(fence) and ', ''),
    ('a fence line with text does not end the block', 'fences', ' and not line.strip().strip(fence[0])', ''),
    ('indented text above the first entry is refused', 'indented_before_entry', "elif open_ and line.startswith('  '):", "elif line.startswith('  '):"),
    ('a sentence in a standing group is no entry', 'prose_in_a_group', 'elif out and line:', 'elif line:'),
    ('join keeps the mode of the changelog', 'mode', 'if os.path.exists(path) else 0o644', 'if False else 0o644'),
    ('a shallow clone skips the leftover rule', 'shallow', ".stdout.strip() == 'true':", ".stdout.strip() == 'x':"),
)


def selftest():
    failed, cases = [], dict(CASES)
    me = sys.modules[__name__]
    source = read(os.path.abspath(__file__))
    split = source.index('# ---- selftest ---')
    code, rest = source[:split], source[split:]

    def run(name, m):
        with tempfile.TemporaryDirectory(prefix='changelog-selftest-') as tmp:
            try:
                cases[name](tmp, m)
            except Exception as e:  # noqa: BLE001 - a mutant may fail in any way
                return '%s: %s' % (type(e).__name__, str(e).split('\n')[0][:140])
        return None
    for name in cases:
        got = run(name, me)
        print('%s: %s' % ('FAIL' if got else 'ok', name + (' (%s)' % got if got else '')))
        failed += [name] if got else []
    for rule, name, old, new in MUTANTS:
        if code.count(old) != 1:
            got, why = None, 'the edit matches %d places' % code.count(old)
        else:
            m = types.ModuleType('changelog_mutant')
            m.__file__ = __file__
            exec(compile(code.replace(old, new) + rest, 'mutant', 'exec'), m.__dict__)
            got, why = run(name, m), 'the case still passes'
        print('%s: rule removed: %s: case %s %s' % ('red' if got else 'FAIL', rule, name, got or why))
        failed += [] if got else [rule]
    print('changelog selftest: %s' % ('FAIL: ' + ', '.join(failed) if failed else 'PASS (%d cases, %d rules)'
                                      % (len(cases), len(MUTANTS))))
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='changelog.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('add')
    p.add_argument('name', metavar='<ticket or slug>')
    p.add_argument('text')
    p.add_argument('--group', required=True, help=', '.join(GROUPS))
    p.add_argument('--changelog', default=CHANGELOG, help='the changelog it belongs to, from the repository top')
    sub.add_parser('check')
    p = sub.add_parser('join')
    p.add_argument('versions', nargs='+', metavar='<changelog>=<version>')
    p.add_argument('--date', default=datetime.date.today().isoformat())
    for p in sub.choices.values():
        p.add_argument('--root')
    sub.add_parser('selftest')
    a = ap.parse_args(argv)
    if a.cmd == 'selftest':
        return selftest()
    top = git(a.root or '.', 'rev-parse', '--show-toplevel').stdout.strip()
    try:
        if not top:
            raise Fail('not a git repository: %s' % (a.root or os.getcwd()))
        if a.cmd == 'add':
            out, bad = add(top, a.name, a.group, sys.stdin.read() if a.text == '-' else a.text, a.changelog), []
        elif a.cmd == 'check':
            out, bad = check(top)
        else:
            versions = {}
            for v in a.versions:
                home, eq, version = v.partition('=')
                if not eq:
                    ap.error('join takes <changelog>=<version>, got %s' % v)
                home = os.path.normpath(home).replace(os.sep, '/')
                if home in versions:
                    ap.error('%s is named twice' % home)
                versions[home] = version
            out, bad = join(top, versions, a.date), []
    except Fail as e:
        out, bad = [], str(e).split('\n')
    print('\n'.join(out), end='\n' if out else '')
    for b in bad:
        print('changelog: refused: ' + b if a.cmd != 'check' else 'changelog: ' + b, file=sys.stderr)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
