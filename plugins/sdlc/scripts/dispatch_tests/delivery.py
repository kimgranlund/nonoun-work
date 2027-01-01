import contextlib
import io
import json
import order
import os
import re
import run_lifecycle
import shutil
import subprocess
import sys
import time
import wtroot
from pathlib import Path
from datetime import datetime, timedelta, timezone
from dispatch import (HERE, PLUGIN, PRUNE_REL, Refuse, attempt_state, deliver, git, main, plugin_min, prune_add,
                      prune_lane, prune_lines, prune_read, prune_solo_name, queue_prune, status, sweep_tmp,
                      validate_result)


def register_selftest(cases, BODY, R, attempt_of, case, dead, init_repo, live, live_pid, mk, prep, put):
    @cases(25)
    def cases_9_queue_to_11():
        from . import tmp
        from dispatch import record
        # T-0601: a landed solo is queued under its dispatch name, entries carry their session, and the listing shows
        # only the current session's.
        import fanout, types
        sq = init_repo(tmp / 'solo-queue') or tmp / 'solo-queue'
        sq_lane = tmp / 'solo-queue-lane'
        subprocess.run(['git', '-C', str(sq), 'worktree', 'add', '-q', '-b', 'lane-sq', str(sq_lane)], check=True)
        put(sq_lane / '.sdlc' / 'sq1' / 'handoff.md')
        put(order.records_dir(sq_lane / '.sdlc' / 'sq1', create=True) / '0901-solo-L2.dispatch.json',
            json.dumps(dict(name='0901-solo-L2', role='solo', level='L2')))
        put(sq_lane / '.sdlc' / 'sq3' / 'T-0903-solo.dispatch.json', json.dumps(dict(name='T-0903-solo', role='solo', level='L1')))
        put(sq_lane / '.sdlc' / 'sq2' / 'handoff.md')
        sq_ctx = dict(top=sq, trel=Path('.sdlc'), lane_wt=str(sq_lane), run_id='fanout-t', logs=tmp)
        with contextlib.redirect_stdout(io.StringIO()):
            for tid, slug in (('T-0901', 'sq1'), ('T-0902', 'sq2'), ('T-0903', 'sq3')):
                fanout.queue_prune(sq_ctx, types.SimpleNamespace(name='lane-sq'), types.SimpleNamespace(id=tid, slug=slug), 'L2')
        case('T-0601 a solo landed through finish or fanout land is queued under its dispatch name (0901-solo-L2), '
             'a fanout prep dispatch keeps T-0903-solo, and no dispatch record falls back to T-0902-solo',
             [e['name'] for e in prune_read(str(sq))] == ['0901-solo-L2', 'T-0902-solo', 'T-0903-solo'])
        # T-0965: the newest solo record is the one with the latest runs.jsonl row, never the newest file time; a record
        # with no row ranks below one that has a row (negative control: the older-mtime row-1 record must still win).
        pn = sq_lane / '.sdlc' / 'pn'
        put(pn / 'handoff.md')
        pnr = order.records_dir(pn, create=True)
        for nm, att in (('pn-a', 'att-a'), ('pn-b', 'att-b'), ('pn-c', 'att-c')):
            put(pnr / (nm + '.dispatch.json'), json.dumps(dict(name=nm, role='solo', level='L1', attempt_id=att)))
        (pnr / 'runs.jsonl').write_text(''.join(json.dumps(dict(role='solo', level='L1', attempt_id=a)) + '\n' for a in ('att-b', 'att-a')))
        for nm, age in (('pn-a', 300), ('pn-b', 200), ('pn-c', 0)):
            os.utime(pnr / (nm + '.dispatch.json'), (time.time() - age, time.time() - age))
        case('T-0965 prune_solo_name ranks solo dispatch records by runs.jsonl row (pn-a, row 1) not file time (pn-c newest, '
             'no row; pn-b newer than pn-a)', prune_solo_name([str(pn)], 'dflt') == 'pn-a' and prune_solo_name([str(tmp / 'none')], 'dflt') == 'dflt')
        put(tmp / 'sq-verifier.md', '## Verdict\npass\n')
        with contextlib.redirect_stdout(io.StringIO()):
            queue_prune(dict(prune=True, name='0901-verifier-L2', role='verifier', level='L2', artifacts_dir=str(tmp),
                             attempt_file=str(tmp / 'none.attempt.json'), result=str(tmp / 'sq-verifier.md'), tree=str(sq_lane)),
                        dict(status='completed', project=str(sq_lane)), 'ag-sq')
        case('T-0601 a verifier recorded from a lane worktree is queued in the main checkout, not the lane tree',
             '0901-verifier-L2' in [e['name'] for e in prune_read(str(sq))] and not (sq_lane / PRUNE_REL).exists())
        saved_sid = os.environ.get('CLAUDE_CODE_SESSION_ID')
        try:
            ss = tmp / 'session-queue'
            put(ss / PRUNE_REL, json.dumps([dict(name='0440-architect-L1', role='architect', level='L1', recorded_at='2026-10-11'),
                                            dict(name='0500-verifier-L2', role='verifier', level='L2', session='sess-old')]))
            os.environ['CLAUDE_CODE_SESSION_ID'] = 'sess-now'
            prune_add(str(ss), '0565-solo-L2', 'solo', 'L2')
            listing = prune_lines(str(ss))
            case('T-0601 prune lists only the current session\'s entries and names --forget-stale for the 2 others',
                 len(listing) == 2 and listing[0].startswith('TaskStop task_id=0565-solo-L2 ') and 'sess-now' not in listing[0]
                 and '2 from other sessions' in listing[1] and 'dispatch.py prune --forget-stale' in listing[1]
                 and prune_read(str(ss))[-1].get('session') == 'sess-now')
            forgot = io.StringIO()
            try:
                with contextlib.redirect_stdout(forgot), contextlib.redirect_stderr(io.StringIO()):
                    rc_f = main(['prune', '--root', str(ss), '--forget-stale'])
            except SystemExit as e:
                rc_f = e.code
            case('T-0601 prune --forget-stale removes the other sessions\' entries and keeps the current one',
                 rc_f == 0 and [e['name'] for e in prune_read(str(ss))] == ['0565-solo-L2']
                 and 'forgot: 0440-architect-L1' in forgot.getvalue() and 'forgot: 0500-verifier-L2' in forgot.getvalue())
            case('T-0601 after --forget-stale the listing has no stale line (negative control)',
                 [l.split()[1] for l in prune_lines(str(ss))] == ['task_id=0565-solo-L2'])
        finally:
            if saved_sid is None:
                os.environ.pop('CLAUDE_CODE_SESSION_ID', None)
            else:
                os.environ['CLAUDE_CODE_SESSION_ID'] = saved_sid
        # T-0453: the listing names an open host lane; --done closes it through lanes.close_lane and says so.
        lr = tmp / 'lane-prune'
        init_repo(lr)
        branch = subprocess.run(['git', '-C', str(lr), 'rev-parse', '--abbrev-ref', 'HEAD'], capture_output=True, text=True).stdout.strip()

        def host_lane(name, work=False):
            tree = lr / '.claude' / 'worktrees' / name
            subprocess.run(['git', '-C', str(lr), 'worktree', 'add', '-q', '-b', 'worktree-' + name, str(tree)], check=True)
            put(lr / '.worktrees' / 'host' / (name + '.lane.json'), json.dumps(dict(lane=name, kind='host', branch='worktree-' + name, into=branch)))
            if work:
                (tree / 'new.txt').write_text('w\n')
                subprocess.run(['git', '-C', str(tree), 'add', '-A'], check=True)
                subprocess.run(['git', '-C', str(tree), '-c', 'user.name=t', '-c', 'user.email=t@example.invalid',
                                '-c', 'commit.gpgsign=false', 'commit', '-q', '-m', 'work'], check=True)
            return os.path.realpath(str(tree))

        def run_prune(*a):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_p = main(['prune', '--root', str(lr)] + list(a))
            return rc_p, buf.getvalue().splitlines()

        unrelated = host_lane('agent-other')
        case('T-1626 an agent- prefix alone never identifies a lane to prune',
             prune_lane(str(lr), 'other') is None and Path(unrelated).exists())
        landed_tree, kept_tree = host_lane('T-0901-solo'), host_lane('T-0902-solo', work=True)
        for n in ('T-0901-solo', 'T-0902-solo', 'T-0903-solo'):
            run_prune('--add', n)
        rc_l, listing = run_prune()
        case('T-0453 prune listing adds "; lane open <path>" to an entry with a host lane and not to one without',
             rc_l == 0 and listing[0].endswith('; lane open ' + landed_tree) and listing[1].endswith('; lane open ' + kept_tree)
             and 'lane open' not in listing[2])
        rc_d, done = run_prune('--done', 'T-0901-solo')
        case('T-0453 prune --done closes a landed host lane: "closed lane <path> (ancestor)", tree and branch gone',
             rc_d == 0 and done == ['pruned: T-0901-solo', 'closed lane %s (ancestor)' % landed_tree] and not Path(landed_tree).exists()
             and subprocess.run(['git', '-C', str(lr), 'rev-parse', '-q', '--verify', 'refs/heads/worktree-T-0901-solo'], capture_output=True).returncode != 0)
        rc_d, kept = run_prune('--done', 'T-0902-solo')
        case('T-0453 prune --done keeps an unlanded host lane and prints "lane still open: <path> (<reason>)" (exit unchanged)',
             rc_d == 0 and len(kept) == 2 and kept[1].startswith('lane still open: %s (not landed in %s: first new.txt' % (kept_tree, branch))
             and Path(kept_tree).is_dir())
        rc_d, none_ = run_prune('--done', 'T-0903-solo')
        case('T-0453 prune --done for an agent with no host lane prints nothing more (negative control)',
             rc_d == 0 and none_ == ['pruned: T-0903-solo'])

        # 10b. T-0414: the restart sweep, reused parent pids, and a safe prune --add.
        sw = tmp / 'sw'
        init_repo(sw)
        long_ago = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()

        def attempt(rel, stem, pid, status='running', started=None, agent=None):
            path = sw / '.sdlc' / rel / (stem + '.attempt.json')
            put(path, json.dumps(dict(name=stem, agent_name=agent or stem, role='builder', level='L1', backend='claude', status=status,
                                      started_at=started or run_lifecycle.now(), parent_pid=pid, handoff=str(sw / '.sdlc' / rel / 'handoff.md'))))
            return path
        orphan_a, orphan_b = attempt('t1', 'builder-L1', dead), attempt('t2/step-1', 'builder-L1', dead)
        skipped = attempt('.worktrees/x', 'builder-L1', dead)
        liv = attempt('t3', 'verifier-L1', live)
        out_sw = io.StringIO()
        with contextlib.redirect_stdout(out_sw):
            rc_sw = main(['recover', '--root', str(sw)])
        lines_sw = out_sw.getvalue().splitlines()
        state_of = lambda path: json.loads(path.read_text(encoding='utf-8')).get('status')
        case('recover --root marks every orphan under the root interrupted and prints its prepare command',
             rc_sw == 0 and state_of(orphan_a) == state_of(orphan_b) == 'interrupted' and state_of(skipped) == 'running'
             and all(('recovered: %s' % o) in lines_sw and lines_sw[lines_sw.index('recovered: %s' % o) + 1]
                     == '  resume: python3 %s prepare builder L1 %s' % (HERE / 'dispatch.py', o.parent / 'handoff.md') for o in (orphan_a, orphan_b)))
        case('negative control: recover --root leaves a live-parent attempt running',
             state_of(liv) == 'running' and 'running: %s (pid %d)' % (liv, live) in lines_sw and 'recovered: %s' % liv not in lines_sw)
        again_sw = io.StringIO()
        with contextlib.redirect_stdout(again_sw):
            main(['recover', '--root', str(sw)])
        case('recover --root a second time recovers nothing more', again_sw.getvalue().splitlines() == ['running: %s (pid %d)' % (liv, live)])
        # T-0438: recover --open leaves a closed ticket's attempt files alone; the plain sweep still rewrites them (control)
        put(sw / '.sdlc' / 'c1' / 'handoff.md', '---\nid: T-9001\nstatus: done\n---\n')
        put(sw / '.sdlc' / 'o1' / 'handoff.md', '---\nid: T-9002\nstatus: ready\n---\n')
        closed_o, open_o = attempt('c1', 'builder-L1', dead), attempt('o1', 'builder-L1', dead)
        scoped_sw = io.StringIO()
        with contextlib.redirect_stdout(scoped_sw):
            rc_open = main(['recover', '--root', str(sw), '--open'])
        case('recover --root --open recovers an open ticket\'s orphan and leaves a closed ticket\'s attempt running',
             rc_open == 0 and state_of(open_o) == 'interrupted' and state_of(closed_o) == 'running' and 'recovered: %s' % closed_o not in scoped_sw.getvalue().splitlines())
        main(['recover', '--root', str(sw)])
        case('negative control: recover --root without --open rewrites the closed ticket\'s attempt', state_of(closed_o) == 'interrupted')
        case('orphaned: a parent pid that started after the attempt is read as dead (reused)',
             attempt_state(dict(status='running', backend='claude', parent_pid=live, started_at=long_ago)) == 'orphaned'
             and attempt_state(dict(status='running', backend='claude', parent_pid=live, started_at=run_lifecycle.now())) == 'running'
             and attempt_state(dict(status='running', backend='claude', parent_pid=live, started_at='not a time')) == 'running')
        busy = attempt('t4', 'solo-T-0414', live, agent='busy-agent')
        done = attempt('t5', 'solo-T-0415', live, status='completed', agent='done-agent')
        gone = attempt('t6', 'solo-T-0416', dead, agent='gone-agent')
        pr_err, pr_out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(pr_err), contextlib.redirect_stdout(pr_out):
            rc_busy = main(['prune', '--root', str(sw), '--add', 'busy-agent'])
            rc_done = main(['prune', '--root', str(sw), '--add', 'done-agent'])
            rc_gone = main(['prune', '--root', str(sw), '--add', 'gone-agent'])
        queued_sw = [e['name'] for e in prune_read(str(sw))]
        case('prune --add refuses an agent whose attempt is still running, exit 2',
             rc_busy == 2 and 'dispatch.py: busy-agent has a running attempt %s; record it before queueing it for pruning' % busy in pr_err.getvalue()
             and 'busy-agent' not in queued_sw)
        case('negative control: prune --add queues an agent whose attempt is completed',
             rc_done == 0 and queued_sw == ['done-agent', 'gone-agent'] and rc_gone == 0 and 'queued: done-agent' in pr_out.getvalue())

        # 11. T-0383: a recorded verdict reaches the requesting receiver with no manual factory step, and a miss is observable.
        vr = mk(tmp / 'V')
        msgs = lambda recv, state='new': sorted((vr / '.sdlc' / 'messages' / state / recv).glob('*.md')) if (vr / '.sdlc' / 'messages' / state / recv).is_dir() else []
        mcmd = lambda *a: subprocess.run([sys.executable, str(HERE / 'messages.py')] + list(a), cwd=str(vr), capture_output=True, text=True)
        case('selftest setup: the receiver registers', mcmd('register', '--name', 'codex', '--harness', 'codex', '--reader', 'sess-1').returncode == 0)

        def notified(rel, *flags, body=BODY['verifier'], role='verifier', level='L1', record_it=True, no_result=False):
            """prepare with --notify, let the role write body, record in process: (rc, dispatch, stderr)."""
            put(vr / '.sdlc' / rel / 'handoff.md')
            try:
                rc, got, err = prep(vr, role, level, '.sdlc/%s/handoff.md' % rel, '--notify', 'codex', *flags, SDLC_DISPATCH_PARENT_PID=live_pid)
            except SystemExit:
                return 2, None, 'prepare does not take --notify'
            if rc != 0:
                return rc, got, err
            if body is not None:
                Path(got['result']).write_text(body, encoding='utf-8')
            if not record_it:
                return 0, got, err
            e, o = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
                out = record(got['dispatch_file'], validate=validate_result, no_result=no_result)
            return out, got, e.getvalue()

        rc, got, err = notified('n1')
        n1 = msgs('codex')
        body_n1 = n1[0].read_text() if n1 else ''
        case('record then verdict message: one message reaches the receiver at record, with the attempt id, pass, and the result path',
             rc == 0 and len(n1) == 1 and got['attempt_id'] in body_n1 and 'verdict: pass' in body_n1 and got['result'] in body_n1)
        case('the verdict message asks for no reply and carries no result text', 'follow_up_requested: false' in body_n1 and 'Criteria' not in body_n1)
        dl = json.loads((Path(got['artifacts_dir']) / 'verifier-L1.delivery.json').read_text()) if n1 else {}
        case('the delivery record is sent and names the message', dl.get('state') == 'sent' and dl.get('message') == n1[0].stem)
        t0 = time.mktime(time.strptime(attempt_of(got)['finished_at'][:19], '%Y-%m-%dT%H:%M:%S'))
        sent_at = re.search(r'^send_time: (\S+)', body_n1, re.M)
        gap = abs(time.mktime(time.strptime(sent_at.group(1)[:19], '%Y-%m-%dT%H:%M:%S')) - t0) if sent_at else 9999
        case('T-0297 fixture: the verdict is in the mailbox at the record moment, not minutes later (gap under 5 s, was about 7 minutes)', gap < 5)
        case('a poller that is not listening is named on stderr with the Monitor route', 'no listening poller' in err and 'Monitor' in err and 'new/codex' in err)
        case('the delivery record keeps the poller state', dl.get('poller') in ('none', 'stalled', 'expired', 'stopped', 'failed'))
        # Control: a dispatch without --notify sends nothing.
        put(vr / '.sdlc' / 'n0' / 'handoff.md')
        rc0, got0, _ = prep(vr, 'verifier', 'L1', '.sdlc/n0/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(got0['result']).write_text(BODY['verifier'], encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(got0['dispatch_file'])
        case('control: a dispatch with no --notify sends no message and writes no delivery record', len(msgs('codex')) == 1 and 'notify' not in got0
             and not (R(vr / '.sdlc' / 'n0') / 'verifier-L1.delivery.json').exists())

        # Duplicate delivery: a rerun after sent sends nothing; a crash between send and mark finds the earlier send by attempt id.
        e = io.StringIO()
        with contextlib.redirect_stderr(e):
            again = deliver(got['dispatch_file'])
        case('duplicate delivery: deliver after sent resends nothing', again == 0 and len(msgs('codex')) == 1 and 'nothing resent' in e.getvalue())
        dfile = Path(got['artifacts_dir']) / 'verifier-L1.delivery.json'
        dfile.write_text(json.dumps({'attempt_id': got['attempt_id'], 'receiver': 'codex', 'state': 'sending'}))
        with contextlib.redirect_stderr(io.StringIO()):
            again = deliver(got['dispatch_file'])
        case('duplicate delivery: a crash between send and mark (state sending) marks sent without a second message',
             again == 0 and len(msgs('codex')) == 1 and json.loads(dfile.read_text()).get('state') == 'sent')

        # A listening poller raises no warning.
        act = mcmd('activate', '--receiver', 'codex', '--worker', 'inbox-v-codex', '--kind', 'parent', '--stop', 'test', '--interval', '60', '--window', '600')
        rc, got2, err = notified('n2')
        case('selftest setup: the receiver gets a lease', act.returncode == 0)
        case('a listening poller: the message is delivered and no idle-poller warning is printed', rc == 0 and len(msgs('codex')) == 2 and 'no listening poller' not in err)

        # An attempt left running after the report was written is observable and delivers nothing until recorded.
        rc, got3, err = notified('n3', record_it=False)
        listed = status(got3['artifacts_dir'])
        case('attempt left running after a report: status names it report-unrecorded', any('report-unrecorded' in l for l in listed))
        e = io.StringIO()
        with contextlib.redirect_stderr(e):
            held = deliver(got3['dispatch_file'])
        case('deliver on that attempt exits 5, names the record command, and sends nothing',
             held == 5 and 'UNRECORDED' in e.getvalue() and 'dispatch.py record' in e.getvalue() and len(msgs('codex')) == 2)
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(got3['dispatch_file'])
        case('recording it later delivers the verdict once', len(msgs('codex')) == 3)

        # A send that fails leaves a pending delivery, visible in status and in stderr; fixing the cause and rerunning delivers once.
        put(vr / '.sdlc' / 'n4' / 'handoff.md')
        rc, got4, _ = prep(vr, 'verifier', 'L1', '.sdlc/n4/handoff.md', '--notify', 'ghost', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(got4['result']).write_text(BODY['verifier'], encoding='utf-8')
        e = io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(io.StringIO()):
            record(got4['dispatch_file'])
        case('an unregistered receiver: PENDING on stderr, the record itself still completes', 'verdict-delivery: PENDING' in e.getvalue() and attempt_of(got4)['status'] == 'completed')
        case('a pending delivery shows in status', any('verdict-delivery-pending to ghost' in l for l in status(got4['artifacts_dir'])))
        mcmd('register', '--name', 'ghost', '--harness', 'claude', '--reader', 'sess-2')
        with contextlib.redirect_stderr(io.StringIO()):
            fixed = deliver(got4['dispatch_file'])
            deliver(got4['dispatch_file'])
        case('after registering, deliver sends the pending verdict exactly once', fixed == 0 and len(msgs('ghost')) == 1 and not any('verdict-delivery' in l for l in status(got4['artifacts_dir'])))

        # A failed or invalid report still tells the receiver, with the word failed or invalid.
        rc, got5, _ = notified('n5', body=None, no_result=True)
        rc6, got6, _ = notified('n6', body='not a report\n')
        words = [re.search(r'^verdict: (\S+)', m.read_text(), re.M).group(1) for m in msgs('codex')[3:]]
        case('a failed sub-agent and an invalid report each deliver failed and invalid', rc == 1 and rc6 == 3 and sorted(words) == ['failed', 'invalid'])
        Path(got6['result']).write_text(BODY['verifier'], encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            try:
                record(got6['dispatch_file'])
            except Refuse:
                pass
            deliver(got6['dispatch_file'])
        words = [re.search(r'^verdict: (\S+)', m.read_text(), re.M).group(1) for m in msgs('codex')[3:]]
        case('T-1252: a corrected report delivers its verdict once, after the invalid notice', sorted(words) == ['failed', 'invalid', 'pass'])
        rcx, _, errx = prep(vr, 'verifier', 'L1', '.sdlc/n1/handoff.md', '--notify', 'Bad Name', SDLC_DISPATCH_PARENT_PID=live_pid)
        case('prepare refuses a malformed receiver name', rcx == 2 and '--notify' in errx)

        # T-0593: a plugin_min: line above the running manifest refuses with exit 2 naming both versions and the update
        # command; an equal version passes; no line means no check; the comparison is numeric per part.
        pm = tmp / 'pmin'
        nohooks = dict(CLAUDE_PLUGIN_ROOT='', SDLC_PLUGIN_CACHE=str(tmp / 'no-cache'))  # T-0596: no installed plugin in these cases
        init_repo(pm)
        put(pm / '.sdlc' / 't' / 'handoff.md')
        have = json.loads((PLUGIN / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))['version']
        parts = have.split('.')
        need = '.'.join(parts[:-1] + [str(int(parts[-1]) + 1)])
        (pm / '.sdlc' / 'config').write_text('plugin_min: %s  # the repo needs this\n' % need, encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **nohooks)
        case('plugin_min above the manifest version: exit 2 naming %s, %s and claude plugin update' % (need, have),
             rc == 2 and need in err and have in err and 'claude plugin update' in err)
        (pm / '.sdlc' / 'config').write_text('plugin_min: %s\n' % have, encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **nohooks)
        case('plugin_min equal to the manifest version passes', rc == 0 and 'plugin_min' not in err)
        (pm / '.sdlc' / 'config').write_text('plugin_min: 0.x\n', encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **nohooks)
        case('a malformed plugin_min refuses with exit 2 naming it', rc == 2 and '0.x' in err)
        (pm / '.sdlc' / 'config').unlink()
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **nohooks)
        case('no plugin_min line: no check', rc == 0 and 'plugin_min' not in err)
        # T-0596: the hook plugin (CLAUDE_PLUGIN_ROOT, what the session's hooks run) below plugin_min refuses even when
        # this plugin's own manifest meets it, and the line names the hook plugin; the newest plugin cache folder stands
        # in when CLAUDE_PLUGIN_ROOT is unset.
        old = '.'.join(parts[:-1] + [str(int(parts[-1]) - 1)]) if int(parts[-1]) else '0.0.1'
        hooks = tmp / 'hooks-plugin'
        (hooks / '.claude-plugin').mkdir(parents=True)
        (hooks / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'name': 'sdlc', 'version': old}), encoding='utf-8')
        (pm / '.sdlc' / 'config').write_text('plugin_min: %s\n' % have, encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **dict(nohooks, CLAUDE_PLUGIN_ROOT=str(hooks)))
        case('plugin_min: CLAUDE_PLUGIN_ROOT at %s below plugin_min %s refuses naming the hook plugin' % (old, have),
             rc == 2 and 'hook plugin (CLAUDE_PLUGIN_ROOT)' in err and old in err and have in err and 'claude plugin update' in err)
        cache = tmp / 'cache'
        for v in (old, '0.0.1'):
            (cache / v / '.claude-plugin').mkdir(parents=True, exist_ok=True)
            (cache / v / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'version': v}), encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **dict(nohooks, SDLC_PLUGIN_CACHE=str(cache)))
        case('plugin_min: with no CLAUDE_PLUGIN_ROOT the newest plugin cache folder below plugin_min refuses naming it',
             rc == 2 and 'hook plugin (plugin cache)' in err and old in err)
        (hooks / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'version': have}), encoding='utf-8')
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **dict(nohooks, CLAUDE_PLUGIN_ROOT=str(hooks)))
        case('plugin_min: a hook plugin that meets plugin_min passes', rc == 0 and 'plugin_min' not in err)
        # T-0679: a newer, non-orphaned version folder in the plugin cache prints one stderr line naming both versions and the
        # scripts path to re-resolve; an equal or older folder and an orphaned newer one print nothing.
        sk = tmp / 'stale-cache'
        nxt = '.'.join(parts[:-1] + [str(int(parts[-1]) + 1)])

        def stale_case(label, versions, want, orphaned=()):
            shutil.rmtree(sk, ignore_errors=True)
            for v in versions:
                (sk / v / '.claude-plugin').mkdir(parents=True, exist_ok=True)  # old is 0.0.1 at an x.y.0 release
                (sk / v / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'version': v}), encoding='utf-8')
            for v in orphaned:
                (sk / v / '.orphaned_at').write_text('2026-10-21T00:50:00Z\n', encoding='utf-8')
            rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **dict(nohooks, SDLC_PLUGIN_CACHE=str(sk)))
            line = 'sdlc %s in use; %s installed: re-resolve the scripts path (%s/scripts)' % (have, nxt, sk / nxt)
            case(label, rc == 0 and (err.count(line) == 1 if want else 'in use;' not in err))
        (pm / '.sdlc' / 'config').unlink()
        stale_case('stale: a newer version folder in the cache prints the one re-resolve line', (have, nxt), True)
        stale_case('stale: an equal version folder prints nothing', (have,), False)
        stale_case('stale: an older version folder prints nothing', (old, '0.0.1'), False)
        stale_case('stale: a newer version folder holding .orphaned_at prints nothing', (have, nxt), False, orphaned=(nxt,))
        rc, _, err = prep(pm, 'scout', 'L1', '.sdlc/t/handoff.md', '--dry-run', **dict(nohooks, SDLC_PLUGIN_CACHE=str(tmp / 'no-cache')))
        case('stale: no cache prints nothing', rc == 0 and 'in use;' not in err)
        # T-0808: a script run from an older install folder in the cache, beside a newer one, refuses with exit 2 naming the
        # newer version; SDLC_ALLOW_STALE_PLUGIN=1 runs it with the warning. A source checkout only warns (the cases above).
        sc = tmp / 'stale-install'
        shutil.copytree(PLUGIN, sc / have, ignore=shutil.ignore_patterns('bench', '__pycache__'))
        (sc / nxt / '.claude-plugin').mkdir(parents=True)
        (sc / nxt / '.claude-plugin' / 'plugin.json').write_text(json.dumps({'version': nxt}), encoding='utf-8')
        stale_env = dict({k: v for k, v in os.environ.items() if not k.startswith('SDLC_')}, CLAUDE_PLUGIN_ROOT='', SDLC_PLUGIN_CACHE=str(sc))
        line = 'sdlc %s in use; %s installed: re-resolve the scripts path (%s/scripts)' % (have, nxt, sc / nxt)
        old_prep = [sys.executable, str(sc / have / 'scripts' / 'dispatch.py'), 'prepare', '--dry-run', 'scout', 'L1', '.sdlc/t/handoff.md']
        p = subprocess.run(old_prep, cwd=str(pm), env=stale_env, capture_output=True, text=True)
        case('stale: dispatch.py in an older cache folder refuses with exit 2 naming the newer version and the override',
             p.returncode == 2 and line in p.stderr and 'SDLC_ALLOW_STALE_PLUGIN=1' in p.stderr and not p.stdout.strip())
        p = subprocess.run([sys.executable, str(sc / have / 'scripts' / 'fanout.py'), 'queue', '--lanes-dir', str(sc)],
                           cwd=str(pm), env=stale_env, capture_output=True, text=True)
        case('stale: fanout.py in an older cache folder refuses with exit 2', p.returncode == 2 and line in p.stderr)
        p = subprocess.run(old_prep, cwd=str(pm), env=dict(stale_env, SDLC_ALLOW_STALE_PLUGIN='1'), capture_output=True, text=True)
        case('stale: SDLC_ALLOW_STALE_PLUGIN=1 runs the older cache folder with the warning only',
             p.returncode == 0 and p.stderr.count(line) == 1 and 'refusing' not in p.stderr)
        put(sc / 'r.dispatch.json', json.dumps({'mode': 'generate'}))
        put(sc / 's' / 'subagents' / 'agent-a1.jsonl', json.dumps({'type': 'user', 'message': {'content': 'Report file: %s (x)' % (sc / 'r.md')}}) + '\n')
        p = subprocess.run([sys.executable, str(sc / have / 'scripts' / 'dispatch.py'), 'ui-mode'], cwd=str(pm), env=stale_env, capture_output=True, text=True,
                           input=json.dumps({'transcript_path': str(sc / 's.jsonl'), 'agent_id': 'a1'}))
        case('T-1301 ui-mode still answers from an older cache folder: %r' % (p.stdout + p.stderr)[-200:], (p.returncode, p.stdout) == (0, 'generate\x1f%s\x1f\n' % (sc / 'r.md')))
        # T-0946: the default cache is nonoun-work/sdlc, falling back to the pre-rename nonoun/sdlc when only that exists.
        croot = tmp / 'cache-root'
        (croot / 'nonoun' / 'sdlc').mkdir(parents=True)
        case('plugin_min: default cache falls back to nonoun/sdlc when nonoun-work/sdlc is missing',
             plugin_min.default_cache(croot) == croot / 'nonoun' / 'sdlc')
        (croot / 'nonoun-work' / 'sdlc').mkdir(parents=True)
        case('plugin_min: default cache is nonoun-work/sdlc when it exists',
             plugin_min.default_cache(croot) == croot / 'nonoun-work' / 'sdlc'
             and plugin_min.default_cache(tmp / 'no-root') == tmp / 'no-root' / 'nonoun-work' / 'sdlc')
        case('plugin_min compares numerically per part', plugin_min.below('0.9.0', '0.10.0') and not plugin_min.below('0.10.0', '0.9.0')
             and plugin_min.below('0.23.1', '0.24') and not plugin_min.below('1.0', '1.0.0'))

        # T-0684: settle-held records an owner's settle of a `deferred: <owner>` hold; every refusal leaves the file unchanged
        sr = tmp / 'settle'
        init_repo(sr)
        put(sr / 'docs' / 'review.md', '<!-- role=ui-designer level=L1 model=opus effort=high -->\n## Mode\nreview\n## Verdict\npass\n')
        put(sr / 'docs' / 'review-bad.md', '## Verdict\nchanges-required\n')
        held = ('<!-- role=verifier level=L2 model=opus effort=medium -->\n## Verdict\nfail\n\n## Criteria\n'
                '- #1 `true`: pass. Evidence: ok\n- #2 the ui-designer review passes: deferred factory. Evidence: owner stage\n\n'
                '## For the next attempt\ndeferred: factory\n- #2 deferred\n')
        vr = sr / '.sdlc' / 't' / 'verifier-L2.md'

        def settle(text, *flags):
            put(vr, text)
            err, out = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
                rc = main(['settle-held', str(vr)] + list(flags))
            return rc, vr.read_text(encoding='utf-8'), err.getvalue()
        rc, after, err = settle(held, '--by', 'factory', '--evidence', 'docs/review.md')
        sha7 = git('rev-parse', '--short=7', 'HEAD', cwd=sr).stdout.strip()
        case('settle-held: a deferred: factory result with a pass review record exits 0 and appends the section, got rc=%s %r'
             % (rc, after[len(held):]), rc == 0 and after == held + '\n## Settled by owner\n- ticket#2 factory: docs/review.md at %s\n' % sha7)
        case('settle-held: the settled result still validates as a verifier result', validate_result('verifier', str(vr)) is None)
        for label, text, flags in (
                ('--by naming another owner', held, ('--by', 'integration', '--evidence', 'docs/review.md')),
                ('a missing evidence file', held, ('--by', 'factory', '--evidence', 'docs/none.md')),
                ('an absolute evidence path', held, ('--by', 'factory', '--evidence', str(sr / 'docs' / 'review.md'))),
                ('a review record whose Verdict is changes-required', held, ('--by', 'factory', '--evidence', 'docs/review-bad.md')),
                ('a non-held fail', held.replace('deferred factory', 'fail').replace('deferred: factory', 'rebuild'),
                 ('--by', 'factory', '--evidence', 'docs/review.md')),
                ('an unmet-dependency hold', held.replace('deferred factory', 'unmet-dependency T-0307')
                 .replace('deferred: factory', 'unmet-dependency: T-0307'), ('--by', 'factory', '--evidence', 'docs/review.md'))):
            rc, after, err = settle(text, *flags)
            case('settle-held: %s exits 2 and leaves the file unchanged, got rc=%s err=%r' % (label, rc, err),
                 rc == 2 and after == text and 'nothing written' in err)


    @cases(1)
    def case_sweep_unmarked_summary():
        from . import tmp
        # T-0966: record's sweep prints each own-repo unmarked folder up to UNMARKED_LISTED, then one count line; none prints no count
        def swept(names):
            err, real = io.StringIO(), (wtroot.sweep, wtroot.mine)
            wtroot.sweep, wtroot.mine = (lambda tree, apply=False: [('unmarked', '/x/' + n) for n in names]), (lambda p, cwd='.': True)
            try:
                with contextlib.redirect_stderr(err):
                    sweep_tmp(str(tmp), None)
            finally:
                wtroot.sweep, wtroot.mine = real
            return err.getvalue().splitlines()
        one, many, none = swept(['a']), swept(['a', 'b', 'c', 'd', 'e']), swept([])
        case('T-0966 one unmarked folder: its line, then a count of 1, got %r' % one,
             len(one) == 2 and one[0].endswith('unmarked: /x/a') and '1 folder left in place' in one[1])
        case('T-0966 five unmarked folders: three lines then one count of 5, got %r' % many,
             len(many) == 4 and sum('unmarked: /x/' in x for x in many) == 3 and '5 folders left in place' in many[3])
        case('T-0966 no unmarked folder: no count line, got %r' % none, none == [])
