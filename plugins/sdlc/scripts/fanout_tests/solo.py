import json, os, pathlib, re, shlex, subprocess, sys
from fanout import (ENV, Refuse, Ticket, close_reason, default_driver, planned_scope, solo_command, solo_verdict, verifier_files,
                    write_solo_skips)


def register_selftest(cases, expect, fanout, make_repo, sh, tmp):
    from fanout import __file__

    @cases(41)
    def case_14():
        # 14. Planned-scope overlap in the dry run, read from step handoffs' scope criteria.
        pr = tmp / 'planned'
        def scope_step(slug, grep):
            d = pr / '.sdlc' / slug / 'step-1'
            d.mkdir(parents=True)
            d.joinpath('handoff.md').write_text(
                '## Step 1\n### Acceptance criteria\n'
                f'- `test -z "$(git diff --name-only "$SDLC_BASE_SHA" -- . | {grep})"`\n', encoding='utf-8')
        pr.mkdir()
        (pr / '.sdlc').mkdir()
        pspecs = [('a', 'T-0001'), ('b', 'T-0002'), ('c', 'T-0003'), ('d', 'T-0004')]
        for slug, tid in pspecs:
            (pr / '.sdlc' / slug).mkdir()
            (pr / '.sdlc' / slug / 'handoff.md').write_text(
                f'---\nid: {tid}\ntitle: "Ticket {slug}"\ntype: chore\nstatus: ready\nsize: S\n'
                f'priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\n{slug}\n', encoding='utf-8')
        scope_step('a', 'grep -vxF -e shared.txt -e a.txt')
        scope_step('b', 'grep -vxE "shared\\.txt|b\\.txt"')
        scope_step('d', 'grep -vxF -e b.txt')
        for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                     ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                     ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            p = sh(pr, *args)
            expect(f'planned fixture git {args} exited 0, got {p.returncode} stderr={p.stderr!r}', p.returncode == 0)
        pl = tmp / 'pllanes'
        proc = fanout(pr, '--dry-run', '--lanes-dir', str(pl), 'alpha=T-0001', 'beta=T-0002,T-0003')
        lines = proc.stdout.splitlines()
        expect(f'case 14 planned scope: dry run exits 0 with the alpha/beta shared.txt pair line and T-0003 not '
               f'planned, got {proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0
               and 'overlap (planned scope): alpha T-0001 and beta T-0002: shared.txt' in lines
               and 'overlap (planned scope): not planned, checked at merge time: T-0003' in lines
               and 'overlap (planned scope): none' not in lines)
        proc = fanout(pr, '--dry-run', '--lanes-dir', str(pl), 'alpha=T-0001', 'beta=T-0004')
        lines = proc.stdout.splitlines()
        expect(f'case 14 planned scope negative control: disjoint scopes print none and no pair line, '
               f'got {proc.returncode} stdout={proc.stdout!r}',
               proc.returncode == 0 and 'overlap (planned scope): none' in lines
               and not any(' and beta ' in x for x in lines if x.startswith('overlap (planned scope):')))
        expect('case 14 planned scope: dry runs create no fanout/* branch, worktree or lanes dir',
               sh(pr, 'branch', '--list', 'fanout/*').stdout.strip() == ''
               and len(sh(pr, 'worktree', 'list').stdout.splitlines()) == 1 and not pl.exists())
        # records-dir variant: a ticket planned into order.records_dir (step-1/ under .sdlc/runtime/tasks/<slug>)
        # reads its scope there; the in-place case above is the legacy control
        rdp = tmp / 'planned-rd' / '.sdlc'
        (rdp / 'e').mkdir(parents=True)
        (rdp / 'e' / 'handoff.md').write_text('---\nid: T-0005\n---\n\n## Goal\ne\n', encoding='utf-8')
        rds = rdp / 'runtime' / 'tasks' / 'e' / 'step-1'
        rds.mkdir(parents=True)
        rds.joinpath('handoff.md').write_text(
            '## Step 1\n### Acceptance criteria\n'
            '- `test -z "$(git diff --name-only "$SDLC_BASE_SHA" -- . | grep -vxF -e shared.txt -e a.txt)"`\n',
            encoding='utf-8')
        got_rd, got_ip = planned_scope(rdp, 'e'), planned_scope(pr / '.sdlc', 'a')
        expect(f'case 14 planned scope (records dir): a step handoff in order.records_dir is read, got {got_rd!r}; '
               f'in place (legacy control) got {got_ip!r}',
               got_rd == {'shared.txt', 'a.txt'} and got_ip == {'shared.txt', 'a.txt'})

        # 15. Solo first: the lane per ticket, the commands, the lane cap and stagger, and the overlap refusal.
        sr = tmp / 'solofirst'
        sr.mkdir()
        (sr / '.sdlc').mkdir()
        sizes = [('s1', 'T-0001', 'L1'), ('m1', 'T-0002', 'M'), ('l1', 'T-0003', 'L3'), ('s2', 'T-0004', 'S'),
                 ('s3', 'T-0005', 'S'), ('s4', 'T-0006', 'S')]
        for slug, tid, size in sizes:
            (sr / '.sdlc' / slug).mkdir()
            (sr / '.sdlc' / slug / 'handoff.md').write_text(
                f'---\nid: {tid}\ntitle: "Ticket {slug}"\ntype: chore\nstatus: ready\nsize: {size}\n'
                f'priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\n{slug}\n', encoding='utf-8')
        for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                     ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                     ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            p = sh(sr, *args)
            expect(f'solo-first fixture git {args} exited 0, got {p.returncode} stderr={p.stderr!r}', p.returncode == 0)
        sl = tmp / 'sololanes'
        proc = fanout(sr, '--dry-run', '--lanes-dir', str(sl), 'a=T-0001', 'b=T-0002', 'c=T-0003')
        out = proc.stdout
        expect(f'case 15 lane: size L1 prints solo level L1 (sonnet high), the alias M level L2 (opus medium), and L3 the full chain '
               f'(steps.py lane decides), got {proc.returncode} stdout={out!r} stderr={proc.stderr!r}',
               proc.returncode == 0 and 'lane: solo, level L1: sonnet high' in out
               and 'lane: solo, level L2: opus medium' in out
               and re.search(r'T-0003 l1: .*\n    lane: full \(', out) and 'driver: solo first (--lane auto)' in out)
        expect('case 15 lane negative control: no solo line for the size L3 ticket',
               not re.search(r'T-0003 l1: .*\n    lane: solo', out))
        proc = fanout(sr, '--dry-run', '--lane', 'full', '--lanes-dir', str(sl), 'a=T-0001')
        expect(f'case 15 --lane full forces the chain for a size L1 ticket, got {proc.stdout!r}',
               proc.returncode == 0 and 'lane: full (--lane full)' in proc.stdout)
        for label, size in (('L1', 'L1'), ('L2', 'L2'), ('L3', 'L3'), ('L1', 'S'), ('L2', 'M'), ('L3', 'L')):
            cmd = solo_command('h.md', size, 'claude')
            expect(f'case 15 command: size {size} starts through solo_run.py with --tier {label}, got {cmd}',
                   'solo_run.py' in cmd and ' run ' in cmd and f'--tier {label}' in cmd and '--backend claude' in cmd
                   and '--task-dir .' in cmd and 'sdlc:factory' not in cmd)
        saved_raw = os.environ.get('SDLC_SELFTEST_RAW_SOLO')
        os.environ['SDLC_SELFTEST_RAW_SOLO'] = '1'
        try:
            for label, size, want in (('L1', 'L1', ('--model sonnet', '--effort high')),
                                      ('L2', 'M', ('--model opus', '--effort medium')),
                                      ('L3', 'L3', ('--model opus', '--effort high'))):
                cmd = solo_command('h.md', size, 'claude')
                expect(f'case 15 raw fallback: level {label} starts sdlc:solo with {want}, got {cmd}',
                       '--agent sdlc:solo' in cmd and all(w in cmd for w in want) and cmd.startswith('SDLC_ROLE=solo ')
                       and 'sdlc:factory' not in cmd and '--dangerously-skip-permissions' in cmd and 'solo_run.py' not in cmd)
        finally:
            if saved_raw is None: os.environ.pop('SDLC_SELFTEST_RAW_SOLO', None)
            else: os.environ['SDLC_SELFTEST_RAW_SOLO'] = saved_raw
        for size, level in (('L1', 'L1'), ('L2', 'L2'), ('L3', 'L3'), ('S', 'L1'), ('M', 'L2'), ('L', 'L3')):
            cmd = solo_command('.sdlc/t/h/handoff.md', size, 'codex')
            expect(f'case 15 command: Codex size {size} runs solo_run.py --backend codex --tier {level}, got {cmd}',
                   'solo_run.py' in cmd and '--backend codex' in cmd and f'--tier {level} ' in cmd and '--task-dir .sdlc/t/h' in cmd)
        saved_ex = os.environ.pop('SDLC_CLAUDE_EXEC', None)
        try:
            default_driver('h.md', 'full', 'L2')
            expect('case 15 T-0288: no default claude -p driver without SDLC_CLAUDE_EXEC=1 (Refuse)', False)
        except Refuse:
            pass
        for sz in ('L1', 'L2'):
            try:
                default_driver('h.md', 'solo', sz)
                expect(f'case 15 T-0362: solo {sz} default driver refuses without SDLC_CLAUDE_EXEC=1 (Refuse)', False)
            except Refuse:
                pass
        os.environ['SDLC_CLAUDE_EXEC'] = '1'
        for sz in ('L1', 'L2'):
            expect(f'case 15 T-0362: solo {sz} default driver returns the solo_run command with the flag',
                   'solo_run.py' in default_driver('h.md', 'solo', sz))
        full = default_driver('h.md', 'full', 'L2')
        if saved_ex is None: os.environ.pop('SDLC_CLAUDE_EXEC', None)
        else: os.environ['SDLC_CLAUDE_EXEC'] = saved_ex
        expect(f'case 15 command negative control: the full driver starts the factory, never solo, got {full}',
               'sdlc:factory' in full and 'sdlc:solo' not in full)
        for big in ('L4', 'L5', 'XL'):
            try:
                solo_command('h.md', big, 'claude')
                expect(f'case 15: a size {big} ticket has no solo level (Refuse)', False)
            except Refuse:
                pass
        fake = {'kinds': {'T-1': ('solo', 'L2'), 'T-2': ('solo', 'L1'), 'T-3': ('full', None), 'T-4': ('driver', None)}}
        expect('case 15 close: a solo L2 ticket closes with a reason naming the verifier',
               'verifier passed' in (close_reason(fake, Ticket('T-1', 'x', 't')) or ''))
        expect('case 15 close: a solo L1 ticket closes with a reason naming the checks',
               'solo agent (level L1)' in (close_reason(fake, Ticket('T-2', 'x', 't')) or ''))
        expect('case 15 close negative control: a chain or driver ticket closes through its filer, no --reason',
               close_reason(fake, Ticket('T-3', 'x', 't')) is None and close_reason(fake, Ticket('T-4', 'x', 't')) is None)
        expect('case 15 close: a chain ticket with no filer closes with the lean-records reason (bridge until T-0543)',
               (close_reason(fake, Ticket('T-3', 'x', 't'), 'full', False) or '').startswith(
                   'delivered by the full chain lane; no filer by default (lean records); gate: full'))
        k670 = tmp / 'k670'
        k670.mkdir()
        (k670 / 'skips.md').write_text('# Skips\n\n## Lane\n- lane: solo; point: p; reasons: sub-agent lane: level L2 ran as '
                                       'one solo sub-agent\n', encoding='utf-8')
        got670 = close_reason({'kinds': {}}, Ticket('T-9', 'x', 't'), folder=k670) or ''
        expect(f'case 15 T-0670: a ticket absent from kinds with a solo lane record gets a solo agent reason, got {got670!r}',
               'solo agent (level L2)' in got670 and 'full chain' not in got670)
        expect('case 15 T-0670 negative control: with no lane record the reason stays the full chain text',
               'full chain lane' in (close_reason({'kinds': {}}, Ticket('T-9', 'x', 't'), has_filer=False,
                                                  folder=tmp / 'no-such-dir') or ''))
        expect('case 15 close: verifier notes stay out of the close reason (close --reason files them, T-0651)',
               'verifier notes:' not in close_reason(fake, Ticket('T-2', 'x', 't'), 'full'))
        # the solo verifier gate reads only a result that is new since the driver started
        vd = tmp / 'verdict-task'
        vd.mkdir()
        before = verifier_files(vd)
        expect('case 15 verdict: no new verifier result is None', solo_verdict(vd, before) is None)
        (vd / 'verifier-L3.md').write_text('<!-- role=verifier level=L3 model=fable effort=xhigh -->\n'
                                           '## Verdict\npass\n\n## Evidence\nran\n\n'
                                           '## For the next attempt\nNone\n', encoding='utf-8')
        expect('case 15 verdict: a stale result present before the driver is ignored',
               solo_verdict(vd, {'verifier-L3.md'}) is None)
        got = solo_verdict(vd, before)
        expect(f'case 15 verdict: a new passing result reads pass, got {got!r}', got == 'pass')
        (vd / 'verifier-L3-2.md').write_text('<!-- role=verifier level=L3 model=fable effort=xhigh -->\n'
                                             '## Verdict\nfail\n\n## Evidence\nbroke\n\n'
                                             '## For the next attempt\nfix it\n', encoding='utf-8')
        got = solo_verdict(vd, before)
        expect(f'case 15 verdict negative control: a newer failing result reads fail, not pass, got {got!r}',
               got == 'fail')
        # T-0398: an older recorded failing result from attempt 1 must not outrank the newer unrecorded one of attempt 2
        vs = tmp / 'verdict-stale'
        vs.mkdir()
        (vs / 'verifier-L2.md').write_text('<!-- role=verifier level=L2 model=opus effort=high -->\n'
                                           '## Verdict\nfail\n\n## Evidence\nbroke\n\n'
                                           '## For the next attempt\nfix it\n', encoding='utf-8')
        (vs / 'verifier-L3.md').write_text('<!-- role=verifier level=L3 model=fable effort=xhigh -->\n'
                                           '## Verdict\npass\n\n## Evidence\nran\n\n'
                                           '## For the next attempt\nNone\n', encoding='utf-8')
        (vs / 'runs.jsonl').write_text('{"role":"verifier","level":"L2","file":"verifier-L2.md"}\n'
                                       '{"role":"solo","level":"L2","file":""}\n', encoding='utf-8')
        got = solo_verdict(vs, set())
        expect(f'case 15 verdict T-0398: an older recorded fail and a newer unrecorded pass read pass, got {got!r}',
               got == 'pass')
        got = solo_verdict(vs, {'verifier-L2.md'})
        expect(f'case 15 verdict T-0398: only the new file counts when the stale one is in the baseline, got {got!r}',
               got == 'pass')
        (vs / 'runs.jsonl').write_text('{"role":"verifier","level":"L3","file":"verifier-L3.md"}\n'
                                       '{"role":"verifier","level":"L2","file":"verifier-L2.md"}\n', encoding='utf-8')
        got = solo_verdict(vs, set())
        expect(f'case 15 verdict T-0398 negative control: both recorded, the later record wins (fail), got {got!r}',
               got == 'fail')
        # cap and stagger
        six = [f'l{k}={tid}' for k, (_slug, tid, _size) in enumerate(sizes, 1)]
        proc = fanout(sr, '--dry-run', '--lanes-dir', str(sl), *six[:5])
        expect(f'case 15 cap: five lanes over the default cap of 4 exit 2 naming --max-lanes, got '
               f'{proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 2 and '--max-lanes 4' in proc.stderr)
        proc = fanout(sr, '--dry-run', '--max-lanes', '5', '--lanes-dir', str(sl), *six[:5])
        expect(f'case 15 cap: --max-lanes 5 accepts five lanes and the plan prints the cap, got '
               f'{proc.returncode} stdout={proc.stdout!r} stderr={proc.stderr!r}',
               proc.returncode == 0 and 'at most 5 (--max-lanes' in proc.stdout)
        proc = fanout(sr, '--dry-run', '--max-lanes', '17', '--lanes-dir', str(sl), 'a=T-0001')
        expect(f'case 15 cap: --max-lanes 17 without --yes-many exits 2 naming --yes-many, got '
               f'{proc.returncode} stderr={proc.stderr!r}', proc.returncode == 2 and '--yes-many' in proc.stderr)
        proc = fanout(sr, '--dry-run', '--max-lanes', '17', '--yes-many', '--lanes-dir', str(sl), 'a=T-0001')
        expect(f'case 15 cap: --max-lanes 17 --yes-many is accepted, got {proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 0)
        proc = fanout(sr, '--dry-run', '--stagger', '-1', '--lanes-dir', str(sl), 'a=T-0001')
        expect(f'case 15 stagger: a negative stagger exits 2, got {proc.returncode}', proc.returncode == 2)
        proc = fanout(sr, '--dry-run', '--stagger', '7', '--lanes-dir', str(sl), 'a=T-0001')
        expect(f'case 15 stagger: the plan prints the stagger, got {proc.stdout!r}',
               proc.returncode == 0 and 'stagger: 7.0 s' in proc.stdout)
        starter = tmp / 'start.sh'
        starter.write_text('#!/usr/bin/env bash\nset -eu\npython3 -c "import time;print(time.time())" >"$FANOUT_TICKET.start"\n'
                           'printf \'## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n\' >"$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"\n')
        starter.chmod(0o755)
        spread = {}
        for gap in ('0', '2'):
            gr, gl = tmp / f'stag{gap}', tmp / f'stag{gap}-lanes'
            make_repo(gr, [(s_, f'T-000{i}', 'ready') for i, s_ in enumerate('abc', 1)])
            proc = fanout(gr, 'x=T-0001', 'y=T-0002', 'z=T-0003', '--base', 'main', '--integration', 'fanout/g',
                          '--lanes-dir', str(gl), '--driver', shlex.quote(str(starter)), '--stagger', gap)
            ts = []
            for tid in ('T-0001', 'T-0002', 'T-0003'):  # each lane merged and was closed: read the start on fanout/g
                f = sh(gr, 'show', f'fanout/g:{tid}.start')
                ts.append(float(f.stdout) if f.returncode == 0 and f.stdout.strip() else 0.0)
            spread[gap] = max(ts) - min(ts) if all(ts) else -1
            expect(f'case 15 stagger {gap}: all three lanes ran and merged, got rc={proc.returncode} {proc.stderr!r}',
                   proc.returncode == 0 and all(ts))
        expect(f'case 15 stagger: --stagger 2 spreads three lane starts by at least 3.5 s, got {spread}',
               spread['2'] >= 3.5)
        expect(f'case 15 stagger negative control: --stagger 0 starts them within 2.5 s of each other, got {spread}',
               0 <= spread['0'] < 2.5)
        # overlap refusal (the case 14 fixture): planned scopes that share shared.txt refuse a run
        proc = fanout(pr, '--lanes-dir', str(tmp / 'solo-ovlanes'), '--integration', 'fanout/ov', '--driver', 'true',
                      'alpha=T-0001', 'beta=T-0002')
        expect(f'case 15 overlap: planned scopes sharing shared.txt refuse the run, naming both tickets, got '
               f'{proc.returncode} stderr={proc.stderr!r}',
               proc.returncode == 2 and 'T-0001' in proc.stderr and 'T-0002' in proc.stderr
               and 'shared.txt' in proc.stderr and '--allow-overlap' in proc.stderr
               and sh(pr, 'branch', '--list', 'fanout/*').stdout.strip() == '')
        proc = fanout(pr, '--lanes-dir', str(tmp / 'solo-ovlanes2'), '--integration', 'fanout/ov2', '--driver', 'true',
                      'alpha=T-0001', 'beta=T-0004')
        expect(f'case 15 overlap negative control: disjoint planned scopes are not refused, got '
               f'{proc.returncode} stderr={proc.stderr!r}', 'plan to change the same files' not in proc.stderr)

    @cases(20)
    def case_16():
        # 16. A solo lane closes through the real lane decision and the real tickets.py close (T-0222): a
        # `claude` shim on PATH stands in only for the model session; nothing bypasses steps.py lane, the
        # driver choice, the skips.md write, or the skips guard. Negative control: with the Skipped write off, the
        # lane writes no `decided: lane` entry and the close by reason writes the missing ones itself (T-0581), so
        # the `decided: lane` entries of the live run come from the lane.
        shim = tmp / 'shim'
        shim.mkdir()
        (shim / 'claude').write_text('#!/usr/bin/env bash\nset -eu\necho "$FANOUT_TICKET" >"$FANOUT_TICKET.txt"\n'
                                       'echo \'{"type":"result","result":"ok","is_error":false}\'\n')  # T-0346: a stream with no result event now fails
        (shim / 'claude').chmod(0o755)
        shim_env = dict(ENV, PATH=f'{shim}:{ENV.get("PATH", "")}')

        def real_lane(name, disable):
            rr_, ll_ = tmp / f'real-{name}', tmp / f'real-{name}-lanes'
            make_repo(rr_, [('one', 'T-0001', 'ready'), ('two', 'T-0002', 'ready')])
            env_ = dict(shim_env, SDLC_SELFTEST_NO_SKIPPED='1') if disable else shim_env
            proc_ = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), 'run', 'x=T-0001,T-0002',
                                    '--base', 'main', '--integration', 'fanout/real', '--lanes-dir', str(ll_),
                                    '--stagger', '0'], cwd=str(rr_), env=env_, capture_output=True, text=True, timeout=300)
            return rr_, ll_, proc_

        rr1, ll1, pr1 = real_lane('on', False)
        st1 = {t_: sh(rr1, 'show', f'fanout/real:.sdlc/{s_}/handoff.md').stdout for t_, s_ in (('T-0001', 'one'), ('T-0002', 'two'))}
        done1 = [t_ for t_, body in st1.items() if re.search(r'^status: done\b', body, re.M)]
        expect(f'case 16 real lane: both solo tickets merge and close with the skips guard live, got rc={pr1.returncode} '
               f'done={done1} out={pr1.stdout[-400:]!r} err={pr1.stderr[-300:]!r}',
               pr1.returncode == 0 and done1 == ['T-0001', 'T-0002'])
        def lane_skips(rr_):  # T-0878: the lane commits skips.md, so it stays tracked in the closed folder
            got_ = sh(rr_, 'show', 'fanout/real:.sdlc/one/skips.md')
            return got_.stdout if got_.returncode == 0 else ''

        sk = lane_skips(rr1)
        expect(f'case 16 real lane: skips.md records lane solo and a ## Skipped entry for planner and filer, got {sk!r}',
               '- lane: solo' in sk and '- skip: planner; step: all;' in sk and '- skip: filer; step: all;' in sk
               and 'decided: lane' in sk)
        rr0, ll0, pr0 = real_lane('off', True)
        sk0 = lane_skips(rr0)
        expect(f'case 16 negative control: with the Skipped write off the lane writes no entry and the close by reason '
               f'writes the planner entry, got rc={pr0.returncode} {sk0!r} out={pr0.stdout[-300:]!r}',
               '- lane: solo' in sk0 and 'decided: lane' not in sk0
               and '- skip: planner; step: all; reason: closed by reason (' in sk0
               and 'decided: tickets.py close --reason' in sk0)

    @cases(1)
    def solo_skips():
        # write_solo_skips directly: idempotent, and a forced --lane solo (no lane record) writes nothing
        tdir_ = tmp / 'skiptask'
        tdir_.mkdir()
        (tdir_ / 'skips.md').write_text('# Skips\n\n## Lane\n- lane: solo; point: p; reasons: r\n', encoding='utf-8')
        expect('case 16 write_solo_skips: writes once', write_solo_skips(tdir_, 'L1') is True)
        expect('case 16 write_solo_skips: a second call is a no-op', write_solo_skips(tdir_, 'L1') is False)
        (tdir_ / 'skips.md').write_text('# Skips\n', encoding='utf-8')
        expect('case 16 write_solo_skips negative control: no lane record writes nothing',
               write_solo_skips(tdir_, 'L1') is False and 'skip:' not in (tdir_ / 'skips.md').read_text())

    @cases(31)
    def case_17():
        # 17. Solo lanes are metered (T-0226): solo_command starts through solo_run.py, so a solo lane writes a
        # `role solo` record with the session cost into the ticket's runs.jsonl. A `claude` shim on PATH prints a
        # result event with total_cost_usd and stands in only for the model. Negative control: with the wrapper
        # bypassed (SDLC_SELFTEST_RAW_SOLO restores the raw command) the same lane writes no solo record.
        mshim = tmp / 'metered-shim'
        mshim.mkdir()
        (mshim / 'claude').write_text('#!/usr/bin/env bash\nset -eu\necho "$FANOUT_TICKET" >"$FANOUT_TICKET.txt"\n'
                                      'printf \'%s\' \'{"type":"result","is_error":false,"result":"ok","total_cost_usd":2.5,'
                                      '"duration_ms":10,"num_turns":3,"usage":{"output_tokens":7}}\'\n')
        (mshim / 'claude').chmod(0o755)
        mshim_env = dict(ENV, PATH=f'{mshim}:{ENV.get("PATH", "")}')

        def metered_lane(name, raw):
            rr_, ll_ = tmp / f'meter-{name}', tmp / f'meter-{name}-lanes'
            make_repo(rr_, [('one', 'T-0001', 'ready'), ('two', 'T-0002', 'ready')])
            env_ = dict(mshim_env, SDLC_SELFTEST_RAW_SOLO='1') if raw else mshim_env
            proc_ = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), 'run', 'x=T-0001,T-0002',
                                    '--base', 'main', '--integration', 'fanout/meter', '--lanes-dir', str(ll_),
                                    '--stagger', '0'], cwd=str(rr_), env=env_, capture_output=True, text=True, timeout=300)
            # The solo rows live in the lane's runtime records dir, which LANE_ADD leaves off the branch (ignored), so
            # they are read from the closed lane's archive (lanes.close_lane copies the lane's .sdlc there, ignored
            # files included). The git-object read below is the legacy fallback (records in the task folder).
            bodies_ = [f_.read_text(encoding='utf-8') for s_ in ('one', 'two')
                       for f_ in sorted((rr_ / '.git' / 'sdlc-lane-archive').glob(f'*/.sdlc/runtime/tasks/{s_}/runs.jsonl'))]
            if not bodies_:
                bodies_ = [sh(rr_, 'show', f'fanout/meter:.sdlc/{d_}/runs.jsonl').stdout for s_ in ('one', 'two')
                           for d_ in (s_, '.' + {'one': '0001', 'two': '0002'}[s_] + '-' + s_)]
            recs_ = []
            for body_ in bodies_:
                for ln_ in body_.splitlines():
                    try:
                        r_ = json.loads(ln_)
                    except ValueError:
                        continue
                    if isinstance(r_, dict) and r_.get('role') == 'solo':
                        recs_.append(r_)
            return proc_, recs_

        pm, solo_recs = metered_lane('on', False)
        expect(f'case 17 metered lane: both solo tickets merge and close, got rc={pm.returncode} out={pm.stdout[-300:]!r} '
               f'err={pm.stderr[-300:]!r}', pm.returncode == 0)
        expect(f'case 17 metered lane: each solo ticket has one role solo record with cost_usd 2.5, got {solo_recs!r}',
               len(solo_recs) == 2 and all(r_.get('cost_usd') == 2.5 and r_.get('level') in ('L1', 'L2') for r_ in solo_recs))
        pr_raw, raw_recs = metered_lane('off', True)
        expect(f'case 17 negative control: with the wrapper bypassed the lane writes no solo record, got rc={pr_raw.returncode} '
               f'records={raw_recs!r}', pr_raw.returncode == 0 and raw_recs == [])

        # 18. The budget gate (T-0229): a solo lane for a ticket already at 80 percent of its budget with no ack does not
        # start a session; the lane stops as `driver failed rc=4 (budget gate: budget.py ack)`, nothing is merged and the
        # shim is never run. Control: the same fixture with the ticket under 80 percent merges.
        def budget_lane(name, spent):
            rr_, ll_ = tmp / f'budget-{name}', tmp / f'budget-{name}-lanes'
            make_repo(rr_, [('one', 'T-0001', 'ready')])
            h_ = rr_ / '.sdlc' / 'one' / 'handoff.md'
            h_.write_text(h_.read_text().replace('size: S\n', 'size: S\nbudget_usd: 10\n'), encoding='utf-8')
            (rr_ / '.sdlc' / 'one' / 'runs.jsonl').write_text(
                json.dumps({'role': 'solo', 'attempt_id': 'seeded', 'cost_usd': spent}) + '\n', encoding='utf-8')
            for args_ in (('add', '-A'), ('commit', '-q', '-m', 'budget fixture')):
                sh(rr_, *args_)
            proc_ = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), 'run', 'x=T-0001',
                                    '--base', 'main', '--integration', 'fanout/budget', '--lanes-dir', str(ll_),
                                    '--stagger', '0'], cwd=str(rr_), env=mshim_env, capture_output=True, text=True,
                                   timeout=300)
            ran_ = (ll_ / 'x' / 'T-0001.txt').exists() or any(ll_.rglob('T-0001.txt'))
            return proc_, ran_

        pb, ran_over = budget_lane('over', 8.0)
        expect(f'case 18 budget gate: an 80 percent ticket does not merge, got rc={pb.returncode}',
               pb.returncode != 0)
        expect(f'case 18 budget gate: outcome names the gate, got out={pb.stdout[-300:]!r}',
               'budget gate' in pb.stdout and 'rc=4' in pb.stdout)
        expect('case 18 budget gate: no solo session started', not ran_over)
        pu, ran_under = budget_lane('under', 7.0)
        expect(f'case 18 control: a 70 percent ticket merges, got rc={pu.returncode} out={pu.stdout[-300:]!r}',
               pu.returncode == 0 and ran_under)
