import contextlib
import hashlib
import io
import json
import order
import os
import results
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime, timezone
from .fixtures import clean_env, cwd
from dispatch import HERE, PLUGIN, Refuse, git, main, plugin_min, resume, status, validate_result


def register_selftest(cases, BODY, R, attempt_of, case, go, init_repo, lines_of, live_pid, mk, next_out, prep, put,
                      step, via_runsh):
    @cases(2)
    def maintainer_questions():
        from . import tmp
        trial = tmp / 'ask-early'
        init_repo(trial)
        for name, note, marker in [('list', '- Untested: Safari', ':12 (Notes)'), ('none', 'None', 'has no list'),
                                  ('label', 'Untested:\n- Safari\n- Chrome', ':13 (Notes)'),
                                  ('other', '- Refactored helper for readability.', 'has no list')]:
            put(trial / '.sdlc' / name / 'handoff.md', '## Goal\nx\n\n## Acceptance criteria\n- [ ] Browser gaps [owner: maintainer]\n')
            rc, got, err, out = go(trial, 'builder', 'L1', f'.sdlc/{name}/handoff.md', body=BODY['builder'] + '\n## Notes\n' + note + '\n')
            case('T-1552 ask at record: ' + name, rc == 0 and 'Ask now:' in out and 'Browser gaps' in out and marker in out)

        import solo_run
        rc, stdout, stderr = via_runsh(trial, 'builder', 'L1', '.sdlc/list/handoff.md')
        case('T-1552 run.sh gives only the path on stdout and the question on stderr',
             rc == 0 and len(stdout.splitlines()) == 1 and Path(stdout).is_file()
             and 'Ask now:' in stderr and 'Browser gaps' in stderr)
        solo = trial / '.sdlc' / 'solo'
        put(solo / 'handoff.md', '## Goal\nx\n\n## Acceptance criteria\n- [ ] Risks [owner: maintainer]\n')
        _, sd = solo_run.dispatch_json(solo, 'L1', 'Build')
        put(Path(sd['result']), '## Untested\n- Safari\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = main(['record', str(Path(sd['result']).with_suffix('.dispatch.json'))])
        case('T-1552 solo asks at record', rc == 0 and 'Ask now:' in out.getvalue() and ':2 (Untested)' in out.getvalue())

    @cases(167)
    def case_9_record():
        from . import tmp
        from dispatch import record, script
        # 9. record: the post-launch half. Parity with a real run.sh run (stub claude), then every refusal.







        # records dir (T-0540): prepare plus record write the result, attempt, dispatch record and runs.jsonl under
        # .sdlc/runtime/tasks/<name>/, so git sees only handoff.md in the task folder; a legacy task dir (runs.jsonl beside
        # its handoff) keeps recording in place and gets no runtime dir.
        scout_body = '## Map\nNone\n\n## Entry points\nNone\n\n## Not found\nNone\n\n## Carry forward\nNone\n'
        rdr = tmp / 'records-dir'
        init_repo(rdr)
        put(rdr / '.sdlc' / 'task' / 'handoff.md', '## Goal\nMap seed.\n\n## Context\nseed\n\n## Question\nWhere is seed?\n')
        rrc, rgot, _, _ = go(rdr, 'scout', 'L1', '.sdlc/task/handoff.md', body=scout_body)
        rtd = rdr / '.sdlc' / 'runtime' / 'tasks' / 'task'
        seen = git('status', '--porcelain', '-uall', '--', '.sdlc/task', cwd=rdr).stdout.splitlines()
        case('records dir: prepare plus record leaves only handoff.md in the task dir',
             rrc == 0 and seen == ['?? .sdlc/task/handoff.md'] and rgot['artifacts_dir'] == str(rtd)
             and all((rtd / n).is_file() for n in ('scout-L1.md', 'scout-L1.attempt.json', 'scout-L1.dispatch.json', 'runs.jsonl'))
             and git('check-ignore', '-q', '.sdlc/runtime/tasks/task/runs.jsonl', cwd=rdr).returncode == 0)
        put(rdr / '.sdlc' / 'old' / 'handoff.md', '## Goal\nMap seed.\n\n## Context\nseed\n\n## Question\nWhere is seed?\n')
        put(rdr / '.sdlc' / 'old' / 'runs.jsonl', '{}\n')
        lrc, lgot, _, _ = go(rdr, 'scout', 'L1', '.sdlc/old/handoff.md', body=scout_body)
        old = rdr / '.sdlc' / 'old'
        case('records dir: a legacy task dir with runs.jsonl keeps recording in place',
             lrc == 0 and lgot['artifacts_dir'] == str(old) and (old / 'scout-L1.md').is_file() and (old / 'scout-L1.attempt.json').is_file()
             and len((old / 'runs.jsonl').read_text().splitlines()) == 2 and not (rdr / '.sdlc' / 'runtime' / 'tasks' / 'old').exists())

        ra, rb = mk(tmp / 'A'), mk(tmp / 'B')
        for role, level, rel, env in (('builder', 'L2', step, {}), ('verifier', 'L1', step, {}), ('planner', 'L1', '.sdlc/p', {}),
                                      ('plan-reviewer', 'L1', '.sdlc/p', {'SDLC_SPECGATE': 'off'})):
            src, a_result, _ = via_runsh(ra, role, level, rel + '/handoff.md', **env)
            rc, got, err, out = go(rb, role, level, rel + '/handoff.md', body=BODY[role], agent_id='agent-' + role, **env)
            a_line, b_line = lines_of(ra / rel)[-1], lines_of(rb / rel)[-1]
            case('record parity %s: valid result exits 0 like run.sh and prints the result path' % role,
                 src == 0 and rc == 0 and out.strip().splitlines()[0] == got['result'])
            # T-0988: base_sha is on run.sh rows only (builder, verifier); dispatch.py keeps it in the dispatch record
            case('record parity %s: runs.jsonl key set is the run.sh set plus agent_id, cost_reason, result_sha256, unpriced, and duration_source' % role,
                 set(b_line) == (set(a_line) - {'base_sha'}) | {'agent_id', 'cost_reason', 'result_sha256', 'unpriced', 'duration_source'}
                 and set(a_line) - {'base_sha'} <= set(b_line))
            case('record parity %s: transport subagent, agent_id, null cost with its reason' % role,
                 (b_line['transport'], a_line['transport'], b_line['agent_id'], b_line['cost_usd'], b_line['cost_reason'])
                 == ('subagent', 'claude', 'agent-' + role, None, 'subagent usage not priced'))
            case('record parity %s: the shared fields equal the run.sh line shape' % role,
                 (b_line['role'], b_line['level'], b_line['model'], b_line['effort'], b_line['file'], b_line['backend'], b_line['stale_input'],
                  b_line['stray_worktrees'], b_line['stray_branches'], b_line['shared_with_builder'])
                 == (a_line['role'], a_line['level'], a_line['model'], a_line['effort'], a_line['file'], a_line['backend'], a_line['stale_input'],
                     a_line['stray_worktrees'], a_line['stray_branches'], a_line['shared_with_builder'])
                 and b_line['attempt_id'] == got['attempt_id'])
            case('record parity %s: the result header equals the run.sh header' % role,
                 Path(a_result).read_text().splitlines()[0] == Path(got['result']).read_text().splitlines()[0])
            case('record parity %s: specgate and lane_override are carried only when set' % role,
                 ('specgate' in b_line) == ('specgate' in a_line) == (role == 'plan-reviewer') and 'lane_override' not in b_line)
            att = attempt_of(got)
            rsha = hashlib.sha256(Path(got['result']).read_bytes()).hexdigest()
            case('record %s stores result_sha256 in the attempt and the runs row, equal to the result file sha256' % role,
                 att.get('result_sha256') == rsha and b_line.get('result_sha256') == rsha)
            Path(got['result']).write_text(Path(got['result']).read_text() + 'edited\n')
            case('record %s: editing the result afterwards no longer matches result_sha256' % role,
                 hashlib.sha256(Path(got['result']).read_bytes()).hexdigest() != att['result_sha256'])
            case('record %s closes the attempt completed with exit_code 0 and the agent id' % role,
                 (att['status'], att['exit_code'], att['agent_id']) == ('completed', 0, 'agent-' + role) and 'finished_at' in att)
            if role in ('builder', 'verifier'):
                na, nb = next_out(ra, rel), next_out(rb, rel)
                want = 'verify L1' if role == 'builder' else 'done'
                case('steps.py next reads a recorded %s result exactly as a run.sh one (%s)' % (role, want),
                     na == nb and na[0] == 0 and na[1].splitlines()[0] == want)
                case('order.py reads a recorded %s result as a run.sh one' % role,
                     os.path.basename(order.newest(str(ra / rel), role)) == os.path.basename(order.newest(str(rb / rel), role)))

        # Invalid results: exit 3, the run.sh line shape, the file and record kept; the control accepts it with an accept-all validator.
        accept_all = lambda role, path: None  # noqa: E731
        for i, (label, role, bad, want) in enumerate((
                ('missing key section', 'builder', '## Changes\nx\n\n## Checks\ny\n', 'lacks ## Status'),
                ('disallowed first value', 'verifier', '## Verdict\nmaybe\n\n## Criteria\n- x\n', 'is not one of pass|fail'),
                ('section order', 'builder', '## Status\ndone\n\n## Checks\ny\n\n## Changes\nx\n', '## Checks comes before ## Changes'))):
            put(rb / '.sdlc' / ('bad%d' % i) / 'handoff.md')
            put(rb / '.sdlc' / ('ctl%d' % i) / 'handoff.md')
            rc, got, err, out = go(rb, role, 'L1', '.sdlc/bad%d/handoff.md' % i, body=bad)
            att, shown = attempt_of(got), err.strip().splitlines()[-1] if err.strip() else ''
            case('invalid result (%s) exits 3' % label, rc == 3 and out == '')
            case('invalid result (%s) prints dispatch.py: %s result <reason>; see <file>' % (label, role),
                 shown == 'dispatch.py: %s result %s; see %s' % (role, shown[len('dispatch.py: %s result ' % role):-len('; see ' + got['result'])], got['result'])
                 and want in shown)
            case('invalid result (%s) keeps the file, the runs.jsonl line, and a failed attempt with exit_code 3' % label,
                 Path(got['result']).read_text().startswith('<!-- role=') and lines_of(rb / '.sdlc' / ('bad%d' % i))[-1]['file'] == Path(got['result']).name
                 and (att['status'], att['exit_code']) == ('failed', 3))
            rc, cgot, err, out = go(rb, role, 'L1', '.sdlc/ctl%d/handoff.md' % i, body=bad, validate=accept_all)
            case('negative control (%s): an accept-all validator lets the same bad result pass' % label,
                 rc == 0 and attempt_of(cgot)['status'] == 'completed'
                 and all(l.startswith(('dispatch.py: unpriced: ', 'dispatch.py: cleaned: ')) for l in err.splitlines()))  # T-0402: only the unpriced note; T-0426: and the cleanup count

        # T-1252: a refused report the role then corrects: recording it again closes the same attempt completed, one row per attempt.
        for name in ('cx1', 'cx2'):
            put(rb / '.sdlc' / name / 'handoff.md')
        contradicted = '## Verdict\npass\n\n## Criteria\n- #1 a: fail. Evidence: x\n'

        def again(got_, body=None, **kw):
            if body is not None:
                Path(got_['result']).write_text(body, encoding='utf-8')
            e_ = io.StringIO()
            with contextlib.redirect_stderr(e_), contextlib.redirect_stdout(io.StringIO()):
                try:
                    return record(got_['dispatch_file'], **kw), e_.getvalue()
                except Refuse as r_:
                    return r_.rc, '\n'.join(r_.lines)
        rc, cx, _, _ = go(rb, 'verifier', 'L1', '.sdlc/cx1/handoff.md', body=contradicted, agent_id='ag-cx')
        first_reason = attempt_of(cx).get('first_refusal')
        sha_bad = attempt_of(cx)['result_sha256']
        priced = R(rb / '.sdlc' / 'cx1') / 'runs.jsonl'
        other = {'role': 'solo', 'attempt_id': 'other', 'cost_usd': 9}
        priced.write_text(json.dumps(other) + '\n' + json.dumps(dict(json.loads(priced.read_text()), usage={'subagent_tokens': 7}, cost_usd=0.5,
                                                                    cost_estimated=True, unpriced=False)) + '\n')
        rc2, err2 = again(cx)
        case('T-1252: recording an unchanged refused report again exits 2 and the attempt stays failed',
             rc == 3 and rc2 == 2 and 'unchanged' in err2 and (attempt_of(cx)['status'], attempt_of(cx)['exit_code']) == ('failed', 3))
        rc3, _ = again(cx, contradicted.replace('Evidence: x', 'Evidence: y'))
        case('T-1252: a correction that is still invalid exits 3 and the attempt still says failed',
             rc3 == 3 and (attempt_of(cx)['status'], attempt_of(cx)['exit_code']) == ('failed', 3))
        rc4, _ = again(cx, BODY['verifier'])
        att, rows_cx = attempt_of(cx), lines_of(rb / '.sdlc' / 'cx1')
        case('T-1252: a corrected report recorded after a refusal closes the attempt completed with exit_code 0 and keeps the refused sha',
             rc4 == 0 and (att['status'], att['exit_code']) == ('completed', 0) and att.get('refused_sha256', [None])[0] == sha_bad
             and len(att['refused_sha256']) == 2 and att['result_sha256'] == hashlib.sha256(Path(cx['result']).read_bytes()).hexdigest())
        case('T-1415: status shows completion and the first refusal is readable after two corrections',
             bool(first_reason) and att.get('first_refusal') == first_reason
             and any(' completed verifier-L1 ' in row for row in status(Path(cx['result']).parent)))
        case('T-1415: the prompt names the recorder checkout validator',
             'python3 %s validate' % shlex.quote(str(HERE / 'results.py')) in cx['prompt'])
        for k, layout in enumerate(('## Notes\nlayout\n## Verdict\nfail', '## Verdict\n**fail**', '## Verdict\nfail.',
                                    '## Verdict\nfail: criterion 2', '## Verdict: fail', 'Verdict: fail', '### Verdict\nfail',
                                    '## Verdict - fail', '## Verdict (fail)', 'Verdict fail', '## Final verdict\nfail',
                                    'Verdict: unclear\n\n## Verdict\n\nFAILED', '## Verdict\npass, no fail',
                                    *(f'## Verdict\n{word}' for word in ('FAILED', 'failed', '- fail', '> fail', '"fail"',
                                                                         '[fail]', '❌ fail', 'verdict: fail', 'The verdict is fail')))):
            rel = f'.sdlc/cx-fail-{k}/handoff.md'
            put(rb / rel)
            bad, failed, _, _ = go(rb, 'verifier', 'L1', rel, body=layout + '\n')
            changed, why = again(failed, BODY['verifier'])
            case(f'T-1415: a refused fail cannot become a pass for {layout!r}',
                 bad == 3 and changed == 2 and 'new attempt' in why and attempt_of(failed)['status'] == 'failed')
        for k, value in enumerate(('**pass**', 'unclear', 'pass.')):
            rel = f'.sdlc/cx-other-{k}/handoff.md'
            put(rb / rel)
            bad, other_report, _, _ = go(rb, 'verifier', 'L1', rel, body=f'## Verdict\n{value}\n\n## Criteria\n- #1 a: fail. Evidence: x\n')
            changed, _ = again(other_report, BODY['verifier'])
            case(f'T-1415: a correction keeps the refused text {value!r}',
                 bad == 3 and changed == 0 and attempt_of(other_report).get('first_verdict_text') == value)
        case('T-1252: runs.jsonl keeps one row for the corrected attempt, with the accepted sha and the cost already priced, and leaves other rows alone',
             len(rows_cx) == 2 and rows_cx[0] == other and rows_cx[1]['result_sha256'] == att['result_sha256'] and rows_cx[1]['cost_usd'] == 0.5
             and rows_cx[1]['agent_id'] == 'ag-cx')
        case('T-1252: a completed correction is not recorded again', again(cx, BODY['verifier'] + '\nmore\n')[0] == 2)
        rc, cx2, _, _ = go(rb, 'verifier', 'L1', '.sdlc/cx2/handoff.md', body=contradicted)
        f_ = Path(cx2['attempt_file'])
        f_.write_text(json.dumps(dict(json.loads(f_.read_text()), plugin_version='0.0.1')))
        rc2, _ = again(cx2, contradicted + '\nedited\n')
        case('T-1252: a still invalid correction is never recorded as legacy format', rc2 == 3 and attempt_of(cx2)['status'] == 'failed')

        # T-1296: a resumed agent recorded again is priced again, upward and for the same agent only.
        for name in ('rp1', 'rp2'):
            put(rb / '.sdlc' / name / 'handoff.md')
        use = lambda n: {'subagent_tokens': n}
        rc, rp, _, _ = go(rb, 'verifier', 'L1', '.sdlc/rp1/handoff.md', body=BODY['verifier'], agent_id='ag-v', usage=use(1000), duration_ms=500)
        rf_ = R(rb / '.sdlc' / 'rp1') / 'runs.jsonl'
        first = lines_of(rb / '.sdlc' / 'rp1')[0]
        rc1, _ = again(rp, agent_id='ag-v', usage=use(3000), duration_ms=900)
        now_ = lines_of(rb / '.sdlc' / 'rp1')
        case('T-1296: recording a completed verifier again for the same agent after more tokens reprices its one row',
             rc1 == 0 and len(now_) == 1 and now_[0]['cost_usd'] > first['cost_usd'] and now_[0]['usage'] == use(3000)
             and now_[0]['duration_ms'] == 900 and now_[0]['result_sha256'] == first['result_sha256'])
        before = rf_.read_bytes()
        refused = [again(rp, agent_id=a, usage=u, duration_ms=ms)[0] for a, u, ms in
                   (('ag-v', use(3000), 9999), ('ag-v', use(100), 9999), ('ag-v', None, 9999), ('ag-w', use(9000), 9999), (None, use(9000), 9999))]
        case('T-1296: a completed verifier recorded again unchanged, lower, with no figure or for another agent exits 2 and changes nothing',
             rc1 == 0 and refused == [2] * 5 and rf_.read_bytes() == before)
        rc, rp2, _, _ = go(rb, 'verifier', 'L1', '.sdlc/rp2/handoff.md', body=contradicted, agent_id='ag-v', usage=use(3000), duration_ms=900)
        high = lines_of(rb / '.sdlc' / 'rp2')[0]
        rc2, _ = again(rp2, BODY['verifier'], agent_id='ag-w', usage=use(9000), duration_ms=9999)
        row_ = lines_of(rb / '.sdlc' / 'rp2')[0]
        case('T-1296: a corrected report recorded for another agent closes the attempt and keeps the row cost, duration and agent',
             rc2 == 0 and (row_['cost_usd'], row_['usage'], row_['duration_ms'], row_['agent_id']) == (high['cost_usd'], use(3000), 900, 'ag-v'))
        put(rb / '.sdlc' / 'rp3' / 'handoff.md')
        rc, rp3, _, _ = go(rb, 'verifier', 'L1', '.sdlc/rp3/handoff.md', body=contradicted, agent_id='ag-v', usage=use(3000), duration_ms=900)
        rc3, _ = again(rp3, BODY['verifier'], agent_id='ag-v', usage=use(100), duration_ms=5)
        row_ = lines_of(rb / '.sdlc' / 'rp3')[0]
        case('T-1296: a corrected report with a lower figure keeps the higher cost and duration',
             rc3 == 0 and (row_['usage'], row_['duration_ms']) == (use(3000), 900))
        put(rb / '.sdlc' / 'rp5' / 'handoff.md')
        rc, rp5, _, _ = go(rb, 'verifier', 'L1', '.sdlc/rp5/handoff.md', body=contradicted, agent_id='ag-v', usage=use(1000), duration_ms=900)
        rc4, _ = again(rp5, BODY['verifier'], agent_id='ag-v', usage=use(3000), duration_ms=5)
        row_ = lines_of(rb / '.sdlc' / 'rp5')[0]
        case('T-1296: a corrected report with a higher cost and a shorter duration keeps the longer duration',
             rc4 == 0 and (row_['usage'], row_['duration_ms']) == (use(3000), 900))

        def cli(*argv):
            o_ = io.StringIO()
            with clean_env(), cwd(rb), contextlib.redirect_stdout(o_), contextlib.redirect_stderr(io.StringIO()):
                return main(list(argv)), o_.getvalue()
        rp_first = lines_of(rb / '.sdlc' / 'rp1')[0]
        rc4, out4 = cli('advance', '--agent-id', 'ag-v', '--tokens', '6000', rp['dispatch_file'])
        case('T-1296: advance on a completed verifier with more tokens reprices and moves nothing on',
             rc4 == 0 and 'repriced ' in out4 and 'next:' not in out4 and 'stop:' not in out4
             and lines_of(rb / '.sdlc' / 'rp1')[0]['cost_usd'] > rp_first['cost_usd'])
        put(rb / '.sdlc' / 'rp4' / 'handoff.md')
        rc, rp4, _, _ = go(rb, 'builder', 'L1', '.sdlc/rp4/handoff.md', body=BODY['builder'], agent_id='ag-b', usage=use(1000), duration_ms=500)
        first = lines_of(rb / '.sdlc' / 'rp4')[0]
        rc5, _ = cli('record', '--update', '--agent-id', 'ag-b', '--tokens', '3000', '--duration-ms', '900', rp4['dispatch_file'])
        now_ = lines_of(rb / '.sdlc' / 'rp4')
        case('T-1296: record --update on a resumed builder reprices its one row',
             rc5 == 0 and len(now_) == 1 and now_[0]['cost_usd'] > first['cost_usd'] and now_[0]['duration_ms'] == 900)

        # T-0678: an attempt prepared under an older plugin whose result fails a newer schema is recorded completed as legacy.
        running_version = plugin_min.running(PLUGIN, 'claude')[0]
        old_review = '## Mode\nreview\n\n## Decisions\nd\n\n## Findings\nNone\n\nVerdict: pass (0 blocking, 3 advisory)\n'
        for name in ('lg1', 'lg2', 'lg3'):
            put(rb / '.sdlc' / name / 'handoff.md')
        rc, got, err, out = go(rb, 'ui-designer', 'L1', '.sdlc/lg1/handoff.md', body=old_review, attempt_mutate={'plugin_version': '0.0.1'})
        att = attempt_of(got)
        case('legacy format: a result failing validation from an attempt prepared under 0.0.1 exits 0 with legacy-format on stderr',
             rc == 0 and 'legacy-format: ui-designer result review mode lacks ## Verdict' in err and 'prepared under 0.0.1, recorded as completed' in err
             and att['status'] == 'completed' and 'lacks ## Verdict' in att.get('legacy_format', '')
             and 'lacks ## Verdict' in lines_of(rb / '.sdlc' / 'lg1')[-1].get('legacy_format', ''))
        rc, lg2, err, out = go(rb, 'ui-designer', 'L1', '.sdlc/lg2/handoff.md', body=old_review)
        att = attempt_of(lg2)
        case('legacy format: the same result prepared under the running version exits 3 and the attempt reads failed',
             rc == 3 and (att['status'], att['exit_code']) == ('failed', 3) and 'legacy_format' not in att and 'legacy-format' not in err)
        rc, got, err, out = go(rb, 'ui-designer', 'L1', '.sdlc/lg3/handoff.md', body='Verdict: pass\n', attempt_mutate={'plugin_version': '0.0.1'})
        case('legacy format: a result with no ## heading from an older version is never legacy',
             rc != 0 and attempt_of(got)['status'] == 'failed' and 'legacy-format' not in err)
        # T-0686: a completed ui-designer review prints a repo-relative Review record line; a plan-mode run prints none.
        review = '## Mode\nreview\n\n## Verdict\npass-with-notes\n\n## Decisions\nd\n\n## Findings\nNone\n'
        put(rb / '.sdlc' / 'rr1' / 'handoff.md', '## Goal\nx\n\nmode: review\n')
        put(rb / '.sdlc' / 'rr2' / 'handoff.md', '## Goal\nx\n\nmode: plan\n')
        head = git('rev-parse', '--short', 'HEAD', cwd=str(rb)).stdout.strip()
        rc, got, err, out = go(rb, 'ui-designer', 'L1', '.sdlc/rr1/handoff.md', body=review)
        rel = os.path.relpath(os.path.realpath(got['result']), os.path.realpath(str(rb)))
        case('record of a ui-designer review prints - Review record: <repo-relative result> (<verdict> at <short HEAD>)',
             rc == 0 and out.splitlines()[1:2] == ['- Review record: %s (pass-with-notes at %s)' % (rel, head)] and not rel.startswith(('/', '..')))
        rc, got, err, out = go(rb, 'ui-designer', 'L1', '.sdlc/rr2/handoff.md', body=review.replace('review\n\n## Verdict\npass-with-notes\n', 'plan\n'))
        case('negative control: a mode: plan ui-designer record prints no Review record line', rc == 0 and out.strip() and 'Review record' not in out)
        case('prepare writes plugin_version equal to the manifest version in the dispatch and the attempt',
             running_version is not None and json.loads(Path(lg2['dispatch_file']).read_text())['plugin_version'] == running_version
             and attempt_of(lg2)['plugin_version'] == running_version)

        # A failed sub-agent: error text and no result; a limit text also leaves the resume marker.
        for name in ('f1', 'f2', 'f3'):
            put(rb / '.sdlc' / name / 'handoff.md')
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/f1/handoff.md', said='API Error: connection reset by peer')
        f1 = rb / '.sdlc' / 'f1'
        att = attempt_of(got)
        case('a failed sub-agent exits 1 and records status failed with its text', rc == 1 and att['status'] == 'failed' and att['exit_code'] == 1
             and 'connection reset' in att['error'] and 'returned no result' in err)
        case('a failed sub-agent writes no result, no runs.jsonl line, and no limit marker, and keeps the error as a log',
             not Path(got['result']).exists() and lines_of(f1) == [] and not (R(f1) / 'builder-L1.limit').exists()
             and 'connection reset' in (R(f1) / 'builder-L1.log').read_text())
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/f2/handoff.md', no_result=True)
        case('no result file and no stdin text is a failed sub-agent too', rc == 1 and 'no result file' in attempt_of(got)['error'])
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/f3/handoff.md', said='API Error: 429 rate limit exceeded: session limit reached')
        f3 = rb / '.sdlc' / 'f3'
        marker = json.loads((R(f3) / 'builder-L1.limit').read_text()) if (R(f3) / 'builder-L1.limit').is_file() else {}
        case('a 429 or session-limit text exits 1 and writes <role>-<level>.limit with the resume command',
             rc == 1 and sorted(marker) == ['evidence', 'handoff', 'level', 'resume', 'role', 'ts'] and '429' in marker['evidence']
             and marker['resume'] == 'python3 %s prepare builder L1 %s' % (HERE / 'dispatch.py', got['handoff'])
             and 'session limit: resume with: ' + marker['resume'] in err)
        put(rb / '.sdlc' / 'v1' / 'handoff.md')
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/v1/handoff.md', no_result=True)
        case('a verifier prompt names the report path it must write before it ends',
             'Report file: %s' % got['result'] in got['prompt'] and 'before you end' in got['prompt']
             and 'dispatch.py record adds it' in got['prompt'] and '--role verifier --headerless' in got['prompt'])
        case('T-0712 every brief says record removes the tmp prefix and scratch dir, once, and no longer says rm is allowed there',
             got['prompt'].count('dispatch.py record removes this prefix and the scratch dir after the run, so do not remove them yourself') == 1
             and 'rm is allowed there' not in got['prompt'])
        # T-0646: every role writes its result to the Report file and ends with a one-line pointer; record reads the file.
        for name, role, rel in (('pb', 'builder', '.sdlc/pb/handoff.md'), ('pp', 'planner', '.sdlc/pp/handoff.md'), ('ps', 'scout', '.sdlc/ps/handoff.md')):
            put(rb / '.sdlc' / name / 'handoff.md')
            prc, pgot, _ = prep(rb, role, 'L1', rel, '--dry-run')
            case('T-0646 a prepared %s brief carries Report file: <its result path> and the one-line pointer instruction' % role,
                 prc == 0 and '\nReport file: %s (before you end' % pgot['result'] in pgot['prompt']
                 and '--role %s --headerless' % role in pgot['prompt']
                 and '\nEnd with one line: `%s <status> %s`' % (role, pgot['result']) in pgot['prompt'] and 'saved verbatim' not in pgot['prompt'])
        put(rb / '.sdlc' / 'pr' / 'handoff.md')
        rc, pgot, err, out = go(rb, 'builder', 'L1', '.sdlc/pr/handoff.md', body=BODY['builder'], said='builder done %s' % (R(rb / '.sdlc' / 'pr') / 'builder-L1.md'))
        case('T-0646 record with the result file written and a one-line stdin pointer exits 0 and validates the file',
             rc == 0 and out.strip().splitlines()[0] == pgot['result'] and validate_result('builder', pgot['result']) is None
             and Path(pgot['result']).read_text().splitlines()[1:4] == ['## Status', 'done', ''])
        put(rb / '.sdlc' / 'pn' / 'handoff.md')
        rc, pgot, err, out = go(rb, 'scout', 'L1', '.sdlc/pn/handoff.md', said='scout done %s' % (R(rb / '.sdlc' / 'pn') / 'scout-L1.md'))
        case('T-0646 record with no file and a one-line stdin pointer exits non-zero naming the result path',
             rc == 1 and 'no result file at %s' % pgot['result'] in attempt_of(pgot)['error'] and 'pointer' in attempt_of(pgot)['error']
             and lines_of(rb / '.sdlc' / 'pn') == [])
        case('a verifier with no report on disk is rejected: exit 1, a message naming the path, no runs.jsonl line',
             rc == 1 and 'no result file at %s' % got['result'] in attempt_of(got)['error'] and 'must write its report there' in attempt_of(got)['error']
             and lines_of(rb / '.sdlc' / 'v1') == [])
        # T-0412: no result yet is not a failure; the attempt stays running until the role writes its report or --no-result closes it.
        for name in ('r1', 'r2', 'r3'):
            put(rb / '.sdlc' / name / 'handoff.md')
        r1 = rb / '.sdlc' / 'r1'
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/r1/handoff.md')
        case('record with no result file and empty stdin exits 2 and leaves the attempt running',
             rc == 2 and 'no result yet at %s; the attempt stays running' % got['result'] in err and '--no-result' in err
             and attempt_of(got)['status'] == 'running' and not (R(r1) / 'verifier-L1.log').exists() and lines_of(r1) == []
             and not (R(r1) / 'verifier-L1.limit').exists() and not (R(r1) / 'verifier-L1.delivery.json').exists())
        case('a no-result record keeps the running marker (T-0505)',
             rc == 2 and attempt_of(got)['status'] == 'running' and (R(r1) / 'verifier-L1.running').is_file())
        # T-0505: a record that closes the attempt (completed, or failed on error text) clears the marker prepare wrote.
        cleared = []
        for name, body, said, want in (('m1', BODY['builder'], None, ('completed', 0)), ('m2', None, 'API Error: connection reset by peer', ('failed', 1))):
            put(rb / '.sdlc' / name / 'handoff.md')
            _, gm, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % name, SDLC_DISPATCH_PARENT_PID=live_pid)
            mark = R(rb / '.sdlc' / name) / 'builder-L1.running'
            had = mark.is_file()
            if body is not None:
                Path(gm['result']).write_text(body, encoding='utf-8')
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                rcm = record(gm['dispatch_file'], stdin=(lambda text=said: text) if said is not None else None)
            cleared.append(had and (attempt_of(gm)['status'], rcm) == want and not mark.exists())
        case('record removes the running marker on completed and on failed (T-0505)', cleared == [True, True])
        Path(got['result']).write_text(BODY['verifier'], encoding='utf-8')
        e, o = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
            rc = record(got['dispatch_file'])
        case('record after the late result file appears completes the attempt',
             rc == 0 and attempt_of(got)['status'] == 'completed' and len(lines_of(r1)) == 1)
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/r2/handoff.md', no_result=True)
        r2 = rb / '.sdlc' / 'r2'
        case('record --no-result closes an attempt with no result file as failed, exit 1',
             rc == 1 and (attempt_of(got)['status'], attempt_of(got)['exit_code']) == ('failed', 1)
             and 'no result file at %s' % got['result'] in attempt_of(got)['error'] and lines_of(r2) == [])
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/r3/handoff.md', said='API Error: connection reset by peer')
        case('negative control: error text on stdin with no result file still closes the attempt failed',
             rc == 1 and attempt_of(got)['status'] == 'failed' and 'connection reset' in attempt_of(got)['error'])
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/v1/handoff.md', body=BODY['verifier'])
        case('a verifier with its report on disk is accepted', rc == 0 and attempt_of(got)['status'] == 'completed')
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/f3/handoff.md', body=BODY['builder'])
        case('a later success in the same dir removes the limit marker', rc == 0 and not (R(f3) / 'builder-L1.limit').exists())

        # T-0537: a sub-agent stopped by a spend limit with no record: resume --limit marks it limit-stopped and names the resume call.
        def cli(*argv):
            e, o = io.StringIO(), io.StringIO()
            with cwd(rb), contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
                rc = main(list(argv))
            return rc, o.getvalue(), e.getvalue()
        for name in ('lm1', 'lm2'):
            put(rb / '.sdlc' / name / 'handoff.md')
        lm1 = rb / '.sdlc' / 'lm1'
        _, gl, _ = prep(rb, 'builder', 'L1', '.sdlc/lm1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        rc, out, err = cli('resume', '--limit', gl['name'], '--root', str(rb))
        lmark = json.loads((R(lm1) / 'builder-L1.limit').read_text()) if (R(lm1) / 'builder-L1.limit').is_file() else {}
        case('resume --limit marks a running attempt limit-stopped, clears its running marker, and writes the .limit marker with SendMessage by name',
             rc == 0 and attempt_of(gl)['status'] == 'limit-stopped' and not (R(lm1) / 'builder-L1.running').exists()
             and lmark.get('resume', '').startswith('SendMessage({to: "%s"' % gl['name']) and 'prepare builder L1' in lmark.get('prepare', '')
             and 'SendMessage({to: "%s"' % gl['name'] in out)
        case('status shows limit-stopped and resume prints the ladder for it',
             status(R(lm1))[0].split()[1] == 'limit-stopped' and 'SendMessage' in resume(gl['name'], str(rb))[0])
        Path(gl['result']).write_text(BODY['builder'], encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            rc = record(gl['dispatch_file'])
        case('a limit-stopped attempt resumed by SendMessage records as usual and the success removes the marker',
             rc == 0 and attempt_of(gl)['status'] == 'completed' and not (R(lm1) / 'builder-L1.limit').exists())
        rc, out, err = cli('resume', '--limit', gl['name'], '--root', str(rb))
        case('negative control: resume --limit refuses a completed attempt', rc == 2 and 'completed, not running' in err)
        _, gl2, _ = prep(rb, 'builder', 'L1', '.sdlc/lm2/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(gl2['result']).write_text(BODY['builder'], encoding='utf-8')
        rc, out, err = cli('resume', '--limit', gl2['name'], '--root', str(rb))
        case('negative control: resume --limit refuses a running attempt that has a result, writes no marker, and keeps it running',
             rc == 2 and 'has a result' in err and attempt_of(gl2)['status'] == 'running' and not (R(rb / '.sdlc' / 'lm2') / 'builder-L1.limit').exists())
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(gl2['dispatch_file'])
        # T-0537: prepare notes a model or effort that differs from the last recorded attempt of the same role and level.
        rc, gr, err = prep(rb, 'builder', 'L1', '.sdlc/lm2/handoff.md', '--dry-run')
        case('negative control: prepare is silent when the row matches the previous attempt', rc == 0 and 'row changed' not in err)
        with (R(rb / '.sdlc' / 'lm2') / 'runs.jsonl').open('a') as f:
            f.write(json.dumps(dict(role='builder', level='L1', model='fable', effort='max')) + '\n')
        rc, gr, err = prep(rb, 'builder', 'L1', '.sdlc/lm2/handoff.md', '--dry-run')
        case('prepare prints one row-changed line when the model or effort differs from the previous attempt',
             rc == 0 and err.count('row changed: builder L1 was fable/max on the previous attempt, now %s/%s' % (gr['model'], gr['effort'])) == 1)

        # The CLI: stdin carries the error text; flags carry the notice's numbers.
        env_cli = {k: v for k, v in os.environ.items() if not k.startswith('SDLC_')}
        put(rb / '.sdlc' / 'c1' / 'handoff.md')
        put(rb / '.sdlc' / 'c2' / 'handoff.md')
        rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/c1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', got['dispatch_file']], input='Error: session limit reached',
                           capture_output=True, text=True, env=env_cli)
        case('CLI record reads error text from stdin: exit 1 and the limit marker', p.returncode == 1 and (R(rb / '.sdlc' / 'c1') / 'builder-L1.limit').is_file())
        rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/c2/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(got['result']).write_text(BODY['builder'])
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--agent-id', 'ag-9', '--tokens', '1234', '--tool-uses', '7',
                            '--duration-ms', '900', got['dispatch_file']], capture_output=True, text=True, env=env_cli, stdin=subprocess.DEVNULL)
        line = lines_of(rb / '.sdlc' / 'c2')[-1] if lines_of(rb / '.sdlc' / 'c2') else {}
        case('CLI record with a result file: exit 0, the path on stdout, the notice numbers in the line',
             p.returncode == 0 and p.stdout.strip() == got['result'] and line.get('agent_id') == 'ag-9' and line.get('duration_ms') == 900
             and line.get('usage') == {'subagent_tokens': 1234, 'tool_uses': 7})
        # T-0991: no --duration-ms derives wall time (attempt started_at to the transcript's last line, else the transcript span), marked derived; an explicit one wins.
        for nm in ('d1', 'd2', 'd3'):
            put(rb / '.sdlc' / nm / 'handoff.md')
        rc, gd, _ = prep(rb, 'builder', 'L1', '.sdlc/d1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        att = attempt_of(gd)
        att['started_at'] = datetime.fromtimestamp(time.time() - 30, timezone.utc).isoformat()
        Path(gd['attempt_file']).write_text(json.dumps(att))
        Path(gd['result']).write_text(BODY['builder'])
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(gd['dispatch_file'])
        drow = lines_of(rb / '.sdlc' / 'd1')[-1]
        case('record with no duration_ms derives a positive duration_ms from the attempt started_at and marks it derived',
             isinstance(drow.get('duration_ms'), int) and 29000 <= drow['duration_ms'] < 600000 and drow.get('duration_source') == 'derived')
        rc, gd, _ = prep(rb, 'builder', 'L1', '.sdlc/d2/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        att = attempt_of(gd)
        att['started_at'] = datetime.fromtimestamp(time.time() - 30, timezone.utc).isoformat()
        Path(gd['attempt_file']).write_text(json.dumps(att))
        Path(gd['result']).write_text(BODY['builder'])
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(gd['dispatch_file'], duration_ms=900)
        drow = lines_of(rb / '.sdlc' / 'd2')[-1]
        case('negative control: record with an explicit duration_ms keeps it and writes no duration_source',
             drow.get('duration_ms') == 900 and 'duration_source' not in drow)
        rc, gd, _ = prep(rb, 'builder', 'L1', '.sdlc/d3/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        att = attempt_of(gd)
        att['started_at'] = 'not a time'
        Path(gd['attempt_file']).write_text(json.dumps(att))
        Path(gd['result']).write_text(BODY['builder'])
        dtr = rb / 'dtr.jsonl'
        dtr.write_text('\n'.join(json.dumps({'timestamp': ts, 'message': {'id': 'm%d' % i, 'role': 'user'}})
                                 for i, ts in enumerate(('2026-12-10T10:00:00Z', '2026-12-10T10:00:42Z'))) + '\n')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(gd['dispatch_file'], transcript=str(dtr))
        drow = lines_of(rb / '.sdlc' / 'd3')[-1]
        case('record with no usable started_at derives duration_ms from the transcript first and last timestamps',
             drow.get('duration_ms') == 42000 and drow.get('duration_source') == 'derived')
        # T-1176: a verifier resumed from a fail to a pass keeps the fail: the sub-agent transcript's earlier `verifier fail <path>` turn.
        vfail = BODY['verifier'].replace('pass', 'fail', 1).replace('None\n', 'plan defect: the results were not posted yet.\n', 1)

        def vtx(path, result, turns):
            """A sub-agent transcript: per turn a Write of the result (or none) and the turn-ending `verifier <status> <path>` line."""
            rows = []
            for i, (written, status) in enumerate(turns):
                if written is not None:
                    rows.append({'timestamp': '2026-12-10T10:0%d:00Z' % i, 'message': {'id': 'w%d' % i, 'role': 'assistant', 'content': [
                        {'type': 'tool_use', 'name': 'Write', 'input': {'file_path': str(result), 'content': written}}]}})
                rows.append({'timestamp': '2026-12-10T10:0%d:30Z' % i, 'message': {'id': 't%d' % i, 'role': 'assistant', 'stop_reason': 'end_turn', 'content': [
                    {'type': 'text', 'text': 'verifier %s %s' % (status, result)}]}})
            Path(path).write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')

        def vrec(nm, turns, final=None, use_transcript=True):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc, gv, _ = prep(rb, 'verifier', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            Path(gv['result']).write_text(final if final is not None else turns[-1][0], encoding='utf-8')
            vt = rb / ('%s.jsonl' % nm)
            vtx(vt, gv['result'], turns)
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                record(gv['dispatch_file'], transcript=str(vt) if use_transcript else None)
            rows = lines_of(rb / '.sdlc' / nm)
            return rows[-1], sorted(x.name for x in R(rb / '.sdlc' / nm).glob('verifier-L1*.md')), R(rb / '.sdlc' / nm)
        vrow, vfiles, vdir = vrec('rv1', [(vfail, 'fail'), (BODY['verifier'], 'pass')])
        kept = vrow.get('earlier_fails') or []
        case('T-1176 record keeps the fail of a verifier resumed to a pass: one runs.jsonl row, earlier_fails names the saved fail with its failing text',
             len(lines_of(rb / '.sdlc' / 'rv1')) == 1 and [k.get('file') for k in kept] == ['verifier-L1-fail-1.md']
             and kept[0].get('ts') == '2026-12-10T10:00:00Z' and vfiles == ['verifier-L1-fail-1.md', 'verifier-L1.md']
             and 'results were not posted yet' in (vdir / 'verifier-L1-fail-1.md').read_text() and 'fail' in (vdir / 'verifier-L1-fail-1.md').read_text().split('## Verdict')[1][:8]
             and results.key_value(str(vdir / 'verifier-L1.md'), 'verifier') == 'pass' and vrow['file'] == 'verifier-L1.md')
        vrow, vfiles, _ = vrec('rv2', [(vfail, 'fail'), (BODY['verifier'], 'pass')], use_transcript=False)
        case('negative control: the same record with no transcript keeps no fail (the case above fails with the fix removed)',
             'earlier_fails' not in vrow and vfiles == ['verifier-L1.md'])
        vrow, vfiles, _ = vrec('rv3', [(BODY['verifier'], 'pass')])
        case('T-1176 a one-turn verifier records as before: no earlier_fails, no fail file', 'earlier_fails' not in vrow and vfiles == ['verifier-L1.md'])
        vrow, vfiles, _ = vrec('rv4', [(BODY['verifier'], 'pass'), (BODY['verifier'], 'pass')])
        case('T-1176 several turns that never failed record as before: no earlier_fails, no fail file', 'earlier_fails' not in vrow and vfiles == ['verifier-L1.md'])
        vrow, vfiles, _ = vrec('rv5', [(BODY['verifier'], 'pass'), (vfail, 'fail')], final=vfail)
        case('T-1176 a transcript that ends on a fail with a fail result keeps nothing: the verdict is the fail itself', 'earlier_fails' not in vrow and vfiles == ['verifier-L1.md'])
        case('record with notice tokens estimates cost: cost_estimated, cost_basis, no cost_reason',
             line.get('cost_estimated') is True and line.get('cost_basis') == 'tokens x blended'
             and isinstance(line.get('cost_usd'), float) and line['cost_usd'] > 0 and line.get('cost_reason') is None)
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', str(rb / 'nope.dispatch.json')],
                           capture_output=True, text=True, env=env_cli, stdin=subprocess.DEVNULL)
        tr = rb / 'tr.jsonl'
        tr.write_text(json.dumps({'message': {'id': 'm1', 'role': 'assistant', 'model': 'claude-haiku-5-5', 'usage': {'output_tokens': 5}}}) + '\n')
        put(rb / '.sdlc' / 'c3' / 'handoff.md')
        put(rb / '.sdlc' / 'c4' / 'handoff.md')
        unpriced_err = {}
        for nm, extra in (('c3', ['--transcript', str(tr)]), ('c4', [])):
            rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            Path(got['result']).write_text(BODY['builder'])
            up = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record'] + extra + [got['dispatch_file']], capture_output=True, text=True,
                                env=env_cli, stdin=subprocess.DEVNULL)
            unpriced_err[nm] = (up.returncode, up.stderr, got['name'])
        # T-0402: a record with no transcript and no tokens says it cannot price the run; a priced one is silent.
        c3row, c4row = lines_of(rb / '.sdlc' / 'c3')[-1], lines_of(rb / '.sdlc' / 'c4')[-1]
        case('record with no --transcript and no --tokens prints the unpriced line and the row holds unpriced true',
             unpriced_err['c4'][0] == 0 and ('unpriced: %s has no cost row; pass --transcript <jsonl>' % unpriced_err['c4'][2]) in unpriced_err['c4'][1]
             and c4row.get('unpriced') is True and c4row.get('cost_usd') is None)
        case('record with --transcript prints no unpriced line and the row is priced',
             'unpriced' not in unpriced_err['c3'][1] and 'unpriced' not in c3row and isinstance(c3row.get('cost_usd'), float))
        case('record with notice tokens writes no unpriced field', 'unpriced' not in line)
        case('record with a transcript writes resolved_model beside the alias', lines_of(rb / '.sdlc' / 'c3')[-1].get('resolved_model') == 'claude-haiku-5-5')
        case('record with no transcript writes no resolved_model', 'resolved_model' not in lines_of(rb / '.sdlc' / 'c4')[-1])
        # T-0446: --agent-id alone finds subagents/agent-<id>.jsonl under the Claude projects folder and prices as --transcript does.
        proj = rb / 'claude-projects'
        for d in ('-p1/s1/subagents', '-p2/s2/subagents'):
            (proj / d).mkdir(parents=True, exist_ok=True)
        (proj / '-p1/s1/subagents/agent-ag-find.jsonl').write_text(tr.read_text())
        (proj / '-p1/s1/subagents/agent-ag-two.jsonl').write_text(tr.read_text())
        (proj / '-p2/s2/subagents/agent-ag-two.jsonl').write_text(tr.read_text())
        env_find = {**env_cli, 'SDLC_CLAUDE_PROJECTS': str(proj)}
        found = {}
        for nm, aid in (('f1', 'ag-find'), ('f2', 'ag-none'), ('f3', 'ag-two'), ('f4', '../ag-find')):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            Path(got['result']).write_text(BODY['builder'])
            up = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--agent-id', aid, got['dispatch_file']],
                                capture_output=True, text=True, env=env_find, stdin=subprocess.DEVNULL)
            found[nm] = (up.returncode, up.stderr, got['name'], lines_of(rb / '.sdlc' / nm)[-1])
        case('record with --agent-id and no --transcript finds the sub-agent transcript: priced row, resolved_model, no unpriced line',
             found['f1'][0] == 0 and 'unpriced' not in found['f1'][1] and 'unpriced' not in found['f1'][3]
             and isinstance(found['f1'][3].get('cost_usd'), float) and found['f1'][3].get('resolved_model') == 'claude-haiku-5-5')
        case('record with an --agent-id that has no transcript still prints the unpriced line, exit 0, and the row holds unpriced true',
             found['f2'][0] == 0 and ('unpriced: %s has no cost row; pass --transcript <jsonl>' % found['f2'][2]) in found['f2'][1]
             and found['f2'][3].get('unpriced') is True and found['f2'][3].get('cost_usd') is None)
        case('record with an --agent-id matching two transcripts takes none: unpriced',
             found['f3'][0] == 0 and 'unpriced:' in found['f3'][1] and found['f3'][3].get('unpriced') is True)
        case('record with a path-shaped --agent-id reads no transcript: unpriced',
             found['f4'][0] == 0 and 'unpriced:' in found['f4'][1] and found['f4'][3].get('unpriced') is True)
        # T-0476: `started` stores the agent id in the running attempt at spawn; status shows the transcript's last-activity age and `silent` after 30 minutes.
        def started(dfile, aid, projects=None):
            return subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'started', '--agent-id', aid, dfile],
                                  capture_output=True, text=True, env={**env_cli, 'SDLC_CLAUDE_PROJECTS': str(projects or proj)}, stdin=subprocess.DEVNULL)

        def aged_status(seconds, aid, art):
            tp = proj / '-p1/s1/subagents' / ('agent-%s.jsonl' % aid)
            tp.write_text('{}\n')
            os.utime(tp, (time.time() - seconds, time.time() - seconds))
            was = os.environ.get('SDLC_CLAUDE_PROJECTS')
            os.environ['SDLC_CLAUDE_PROJECTS'] = str(proj)
            try:
                return status(R(art))[0]
            finally:
                if was is None:
                    os.environ.pop('SDLC_CLAUDE_PROJECTS', None)
                else:
                    os.environ['SDLC_CLAUDE_PROJECTS'] = was
        put(rb / '.sdlc' / 'lv' / 'handoff.md')
        rc, lv, _ = prep(rb, 'builder', 'L1', '.sdlc/lv/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        sp = started(lv['dispatch_file'], 'ag-quiet')
        lv_att = json.loads(Path(lv['attempt_file']).read_text())
        case('started writes the agent id into the running attempt and leaves it running',
             sp.returncode == 0 and lv_att.get('agent_id') == 'ag-quiet' and lv_att['status'] == 'running')
        silent_line = aged_status(7200, 'ag-quiet', lv['artifacts_dir'])
        case('status of a running attempt whose transcript is 2 h old: running, last activity 2h, silent',
             ' running ' in silent_line and 'last activity 2h' in silent_line and silent_line.endswith(' silent'))
        live_line = aged_status(120, 'ag-quiet', lv['artifacts_dir'])
        case('negative control: a transcript written 2 minutes ago shows its age and no silent', 'last activity 2m' in live_line and 'silent' not in live_line)
        edge_line = aged_status(1750, 'ag-quiet', lv['artifacts_dir'])
        case('negative control: a transcript just under 30 minutes old is not silent', 'last activity 29m' in edge_line and 'silent' not in edge_line)
        (proj / '-p1/s1/subagents/agent-ag-quiet.jsonl').unlink()
        gone_line = status(lv['artifacts_dir'])[0]
        case('negative control: no transcript found prints neither last activity nor silent', 'last activity' not in gone_line and 'silent' not in gone_line)
        case('started refuses a path-shaped agent id and an unreadable dispatch file',
             started(lv['dispatch_file'], '../x').returncode == 2 and started(str(rb / 'no-such.dispatch.json'), 'ag-1').returncode == 2
             and json.loads(Path(lv['attempt_file']).read_text()).get('agent_id') == 'ag-quiet')
        Path(lv['result']).write_text(BODY['builder'])
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            record(lv['dispatch_file'])
        case('started refuses an attempt that is already recorded', started(lv['dispatch_file'], 'ag-quiet').returncode == 2)
        # T-0343: the artifact comes from the transcript when the file and stdin are empty.
        good = {'message': {'id': 'm2', 'role': 'assistant', 'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': BODY['builder']}]}}
        for nm, rec_ in (('c5', good), ('c6', {'message': {**good['message'], 'stop_reason': 'max_tokens'}})):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            tf = rb / (nm + '.jsonl')
            tf.write_text(json.dumps(rec_) + '\n')
            q = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--transcript', str(tf), got['dispatch_file']],
                               capture_output=True, text=True, env=env_cli, stdin=subprocess.DEVNULL)
            if nm == 'c5':
                case('empty stdin plus a transcript writes a valid result from the last assistant message',
                     q.returncode == 0 and Path(got['result']).read_text().startswith('<!-- role=builder') and len(lines_of(rb / '.sdlc' / nm)) == 1)
            else:
                case('a truncated transcript message is rejected with a clear error and no result',
                     q.returncode == 1 and 'truncated' in attempt_of(got)['error'] and not Path(got['result']).exists())
        # T-0667: --agent-id alone (no result file, no stdin, no --transcript) reads the result from the found transcript; an id with none exits 2.
        (proj / '-p1/s1/subagents/agent-ag-solo.jsonl').write_text(json.dumps(good) + '\n')
        alone = {}
        for nm, aid in (('a1', 'ag-solo'), ('a2', 'ag-missing')):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            q = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--agent-id', aid, got['dispatch_file']],
                               capture_output=True, text=True, env=env_find, stdin=subprocess.DEVNULL)
            alone[nm] = (q, got)
        case('record --agent-id alone reads the result from the found transcript',
             alone['a1'][0].returncode == 0 and Path(alone['a1'][1]['result']).read_text().startswith('<!-- role=builder')
             and len(lines_of(rb / '.sdlc' / 'a1')) == 1)
        case('negative control: record --agent-id with an id that has no transcript exits 2 no result yet and writes no result',
             alone['a2'][0].returncode == 2 and 'no result yet' in alone['a2'][0].stderr and not Path(alone['a2'][1]['result']).exists()
             and lines_of(rb / '.sdlc' / 'a2') == [])
        # T-0685: --agent-id with a short placeholder stdin (`echo x |`) and a complete transcript ignores the stdin with a warning; the transcript is the result.
        put(rb / '.sdlc' / 'a3' / 'handoff.md')
        rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/a3/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        q = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--agent-id', 'ag-solo', got['dispatch_file']],
                           capture_output=True, text=True, env=env_find, input='x\n')
        case('record --agent-id with placeholder stdin x and a complete transcript ignores the stdin and records the transcript',
             q.returncode == 0 and 'ignored stdin' in q.stderr and Path(got['result']).read_text().startswith('<!-- role=builder')
             and len(lines_of(rb / '.sdlc' / 'a3')) == 1)
        # T-0774: an open stdin pipe that never closes (a non-interactive tool call) must not block record; the transcript is the result.
        # A hang is bounded by a timeout so the selftest fails instead of waiting.
        def record_open_stdin(nm, feed=None):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc_, g_, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            outf, errf = rb / (nm + '.out'), rb / (nm + '.err')
            with outf.open('w') as fo, errf.open('w') as fe:
                pr = subprocess.Popen([sys.executable, str(HERE / 'dispatch.py'), 'record', '--agent-id', 'ag-solo', g_['dispatch_file']],
                                      stdin=subprocess.PIPE, stdout=fo, stderr=fe, env=env_find, text=True)
                try:
                    if feed:
                        pr.stdin.write(feed)
                        pr.stdin.flush()
                    try:
                        code = pr.wait(timeout=40)
                    except subprocess.TimeoutExpired:
                        code = None
                        pr.kill()
                        pr.wait()
                finally:
                    pr.stdin.close()
            return code, g_
        code_, got = record_open_stdin('a4')
        case('T-0774 record --agent-id with an open empty stdin pipe does not hang and records the transcript',
             code_ == 0 and Path(got['result']).read_text().startswith('<!-- role=builder') and len(lines_of(rb / '.sdlc' / 'a4')) == 1)
        code_, got = record_open_stdin('a5', 'Error: session limit reached\n')
        case('T-0774 record reads error text from an open stdin pipe that never closes: exit 1 and the limit marker',
             code_ == 1 and (R(rb / '.sdlc' / 'a5') / 'builder-L1.limit').is_file())
        # T-0774 verifier: a writer that pauses mid-stream (0.6 s, past the old 0.2 s chunk wait) is read whole, not cut short.
        slow = subprocess.run('%s -c "import sys,time; sys.stdout.write(\'A\'*70000); sys.stdout.flush(); time.sleep(0.6); '
                              'sys.stdout.write(\'B\'*70000)" | %s -c "import sys; sys.path.insert(0, \'%s\'); import dispatch; '
                              'print(len(dispatch.read_stdin()))"' % (sys.executable, sys.executable, HERE),
                              shell=True, capture_output=True, text=True, timeout=60)
        case('T-0774 record reads a slow writer whole: a 140000-byte message with a 0.6 s pause mid-stream, got %r %r'
             % (slow.stdout.strip(), slow.stderr[-200:]), slow.stdout.strip() == '140000' and 'cut short' not in slow.stderr)
        # T-0349: truncated stdin, error stdin beside an interim heading, tool-use turns before the final text.
        def amsg(text, stop='end_turn', tool=False):
            c = ([{'type': 'tool_use', 'id': 't', 'name': 'Bash', 'input': {}}] if tool else []) + ([{'type': 'text', 'text': text}] if text else [])
            return {'message': {'role': 'assistant', 'stop_reason': stop, 'content': c}}
        full = BODY['builder']
        head = full.splitlines()[0]
        interim = amsg('## Status\nworking')
        for nm, said_, recs, ok in (
                ('t1', head, [amsg('x', tool=True), amsg(full)], True),
                ('t2', 'Error: session limit reached', [interim], False),
                ('t3', '', [amsg(full), amsg('', tool=True), {'message': {'role': 'user', 'content': 'x'}}], True),
                ('t4', full, [interim], True),
                ('r6', 'Agent terminated unexpectedly', [amsg(full)], False),
                ('r6b', full[:2], [amsg(full)], True)):
            put(rb / '.sdlc' / nm / 'handoff.md')
            rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/%s/handoff.md' % nm, SDLC_DISPATCH_PARENT_PID=live_pid)
            tf = rb / (nm + '.jsonl')
            tf.write_text('\n'.join(json.dumps(r_) for r_ in recs) + '\n')
            q = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', '--transcript', str(tf), got['dispatch_file']],
                               capture_output=True, text=True, env=env_cli, input=said_)
            body_ = Path(got['result']).read_text() if Path(got['result']).is_file() else ''
            if ok:
                case('record %s: result is %s' % (nm, 'the transcript final message' if nm in ('t1', 't3', 'r6b') else 'complete stdin'),
                     q.returncode == 0 and (full.splitlines()[-1] in body_) and ('working' not in body_))
            else:
                if nm == 't2':
                    case('record t2: error stdin stays a failure with the limit marker despite an interim heading',
                         q.returncode == 1 and not Path(got['result']).exists() and (R(rb / '.sdlc' / nm) / 'builder-L1.limit').is_file())
                else:
                    case('record %s: unmatched error stdin is a failure despite a complete transcript' % nm,
                         q.returncode == 1 and not Path(got['result']).exists())
        case('CLI record on a missing dispatch file exits 2', p.returncode == 2 and 'cannot read dispatch file' in p.stderr)
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/c2/handoff.md', body=BODY['builder'])
        case('a second attempt in a dir whose first was recorded is allowed and takes the next name', rc == 0 and got['result_name'] == 'builder-L1-2')
        p = subprocess.run([sys.executable, str(HERE / 'dispatch.py'), 'record', str(R(rb / '.sdlc' / 'c2') / 'builder-L1.dispatch.json')],
                           capture_output=True, text=True, env=env_cli, stdin=subprocess.DEVNULL)
        case('recording a closed attempt again exits 2 and changes nothing', p.returncode == 2 and 'not running' in p.stderr
             and len(lines_of(rb / '.sdlc' / 'c2')) == 2)

        # Stale handoff, strays, and the tmp prefix: reported, never an exit code.
        put(rb / '.sdlc' / 's1' / 'handoff.md')
        rc, got, _ = prep(rb, 'builder', 'L1', '.sdlc/s1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        outside = tmp / 'outside-wt'
        own = Path(got['tmp_prefix']) / 'work'
        for cmd in (['worktree', 'add', '--detach', str(own), 'HEAD'], ['worktree', 'add', '-b', got['name'] + '-stray', str(outside), 'HEAD'],
                    ['worktree', 'add', '--detach', str(rb / '.worktrees' / 'tmp' / 'other-role'), 'HEAD'],
                    ['worktree', 'add', '-b', 'peer-br', str(tmp / 'peer-wt'), 'HEAD']):
            subprocess.run(['git', '-C', str(rb)] + cmd, check=True, capture_output=True)
        (rb / '.sdlc' / 's1' / 'handoff.md').write_text('## Goal\nchanged\n')
        Path(got['result']).write_text(BODY['builder'])
        e, o = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
            rc = record(got['dispatch_file'])
        err, line = e.getvalue(), lines_of(rb / '.sdlc' / 's1')[-1]
        listed = subprocess.run(['git', '-C', str(rb), 'worktree', 'list', '--porcelain'], capture_output=True, text=True).stdout
        case('a changed handoff is reported as stale input and flagged, with the exit code unchanged',
             rc == 0 and 'stale input: %s changed while builder ran' % got['handoff'] in err and line['stale_input'] is True)
        sb, other = got['name'] + '-stray', rb / '.worktrees' / 'tmp' / 'other-role'
        case('strays are reported with their branch, listed in the line, with the exit code unchanged',
             'stray worktree appeared during this run: %s [%s]' % (outside, sb) in err
             and 'stray worktree appeared during this run: %s\n' % other in err
             and 'stray branch appeared during this run: ' + sb in err
             and sorted(line['stray_worktrees']) == sorted([str(outside), str(other)]) and line['stray_branches'] == [sb])
        case('a peer worktree and branch outside the role prefixes are not reported (negative control: the role own strays are)',
             'peer-br' not in err and 'peer-wt' not in err and 'peer-br' not in line['stray_branches']
             and str(tmp / 'peer-wt') not in line['stray_worktrees'])
        case('the dispatch tmp prefix is removed, its worktree unregistered, and it is not reported as a stray',
             not Path(got['tmp_prefix']).exists() and str(own) not in listed and str(own) not in err)
        case('the outside worktrees are only reported, never removed', outside.is_dir() and str(outside) in listed)

        # T-0661: a recorded builder leaves end-sha; the verifier's Diff range ends there, not at a later HEAD.
        re_ = mk(tmp / 'E')
        for name in ('e1', 'e2', 'e3'):
            put(re_ / '.sdlc' / name / 'handoff.md')
        eci = ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm']
        git('add', '-A', cwd=re_)
        git(*eci, 'handoffs', cwd=re_)
        ebase = git('rev-parse', 'HEAD', cwd=re_).stdout.strip()
        ends = lambda name: (lambda f: f.read_text() if f.is_file() else '')(R(re_ / '.sdlc' / name) / 'end-sha')

        def built(rel):
            """prepare a builder on rel; the caller edits the tree, then calls the returned record."""
            rc, got, err = prep(re_, 'builder', 'L1', rel, SDLC_DISPATCH_PARENT_PID=live_pid)
            if rc != 0:
                raise AssertionError('prepare failed in the end-sha selftest: ' + err)

            def rec():
                Path(got['result']).write_text(BODY['builder'], encoding='utf-8')
                with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                    return record(got['dispatch_file'])
            return rec
        rec = built('.sdlc/e1/handoff.md')
        (re_ / 'step1.txt').write_text('one\n')
        git('add', 'step1.txt', cwd=re_)
        git(*eci, 'step 1', cwd=re_)
        end1 = git('rev-parse', 'HEAD', cwd=re_).stdout.strip()
        erc = rec()
        (re_ / 'step2.txt').write_text('two\n')
        git('add', 'step2.txt', cwd=re_)
        git(*eci, 'step 2', cwd=re_)
        head2 = git('rev-parse', 'HEAD', cwd=re_).stdout.strip()
        vrc, dv, _ = prep(re_, 'verifier', 'L1', '.sdlc/e1/handoff.md', '--dry-run')
        case('(a) a builder recorded on a committed step writes end-sha equal to the tree HEAD',
             erc == 0 and ends('e1') == end1 + '\n')
        case('(a) a verifier prepared after a later commit gets Diff range base..that end sha, not the new HEAD',
             vrc == 0 and dv['diff_range'] == '%s..%s' % (ebase, end1) and 'Diff range: %s..%s' % (ebase, end1) in dv['prompt']
             and head2 not in dv['prompt'] and 'Diff only the Diff range below' in dv['prompt'] and 'Base sha: ' + ebase in dv['prompt'])
        stash = lambda: (git('stash', 'list', cwd=re_).stdout, git('rev-parse', '-q', '--verify', 'refs/stash', cwd=re_).stdout)
        rec = built('.sdlc/e2/handoff.md')
        (re_ / 'step3.txt').write_text('uncommitted\n')
        (re_ / 'f.txt').write_text('edited\n')
        before, staged = stash(), git('diff', '--cached', '--name-only', cwd=re_).stdout
        erc = rec()
        after = stash()
        tree2 = ends('e2').strip() or 'none'
        vrc, dv, _ = prep(re_, 'verifier', 'L1', '.sdlc/e2/handoff.md', '--dry-run')
        case('(b) an uncommitted build writes a tree hash holding its edits, and the brief names git diff <base> <tree>',
             erc == 0 and git('cat-file', '-t', tree2, cwd=re_).stdout.strip() == 'tree'
             and git('diff', '--name-only', head2, tree2, cwd=re_).stdout.split() == ['f.txt', 'step3.txt']
             and vrc == 0 and 'git diff %s %s' % (head2, tree2) in dv['prompt'] and dv['diff_range'] == '%s %s' % (head2, tree2))
        case('(b) the stash stack and the shared index are unchanged by the tree hash',
             before == after and git('diff', '--cached', '--name-only', cwd=re_).stdout == staged
             and git('status', '--porcelain', '--', 'step3.txt', cwd=re_).stdout.startswith('??'))
        vrc, dv, _ = prep(re_, 'verifier', 'L1', '.sdlc/e3/handoff.md', '--dry-run')
        case('(c) a verifier with no end-sha gets no Diff range line and keeps the Base sha rule',
             vrc == 0 and 'Diff range' not in dv['prompt'] and dv['diff_range'] is None
             and 'diff against Base sha, not HEAD' in dv['prompt'])

        # T-0714: a builder resumed after a changes-required review fixes the tree and rewrites its report without the header;
        # record --update re-adds the header and moves end-sha, so the verifier's Diff range ends at the fix.
        put(re_ / '.sdlc' / 'e4' / 'handoff.md')
        git('add', '-A', cwd=re_)
        git(*eci, 'before e4', cwd=re_)
        _, eg, _ = prep(re_, 'builder', 'L1', '.sdlc/e4/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        (re_ / 'build4.txt').write_text('build\n')
        git('add', 'build4.txt', cwd=re_)
        git(*eci, 'step 4', cwd=re_)
        Path(eg['result']).write_text(BODY['builder'], encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            erc = record(eg['dispatch_file'])
        old_end = ends('e4').strip()
        (re_ / 'fix4.txt').write_text('review fix\n')
        Path(eg['result']).write_text(BODY['builder'] + '\n## Review fix\nfix4.txt\n', encoding='utf-8')
        up = script('dispatch.py', 'record', '--update', eg['dispatch_file'], cwd=re_)
        vrc, dv, _ = prep(re_, 'verifier', 'L1', '.sdlc/e4/handoff.md', '--dry-run')
        new_end = (dv['diff_range'] or ' ').split()[-1]
        case('(d) record --update after a review fix re-adds the result header and the verifier Diff range ends at the fixed tree',
             erc == 0 and old_end and up.returncode == 0 and Path(eg['result']).read_text().startswith('<!-- role=builder level=L1 ')
             and script('results.py', 'validate', eg['result'], '--role', 'builder').returncode == 0
             and vrc == 0 and new_end != old_end and git('cat-file', '-t', new_end, cwd=re_).stdout.strip() == 'tree'
             and git('diff', '--name-only', old_end, new_end, cwd=re_).stdout.split() == ['fix4.txt']
             and attempt_of(eg)['result_sha256'] == hashlib.sha256(Path(eg['result']).read_bytes()).hexdigest())
        _, eg5, _ = prep(re_, 'builder', 'L1', '.sdlc/e3/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(eg5['result']).write_text(BODY['builder'], encoding='utf-8')
        up = script('dispatch.py', 'record', '--update', eg5['dispatch_file'], cwd=re_)
        case('(d) record --update refuses an attempt that is still running and writes no header',
             up.returncode == 2 and 'not completed' in up.stderr and not Path(eg5['result']).read_text().startswith('<!--'))
        # T-0972: a recorded verifier verdict rewritten by hand is not re-recorded: --update refuses a role that is not resumed.
        put(re_ / '.sdlc' / 'e6' / 'handoff.md')
        _, ev, _ = prep(re_, 'verifier', 'L1', '.sdlc/e6/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        Path(ev['result']).write_text(BODY['verifier'].replace('pass', 'fail', 1), encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            vrec = record(ev['dispatch_file'])
        sha_v = attempt_of(ev).get('result_sha256')
        Path(ev['result']).write_text(BODY['verifier'], encoding='utf-8')
        up = script('dispatch.py', 'record', '--update', ev['dispatch_file'], cwd=re_)
        case('(d) record --update refuses a recorded verifier (T-0972): exit 2 naming the roles, the attempt keeps its original result_sha256',
             vrec == 0 and sha_v and up.returncode == 2 and 'only a resumed builder, ui-designer, solo' in up.stderr
             and attempt_of(ev)['result_sha256'] == sha_v and 'rerecorded_at' not in attempt_of(ev))

        # Guards on a tampered dispatch file: nothing outside the tmp root is removed, nothing outside the artifacts dir is written.
        keep = tmp / 'keep-me'
        (keep / 'sub').mkdir(parents=True)
        for name in ('g1', 'g2', 'g3', 'g4'):
            put(rb / '.sdlc' / name / 'handoff.md')
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/g1/handoff.md', body=BODY['builder'], mutate={'tmp_prefix': str(keep)})
        case('a tmp prefix outside <tree>/.worktrees/tmp is refused, not removed', rc == 0 and keep.is_dir() and 'refusing to remove' in err)
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/g2/handoff.md', body=BODY['builder'], mutate={'result': str(tmp / 'elsewhere.md')})
        case('a result path outside the artifacts dir exits 2 and writes nothing', rc == 2 and not (tmp / 'elsewhere.md').exists()
             and attempt_of(got)['status'] == 'running')
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/g3/handoff.md', body=BODY['builder'], mutate={'attempt_id': 'not-this-one'})
        case('a dispatch file for another attempt exits 2', rc == 2 and 'another attempt' in err)
        rc, got, err, out = go(rb, 'builder', 'L1', '.sdlc/g4/handoff.md', body='<!-- role=builder level=L5 model=fable effort=max -->\n' + BODY['builder'],
                               mutate={'lane_override': 'chain needed'})
        head_lines = Path(got['result']).read_text().splitlines()
        case('a header the role wrote is replaced by the dispatch header, once', rc == 0 and head_lines[0] == '<!-- role=builder level=L1 model=opus effort=low -->'
             and not head_lines[1].startswith('<!--'))
        case('a lane_override carried by the dispatch reaches the runs.jsonl line', lines_of(rb / '.sdlc' / 'g4')[-1].get('lane_override') == 'chain needed')

        # T-0426: record removes every detached worktree under the role's own prefix and says how many; nothing else.
        for name in ('k1', 'k2', 'k3', 'k4'):
            put(rb / '.sdlc' / name / 'handoff.md')
        tmp_root = rb / '.worktrees' / 'tmp'
        rc, got, _ = prep(rb, 'verifier', 'L1', '.sdlc/k1/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        mine = [Path(got['tmp_prefix']) / 'a', Path(got['tmp_prefix']) / 'b']
        sibling, away = tmp_root / 'sibling-role' / 'wt', tmp / 'away-wt'
        for path in mine + [sibling, away]:
            subprocess.run(['git', '-C', str(rb), 'worktree', 'add', '--detach', str(path), 'HEAD'], check=True, capture_output=True)
        gone = tmp / 'gone-wt'  # T-1262: a tree of someone else whose folder is missing
        subprocess.run(['git', '-C', str(rb), 'worktree', 'add', '--detach', str(gone), 'HEAD'], check=True, capture_output=True)
        shutil.rmtree(gone)
        (mine[1] / '.git').unlink()  # git refuses to remove it, so its entry must go after its folder
        Path(got['result']).write_text(BODY['builder'])
        e, o = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
            rc = record(got['dispatch_file'], validate=lambda role, path: None)
        listed = subprocess.run(['git', '-C', str(rb), 'worktree', 'list', '--porcelain'], capture_output=True, text=True).stdout
        case('T-1262 the cleanup keeps the registration of a missing worktree outside the prefix', str(gone) in listed)
        case('T-0426 a recorded role with two detached worktrees under its prefix leaves none and says cleaned: 2 tmp worktrees',
             rc == 0 and not Path(got['tmp_prefix']).exists() and not any(str(p) in listed for p in mine)
             and 'cleaned: 2 tmp worktrees' in e.getvalue())
        case('T-0426 a sibling role prefix and a worktree outside .worktrees/tmp are untouched',
             sibling.is_dir() and str(sibling) in listed and away.is_dir() and str(away) in listed)
        link, target = tmp_root / 'link-role', tmp_root / 'link-target'
        subprocess.run(['git', '-C', str(rb), 'worktree', 'add', '--detach', str(target / 'wt'), 'HEAD'], check=True, capture_output=True)
        link.symlink_to(target)
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/k2/handoff.md', body=BODY['builder'], validate=lambda role, path: None, mutate={'tmp_prefix': str(link)})
        listed = subprocess.run(['git', '-C', str(rb), 'worktree', 'list', '--porcelain'], capture_output=True, text=True).stdout
        case('T-0426 a symlinked tmp_prefix is refused with a message and nothing under it is removed',
             rc == 0 and 'refusing to remove' in err and 'symlink' in err and link.is_symlink() and (target / 'wt').is_dir()
             and str(target / 'wt') in listed and 'cleaned:' not in err)
        rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/k3/handoff.md', body=BODY['builder'], validate=lambda role, path: None, mutate={'tmp_prefix': str(tmp_root)})
        case('T-0426 a tmp_prefix equal to .worktrees/tmp itself is refused and the sibling survives',
             rc == 0 and 'refusing to remove' in err and sibling.is_dir())
        for name, bits in (('k5', ('sibling-role', 'x', '..')), ('k6', ('.',)), ('k7', ('sibling-role', 'x', '..', 'y'))):
            put(rb / '.sdlc' / name / 'handoff.md')
            (tmp_root / 'sibling-role' / 'x').mkdir(parents=True, exist_ok=True)
            odd = os.path.join(str(tmp_root), *bits)
            rc, got, err, out = go(rb, 'verifier', 'L1', '.sdlc/%s/handoff.md' % name, body=BODY['builder'], validate=lambda role, path: None, mutate={'tmp_prefix': odd})
            listed = subprocess.run(['git', '-C', str(rb), 'worktree', 'list', '--porcelain'], capture_output=True, text=True).stdout
            case('T-0426 a tmp_prefix of %s (a . or .. component) is refused and the sibling survives' % '/'.join(bits),
                 rc == 0 and 'refusing to remove' in err and 'cleaned:' not in err and sibling.is_dir() and str(sibling) in listed)
        rc, got, _ = prep(rb, 'verifier', 'L1', '.sdlc/k4/handoff.md', SDLC_DISPATCH_PARENT_PID=live_pid)
        failed_wt = Path(got['tmp_prefix']) / 'f'
        subprocess.run(['git', '-C', str(rb), 'worktree', 'add', '--detach', str(failed_wt), 'HEAD'], check=True, capture_output=True)
        e, o = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(o):
            rc = record(got['dispatch_file'], no_result=True)
        case('T-0426 a failed attempt also cleans its prefix and says cleaned: 1 tmp worktrees',
             rc == 1 and not Path(got['tmp_prefix']).exists() and 'cleaned: 1 tmp worktrees' in e.getvalue())

    @cases(14)
    def case_rewritten_verdict():
        from . import tmp
        from dispatch import record
        rb = mk(tmp / 'RW')
        use = lambda n: {'subagent_tokens': n}

        def again(got_, body=None, **kw):
            if body is not None:
                Path(got_['result']).write_text(body, encoding='utf-8')
            e_ = io.StringIO()
            with contextlib.redirect_stderr(e_), contextlib.redirect_stdout(io.StringIO()):
                try:
                    return record(got_['dispatch_file'], **kw), e_.getvalue()
                except Refuse as r_:
                    return r_.rc, '\n'.join(r_.lines)

        # T-1314: a completed verifier whose report was rewritten since record is not passed over in silence.
        rewritten = BODY['verifier'] + '\nrewritten after record\n'

        def recorded(name, role, attempt_drop=()):
            put(rb / '.sdlc' / name / 'handoff.md')
            got_ = go(rb, role, 'L1', '.sdlc/%s/handoff.md' % name, body=BODY[role], agent_id='ag-v', usage=use(1000), duration_ms=500)[1]
            f_ = Path(got_['attempt_file'])
            f_.write_text(json.dumps({k: v for k, v in json.loads(f_.read_text()).items() if k not in attempt_drop}))
            return got_

        def row_of(name):
            return lines_of(rb / '.sdlc' / name)[0]
        told = ('the new report is not recorded', 'a new verdict needs a new verifier run')
        ch = recorded('ch1', 'verifier')
        sha_was, cost_was = attempt_of(ch)['result_sha256'], row_of('ch1')['cost_usd']
        rc6, err6 = again(ch, rewritten, agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: a rewritten verifier report and more tokens: the row takes the later cost, then exit 2 says the new report is not recorded: %r %r'
             % (rc6, err6), rc6 == 2 and all(t_ in err6 for t_ in told) and row_of('ch1')['cost_usd'] > cost_was
             and len(lines_of(rb / '.sdlc' / 'ch1')) == 1 and attempt_of(ch)['result_sha256'] == sha_was == row_of('ch1')['result_sha256'])
        rc7, err7 = again(ch, agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: a rewritten verifier report with no higher cost says the same, not that there is nothing to record: %r %r' % (rc7, err7),
             rc7 == 2 and all(t_ in err7 for t_ in told))
        o_ = io.StringIO()
        with clean_env(), cwd(rb), contextlib.redirect_stdout(o_), contextlib.redirect_stderr(io.StringIO()):
            rc8 = main(['advance', '--agent-id', 'ag-v', '--tokens', '6000', ch['dispatch_file']])
        case('T-1314: advance on a completed verifier with a rewritten report exits 2 and moves nothing on: %r %r' % (rc8, o_.getvalue()),
             rc8 == 2 and 'next:' not in o_.getvalue() and 'stop:' not in o_.getvalue())
        same = recorded('ch2', 'verifier')
        rc9, err9 = again(same, agent_id='ag-v', usage=use(3000), duration_ms=900)
        rc10, err10 = again(same, agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: an unchanged verifier report is as before, exit 0 repriced, then exit 2 nothing to record: %r %r' % ((rc9, rc10), err10),
             (rc9, rc10) == (0, 2) and 'nothing to record' in err10 and not any(t_ in err9 + err10 for t_ in told))
        built = recorded('ch3', 'builder')
        rc11, err11 = again(built, BODY['builder'] + '\nrewritten after record\n', agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: a rewritten builder report is not refused, its row is repriced: %r %r' % (rc11, err11), rc11 == 0)
        old_ = recorded('ch4', 'verifier', attempt_drop=('result_sha256',))
        rc12, err12 = again(old_, rewritten, agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: an attempt recorded before result_sha256 was stored is as before: %r %r' % (rc12, err12), rc12 == 0)
        gone = recorded('ch5', 'verifier')
        Path(gone['result']).unlink()
        rc13, err13 = again(gone, agent_id='ag-v', usage=use(3000), duration_ms=900)
        case('T-1314: a report file that is gone is no new report: %r %r' % (rc13, err13), rc13 == 0)
        put(rb / '.sdlc' / 'ch6' / 'handoff.md')
        bad = go(rb, 'verifier', 'L1', '.sdlc/ch6/handoff.md', body='## Verdict\nnope\n', agent_id='ag-v')[1]
        rc14, err14 = again(bad, BODY['verifier'], agent_id='ag-v')
        case('T-1314: a refused report that was corrected is still recorded, exit 0: %r %r' % (rc14, err14),
             rc14 == 0 and attempt_of(bad)['status'] == 'completed')
