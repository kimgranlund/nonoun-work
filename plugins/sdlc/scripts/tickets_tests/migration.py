import onboard
import os
import pathlib
import shutil
import subprocess
from tickets import (GIT_ENV_DROP)


def selftest(edit, expect, run, tmp):
    # ---- migrate-layout: flat to topics, with the cite rewrite ----
    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the migrate-layout cases')
    else:
        menv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}

        def mgit(cwd, *args):
            p = subprocess.run(['git', '-C', str(cwd), *args], env=menv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')

        def mcommit(cwd, msg='x'):
            mgit(cwd, 'add', '-A')
            mgit(cwd, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                 'commit', '--no-verify', '-qm', msg)

        def mig_root(label, config=None, git=True):
            mr = pathlib.Path(tmp) / f'mig-{label}' / '.sdlc'
            mr.mkdir(parents=True)
            if config:
                (mr / 'config').write_text(config, encoding='utf-8')
            if git:
                mgit(mr.parent, 'init', '-q')
            return mr

        def wr(path, text):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')

        def mig_flat(label):
            mr = mig_root(label)
            top = mr.parent
            run(mr, 'new', ('chore', 'alpha', 'Alpha'))
            run(mr, 'new', ('chore', 'beta', 'Beta'))
            wr(mr / 'rel-x' / 'handoff.md', 'release record\n')
            wr(mr / 'notes.md', '# Notes\nsee ../README.md\n')
            wr(mr / 'alpha' / 'links.md', 'see ../rel-x/handoff.md and ../beta/handoff.md and ../../README.md\n')
            wr(mr / 'beta' / 'links.md', 'see ../alpha/handoff.md and ../../nowhere.md\n')
            wr(top / 'docs' / 'guide.md', 'see .sdlc/alpha/handoff.md and ../.sdlc/rel-x/handoff.md\n')
            wr(top / 'README.md', 'see .sdlc/roadmap.md and .sdlc/notes.md\n')
            wr(top / 'docs' / 'reports' / 'r.md', 'see .sdlc/alpha/handoff.md\n')
            wr(top / 'AGENTS.md', 'intro\n' + onboard.wrap_block('see .sdlc/roadmap.md and .sdlc/alpha/x\n'))
            mcommit(top)
            return mr

        mr = mig_flat('flat')
        top = mr.parent
        agents_before = (top / 'AGENTS.md').read_bytes()
        # negative controls first, each refusing with the tree unchanged
        with (top / 'README.md').open('a', encoding='utf-8') as fh:
            fh.write('x\n')
        rc, _, err = run(mr, 'migrate-layout', rewrite_refs=True)
        expect(f'(mig) a modified tracked file refuses: rc={rc} {err!r}',
               rc == 1 and 'uncommitted changes' in err and err.endswith('nothing written')
               and (mr / 'alpha').is_dir() and not (mr / 'tickets').exists())
        mgit(top, 'checkout', '-q', '--', 'README.md')
        wr(top / 'new.txt', 'x\n')
        rc, _, err = run(mr, 'migrate-layout', dry_run=True, rewrite_refs=True)
        expect(f'(mig) an untracked file refuses: rc={rc} {err!r}',
               rc == 1 and 'uncommitted changes' in err and 'new.txt' in err)
        (top / 'new.txt').unlink()
        rc, _, err = run(mr, 'migrate-layout')
        el = err.splitlines()
        expect(f'(mig) cites without --rewrite-refs refuse, naming each file but not docs/reports: rc={rc} {err!r}',
               rc == 1 and all(f'  {f}' in el for f in ('docs/guide.md', 'README.md', '.sdlc/alpha/links.md',
                                                        '.sdlc/notes.md'))
               and not any(f'  {f}' in el for f in ('docs/reports/r.md', '.sdlc/beta/links.md', 'AGENTS.md',
                                                    '.sdlc/AGENTS.md'))
               and '--rewrite-refs' in err and (mr / 'alpha').is_dir() and not (mr / 'tickets').exists())
        rc, out, err = run(mr, 'migrate-layout', dry_run=True, rewrite_refs=True)
        ol = out.splitlines()
        expect(f'(mig) dry run lists moves, rewrites, the docs/reports keep and config, writing nothing: '
               f'rc={rc} {out!r} {err!r}',
               rc == 0 and 'move alpha -> tickets/alpha' in ol and 'move rel-x -> work/rel-x' in ol
               and 'move notes.md -> notes/notes.md' in ol and 'move roadmap.md -> tickets/roadmap.md' in ol
               and 'keep docs/reports/r.md (dated record under docs/reports/)' in ol
               and 'rewrite docs/reports/r.md' not in ol and 'config layout: topics' in ol
               and not (mr / 'tickets').exists() and not (mr / 'config').exists())
        wr(mr / 'pause.md', 'x\n')
        mcommit(top)
        rc, _, err = run(mr, 'migrate-layout', rewrite_refs=True)
        expect(f'(mig) a loose root file refuses, named: rc={rc} {err!r}',
               rc == 1 and 'pause.md' in err and (mr / 'alpha').is_dir())
        (mr / 'pause.md').unlink()
        wr(mr / 'work' / 'rel-x' / 'x.md', 'x\n')
        mcommit(top)
        rc, _, err = run(mr, 'migrate-layout', rewrite_refs=True)
        expect(f'(mig) an existing move target refuses: rc={rc} {err!r}',
               rc == 1 and 'work/rel-x already exist' in err and (mr / 'rel-x').is_dir())
        shutil.rmtree(mr / 'work')
        mcommit(top)
        # positive: the full migration
        rc, out, err = run(mr, 'migrate-layout', rewrite_refs=True)
        rd = lambda p: (top / p).read_text(encoding='utf-8')
        expect(f'(mig) flat fixture migrates, rewrites cites, and check passes: rc={rc} {out!r} {err!r}',
               rc == 0 and 'ok: 2 tickets, roadmap current' in out.splitlines()
               and all((mr / p).is_file() for p in ('tickets/alpha/handoff.md', 'tickets/beta/links.md',
                                                     'work/rel-x/handoff.md', 'notes/notes.md',
                                                     'tickets/roadmap.md'))
               and not any((mr / p).exists() for p in ('alpha', 'beta', 'rel-x', 'notes.md', 'roadmap.md'))
               and rd('docs/guide.md') == 'see .sdlc/tickets/alpha/handoff.md and ../.sdlc/work/rel-x/handoff.md\n'
               and rd('README.md') == 'see .sdlc/tickets/roadmap.md and .sdlc/notes/notes.md\n'
               and rd('.sdlc/tickets/alpha/links.md')
               == 'see ../../work/rel-x/handoff.md and ../beta/handoff.md and ../../../README.md\n'
               and rd('.sdlc/tickets/beta/links.md') == 'see ../alpha/handoff.md and ../../nowhere.md\n'
               and rd('.sdlc/notes/notes.md') == '# Notes\nsee ../../README.md\n'
               and rd('docs/reports/r.md') == 'see .sdlc/alpha/handoff.md\n'
               and (top / 'AGENTS.md').read_bytes() == agents_before
               and (mr / 'config').read_text(encoding='utf-8') == 'ticket_root: tickets\nlayout: topics\n'
               and run(mr, 'check')[0] == 0)
        mcommit(top)
        rc, out, err = run(mr, 'migrate-layout')
        expect(f'(mig) a second run prints nothing to migrate: rc={rc} {out!r} {err!r}',
               rc == 0 and out.splitlines()[0] == 'nothing to migrate' and 'ok: 2 tickets' in out)
        # ticket_root: tickets already set: ticket folders stay, only layout: topics is added
        tr = mig_root('tr', 'ticket_root: tickets\n')
        run(tr, 'new', ('chore', 'alpha', 'Alpha'))
        wr(tr / 'rel-x' / 'handoff.md', 'record\n')
        mcommit(tr.parent)
        rc, out, err = run(tr, 'migrate-layout')
        ol = out.splitlines()
        expect(f'(mig) ticket_root: tickets keeps its ticket folders and gains only layout: topics: '
               f'rc={rc} {out!r} {err!r}',
               rc == 0 and not any(x.startswith('move alpha') for x in ol) and 'move rel-x -> work/rel-x' in ol
               and 'config layout: topics' in ol and 'config ticket_root: tickets' not in ol
               and (tr / 'tickets' / 'alpha' / 'handoff.md').is_file()
               and (tr / 'config').read_text(encoding='utf-8') == 'ticket_root: tickets\nlayout: topics\n')
        # a closed .NNNN-<slug> folder moves to tickets/
        cr = mig_root('closed')
        run(cr, 'new', ('chore', 'gamma', 'Gamma'))
        edit(cr, 'gamma', r'^status:.*$', 'status: done')
        (cr / 'gamma').rename(cr / '.0001-gamma')
        run(cr, 'roadmap')
        mcommit(cr.parent)
        rc, out, err = run(cr, 'migrate-layout')
        expect(f'(mig) a closed .NNNN-x folder moves to tickets/: rc={rc} {out!r} {err!r}',
               rc == 0 and 'move .0001-gamma -> tickets/.0001-gamma' in out.splitlines()
               and (cr / 'tickets' / '.0001-gamma' / 'handoff.md').is_file() and run(cr, 'check')[0] == 0)
        # a skipped migration (topics config, folders still at the root) fails check, then is completed
        sr = mig_root('skipped')
        run(sr, 'new', ('chore', 'alpha', 'Alpha'))
        wr(sr / 'rel-x' / 'handoff.md', 'record\n')
        (sr / 'config').write_text('ticket_root: tickets\nlayout: topics\n', encoding='utf-8')
        mcommit(sr.parent)
        rc, _, err = run(sr, 'check')
        expect(f'(mig) topics config without the moves fails check, naming the stray root folder: rc={rc} {err!r}',
               rc == 1 and 'rel-x: stray entry at the root' in err)
        rc, out, err = run(sr, 'migrate-layout')
        ol = out.splitlines()
        expect(f'(mig) a skipped migration is completed: rc={rc} {out!r} {err!r}',
               rc == 0 and 'move alpha -> tickets/alpha' in ol and 'move rel-x -> work/rel-x' in ol
               and not any(x.startswith('config ') for x in ol) and run(sr, 'check')[0] == 0)
        # a root outside git refuses
        nr = mig_root('nogit', git=False)
        run(nr, 'new', ('chore', 'alpha', 'Alpha'))
        rc, _, err = run(nr, 'migrate-layout', rewrite_refs=True)
        expect(f'(mig) a root outside git refuses: rc={rc} {err!r}',
               rc == 1 and 'not inside a git work tree' in err and (nr / 'alpha').is_dir())

        # ---- migrate-work-root (T-0635): flat, nested and topics sources into one flat docs/work shape ----
        def wcommit(cwd):
            mgit(cwd, 'add', '-A')
            mgit(cwd, '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                 'commit', '--no-verify', '--allow-empty', '-qm', 'x')

        def snap(top):
            return sorted((p.relative_to(top).as_posix(), p.read_bytes()) for p in top.rglob('*')
                          if p.is_file() and '.git' not in p.relative_to(top).parts)

        wf = mig_root('wr-flat', 'ticket_folders: numbered\n')
        top = wf.parent
        ww = top / 'docs' / 'work'
        run(wf, 'new', ('chore', 'a', 'A'))
        run(wf, 'new', ('chore', 'b', 'B'))
        edit(wf, '0001-a', r'^status:.*$', 'status: done')
        with (wf / '0001-a' / 'handoff.md').open('a', encoding='utf-8') as fh:
            fh.write('see .sdlc/0002-b/handoff.md and ../../README.md\n')
        (wf / '0001-a').rename(wf / '.0001-a')
        wr(wf / 'plain-task' / 'handoff.md', 'plain task\n')
        wr(wf / 'old-stuff' / 'x.md', 'loose\n')
        wr(wf / 'evals' / 'AGENTS.md', 'evals\n')
        wr(wf / 'proposals' / 'p.md', 'proposal\n')
        wr(wf / 'fleet.json', '{}\n')
        wr(wf / 'notes.md', '# Notes\nsee 0002-b/handoff.md\n')
        wr(wf / '_templates' / 'keep.txt', 'x\n')
        wr(wf / 'runtime' / 'tasks' / 'k.txt', 'x\n')
        wr(top / '.gitignore', '.sdlc/runtime/\n')
        wr(top / 'README.md', 'readme\n')
        wr(top / 'docs' / 'guide.md', 'see .sdlc/0002-b/handoff.md and .sdlc/roadmap.md and .sdlc/notes.md\n')
        wr(top / 'docs' / 'reports' / 'r.md', 'see .sdlc/0002-b/handoff.md\n')
        run(wf, 'roadmap')
        wcommit(top)
        closed_before = (wf / '.0001-a' / 'handoff.md').read_bytes()
        before = snap(top)
        wr(wf / 'runtime' / 'tasks' / '0002-b' / 'solo.running', 'x\n')
        rc, _, err = run(wf, 'migrate-work-root', to='docs/work', rewrite_refs=True)
        expect(f'(wroot) a *.running marker refuses, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'solo.running' in err and err.endswith('nothing written')
               and snap(top) == sorted(before + [('.sdlc/runtime/tasks/0002-b/solo.running', b'x\n')]))
        (wf / 'runtime' / 'tasks' / '0002-b' / 'solo.running').unlink()
        with (top / 'README.md').open('a', encoding='utf-8') as fh:
            fh.write('x\n')
        rc, _, err = run(wf, 'migrate-work-root', to='docs/work', rewrite_refs=True)
        expect(f'(wroot) an uncommitted change refuses, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'uncommitted changes' in err and err.endswith('nothing written')
               and not ww.exists() and (wf / '0002-b').is_dir())
        mgit(top, 'checkout', '-q', '--', 'README.md')
        wr(ww / '0002-b' / 'x.md', 'x\n')
        wcommit(top)
        before = snap(top)
        rc, _, err = run(wf, 'migrate-work-root', to='docs/work', rewrite_refs=True)
        expect(f'(wroot) an existing target refuses, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'docs/work/0002-b already exist' in err and snap(top) == before)
        shutil.rmtree(top / 'docs' / 'work')
        wcommit(top)
        before = snap(top)
        rc, _, err = run(wf, 'migrate-work-root', to='.sdlc/work', rewrite_refs=True)
        expect(f'(wroot) a target under .sdlc refuses, writing nothing: rc={rc} {err!r}',
               rc == 1 and 'nothing written' in err and snap(top) == before)
        rc, _, err = run(wf, 'migrate-work-root', to='docs/work')
        el = err.splitlines()
        expect(f'(wroot) cites without --rewrite-refs refuse, naming live files only: rc={rc} {err!r}',
               rc == 1 and '  docs/guide.md' in el and '--rewrite-refs' in err
               and not any(x.strip().startswith(('docs/reports/', '.sdlc/.0001-a/')) for x in el)
               and snap(top) == before)
        rc, out, err = run(wf, 'migrate-work-root', to='docs/work', dry_run=True, rewrite_refs=True)
        ol = out.splitlines()
        expect(f'(wroot) dry run lists moves, rewrites, keeps and config, writing nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and 'move .sdlc/roadmap.md -> docs/work/ROADMAP.md' in ol
               and 'move .sdlc/notes.md -> docs/work/NOTES.md' in ol
               and 'move .sdlc/old-stuff -> docs/work/archive/old-stuff' in ol
               and 'rewrite docs/guide.md' in ol
               and 'keep docs/reports/r.md (dated record under docs/reports/)' in ol
               and 'keep .sdlc/.0001-a/handoff.md (frozen closed-ticket record)' in ol
               and 'config work_root: docs/work' in ol and snap(top) == before)
        rc, out, err = run(wf, 'migrate-work-root', to='docs/work', rewrite_refs=True)
        got = sorted(os.listdir(ww)) if ww.is_dir() else []
        expect(f'(wroot) flat fixture lands in docs/work with exact-case ROADMAP.md and NOTES.md, state kept in '
               f'.sdlc, config set, check green: rc={rc} {out!r} {err!r} work={got!r} sdlc={sorted(os.listdir(wf))!r}',
               rc == 0 and got == ['.0001-a', '0002-b', 'AGENTS.md', 'CLAUDE.md', 'NOTES.md', 'ROADMAP.md',
                                   'archive', 'evals', 'fleet.json', 'plain-task', 'proposals']
               and sorted(os.listdir(ww / 'archive')) == ['old-stuff']
               and sorted(os.listdir(wf)) == ['AGENTS.md', 'CLAUDE.md', '_templates', 'by-hand.md', 'config',
                                              'messages', 'runtime']
               and (wf / 'config').read_text(encoding='utf-8') == 'ticket_folders: numbered\nwork_root: docs/work\n'
               and rd('docs/guide.md') == ('see docs/work/0002-b/handoff.md and docs/work/ROADMAP.md and '
                                           'docs/work/NOTES.md\n')
               and rd('docs/reports/r.md') == 'see .sdlc/0002-b/handoff.md\n'
               and (ww / '.0001-a' / 'handoff.md').read_bytes() == closed_before
               and rd('docs/work/NOTES.md') == '# Notes\nsee 0002-b/handoff.md\n'
               and run(wf, 'check')[0] == 0)
        wcommit(top)
        rc, out, err = run(wf, 'migrate-work-root', to='docs/work')
        expect(f'(wroot) a second run prints nothing to migrate: rc={rc} {out!r} {err!r}',
               rc == 0 and out.splitlines()[0] == 'nothing to migrate')
        # nested (ticket_root: tickets) and topics sources land in the same flat shape, layout lines dropped
        wn = mig_root('wr-nested', 'ticket_root: tickets\n')
        run(wn, 'new', ('chore', 'a', 'A'))
        wcommit(wn.parent)
        rc, out, err = run(wn, 'migrate-work-root', to='docs/work')
        wnw = wn.parent / 'docs' / 'work'
        got = sorted(os.listdir(wnw)) if wnw.is_dir() else []
        expect(f'(wroot) a nested source lands flat in docs/work: rc={rc} {out!r} {err!r} work={got!r}',
               rc == 0 and got == ['AGENTS.md', 'CLAUDE.md', 'ROADMAP.md', 'a']
               and not (wn / 'tickets').exists()
               and (wn / 'config').read_text(encoding='utf-8') == 'work_root: docs/work\n'
               and run(wn, 'check')[0] == 0)
        wt = mig_root('wr-topics', 'ticket_root: tickets\nlayout: topics\n')
        run(wt, 'new', ('chore', 'a', 'A'))
        run(wt, 'new', ('chore', 'b', 'B'))
        wr(wt / 'work' / 'task-x' / 'handoff.md', 'plain\n')
        wr(wt / 'notes' / 'notes.md', '# Notes\n')
        run(wt, 'roadmap')
        wcommit(wt.parent)
        tc = run(wt, 'check')[0]
        rc, out, err = run(wt, 'migrate-work-root', to='docs/work', rewrite_refs=True)
        wtw = wt.parent / 'docs' / 'work'
        got = sorted(os.listdir(wtw)) if wtw.is_dir() else []
        expect(f'(wroot) a topics source lands in the same flat shape with its ticket_root and layout lines '
               f'dropped: rc={rc} {out!r} {err!r} work={got!r} sdlc={sorted(os.listdir(wt))!r}',
               tc == 0 and rc == 0
               and got == ['AGENTS.md', 'CLAUDE.md', 'NOTES.md', 'ROADMAP.md', 'a', 'b', 'task-x']
               and sorted(os.listdir(wt)) == ['AGENTS.md', 'CLAUDE.md', 'by-hand.md', 'config', 'messages']
               and (wt / 'config').read_text(encoding='utf-8') == 'work_root: docs/work\n'
               and run(wt, 'check')[0] == 0)
