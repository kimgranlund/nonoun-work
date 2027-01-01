import json
import pathlib
import subprocess
import sys
from tickets import (PLUGIN, skips_path)


def cases(edit, expect, filer, run, snap, status, tmp):
    # ---- (skips): a solo, lean, fix, or full lane record needs the result or a ## Skipped entry per full-chain role ----
    PL = '- skip: planner; step: all; reason: no plan; decided: lane\n'
    FL = '- skip: filer; step: all; reason: closed by reason; decided: lane\n'

    def sk_root(name, lane_lines, skipped=None, files=(), status_done=True):
        r = pathlib.Path(tmp) / f'sk-{name}' / '.sdlc'
        run(r, 'new', ('feature', 'lean-a'))
        d = r / 'lean-a'
        for f in files:
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            (d / f).write_text('', encoding='utf-8')
        if lane_lines is not None or skipped is not None:
            t = '# Skips\n'
            if lane_lines is not None:
                t += '\n## Lane\n' + ''.join(f'- lane: {x}; point: p; reasons: r\n' for x in lane_lines)
            if skipped is not None:
                t += '\n## Skipped\n' + skipped
            (d / 'skips.md').write_text(t, encoding='utf-8')
        if status_done:
            edit(r, 'lean-a', r'^status:\s*\S+', 'status: done')
        run(r, 'roadmap')
        return r

    built = ('step-1/builder-L1.md', 'step-1/verifier-L1.md')
    rc, _, err = run(sk_root('fix-miss', ['fix'], files=built), 'check')
    expect(f'(skips) check: fix ticket missing the planner fails, the opt-in filer is not required: rc={rc} {err!r}',
           rc == 1 and err.endswith('lean-a: skips.md records lane fix but has no ## Skipped entry for planner'))
    rc, _, err = run(sk_root('fix-ok', ['fix'], PL + FL, files=built), 'check')
    expect(f'(skips) check: entries for planner and filer pass: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(sk_root('none', None, files=built), 'check')
    expect(f'(skips) check: done ticket with no skips.md passes: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(sk_root('nolane', None, '', files=built), 'check')
    expect(f'(skips) check: only ## Skipped, no lane, passes: rc={rc} {err!r}', rc == 0)
    fullres = ('planner-L2.md', 'filer-L1.md', 'step-1/builder-L1.md', 'step-1/verifier-L1.md')
    rc, _, err = run(sk_root('tofull', ['lean', 'full'], files=fullres), 'check')
    expect(f'(skips) check: lane lean then full with every result passes: rc={rc} {err!r}', rc == 0)
    ranrec = sk_root('ran-rec', ['full'], files=built)  # T-0499: planner and filer have run records but no result file
    (ranrec / 'lean-a' / 'runs.jsonl').write_text(
        '{"role": "planner", "level": "L2"}\n{"role": "filer", "level": "L1"}\n', encoding='utf-8')
    rc, _, err = run(ranrec, 'check')
    expect(f'(skips) check: lane full with run records for planner and filer, no skip line, passes: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(sk_root('tofull-miss', ['lean', 'full'], files=built), 'check')
    expect(f'(skips) check: lane full missing the planner fails: rc={rc} {err!r}',
           rc == 1 and err.endswith('lean-a: skips.md records lane full but has no ## Skipped entry for planner'))
    rc, _, err = run(sk_root('solo-miss', ['solo']), 'check')
    expect(f'(skips) check: lane solo with no entries fails: rc={rc} {err!r}',
           rc == 1 and err.endswith('lean-a: skips.md records lane solo but has no ## Skipped entry for planner'))
    rc, _, err = run(sk_root('solo-ok', ['solo'], PL + FL), 'check')
    expect(f'(skips) check: lane solo with planner and filer entries passes: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(sk_root('solo-open', ['solo'], status_done=False), 'check')
    expect(f'(skips) check: an open solo ticket without entries passes: rc={rc} {err!r}', rc == 0)
    sup = ('planner-L2.md', 'filer-L1.md', 'step-1/builder-L2.md', 'step-2.superseded-1/builder-L2.md')
    rc, _, err = run(sk_root('verif', ['lean'], files=sup), 'check')
    expect(f'(skips) check: step-1 without verifier fails, superseded step not named: rc={rc} {err!r}',
           rc == 1 and err.endswith('no ## Skipped entry for verifier step 1') and 'step 2' not in err)
    rc, _, err = run(sk_root('verif-all', ['lean'], '- skip: verifier; step: all; reason: x; decided: y\n',
                             files=sup), 'check')
    expect(f'(skips) check: step: all covers a verifier: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(sk_root('empty-reason', ['fix'], '- skip: planner; step: all; reason: ; decided: y\n' + FL,
                             files=built), 'check')
    expect(f'(skips) check: an empty reason does not count: rc={rc} {err!r}',
           rc == 1 and err.endswith('entry for planner'))
    r = sk_root('close-reason', ['fix'], files=built, status_done=False)
    rc, _, err = run(r, 'close', ('lean-a',), reason='x')
    sk = skips_path(r / 'lean-a')
    sk = sk.read_text(encoding='utf-8') if sk.is_file() else ''
    expect(f'(skips) T-0581: close --reason without entries writes the skip lines it needs and closes: '
           f'rc={rc} {err!r} {sk!r}',
           rc == 0 and status(r, 'lean-a') == 'done' and run(r, 'check')[0] == 0
           and '- skip: planner; step: all; reason: closed by reason (x); decided: tickets.py close --reason\n' in sk)
    # T-0581: close --preflight lists every item close would demand, one line each, and writes nothing
    r = sk_root('pre-full', ['full'], files=built, status_done=False)
    before = snap(r)
    rc, out, err = run(r, 'close', ('lean-a',), preflight=True, filer=False)
    expect(f'(skips) T-0581: preflight on a full-lane ticket with no skip entry lists it and exits 1, writing '
           f'nothing: rc={rc} {out!r} {err!r}',
           rc == 1 and any('no ## Skipped entry for planner' in ln for ln in err.splitlines())
           and any('verifier verdict' in ln for ln in err.splitlines())
           and 'nothing written' not in err and snap(r) == before and status(r, 'lean-a') == 'proposed')
    rc, out, err = run(r, 'close', ('lean-a',), preflight=True, reason='x')
    expect(f'(skips) T-0581: preflight with --reason is ready (--reason writes the skip lines): rc={rc} {out!r} '
           f'{err!r}', rc == 0 and out == 'ready' and snap(r) == before)
    rc, out, err = run(sk_root('pre-ok', ['fix'], PL + FL, files=built, status_done=False), 'close', ('lean-a',),
                       preflight=True, filer=False)
    expect(f'(skips) T-0581: preflight still names the verifier verdict when the skip entries are present: '
           f'rc={rc} {err!r}', rc == 1 and 'no ## Skipped entry' not in err and 'verifier verdict' in err)
    rc, _, err = run(r, 'close', ('lean-a',), preflight=True, dry_run=True)
    expect(f'(skips) T-0581: preflight refuses with --dry-run: rc={rc} {err!r}',
           rc == 1 and '--preflight' in err and snap(r) == before)
    # T-0581: two concurrent closes in one root run one after the other; the second reports waiting
    cl = pathlib.Path(tmp) / 'close-lock' / '.sdlc'
    for s in ('lock-a', 'lock-b'):
        run(cl, 'new', ('chore', s))
    mark = cl.parent / 'marks'
    mark.mkdir()
    drv = ('import pathlib, sys, time\nsys.path.insert(0, sys.argv[1])\nimport tickets\n'
           'mark, k = pathlib.Path(sys.argv[2]), sys.argv[3]\n'
           'real, notice = tickets.cmd_close, getattr(tickets, "close_wait_notice", None)\n'
           'def log(s):\n    with open(mark / "log", "a") as fh:\n        fh.write(s + "\\n")\n'
           'def gated(*a, **kw):\n    log("start-" + k)\n    (mark / ("in-" + k)).touch()\n'
           '    end = time.time() + 60\n'
           '    while k == "1" and not (mark / "waiting-2").exists() and time.time() < end:\n'
           '        time.sleep(0.02)\n'
           '    try:\n        return real(*a, **kw)\n    finally:\n        log("end-" + k)\n'
           'def waiting(p):\n    (mark / ("waiting-" + k)).touch()\n    notice(p)\n'
           'tickets.cmd_close, tickets.close_wait_notice = gated, waiting\nsys.exit(tickets.main(sys.argv[4:]))\n')

    def close_proc(k, s):
        return subprocess.Popen([sys.executable, '-c', drv, str(PLUGIN / 'scripts'), str(mark), k, '--root',
                                 str(cl), 'close', s, '--reason', 'lock test'],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    import time as _time
    procs = [close_proc('1', 'lock-a')]
    end = _time.time() + 60
    while not (mark / 'in-1').exists() and procs[0].poll() is None and _time.time() < end:
        _time.sleep(0.02)
    procs.append(close_proc('2', 'lock-b'))
    outs = [(*p.communicate(timeout=120), p.returncode) for p in procs]
    log = (mark / 'log').read_text(encoding='utf-8').split() if (mark / 'log').is_file() else []
    expect(f'(T-0581) two concurrent closes run one after the other and the second reports waiting: {log!r} '
           f'{outs!r}',
           all(rc == 0 for _, _, rc in outs) and log == ['start-1', 'end-1', 'start-2', 'end-2']
           and 'waiting' in outs[1][1] and status(cl, 'lock-a') == 'done' and status(cl, 'lock-b') == 'done'
           and (cl / 'runtime' / '.gitignore').read_text(encoding='utf-8') == '*\n')
    r = sk_root('close-filer', ['lean'], files=built, status_done=False)
    filer('filer-L1.md', 'None', 'None', slug='lean-a')(r)
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(skips) close (filer path) on lean ticket without planner refuses: rc={rc} {err!r}',
           rc == 1 and 'no ## Skipped entry for planner;' in err and status(r, 'lean-a') == 'proposed')
    r = sk_root('close-ok', ['fix'], PL + FL, files=built, status_done=False)
    rc, out, err = run(r, 'close', ('lean-a',), reason='x')
    expect(f'(skips) close --reason with entries succeeds: rc={rc} {err!r}',
           rc == 0 and status(r, 'lean-a') == 'done' and run(r, 'check')[0] == 0)

    # ---- (docs-only) T-0429: a docs, records and reports only diff closes with no verifier result; anything else still needs one ----
    import subprocess as _sp

    def vs_root(name, change, handoff_tail='', base_files=(), recorded=True, lane='lean'):
        r = sk_root(name, [lane], PL + FL, files=('step-1/builder-L1.md',), status_done=False)
        top = r.parent
        for rel, text in base_files:
            (top / rel).parent.mkdir(parents=True, exist_ok=True)
            (top / rel).write_text(text, encoding='utf-8')
        if handoff_tail:
            with open(r / 'lean-a' / 'handoff.md', 'a', encoding='utf-8') as fh:
                fh.write(handoff_tail)
        git = lambda *a: _sp.run(['git', '-C', str(top), *a], capture_output=True, text=True, check=True)
        git('init', '-q')
        git('config', 'user.email', 't@t')
        git('config', 'user.name', 't')
        git('add', '-A')
        git('commit', '-qm', 'base')
        if recorded:
            (r / 'lean-a' / 'step-1' / 'base-sha').write_text(git('rev-parse', 'HEAD').stdout, encoding='utf-8')
        for rel, text in change:
            (top / rel).parent.mkdir(parents=True, exist_ok=True)
            (top / rel).write_text(text, encoding='utf-8')
        return r

    NOVER = 'no ## Skipped entry for verifier step 1'
    r = vs_root('vs-docs', [('docs/specs/x.md', '# x\n'), ('.sdlc/lean-a/notes.md', 'n\n')])
    rc, out, err = run(r, 'close', ('lean-a',), reason='x')
    expect(f'(docs-only) close --reason on a docs and records diff needs no verifier: rc={rc} {err!r}',
           rc == 0 and status(r, 'lean-a') == 'done')
    sk = (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8')
    expect('(docs-only) the waiver is recorded as a counting skip entry under ## Skipped',
           '- skip: verifier; step: all; reason: docs-only diff against ' in sk and sk.index('## Skipped') < sk.index('- skip: verifier'))
    expect(f'(docs-only) check passes after the waiver: {run(r, "check")[2]!r}', run(r, 'check')[0] == 0)
    r = vs_root('vs-script', [('docs/specs/x.md', '# x\n'), ('scripts/tool.py', 'x = 1\n')])
    rc, _, err = run(r, 'close', ('lean-a',))  # the filer route: the skip gate refuses before the filer read
    expect(f'(docs-only) a diff touching one script path still needs a verifier: rc={rc} {err!r}',
           rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed'
           and 'docs-only diff' not in (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8'))
    for rel in ('plugins/p/skills/s/SKILL.md', 'plugins/p/agents/a.md'):
        r = vs_root('vs-md-' + rel.split('/')[2], [(rel, '# role\n')])
        rc, _, err = run(r, 'close', ('lean-a',))
        expect(f'(docs-only) a Markdown file under {rel.split("/")[2]}/ still needs a verifier: rc={rc} {err!r}',
               rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
    r = vs_root('vs-red', [('.sdlc/lean-a/notes.md', 'n\n')], base_files=[('docs/loose.md', '# loose\n')])
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(docs-only) a record-only diff that fails docs_check still needs a verifier: rc={rc} {err!r}',
           rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
    r = vs_root('vs-override', [('docs/specs/x.md', '# x\n')], handoff_tail='\nverifier: L2\n')
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(docs-only) a verifier: L2 line in the handoff keeps the verifier: rc={rc} {err!r}',
           rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
    r = vs_root('vs-nobase', [('docs/specs/x.md', '# x\n')], recorded=False)
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(docs-only) no recorded base keeps the verifier: rc={rc} {err!r}', rc == 1 and NOVER in err)

    # ---- (tests-gate) T-0496: a qualifying L2 solo pilot ticket closes with no verifier result; pilot off or a report gap keeps it ----
    import redck as _redck

    def tg_root(name, pilot=True, exits=0):
        span = 'grep -q beta tool.py'
        files = [('tool.py', 'alpha\n'), ('.sdlc/lean-a/runs.jsonl', '{"role":"solo","level":"L2","file":"solo-L2-a.md"}\n'),
                 ('.sdlc/lean-a/solo-L2-a.md', f'- `{span}` exit {exits}\n')]
        if pilot:
            files.append(('.sdlc/config', 'tests_gate: pilot\n'))
        r = vs_root(name, [('tool.py', 'beta\n')], lane='solo', base_files=files,
                    handoff_tail=f'\n## Acceptance criteria\n- (red) `{span}`\n')
        edit(r, 'lean-a', r'^- Done when:.*$', f'- Done when: `{span}` exits 0')
        with open(r / 'lean-a' / 'red-checkpoint.jsonl', 'w', encoding='utf-8') as fh:
            for line, sp in _redck.red_items(r / 'lean-a' / 'handoff.md'):
                fh.write(json.dumps({'type': 'control', 'criterion_sha256': _redck.criterion_hash(line, sp),
                                     'phase': 'pre-edit', 'result': 'red'}) + '\n')
        return r

    r = tg_root('tg-ok')
    rc, out, err = run(r, 'close', ('lean-a',), reason='x')
    expect(f'(tests-gate) a qualifying pilot ticket closes with no verifier result: rc={rc} {err!r}',
           rc == 0 and status(r, 'lean-a') == 'done')
    sk = (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8')
    expect('(tests-gate) the skip is recorded as a counting entry under ## Skipped',
           '- skip: verifier; step: all; reason: tests-gate diff against ' in sk and sk.index('## Skipped') < sk.index('- skip: verifier'))
    expect(f'(tests-gate) check passes after the skip: {run(r, "check")[2]!r}', run(r, 'check')[0] == 0)
    r = tg_root('tg-off', pilot=False)
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(tests-gate) the same ticket without the config line still needs a verifier: rc={rc} {err!r}',
           rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed'
           and 'tests-gate diff' not in (r / 'lean-a' / 'skips.md').read_text(encoding='utf-8'))
    r = tg_root('tg-report', exits=1)
    rc, _, err = run(r, 'close', ('lean-a',))
    expect(f'(tests-gate) a report missing one exit line still needs a verifier: rc={rc} {err!r}',
           rc == 1 and NOVER in err and status(r, 'lean-a') == 'proposed')
