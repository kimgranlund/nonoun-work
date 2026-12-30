"""Ticket commits must not collect a concurrent writer's changes (T-1477)."""
import contextlib
import io

import messages

from lane_shared import commit_new, porcelain
from lanes_tests.fixtures import Fixture, ticket_file


def case_ticket_commit(script, base):
    failures = []
    for root in ('.sdlc', 'docs/work'):
        t = Fixture(base, script, 'ticket-commit')
        work = root != '.sdlc'
        own, other = f'{root}/0001-one', f'{root}/0002-two/handoff.md'
        roadmap, notes = (f'{root}/{name}' for name in (('ROADMAP.md', 'NOTES.md') if work else ('roadmap.md', 'notes.md')))
        names = ['handoff.md', 'é.md', 'a b', 'a "quote"', 'a -> b']
        t.commit('tickets', {'.gitignore': '', '.sdlc/config': 'work_root: docs/work\n' if work else '',
                             'ref.md': f'{own}/handoff.md\n', 'binary': 'a\0b',
                             other: ticket_file('T-0002'), **{f'{own}/{x}': x for x in names},
                             f'{own}/handoff.md': ticket_file('T-0001'), roadmap: 'before'})
        t.write({roadmap: 'staged'})
        t.g('add', '--', roadmap)
        before = porcelain(t.top)
        moved = f'{root}/.0001-one'
        (t.top / own).rename(t.top / moved)
        t.write({other: ticket_file('T-0002') + 'private edit\n', 'users-draft.txt': 'draft', 'README': 'edit',
                 roadmap: 'after', notes: 'new notes', 'ref.md': f'{moved}/handoff.md\n',
                 'link.md': 'unrelated'})
        box = t.top / '.sdlc/messages'
        box.mkdir(parents=True)
        (box / 'AGENTS.md').write_bytes(dict(messages.entry_files(str(box)))['AGENTS.md'])
        (t.top / 'binary').write_bytes(b'\xff')
        if work:
            t.g('add', '-A', '--', own, moved)
        t.g('add', '--', 'README')
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            sha = commit_new(t.top, before, 'close T-0001')
        changed = set(t.g('diff-tree', '--no-commit-id', '-r', '--no-renames', '--name-only', '-z', 'HEAD').split('\0')) - {''}
        expected = {f'{d}/{x}' for d in (own, moved) for x in names} | {notes, 'ref.md', '.sdlc/messages/AGENTS.md'}
        if not sha or changed != expected:
            failures.append(f'{root}: wrong paths: {sorted(changed ^ expected)}')
        if set(t.g('diff', '--cached', '--name-only').splitlines()) != {roadmap, 'README'}:
            failures.append(f'{root}: lost staged work')
        for path in (other, 'binary', 'users-draft.txt', 'README', 'link.md'):
            if log.getvalue().count(f'left alone: {path}\n') != 1:
                failures.append(f'{root}: missing or repeated notice for {path}')
        t.write({roadmap: 'before'})
        t.g('add', '--', roadmap)
        pre = porcelain(t.top)
        t.write({roadmap: 'regenerated', f'{moved}/handoff.md': ticket_file('T-0001') + 'updated\n',
                 f'{moved}/draft': 'private'})
        with contextlib.redirect_stderr(log):
            sha = commit_new(t.top, pre, 'T-0001: record lane one')
        if not sha or t.g('show', f'HEAD:{roadmap}') != 'regenerated' or t.ok('cat-file', '-e', f'HEAD:{moved}/draft'):
            failures.append(f'{root}: record must take roadmap but not a draft')
    return failures


def register_selftest(script, base, cases, need, each_mutant):
    @cases(10)
    def ticket_commit():
        need('ticket commit', case_ticket_commit(script, base), 'only ticket outputs enter the commit')
