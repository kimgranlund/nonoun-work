import contextlib
import io
import json
import os
import pathlib
import shutil
import steps
import subprocess
from .fixtures import (BLOCKED, DEFECT, DONE, FAIL, PASS, S_HANDOFF, S_OLD, fixtures, hdr, nxt, run_main, snapshot, swap_v)
from steps import (base_sha, exec_toplevel, lane_action, owned, records_of, replan_used, skips_path, solo_report,
                   step_cap_approved, step_handoff)


def selftest(check):
    with fixtures(check) as f:
        tmp, count, solo_task, s_step = f.tmp, f.count, f.solo_task, f.s_step
        swap_refused = f.swap_refused

        # amend: a blocked builder's plan-defect note proposes one criterion amend for an unbuilt step;
        # steps.py amend applies it and records it as the task's one replan, next routes to it.
        A_OLD = 'test -f zzz-amend-old'
        A_HANDOFF = ('## Task goal\ng\n\n## Step 1: x\nlevel: L2\n### Do\nd\n### Acceptance criteria\n'
                     '- (guard) `test -d .`\n- `' + A_OLD + '` (old check)\n- prose line\n')
        A_NEW = '`test -f zzz-amend-new` (new check)'

        def amend_b(old=A_OLD, new=A_NEW):
            return (f'## Status\nblocked\n\n## Notes\nplan defect: c2 names the wrong file\n'
                    f'amend old: `{old}`\namend new: {new}\n')

        def a_task(files, task_files=(), task_handoff='## Goal\ng\n', n=1, root=None):
            """A task dir (under root, else tmp) with handoff.md, step-<n>/handoff.md and files in run order;
            task_files are task-dir results in run order."""
            count[0] += 1
            t = (root or tmp) / f'amend{count[0]}'
            d = t / f'step-{n}'
            d.mkdir(parents=True)
            (t / 'handoff.md').write_text(task_handoff, encoding='utf-8')
            (d / 'handoff.md').write_text(A_HANDOFF, encoding='utf-8')
            for where, fs in ((d, files), (t, task_files)):
                for name, text in fs:
                    (where / name).write_text(hdr(name, text), encoding='utf-8')
                if fs:
                    (where / 'runs.jsonl').write_text(''.join(f'{{"file": "{x}"}}\n' for x, _ in fs),
                                                      encoding='utf-8')
            return t, d

        def amend_refused(t, d, needle):
            before_h, before_t = ((x / 'handoff.md').read_text(encoding='utf-8') for x in (d, t))
            rc, out, err = run_main(['amend', str(d)])
            last = err.strip().splitlines()[-1] if err.strip() else ''
            return (rc == 1 and out == '' and needle in err
                    and last.startswith('plan defect: steps amend refused:')
                    and last.endswith('; replan this step (/chain 4.2)')
                    and (d / 'handoff.md').read_text(encoding='utf-8') == before_h
                    and (t / 'handoff.md').read_text(encoding='utf-8') == before_t)

        t, d = a_task([('builder-L2.md', amend_b())])
        rc, out, err = run_main(['amend', str(d)])
        want = A_HANDOFF.replace(f'- `{A_OLD}` (old check)', f'- {A_NEW}')
        task_text = (t / 'handoff.md').read_text(encoding='utf-8')
        first_ok = (rc == 0 and err == '' and (d / 'handoff.md').read_text(encoding='utf-8') == want
                    and out.strip() == f'steps amend: {d}: old `{A_OLD}` -> new {A_NEW}'
                    and task_text == f'## Goal\ng\n\n## Plan review\n- amend applied: step 1: old `{A_OLD}` -> new {A_NEW}\n')
        before = snapshot(t)
        rc, out, err = run_main(['amend', str(d)])
        check('(amend) applies one criterion',
              first_ok and rc == 0 and out.strip() == 'amend: already applied' and snapshot(t) == before)
        # a (red) line: a new span green now refuses; a (guard) line: a new span red now refuses
        R_A = A_HANDOFF.replace('- `' + A_OLD + '`', '- (red) `' + A_OLD + '`')
        t, d = a_task([('builder-L2.md', amend_b(new='(red) `test -f handoff.md` (new check)'))])
        (d / 'handoff.md').write_text(R_A, encoding='utf-8')
        red_green = amend_refused(t, d, '(red) green now')
        t, d = a_task([('builder-L2.md', amend_b('test -d .', '(guard) `test -f zzz-none`'))])
        guard_red = amend_refused(t, d, '(guard) red now')
        t, d = a_task([('builder-L2.md', amend_b(new='(red) `test -f zzz-amend-new` (new check)'))])
        (d / 'handoff.md').write_text(R_A, encoding='utf-8')
        rc, _, _ = run_main(['amend', str(d)])
        check('(amend) a (red) line runs its new spans red-first, a (guard) line green, a plain line not at all',
              red_green and guard_red and rc == 0 and first_ok)
        def red_amend(span):
            t, d = a_task([('builder-L2.md', amend_b(new=f'(red) `{span}` (new check)'))])
            (d / 'handoff.md').write_text(R_A, encoding='utf-8')
            return t, d
        for code in (126, 127):
            t, d = red_amend(f'sh -c "echo own-line >&2; exit {code}"')
            rc, _, _ = run_main(['amend', str(d)])
            check(f'(amend) T-1460: a program that ran and returned {code} is red', rc == 0)
        t, d = red_amend('./no-such-command.sh --x')
        check('(amend) T-1313: a new (red) line with a missing command is refused', amend_refused(t, d, '(red) could not run: ./no-such'))
        t, d = red_amend('sh -c "exit 3"')
        rc, _, _ = run_main(['amend', str(d)])
        check('(amend) T-1313: a new (red) line whose program ran and failed is accepted',
              rc == 0 and '(red) `sh -c "exit 3"`' in (d / 'handoff.md').read_text(encoding='utf-8'))
        check('(amend) refuses: the step is already built',
              amend_refused(*a_task([('builder-L2.md', DONE), ('builder-L2-2.md', amend_b())]), 'already built')
              and amend_refused(*a_task([('builder-L2.md', DONE), ('verifier-L1.md', FAIL),
                                         ('builder-L2-2.md', amend_b())]), 'already built')
              and amend_refused(*a_task([('verifier-L1.md', FAIL), ('builder-L2.md', amend_b())]),
                                'already built'))
        A_PLAN = '## Steps\n## Step 1: x\nlevel: L2\n'
        other = '## Goal\ng\n\n## Plan review\n- amend applied: step 2: old `x` -> new `y`\n'
        check('(amend) refuses: the task already used its one replan',
              amend_refused(*a_task([('builder-L2.md', amend_b())],
                                    [('planner-L2.md', A_PLAN), ('planner-L3.md', A_PLAN)]),
                            'already used its one replan')
              and amend_refused(*a_task([('builder-L2.md', amend_b())], task_handoff=other),
                                'already used its one replan'))
        check('(amend) refuses: one amend per step, a note with no pair, a note that is not a plan defect',
              amend_refused(*a_task([('builder-L2.md', amend_b()), ('builder-L2-2.md', amend_b())]),
                            'one amend per step')
              and amend_refused(*a_task([('builder-L2.md', BLOCKED)]), 'no single amend old:')
              and amend_refused(*a_task([('builder-L2.md', amend_b().replace('plan defect:', 'other:'))]),
                                'plan defect:'))

        def a_next(d, want):
            rc, out, err = run_main(['next', str(d)])
            return rc == 0 and out.splitlines()[:1] == [want]
        t, d = a_task([('builder-L2.md', amend_b())])
        routes = a_next(d, 'amend L2')
        run_main(['amend', str(d)])
        routes = routes and a_next(d, 'rebuild L2')
        t, d = a_task([('builder-L2.md', amend_b())], [('planner-L2.md', A_PLAN), ('planner-L3.md', A_PLAN)])
        routes = routes and a_next(d, 'replan')
        t, d = a_task([('builder-L2.md', amend_b())], task_handoff=other)
        routes = routes and a_next(d, 'replan')
        t, d = a_task([('builder-L2.md', amend_b()), ('builder-L2-2.md', amend_b())])
        routes = routes and a_next(d, 'replan')
        t, d = a_task([('builder-L2.md', DONE), ('builder-L2-2.md', amend_b())])
        check('(amend) next routes', routes and a_next(d, 'replan'))

        # T-0765 (issue #73): a (red) criterion whose spans exit 0 at the base commit (run in a throwaway worktree
        # there, never taken from a checkpoint line) may be retagged (guard) by amend even after the task's one
        # replan, and the retag does not spend the replan. retag.txt is committed at base; new.txt only exists now.
        rt_repo = tmp / 'retag-repo'
        rt_repo.mkdir()
        rt_g = ['git', '-C', str(rt_repo), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(['git', 'init', '-q', str(rt_repo)], check=True, capture_output=True)
        (rt_repo / 'retag.txt').write_text('b\n', encoding='utf-8')
        subprocess.run(rt_g + ['add', 'retag.txt'], check=True, capture_output=True)
        subprocess.run(rt_g + ['commit', '-q', '-m', 'base'], check=True, capture_output=True)
        rt_base = subprocess.run(['git', '-C', str(rt_repo), 'rev-parse', 'HEAD'], check=True, capture_output=True,
                                 text=True).stdout.strip()
        (rt_repo / 'new.txt').write_text('n\n', encoding='utf-8')
        (rt_repo / 'sdlc').mkdir()
        RT_SPAN, RT_NEWSPAN = 'test -f retag.txt', 'test -f new.txt'

        def rt_line(span=RT_SPAN, tag='(red)'):
            return f'{tag} `{span}` (old check)'

        def rt_control(d, span=RT_SPAN, result='green', line=None):
            import hashlib
            line = line or f'- {rt_line(span)}'
            key = hashlib.sha256(f'{line}\n{span}'.encode('utf-8')).hexdigest()
            with (d / 'red-checkpoint.jsonl').open('a', encoding='utf-8') as f:
                f.write(json.dumps(dict(type='control', criterion_sha256=key, base_sha=rt_base, at_sha=rt_base,
                                        criterion=line, span=span, exit=0 if result == 'green' else 1,
                                        result=result, phase='pre-edit')) + '\n')

        def rt_task(span=RT_SPAN, control=None, task_handoff=other, root=rt_repo / 'sdlc', recorded=rt_base, row=None):
            t, d = a_task([('builder-L2.md', amend_b(span, rt_line(span, '(guard)')))], task_handoff=task_handoff,
                          root=root)
            if recorded:  # T-0988: a retag needs the base dispatch.py recorded
                (d / 'builder-L2.dispatch.json').write_text(json.dumps({'role': 'builder', 'base_sha': recorded}),
                                                            encoding='utf-8')
            if row:  # T-0988: the base_sha run.sh puts on its runs.jsonl builder row
                with (d / 'runs.jsonl').open('a', encoding='utf-8') as fh:
                    fh.write(json.dumps({'role': 'builder', 'file': 'builder-L2.md', 'base_sha': row}) + '\n')
            (d / 'handoff.md').write_text(A_HANDOFF.replace(f'- `{A_OLD}` (old check)', f'- {rt_line(span)}'),
                                          encoding='utf-8')
            if control is not None:
                rt_control(d, span, **control)
            return t, d

        gone = tmp / 'retag-gone'  # T-1262: another worktree whose folder is missing stays registered
        subprocess.run(rt_g + ['worktree', 'add', '-q', '--detach', str(gone)], check=True, capture_output=True)
        shutil.rmtree(gone)
        t, d = rt_task()
        offered = a_next(d, 'amend L2')
        want = (d / 'handoff.md').read_text(encoding='utf-8').replace(rt_line(), rt_line(tag='(guard)'))
        rc, out, err = run_main(['amend', str(d)])
        task_text = (t / 'handoff.md').read_text(encoding='utf-8')
        applied = (rc == 0 and (d / 'handoff.md').read_text(encoding='utf-8') == want
                   and task_text.count('amend applied:') == 1
                   and f'- retag applied: step 1: old `{RT_SPAN}` -> new {rt_line(tag="(guard)")}' in task_text)
        before = snapshot(t)
        rc, out, err = run_main(['amend', str(d)])
        check('(amend) T-0765: a (red) line green at base retags to (guard) after the replan is spent, '
              'records retag applied:, and a rerun is already applied',
              applied and rc == 0 and out.strip() == 'amend: already applied' and snapshot(t) == before)
        check('(amend) T-1262: the base run keeps the registration of a missing worktree it does not own',
              'retag-gone' in subprocess.run(rt_g + ['worktree', 'list'], capture_output=True, text=True).stdout)
        check('(amend) T-0765: next offers amend for a retag pair after the replan is spent', offered)
        t, d = rt_task(task_handoff='## Goal\ng\n')
        rc, _, _ = run_main(['amend', str(d)])
        check('(amend) T-0765: the retag does not count against the replan budget', rc == 0 and replan_used(d) is None)
        check('(amend) T-0765: a retag refuses a span red at base even with a forged green checkpoint line, '
              'a red pre-edit control at base, and no base outside git',
              amend_refused(*rt_task(RT_NEWSPAN, {}), 'is not green at base')
              and amend_refused(*rt_task(control={'result': 'red'}), 'recorded `test -f retag.txt` red')
              and amend_refused(*rt_task(root=None), 'outside git'))

        # T-0973: the retag base comes from the dispatch record. flag.txt exists at ancestor A, is deleted at the real
        # base B and restored by the build; a `base: A` line (or a rewritten base-sha) would make `test -f flag.txt`
        # green at the named base, but dispatch.py recorded B, so the retag refuses.
        fg_repo = tmp / 'forge-repo'
        fg_repo.mkdir()
        fg_g = ['git', '-C', str(fg_repo), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(['git', 'init', '-q', str(fg_repo)], check=True, capture_output=True)

        def fg_commit(msg):
            subprocess.run(fg_g + ['add', '-A'], check=True, capture_output=True)
            subprocess.run(fg_g + ['commit', '-q', '-m', msg], check=True, capture_output=True)
            return subprocess.run(fg_g + ['rev-parse', 'HEAD'], check=True, capture_output=True, text=True).stdout.strip()
        (fg_repo / 'flag.txt').write_text('f\n', encoding='utf-8')
        fg_a = fg_commit('A')
        (fg_repo / 'flag.txt').unlink()
        fg_b = fg_commit('B')
        (fg_repo / 'flag.txt').write_text('f\n', encoding='utf-8')
        fg_commit('C')
        (fg_repo / 'sdlc').mkdir()
        FG_SPAN = 'test -f flag.txt'

        def fg_task(named=None, stored=None, recorded=fg_b, row=None):
            t, d = a_task([('builder-L2.md', amend_b(FG_SPAN, rt_line(FG_SPAN, '(guard)')))], root=fg_repo / 'sdlc')
            h = A_HANDOFF.replace(f'- `{A_OLD}` (old check)', f'- {rt_line(FG_SPAN)}')
            (d / 'handoff.md').write_text(h + (f'base: {named}\n' if named else ''), encoding='utf-8')
            if stored:
                (d / 'base-sha').write_text(stored + '\n', encoding='utf-8')
            if recorded:
                (d / 'builder-L2.dispatch.json').write_text(json.dumps({'role': 'builder', 'base_sha': recorded}),
                                                            encoding='utf-8')
            if row:  # T-0988: the base_sha run.sh puts on its runs.jsonl builder row
                with (d / 'runs.jsonl').open('a', encoding='utf-8') as fh:
                    fh.write(json.dumps({'role': 'builder', 'file': 'builder-L2.md', 'base_sha': row}) + '\n')
            return t, d
        check('(amend) T-0973: a retag refuses a base: line or a rewritten base-sha naming an older ancestor than '
              'the dispatch-recorded base, and the honest base is still refused as red',
              amend_refused(*fg_task(named=fg_a), 'is not the base dispatch.py recorded')
              and amend_refused(*fg_task(stored=fg_a), 'is not the base dispatch.py recorded')
              and amend_refused(*fg_task(stored=fg_b), 'is not green at base'))
        # T-0988: with no dispatch record (a run.sh-only flow) run.sh keeps no base a builder cannot write, so a
        # `base: A` line or a rewritten base-sha naming the older ancestor proves nothing and the retag refuses.
        check('(amend) T-0988: with no dispatch record a retag refuses a base: line or a rewritten base-sha, '
              'even one naming an ancestor where the span is green',
              amend_refused(*fg_task(named=fg_a, recorded=None), 'no builder or solo dispatch record')
              and amend_refused(*fg_task(stored=fg_a, recorded=None), 'no builder or solo dispatch record')
              and amend_refused(*rt_task(recorded=None), 'no builder or solo dispatch record'))
        # T-0988 replan: a run.sh-only flow (the Codex backend) has no dispatch record but run.sh records the base it
        # resolved as base_sha on its runs.jsonl builder row. The honest base applies; a forged base: line or
        # rewritten base-sha that matches no recorded base still refuses.
        check('(amend) T-0988: with no dispatch record and a runs.jsonl builder row naming the honest base, a forged '
              'base: line or rewritten base-sha naming an older ancestor still refuses',
              amend_refused(*fg_task(named=fg_a, recorded=None, row=fg_b), 'is not the base dispatch.py recorded')
              and amend_refused(*fg_task(stored=fg_a, recorded=None, row=fg_b), 'is not the base dispatch.py recorded'))
        t, d = rt_task(recorded=None, row=rt_base)
        rc, _, _ = run_main(['amend', str(d)])
        check('(amend) T-0988: with no dispatch record, a retag whose base equals the runs.jsonl base_sha applies',
              rc == 0)
        t, d = rt_task()
        rc, _, _ = run_main(['amend', str(d)])
        check('(amend) T-0973: a retag whose base equals the dispatch-recorded base still applies', rc == 0)

        # swap: a verifier's plan-defect fail proposes one criterion swap; steps.py swap applies it
        # after every check, next routes to it. Spans run from the step dir (tmp is outside git).
        # (a) a pair applies: only the target line changes, its indent and marker are kept
        d = s_step([('builder-L2.md', DONE), ('verifier-L1.md', swap_v())])
        rc, out, err = run_main(['swap', str(d)])
        want = S_HANDOFF.replace(f'  * `{S_OLD}` (old check)', '  * `test -f handoff.md` (new check)')
        check('swap: (a) a pair applies: only the target line changes, marker, indent, and the (guard) '
              'sibling kept, stdout names old and new',
              rc == 0 and err == '' and (d / 'handoff.md').read_text(encoding='utf-8') == want
              and S_OLD in out and 'test -f handoff.md' in out and len(out.splitlines()) == 1)
        # solo task dir: solo-L2.md stands in for the builder; the ticket's ## Acceptance criteria is the region
        solo_h = ('---\nid: T-0001\n---\n\n## Goal\ng\n\n## Acceptance criteria\n- `' + S_OLD
                  + '` (old check)\n- prose line\n\n## Context\n- `' + S_OLD + '` named here is not a criterion\n')
        count[0] += 1
        sd = tmp / f'solo{count[0]}'
        sd.mkdir()
        (sd / 'handoff.md').write_text(solo_h, encoding='utf-8')
        for name, text in (('solo-L2.md', '## Status\ndone\n'), ('verifier-L2.md', swap_v())):
            (sd / name).write_text(hdr(name, text), encoding='utf-8')
        (sd / 'runs.jsonl').write_text('{"file": "solo-L2.md"}\n{"file": "verifier-L2.md"}\n', encoding='utf-8')
        rc, out, err = run_main(['swap', str(sd)])
        check('swap: a solo task dir with solo-L2.md and a plan-defect verifier fail applies the swap '
              'to its ## Acceptance criteria line only',
              rc == 0 and (sd / 'handoff.md').read_text(encoding='utf-8')
              == solo_h.replace(f'- `{S_OLD}` (old check)', '- `test -f handoff.md` (new check)'))
        (sd / 'solo-L2.md').unlink()
        (sd / 'handoff.md').write_text(solo_h, encoding='utf-8')
        swap_refused('a task dir with neither a builder nor a solo result refuses', sd, needle='solo')
        # (b) already applied: rerun on the swapped handoff exits 0 and writes nothing
        before = snapshot(d)
        rc, out, err = run_main(['swap', str(d)])
        check('swap: (b) already applied: exit 0, prints swap: already applied, writes nothing',
              rc == 0 and out.strip() == 'swap: already applied' and snapshot(d) == before)
        # a guard line swapped for a guard line applies
        g = S_HANDOFF.replace('(guard) `test -d .`', '(guard) `test -d zzz-nodir`')
        d = s_step([('builder-L2.md', DONE),
                    ('verifier-L1.md', swap_v('test -d zzz-nodir', '(guard) `test -f handoff.md`'))], g)
        rc, _, _ = run_main(['swap', str(d)])
        check('swap: (a) a (guard) line swapped for a (guard) line applies',
              rc == 0 and (d / 'handoff.md').read_text(encoding='utf-8')
              == g.replace('(guard) `test -d zzz-nodir`', '(guard) `test -f handoff.md`'))

        # (c) refusals: each writes nothing and ends with a plan defect line
        pair = [('builder-L2.md', DONE)]
        swap_refused('(c) old span in no criterion line',
                     s_step(pair + [('verifier-L1.md', swap_v('test -f zzz-missing'))]), 'no criterion line')
        swap_refused('(c) old span in two criterion lines',
                     s_step(pair + [('verifier-L1.md', swap_v())], S_HANDOFF + f'- again `{S_OLD}`\n'),
                     '2 criterion lines')
        swap_refused('(c) tag mismatch: a plain line swapped for a (guard) text',
                     s_step(pair + [('verifier-L1.md', swap_v(new='(guard) `test -f handoff.md`'))]), '(guard)')
        swap_refused('(c) tag mismatch: a (guard) line swapped for a plain text',
                     s_step(pair + [('verifier-L1.md', swap_v('test -d .', '`test -f handoff.md`'))]), '(guard)')
        R_HANDOFF = S_HANDOFF.replace('  * `' + S_OLD + '`', '  * (red) `' + S_OLD + '`')
        swap_refused('(c) tag mismatch: a (red) line swapped for a plain text drops the (red) tag',
                     s_step(pair + [('verifier-L1.md', swap_v(new='`test -f handoff.md`'))], handoff=R_HANDOFF),
                     '(red)')
        swap_refused('(c) tag mismatch: a plain line swapped for a (red) text adds a (red) tag',
                     s_step(pair + [('verifier-L1.md', swap_v(new='(red) `test -f handoff.md`'))]), '(red)')
        d = s_step(pair + [('verifier-L1.md', swap_v(new='(red) `test -f handoff.md` (new check)'))],
                   handoff=R_HANDOFF)
        rc, out, err = run_main(['swap', str(d)])
        check('swap: (a) a (red) line swapped for a (red) text applies and keeps the tag',
              rc == 0 and err == ''
              and '  * (red) `test -f handoff.md` (new check)' in (d / 'handoff.md').read_text(encoding='utf-8'))
        # T-0765: swap shares the retag exception, with the same run at base (the retag-repo fixture above)
        def rt_swap(span, recorded=rt_base):
            count[0] += 1
            w = rt_repo / 'sdlc' / f'swap{count[0]}'
            w.mkdir()
            if recorded:  # T-0988: a retag needs the base dispatch.py recorded
                (w / 'builder-L2.dispatch.json').write_text(json.dumps({'role': 'builder', 'base_sha': recorded}),
                                                            encoding='utf-8')
            h = S_HANDOFF.replace('  * `' + S_OLD + '` (old check)', f'  * {rt_line(span)}')
            fs = pair + [('verifier-L1.md', swap_v(span, rt_line(span, '(guard)')))]
            for name, text in fs:
                (w / name).write_text(hdr(name, text), encoding='utf-8')
            (w / 'runs.jsonl').write_text(''.join(f'{{"file": "{x}"}}\n' for x, _ in fs), encoding='utf-8')
            return s_step([], handoff=h, where=w), h
        d, _ = rt_swap(RT_NEWSPAN)
        rt_control(d, RT_NEWSPAN, line=f'* {rt_line(RT_NEWSPAN)}')
        swap_refused('(c) T-0765: a (red) to (guard) retag of a span red at base, a forged green line beside it', d,
                     'is not green at base')
        d, _ = rt_swap(RT_SPAN, recorded=None)
        swap_refused('(c) T-0988: a (red) to (guard) retag with no dispatch record', d,
                     'no builder or solo dispatch record')
        d, h = rt_swap(RT_SPAN)
        rc, out, err = run_main(['swap', str(d)])
        check('swap: T-0765: a (red) line green at base retags to (guard)',
              rc == 0 and (d / 'handoff.md').read_text(encoding='utf-8') == h.replace('* (red) `', '* (guard) `'))
        swap_refused('(c) new text with no command span',
                     s_step(pair + [('verifier-L1.md', swap_v(new='the file exists'))]), 'no runnable')
        swap_refused('(c) new span with an unquoted || join',
                     s_step(pair + [('verifier-L1.md', swap_v(new='`test -f a || test -f handoff.md`'))]),
                     'joins two checks with ||')
        swap_refused('(c) new span with a <placeholder>',
                     s_step(pair + [('verifier-L1.md', swap_v(new='`test -f <tmp>/handoff.md`'))]),
                     '<placeholder>')
        swap_refused('(c) new span red now',
                     s_step(pair + [('verifier-L1.md', swap_v(new='`test -f zzz-new`'))]), 'red now (exit 1)')
        r = tmp / 'swap-repo'
        r.mkdir()
        subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
        (r / 'sdlc').mkdir()
        d = s_step([], where=r / 'sdlc')
        for name, text in pair + [('verifier-L1.md', swap_v(new='`touch s-made && test -f s-made`'))]:
            (d / name).write_text(hdr(name, text), encoding='utf-8')
        swap_refused('(c) new span that changes the work tree (a throwaway git repo)', d,
                     'changed the work tree: s-made')
        # a swap span sees SDLC_BASE_SHA from <step dir>/base-sha, not HEAD
        r = tmp / 'swap-base-repo'
        r.mkdir()
        g = ['git', '-C', str(r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(['git', 'init', '-q', str(r)], check=True, capture_output=True)
        subprocess.run(g + ['commit', '-q', '--allow-empty', '-m', 'a'], check=True, capture_output=True)
        first = subprocess.run(['git', '-C', str(r), 'rev-parse', 'HEAD'], check=True, capture_output=True,
                               text=True).stdout.strip()
        subprocess.run(g + ['commit', '-q', '--allow-empty', '-m', 'b'], check=True, capture_output=True)
        (r / 'sdlc').mkdir()
        d = s_step([], where=r / 'sdlc')
        (d / 'base-sha').write_text(first + '\n', encoding='utf-8')
        new = '`: "${SDLC_BASE_SHA:?}" && test "$SDLC_BASE_SHA" = "$(head -n 1 sdlc/base-sha)" && test "$SDLC_BASE_SHA" != "$(git rev-parse HEAD)"`'
        for name, text in pair + [('verifier-L1.md', swap_v(new=new))]:
            (d / name).write_text(hdr(name, text), encoding='utf-8')
        rc, out, err = run_main(['swap', str(d)])
        check('swap: a new span sees SDLC_BASE_SHA from the stored base-sha, not HEAD',
              rc == 0 and 'base-sha' in (d / 'handoff.md').read_text(encoding='utf-8'))
        # T-0381: a step dir in the MAIN checkout, the owned lane worktree as the cwd: the span base comes from the lane.
        # Order: a base the handoff names, else the base-sha recorded at the first dispatch, else the lane HEAD; never
        # the main checkout's HEAD.
        main_r = tmp / 'shared-base-repo'
        main_r.mkdir()
        gm = ['git', '-C', str(main_r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']

        def rev(where, what='HEAD'):
            return subprocess.run(['git', '-C', str(where), 'rev-parse', what], check=True, capture_output=True,
                                  text=True).stdout.strip()
        subprocess.run(['git', 'init', '-q', str(main_r)], check=True, capture_output=True)
        subprocess.run(gm + ['commit', '-q', '--allow-empty', '-m', 'a'], check=True, capture_output=True)
        sb_a = rev(main_r)
        subprocess.run(gm + ['commit', '-q', '--allow-empty', '-m', 'b'], check=True, capture_output=True)
        sb_main = rev(main_r)
        lane_r = tmp / 'shared-base-lane'
        subprocess.run(gm + ['worktree', 'add', '-q', '-b', 'sb-lane', str(lane_r), 'HEAD'], check=True, capture_output=True)
        gl = ['git', '-C', str(lane_r), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false']
        subprocess.run(gl + ['commit', '-q', '--allow-empty', '-m', 'l1'], check=True, capture_output=True)
        sb_l1 = rev(lane_r)
        subprocess.run(gl + ['commit', '-q', '--allow-empty', '-m', 'l2'], check=True, capture_output=True)
        sb_l2 = rev(lane_r)
        sb_orphan = subprocess.run(gm + ['commit-tree', rev(main_r, 'HEAD^{tree}'), '-m', 'orphan'], check=True,
                                   capture_output=True, text=True).stdout.strip()
        (main_r / 'sdlc').mkdir()
        sd = s_step([], where=main_r / 'sdlc')
        sd_hand = (sd / 'handoff.md').read_text(encoding='utf-8')

        def shared_base(at):
            here = os.getcwd()
            os.chdir(at)
            try:
                return base_sha(exec_toplevel(sd), sd)
            finally:
                os.chdir(here)
        (sd / 'base-sha').unlink(missing_ok=True)
        check('shared step dir (T-0381): nothing recorded gives the lane HEAD, not the main checkout HEAD',
              shared_base(lane_r) == sb_l2 != sb_main)
        (sd / 'base-sha').write_text(sb_l1 + '\n', encoding='utf-8')
        check('shared step dir (T-0381): a rework keeps the base recorded at the first dispatch (a lane commit)',
              shared_base(lane_r) == sb_l1)
        (sd / 'handoff.md').write_text(sd_hand + f'\nbase: {sb_a}\n', encoding='utf-8')
        check('shared step dir (T-0381): a base the handoff names wins over the recorded one',
              shared_base(lane_r) == sb_a)
        (sd / 'handoff.md').write_text(sd_hand + f'\nbase: {sb_orphan}\n', encoding='utf-8')
        err_buf = io.StringIO()
        with contextlib.redirect_stderr(err_buf):
            got = shared_base(lane_r)
        check('shared step dir (T-0381): a named base that is no ancestor of HEAD is refused loudly and the recorded one kept',
              got == sb_l1 and 'SDLC_BASE_SHA refused' in err_buf.getvalue())
        (sd / 'handoff.md').write_text(sd_hand, encoding='utf-8')
        (sd / 'base-sha').unlink()
        check('shared step dir (T-0381) negative control: from the main checkout the base is the main checkout HEAD',
              shared_base(main_r) == sb_main)
        # T-0752: the ticket's lane (.lane.json lists it) owns base-sha; dispatch wrote it in the lane's records, and
        # swap run on the main checkout's step dir reads it there (wtroot.owner_tree), not the lane HEAD
        tk = main_r / 'sdlc' / '0001-own'
        (tk / 'step-1').mkdir(parents=True)
        (tk / 'handoff.md').write_text('---\nid: T-0001\ntitle: own\n---\n\n## Goal\nx\n', encoding='utf-8')
        od = s_step([], where=tk / 'step-1')
        (lane_r / '.lane.json').write_text(json.dumps({'lane': 'sb-lane', 'kind': 'solo', 'tickets': ['T-0001'],
                                                       'into': 'main'}), encoding='utf-8')
        (lane_r / 'sdlc' / '0001-own' / 'step-1').mkdir(parents=True)
        (lane_r / 'sdlc' / '0001-own' / 'step-1' / 'base-sha').write_text(sb_l1 + '\n', encoding='utf-8')
        for name, text in pair + [('verifier-L1.md', swap_v(new=f'`: "${{SDLC_BASE_SHA:?}}" && test "$SDLC_BASE_SHA" = {sb_l1}`'))]:
            (od / name).write_text(hdr(name, text), encoding='utf-8')
        here = os.getcwd()
        os.chdir(lane_r)
        try:
            rc, out, err = run_main(['swap', str(od)])
        finally:
            os.chdir(here)
        check('owner tree (T-0752): swap on the main step dir reads the base-sha the lane that owns it recorded',
              rc == 0 and sb_l1 in (od / 'handoff.md').read_text(encoding='utf-8'))
        # T-0755: the ticket's lane owns records too; dispatch.py prepare --tree <lane> wrote the builder and verifier
        # results in the lane twin, and next on the main checkout's step dir (handoff only) reads them there
        (lane_r / '.lane.json').write_text(json.dumps({'lane': 'sb-lane', 'kind': 'solo', 'tickets': ['T-0001', 'T-0002'],
                                                       'into': 'main'}), encoding='utf-8')
        rk = main_r / 'sdlc' / '0002-rec'
        (rk / 'step-1').mkdir(parents=True)
        (rk / 'handoff.md').write_text('---\nid: T-0002\ntitle: rec\n---\n\n## Goal\nx\n', encoding='utf-8')
        (rk / 'step-1' / 'handoff.md').write_text(S_HANDOFF, encoding='utf-8')
        lk = lane_r / 'sdlc' / '0002-rec' / 'step-1'
        lk.mkdir(parents=True)
        for name, text in (('builder-L2.md', DONE), ('verifier-L1.md', PASS)):
            (lk / name).write_text(hdr(name, text), encoding='utf-8')
        (lk / 'runs.jsonl').write_text('{"file": "builder-L2.md"}\n{"file": "verifier-L1.md"}\n', encoding='utf-8')
        check('owner tree (T-0755): next on the main step dir reads the builder and verifier results in the lane twin -> done',
              nxt(rk / 'step-1', 'done')
              and os.path.realpath(step_handoff(records_of(rk / 'step-1'))) == os.path.realpath(rk / 'step-1' / 'handoff.md'))
        real_owned = owned
        vars(steps)['owned'] = lambda kind, path: pathlib.Path(os.path.abspath(path))
        try:
            check('owner tree (T-0755) negative control: with the owner lookup bypassed next reads the main step dir -> build L2',
                  nxt(rk / 'step-1', 'build L2'))
        finally:
            vars(steps)['owned'] = real_owned
        # T-0787: lane on the main checkout's task folder of a ticket its lane owns appends the lane line to the lane
        # twin's skips.md (skips_path), so main stays clean and the next land does not refuse
        (lane_r / '.lane.json').write_text(json.dumps({'lane': 'sb-lane', 'kind': 'solo', 'tickets': ['T-0004'],
                                                       'into': 'main'}), encoding='utf-8')
        for where in (main_r, lane_r):
            (where / 'sdlc' / '0004-skips').mkdir(parents=True)
            (where / 'sdlc' / '0004-skips' / 'handoff.md').write_text(
                '---\nid: T-0004\ntitle: skips\nsize: L3\n---\n\n## Goal\nx\n', encoding='utf-8')
        rc, out, _ = run_main(['lane', str(main_r / 'sdlc' / '0004-skips')])
        lane_sk = lane_r / 'sdlc' / '0004-skips' / 'skips.md'
        check('owner tree (T-0787): lane on the main task folder appends the lane line to the lane twin\'s skips.md, '
              'main untouched', rc == 0 and not (main_r / 'sdlc' / '0004-skips' / 'skips.md').exists()
              and lane_sk.is_file() and '- lane: ' in lane_sk.read_text(encoding='utf-8'))
        # T-0975: a reader falls back to the main checkout's skips.md when the lane twin folder exists but holds no
        # skips.md, so an uncommitted lane or step cap approval in main is honoured; the writes stay in the lane twin
        (lane_r / '.lane.json').write_text(json.dumps({'lane': 'sb-lane', 'kind': 'solo', 'tickets': ['T-0005'],
                                                       'into': 'main'}), encoding='utf-8')
        for where in (main_r, lane_r):
            (where / 'sdlc' / '0005-fall').mkdir(parents=True)
            (where / 'sdlc' / '0005-fall' / 'handoff.md').write_text(
                '---\nid: T-0005\ntitle: fall\nsize: L1\n---\n\n## Goal\nx\n', encoding='utf-8')
        fall_main, fall_lane = main_r / 'sdlc' / '0005-fall', lane_r / 'sdlc' / '0005-fall'
        (fall_main / 'skips.md').write_text('# Skips\n\n## Lane\n- lane: full; point: before planning; reasons: r\n'
                                            'step cap approved: plan.md: me: why\n', encoding='utf-8')
        check('owner tree (T-0975): a lane twin folder without skips.md falls back to the main file for reads: the step cap '
              'approval is found and the full lane is sticky',
              step_cap_approved(fall_main, 'plan.md') and lane_action(fall_main)[0] == 'full'
              and os.path.realpath(skips_path(fall_main)) == os.path.realpath(fall_lane / 'skips.md'))
        (fall_lane / 'skips.md').write_text('# Skips\n', encoding='utf-8')
        check('owner tree (T-0975): a lane twin skips.md wins over the main file',
              not step_cap_approved(fall_main, 'plan.md') and lane_action(fall_main)[0] == 'solo')
        (fall_lane / 'skips.md').unlink()
        # T-0776: a solo ticket whose lane owns the records: the ticket handoff (size, no level line) stays in the main
        # checkout's .sdlc/<task>, the solo report, its dispatch record and the verifier are in the lane's records dir
        # (a lane records dir counts as holding records once it has a result file or runs.jsonl, records_of)
        (lane_r / '.lane.json').write_text(json.dumps({'lane': 'sb-lane', 'kind': 'solo', 'tickets': ['T-0003'],
                                                       'into': 'main'}), encoding='utf-8')
        mk = solo_task('L2', where=main_r)
        lane_task = solo_task('L2', 'L2', where=lane_r)
        (lane_task / 'handoff.md').unlink()
        lrec = lane_r / '.sdlc' / 'runtime' / 'tasks' / 'add-div'
        (lrec / 'verifier-L2.md').write_text(hdr('verifier-L2.md', PASS), encoding='utf-8')
        (lrec / 'runs.jsonl').write_text('{"file": "verifier-L2.md"}\n', encoding='utf-8')
        check('next solo lane (T-0776): the main task dir reads the lane twin\'s solo report and verifier pass, and its own '
              'handoff -> close', nxt(mk, 'close'))
        (lane_r / '.lane.json').unlink()
        # T-0785: the fourth 0.36 rehearsal before land: a host lane (its host record rebound to agent-<id>, T-0763)
        # whose twin records dir holds the solo's <id>-solo.md, a verifier-L2.md pass and runs.jsonl with the verifier
        # row, while dispatch.py record wrote <id>-solo.dispatch.json, a report copy and the solo row in main's records dir
        import wtroot
        hm = tmp / 'host-lane-repo-t0785'
        hm.mkdir()
        subprocess.run(['git', 'init', '-q', '-b', 'main', str(hm)], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(hm), '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false',
                        'commit', '-q', '--allow-empty', '-m', 'a'], check=True, capture_output=True)
        ht = hm / '.claude' / 'worktrees' / 'agent-t0785'
        subprocess.run(['git', '-C', str(hm), 'worktree', 'add', '-q', '-b', 'worktree-agent-t0785', str(ht)], check=True,
                       capture_output=True)
        hrec = wtroot.lanes_root(hm) / 'host' / 'agent-t0785.lane.json'
        hrec.parent.mkdir(parents=True, exist_ok=True)
        hrec.write_text(json.dumps({'lane': 'agent-t0785', 'kind': 'host', 'branch': 'worktree-agent-t0785', 'into': 'main',
                                    'tickets': ['T-0003']}), encoding='utf-8')
        hmain = solo_task('L2', 'L2', where=hm)
        hdj = hm / '.sdlc' / 'runtime' / 'tasks' / 'add-div' / 'T-0003-solo.dispatch.json'
        (hdj.parent / 'runs.jsonl').write_text('{"role": "solo", "level": "L2", "file": "T-0003-solo.md"}\n', encoding='utf-8')
        htw = ht / '.sdlc' / 'runtime' / 'tasks' / 'add-div'
        htw.mkdir(parents=True)
        (ht / '.sdlc' / 'add-div').mkdir(parents=True)
        shutil.copyfile(hmain / 'handoff.md', ht / '.sdlc' / 'add-div' / 'handoff.md')
        shutil.copyfile(hdj.parent / 'T-0003-solo.md', htw / 'T-0003-solo.md')
        (htw / 'verifier-L2.md').write_text(hdr('verifier-L2.md', PASS), encoding='utf-8')
        (htw / 'verifier-L2.attempt.json').write_text(json.dumps({'attempt_id': 'b' * 32, 'status': 'completed',
                                                                  'role': 'verifier', 'level': 'L2'}), encoding='utf-8')
        (htw / 'runs.jsonl').write_text('{"role": "verifier", "level": "L2", "file": "verifier-L2.md"}\n', encoding='utf-8')
        here = os.getcwd()
        os.chdir(hm)
        try:
            check('next solo host lane (T-0785): from main before land, the host twin holds the solo report and verifier pass '
                  'and main holds the solo dispatch record -> close',
                  nxt(pathlib.Path('.sdlc/add-div'), 'close')
                  and os.path.realpath(records_of(pathlib.Path('.sdlc/add-div'))) == os.path.realpath(htw))
        finally:
            os.chdir(here)
        # T-0786: two solo dispatch records with mtimes reversed against their runs.jsonl order (and names too): the newest
        # is the one whose solo row comes later in runs.jsonl (order.py's rule), here the L2 one, never the newer mtime
        nrd = tmp / 'solo-newest-t0786'
        nrd.mkdir()
        for fname, aid, tier, at in (('b-solo.dispatch.json', 'x' * 32, 'L1', 2000000000), ('a-solo.dispatch.json', 'y' * 32, 'L2', 1000000000)):
            (nrd / fname).write_text(json.dumps({'name': fname[:-14], 'role': 'solo', 'tier': tier, 'level': tier, 'attempt_id': aid,
                                                 'artifacts_dir': str(nrd), 'verifier': None if tier == 'L1' else 'v'}), encoding='utf-8')
            os.utime(nrd / fname, (at, at))
        (nrd / 'runs.jsonl').write_text('{"role": "solo", "attempt_id": "%s"}\n{"role": "solo", "attempt_id": "%s"}\n' % ('x' * 32, 'y' * 32),
                                        encoding='utf-8')
        got = solo_report(nrd, 'T-0003')
        check('solo report newest dispatch (T-0786): two records with mtimes reversed against runs.jsonl order -> the later '
              'runs.jsonl row (L2, verifier) wins, got %r' % (got,), got[1:] == (2, True))
        swap_refused('(c) verifier older than the newest builder',
                     s_step(pair + [('verifier-L1.md', swap_v()), ('builder-L2-2.md', DONE)]), 'older')
        swap_refused('(c) newest verifier a pass', s_step(pair + [('verifier-L1.md', PASS)]), 'no fail verdict')
        swap_refused('(c) a fail with no plan defect',
                     s_step(pair + [('verifier-L1.md', swap_v(tag='fix x\n'))]), 'plan defect:"')
        swap_refused('(c) a plan defect with no pair', s_step(pair + [('verifier-L1.md', DEFECT)]), 'no single')
        two_new = swap_v(extra='swap new: `test -d .`\n')
        swap_refused('(c) two swap new: lines', s_step(pair + [('verifier-L1.md', two_new)]), 'no single')
        swap_refused('(c) a second swap on the step',
                     s_step(pair + [('verifier-L1.md', swap_v()), ('builder-L2-2.md', DONE),
                                    ('verifier-L1-2.md', swap_v())]), 'one swap per step')

        # (d) next routes a plan-defect fail with one pair to swap, else replan
        check('next swap: a plan-defect fail with one pair -> swap L2, reason names steps.py swap',
              nxt(s_step(pair + [('verifier-L1.md', swap_v())]), 'swap L2')
              and 'steps.py swap' in run_main(['next', str(s_step(pair + [('verifier-L1.md', swap_v())]))])[1])
        check('next swap: two swap new: lines -> replan',
              nxt(s_step(pair + [('verifier-L1.md', two_new)]), 'replan'))
        check('next swap: a second swap on the step -> replan',
              nxt(s_step(pair + [('verifier-L1.md', swap_v()), ('builder-L2-2.md', DONE),
                                 ('verifier-L1-2.md', swap_v())]), 'replan'))
        check('next swap: the DEFECT fixture (no pair) still -> replan',
              nxt(s_step(pair + [('verifier-L1.md', DEFECT)]), 'replan'))
        check('next swap: a swap-routed fail is not counted: swap fail then a fail at L2 -> rebuild L2',
              nxt(s_step(pair + [('verifier-L1.md', swap_v()), ('builder-L2-2.md', DONE),
                                 ('verifier-L1-2.md', FAIL)]), 'rebuild L2'))
