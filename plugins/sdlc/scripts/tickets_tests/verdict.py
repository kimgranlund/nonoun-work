import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
from tickets import (GIT_ENV_DROP, follow_digest, layout_paths, load, move_records, outside_refs, records_of)


def selftest(close_one, edit, expect, filer, fresh, notes, run, snap, status):
    # ---- T-0543: the default close gates on the verifier verdict and appends ## Outcome; T-0529 placeholder gate;
    # T-0535 citation_skip; runtime records are read and never cite ----
    with tempfile.TemporaryDirectory() as tmp:
        genv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}

        def g(cwd, *args):
            return subprocess.run(['git', '-C', str(cwd), *args], env=genv, capture_output=True, text=True)

        def vres(verdict, state='pass', note='None'):
            return (f'<!-- role=verifier level=L2 model=sonnet effort=high -->\n## Verdict\n{verdict}\n\n## Criteria\n'
                    f'- #1 `make test` passes: {state}. Evidence: ran it.\n\n## Out of scope changes\nNone.\n\n'
                    f'## For the next attempt\nNone\n\n## Notes\n{note}\n')

        def oc_root(name, verdicts=('pass',), skipped='', note='None', legacy=False, kind='feature', slug='tk',
                    numbered=False, cfg='', git=False, lane=True):
            """A ticket whose records sit under <root>/runtime/tasks/<slug> (legacy: in the task folder): one
            step-<n>/ per verdict (None: a builder result only), lane full, the planner skipped."""
            r = pathlib.Path(tmp) / f'oc-{name}' / '.sdlc'
            if cfg:
                r.mkdir(parents=True)
                (r / 'config').write_text(cfg, encoding='utf-8')
            rc, out, err = run(r, 'new', (kind, slug, 'Tk'), numbered=numbered)
            if rc:
                raise AssertionError(f'selftest fixture {name} not made: {err}')
            d = pathlib.Path(out).parent
            rec = d if legacy else r / 'runtime' / 'tasks' / d.name
            for i, v in enumerate(verdicts, 1):
                (rec / f'step-{i}').mkdir(parents=True, exist_ok=True)
                (rec / f'step-{i}' / 'builder-L3.md').write_text('', encoding='utf-8')
                if v is not None:
                    (rec / f'step-{i}' / 'verifier-L2.md').write_text(
                        vres(v, 'pass' if v == 'pass' else 'fail', note), encoding='utf-8')
            (d / 'skips.md').write_text('# Skips\n\n' + ('## Lane\n- lane: full; point: p; reasons: r\n\n' if lane else '')
                                        + '## Skipped\n'
                                        '- skip: planner; step: all; reason: no plan; decided: lane\n' + skipped,
                                        encoding='utf-8')
            if not legacy:
                (r / 'runtime' / '.gitignore').write_text('*\n', encoding='utf-8')
            if git:
                g(r.parent, 'init', '-q')
                g(r.parent, 'config', 'user.email', 't@t')
                g(r.parent, 'config', 'user.name', 't')
                g(r.parent, 'add', '-A')
                g(r.parent, 'commit', '-qm', 'base')
                (rec / 'base-sha').write_text(g(r.parent, 'rev-parse', 'HEAD').stdout, encoding='utf-8')
            run(r, 'roadmap')
            return r, d

        def handoff(d):
            for p in (d / 'handoff.md', d.parent / ('.' + d.name) / 'handoff.md'):
                if p.is_file():
                    return p.read_text(encoding='utf-8')
            return ''

        have_git = shutil.which('git') is not None
        if have_git:  # (T-0662) verifier notes naming repo and lane paths reach NOTES.md and the Outcome relative
            rtop = pathlib.Path(tmp) / 'oc-rel'
            rlanes = rtop.parent / (rtop.name + '.wt')
            r, d = oc_root('rel', git=True, note=f'- note: see {rtop}/src/a.py:3\n- note: see {rlanes}/wave6/b.py')
            rc, out, err = run(r, 'close', ('tk',), filer=False)
            notes_t = layout_paths(r).notes.read_text(encoding='utf-8') if layout_paths(r).notes.is_file() else ''
            otext = handoff(d).partition('\n## Outcome\n')[2]
            expect(f'(T-0662) close writes src/a.py:3 and wave6:b.py into NOTES.md and the Outcome, no absolute '
                   f'prefix: rc={rc} {err!r} notes={notes_t!r} outcome={otext!r}',
                   rc == 0 and all('src/a.py:3' in x and 'wave6:b.py' in x and str(rtop) not in x
                                   and os.path.realpath(rtop) not in x and str(rlanes) not in x
                                   for x in (notes_t, otext)))
            dirty = layout_paths(r).notes
            for body, want in (('# Notes\n\n- note: see /Users/x/repo/a.py\n', True), ('# Notes\n\n- note: clean\n', False)):
                dirty.write_text(body, encoding='utf-8')
                g(r.parent, 'add', '-A')
                g(r.parent, 'commit', '-qm', 'notes')
                rc, out, err = run(r, 'check')
                expect(f'(T-0662) check {"warns on" if want else "is silent for"} a tracked notes.md '
                       f'{"holding /Users/x/repo/a.py" if want else "with no absolute path"}: rc={rc} {out!r} {err!r}',
                       rc == 0 and ('absolute path in a tracked work record' in out) == want
                       and (not want or '.sdlc/notes.md:3: absolute path' in out))
        if have_git:  # (T-0767) a sibling workspace or a home-directory path outside the repo is written relative to it
            wtop = pathlib.Path(tmp) / 'oc-ws'
            wsib = wtop.parent / 'oc-ws-sib'
            with tempfile.TemporaryDirectory() as fake_home:
                hsib = pathlib.Path(fake_home) / 'Projects' / 'other' / 'lib'
                old_home = os.environ.get('HOME')
                os.environ['HOME'] = fake_home
                try:
                    r, d = oc_root('ws', git=True, note=f'- note: see {wsib}/src/c.py:5\n- note: see {hsib}/d.py:7')
                    hand = d / 'handoff.md' if (d / 'handoff.md').is_file() else d.parent / ('.' + d.name) / 'handoff.md'
                    hand.write_text(hand.read_text(encoding='utf-8') + '\nSee /Users/x/repo/a.py\n', encoding='utf-8')
                    rc, out, err = run(r, 'close', ('tk',), filer=False)
                    notes_t = layout_paths(r).notes.read_text(encoding='utf-8') if layout_paths(r).notes.is_file() else ''
                    otext = handoff(d).partition('\n## Outcome\n')[2]
                    want = (f'../oc-ws-sib/src/c.py:5', os.path.relpath(os.path.realpath(hsib), os.path.realpath(wtop)) + '/d.py:7')
                finally:
                    if old_home is None:
                        os.environ.pop('HOME', None)
                    else:
                        os.environ['HOME'] = old_home
            expect(f'(T-0767) close writes a sibling workspace and a home-directory path relative to the repo into '
                   f'NOTES.md, and no absolute prefix reaches NOTES.md or the Outcome: rc={rc} {err!r} want={want!r} notes={notes_t!r} '
                   f'outcome={otext!r}',
                   rc == 0 and all(w in notes_t for w in want)
                   and all(str(a) not in x and os.path.realpath(a) not in x
                           for x in (notes_t, otext) for a in (wsib, hsib)))
            expect(f'(T-0767) close warns on an absolute path left in the closed handoff: {out!r}',
                   'absolute path in a tracked work record' in out and '/handoff.md:' in out)
        # (T-0543 outcome) a close over a passing verifier appends ## Outcome: lane, verdict, Check and Commits lines
        r, d = oc_root('outcome', git=have_git)
        with (records_of(d) / 'skips.md').open('a', encoding='utf-8') as f:  # as lanes.py finish --approved leaves it (T-1297)
            f.write('loosened check approved: me: why: a.py: a limit\n')
        if have_git:
            (r.parent / 'x.txt').write_text('x\n', encoding='utf-8')
            g(r.parent, 'add', 'x.txt')
            g(r.parent, 'commit', '-qm', 'T-0001: add x')
            (r.parent / 'y.txt').write_text('y\n', encoding='utf-8')
            g(r.parent, 'add', 'y.txt')
            g(r.parent, 'commit', '-qm', 'chore: unrelated')
        rc, out, err = run(r, 'close', ('tk',), filer=False, changed='added x')
        text = handoff(d)
        expect(f'(T-0543 outcome) a passing verifier closes with ## Outcome: rc={rc} {out!r} {err!r} {text!r}',
               rc == 0 and status(r, 'tk') == 'done' and '\n## Outcome\n\n' in text and '## Closed' not in text
               and ' · lane: full L2 · verdict: pass · verifier: verifier-L2 (sonnet) · base: ' in text
               and '\n- Changed: added x\n' in text and '\n- Check: step-1#1 `make test` passes: pass\n' in text
               and '\n- Deviation: loosened check approved: me: why: a.py: a limit\n' in text
               and '\n- Commits: ' in text and out == 'T-0001 done; follow-up ticket: none; 0 follow-up(s) appended to notes.md')
        if have_git:
            expect(f'(T-0543 outcome) Commits keeps only the ticket\'s own subjects: {text!r}',
                   re.search(r'\n- Commits: [0-9a-f]{7} T-0001: add x\n', text) is not None and 'unrelated' not in text)
        if have_git:
            # (T-0559) a solo lane records no base-sha, only its *.dispatch.json base_sha: close reads that
            r, d = oc_root('solo-base', git=True)
            rec = r / 'runtime' / 'tasks' / 'tk'
            sha = (rec / 'base-sha').read_text(encoding='utf-8').strip()
            (rec / 'base-sha').unlink()
            (rec / 'verifier-L2.dispatch.json').write_text(json.dumps({'role': 'verifier', 'base_sha': 'f' * 40}),
                                                           encoding='utf-8')
            (rec / '0001-solo-L2.dispatch.json').write_text(json.dumps({'role': 'solo', 'base_sha': sha}),
                                                            encoding='utf-8')
            (r.parent / 'x.txt').write_text('x\n', encoding='utf-8')
            g(r.parent, 'add', 'x.txt')
            g(r.parent, 'commit', '-qm', 'T-0001: add x')
            rc, out, err = run(r, 'close', ('tk',), filer=False)
            text = handoff(d)
            expect(f'(T-0559) a solo dispatch base_sha gives the Outcome its base and Commits: rc={rc} {err!r} {text!r}',
                   rc == 0 and f'· base: {sha[:12]}\n' in text
                   and re.search(r'\n- Commits: [0-9a-f]{7} T-0001: add x\n', text) is not None)

        # (T-0543 verdict gate) a failing newest verifier refuses and writes nothing, --force included
        r, d = oc_root('fail', verdicts=('pass', 'fail'))
        for kw in ({}, {'force': True}, {'dry_run': True}):
            before = snap(r)
            rc, out, err = run(r, 'close', ('tk',), filer=False, **kw)
            expect(f'(T-0543 verdict gate) a failing step-2 verifier refuses {kw}: rc={rc} {out!r} {err!r}',
                   rc == 1 and 'step-2: ' in err and 'step-2/verifier-L2.md verdict fail' in err and '--reason' in err
                   and err.endswith('nothing written') and snap(r) == before and status(r, 'tk') == 'proposed')
        # (T-0543 verdict gate) no verifier result refuses, naming the records dir
        r, d = oc_root('none', verdicts=(None,), lane=False)
        before = snap(r)
        rc, out, err = run(r, 'close', ('tk',), filer=False)
        expect(f'(T-0543 verdict gate) no verifier result refuses, naming the records dir: rc={rc} {err!r}',
               rc == 1 and f'no verifier result in {r / "runtime" / "tasks" / "tk" / "step-1"}' in err
               and snap(r) == before)
        # (T-0543 verdict gate) a covering skip entry closes a failed step: verdict skipped (<reason>), one Deviation line
        r, d = oc_root('cover', verdicts=('pass', 'fail'),
                       skipped='- skip: verifier; step: 2; reason: loose end left open; decided: factory\n')
        rc, out, err = run(r, 'close', ('tk',), filer=False)
        text = handoff(d)
        expect(f'(T-0543 verdict gate) a skip entry over a failed step-2 verifier closes: rc={rc} {err!r} {text!r}',
               rc == 0 and 'verdict: skipped (loose end left open)' in text
               and '\n- Deviation: step 2 verifier skipped: loose end left open\n' in text
               and '\n- Check: step-2#1 `make test` passes: fail\n' in text)

        # (T-0543 notes) the verifier Notes lines are the follow-ups, and --ticket files one
        r, d = oc_root('notes', note='- decide: Add retry to fetch\n- note: keep the flag')
        rc, out, err = run(r, 'close', ('tk',), filer=False, dry_run=True)
        expect(f'(T-0543 notes) the dry run lists each verifier note: rc={rc} {out!r} {err!r}',
               rc == 0 and '1. decide: Add retry to fetch note' in out.splitlines()
               and '2. note: keep the flag note' in out.splitlines()
               and out.splitlines()[-1] == 'expect ' + follow_digest(['decide: Add retry to fetch', 'note: keep the flag']))
        rc, out, err = close_one(r, 1, slug='tk', filer=False)
        made = {s: m for s, m in load(r) if s != 'tk'}
        text = handoff(d)
        ctx = ''.join((r / s / 'handoff.md').read_text(encoding='utf-8') for s in made)
        expect(f'(T-0543 notes) --ticket 1 files the decide: note as a ticket: rc={rc} {out!r} {err!r} {text!r}',
               rc == 0 and list(made) == ['add-retry-to-fetch'] and 'Follow-up from T-0001 (verifier notes):' in ctx
               and '\n- Follow-up: decide: Add retry to fetch -> T-0002\n' in text
               and '\n- Follow-up: note: keep the flag -> notes.md\n' in text
               and (notes(r) or '').endswith('\n- note: keep the flag\n'))

        # (T-0543 reason) --reason writes an Outcome with closed by reason and no ## Closed, past a failing verifier
        r, d = oc_root('reason', verdicts=('fail',))
        rc, out, err = run(r, 'close', ('tk',), reason='done by T-0009')
        text = handoff(d)
        expect(f'(T-0543 reason) --reason writes the Outcome: rc={rc} {err!r} {text!r}',
               rc == 0 and 'verdict: closed by reason (done by T-0009)' in text and '## Closed' not in text
               and '\n- Changed: see commits\n- Commits: none\n' in text)
        before = snap(r)
        rc, _, err = run(r, 'close', ('tk',), reason='x', filer=True)
        expect(f'(T-0543 reason) --filer with --reason refuses: rc={rc} {err!r}', rc == 1 and '--filer' in err)

        # (T-0651) a reason close files the verifier notes and the handoff ## Follow-ups as a verified close does
        def reason_fu(name):
            r, d = oc_root(name, note='- note: a\n- decide: b')
            with (d / 'handoff.md').open('a', encoding='utf-8') as f:
                f.write('\n## Follow-ups\n- note: c\n')
            return r, d
        r, d = reason_fu('reason-fu')
        rc, out, err = run(r, 'close', ('tk',), reason='x')
        text, nt = handoff(d), notes(r) or ''
        expect(f'(T-0651) --reason appends three items to notes.md and three Follow-up lines: rc={rc} {out!r} {err!r} '
               f'{nt!r} {text!r}',
               rc == 0 and nt.endswith('\n- note: a\n- decide: b\n- note: c\n')
               and '\n- Follow-up: note: a -> notes.md\n- Follow-up: decide: b -> notes.md\n'
                   '- Follow-up: note: c -> notes.md\n' in text and 'verdict: closed by reason (x)' in text
               and '3 follow-up(s) appended to notes.md' in out)
        r, d = reason_fu('reason-fu-dry')
        before = snap(r)
        rc, out, err = run(r, 'close', ('tk',), reason='x', dry_run=True)
        token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 and out.splitlines()[-1].startswith('expect ') else ''
        expect(f'(T-0651) --reason --dry-run lists three items, ends with expect, writes nothing: rc={rc} {out!r} {err!r}',
               rc == 0 and bool(token) and '3 proposed follow-up(s)' in out and snap(r) == before)
        rc, out, err = run(r, 'close', ('tk',), reason='x', ticket=2, expect=token)
        made = fresh(r, {'tk'})
        text = handoff(d)
        expect(f'(T-0651) --reason --ticket 2 --expect files item 2 as a ticket: rc={rc} {out!r} {err!r} {made!r}',
               rc == 0 and list(made) == ['b'] and '\n- Follow-up: decide: b -> T-0002\n' in text
               and (notes(r) or '').endswith('\n- note: a\n- note: c\n'))

        # (T-0652) --lessons writes one `- Lessons:` line each after the Follow-up lines; none without the flag
        r, d = reason_fu('lessons')
        before = snap(r)
        rc, out, err = run(r, 'close', ('tk',), reason='x', lessons=['focus rings need forced-colors', ' '])
        expect(f'(T-0652) an empty --lessons refuses and writes nothing: rc={rc} {err!r}',
               rc == 1 and '--lessons' in err and snap(r) == before)
        rc, out, err = run(r, 'close', ('tk',), reason='x',
                           lessons=['focus rings need forced-colors', 'rtl: logical props'])
        text = handoff(d)
        outcome_tail = text.split('\n## Outcome\n', 1)[-1]
        expect(f'(T-0652) --reason --lessons twice writes two Lessons lines after the Follow-up lines: rc={rc} '
               f'{out!r} {err!r} {text!r}',
               rc == 0 and outcome_tail.count('- Lessons:') == 2
               and outcome_tail.endswith('- Follow-up: note: c -> notes.md\n'
                                         '- Lessons: focus rings need forced-colors\n- Lessons: rtl: logical props\n'))
        r, d = reason_fu('no-lessons')
        rc, out, err = run(r, 'close', ('tk',), reason='x')
        expect(f'(T-0652) a close without --lessons writes no Lessons line: rc={rc} {err!r}',
               rc == 0 and '- Lessons:' not in handoff(d))

        # (T-0529) a bug handoff still holding the template Repro prompt refuses; the filled-in one closes
        r, d = oc_root('ph', kind='bug', slug='bg')
        lines = (d / 'handoff.md').read_text(encoding='utf-8').split('\n')
        at = lines.index('## Repro') + 1
        lines[at] = '1. Exact command or steps, from a clean checkout.'
        (d / 'handoff.md').write_text('\n'.join(lines), encoding='utf-8')
        for kw in ({}, {'dry_run': True}, {'filer': True}):
            if kw.get('filer'):
                filer('filer-L1.md', 'None', 'None', slug='runtime/tasks/bg')(r)  # the filer result sits in the records dir
            before = snap(r)
            rc, out, err = run(r, 'close', ('bg',), **{'filer': False, **kw})
            expect(f'(T-0529) a template Repro line refuses {kw}: rc={rc} {out!r} {err!r}',
                   rc == 1 and f"bg/handoff.md:{at + 1}: still holds bug template placeholder text: "
                               f"'1. Exact command or steps, from a clean checkout.'" in err and '--reason' in err
                   and snap(r) == before)
        edit(r, 'bg', r'^1\. Exact command.*$', '1. run make test')
        rc, out, err = run(r, 'close', ('bg',), filer=False)
        expect(f'(T-0529) the filled-in bug ticket closes: rc={rc} {out!r} {err!r}', rc == 0 and status(r, 'bg') == 'done')

        # (T-0543 runtime) a runtime-only task folder (handoff.md and skips.md) closes with the verdict found
        r, d = oc_root('rt-only', git=have_git)
        rec = r / 'runtime' / 'tasks' / 'tk'
        names = sorted(p.name for p in d.iterdir())
        rc, out, err = run(r, 'close', ('tk',), filer=False)
        text = handoff(d)
        sha = (rec / 'base-sha').read_text(encoding='utf-8').strip()[:12] if have_git else 'none'
        expect(f'(T-0543 runtime) a runtime-only fixture closes with the verdict found: {names} rc={rc} {err!r} {text!r}',
               names == ['handoff.md', 'skips.md'] and (rec / 'step-1' / 'verifier-L2.md').is_file()
               and rc == 0 and 'verdict: pass' in text and f'· base: {sha}\n' in text)
        # (T-0543 runtime) a legacy in-place fixture still closes
        r, d = oc_root('legacy', legacy=True)
        rc, out, err = run(r, 'close', ('tk',), filer=False)
        expect(f'(T-0543 runtime) a legacy in-place fixture still closes: rc={rc} {err!r}',
               rc == 0 and (d / 'step-1' / 'verifier-L2.md').is_file() and 'verdict: pass' in handoff(d))
        expect('(T-0560) a legacy in-place fixture keeps its skips.md in the folder', (d / 'skips.md').is_file())
        # (T-0797, GitHub #83) a committed skips.md and deliverable stay in the closed folder; an uncommitted skips.md
        # moves to the records dir (T-0560), and the Outcome still reads the lane from it either way
        for label, kw in (('plain', {}), ('reason', {'reason': 'x'})):
            r, d = oc_root(f'skmv-{label}', numbered=True, git=have_git)
            if have_git:
                (d / 'triage.md').write_text('deliverable\n', encoding='utf-8')
                g(r.parent, 'add', '-A')
                g(r.parent, 'commit', '-qm', 'deliverable')
            rc, out, err = run(r, 'close', (d.name,), filer=False, **kw)
            cd = r / ('.' + d.name)
            sk = r / 'runtime' / 'tasks' / d.name / 'skips.md'
            if have_git:
                g(r.parent, 'add', '-A')
                tracked = g(r.parent, 'ls-files', '--', cd.relative_to(r.parent).as_posix()).stdout.split()
            else:
                tracked = [f'.sdlc/{cd.name}/{p.name}' for p in sorted(cd.iterdir())]
            want = [f'.sdlc/{cd.name}/{n}' for n in (('handoff.md', 'skips.md', 'triage.md') if have_git else ('handoff.md',))]
            expect(f'(T-0797 {label}) the closed folder keeps its committed files and moves an uncommitted skips.md: '
                   f'rc={rc} {err!r} {tracked}',
                   rc == 0 and tracked == want and sk.is_file() == (not have_git)
                   and '- lane: full;' in (sk if not have_git else cd / 'skips.md').read_text(encoding='utf-8')
                   and '· lane: full ' in handoff(d))

        # (T-0669) close moves an untracked solo dispatch record into the records dir and leaves no undotted folder; an
        # undotted leftover with no handoff.md empties into the records dir (a tracked file stays); check warns on one
        r, d = oc_root('dmv', numbered=True, git=have_git)
        (d / 'T-0001-solo.dispatch.json').write_text('{"name": "T-0001-solo"}\n', encoding='utf-8')
        rc, out, err = run(r, 'close', (d.name,), filer=False)
        rd = r / 'runtime' / 'tasks' / d.name
        expect(f'(T-0669) close moves the dispatch record to the records dir and leaves no undotted folder: rc={rc} {out!r} {err!r}',
               rc == 0 and not d.exists() and not list((r / ('.' + d.name)).glob('*.dispatch.json'))
               and (rd / 'T-0001-solo.dispatch.json').is_file() and f'moved {d.name}/T-0001-solo.dispatch.json to {rd}' in out)
        left = r / '0001-tk'
        left.mkdir()
        (left / 'T-0009-solo.dispatch.json').write_text('{}\n', encoding='utf-8')
        rc, out, err = run(r, 'check')
        expect(f'(T-0669) check warns on an undotted folder with no handoff.md: rc={rc} {out!r} {err!r}',
               rc == 0 and 'warning: 0001-tk: undotted folder with no handoff.md' in out)
        moved = move_records(left, every=True)
        expect(f'(T-0669) an undotted leftover empties into the records dir: {moved}',
               moved == [f'moved 0001-tk/T-0009-solo.dispatch.json to {rd}'] and (rd / 'T-0009-solo.dispatch.json').is_file()
               and not list(left.iterdir()))
        left.rmdir()
        if have_git:
            left.mkdir()
            (left / 'keep.md').write_text('kept\n', encoding='utf-8')
            g(r.parent, 'add', '--', left.relative_to(r.parent).as_posix())
            expect('(T-0669) a tracked file in an undotted folder never moves',
                   move_records(left, every=True) == [] and (left / 'keep.md').is_file())

        if have_git:
            # (T-0543 runtime) a cite under runtime/ is no citation; the same cite outside runtime/ is one
            r, d = oc_root('rt-cite', numbered=True, git=True)
            (r / 'runtime' / 'tasks' / d.name / 'trail.md').write_text(f'see .sdlc/{d.name}/handoff.md\n', encoding='utf-8')
            rc, out, err = run(r, 'close', (d.name,), filer=False)
            expect(f'(T-0543 runtime) a cite under runtime/ is no citation: rc={rc} {out!r} {err!r}',
                   rc == 0 and out.endswith('; moved to .0001-tk'))
            tr = pathlib.Path(tmp) / 'oc-trt' / '.sdlc'
            (tr / 'tickets' / '0001-tk').mkdir(parents=True)
            (tr / 'runtime' / 'tasks').mkdir(parents=True)
            (tr / 'runtime' / 'tasks' / 'x.md').write_text('see .sdlc/tickets/0001-tk/handoff.md\n', encoding='utf-8')
            (tr / 'cites.md').write_text('see .sdlc/tickets/0001-tk/handoff.md\n', encoding='utf-8')
            g(tr.parent, 'init', '-q')
            got = outside_refs(tr / 'tickets', '0001-tk', roadmap=tr / 'roadmap.md', scan=tr)[3]
            expect(f'(T-0543 runtime) under ticket_root: tickets the runtime dir is <scan>/runtime/: {got}',
                   got == ['.sdlc/cites.md'])

            # (T-0535) a citation_skip: inventory outside runtime/ is skipped and the close succeeds; unmarked, it refuses
            for label, cfg in (('marked', 'citation_skip: docs/inventory.md, other/*.md\n'), ('unmarked', '')):
                r, d = oc_root(f'cs-{label}', numbered=True, git=True, cfg=cfg)
                (r.parent / 'docs').mkdir()
                (r.parent / 'docs' / 'inventory.md').write_text(f'- .sdlc/{d.name}/handoff.md\n', encoding='utf-8')
                rc, dry, _ = run(r, 'close', (d.name,), filer=False, dry_run=True)
                before = snap(r)
                rc, out, err = run(r, 'close', (d.name,), filer=False)
                if label == 'marked':
                    expect(f'(T-0535) a citation_skip: inventory is skipped and the close succeeds: rc={rc} {out!r} '
                           f'{err!r} {dry!r}',
                           rc == 0 and out.endswith('; moved to .0001-tk; citation scan skipped (citation_skip): '
                                                    'docs/inventory.md')
                           and 'skip-cite docs/inventory.md' in dry.splitlines())
                else:
                    expect(f'(T-0535) unmarked, the same close refuses: rc={rc} {err!r}',
                           rc == 1 and 'docs/inventory.md' in err and '--rewrite-refs' in err and snap(r) == before)

        # (T-0543 check) check skips a closed .NNNN- folder whose records are absent, and flags an open-named done one
        r = pathlib.Path(tmp) / 'oc-check' / '.sdlc'
        run(r, 'new', ('feature', 'tk', 'Tk'), numbered=True)
        run(r, 'new', ('feature', 'tk2', 'Tk2'), numbered=True)
        for name in ('0001-tk', '0002-tk2'):
            edit(r, name, r'^status:\s*\S+', 'status: done')
            (r / name / 'skips.md').write_text('# Skips\n\n## Lane\n- lane: full; point: p; reasons: r\n', encoding='utf-8')
        (r / '0001-tk').rename(r / '.0001-tk')
        run(r, 'roadmap')
        rc, out, err = run(r, 'check')
        expect(f'(T-0543 check) check skips .0001-tk and flags the open-named done 0002-tk2: rc={rc} {err!r}',
               rc == 1 and err == '0002-tk2: skips.md records lane full but has no ## Skipped entry for planner')
