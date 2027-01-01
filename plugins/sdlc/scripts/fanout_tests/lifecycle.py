import json, os, pathlib, re, shlex, subprocess, sys
from fanout import ENV, SCRIPTS


def register_selftest(cases, archived, dispatch_of, expect, fanout, gate_env, gi, make_repo, report_rows, sh, sized_repo, tmp, verb):
    @cases(14)
    def case_29():
        # 29. Lane lifecycle (T-0452): the run sweeps landed plugin lanes at its start (unless lane_sweep: off), opens
        # each lane through lanes.py with a port from lane_ports:, closes a lane whose every ticket merged (its archive
        # ref first), and keeps a stopped lane with its report line.
        lstub = tmp / 'lifecycle-stub.sh'
        lstub.write_text('#!/usr/bin/env bash\nset -eu\n'
                         'echo "${SDLC_LANE_PORT:-none}" >"$PORT_LOG/driver-$FANOUT_TICKET"\n'
                         '[ "$FANOUT_TICKET" != T-0002 ] || exit 3\n'
                         'echo "$FANOUT_TICKET" >"$FANOUT_TICKET.txt"\n'
                         'printf \'## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n\' >"$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"\n')
        lstub.chmod(0o755)

        def lifecycle_repo(name, extra_cfg=''):
            """A repo whose config sets lane_ports and lane_min_age_hours 0, holding a landed plugin lane T-0003-pre:
            opened with lanes.py open before the run, one commit, merged into main."""
            r_ = tmp / name
            make_repo(r_, [('a', 'T-0001', 'ready'), ('b', 'T-0002', 'ready'), ('c', 'T-0003', 'ready')],
                      {'.gitignore': '.claude/worktrees/\n',  # host-owned
                       '.sdlc/config': 'lane_ports: 47400-47499\nlane_min_age_hours: 0\n' + extra_cfg})
            op = subprocess.run([sys.executable, str(SCRIPTS / 'lanes.py'), 'open', 'pre', '--ticket', 'T-0003', '--no-claim'],
                                cwd=str(r_), env=ENV, capture_output=True, text=True)
            pre_ = tmp / (name + '.wt') / 'T-0003-pre'
            if pre_.is_dir():
                (pre_ / 'pre.txt').write_text('pre\n', encoding='utf-8')
                sh(pre_, 'add', 'pre.txt')
                done = pre_ / '.sdlc' / 'c' / 'handoff.md'  # T-1254: a lane whose ticket is open stays
                done.write_text(done.read_text(encoding='utf-8').replace('status: ready', 'status: done'), encoding='utf-8')
                sh(pre_, 'add', '.sdlc/c/handoff.md')
                sh(pre_, 'commit', '-q', '-m', 'pre work')
                sh(r_, 'worktree', 'unlock', str(pre_))  # its worker is done (T-0589: open locks; a locked lane is kept)
            mg = sh(r_, 'merge', '-q', '--no-ff', '-m', 'merge pre', 'lane/T-0003-pre')
            expect(f'case 29 lifecycle: fixture {name}: lanes.py open and the merge of the pre lane into main succeed, got '
                   f'open rc={op.returncode} {op.stdout!r} {op.stderr!r}, merge rc={mg.returncode} {mg.stderr!r}',
                   op.returncode == 0 and mg.returncode == 0 and pre_.is_dir())
            return r_, pre_

        lr, pre = lifecycle_repo('lifecycle')
        plog = tmp / 'lifecycle-ports'
        plog.mkdir()
        proc = fanout(lr, 'alpha=T-0001', 'beta=T-0002', '--integration', 'fanout/lc', '--driver', shlex.quote(str(lstub)),
                      '--gate', 'echo "${SDLC_LANE_PORT:-none}" >"$PORT_LOG/gate"', PORT_LOG=str(plog))
        ran = f'rc={proc.returncode} stdout={proc.stdout[-1500:]!r} stderr={proc.stderr[-500:]!r}'
        llanes = tmp / 'lifecycle.wt' / 'fanout'
        rep = llanes / 'report.md'
        text = rep.read_text() if rep.is_file() else ''
        got = report_rows(llanes)
        merge_parents = sh(lr, 'log', '-1', '--format=%P', '--fixed-strings', '--grep', 'Merge fanout/lc-alpha: T-0001',
                           'fanout/lc').stdout.split()
        alpha_tip = merge_parents[1] if len(merge_parents) == 2 else ''
        aref = archived(lr, 'fanout/lc-alpha')
        expect(f'case 29 lifecycle: merged lane gone: alpha merged, its tree and refs/heads/fanout/lc-alpha are gone, '
               f'refs/archive/<UTC date>/fanout/lc-alpha ({aref!r}) resolves to its tip {alpha_tip!r}, and report.md says '
               f'- closed alpha (ancestor); got rows {got} report={text!r} {ran}',
               proc.returncode == 1 and got.get('T-0001') == 'merged' and not (llanes / 'alpha').exists()
               and sh(lr, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/lc-alpha').returncode != 0
               and re.fullmatch(r'refs/archive/\d{4}-\d{2}-\d{2}/fanout/lc-alpha', aref) and alpha_tip
               and sh(lr, 'rev-parse', f'{aref}^{{commit}}').stdout.strip() == alpha_tip
               and '- closed alpha (ancestor)' in text.splitlines() and '- closed alpha (ancestor)' in proc.stdout)
        beta = llanes / 'beta'
        expect(f'case 29 lifecycle: stopped lane kept: beta stopped (driver failed rc=3), its tree and branch remain, and '
               f'report.md has lane still open: {beta} (driver failed rc=3) and the integration line; got rows {got} '
               f'report={text!r} {ran}',
               got.get('T-0002') == 'driver failed rc=3' and beta.is_dir()
               and sh(lr, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/lc-beta').returncode == 0
               and f'- lane still open: {beta} (driver failed rc=3)' in text.splitlines()
               and f'- lane still open: {llanes / "integration"} (integration: stays until main contains fanout/lc)'
               in text.splitlines())

        def seen(name):
            f = plog / name
            return f.read_text().strip() if f.is_file() else ''
        brec = json.loads((beta / '.lane.json').read_text()) if (beta / '.lane.json').is_file() else {}
        bport = brec.get('port')
        ports = (seen('driver-T-0001'), seen('gate'), seen('driver-T-0002'))
        expect(f'case 29 lifecycle: SDLC_LANE_PORT: alpha driver and gate saw one port in 47400-47499 (printed with the '
               f'alpha worktree line), the beta driver saw the port in beta\'s lane record ({bport!r}), and the two differ; '
               f'got driver T-0001, gate, driver T-0002 = {ports}',
               isinstance(bport, int) and 47400 <= bport <= 47499 and ports[2] == str(bport)
               and ports[0].isdigit() and ports[0] == ports[1] and 47400 <= int(ports[0]) <= 47499 and ports[0] != ports[2]
               and f'(branch fanout/lc-alpha, port {ports[0]})' in proc.stdout)
        expect(f'case 29 lifecycle: sweep at start: the landed pre lane T-0003-pre is closed by the run start and logged as '
               f'lanes sweep: closed; got {ran}',
               'lanes sweep: closed T-0003-pre (ancestor)' in proc.stdout.splitlines() and not pre.exists()
               and sh(lr, 'rev-parse', '--verify', '-q', 'refs/heads/lane/T-0003-pre').returncode == 0)  # T-1254: the branch stays

        lo, pre_off = lifecycle_repo('lifecycle-off', 'lane_sweep: off\n')
        plog_off = tmp / 'lifecycle-ports-off'
        plog_off.mkdir()
        proc = fanout(lo, 'alpha=T-0001', '--integration', 'fanout/lo', '--driver', shlex.quote(str(lstub)), '--gate', 'true',
                      PORT_LOG=str(plog_off))
        expect(f'case 29 lifecycle: sweep off keeps: with lane_sweep: off the landed pre lane stays open and no lanes sweep '
               f'line prints, while the run itself merges; got rc={proc.returncode} stdout={proc.stdout[-1500:]!r} '
               f'stderr={proc.stderr[-500:]!r}',
               proc.returncode == 0 and pre_off.is_dir() and 'lanes sweep:' not in proc.stdout
               and sh(lo, 'rev-parse', '--verify', '-q', 'refs/heads/lane/T-0003-pre').returncode == 0)

    @cases(5)
    def case_30():
        # case 30 (T-0452): prep writes the host lane record of a solo ticket; a land from a worktree the host named
        # host-owned .claude/worktrees/agent-<id> rebinds it to that leaf
        hr = tmp / 'host-record'
        sized_repo(hr, ['L1'], {'.gitignore': gi})
        hr_pin = ('--integration', 'fanout/h', '--lanes-dir', str(tmp / 'host-record-lanes'))
        hpp = verb(hr, 'prep', 'alpha=T-0001', *hr_pin, '--stagger', '0')
        prov = tmp / 'host-record.wt' / 'host' / 'T-0001-solo.lane.json'
        prec = json.loads(prov.read_text()) if prov.is_file() else {}
        expect(f'case 30 host record: prep writes {prov} with kind host, ticket T-0001, branch worktree-T-0001-solo and into '
               f'fanout/h, and prints its path, got rc={hpp.returncode} rec={prec} out={hpp.stdout[-600:]!r} err={hpp.stderr!r}',
               hpp.returncode == 0 and prec.get('kind') == 'host' and prec.get('tickets') == ['T-0001']
               and prec.get('branch') == 'worktree-T-0001-solo' and prec.get('into') == 'fanout/h'
               and f'    host record: {prov}' in hpp.stdout.splitlines())
        agent = hr / '.claude' / 'worktrees' / 'agent-x'
        sh(hr, 'worktree', 'add', '-q', '-b', 'worktree-agent-x', str(agent), 'main')
        (agent / 'x.txt').write_text('x\n', encoding='utf-8')
        sh(agent, 'add', '-A')
        sh(agent, 'commit', '-q', '-m', 'T-0001: Ticket t1')
        hl = verb(hr, 'land', 'worktree-agent-x', '--ticket', 'T-0001', *hr_pin, '--base', 'main', '--gate', 'test -e x.txt')
        rebound = tmp / 'host-record.wt' / 'host' / 'agent-x.lane.json'
        rrec = json.loads(rebound.read_text()) if rebound.is_file() else {}
        expect(f'case 30 host record: a land from host-owned .claude/worktrees/agent-x rebinds the record to agent-x.lane.json (kind '
               f'host, branch worktree-agent-x, ticket T-0001, the prep base) and removes T-0001-solo.lane.json; the host '
               f'tree stays, got rc={hl.returncode} rec={rrec} out={hl.stdout[-600:]!r} err={hl.stderr[-300:]!r}',
               hl.returncode == 0 and rrec.get('kind') == 'host' and rrec.get('lane') == 'agent-x'
               and rrec.get('branch') == 'worktree-agent-x' and rrec.get('tickets') == ['T-0001']
               and rrec.get('base_sha') == prec.get('base_sha') and not prov.exists() and agent.is_dir())

    @cases(6)
    def case_30b():
        # case 30b (T-0740, #68): the host worktree sandbox refuses a solo's git and its write to the primary Report file, so
        # the solo leaves its change uncommitted and its report at the worktree copy; record and land read it there
        hw = tmp / 'host-dirty'
        sized_repo(hw, ['L1'], {'.gitignore': gi})
        hw_pin = ('--integration', 'fanout/hw', '--lanes-dir', str(tmp / 'host-dirty-lanes'))
        hwp = verb(hw, 'prep', 'alpha=T-0001', *hw_pin, '--stagger', '0')
        try:
            hwd = dispatch_of(hwp.stdout, 'T-0001')
        except ValueError:
            hwd = {}
        hw_rel = os.path.relpath(hwd.get('result') or str(hw), str(hw.resolve()))
        expect(f'case 30b host worktree: the brief asks for no commit and names the worktree copy {hw_rel} of the Report file, '
               f'got {hwd.get("prompt")!r}',
               'never run git add or git commit' in hwd.get('prompt', '') and 'commit early' not in hwd.get('prompt', '')
               and f'write the report to {hw_rel} under your worktree root' in hwd.get('prompt', ''))
        # case 30c (T-0759): the host-lane brief names one worktree-relative report path in the Report file line, the end line
        # and the write instruction, and no main-checkout path, so a solo never ends naming a path that does not exist
        hw_abs = hwd.get('result') or ''
        hw_prompt = hwd.get('prompt', '')
        expect(f'case 30c host brief: the Report file line and the end line name the worktree-relative {hw_rel} and the prompt holds '
               f'no main-checkout path {hw_abs!r}, got {hw_prompt!r}',
               os.path.isabs(hw_abs) and not os.path.isabs(hw_rel) and hw_abs not in hw_prompt
               and f'\nReport file: {hw_rel} (before you end' in hw_prompt
               and f'\nEnd with one line: `solo <status> {hw_rel}`' in hw_prompt
               and f'write the report to {hw_rel} under your worktree root' in hw_prompt)
        hagent = hw / '.claude' / 'worktrees' / 'agent-y'
        sh(hw, 'worktree', 'add', '-q', '-b', 'worktree-agent-y', str(hagent), 'main')
        (hagent / 'y.txt').write_text('y\n', encoding='utf-8')  # the solo's change, left uncommitted
        (hagent / 'scratch-note.txt').write_text('junk\n', encoding='utf-8')  # T-0773: a stray file land commits, and names
        (hagent / 'node_modules').symlink_to(hw)  # T-0773: a node_modules symlink, which .gitignore's `node_modules/` misses
        (hagent / hw_rel).parent.mkdir(parents=True, exist_ok=True)
        (hagent / hw_rel).write_text('solo report T-0740\n', encoding='utf-8')  # its report at the worktree copy
        hwrec = subprocess.run([sys.executable, str(SCRIPTS / 'dispatch.py'), 'record', '--agent-id', 'y',
                                str(pathlib.Path(hwd.get('result') or hw).with_suffix('.dispatch.json'))],
                               cwd=str(hw), env=gate_env(), capture_output=True, text=True, timeout=120)
        hres = pathlib.Path(hwd.get('result') or hw / 'none')
        # case 30d (T-0779): the host sandbox refuses git and any Bash command with a quoted argument, so the brief tells the solo to
        # report such a criterion as `not run (host sandbox)` with the exact command, not to rewrite it or skip it silently
        expect(f'case 30d host brief: it names the sandbox limits and the `not run (host sandbox)` report line, got {hw_prompt!r}',
               'quoted argument' in hw_prompt and '`<exact command> not run (host sandbox)`' in hw_prompt
               and 'never rewrite it' in hw_prompt)
        expect(f'case 30b host worktree: dispatch.py record --agent-id y takes the report from the worktree copy, got '
               f'rc={hwrec.returncode} out={hwrec.stdout[-400:]!r} err={hwrec.stderr[-400:]!r}',
               hwrec.returncode == 0 and hres.is_file() and hres.read_text() == 'solo report T-0740\n')
        hres.unlink(missing_ok=True)  # land carries the worktree copy into main without the record
        # T-0763: record --agent-id rebinds the provisional record to agent-y; land, started on a later main, rewrites nothing
        hw_host = tmp / 'host-dirty.wt' / 'host'
        hw_rec = json.loads((hw_host / 'agent-y.lane.json').read_text()) if (hw_host / 'agent-y.lane.json').is_file() else {}
        (hw / 'later.txt').write_text('later\n', encoding='utf-8')
        sh(hw, 'add', 'later.txt')
        sh(hw, 'commit', '-q', '-m', 'main moves on before the land')
        hwl = verb(hw, 'land', 'worktree-agent-y', '--ticket', 'T-0001', *hw_pin, '--base', 'main', '--gate', 'test -e y.txt')
        hw_after = json.loads((hw_host / 'agent-y.lane.json').read_text()) if (hw_host / 'agent-y.lane.json').is_file() else {}
        expect(f'case 30b host worktree (T-0763): record --agent-id y rebinds T-0001-solo.lane.json to agent-y.lane.json, and '
               f'the land from a later main keeps its base_sha and prints no second rebound line, got record out='
               f'{hwrec.stdout[-300:]!r} before={hw_rec} after={hw_after} land out={hwl.stdout[-400:]!r}',
               '/host/agent-y.lane.json (rebound from T-0001-solo.lane.json)' in hwrec.stdout
               and hw_rec.get('base_sha') and hw_after.get('base_sha') == hw_rec.get('base_sha')
               and hw_rec.get('base_sha') != sh(hw, 'rev-parse', 'main').stdout.strip()
               and not (hw_host / 'T-0001-solo.lane.json').exists() and 'rebound from' not in hwl.stdout)
        hw_subj = sh(hw, 'log', '-1', '--format=%s', 'worktree-agent-y').stdout.strip()
        expect(f'case 30b host worktree: land commits the uncommitted host lane as `T-0001: Ticket t1`, merges it, and '
               f'carries the report into main, got rc={hwl.returncode} subject={hw_subj!r} out={hwl.stdout[-600:]!r} '
               f'err={hwl.stderr[-300:]!r}',
               hwl.returncode == 0 and hw_subj == 'T-0001: Ticket t1' and 'merged' in hwl.stdout
               and hres.is_file() and hres.read_text() == 'solo report T-0740\n')
        hw_tree = sh(hw, 'ls-tree', '-r', '--name-only', 'worktree-agent-y').stdout.split()
        hw_line = next((ln for ln in hwl.stdout.splitlines() if 'land: committing untracked: ' in ln), '')
        expect(f'case 30b host worktree (T-0773): the land commit holds y.txt but no node_modules symlink, and land names the '
               f'untracked files it commits, got tree={hw_tree} out={hwl.stdout[-600:]!r}',
               'y.txt' in hw_tree and 'node_modules' not in hw_tree and 'scratch-note.txt' in hw_line
               and 'node_modules' not in hw_line)

    @cases(9)
    def case_32():
        # case 32 (T-0452): a full lane tree made with prep's printed lanes.py open line closes after its last ticket lands
        fl = tmp / 'full-lane'
        sized_repo(fl, ['L3', 'L3'], {'.gitignore': gi})
        fl_lanes = tmp / 'full-lane-lanes'
        fl_pin = ('--integration', 'fanout/f', '--lanes-dir', str(fl_lanes))
        fpp = verb(fl, 'prep', 'alpha=T-0001,T-0002', '--lane', 'full', *fl_pin, '--stagger', '0')
        tree_cmd = next((ln.strip()[len('tree: '):] for ln in fpp.stdout.splitlines() if ln.strip().startswith('tree: ')), '')
        fop = subprocess.run(['bash', '-c', tree_cmd], cwd=str(fl), env=ENV, capture_output=True, text=True) if tree_cmd else None
        ftree = fl_lanes / 'alpha'
        frec = json.loads((ftree / '.lane.json').read_text()) if (ftree / '.lane.json').is_file() else {}
        expect(f'case 32 full lane close: the printed tree line opens the lane through lanes.py (kind fanout, both tickets, '
               f'branch fanout/f-alpha), got {tree_cmd!r} rc={fop and fop.returncode} {fop and fop.stdout!r} '
               f'{fop and fop.stderr!r} rec={frec}',
               fop is not None and fop.returncode == 0 and frec.get('kind') == 'fanout'
               and frec.get('tickets') == ['T-0001', 'T-0002'] and frec.get('branch') == 'fanout/f-alpha')

        def full_commit(tid, slug_, fname):
            if not ftree.is_dir():
                return
            (ftree / fname).write_text(f'{tid}\n', encoding='utf-8')
            (ftree / '.sdlc' / slug_ / 'filer-L1.md').write_text('## Warnings\nNone\n\n## Follow-ups\nNone\n', encoding='utf-8')
            sh(ftree, 'add', '-A')
            sh(ftree, 'commit', '-q', '-m', f'{tid}: Ticket {slug_}')
        full_commit('T-0001', 't1', 'f1.txt')
        fl1 = verb(fl, 'land', 'fanout/f-alpha', '--ticket', 'T-0001', *fl_pin, '--base', 'main', '--gate', 'true')
        expect(f'case 32 full lane close control: after the first of its two tickets lands the tree and branch stay, got '
               f'rc={fl1.returncode} out={fl1.stdout[-600:]!r} err={fl1.stderr[-300:]!r}',
               fl1.returncode == 0 and ftree.is_dir()
               and sh(fl, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/f-alpha').returncode == 0
               and not archived(fl, 'fanout/f-alpha'))
        full_commit('T-0002', 't2', 'f2.txt')
        ftip = sh(fl, 'rev-parse', 'fanout/f-alpha').stdout.strip()
        fl2 = verb(fl, 'land', 'fanout/f-alpha', '--ticket', 'T-0002', *fl_pin, '--base', 'main', '--gate', 'true')
        faref = archived(fl, 'fanout/f-alpha')
        expect(f'case 32 full lane close: after its last ticket lands the tree is gone, refs/archive/<UTC date>/fanout/f-alpha '
               f'({faref!r}) is at its tip and the branch is deleted, got rc={fl2.returncode} out={fl2.stdout[-600:]!r} '
               f'err={fl2.stderr[-300:]!r}',
               fl2.returncode == 0 and not ftree.exists() and 'closed alpha (ancestor)' in fl2.stdout.splitlines()
               and sh(fl, 'rev-parse', '--verify', '-q', 'refs/heads/fanout/f-alpha').returncode != 0
               and faref and sh(fl, 'rev-parse', f'{faref}^{{commit}}').stdout.strip() == ftip)
        # T-0713: open recorded the lane in main (no integration tree yet), so the close clears it on fanout/f, commits it
        # there, and leaves main clean and fast-forwardable
        fl_status = sh(fl, 'status', '--porcelain').stdout
        fl_clear = sh(fl, 'log', '-1', '--format=%s', 'fanout/f').stdout.strip()
        expect(f'case 32 T-0713: the land that closes the lane leaves main clean and commits the cleared record on '
               f'fanout/f, got status={fl_status!r} last commit={fl_clear!r}',
               not fl_status and 'branch: fanout/f-alpha' in (fl / '.sdlc' / 't1' / 'handoff.md').read_text()
               and fl_clear == 'T-0001, T-0002: clear lane record alpha'
               and 'branch:' not in sh(fl, 'show', 'fanout/f:.sdlc/t1/handoff.md').stdout)

    @cases(9)
    def case_32b():
        # case 32b (T-0721, issue #56): one commit per ticket on a two-ticket lane, then land A, then land B. The first
        # merge carries B's commit too, so the second land closes B naming that merge, not `no changes` with B open.
        cl = tmp / 'carried-lane'
        sized_repo(cl, ['L3', 'L3'], {'.gitignore': gi})
        cl_lanes = tmp / 'carried-lane-lanes'
        cl_pin = ('--integration', 'fanout/c', '--lanes-dir', str(cl_lanes), '--base', 'main', '--gate', 'true')
        cpp = verb(cl, 'prep', 'alpha=T-0001,T-0002', '--lane', 'full', *cl_pin[:4], '--stagger', '0')
        ctree_cmd = next((ln.strip()[len('tree: '):] for ln in cpp.stdout.splitlines() if ln.strip().startswith('tree: ')), '')
        cop = subprocess.run(['bash', '-c', ctree_cmd], cwd=str(cl), env=ENV, capture_output=True, text=True) if ctree_cmd else None
        ctree = cl_lanes / 'alpha'
        if ctree.is_dir():
            for tid, fname in (('T-0001', 'c1.txt'), ('T-0002', 'c2.txt')):
                (ctree / fname).write_text(f'{tid}\n', encoding='utf-8')
                sh(ctree, 'add', '-A')
                sh(ctree, 'commit', '-q', '-m', f'{tid}: Ticket')
        cl1 = verb(cl, 'land', 'fanout/c-alpha', '--ticket', 'T-0001', *cl_pin)
        cmerge = sh(cl, 'log', '-1', '--merges', '--format=%h', '--abbrev=7', 'fanout/c').stdout.strip()
        cl2 = verb(cl, 'land', 'fanout/c-alpha', '--ticket', 'T-0002', *cl_pin)
        c2 = sh(cl, 'show', 'fanout/c:.sdlc/t2/handoff.md').stdout
        expect(f'case 32b carried: after land A, land B closes B naming merge {cmerge} and closes the lane, got '
               f'open rc={cop and cop.returncode} land A rc={cl1.returncode} land B rc={cl2.returncode} '
               f'out={cl2.stdout[-700:]!r} err={cl2.stderr[-300:]!r} t2={c2[-500:]!r}',
               cop is not None and cop.returncode == 0 and cl1.returncode == 0 and cl2.returncode == 0
               and bool(cmerge) and 'status: done' in c2 and f'commits carried by merge {cmerge}' in c2
               and 'no changes' not in cl2.stdout and 'closed alpha (ancestor)' in cl2.stdout.splitlines())

    @cases(6)
    def case_32c():
        # case 32c (T-0737): two tickets in one lane, only A committed. Landing B stays `no changes` and B stays open: the
        # carried merge brought no commit whose subject names B.
        cn = tmp / 'carried-none'
        sized_repo(cn, ['L3', 'L3'], {'.gitignore': gi})
        cn_lanes = tmp / 'carried-none-lanes'
        cn_pin = ('--integration', 'fanout/n', '--lanes-dir', str(cn_lanes), '--base', 'main', '--gate', 'true')
        cnp = verb(cn, 'prep', 'alpha=T-0001,T-0002', '--lane', 'full', *cn_pin[:4], '--stagger', '0')
        cntree_cmd = next((ln.strip()[len('tree: '):] for ln in cnp.stdout.splitlines() if ln.strip().startswith('tree: ')), '')
        cnop = subprocess.run(['bash', '-c', cntree_cmd], cwd=str(cn), env=ENV, capture_output=True, text=True) if cntree_cmd else None
        cntree = cn_lanes / 'alpha'
        if cntree.is_dir():
            (cntree / 'n1.txt').write_text('T-0001\n', encoding='utf-8')
            sh(cntree, 'add', '-A')
            sh(cntree, 'commit', '-q', '-m', 'T-0001: Ticket')
        cn1 = verb(cn, 'land', 'fanout/n-alpha', '--ticket', 'T-0001', *cn_pin)
        cn2 = verb(cn, 'land', 'fanout/n-alpha', '--ticket', 'T-0002', *cn_pin)
        cn_t2 = sh(cn, 'show', 'fanout/n:.sdlc/t2/handoff.md').stdout
        expect(f'case 32c carried none: land A merges, land B stays `no changes` and T-0002 stays open, got '
               f'open rc={cnop and cnop.returncode} land A rc={cn1.returncode} land B rc={cn2.returncode} '
               f'out={cn2.stdout[-700:]!r} err={cn2.stderr[-300:]!r} t2={cn_t2[-300:]!r}',
               cnop is not None and cnop.returncode == 0 and cn1.returncode == 0 and cn2.returncode == 1
               and 'no changes' in cn2.stdout and 'commits carried by merge' not in cn2.stdout
               and 'status: done' not in cn_t2)
