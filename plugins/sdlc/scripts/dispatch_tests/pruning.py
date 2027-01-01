import contextlib
import io
import json
import order
import os
import re
import shlex
import subprocess
import wtroot
from pathlib import Path
from unittest.mock import patch
from .fixtures import clean_env, cwd
from dispatch import PLUGIN, PRUNE_REL, PRUNE_ROLES, git, main, prune_lines, prune_read, queue_prune, solo_dispatch


def register_selftest(cases, BODY, R, attempt_of, case, dead, go, gt, init_repo, live, live_pid, mk, prep, put, step,
                      ticket):
    @cases(93)
    def case_9_prune():
        from . import tmp
        from dispatch import script
        rb = tmp / 'B' if (tmp / 'B').is_dir() else mk(tmp / 'B')  # case 9's records repo, made here when this case runs alone

        # T-0368 prune: prepare sets the flag per role; record queues exactly the pruneable agents; prune lists and clears the queue.
        for i, role in enumerate(PRUNE_ROLES + ('builder',)):
            put(rb / '.sdlc' / ('pf%d' % i) / 'handoff.md')
            rc, got, err = prep(rb, role, 'L1', '.sdlc/pf%d/handoff.md' % i, '--dry-run', SDLC_SPECGATE='off')
            case('prune flag: prepare sets prune %s for %s' % (role != 'builder', role), rc == 0 and got['prune'] is (role != 'builder'))
            rc, team, err = prep(rb, role, 'L1', '.sdlc/pf%d/handoff.md' % i, '--dry-run',
                                 SDLC_SPECGATE='off', CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1')
            case('T-1626 teams keeps the name for ' + role, rc == 0 and team['name'] == got['name'])
        rc, got, err = prep(rb, 'scout', 'L1', '.sdlc/pf0/handoff.md', '--dry-run', '--no-prune')
        case('prune flag: --no-prune turns a one-shot role off', rc == 0 and got['prune'] is False)
        rc, got, err = prep(rb, 'builder', 'L1', '.sdlc/pf9/handoff.md', '--dry-run', '--prune')
        case('prune flag: --prune turns a builder on', rc == 0 and got['prune'] is True)
        try:
            rc, got, err = prep(rb, 'scout', 'L1', '.sdlc/pf0/handoff.md', '--dry-run', '--prune', '--no-prune')
        except SystemExit as e:
            rc = e.code
        case('prune flag: --prune with --no-prune is a usage error', rc == 2)

        rp = mk(tmp / 'C')
        def queued(repo):
            return prune_read(str(repo))

        FILER = '## Warnings\nNone\n\n## PR title\nt\n\n## PR body\nb\n\n## Changelog entry\nc\n\n## Follow-ups\n%s\n'
        for name in ('q1', 'q2', 'q3', 'q4', 'q4b', 'q5', 'q6', 'q7'):
            put(rp / '.sdlc' / name / 'handoff.md')
        rc, got, err, out = go(rp, 'verifier', 'L1', '.sdlc/q1/handoff.md', body=BODY['verifier'], agent_id='ag-v')
        q = queued(rp)
        case('prune record: a recorded verifier prints prune: <name> and is queued with id, role, level and time',
             rc == 0 and 'prune: %s' % got['name'] in out.splitlines() and len(q) == 1
             and (q[0]['name'], q[0]['agent_id'], q[0]['role'], q[0]['level']) == (got['name'], 'ag-v', 'verifier', 'L1') and q[0]['recorded_at'])
        rc, got, err, out = go(rp, 'builder', 'L1', '.sdlc/q2/handoff.md', body=BODY['builder'], agent_id='ag-b')
        case('prune record: a recorded builder prints no prune line and is not queued', rc == 0 and 'prune:' not in out and len(queued(rp)) == 1)
        rc, got, err, out = go(rp, 'scout', 'L1', '.sdlc/q3/handoff.md', body=None, said='boom no heading', agent_id='ag-f')
        case('prune record: a failed record (exit 1) is not queued', rc == 1 and 'prune:' not in out and len(queued(rp)) == 1)
        rc, got, err, out = go(rp, 'filer', 'L1', '.sdlc/q4/handoff.md', body=FILER % 'fix-now: tidy the thing', agent_id='ag-p')
        case('prune record: a filer whose ## Follow-ups is not None still prints prune: <name> and is queued (T-0531)',
             rc == 0 and 'prune: %s' % got['name'] in out.splitlines() and len(queued(rp)) == 2)
        rc, got, err, out = go(rp, 'verifier', 'L1', '.sdlc/q4b/handoff.md', body=BODY['verifier'] + '\n## Follow-ups\nfix-now: tidy the thing\n', agent_id='ag-w')
        case('prune record: a non-filer result with a pending follow-up is not queued (negative control)',
             rc == 0 and 'prune:' not in out and len(queued(rp)) == 2)
        rc, got, err, out = go(rp, 'filer', 'L1', '.sdlc/q5/handoff.md', body=FILER % 'None', agent_id='ag-n')
        case('prune record: a result whose follow-ups are None is queued', rc == 0 and 'prune: %s' % got['name'] in out and len(queued(rp)) == 3)
        rc, got, err, out = go(rp, 'planner', 'L1', '.sdlc/q6/handoff.md', body=BODY['planner'], agent_id='ag-x', mutate={'prune': False})
        case('prune record: a dispatch with prune false is not queued (negative control)', rc == 0 and 'prune:' not in out and len(queued(rp)) == 3)
        rc, got, err, out = go(rp, 'planner', 'L1', '.sdlc/q7/handoff.md', body=BODY['planner'], agent_id='ag-z')
        d7, a7 = json.loads(Path(got['dispatch_file']).read_text()), attempt_of(got)
        again = io.StringIO()
        sib = Path(got['artifacts_dir']) / 'planner-L1-9.attempt.json'
        sib.write_text(json.dumps({'agent_name': got['name'], 'status': 'running'}))
        with contextlib.redirect_stdout(again):
            requeued = queue_prune(d7, a7, 'ag-z')
        case('prune record: an agent with another attempt still open is not queued', requeued is False and again.getvalue() == '')
        sib.unlink()

        # T-0645 advance: record, drop the pruned verifier, steps.py next, then prepare the next role or print stop.
        def adv(tag, vbody):
            repo = mk(tmp / ('adv-' + tag))
            go(repo, 'builder', 'L2', step + '/handoff.md', body=BODY['builder'], agent_id='ag-b')
            rc, vgot, err = prep(repo, 'verifier', 'L1', step + '/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
            Path(vgot['result']).write_text(vbody, encoding='utf-8')
            before = sorted(Path(vgot['artifacts_dir']).glob('*.dispatch.json'))
            e, o = io.StringIO(), io.StringIO()
            with clean_env(SDLC_DISPATCH_PARENT_PID=live_pid), cwd(repo), contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
                try:
                    rc = main(['advance', vgot['dispatch_file'], '--agent-id', 'ag-v'])
                except SystemExit as x:  # no advance subcommand: a usage error, so each case fails rather than the run
                    rc = x.code
            after = sorted(Path(vgot['artifacts_dir']).glob('*.dispatch.json'))
            js = o.getvalue()[o.getvalue().find('\n{') + 1:] if '\n{' in o.getvalue() else ''
            return rc, vgot, o.getvalue(), json.loads(js) if js else None, before, after, prune_read(str(repo))
        def section_of(path, heading):
            import steps
            return [l for l in (steps.section(path, heading) or []) if l.strip()]
        fail_body = BODY['verifier'].replace('## Verdict\npass', '## Verdict\nfail').replace('## For the next attempt\nNone', '## For the next attempt\nfix x')
        rc, vgot, out, nxt, before, after, q = adv('fail', fail_body)
        case('T-0645 advance on a verifier fail records, prints TaskStop task_id=<verifier>, drops it from prune.json, and prints a builder dispatch JSON whose file exists',
             rc == 0 and 'TaskStop task_id=%s' % vgot['name'] in out.splitlines() and vgot['name'] not in [x['name'] for x in q]
             and attempt_of(vgot)['status'] == 'completed' and nxt is not None and nxt['role'] == 'builder' and nxt['level'] == 'L2'
             and Path(nxt['dispatch_file']).is_file() and len(after) == len(before) + 1
             and section_of(Path(vgot['handoff']), 'Previous attempt') == ['From %s:' % Path(vgot['result']).name, 'fix x'])
        rc, vgot, out, nxt, before, after, q = adv('pass', BODY['verifier'])
        case('T-0645 advance on a verifier pass prints stop: done and writes no new dispatch file',
             rc == 0 and any(l.startswith('stop: done') for l in out.splitlines()) and nxt is None and after == before
             and '## Previous attempt' not in Path(vgot['handoff']).read_text()
             and attempt_of(vgot)['status'] == 'completed')
        rc, vgot, out, nxt, before, after, q = adv('invalid', 'not a report\n')
        case('T-0645 advance on an invalid result exits 3 and prepares nothing',
             rc == 3 and nxt is None and after == before and 'TaskStop' not in out and 'stop:' not in out)
        # T-0688 advance on a ticket-level completion: an L2 solo prepares the ticket verifier, a ticket verifier pass or fail
        # prints the close or stop line.
        def adv_ticket(tag, dispatch_file, repo, *flags):
            ad = Path(json.loads(Path(dispatch_file).read_text())['artifacts_dir'])
            before = sorted(ad.glob('*.dispatch.json'))
            o = io.StringIO()
            with clean_env(SDLC_DISPATCH_PARENT_PID=live_pid), cwd(repo), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(o):
                rc = main(['advance', *flags, dispatch_file])
            js = o.getvalue()[o.getvalue().find('{'):] if '{' in o.getvalue() else ''
            return rc, o.getvalue(), json.loads(js) if js else None, before, sorted(ad.glob('*.dispatch.json'))
        sr = mk(tmp / 'adv-solo')
        sh = (sr / '.sdlc' / 't' / 'handoff.md').resolve()
        srd = order.records_dir(sh.parent)
        srd.mkdir(parents=True, exist_ok=True)
        sdf = srd / 'solo-L2-t.dispatch.json'
        sdf.write_text(json.dumps(dict(role='solo', tier='L2', level='L2', model='opus', name='solo-L2-t', attempt_id='a' * 32,
                                       artifacts_dir=str(srd), handoff=str(sh), verifier='python3 dispatch.py prepare verifier L2 %s' % sh)))
        rc, out, nxt, before, after = adv_ticket('solo', str(sdf), sr)
        case('T-0688 advance on an L2 solo dispatch prints a ticket verifier dispatch JSON whose dispatch_file exists',
             rc == 0 and nxt is not None and nxt['role'] == 'verifier' and nxt['level'] == 'L2' and Path(nxt['dispatch_file']).is_file()
             and len(after) == len(before) + 1)
        # T-0760: a solo whose report says blocked is not done: advance prints stop: blocked and prepares no verifier (L1 or L2).
        import solo_run
        for lvl in ('L2', 'L1'):
            bdir = mk(tmp / ('adv-solo-blocked-' + lvl)) / '.sdlc' / 'n'
            bdir.mkdir(parents=True)
            (bdir / 'handoff.md').write_text('x\n', encoding='utf-8')
            with clean_env(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                bdisp = solo_run.dispatch_json(str(bdir), lvl, 'brief')[1]
            Path(bdisp['result']).write_text('blocked: plan defect: criterion 2 exits 1 on a correct tree\n\n# report\nverify: needed\n', encoding='utf-8')
            rc, out, nxt, before, after = adv_ticket('solo-blocked-' + lvl, str(order.records_dir(bdir) / ('%s.dispatch.json' % bdisp['name'])), bdir.parent.parent)
            case('T-0760 advance on a %s solo dispatch whose report says blocked prints stop: blocked and prepares no verifier' % lvl,
                 rc == 0 and '\nstop: blocked ' in '\n' + out and 'plan defect' in out and nxt is None and after == before and 'next: close' not in out)
        # T-0810: a solo whose report says already fixed has nothing to verify: advance prints the close line with a reason.
        for lvl in ('L2', 'L1'):
            adir = mk(tmp / ('adv-solo-fixed-' + lvl)) / '.sdlc' / 'n'
            adir.mkdir(parents=True)
            (adir / 'handoff.md').write_text('x\n', encoding='utf-8')
            with clean_env(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                adisp = solo_run.dispatch_json(str(adir), lvl, 'brief')[1]
            Path(adisp['result']).write_text('already fixed: gate_lock round robin landed in T-0409\n', encoding='utf-8')
            rc, out, nxt, before, after = adv_ticket('solo-fixed-' + lvl, str(order.records_dir(adir) / ('%s.dispatch.json' % adisp['name'])), adir.parent.parent)
            case('T-0810 advance on a %s solo dispatch whose report says already fixed prints the close line with a reason and prepares no verifier' % lvl,
                 rc == 0 and nxt is None and after == before and 'next: close' in out and '--reason' in out and 'already fixed: gate_lock' in out)
        # T-0779: an L1 solo whose report holds a `not run (host sandbox)` criterion gets an L1 verifier to run it; without the
        # marker it still prints the close line
        for tag, body, want in (('unrun', '- `python3 a.py check` not run (host sandbox)\nverify: needed\n', True),
                                ('run', '- `python3 a.py check` exit 0\nverify: needed\n', False)):
            udir = mk(tmp / ('adv-solo-' + tag)) / '.sdlc' / 'n'
            udir.mkdir(parents=True)
            (udir / 'handoff.md').write_text('x\n', encoding='utf-8')
            with clean_env(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                udisp = solo_run.dispatch_json(str(udir), 'L1', 'brief')[1]
            Path(udisp['result']).write_text('# report\n' + body, encoding='utf-8')
            rc, out, nxt, before, after = adv_ticket('solo-' + tag, str(order.records_dir(udir) / ('%s.dispatch.json' % udisp['name'])), udir.parent.parent)
            case('T-0779 advance on an L1 solo report %s a not run (host sandbox) criterion %s' % ('holding' if want else 'without',
                 'prepares an L1 verifier' if want else 'prints the close line'),
                 rc == 0 and ((nxt is not None and nxt['role'] == 'verifier' and nxt['level'] == 'L1' and len(after) == len(before) + 1)
                              if want else (nxt is None and after == before and 'close' in out)))
        # T-0718: after a verifier L3 fail and a solo rebuild, advance prepares the reverify at L3 (the ticket default is L2);
        # a pass verdict at L3 leaves the default.
        for tag, vbody, want in (('fail', fail_body, 'L3'), ('pass', BODY['verifier'], 'L2')):
            fr = mk(tmp / ('adv-solo-' + tag))
            fh = (fr / '.sdlc' / 't' / 'handoff.md').resolve()
            frd = order.records_dir(fh.parent)
            frd.mkdir(parents=True, exist_ok=True)
            (frd / 'verifier-L3.md').write_text(vbody, encoding='utf-8')
            fdf = frd / 'solo-L2-t.dispatch.json'
            fdf.write_text(json.dumps(dict(role='solo', tier='L2', level='L2', model='opus', name='solo-L2-t', attempt_id='a' * 32,
                                           artifacts_dir=str(frd), handoff=str(fh), verifier='python3 dispatch.py prepare verifier L2 %s' % fh)))
            rc, out, nxt, before, after = adv_ticket('solo-' + tag, str(fdf), fr)
            case('T-0718 advance on an L2 solo dispatch after a verifier L3 %s prepares the reverify at %s' % (tag, want),
                 rc == 0 and nxt is not None and nxt['role'] == 'verifier' and nxt['level'] == want and len(after) == len(before) + 1)
        # T-0732 (#61): `pre_verify_role: ui-designer L1` and `pre_verify_paths:` in .sdlc/config route an L2 solo, or a step
        # build, whose diff touches those paths through that review before the verifier: a pass review advances to the
        # verifier, changes-required goes back to the solo (stop line) or the builder (rebuild). Opt-in: with no config line,
        # or a diff outside the paths, advance prepares the verifier as before.
        PRE = 'pre_verify_role: ui-designer L1\npre_verify_paths: packages/styles/src/** packages/tokens/src/**\n'
        ui_review = '## Mode\nreview\n\n## Verdict\n%s\n\n## Decisions\nd\n\n## Findings\n%s\n'
        def pre_solo(tag, config, touched):
            pr = mk(tmp / ('adv-pre-' + tag))
            base = git('rev-parse', 'HEAD', cwd=str(pr)).stdout.strip()
            if config:
                put(pr / '.sdlc' / 'config', config)
            put(pr / touched, 'x\n')
            subprocess.run(['git', '-C', str(pr), 'add', touched], check=True)
            subprocess.run(['git', '-C', str(pr), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                            'commit', '-q', '-m', 'recipe'], check=True)
            ph = (pr / '.sdlc' / 't' / 'handoff.md').resolve()
            prd = order.records_dir(ph.parent)
            prd.mkdir(parents=True, exist_ok=True)
            pdf = prd / 'solo-L2-t.dispatch.json'
            pdf.write_text(json.dumps(dict(role='solo', tier='L2', level='L2', model='opus', name='solo-L2-t', attempt_id='a' * 32, base_sha=base,
                                           artifacts_dir=str(prd), handoff=str(ph), verifier='python3 dispatch.py prepare verifier L2 %s' % ph)))
            return pr, pdf
        for tag, config, touched, want in (('hit', PRE, 'packages/styles/src/a.css', ('ui-designer', 'L1')),
                                           ('no-config', '', 'packages/styles/src/a.css', ('verifier', 'L2')),
                                           ('miss', PRE, 'lib/a.py', ('verifier', 'L2'))):
            pr, pdf = pre_solo(tag, config, touched)
            rc, out, nxt, before, after = adv_ticket('pre-' + tag, str(pdf), pr)
            got_want = nxt is not None and (nxt['role'], nxt['level']) == want and len(after) == len(before) + 1
            case('T-0732 advance on an L2 solo dispatch whose diff %s prepares %s %s' % (
                 {'hit': 'touches pre_verify_paths', 'no-config': 'touches the paths with no pre_verify_role line',
                  'miss': 'misses pre_verify_paths'}[tag], *want), rc == 0 and got_want)
            if tag != 'hit' or not got_want:
                continue
            review_handoff = Path(nxt['handoff'])
            case('T-0732 the pre-verify review handoff beside the ticket handoff holds mode: review and the touched path, and its dispatch names the solo dispatch',
                 review_handoff.parent == Path(json.loads(pdf.read_text())['handoff']).parent and 'mode: review' in review_handoff.read_text()
                 and 'packages/styles/src/a.css' in review_handoff.read_text()
                 and json.loads(Path(nxt['dispatch_file']).read_text()).get('pre_verify_of') == str(pdf))
            Path(nxt['result']).write_text(ui_review % ('changes-required', '- blocking: token drift. Rule: tokens'), encoding='utf-8')
            rc, out, nxt2, before, after = adv_ticket('pre-cr', nxt['dispatch_file'], pr)
            case('T-0732 advance on a changes-required pre-verify review of a solo prints stop: changes-required and prepares nothing',
                 rc == 0 and '\nstop: changes-required ' in '\n' + out and 'solo' in out and nxt2 is None and after == before)
            pdf_data = json.loads(pdf.read_text())
            pr2, pdf2 = pr, pdf
            rc, out, rev2, before, after = adv_ticket('pre-again', str(pdf2), pr2)
            Path(rev2['result']).write_text(ui_review % ('pass', 'None'), encoding='utf-8')
            rc, out, nxt3, before, after = adv_ticket('pre-pass', rev2['dispatch_file'], pr2)
            case('T-0732 advance on the solo again after changes-required reviews again, and a pass review prepares the ticket verifier L2',
                 pdf_data['role'] == 'solo' and rev2['role'] == 'ui-designer' and rc == 0 and nxt3 is not None
                 and (nxt3['role'], nxt3['level']) == ('verifier', 'L2') and len(after) == len(before) + 1)
            # T-0788: the verifier then fails; a solo fix outside pre_verify_paths keeps the passing review, a fix inside reviews again
            Path(nxt3['result']).write_text(fail_body, encoding='utf-8')
            put(pr / 'lib' / 'b.py', 'y\n')
            rc, out, nxt4, before, after = adv_ticket('pre-fix-out', str(pdf), pr)
            case('T-0788 advance on the solo after a verifier fail and a fix outside pre_verify_paths prepares the verifier, not the review',
                 rc == 0 and nxt4 is not None and (nxt4['role'], nxt4['level']) == ('verifier', 'L2') and len(after) == len(before) + 1)
            put(pr / 'packages' / 'styles' / 'src' / 'a.css', 'fixed\n')
            rc, out, nxt5, before, after = adv_ticket('pre-fix-in', str(pdf), pr)
            case('T-0788 advance on the solo after a fix inside pre_verify_paths since the passing review prepares the review again',
                 rc == 0 and nxt5 is not None and (nxt5['role'], nxt5['level']) == ('ui-designer', 'L1') and len(after) == len(before) + 1)
        # the step path: steps.py next after a builder prints review L1, a pass review then verify, changes-required a rebuild
        for tag, verdict, want in (('pass', ('pass', 'None'), ('verifier', 'L1')), ('cr', ('changes-required', '- blocking: drift. Rule: tokens'), ('builder', 'L2'))):
            sp = mk(tmp / ('adv-pre-step-' + tag))
            put(sp / '.sdlc' / 'config', PRE)
            _, bgot, _ = prep(sp, 'builder', 'L2', step + '/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
            put(sp / 'packages' / 'tokens' / 'src' / 't.json', '{}\n')
            Path(bgot['result']).write_text(BODY['builder'], encoding='utf-8')
            rc, out, rev, before, after = adv_ticket('pre-step', bgot['dispatch_file'], sp)
            import steps
            with cwd(sp):
                shown = steps.next_action(Path(bgot['handoff']).parent)
            case('T-0732 advance after a step builder whose diff touches pre_verify_paths prepares ui-designer L1, and steps.py next prints review L1',
                 rc == 0 and rev is not None and (rev['role'], rev['level']) == ('ui-designer', 'L1') and shown[:2] == ('review', 1)
                 and Path(rev['handoff']).name == 'pre-verify.md' and 'mode: review' in Path(rev['handoff']).read_text())
            if rev is None:
                continue
            Path(rev['result']).write_text(ui_review % verdict, encoding='utf-8')
            rc, out, nxt, before, after = adv_ticket('pre-step-' + tag, rev['dispatch_file'], sp)
            case('T-0732 advance on a %s pre-verify review of a step prepares %s %s on the step handoff' % (verdict[0], *want),
                 rc == 0 and nxt is not None and (nxt['role'], nxt['level']) == want and Path(nxt['handoff']).name == 'handoff.md'
                 and (tag == 'pass' or section_of(Path(nxt['handoff']), 'Previous attempt') == ['From %s:' % Path(rev['result']).name, verdict[1]]))
        # a step dir outside any .sdlc state root (the legacy layout) still advances a verifier fail to a rebuild, and a
        # .sdlc/config with no pre_verify_role line routes a touching build straight to the verifier
        lg = mk(tmp / 'adv-pre-legacy')
        put(lg / 'work' / 't' / 'step-1' / 'handoff.md', '## Task goal\ng\n\n## Step 1: x\nlevel: L2\n')
        go(lg, 'builder', 'L2', 'work/t/step-1/handoff.md', body=BODY['builder'], agent_id='ag-b')
        _, lv, _ = prep(lg, 'verifier', 'L1', 'work/t/step-1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(lv['result']).write_text(fail_body, encoding='utf-8')
        try:
            rc, out, nxt, before, after = adv_ticket('pre-legacy', lv['dispatch_file'], lg)
        except TypeError as x:
            rc, nxt = repr(x), None
        case('T-0732 advance on a verifier fail in a step dir outside .sdlc prepares the rebuild without error',
             rc == 0 and nxt is not None and (nxt['role'], nxt['level']) == ('builder', 'L2'))
        nc = mk(tmp / 'adv-pre-noline')
        put(nc / '.sdlc' / 'config', 'pre_verify_paths: packages/tokens/src/**\nlane_ports: 47400-47499\n')
        _, bgot, _ = prep(nc, 'builder', 'L2', step + '/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        put(nc / 'packages' / 'tokens' / 'src' / 't.json', '{}\n')
        Path(bgot['result']).write_text(BODY['builder'], encoding='utf-8')
        rc, out, nxt, before, after = adv_ticket('pre-noline', bgot['dispatch_file'], nc)
        case('T-0732 a .sdlc/config with no pre_verify_role line routes a step build touching the paths to verifier L1',
             rc == 0 and nxt is not None and (nxt['role'], nxt['level']) == ('verifier', 'L1'))
        # a review with no pass or changes-required verdict (a blocked one) stops: the declared review is never skipped
        sp = mk(tmp / 'adv-pre-step-blocked')
        put(sp / '.sdlc' / 'config', PRE)
        _, bgot, _ = prep(sp, 'builder', 'L2', step + '/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        put(sp / 'packages' / 'tokens' / 'src' / 't.json', '{}\n')
        Path(bgot['result']).write_text(BODY['builder'], encoding='utf-8')
        rc, out, rev, before, after = adv_ticket('pre-step-blocked', bgot['dispatch_file'], sp)
        Path(rev['result']).write_text('## Mode\nblocked: which token set?\n\n## Decisions\nNone\n\n## Findings\nNone\n', encoding='utf-8')
        rc, out, nxt, before, after = adv_ticket('pre-step-blocked-2', rev['dispatch_file'], sp)
        case('T-0732 advance on a blocked pre-verify review of a step prints stop: and prepares no verifier',
             rc == 0 and '\nstop: stop ' in '\n' + out and nxt is None and after == before)
        # T-0747: advance on the L2 solo dispatch `fanout.py prep` writes prepares the verifier on the host worktree the solo built
        # in (found by the agent id, else the branch, else the recorded tree): the brief's Tree and Handoff name that tree's copy.
        # The level comes from main's copy (pinned L3 here), so a lane copy that drops the pin does not lower it; no worktree
        # at all falls back to main rather than refusing.
        import fanout
        pname, pid = 'T-0001-solo', 'abc123'
        for tag, wt, branch, pin, flags, want_lane in (
                ('named', pname, 'worktree-' + pname, True, (), True),
                ('lane copy drops the pin', pname, 'worktree-' + pname, False, (), True),
                ('agent-<id> worktree', 'agent-' + pid, 'worktree-other', True, ('--agent-id', pid), True),
                ('no worktree', None, None, True, (), False)):
            pr = mk(tmp / ('adv-prep-' + re.sub(r'\W+', '-', tag)))
            ptask = pr / '.sdlc' / 't'
            put(ptask / 'handoff.md', '## Goal\nx\n\nverifier: L3\n')
            plane = pr / fanout.HOST_WORKTREES / (wt or pname)
            if wt:
                subprocess.run(['git', '-C', str(pr), 'worktree', 'add', '-q', '-b', branch, str(plane)], check=True)
                put(plane / '.sdlc' / 't' / 'handoff.md', '## Goal\nx\n' + ('\nverifier: L3\n' if pin else ''))
            pd = {'subagent_type': 'sdlc:solo-L2', 'name': pname, 'model': 'opus', 'effort': 'medium', 'prompt': 'p', 'tier': 'L2', 'prune': False,
                  'ticket': 'T-0001', 'branch': 'worktree-' + pname, 'worktree': fanout.HOST_WORKTREES + '/' + pname, 'handoff': '.sdlc/t/handoff.md',
                  'verifier': 'python3 dispatch.py prepare verifier L2 %s/.sdlc/t/handoff.md' % (fanout.HOST_WORKTREES + '/' + pname),
                  'result': str(order.records_dir(ptask) / (pname + '.md')), 'base_sha': None}
            pd['attempt_id'] = fanout.write_solo_row(ptask, 'L2', pname + '.md')
            pfile = order.records_dir(ptask, create=True) / (pname + '.dispatch.json')
            pfile.write_text(json.dumps(fanout.solo_record(pd, ptask, 'L2', pr), indent=2) + '\n', encoding='utf-8')
            Path(pd['result']).write_text('## Report\ndone\n', encoding='utf-8')
            prc, pout, pnxt, _, _ = adv_ticket('prep-solo', str(pfile), pr, *flags)
            want_tree = os.path.realpath(str(plane if want_lane else pr))
            want_hand = os.path.join(want_tree, '.sdlc', 't', 'handoff.md')
            case('T-0747 advance on an L2 prep solo dispatch (%s) prepares the verifier at L3 on %s: Tree and Handoff name it' % (tag, 'the host worktree' if want_lane else 'main'),
                 prc == 0 and pnxt is not None and pnxt['role'] == 'verifier' and pnxt['level'] == 'L3' and pnxt['tree'] == want_tree
                 and 'Tree: %s ' % want_tree in pnxt['prompt'] and 'Handoff: %s' % want_hand in pnxt['prompt'])
        # T-0763: two prep solos in flight, each with its provisional host record <id>-solo; the host named the trees
        # agent-<id>. Before A's advance neither tree binds (wtroot reads a record only by the tree it names), so status and
        # next on A from main read main and B's tree never answers for A; advance --agent-id rebinds A's record to its own
        # tree, after which status and next from main read A's records there, while B stays unbound.
        import lanes
        hr = mk(tmp / 'adv-prep-host')
        hrd = lanes.Ctx(str(hr)).root / 'host'

        def host_solo(tid, aid):
            hname = tid + '-solo'
            htask = hr / '.sdlc' / tid.lower()
            put(htask / 'handoff.md', '---\nid: %s\ntitle: host lane\nsize: L2\n---\n\n## Goal\nx\n' % tid)
            lanes.host_record(hname, branch='worktree-' + hname, into='main', tickets=[tid], base='b' * 40, cwd=str(hr))
            hd = {'subagent_type': 'sdlc:solo-L2', 'name': hname, 'model': 'opus', 'effort': 'medium', 'prompt': 'p', 'tier': 'L2',
                  'prune': False, 'ticket': tid, 'branch': 'worktree-' + hname, 'worktree': fanout.HOST_WORKTREES + '/' + hname,
                  'handoff': '.sdlc/%s/handoff.md' % tid.lower(), 'verifier': 'python3 dispatch.py prepare verifier L2 x',
                  'result': str(order.records_dir(htask) / (hname + '.md')), 'base_sha': None}
            hd['attempt_id'] = fanout.write_solo_row(htask, 'L2', hname + '.md')
            hfile = order.records_dir(htask, create=True) / (hname + '.dispatch.json')
            hfile.write_text(json.dumps(fanout.solo_record(hd, htask, 'L2', hr), indent=2) + '\n', encoding='utf-8')
            htree = hr / fanout.HOST_WORKTREES / ('agent-' + aid)
            subprocess.run(['git', '-C', str(hr), 'worktree', 'add', '-q', '-b', 'worktree-agent-' + aid, str(htree)], check=True)
            put(htree / '.sdlc' / tid.lower() / 'handoff.md', '---\nid: %s\ntitle: host lane\nsize: L2\n---\n\n## Goal\nx\n' % tid)
            twin = order.records_dir(htree / '.sdlc' / tid.lower(), create=True)
            put(twin / (hname + '.md'), '## Report\ndone\n')
            put(twin / 'builder-L2.md', '<!-- role=builder level=L2 model=opus effort=low -->\n## Status\ndone\n\n## Changes\nx\n\n## Checks\nx\n')
            put(twin / 'builder-L2.attempt.json', json.dumps({'attempt_id': aid, 'status': 'completed', 'role': 'builder', 'level': 'L2'}))
            return htask, hfile, htree

        def host_seen(htask):
            with cwd(hr), contextlib.redirect_stdout(io.StringIO()) as so:
                main(['status', str(htask)])
            nx = script('steps.py', 'next', htask, cwd=str(hr))
            return so.getvalue(), nx.returncode, nx.stdout + nx.stderr
        own = lambda tid: os.path.realpath(wtroot.owner_tree('records', tid, hr))  # noqa: E731
        atask, afile, atree = host_solo('T-0763', 'aaa')
        btask, bfile, btree = host_solo('T-0764', 'bbb')
        s0, n0rc, n0 = host_seen(atask)
        case('T-0763 two prep solos in flight, before advance: A is unbound and status and next on A read main, never B\'s '
             'tree, got status %r next rc=%s %r' % (s0[-120:], n0rc, n0[-160:]),
             own('T-0763') == own(None) and own('T-0764') == own(None)
             and s0.startswith('no attempts in ') and n0rc == 0 and n0.startswith('solo L2')  # T-0776: next routes a solo ticket
             and 'agent-bbb' not in s0 + n0)
        arc, aout, _, _, _ = adv_ticket('prep-host', str(afile), hr, '--agent-id', 'aaa')
        s1, n1rc, n1 = host_seen(atask)
        case('T-0763 advance --agent-id on A\'s prep solo rebinds host/T-0763-solo.lane.json to agent-aaa (branch '
             'worktree-agent-aaa), then status and next on A from main read agent-aaa; B stays unbound, got rc=%s %r, '
             'status %r next rc=%s %r' % (arc, aout[:200], s1[-120:], n1rc, n1[-160:]),
             arc == 0 and '/host/agent-aaa.lane.json (rebound from T-0763-solo.lane.json)' in aout
             and not (hrd / 'T-0763-solo.lane.json').exists()
             and lanes.read_json(hrd / 'agent-aaa.lane.json').get('branch') == 'worktree-agent-aaa'
             and lanes.read_json(hrd / 'agent-aaa.lane.json').get('tickets') == ['T-0763']
             and own('T-0763') == os.path.realpath(atree) and own('T-0764') == own(None) and (hrd / 'T-0764-solo.lane.json').is_file()
             and 'builder-L2 completed' in s1 and n1rc == 0 and '/agent-aaa/.sdlc/runtime/tasks/t-0763/builder-L2.md' in n1)
        # T-0786: record --agent-id on B's prep solo rebinds its host record, and the dispatch record joins the report and
        # results in B's owner twin records dir, so readers there need no cross-tree fallback for it
        bo = io.StringIO()
        with clean_env(SDLC_DISPATCH_PARENT_PID=live_pid), cwd(hr), contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(bo):
            brc = main(['record', '--agent-id', 'bbb', str(bfile)])
        btwin = order.records_dir(btree / '.sdlc' / 't-0764')
        case('T-0786 record --agent-id on B\'s prep solo with a host twin puts T-0764-solo.dispatch.json in the twin\'s records '
             'dir (%s), the main copy kept, got rc=%s %r' % (btwin, brc, bo.getvalue()[-240:]),
             brc == 0 and own('T-0764') == os.path.realpath(btree) and (btwin / bfile.name).is_file()
             and solo_dispatch(btwin / bfile.name) == solo_dispatch(bfile) and bfile.is_file())
        # T-0757: the host cuts its worktree from origin/main, not prep's base: older (the 0.36 rehearsal, the claim unpushed)
        # or ahead of it (T-0756). The verifier's Base sha is the cut point, so its diff to the lane HEAD holds only the lane.
        import lanes
        for tag, ahead in (('cut from an older commit than prep\'s base', False), ('cut from origin ahead of prep\'s base', True)):
            hr = mk(tmp / ('adv-host-' + ('ahead' if ahead else 'older')))
            bare = tmp / ('adv-host-%s.git' % ('ahead' if ahead else 'older'))
            gt(tmp, 'init', '-q', '--bare', '-b', 'main', str(bare))
            gt(hr, 'branch', '-M', 'main')
            gt(hr, 'remote', 'add', 'origin', str(bare))
            gt(hr, 'push', '-q', 'origin', 'main')
            (hr / ('ahead.txt' if ahead else 'claim.txt')).write_text('x\n')
            gt(hr, 'add', 'ahead.txt' if ahead else 'claim.txt')
            gt(hr, 'commit', '-qm', 'origin moves on' if ahead else 'claim')
            if ahead:
                gt(hr, 'push', '-q', 'origin', 'main')
                gt(hr, 'reset', '-q', '--hard', 'HEAD~1')
            hbase = gt(hr, 'rev-parse', 'HEAD')
            hlane = hr / fanout.HOST_WORKTREES / pname
            gt(hr, 'worktree', 'add', '-q', '-b', 'worktree-' + pname, str(hlane), 'origin/main')
            hcut = gt(hlane, 'rev-parse', 'HEAD')
            put(hlane / '.sdlc' / 't' / 'handoff.md')
            (hlane / 'lane.txt').write_text('lane\n')
            gt(hlane, 'add', 'lane.txt')
            gt(hlane, 'commit', '-qm', 'T-0001 lane')
            htask = hr / '.sdlc' / 't'
            hd = {'subagent_type': 'sdlc:solo-L2', 'name': pname, 'model': 'opus', 'effort': 'medium', 'prompt': 'p', 'tier': 'L2', 'prune': False,
                  'ticket': 'T-0001', 'branch': 'worktree-' + pname, 'worktree': fanout.HOST_WORKTREES + '/' + pname, 'handoff': '.sdlc/t/handoff.md',
                  'verifier': 'python3 dispatch.py prepare verifier L2 x', 'result': str(order.records_dir(htask) / (pname + '.md')), 'base_sha': hbase}
            hd['attempt_id'] = fanout.write_solo_row(htask, 'L2', pname + '.md')
            hfile = order.records_dir(htask, create=True) / (pname + '.dispatch.json')
            hfile.write_text(json.dumps(fanout.solo_record(hd, htask, 'L2', hr), indent=2) + '\n', encoding='utf-8')
            Path(hd['result']).write_text('## Report\ndone\n', encoding='utf-8')
            lanes.host_record(pname, branch='worktree-' + pname, into='fanout/x', tickets=['T-0001'], base=hbase, cwd=str(hr))
            hrc, _, hnxt, _, _ = adv_ticket('host-' + tag, str(hfile), hr)
            hgot = (hnxt or {}).get('base_sha') or ''
            hdiff = gt(hlane, 'diff', '--name-only', hgot, 'HEAD') if hgot else ''
            case('T-0757 advance on a host lane %s: the verifier Base sha is the host cut point %s, not prep\'s base %s, and its '
                 'diff to the lane HEAD holds only the lane commit (got %s, diff %r)' % (tag, hcut[:12], hbase[:12], hgot[:12], hdiff),
                 hrc == 0 and hgot == hcut != hbase and hdiff == 'lane.txt' and 'Base sha: ' + hcut in hnxt['prompt'])
        # T-0682: record on a solo dispatch reads the report file its brief names: present, it prints the path; missing with
        # no transcript, exit 2 with the row unrecorded; missing with a transcript, the final message is written there.
        import solo_run
        def solo_rec(tag, *extra, git=False):
            sdir = tmp / ('solo-report-' + tag)
            if git:  # the repo's git dir holds the solo_live marker, and its records dir sits inside the repo
                sdir.mkdir()
                subprocess.run(['git', 'init', '-q', str(sdir)], check=True)
                sdir = sdir / '.sdlc' / 'n'
            sdir.mkdir(parents=True)
            (sdir / 'handoff.md').write_text('x\n', encoding='utf-8')
            with clean_env(), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sdisp = solo_run.dispatch_json(str(sdir), 'L1', 'brief')[1]
            def go():
                o = io.StringIO()
                with clean_env(), contextlib.redirect_stdout(o), contextlib.redirect_stderr(io.StringIO()):
                    rc = main(['record', str(order.records_dir(sdir) / ('%s.dispatch.json' % sdisp['name']))] + list(extra))
                rows = [json.loads(l) for l in (order.records_dir(sdir) / 'runs.jsonl').read_text().splitlines()]
                return rc, o.getvalue(), rows[-1]
            return sdisp, go
        sdisp, run_rec = solo_rec('file', '--tokens', '5000')
        rc0, _, row0 = run_rec()
        Path(sdisp['result']).write_text('## Report\ndone\n', encoding='utf-8')
        rc1, out1, row1 = run_rec()
        case('T-0682 record on a solo dispatch: no report file exits 2 with the row unpriced; with the file it prints its path, '
             'prices the row, and the runs row file names it', rc0 == 2 and row0['cost_usd'] is None and row1['cost_usd']
             and rc1 == 0 and ('solo report: %s\n' % sdisp['result']) in out1 and 'live marker cleared' in out1
             and row1['file'] == Path(sdisp['result']).name)
        sdisp, run_rec = solo_rec('again', '--agent-id', 'ag-s', '--tokens', '5000')
        Path(sdisp['result']).write_text('## Report\ndone\n', encoding='utf-8')
        _, _, low = run_rec()
        sfile = str(order.records_dir(tmp / 'solo-report-again') / ('%s.dispatch.json' % sdisp['name']))
        so = io.StringIO()
        with clean_env(), contextlib.redirect_stdout(so), contextlib.redirect_stderr(io.StringIO()):
            src = main(['record', sfile, '--agent-id', 'ag-s', '--tokens', '9000'])
        srows = [json.loads(l) for l in (order.records_dir(tmp / 'solo-report-again') / 'runs.jsonl').read_text().splitlines()]
        case('T-1296 record run again on a solo dispatch after more tokens prints the new cost and keeps one row',
             src == 0 and len(srows) == 1 and srows[0]['cost_usd'] > low['cost_usd']
             and ('solo recorded, cost_usd %s' % srows[0]['cost_usd']) in so.getvalue())
        stx = tmp / 'solo-report.jsonl'
        stx.write_text(json.dumps({'message': {'role': 'assistant', 'stop_reason': 'end_turn',
                                               'content': [{'type': 'text', 'text': '## Report\nfrom the transcript'}]}}) + '\n', encoding='utf-8')
        sdisp, run_rec = solo_rec('transcript', '--transcript', str(stx))
        rc2, out2, _ = run_rec()
        case('T-0682 record on a solo dispatch with no report file takes the transcript final message and writes it there',
             rc2 == 0 and Path(sdisp['result']).is_file() and Path(sdisp['result']).read_text() == '## Report\nfrom the transcript\n' and 'solo report: ' in out2)
        # T-0719: --no-result on a solo dispatch with no report and no transcript closes it failed (exit 1) and clears its live marker.
        sdisp, run_rec = solo_rec('nores', '--no-result', git=True)
        live_of = lambda: [f.name for f in (solo_run._live_dir(str(tmp / 'solo-report-nores')) or Path('/nonexistent')).glob(sdisp['attempt_id'] + '*')]
        was_live = live_of()
        rc3, out3, row3 = run_rec()
        case('T-0719 record --no-result on a solo dispatch with no report exits 1, says failed, and clears the live marker',
             was_live and rc3 == 1 and 'solo failed; live marker cleared' in out3 and not live_of())
        case('T-0978 record --no-result leaves a durable failed row: status failed, a non-zero exit_code, and the error',
             row3.get('status') == 'failed' and row3.get('exit_code') == 1 and 'no solo report' in row3.get('error', ''))
        case('T-0978 negative control: a recorded solo row keeps exit_code 0 and no status',
             row1.get('exit_code') == 0 and 'status' not in row1)
        # T-0744: the dispatch file `fanout.py prep` writes for a solo lane (issue #72) is one advance and record accept:
        # the unpriced runs row is priced and the L1 solo prints the close line instead of exit 2 "not a dispatch file".
        import fanout
        fdir = tmp.joinpath('prep-solo', '.sdlc', 'n')
        fdir.mkdir(parents=True)
        (fdir / 'handoff.md').write_text('x\n', encoding='utf-8')
        fname = 'T-0001-solo'
        fd = {'subagent_type': 'sdlc:solo-L1', 'name': fname, 'model': 'sonnet', 'effort': 'high', 'prompt': 'p', 'tier': 'L1', 'prune': False,
              'ticket': 'T-0001', 'branch': 'worktree-' + fname, 'worktree': '.claude/worktrees/' + fname, 'handoff': '.sdlc/n/handoff.md',
              'verifier': None, 'result': str(order.records_dir(fdir) / (fname + '.md')), 'base_sha': None}
        fd['attempt_id'] = fanout.write_solo_row(fdir, 'L1', fname + '.md')
        ffile = order.records_dir(fdir, create=True) / (fname + '.dispatch.json')
        ffile.write_text(json.dumps(fanout.solo_record(fd, fdir, 'L1'), indent=2) + '\n', encoding='utf-8')
        Path(fd['result']).write_text('## Report\ndone\n', encoding='utf-8')
        fo, fe = io.StringIO(), io.StringIO()
        with clean_env(), contextlib.redirect_stdout(fo), contextlib.redirect_stderr(fe):
            frc = main(['advance', '--tokens', '5000', str(ffile)])
        frow = [json.loads(l) for l in (order.records_dir(fdir) / 'runs.jsonl').read_text().splitlines()][-1]
        case('T-0744 advance on the solo dispatch file fanout prep writes exits 0, prices the solo runs row, and prints the close line',
             frc == 0 and frow['cost_usd'] and 'solo recorded' in fo.getvalue() and 'next: close' in fo.getvalue() and 'not a dispatch file' not in fe.getvalue())
        for tag, vbody, want in (('pass', BODY['verifier'], 'next: close'), ('fail', fail_body, 'stop: fail')):
            vr = mk(tmp / ('adv-t-' + tag))
            _, vgot, _ = prep(vr, 'verifier', 'L2', '.sdlc/t/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
            Path(vgot['result']).write_text(vbody, encoding='utf-8')
            rc, out, nxt, before, after = adv_ticket(tag, vgot['dispatch_file'], vr)
            case('T-0688 advance on a ticket-level verifier %s prints a line starting %s and writes no new dispatch file' % (tag, want),
                 rc == 0 and any(l.startswith(want) for l in out.splitlines()) and nxt is None and after == before)
        names = [e['name'] for e in queued(rp)]
        shown = prune_lines(str(rp))
        case('prune list: one TaskStop task_id=<name> line per queued agent', len(shown) == 4
             and all(l.startswith('TaskStop task_id=%s ' % n) for l, n in zip(shown, names)))
        listed = io.StringIO()
        with contextlib.redirect_stdout(listed):
            rc_list = main(['prune', '--root', str(rp)])
        case('prune command lists the queue', rc_list == 0 and listed.getvalue().count('TaskStop task_id=') == 4)
        out_done = io.StringIO()
        with contextlib.redirect_stdout(out_done):
            main(['prune', '--root', str(rp), '--done', names[0]])
            main(['prune', '--root', str(rp), '--done', 'nobody'])
            main(['prune', '--root', str(rp), '--add', 'T-0900-solo', '--role', 'solo', '--level', 'L2'])
        after = [e['name'] for e in queued(rp)]
        case('prune --done removes one entry, --add queues a landed solo, an unknown name changes nothing',
             after == names[1:] + ['T-0900-solo'] and 'not queued: nobody' in out_done.getvalue())
        solo_line = [l for l in prune_lines(str(rp)) if 'task_id=T-0900-solo ' in l]
        other_lines = [l for l in prune_lines(str(rp)) if 'task_id=T-0900-solo ' not in l and l.startswith('TaskStop')]
        case('T-0746 prune: a queued solo (a finished background agent) keeps its TaskStop line and says a No task found failure is safe to ignore; a teammate entry does not',
             len(solo_line) == 1 and 'No task found' in solo_line[0] and 'safe to ignore' in solo_line[0]
             and other_lines and not any('No task found' in l for l in other_lines))
        with contextlib.redirect_stdout(io.StringIO()):
            for n in after:
                main(['prune', '--root', str(rp), '--done', n])
        empty = io.StringIO()
        with contextlib.redirect_stdout(empty):
            main(['prune', '--root', str(rp)])
        case('prune on an empty queue says so', empty.getvalue().strip() == 'prune: nothing queued')

    @cases(1)
    def case_short_prune():
        from . import tmp
        repo = tmp / 'old queue'
        init_repo(repo)
        queue = repo / PRUNE_REL
        before, after = '2020-01-01T00:00:00Z', '2020-01-03T00:00:00Z'
        put(queue.with_name('sessions.jsonl'), 'bad row\n' + json.dumps(dict(session_id='ended', ended_at='2020-01-02T00:00:00Z')))
        closed = repo / '.sdlc' / '0900-test'
        put(closed / 'handoff.md', '---\nid: T-0900\nstatus: done\n---\n')
        for name, pid, status in [('finished', dead, 'completed'), ('busy', dead, 'running'),
                                  ('idle', live, 'completed'), ('reused', dead, 'completed')]:
            put(R(closed) / (name + '.attempt.json'), json.dumps(dict(
                agent_name=name, agent_id=name + '-id', status=status, parent_pid=pid, parent_pid_source='claude')))
        put(R(closed) / 'child.attempt.json', json.dumps(dict(agent_name='alias', agent_id='child-id',
            status='completed', parent_pid=dead, parent_pid_source='claude', process_pid=live)))
        old = [dict(name='old-%d' % n, recorded_at=before, session='ended') for n in range(500)]
        survivors = [dict(name='busy', session='ended', recorded_at=before),
                     dict(name='idle', agent_id='idle-id', session='ended', recorded_at=before),
                     dict(name='reused', agent_id='different'), dict(name='unknown'),
                     dict(name='child', agent_id='child-id', session='ended', recorded_at=before),
                     dict(name='resumed', session='ended', recorded_at=after)]
        pending = [dict(name='live-%d' % n, session='other', recorded_at='2020-01-01T00:00:%02dZ' % n)
                   for n in range(21)]
        put(queue, json.dumps(old + survivors + [dict(name='finished', agent_id='finished-id')] + pending[::-1]))

        def listing(*flags):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(['prune', '--root', str(repo), *flags])
            return buf.getvalue().splitlines() if rc == 0 else []

        with patch.dict(os.environ, CLAUDE_CODE_SESSION_ID='ended'):
            case('T-1642 current session survives an earlier end record', len(listing('--all')) == 505)
        with patch.dict(os.environ, CLAUDE_CODE_SESSION_ID=''):
            lines = listing()
            kept = json.loads(queue.read_text())
            case('T-1642 closed ticket and dead Claude parent retire the matching entry',
                 'finished' not in [e['name'] for e in kept])
            case('T-1642 ended session clears 500 older entries and preserves every possible live agent',
                 kept == survivors + pending[::-1])
            case('T-1642 newest 20 and one count with a usable command',
                 len(lines) == 21 and [l.split()[1] for l in lines[:-1]] ==
                 ['task_id=resumed'] + ['task_id=live-%d' % n for n in range(20, 1, -1)]
                 and lines[-1] == "prune: 7 more; show all: dispatch.py prune --all --root " + shlex.quote(str(repo)))
            full = listing('--all')
            case('T-1642 --all shows the complete queue', len(full) == 27 and full[:20] == lines[:20]
                 and {l.split()[1] for l in full} == {'task_id=' + e['name'] for e in kept})
            with patch.dict(os.environ, CLAUDE_CODE_SESSION_ID='other'):
                visible = listing()
                case('T-1642 count only the current session against the limit', len(visible) == 21
                     and '6 from other sessions' in visible[-1] and '1 more; show all:' in visible[-1])
            put(queue, json.dumps(pending[:20]))
            case('T-1642 exactly 20 needs no summary', len(listing()) == 20 and listing() == listing('--all'))

            with patch.dict(os.environ, CLAUDE_CODE_SESSION_ID='ended'):
                finished = dict(name='finished', agent_id='finished-id', session='ended', recorded_at=before)
                idle = dict(name='idle', agent_id='idle-id', session='ended', recorded_at=before)
                put(queue, json.dumps([finished, idle]))
                case('T-1642 resumed session drops only the closed ticket agent whose Claude parent exited',
                     [line.split()[1] for line in listing()] == ['task_id=idle'] and json.loads(queue.read_text()) == [idle])
                missing = dict(name='0900-verifier-L1', agent_id='gone-id', session='ended', recorded_at=before)
                put(queue, json.dumps([missing]))
                listing()
                case('T-1642 a ticket number and earlier session end cannot replace a missing attempt',
                     json.loads(queue.read_text()) == [missing])

            lane = tmp / 'live lane'
            subprocess.run(['git', '-C', str(repo), 'worktree', 'add', '-q', '--detach', str(lane)], check=True)
            attempt = lane / '.sdlc/runtime/tasks/t/worker.attempt.json'
            put(attempt, json.dumps(dict(agent_name='worker', agent_id='id', status='running', parent_pid=live)))
            worker = dict(name='worker', agent_id='id', session='ended', recorded_at=before)
            for checkout in (lane, repo):
                put(queue, json.dumps([worker, old[0]]))
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = main(['prune', '--root', str(checkout)])
                case('T-1642 prune from %s keeps a running linked agent and drops only its ended peer' % checkout.name,
                     rc == 0 and json.loads(queue.read_text()) == [worker])
            put(attempt, '{')
            put(queue, json.dumps([worker]))
            listing()
            case('T-1642 unreadable linked attempt keeps the shared entry', json.loads(queue.read_text()) == [worker])

            attempt.unlink()
            for checkout in (repo, lane):
                put(checkout / '.sdlc/config', 'work_root: docs/work\n')
                legacy = checkout / 'docs/work/0900-demo'
                put(legacy / 'live.attempt.json', json.dumps(dict(agent_name='worker', status='running', parent_pid=live)))
                put(queue, json.dumps([worker, old[0]]))
                listing()
                case('T-1642 a legacy attempt under work_root in %s keeps its agent' % checkout.name,
                     order.records_dir(legacy) == legacy and json.loads(queue.read_text()) == [worker])
                (legacy / 'live.attempt.json').unlink()
            put(lane / '.sdlc/runtime/sessions.jsonl', json.dumps(dict(session_id='lane-only', ended_at=after)))
            put(queue, json.dumps([dict(worker, session='lane-only')]))
            listing()
            case('T-1642 an end recorded only in a linked checkout clears its entry', json.loads(queue.read_text()) == [])
            for extra, folder in [('', 'tickets'), ('layout: topics\n', 'work')]:
                put(lane / '.sdlc/config', 'ticket_root: tickets\n' + extra)
                legacy = lane / '.sdlc' / folder / '0901-demo' / 'step-1'
                put(legacy / 'live.attempt.json', json.dumps(dict(agent_name='worker', status='running', parent_pid=live)))
                put(queue, json.dumps([worker, old[0]]))
                listing()
                case('T-1642 linked legacy step under %s protects the agent' % folder,
                     json.loads(queue.read_text()) == [worker])
                (legacy / 'live.attempt.json').unlink()
            put(lane / '.sdlc/config', 'work_root: ../unknown\n')
            put(queue, json.dumps([worker]))
            listing()
            case('T-1642 unresolved linked ticket root protects the queue', json.loads(queue.read_text()) == [worker])

    @cases(2)
    def case_team_solo():
        from . import tmp
        import board, fanout, solo_run, types
        repo = tmp / 'teams'
        init_repo(repo)
        task = repo / '.sdlc' / 'solo'
        ticket(task, 'L1')
        ctx = dict(top=repo, trel=Path('.sdlc'), run_id='fanout-t', logs=tmp)

        def queue():
            with contextlib.redirect_stdout(io.StringIO()):
                fanout.queue_prune(ctx, types.SimpleNamespace(name='lane'), types.SimpleNamespace(id='T-0900', slug='solo'), 'L1')

        def cli(*argv):
            out = io.StringIO()
            with cwd(repo), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                rc = main(list(argv))
            return rc, out.getvalue()

        with clean_env(CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'):
            d = solo_run.dispatch_json(str(task), 'L1', 'brief')[1]
        df = d['dispatch_file']
        event = dict(tool_name='Agent', agent_type='sdlc:factory', cwd=str(repo), tool_input=d)
        gate = subprocess.run(['bash', str(PLUGIN / 'hooks' / 'block-role-spawn.sh')], input=json.dumps(event), capture_output=True, text=True)
        case('T-1626 a real unnamed solo prompt passes the spawn gate', gate.returncode == 0)
        queue()
        case('T-1626 before an id there is no stop or send target',
             'agent_id=pending' in cli('status', str(task))[1] and 'TaskStop' not in cli('prune')[1]
             and 'SendMessage' not in cli('resume', Path(d['result']).stem)[1])
        case('T-1626 started binds the solo id on the board',
             cli('started', df, '--agent-id', 'host-91')[0] == 0 and 'host-91' in board.task_rows(task)[0][0][3])
        put(Path(d['result']), 'done\n')
        case('T-1626 record refuses a different id without clearing the running marker',
             cli('record', df, '--agent-id', 'other')[0] == 2 and 'host-91' in board.task_rows(task)[0][0][3])
        case('T-1626 record keeps the id and clears the running marker',
             cli('record', df)[0] == 0 and order.records(task)[-1][1]['agent_id'] == 'host-91'
             and 'host-91' not in board.task_rows(task)[0][0][3])
        rc, msg = cli('resume', '--limit', 'host-91')
        case('T-1626 a recorded solo has no running attempt to mark limit-stopped', rc == 2 and 'SendMessage' not in msg)
        case('T-1626 status shows the recorded id', 'recorded agent_id=host-91' in cli('status', str(task))[1])
        rc, msg = cli('resume', 'host-91')
        case('T-1626 resume addresses just the id', rc == 0 and 'SendMessage({to: "host-91"' in msg and 'by name' not in msg)
        queue()
        case('T-1626 prune stops just the id', 'TaskStop task_id=host-91 ' in cli('prune')[1] and cli('prune', '--done', 'host-91')[0] == 0)
        with clean_env(CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'):
            d = solo_run.dispatch_json(str(task), 'L2', 'brief')[1]
        put(Path(d['result']), 'done\n')
        rc, out = cli('advance', d['dispatch_file'], '--agent-id', 'host-92')
        case('T-1626 advance records by id and prepares a named verifier: %s' % out[:150],
             rc == 0 and 'sdlc:verifier-' in out and '"name":' in out and order.records(task)[-1][1]['agent_id'] == 'host-92')

    @cases(2)
    def case_team_host_lane():
        from . import tmp
        import fanout, lanes
        repo = tmp / 'team-lane'
        init_repo(repo)
        task = repo / '.sdlc' / 'task'
        ticket(task, 'L1')
        branch = gt(repo, 'branch', '--show-current')
        stem = 'T-0900-solo'
        lanes.host_record(stem, branch='worktree-' + stem, into=branch, tickets=['T-0900'], cwd=repo)
        with clean_env(CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'):
            d = fanout.subagent_dispatch(dict(top=repo, root=repo / '.sdlc', trel=Path('.sdlc')),
                                         fanout.Ticket('T-0900', 'task', 'sample', 'L1'), 'L1')
        d['attempt_id'] = fanout.write_solo_row(task, 'L1', stem + '.md')
        put(Path(d['dispatch_file']), json.dumps(fanout.solo_record(d, task, 'L1', repo)))
        tree = repo / '.claude' / 'worktrees' / 'agent-host123'
        gt(repo, 'worktree', 'add', '-q', '-b', 'worktree-agent-host123', str(tree))
        put(tree / Path(d['result']).relative_to(repo), 'done\n')
        buf = io.StringIO()
        with cwd(repo), contextlib.redirect_stdout(buf):
            rc = main(['record', d['dispatch_file'], '--agent-id', 'host123'])
            main(['prune', '--add', 'host123', '--role', 'solo'])
            main(['prune'])
            main(['prune', '--done', 'host123'])
        case('T-1626 prune by id finds and closes the rebound host lane: %s' % buf.getvalue()[-210:],
             rc == 0 and 'TaskStop task_id=host123 ' in buf.getvalue() and 'lane open ' in buf.getvalue()
             and 'closed lane ' in buf.getvalue() and not tree.exists())
