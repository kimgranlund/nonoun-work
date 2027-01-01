import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import tickets
from tickets import (DRAFT_KEYS, Fail, ID_REFS, PLUGIN, TOP_ALLOWED, label_sources, parse, section,
                     top_level_strays)


def selftest(cli_run, expect):
    # ---- T-0814: a new repo's first new records ticket_root: tickets; an existing repo is never changed ----
    def cfg_text(root):
        return (root / 'config').read_text(encoding='utf-8') if (root / 'config').is_file() else None

    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        fresh_root = tmp / 'fresh' / '.sdlc'
        rc, out, err = cli_run(fresh_root, 'new', ('feature', 'alpha'))
        expect(f'new repo: first new writes ticket_root: tickets and files under tickets/: rc={rc} {out!r} {err!r}',
               rc == 0 and cfg_text(fresh_root) == 'ticket_root: tickets\n'
               and (fresh_root / 'tickets' / 'alpha' / 'handoff.md').is_file() and not (fresh_root / 'alpha').exists()
               and err == 'config: ticket_root: tickets (new repo)' and out.endswith('tickets/alpha/handoff.md'))
        rc, out, err = cli_run(fresh_root, 'new', ('feature', 'beta'))
        expect(f'new repo: the second new prints no config line: rc={rc} {err!r}',
               rc == 0 and err == '' and (fresh_root / 'tickets' / 'beta' / 'handoff.md').is_file()
               and cfg_text(fresh_root) == 'ticket_root: tickets\n')
        other = tmp / 'other' / '.sdlc'
        other.mkdir(parents=True)
        (other / 'config').write_text('claim_days: 9', encoding='utf-8')
        rc, out, err = cli_run(other, 'new', ('feature', 'alpha'))
        expect(f'new repo: an unrelated config line is kept and the line appended: rc={rc} {err!r}',
               rc == 0 and cfg_text(other) == 'claim_days: 9\nticket_root: tickets\n'
               and (other / 'tickets' / 'alpha').is_dir())
        flat = tmp / 'flat' / '.sdlc'
        flat.mkdir(parents=True)
        (flat / 'config').write_text('layout: flat\n', encoding='utf-8')
        cli_run(flat, 'new', ('feature', 'alpha'))
        for cfg in ('', '# notes\n'):
            (flat / 'config').write_text(cfg, encoding='utf-8')
            rc, out, err = cli_run(flat, 'new', ('feature', f'beta{len(cfg)}'))
            expect(f'flat repo {cfg!r}: new stays flat and config is unchanged: rc={rc} {out!r} {err!r}',
                   rc == 0 and err == '' and (flat / f'beta{len(cfg)}' / 'handoff.md').is_file()
                   and not (flat / 'tickets').exists() and cfg_text(flat) == cfg)
        closed = tmp / 'closed' / '.sdlc'
        closed.mkdir(parents=True)
        (closed / 'config').write_text('layout: flat\n', encoding='utf-8')
        cli_run(closed, 'new', ('feature', 'alpha'))
        h = closed / 'alpha' / 'handoff.md'
        h.write_text(re.sub(r'^status:.*$', 'status: done', h.read_text(encoding='utf-8'), count=1, flags=re.M),
                     encoding='utf-8')
        (closed / 'alpha').rename(closed / '.0001-alpha')
        (closed / 'config').unlink()
        rc, out, err = cli_run(closed, 'new', ('feature', 'beta'))
        expect(f'flat repo with only a closed ticket: new stays flat, no config written: rc={rc} {err!r}',
               rc == 0 and (closed / 'beta').is_dir() and not (closed / 'config').exists())
        work = tmp / 'work' / '.sdlc'
        work.mkdir(parents=True)
        (work / 'config').write_text('work_root: docs/work\n', encoding='utf-8')
        rc, out, err = cli_run(work, 'new', ('feature', 'alpha'))
        expect(f'work_root repo: new is unchanged: rc={rc} {out!r} {err!r}',
               rc == 0 and err == '' and (tmp / 'work' / 'docs' / 'work' / 'alpha' / 'handoff.md').is_file()
               and cfg_text(work) == 'work_root: docs/work\n')
        if shutil.which('git') is not None:
            genv = {k: v for k, v in os.environ.items() if k not in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE')}
            refs = tmp / 'refs'
            subprocess.run(['git', 'init', '-q', str(refs)], env=genv, check=True)
            subprocess.run(['git', '-C', str(refs), '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q',
                            '--allow-empty', '--no-verify', '-m', 'x'], env=genv, check=True)
            subprocess.run(['git', '-C', str(refs), 'update-ref', ID_REFS + 'T-0001', 'HEAD'], env=genv, check=True)
            rc, out, err = cli_run(refs / '.sdlc', 'new', ('feature', 'alpha'))
            expect(f'repo with id refs: new stays flat, no config written: rc={rc} {out!r} {err!r}',
                   rc == 0 and err == '' and (refs / '.sdlc' / 'alpha').is_dir()
                   and not (refs / '.sdlc' / 'config').exists())

    # T-1048: a cloud thread's new (the T-1013 fake gh with its cloud file: reads answer, writes get the proxy's 403)
    # writes a draft under docs/work/drafts/ and exits 0, with no id ref, issue or numbered folder; a copy of the
    # scripts with the draft write removed exits 1 with the T-1013 refusal. Then drafts --apply, with the fake gh
    # working, files two drafts as numbered tickets with issues, removes both, refreshes the roadmap, and refuses a
    # malformed draft by name, leaving it in place. The fake gh is first on PATH: no case here reaches GitHub.
    if shutil.which('git') is not None:
        import ticket_issues as ti
        with tempfile.TemporaryDirectory(prefix='tickets-drafts.') as t:
            t = pathlib.Path(os.path.realpath(t))
            bindir, ghd, repo = t / 'bin', t / 'gh', t / 'repo'
            bindir.mkdir()
            ghd.mkdir()
            (bindir / 'gh').write_text(ti.FAKE_GH, encoding='utf-8')
            (bindir / 'gh').chmod(0o755)
            denv = {k: v for k, v in os.environ.items()
                    if not k.startswith(('SDLC_', 'GIT_')) and k not in ('PYTHONPATH', 'CLAUDE_PLUGIN_ROOT')}
            denv.update(PATH=f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}", FAKE_GH_DIR=str(ghd),
                        SDLC_ALLOW_STALE_PLUGIN='1', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
            subprocess.run(['git', 'init', '-q', '-b', 'main', str(repo)], env=denv, check=True)
            (repo / '.sdlc').mkdir()
            (repo / '.sdlc' / 'config').write_text('work_root: docs/work\nticket_folders: numbered\n'
                                                   'ticket_store: github\nticket_repo: o/r\n', encoding='utf-8')
            here = pathlib.Path(tickets.__file__).resolve().parent
            drafts = repo / 'docs' / 'work' / 'drafts'

            def tk(scripts, *args):
                return subprocess.run([sys.executable, str(scripts / 'tickets.py'), '--root', '.sdlc', *args],
                                      cwd=str(repo), env=denv, capture_output=True, text=True)

            def remote():
                return {n: json.loads((ghd / n).read_text()) for n in ('issues.json', 'refs.json') if (ghd / n).exists()}

            def numbered():
                return sorted(x.name for x in (repo / 'docs' / 'work').glob('[0-9][0-9][0-9][0-9]-*'))

            def id_refs():
                return subprocess.run(['git', 'for-each-ref', 'refs/sdlc/ids'], cwd=str(repo), env=denv,
                                      capture_output=True, text=True).stdout.strip()

            # T-1469: a failed list is different from a successful list with no other claim.
            from unittest.mock import patch
            root = repo / '.sdlc'

            def unavailable(*args):
                raise Fail('list unavailable')

            with patch.dict(vars(tickets), ticket_set=unavailable):
                for action in ('release', 'close'):
                    warning = label_sources(root, {'source_issues': ['43']}, action)
                    expect(f'(T-1469) {action} cannot tell who holds #43: {warning!r}',
                           '#43' in warning and 'list unavailable' in warning and 'other tickets' in warning
                           and 'mark 43 free' not in warning)

            # Only the flat layout keeps drafts at the top. A sibling really is loose.
            with tempfile.TemporaryDirectory() as flat:
                state = pathlib.Path(flat) / '.sdlc'
                (state / 'drafts').mkdir(parents=True)
                (state / 'extra').mkdir()
                expect('(T-1469) flat check warns only for extra beside drafts', top_level_strays(state) == ['extra'])
                with patch.dict(vars(tickets), TOP_ALLOWED=tuple(x for x in TOP_ALLOWED if x != 'drafts')):
                    expect('(T-1469) removing the flat exception must expose drafts',
                           top_level_strays(state) == ['drafts', 'extra'])

            (ghd / 'cloud').write_text('')
            p = tk(here, 'new', 'feature', 'cloud-idea', 'Cloud idea')
            d = drafts / 'cloud-idea.md'
            dt = d.read_text(encoding='utf-8') if d.is_file() else ''
            dm = parse(dt) or {}
            expect(f'(T-1048) cloud new writes docs/work/drafts/cloud-idea.md and exits 0: rc={p.returncode} '
                   f'{p.stdout!r} {p.stderr!r}', p.returncode == 0 and p.stdout.strip().endswith('drafts/cloud-idea.md'))
            expect(f'(T-1048) the draft holds type, slug, title and size, no id or issue, and the goal text: {dt!r}',
                   {k: dm.get(k) for k in DRAFT_KEYS} == {'type': 'feature', 'slug': 'cloud-idea',
                                                          'title': 'Cloud idea', 'size': 'L2'}
                   and 'id' not in dm and 'issue' not in dm
                   and section(dt, 'Goal') == 'One or two sentences: the outcome, not the method.')
            expect(f'(T-1048) cloud new says on stderr it wrote a draft to commit and push: {p.stderr!r}',
                   any('draft' in ln and 'commit and push' in ln and 'claude/' in ln for ln in p.stderr.splitlines()))
            expect(f'(T-1048) cloud new leaves no id ref, issue or numbered folder: {id_refs()!r} {remote()!r} '
                   f'{numbered()!r}', not id_refs() and not remote() and not numbered())
            reserved = tk(here, 'new', 'feature', 'handoff', 'Reserved')
            expect(f'(T-1469) refuse a draft named handoff before check and apply: {reserved!r}',
                   reserved.returncode == 1 and 'handoff.md' in reserved.stderr and not (drafts / 'handoff.md').exists())
            p = tk(here, 'check')
            expect(f'(T-1048) check reports nothing for docs/work/drafts/: rc={p.returncode} {p.stdout!r} {p.stderr!r}',
                   p.returncode == 0 and 'drafts' not in p.stdout + p.stderr)
            with tempfile.TemporaryDirectory(prefix='tickets-drafts-mut.') as mt:
                why = ti.mutant_copy(here, pathlib.Path(mt), 'tickets.py', 'path, note = write_' + 'draft(root, *args)',
                                     'raise  # the draft write removed')
                p = None if why else tk(pathlib.Path(mt) / 'plugin' / 'scripts', 'new', 'idea', 'mut-idea', 'Mutant')
                expect(f'(T-1048) control: a copy with the draft write removed exits 1 with the T-1013 refusal and '
                       f'writes no draft: {why or (p.returncode, p.stdout, p.stderr)!r}',
                       p is not None and p.returncode == 1 and p.stderr.strip() == ti.CLOUD_REFUSAL
                       and not (drafts / 'mut-idea.md').exists())
            (ghd / 'cloud').unlink()
            d.write_text(dt.replace('One or two sentences: the outcome, not the method.', 'Cloud goal text.', 1)
                         .replace('size: L2', 'size: L3', 1), encoding='utf-8')
            (drafts / 'second-idea.md').write_text('---\ntype: bug\nslug: second-idea\ntitle: "Second idea"\n'
                                                   'size: L1\n---\n\n## Goal\nSecond goal text.\n', encoding='utf-8')
            bad = '---\ntype: epic\nslug: other\nsize: L2\n---\n\n## Goal\nBad.\n'
            (drafts / 'bad.md').write_text(bad, encoding='utf-8')
            p = tk(here, 'drafts')
            expect(f'(T-1048) drafts lists the two good drafts, refuses bad.md by name and writes nothing: '
                   f'rc={p.returncode} {p.stdout!r} {p.stderr!r}',
                   p.returncode == 1 and p.stdout.splitlines() == [
                       'file docs/work/drafts/cloud-idea.md -> feature cloud-idea "Cloud idea"',
                       'file docs/work/drafts/second-idea.md -> bug second-idea "Second idea"',
                       'dry run: 2 to file; nothing written']
                   and p.stderr.startswith('refused docs/work/drafts/bad.md: ') and not remote() and not numbered())
            p = tk(here, 'drafts', '--apply')
            rows = remote().get('issues.json', [])
            rm = (repo / 'docs' / 'work' / 'ROADMAP.md')
            rm = rm.read_text(encoding='utf-8') if rm.is_file() else ''
            h1 = repo / 'docs' / 'work' / '0001-cloud-idea' / 'handoff.md'
            h1 = h1.read_text(encoding='utf-8') if h1.is_file() else ''
            expect(f'(T-1048) drafts --apply files two numbered tickets with issues and refuses bad.md by name: '
                   f'rc={p.returncode} {p.stdout!r} {p.stderr!r} {numbered()!r}',
                   p.returncode == 1 and numbered() == ['0001-cloud-idea', '0002-second-idea']
                   and [r['title'] for r in rows] == ['T-0001: Cloud idea', 'T-0002: Second idea']
                   and p.stderr.strip().startswith('refused docs/work/drafts/bad.md: ')
                   and 'filed docs/work/drafts/cloud-idea.md -> T-0001 #1 ' in p.stdout)
            expect(f'(T-1048) the filed ticket and its issue keep the draft goal and size: {h1!r}',
                   'issue: 1\n' in h1 and section(h1, 'Goal') == 'Cloud goal text.' and parse(h1).get('size') == 'L3'
                   and rows and 'Cloud goal text.' in rows[0]['body'] and 'size:L3' in ti.label_names(rows[0]))
            expect(f'(T-1048) drafts --apply removes both filed drafts and leaves bad.md as it was: '
                   f'{sorted(x.name for x in drafts.iterdir()) if drafts.is_dir() else None}',
                   not d.exists() and not (drafts / 'second-idea.md').exists()
                   and (drafts / 'bad.md').read_text(encoding='utf-8') == bad)
            expect(f'(T-1048) drafts --apply refreshes the roadmap with both tickets: {rm!r}',
                   '| T-0001 |' in rm and '| T-0002 |' in rm)

            # A local third ticket with an unknown dependency makes release print a warning.
            claimed = tk(here, 'claim', 'T-0001', '--by', 'tester')
            other = drafts.parent / '0003-other'
            other.mkdir()
            (other / 'handoff.md').write_text(h1.replace('T-0001', 'T-0003').replace('cloud-idea', 'other')
                                              .replace('depends: []', 'depends: [T-9999]').replace('issue: 1\n', ''), encoding='utf-8')
            released = tk(here, 'release', 'T-0001')
            lines = released.stdout.splitlines()
            expect(f'(T-1469) release names its issue before the other ticket warning: {claimed!r} {released!r}',
                   claimed.returncode == released.returncode == 0 and len(lines) > 1 and lines[0].endswith('; issue #1')
                   and any('warning:' in line and 'T-9999' in line for line in lines[1:])
                   and all('issue #1' not in line for line in lines[1:]))

    # T-0877: tickets.py and lanes.py run from an older install folder in the plugin cache, beside a newer one, refuse a
    # state-changing command with exit 2 naming the restart; a read-only one (check, list) warns and runs, and
    # SDLC_ALLOW_STALE_PLUGIN=1 runs a state-changing one with the warning only. lanes.py keeps its case here (T-0873).
    if shutil.which('git') is not None:
        with tempfile.TemporaryDirectory(prefix='tickets-stale.') as t:
            t = pathlib.Path(os.path.realpath(t))
            have = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
            vp = have.split('.')
            nxt = '.'.join(vp[:-1] + [str(int(vp[-1]) + 1)])
            cache = t / 'cache'
            shutil.copytree(PLUGIN, cache / have, ignore=shutil.ignore_patterns('bench', '__pycache__', 'node_modules'))
            (cache / nxt / '.claude-plugin').mkdir(parents=True)
            (cache / nxt / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'version': nxt}), encoding='utf-8')
            senv = {k: v for k, v in os.environ.items()
                    if not k.startswith(('SDLC_', 'GIT_')) and k not in ('PYTHONPATH', 'CLAUDE_PLUGIN_ROOT')}
            senv.update(SDLC_PLUGIN_CACHE=str(cache), GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
            repo = t / 'repo'
            subprocess.run(['git', 'init', '-q', '-b', 'main', str(repo)], env=senv, check=True)
            subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q',
                            '--allow-empty', '--no-verify', '-m', 'x'], env=senv, check=True)
            (repo / '.sdlc').mkdir()
            (repo / '.sdlc' / 'config').write_text('# stale selftest\n', encoding='utf-8')
            line = 'sdlc %s in use; %s installed: re-resolve the scripts path (%s/scripts)' % (have, nxt, cache / nxt)
            restart = 'restart the session to load sdlc %s' % nxt

            def old(script, *args, **env):
                return subprocess.run([sys.executable, str(cache / have / 'scripts' / script)] + list(args), cwd=str(repo),
                                      env=dict(senv, **env), capture_output=True, text=True)
            for script, write, read in (('tickets.py', ('roadmap',), ('check',)),
                                        ('lanes.py', ('open', 'live-x', '--kind', 'live', '--dry-run'), ('list',))):
                p = old(script, *write)
                expect(f'stale: {script} {write[0]} from an older cache folder exits 2 naming the newer version and the restart: '
                       f'rc={p.returncode} {p.stdout!r} {p.stderr!r}',
                       p.returncode == 2 and line in p.stderr and restart in p.stderr
                       and 'SDLC_ALLOW_STALE_PLUGIN=1' in p.stderr and not p.stdout.strip())
                p = old(script, *read)
                expect(f'stale: {script} {read[0]} (read-only) from an older cache folder warns and runs: '
                       f'rc={p.returncode} {p.stderr!r}',
                       p.returncode == 0 and p.stderr.count(line) == 1 and 'refusing' not in p.stderr)
                p = old(script, *write, SDLC_ALLOW_STALE_PLUGIN='1')
                expect(f'stale: SDLC_ALLOW_STALE_PLUGIN=1 runs {script} {write[0]} from an older cache folder with the '
                       f'warning only: rc={p.returncode} {p.stderr!r}',
                       p.returncode == 0 and p.stderr.count(line) == 1 and 'refusing' not in p.stderr)
