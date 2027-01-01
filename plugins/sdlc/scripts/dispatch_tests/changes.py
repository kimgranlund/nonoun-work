import contextlib
import dispatch
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from .fixtures import clean_env
from dispatch import main, reprice_row


def register_selftest(cases, attempt_of, case, init_repo, live_pid, prep, put):
    @cases(6)
    def case_ui_mode():
        from . import repo, sdlc, tmp
        # T-1301: the record holds the mode the handoff named, and ui_mode reads it back from the prompt; hook-selftest.sh has the denials
        got = {}
        for name, line in (('plan', 'mode: plan'), ('review', 'mode: review'), ('generate', 'mode: generate'), ('none', 'not a line of its own: mode: plan'), ('two', 'mode: plan\nmode: plan'), ('other', 'mode: draft')):
            put(sdlc / ('um-' + name) / 'handoff.md', '## Goal\nx\n\n%s\n' % line)
            got[name] = prep(repo, 'ui-designer', 'L1', '.sdlc/um-%s/handoff.md' % name, '--dry-run')[1]
        modes = {k: d['mode'] for k, d in got.items()}
        case('T-1301 prepare stores the one mode a ui-designer handoff names, and none for no, two or another: %r' % modes,
             modes == {'plan': 'plan', 'review': 'review', 'generate': 'generate', 'none': '', 'two': '', 'other': ''})
        case('T-1301 another role gets no mode', 'mode' not in prep(repo, 'scout', 'L1', '.sdlc/um-plan/handoff.md', '--dry-run')[1])
        d = dict(got['plan'], result=str(tmp / 'um' / 'r.md'))
        put(tmp / 'um' / 'r.dispatch.json', json.dumps(d))
        put(tmp / 'um' / 's' / 'subagents' / 'agent-a1.jsonl',
            json.dumps({'type': 'user', 'message': {'content': d['prompt'].replace(got['plan']['result'], d['result'])}}) + '\n')
        with clean_env(), contextlib.redirect_stdout(io.StringIO()) as out:
            stdin, sys.stdin = sys.stdin, io.StringIO(json.dumps({'transcript_path': str(tmp / 'um' / 's.jsonl'), 'agent_id': 'a1'}))
            try:
                rc = main(['ui-mode'])
            finally:
                sys.stdin = stdin
        case('T-1301 ui-mode prints the mode and the report path of the run: %r' % out.getvalue(),
             (rc, out.getvalue()) == (0, 'plan\x1f%s\x1f\n' % d['result']))

    @cases(33)
    def case_tree_changed():
        from . import tmp
        from dispatch import record
        # T-1300: a reader's record names what changed in its Tree while it ran, and no one as the writer. The records dir is a legacy one
        # inside the tree, not ignored, so the role's own report would show without its rule
        tr, rel = tmp / 'changed', '.sdlc/rd/handoff.md'
        init_repo(tr)
        rd, body = tr / '.sdlc' / 'rd', '## Map\nNone\n\n## Entry points\nNone\n\n## Not found\nNone\n\n## Carry forward\nNone\n'
        put(tr / rel)
        put(rd / 'runs.jsonl', '{}\n')
        put(tr / '.gitignore', 'ignored.txt\n')
        for n in ('edit.txt', 'gone.txt'):
            put(tr / n, 'one\n')
        g = lambda *a: subprocess.run(['git', '-C', str(tr), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false', *a],  # noqa: E731
                                      check=True, capture_output=True, text=True).stdout.strip()
        g('add', '-A')
        g('commit', '-qm', 'start')

        def begin(role='scout', where=rel, **env):
            rc, d, err = prep(tr, role, 'L1', where, SDLC_DISPATCH_PARENT_PID=live_pid, **env)
            if rc != 0:
                raise AssertionError('prepare failed in the T-1300 selftest: ' + err)
            return d, err

        def end(d, text=body, **kw):
            """(exit code, the changed line without its prefix or '', tree_changed of the attempt, all of stderr)"""
            if text:
                Path(d['result']).write_text(text, encoding='utf-8')
            e = io.StringIO()
            with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()):
                rc = record(d['dispatch_file'], **kw)
            said = [x.split('dispatch.py: changed in the tree ', 1)[1] for x in e.getvalue().splitlines() if 'changed in the tree' in x]
            return rc, '\n'.join(said), attempt_of(d).get('tree_changed'), e.getvalue()

        def during(change, text=body, **kw):
            d, _ = begin()
            change()
            return end(d, text, **kw)
        who = 'while rd-scout-L1%s ran, by it or by another writer: '
        rc, said, kept, _ = during(lambda: None)
        case('T-1300 a clean run says nothing, its own report, records and marker included: %r %r' % (said, kept), (rc, said, kept) == (0, '', {'head': None, 'files': []}))
        rc, said, kept, _ = during(lambda: put(tr / 'edit.txt', 'two\n'))
        case('T-1300 a tracked edit is named, and the exit code stays 0: %r' % said,
             (rc, said, kept) == (0, who % '-2' + '1 file: edit.txt', {'head': None, 'files': ['edit.txt']}))
        rc, said, _, _ = during(lambda: put(tr / 'new.txt'))
        case('T-1300 a new file is named: %r' % said, (rc, said) == (0, who % '-3' + '1 file: new.txt'))
        rc, said, _, _ = during((tr / 'gone.txt').unlink)
        case('T-1300 a deleted file is named: %r' % said, (rc, said) == (0, who % '-4' + '1 file: gone.txt'))
        rc, said, kept, _ = during(lambda: None)
        case('T-1300 work that was open before the run does not count: %r' % said, (rc, said, kept['files']) == (0, '', []))
        rc, said, _, _ = during(lambda: put(tr / 'ignored.txt'))
        case('T-1300 an ignored file does not count: %r' % said, (rc, said) == (0, ''))
        old = g('rev-parse', 'HEAD')
        rc, said, kept, _ = during(lambda: g('commit', '-q', '--allow-empty', '-m', 'peer'))
        new = g('rev-parse', 'HEAD')
        case('T-1300 a commit during the run is named as a moved head, with no file: %r' % said,
             (rc, said, kept) == (0, who % '-7' + 'head moved %s to %s' % (old[:12], new[:12]), {'head': [old, new], 'files': []}))
        many = ['m%02d.txt' % i for i in range(12)]
        rc, said, kept, _ = during(lambda: [put(tr / n) for n in many])
        case('T-1300 the line names 10 of 12 files and counts the rest; the attempt keeps all: %r' % said,
             said == who % '-8' + '12 files: ' + ', '.join(many[:10]) + ' and 2 more' and kept['files'] == many)
        rc, said, _, _ = during(lambda: put(tr / 'two\nlines.txt'))
        case('T-1300 a line break in a file name stays out of the line: %r' % said, said == who % '-9' + '1 file: two?lines.txt')
        rc, said, _, _ = during(lambda: put(rd / 'scout-L1.md', 'x\n'))
        case('T-1300 the report of an earlier attempt is not its own: %r' % said, said.endswith('1 file: .sdlc/rd/scout-L1.md'))
        rc, said, _, _ = during(lambda: put(rd / 'scout-L1.limit', '{}\n'))
        case('T-1300 the limit marker of its own row does not count: %r' % said, (rc, said) == (0, ''))

        d, _ = begin()
        for n in (Path(d['result']).name, 'scout-L1.limit', 'scout-L1.running'):
            put(tr / n)
        rc, said, kept, _ = end(d)
        case('T-1300 a file outside the records dir with the name of an own one is named: %r' % said,
             (rc, kept['files']) == (0, sorted([Path(d['result']).name, 'scout-L1.limit', 'scout-L1.running'])))

        # scratch and tmp prefix inside the tree
        d, _ = begin()
        d.update(scratch=str(tr / 'scratch'), tmp_prefix=str(tr / 'tmp-prefix'))
        Path(d['dispatch_file']).write_text(json.dumps(d))
        for n in ('scratch/probe.txt', 'tmp-prefix/probe.txt', 'scratch-of-another/x.txt'):
            put(tr / n)
        (tr / 'link').symlink_to('scratch/probe.txt')
        rc, said, _, _ = end(d)
        case('T-1300 its scratch and tmp prefix do not count, a folder with a longer name and a link into it do: %r' % said,
             said.endswith('2 files: link, scratch-of-another/x.txt'))

        # recorded again: the first answer, not a later tree
        d, _ = begin()
        put(tr / 'edit.txt', 'three\n')
        first = end(d, '## Nothing\n')
        put(tr / 'later.txt')
        again = end(d)
        case('T-1300 an invalid report still exits 3 and names the change: %r' % (first[:2],), first[0] == 3 and first[1].endswith('1 file: edit.txt'))
        case('T-1300 recorded again after the correction: the same line, not the later tree: %r' % (again[:2],), again[0] == 0 and again[1:3] == first[1:3])
        real, vars(dispatch)['reprice_row'] = reprice_row, lambda *a: True
        try:
            third = end(d, '')
        finally:
            vars(dispatch)['reprice_row'] = real
        case('T-1300 a repriced record repeats the line: %r' % (third[:2],), third[0] == 0 and third[1:3] == first[1:3])
        d, _ = begin()
        put(tr / 'edit.txt', 'four\n')
        rc, said, kept, _ = end(d, '')
        case('T-1300 no result yet: exit 2, nothing said or stored: %r %r' % (said, kept), (rc, said, kept) == (2, '', None) and 'tree_changed' not in attempt_of(d))
        rc, said, _, _ = end(d, '', no_result=True)
        case('T-1300 a failed run names the change too, exit 1: %r' % said, rc == 1 and said.endswith('1 file: edit.txt'))

        # git cannot tell: said, and nothing refused
        subprocess.run(['git', 'init', '-q', str(tr / 'nested')], check=True)  # no commit: git add refuses it
        d, err = begin()
        rc, said, kept, _ = end(d)
        case('T-1300 a tree git cannot read is said at prepare, and record goes on: %r' % err.splitlines()[:1],
             'cannot tell whether files change' in err and "'nested/'" in err and (rc, said, kept) == (0, '', None))
        shutil.rmtree(tr / 'nested')
        rc, said, kept, err = during(lambda: subprocess.run(['git', 'init', '-q', str(tr / 'nested')], check=True))
        case('T-1300 one it cannot read at record is said there, exit 0: %r' % err.splitlines()[:1], (rc, said, kept) == (0, '', None) and 'cannot tell whether files change' in err)
        shutil.rmtree(tr / 'nested')

        # index, files and refs stay: edit.txt gets a new mtime, which any git command that refreshes the index would write into it
        g('add', '-A')
        g('commit', '-qm', 'all')
        index = tr / '.git' / 'index'
        put(tr / 'open.txt')
        os.utime(tr / 'edit.txt', (1, 1))
        look = lambda: (index.read_bytes(), index.stat().st_mtime_ns, g('for-each-ref'), g('rev-parse', 'HEAD'),  # noqa: E731
                        {str(p): p.read_bytes() for p in tr.rglob('*') if p.is_file() and '.git' not in p.parts and rd not in p.parents and p.name != 'prune.json'})
        was = look()
        d, _ = begin()
        between = look()
        rc = end(d)[0]
        case('T-1300 prepare leaves the index, the files and the refs as they were', between == was)
        case('T-1300 record leaves them too', rc == 0 and look() == was)

        # every reader, and no writer
        got = {}
        for role in ('scout', 'researcher', 'architect', 'archaeologist', 'planner', 'plan-reviewer', 'verifier', 'filer', 'builder', 'ui-designer'):
            put(tr / '.sdlc' / ('r-' + role) / 'handoff.md')
            d, _ = begin(role, '.sdlc/r-%s/handoff.md' % role, SDLC_SPECGATE='off')
            got[role] = bool(attempt_of(d).get('tree_before'))
        case('T-1300 the state is stored for the eight readers and for neither writer: %r' % got,
             got == {'scout': True, 'researcher': True, 'architect': True, 'archaeologist': True, 'planner': True, 'plan-reviewer': True, 'verifier': True,
                     'filer': True, 'builder': False, 'ui-designer': False})
        put(tr / '.sdlc' / 'r-w' / 'handoff.md')
        d, _ = begin('builder', '.sdlc/r-w/handoff.md')
        put(tr / 'edit.txt', 'five\n')
        rc, said, kept, _ = end(d, '## Status\ndone\n', validate=lambda role, path: None)
        case('T-1300 a writer gets no line: %r' % said, (rc, said, kept) == (0, '', None))
