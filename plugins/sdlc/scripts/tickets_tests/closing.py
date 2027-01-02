import datetime
import os
import re
import shutil
import subprocess
from tickets import (Fail, GIT_ENV_DROP, bullets, cmd_new, config_numbered, follow_digest, follow_up_title, load,
                     parse_skip)


def selftest(both, case, config, edit, expect, run, snap, tree):
    # ---- close: each case in its own copy of base; alpha (T-0001) is the ticket being closed ----
    def filer(name, warnings, follow, mtime=None, slug='alpha'):
        def put(root):
            p = root / slug / name
            p.write_text(f'## Warnings\n{warnings}\n\n## PR title\nx\n\n## Follow-ups\n{follow}\n', encoding='utf-8')
            if mtime is not None:
                os.utime(p, (mtime, mtime))
        return put

    def fresh(root, before):
        return {s: m for s, m in load(root) if s not in before}

    def status(root, slug='alpha'):
        return dict(load(root)).get(slug, {}).get('status')

    def close_one(root, i, slug='alpha', force=False, **kw):
        """The capped path: a dry run for the digest, then close --ticket i --expect <digest>."""
        rc, out, _ = run(root, 'close', (slug, force), dry_run=True, **kw)
        token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else 'none'
        return run(root, 'close', (slug, force), ticket=i, expect=token, **kw)

    def notes(root):
        p = root / 'notes.md'
        return p.read_text(encoding='utf-8') if p.is_file() else None

    notes_head = '# Notes\n\n`tickets.py close` appends follow-ups that did not become tickets.\n'
    today = datetime.date.today().isoformat()

    long_item = ('Split the runner into a preflight module and an exec module so the Fable swap can be '
                 'tested on its own')
    short_first_sentence_item = ('Optional id and status columns in board.py. T-0001 listed this as '
                                  'optional, and the plan left it out of scope.')
    underscore_item = '`follow_up_title` in tickets.py returns a mangled title with underscores stripped'
    good = filer('filer-L1.md', 'None', f'- Quote the `--root` flag in the docs\n'
                 f'- {long_item[:60]}\n  {long_item[60:]}\n'
                 f'- {short_first_sentence_item}\n'
                 f'- {underscore_item}')

    def with_body_status(root):
        with (root / 'alpha' / 'handoff.md').open('a', encoding='utf-8') as f:
            f.write('\nstatus: this body line is not front matter\n')

    # (a) Warnings None, four untagged bullets (so each counts as decide; one has a backtick, one is over
    # 70 chars wrapped onto a continuation line): close --ticket i files only item i and appends the other
    # three to notes.md as `- decide: <text>`; across i = 1..4 every title is checked
    made, ctx = {}, ''
    for i in range(1, 5):
        root = case(both(good, with_body_status))
        before_h = (root / 'alpha' / 'handoff.md').read_bytes()
        rc, out, err = close_one(root, i)
        one = fresh(root, {'alpha', 'beta'})
        nt = notes(root) or ''
        expect(f'(a) close --ticket {i}: one ticket, three notes: rc={rc} out={out!r} err={err!r} '
               f'made={sorted(one)} notes={nt!r}',
               rc == 0 and len(one) == 1
               and out == f'T-0001 done; follow-up ticket: {next(iter(one), "")}; 3 follow-up(s) appended to notes.md'
               and nt.startswith(notes_head) and nt.count('\n- decide: ') == 3)
        made.update(one)
        ctx += ''.join((root / s / 'handoff.md').read_text(encoding='utf-8') for s in one)
        if i == 1:
            expect('(a) parent done, rest byte-identical, body status line untouched',
                   (root / 'alpha' / 'handoff.md').read_bytes().startswith(
                       before_h.replace(b'status: proposed', b'status: done', 1) + b'\n## Outcome\n\n')
                   and b'status: this body line is not front matter' in before_h)
            rc, out, err = run(root, 'check')
            expect(f'(a) check passes after close: rc={rc} {err}', rc == 0 and 'ok: 3 tickets' in out)
    expect(f'(a) four idea/proposed tickets from T-0001, one per close, got {made}', len(made) == 4 and all(
        m.get('type') == 'idea' and m.get('status') == 'proposed' and m.get('from') == 'T-0001'
        for m in made.values()))
    titles = sorted(m.get('title', '') for m in made.values())
    expect(f'(a) titles clean and <= 70 chars: {titles}',
           all(len(t) <= 70 and '`' not in t for t in titles) and 'Quote the --root flag in the docs' in titles)
    expect(f'(a) short-first-sentence bullet title is the sentence without its final period: {titles}',
           'Optional id and status columns in board.py' in titles)
    expect(f'(a) underscore inside a word survives cleanup (not mangled to followuptitle): {titles}',
           any('follow_up_title' in t for t in titles) and not any('followuptitle' in t for t in titles))
    empty_first_sentence_title = follow_up_title('. ' + 'x' * 80)
    expect(f'(a) empty first sentence falls through to whole-word cut: {empty_first_sentence_title!r}',
           bool(empty_first_sentence_title) and not empty_first_sentence_title.startswith('.'))
    long_title = next((t for t in titles if t.endswith('...')), None)
    expect(f'(a) long_item title ends with ...: {titles}', long_title is not None)
    prefix = (long_title or '')[:-3]
    expect(f'(a) long_item title is a whole-word prefix of long_item, no trailing space/punct before ...: '
           f'{long_title!r}',
           long_item.startswith(prefix) and len(long_item) > len(prefix)
           and long_item[len(prefix)] == ' ' and prefix == prefix.rstrip()
           and (not prefix or prefix[-1] not in ',;:.-'))
    expect('(a) context names the source and keeps the joined continuation line',
           'Follow-up from T-0001 (alpha/filer-L1.md):' in ctx and long_item in ctx)
    # (a) plain close of the same filer: no ticket, all four bullets in notes.md under one dated block
    root = case(good)
    rc, out, err = run(root, 'close', ('alpha',))
    nt = notes(root) or ''
    expect(f'(a) plain close files no ticket and appends all four: rc={rc} out={out!r} err={err!r} notes={nt!r}',
           rc == 0 and not fresh(root, {'alpha', 'beta'}) and status(root) == 'done'
           and out == 'T-0001 done; follow-up ticket: none; 4 follow-up(s) appended to notes.md'
           and nt.startswith(notes_head + f'\n## T-0001: Alpha | one ({today})\n\n- decide: Quote the `--root`')
           and nt.count('\n- decide: ') == 4 and long_item in nt and run(root, 'check')[0] == 0)

    # (b) Warnings open, no --force: refuses and writes nothing
    warned = filer('filer-L1.md', 'step-2 verifier fail', '- Add retry to fetch')
    root = case(warned)
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(b) open warnings refuse, name --force and the warning: rc={rc} {err!r}',
           rc == 1 and '--force' in err and 'step-2 verifier fail' in err)
    expect('(b) refusal wrote nothing (handoff, ticket count, roadmap)', snap(root) == before
           and len(load(root)) == 2 and status(root) == 'proposed')
    expect(f'(b) refusal names --ack-warnings before --force: {err!r}',
           '--ack-warnings "<why>"' in err and err.find('--ack-warnings') < err.find('--force'))

    # (c) the same with --force closes: plain files no ticket and notes the item; --ticket 1 files it
    root = case(warned)
    rc, out, err = run(root, 'close', ('alpha', True))
    expect(f'(c) --force closes: rc={rc} {err!r}', rc == 0 and status(root) == 'done'
           and not fresh(root, {'alpha', 'beta'}) and '- decide: Add retry to fetch\n' in (notes(root) or ''))
    root = case(warned)
    rc, out, err = close_one(root, 1, force=True)
    expect(f'(c) --force --ticket 1 files the one follow-up: rc={rc} {out!r} {err!r}', rc == 0
           and status(root) == 'done' and sorted(fresh(root, {'alpha', 'beta'})) == ['add-retry-to-fetch']
           and notes(root) is None)

    # (d) Follow-ups None: no tickets, parent done
    root = case(filer('filer-L1.md', 'None.', 'None'))
    rc, out, err = run(root, 'close', ('alpha',))
    expect(f'(d) follow-ups None: rc={rc} {out!r} {err!r}', rc == 0 and '0 follow-up' in out
           and not fresh(root, {'alpha', 'beta'}) and status(root) == 'done' and run(root, 'check')[0] == 0)

    # (e) no filer file: refuses, names /file
    root = case(lambda r: None)
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(e) no filer file refuses: rc={rc} {err!r}', rc == 1 and '/file' in err and snap(root) == before)

    # (f) prose follow-ups with no bullet: refuses, writes nothing
    root = case(filer('filer-L1.md', 'None', 'We should add retry to fetch and document the flag.'))
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(f) prose follow-ups refuse: rc={rc} {err!r}', rc == 1 and snap(root) == before)

    # (g) a second close on a done ticket: refuses, no duplicate tickets
    root = case(good)
    run(root, 'close', ('alpha',))
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha', True))
    expect(f'(g) second close refuses: rc={rc} {err!r}', rc == 1 and 'already closed' in err and snap(root) == before)

    # (h) the newest filer file is picked by recorded run order in runs.jsonl, never by file time
    def runs(*names):
        def put(root):
            (root / 'alpha' / 'runs.jsonl').write_text(''.join(
                f'{{"role": "filer", "level": "{n[6:8]}", "file": "{n}"}}\n' for n in names), encoding='utf-8')
        return put

    bad = 'step-1 verifier fail'
    root = case(both(both(filer('filer-L2.md', bad, 'None', mtime=1_000_000),
                          filer('filer-L1.md', 'None', 'None', mtime=1_000_000)),
                     runs('filer-L2.md', 'filer-L1.md')))
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(h) equal mtimes: runs.jsonl picks the lower-named filer recorded last: rc={rc} {err!r}',
           rc == 0 and status(root) == 'done')
    root = case(both(both(filer('filer-L2.md', bad, 'None', mtime=2_000_000),
                          filer('filer-L1.md', 'None', 'None', mtime=1_000_000)),
                     runs('filer-L2.md', 'filer-L1.md')))
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(h) inverse mtimes: runs.jsonl still decides: rc={rc} {err!r}', rc == 0 and status(root) == 'done')
    # no records: name (level) order, filer-L2.md beats a newer filer-L1.md
    root = case(both(filer('filer-L1.md', bad, 'None', mtime=2_000_000),
                     filer('filer-L2.md', 'None', 'None', mtime=1_000_000)))
    rc, _, err = run(root, 'close', ('alpha',))
    expect(f'(h) no runs.jsonl: name order decides, not mtime: rc={rc} {err!r}', rc == 0 and status(root) == 'done')

    # (i) numbered close: each follow-up folder is NNNN-<slug> with its own id; alpha keeps its name
    numbered_follow = filer('filer-L1.md', 'None', '- Add retry to fetch\n- Add retry to fetch\n'
                            '- 0042 fix the parser')
    for label, mutate, kw in (('flag', numbered_follow, {'numbered': True}),
                              ('config', both(numbered_follow, config('ticket_folders: numbered\n')), {})):
        root = case(mutate)
        rc, out, err = close_one(root, 3, **kw)
        made = fresh(root, {'alpha', 'beta'})
        ok = all(re.match(r'\d{4}-', s) and s[:4] == m.get('id', '')[2:] for s, m in made.items())
        expect(f'(i) numbered close --ticket 3 ({label}): rc={rc} {err!r} made={sorted(made)}',
               rc == 0 and len(made) == 1 and ok and status(root) == 'done'
               and sorted(made) == ['0003-fix-the-parser'] and run(root, 'check')[0] == 0
               and (notes(root) or '').count('- decide: Add retry to fetch\n') == 2)
    # (i) a clash on the final numbered name appends -2
    root = case(both(filer('filer-L1.md', 'None', '- Add retry to fetch'),
                     lambda r: (r / '0003-add-retry-to-fetch').mkdir()))
    rc, out, err = close_one(root, 1, numbered=True)
    expect(f'(i) numbered clash appends -2: rc={rc} {err!r} {out!r}',
           rc == 0 and (root / '0003-add-retry-to-fetch-2' / 'handoff.md').is_file())
    # (i) negative control: no flag, no config -> bare-slug follow-ups
    root = case(numbered_follow)
    rc, out, err = close_one(root, 3)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(i) plain close keeps bare slugs: rc={rc} {sorted(made)}',
           rc == 0 and sorted(made) == ['0042-fix-the-parser'])
    expect(f'(i) plain close writes no config: tree={tree(root)}', not (root / 'config').exists())
    # (j) close --numbered persists `ticket_folders: numbered`, like new --numbered; a refusal writes none
    root = case(numbered_follow)
    rc, out, err = run(root, 'close', ('alpha',), numbered=True)
    expect(f'(j) close --numbered writes config with the numbered line: rc={rc} {err!r} tree={tree(root)}',
           rc == 0 and (root / 'config').is_file() and config_numbered(root))
    root = case(filer('filer-L1.md', 'step-1 verifier fail', '- Add retry to fetch'))
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), numbered=True)
    expect(f'(j) refused close --numbered writes no config: rc={rc} {err!r}',
           rc == 1 and not (root / 'config').exists() and snap(root) == before)

    # (k) --reason closes with no filer file: done, an ## Outcome with verdict closed by reason, check passes
    root = case(lambda r: None)
    rc, out, err = run(root, 'close', ('alpha',), reason='done by T-0002')
    text = (root / 'alpha' / 'handoff.md').read_text(encoding='utf-8')
    expect(f'(k) --reason closes without a filer: rc={rc} {err!r} {out!r}',
           rc == 0 and status(root) == 'done' and 'reason' in out
           and f'## Outcome\n\n{datetime.date.today().isoformat()} · lane: full L2 · verdict: closed by reason '
               f'(done by T-0002) · verifier: none · base: none\n- Changed: see commits\n- Commits: none\n' in text
           and run(root, 'check')[0] == 0)
    # (k2) T-0453: a close prints one `lane still open` line per plugin lane that lists the ticket; the exit code is unchanged
    if shutil.which('git') is None:
        print('tickets selftest: git not found; skipping the (k2) lane-report cases')
    else:
        import lanes
        lenv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        lenv.update(GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')

        def lgit(cwd, *args):
            p = subprocess.run(['git', '-C', str(cwd), *args], env=lenv, capture_output=True, text=True)
            if p.returncode:
                raise AssertionError(f'selftest git fixture failed: git {" ".join(args)}: {p.stderr.strip()}')

        def lane_repo(claim=True):
            root = case(lambda r: None)
            if claim:
                edit(root, 'alpha', r'^status:.*$', 'status: claimed\nclaimed_by: codex 2026-10-11')
            (root.parent / '.gitignore').write_text('.sdlc/\n.worktrees/\n', encoding='utf-8')
            lgit(root.parent, 'init', '-q', '-b', 'main')
            lgit(root.parent, 'add', '-A')
            lgit(root.parent, 'commit', '-q', '-m', 'init')
            return root

        saved_env = {k: os.environ.get(k) for k in lenv if k.startswith('GIT_')}
        os.environ.update({k: v for k, v in lenv.items() if k.startswith('GIT_AUTHOR') or k.startswith('GIT_COMMITTER')})
        try:
            root = lane_repo()
            opened = lanes.open_lane('alpha', tickets=['T-0001'], cwd=root.parent)
            rc, out, err = run(root, 'close', ('alpha',), reason='done by lane')
            rows = [ln for ln in out.splitlines() if ln.startswith('lane still open: ')]
            expect(f'(k2) a close prints one lane still open line for the lane that lists the ticket: rc={rc} {err!r} {out!r} {opened["message"]!r}',
                   opened['rc'] == 0 and rc == 0 and status(root) == 'done' and len(rows) == 1
                   and str(opened['path']) in rows[0] and '(branch lane/T-0001-alpha, ' in rows[0])
            # negative control: a ticket no lane lists reports nothing
            root = lane_repo()
            lanes.open_lane('alpha', tickets=['T-0001'], cwd=root.parent)
            rc, out, err = run(root, 'close', ('beta',), reason='unrelated')
            expect(f'(k2) closing a ticket no lane lists prints no lane line: rc={rc} {err!r} {out!r}',
                   rc == 0 and 'lane still open' not in out)
            # not a git repo: the close still succeeds and prints no lane line
            root = case(lambda r: None)
            rc, out, err = run(root, 'close', ('alpha',), reason='no repo')
            expect(f'(k2) a root outside any repo closes with no lane line: rc={rc} {err!r} {out!r}',
                   rc == 0 and 'lane still open' not in out)
            # (k3) T-0579: a --reason claiming the work is on main or landed needs a sha that is an ancestor of main
            root = case(lambda r: None)
            rc, out, err = run(root, 'close', ('alpha',), reason='landed on main')
            expect(f'(k3) no repo, landed claim with no sha refuses: rc={rc} {err!r}',
                   rc == 1 and 'names no commit sha' in err and status(root) != 'done')
            root = lane_repo(claim=False)
            lgit(root.parent, 'checkout', '-q', '-b', 'side')
            (root.parent / 'side.txt').write_text('x\n', encoding='utf-8')
            lgit(root.parent, 'add', '-A')
            lgit(root.parent, 'commit', '-q', '-m', 'side')
            off = subprocess.run(['git', '-C', str(root.parent), 'rev-parse', '--short=10', 'HEAD'], env=lenv,
                                 capture_output=True, text=True).stdout.strip()
            lgit(root.parent, 'checkout', '-q', 'main')
            on = subprocess.run(['git', '-C', str(root.parent), 'rev-parse', '--short=10', 'HEAD'], env=lenv,
                                capture_output=True, text=True).stdout.strip()
            before = snap(root)
            for why, want in (('landed on main', 'names no commit sha'), (f'Landed on main in {off}', 'not an ancestor'),
                              ('on main in 0123456789', 'not a commit')):
                rc, out, err = run(root, 'close', ('alpha',), reason=why)
                expect(f'(k3) {why!r} refuses with {want!r}: rc={rc} {err!r}',
                       rc == 1 and want in err and snap(root) == before and status(root) != 'done')
            rc, out, err = run(root, 'close', ('alpha',), reason=f'landed on main in {on}')
            expect(f'(k3) an ancestor sha is accepted: rc={rc} {err!r} {out!r}', rc == 0 and status(root) == 'done')
            root = lane_repo(claim=False)
            rc, out, err = run(root, 'close', ('alpha',), reason='landed on main in 0123456789; verifier notes: ok')
            expect(f'(k3) a claim before the notes is still checked: rc={rc} {err!r}',
                   rc == 1 and 'not a commit' in err and status(root) != 'done')
            # fanout's close_reason appends the verifier's notes word for word: a note saying landed is not a claim
            rc, out, err = run(root, 'close', ('alpha',),
                               reason='delivered by the solo agent (level L1); gate: full; verifier notes: '
                                      'landed: ancestor | landed on main')
            expect(f'(k3) a verifier note saying landed on main with no sha closes: rc={rc} {err!r} {out!r}',
                   rc == 0 and status(root) == 'done')
        finally:
            for k in ('GIT_AUTHOR_NAME', 'GIT_AUTHOR_EMAIL', 'GIT_COMMITTER_NAME', 'GIT_COMMITTER_EMAIL'):
                if saved_env.get(k) is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = saved_env[k]
    # (k4) T-0670: a --reason naming a lane other than the one skips.md records refuses, naming both lanes
    def lane_case(lane_line):
        def setup(r):
            (r / 'alpha' / 'skips.md').write_text(f'# Skips\n\n## Lane\n- lane: {lane_line}; point: p; reasons: r\n',
                                                  encoding='utf-8')
        return case(setup)
    for rec, why, ok in (('solo', 'delivered by the full chain lane; x', False),
                         ('solo', 'done elsewhere', True),
                         ('solo', 'delivered by the solo agent (level L1); x', True),
                         ('full', 'delivered by the solo agent (level L1); x', False),
                         ('lean', 'delivered by the solo agent (level L1); x', False),
                         ('full', 'delivered by the full chain lane; x', True)):
        root = lane_case(rec)
        before = snap(root)
        rc, out, err = run(root, 'close', ('alpha',), reason=why)
        if ok:
            expect(f'(k4) lane {rec} with reason {why!r} closes: rc={rc} {err!r}', rc == 0 and status(root) == 'done')
        else:
            other = 'solo' if rec == 'solo' else 'full'
            expect(f'(k4) lane {rec} with reason {why!r} refuses naming both lanes, writing nothing: rc={rc} {err!r}',
                   rc == 1 and 'solo' in err and 'full' in err and f'records lane {other}' in err
                   and snap(root) == before and status(root) != 'done')
    root = case(lambda r: None)
    rc, out, err = run(root, 'close', ('alpha',), reason='delivered by the full chain lane; x')
    expect(f'(k4) no lane record keeps the reason as written: rc={rc} {err!r}', rc == 0 and status(root) == 'done')
    # (l) --reason ignores a filer with open warnings and follow-ups
    root = case(filer('filer-L1.md', 'step-1 verifier fail', '- Add retry to fetch'))
    rc, out, err = run(root, 'close', ('alpha',), reason='superseded')
    expect(f'(l) --reason ignores the filer: rc={rc} {err!r}',
           rc == 0 and status(root) == 'done' and not fresh(root, {'alpha', 'beta'}))
    # (m) an empty or whitespace-only reason refuses and writes nothing
    for why in ('', '   '):
        root = case(lambda r: None)
        before = snap(root)
        rc, _, err = run(root, 'close', ('alpha',), reason=why)
        expect(f'(m) empty --reason {why!r} refuses: rc={rc} {err!r}', rc == 1 and snap(root) == before)
    # (n) --reason on a done ticket still refuses
    root = case(lambda r: None)
    run(root, 'close', ('alpha',), reason='first')
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), reason='second')
    expect(f'(n) --reason on done refuses: rc={rc} {err!r}',
           rc == 1 and 'already closed' in err and snap(root) == before)
    # (o) --force with --reason closes; --numbered with --reason persists the config
    root = case(lambda r: None)
    rc, _, err = run(root, 'close', ('alpha', True), reason='x')
    expect(f'(o) --force --reason closes: rc={rc} {err!r}', rc == 0 and status(root) == 'done')
    root = case(lambda r: None)
    rc, _, err = run(root, 'close', ('alpha',), numbered=True, reason='x')
    expect(f'(o) --numbered --reason persists config: rc={rc} {err!r}',
           rc == 0 and status(root) == 'done' and config_numbered(root))

    # (held) T-0408: a criterion the verifier holds (deferred or unmet-dependency) keeps the ticket open
    V_HEAD = '<!-- role=verifier level=L2 model=opus effort=high -->\n'

    def v_held(state, who):
        return (V_HEAD + f'## Verdict\nfail\n\n## Criteria\n- #1 ships it: {state} {who}. Evidence: not yet\n\n'
                f'## For the next attempt\n{state}: {who}\n')
    V_SETTLE = (V_HEAD + '## Verdict\npass\n\n## Criteria\n- #1 ships it: pass. Evidence: green\n\n'
                '## For the next attempt\nNone\n\n## Settles\n- ticket#1\n')

    def held_case(clause='[owner: integration]', settled=False, state='deferred', who='integration', filed=False):
        def mutate(r):
            with (r / 'alpha' / 'handoff.md').open('a', encoding='utf-8') as f:
                f.write(f'\n## Acceptance criteria\n- [ ] ships it {clause}\n')
            (r / 'alpha' / 'verifier-L2.md').write_text(v_held(state, who), encoding='utf-8')
            names = ['verifier-L2.md']
            if settled:
                (r / 'alpha' / 'verifier-L2-2.md').write_text(V_SETTLE, encoding='utf-8')
                names.append('verifier-L2-2.md')
            (r / 'alpha' / 'runs.jsonl').write_text(''.join(f'{{"file": "{n}"}}\n' for n in names), encoding='utf-8')
            if filed:
                filer('filer-L1.md', 'None', 'None')(r)
        return mutate
    # a hold that is not a stage-owned deferral still refuses every close path (T-0408, T-0472)
    for what, kw0 in (('unmet-dependency', dict(clause='[needs: file:nope/x.json]', state='unmet-dependency', who='file:nope/x.json')),
                      ('deferred to a ticket owner', dict(clause='[owner: T-0099]', who='T-0099'))):
        for label, kw, args in (('--reason', {'reason': 'done elsewhere'}, ('alpha',)),
                                ('--force --reason', {'reason': 'done elsewhere'}, ('alpha', True)),
                                ('the filer path', {}, ('alpha',))):
            root = case(held_case(filed=label == 'the filer path', **kw0))
            before = snap(root)
            rc, _, err = run(root, 'close', args, **kw)
            expect(f'(held) close via {label} refuses {what} and writes nothing: rc={rc} {err!r}',
                   rc == 1 and f"criteria still held: ticket#1 {kw0['state'] if 'state' in kw0 else 'deferred'} {kw0['who']}" in err
                   and 'nothing written' in err and snap(root) == before and status(root) != 'done')
    # T-0472: a deferred criterion owned by a stage word closes, and the close note names the deferral
    for label, kw, args in (('--reason', {'reason': 'done elsewhere'}, ('alpha',)),
                            ('--force --reason', {'reason': 'done elsewhere'}, ('alpha', True)),
                            ('the filer path', {}, ('alpha',))):
        root = case(held_case(filed=label == 'the filer path'))
        rc, out, err = run(root, 'close', args, **kw)
        note = (root / 'alpha' / 'handoff.md').read_text(encoding='utf-8')
        expect(f'(held) close via {label} accepts a stage-owned deferral and records it: rc={rc} {err!r} {out!r}',
               rc == 0 and status(root) == 'done' and 'deferred: ticket#1 -> integration' in note
               and 'deferred: ticket#1 -> integration' in out)
    root = case(held_case(settled=True))
    rc, _, err = run(root, 'close', ('alpha',), reason='done elsewhere')
    expect(f'(held) control: the same ticket after a settling result closes: rc={rc} {err!r}',
           rc == 0 and status(root) == 'done')
    root = case(held_case(clause=''))
    rc, _, err = run(root, 'close', ('alpha',), reason='done elsewhere')
    expect(f'(held) control: a held line on a criterion with no clause does not block close: rc={rc} {err!r}',
           rc == 0 and status(root) == 'done')

    # (p) --dry-run lists every bullet with its index and duplicate mark, and writes nothing
    three = '- Add retry to fetch\n- Quote the docs\n- Split the runner'
    root = case(filer('filer-L1.md', 'None', '- Add retry to fetch\n- Fix #12\n- Quote the docs'))
    before = snap(root)
    rc, out, err = run(root, 'close', ('alpha',), numbered=True, dry_run=True)
    lines = out.splitlines()
    expect(f'(p) dry run lists 1 to 3, marks Fix #12 as a duplicate of beta, writes nothing: rc={rc} '
           f'out={out!r} err={err!r} tree={tree(root)}',
           rc == 0 and snap(root) == before and status(root) == 'proposed'
           and lines[:1] == ['T-0001 dry run: 3 proposed follow-up(s); nothing written']
           and [ln.split('.', 1)[0] for ln in lines[1:-1] if not ln.startswith('open ')] == ['1', '2', '3']
           and lines[-1] == 'expect ' + follow_digest(['Add retry to fetch', 'Fix #12', 'Quote the docs'])
           and lines[2].startswith('2. decide: Fix #12 ') and lines[2].endswith('duplicate of T-0002 (beta)')
           and 'duplicate' not in lines[1] + lines[3]
           and lines[1] == '1. decide: Add retry to fetch note' and lines[3] == '3. decide: Quote the docs note')
    # (p2) open tickets listed: an open ticket with its full title; not done/dropped, not the closed one
    def open_mix(r):
        filer('filer-L1.md', 'None', '- Add retry to fetch')(r)
        cmd_new(r, 'bug', 'gone', 'Gone bug')
        edit(r, 'gone', r'^status:.*$', 'status: dropped')
    root = case(open_mix)
    rc, out, err = run(root, 'close', ('alpha',), dry_run=True)
    opens = [ln for ln in out.splitlines() if ln.startswith('open ')]
    beta = next(m for x, m in load(root) if x == 'beta')
    expect(f'(p2) open tickets listed: beta with full title, not dropped gone, not alpha: rc={rc} {out!r} {err!r}',
           rc == 0 and opens == [f'open T-0002 {beta["title"]} [beta]']
           and out.splitlines()[-1].startswith('expect '))
    root = case(filer('filer-L1.md', 'step-2 verifier fail', '- Add retry to fetch'))
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), dry_run=True)
    expect(f'(p) dry run with open warnings and no --force refuses: rc={rc} {err!r}',
           rc == 1 and '--force' in err and snap(root) == before)

    # (q) --skip drops an item entirely: --skip 2 --ticket 1 files bullet 1 and notes only bullet 3
    root = case(filer('filer-L1.md', 'None', three))
    rc, out, err = run(root, 'close', ('alpha',), skip=[2], ticket=1, expect=follow_digest(bullets(three)))
    made = fresh(root, {'alpha', 'beta'})
    nt = notes(root) or ''
    expect(f'(q) --skip 2 --ticket 1 files bullet 1, notes bullet 3: rc={rc} out={out!r} err={err!r} '
           f'made={sorted(made)} notes={nt!r}',
           rc == 0 and status(root) == 'done' and len(made) == 1
           and [m.get('title') for m in made.values()] == ['Add retry to fetch']
           and [m.get('id') for m in made.values()] == ['T-0003']
           and '- decide: Split the runner\n' in nt and 'Quote the docs' not in nt
           and 'skipped by --skip: 2' in out)

    # (r) --skip out of range refuses, names the index and the count, writes nothing
    for bad, follow in ((4, three), (0, three), (1, 'None')):
        root = case(filer('filer-L1.md', 'None', follow))
        before = snap(root)
        for dry in (True, False):
            token = None if dry else follow_digest([] if follow == 'None' else bullets(follow))
            rc, _, err = run(root, 'close', ('alpha',), skip=[bad], dry_run=dry, expect=token)
            count = 0 if follow == 'None' else 3
            expect(f'(r) --skip {bad} (dry_run={dry}) with {count} bullet(s) refuses: rc={rc} {err!r}',
                   rc == 1 and f'--skip {bad} ' in err and f'has {count} item' in err and snap(root) == before)
    try:
        parse_skip('2,x')
        bad_token = None
    except Fail as e:
        bad_token = str(e)
    expect(f'(r) a non-integer --skip token is a refusal: {bad_token!r}',
           bad_token is not None and "'x'" in bad_token and parse_skip('3, 1') == [3, 1])

    # (s) a plain close skips duplicates of existing tickets (by title, by slug base) and names them
    dup_follow = filer('filer-L1.md', 'None', '- Fix #12\n- Beta\n- Add retry to fetch')
    root = case(dup_follow)
    rc, out, err = close_one(root, 3)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(s) duplicates of beta skipped on close: rc={rc} out={out!r} err={err!r} made={sorted(made)}',
           rc == 0 and sorted(made) == ['add-retry-to-fetch'] and 'skipped duplicate(s)' in out
           and out.count('T-0002 (beta)') == 2 and run(root, 'check')[0] == 0
           and notes(root) is None and '0 follow-up(s) appended to notes.md' in out)
    root = case(dup_follow)
    rc, out, err = run(root, 'close', ('alpha',))
    nt = notes(root) or ''
    expect(f'(s) plain close notes only the non-duplicate: rc={rc} out={out!r} notes={nt!r}',
           rc == 0 and not fresh(root, {'alpha', 'beta'}) and out.count('T-0002 (beta)') == 2
           and nt.endswith('\n- decide: Add retry to fetch\n') and 'Fix #12' not in nt and 'Beta' not in nt)

    # (s3) T-0675: a leading file path is not the finding; a bullet on the same file as a filed ticket is
    # noted, while the same bullet again is still a duplicate
    root = case(filer('filer-L1.md', 'None', '- pkg/a/b/c.ts: x is wrong'))
    rc, out, err = run(root, 'close', ('alpha',), ticket=1, expect=follow_digest(['pkg/a/b/c.ts: x is wrong']))
    filer('filer-L1.md', 'None', '- pkg/a/b/c.ts: y is unrelated\n- pkg/a/b/c.ts: x is wrong', slug='beta')(root)
    rc2, out2, err2 = run(root, 'close', ('beta',), dry_run=True)
    l2 = out2.splitlines()
    expect(f'(s3) a path-led bullet is a duplicate only of the same finding: rc={rc} {err!r} rc2={rc2} out={out2!r} '
           f'{err2!r}', rc == 0 and rc2 == 0 and any(x.startswith('1. decide: pkg/a/b/c.ts: y is unrelated ')
           and x.endswith(' note') for x in l2)
           and any(x.startswith('2. decide: pkg/a/b/c.ts: x is wrong ') and 'duplicate of T-0003' in x for x in l2))
    rc3, out3, err3 = run(root, 'close', ('beta',))
    expect(f'(s3) the unrelated path-led bullet reaches notes.md: rc={rc3} {err3!r} {out3!r}',
           rc3 == 0 and '- decide: pkg/a/b/c.ts: y is unrelated\n' in (notes(root) or ''))

    # (s4) T-0977: `Node.js` is a word, not a path, so it stays in the slug key: a bullet that shares the first
    # five words of a filed ticket (Node.js included) is a duplicate of it
    root = case(filer('filer-L1.md', 'None', '- Node.js drops support for old v8'))
    rc, out, err = run(root, 'close', ('alpha',), ticket=1, expect=follow_digest(['Node.js drops support for old v8']))
    filer('filer-L1.md', 'None', '- Node.js drops support for v18 too', slug='beta')(root)
    rc2, out2, err2 = run(root, 'close', ('beta',), dry_run=True)
    expect(f'(s4) a leading Node.js is not stripped from the slug key: rc={rc} {err!r} rc2={rc2} out={out2!r} {err2!r}',
           rc == 0 and rc2 == 0 and any(x.startswith('1. decide: Node.js drops support for v18 too ')
           and 'duplicate of T-0003' in x for x in out2.splitlines()))
    # (s5) T-0977: a path-led bullet is not a duplicate of an unrelated ticket slugged like its tail
    # (`src/x.py: beta` is not `beta`)
    root = case(filer('filer-L1.md', 'None', '- src/x.py: beta'))
    rc, out, err = run(root, 'close', ('alpha',), dry_run=True)
    expect(f'(s5) the tail of a path-led bullet does not match an unrelated slug: rc={rc} out={out!r} {err!r}',
           rc == 0 and 'duplicate' not in out and '1. decide: src/x.py: beta ' in out)

    # (s2) the ticket being closed is not a duplicate target: follow-ups that start with its own
    # title ("Alpha | one" -> "alpha one") are filed, and colliding slugs take a -2 suffix
    root = case(filer('filer-L1.md', 'None', '- Alpha one\n- Alpha one.'))
    rc, out, err = run(root, 'close', ('alpha',), dry_run=True)
    expect(f'(s2) dry run marks no bullet a duplicate of the closing ticket: rc={rc} out={out!r} err={err!r}',
           rc == 0 and 'duplicate' not in out and '1. decide: Alpha one ' in out
           and '2. decide: Alpha one. ' in out)
    rc, out, err = close_one(root, 2)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(s2) close --ticket 2 files it, notes the other: rc={rc} out={out!r} err={err!r} '
           f'made={sorted(made)}',
           rc == 0 and sorted(made) == ['alpha-one'] and 'duplicate' not in out
           and (notes(root) or '').endswith('\n- decide: Alpha one\n') and run(root, 'check')[0] == 0)
    # a folder already holding the slug (not a ticket) makes the one follow-up take -2
    root = case(both(filer('filer-L1.md', 'None', '- Alpha one'), lambda r: (r / 'alpha-one').mkdir()))
    rc, out, err = close_one(root, 1)
    expect(f'(s2) a taken slug appends -2: rc={rc} out={out!r} err={err!r}',
           rc == 0 and sorted(fresh(root, {'alpha', 'beta'})) == ['alpha-one-2'])

    # (t) --reason reads no filer, and --skip, --expect and --ticket keep their own refusals (T-0651)
    for kw, want in (({'skip': [1]}, '--skip needs --expect'), ({'expect': 'x'}, 'does not match'),
                     ({'ticket': 1}, '--ticket needs --expect')):
        root = case(filer('filer-L1.md', 'None', three))
        before = snap(root)
        rc, _, err = run(root, 'close', ('alpha',), reason='superseded', **kw)
        expect(f'(t) --reason with {kw} refuses and writes nothing: rc={rc} {err!r}',
               rc == 1 and want in err and snap(root) == before)

    # (v) --skip is tied to the dry run's list: a changed Follow-ups list refuses, unchanged closes.
    # (v4) a plain close with no --skip and no --expect needs no token; case (s) covers it too.
    root = case(filer('filer-L1.md', 'None', three))
    rc, out, _ = run(root, 'close', ('alpha',), dry_run=True)
    old = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else ''
    filer('filer-L1.md', 'None', '- Quote the docs\n- Add retry to fetch\n- Split the runner')(root)
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), skip=[2], expect=old)
    expect(f'(v1) a reordered Follow-ups list refuses stale --skip indices: rc={rc} {err!r}',
           rc == 1 and 'does not match' in err and 'filer-L1.md' in err and err.endswith('nothing written')
           and snap(root) == before and status(root) == 'proposed')
    root = case(filer('filer-L1.md', 'None', three))
    rc, out, _ = run(root, 'close', ('alpha',), dry_run=True)
    token = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else ''
    rc, out, err = run(root, 'close', ('alpha',), skip=[2], ticket=3, expect=token)
    expect(f'(v2) an unchanged list closes with --skip --ticket --expect: rc={rc} {out!r} {err!r}',
           rc == 0 and status(root) == 'done' and sorted(fresh(root, {'alpha', 'beta'})) == ['split-the-runner']
           and (notes(root) or '').endswith('\n- decide: Add retry to fetch\n'))
    # (v2) --ticket is tied to the dry run's list too: a reordered list refuses a stale --expect
    root = case(filer('filer-L1.md', 'None', three))
    rc, out, _ = run(root, 'close', ('alpha',), dry_run=True)
    old = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else ''
    filer('filer-L1.md', 'None', '- Quote the docs\n- Add retry to fetch\n- Split the runner')(root)
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), ticket=1, expect=old)
    expect(f'(v2) a reordered Follow-ups list refuses a stale --ticket: rc={rc} {err!r}',
           rc == 1 and 'does not match' in err and snap(root) == before and notes(root) is None)
    root = case(filer('filer-L1.md', 'None', three))
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), skip=[2])
    expect(f'(v3) --skip without --expect refuses: rc={rc} {err!r}',
           rc == 1 and '--expect' in err and 'nothing written' in err and snap(root) == before)
    root = case(filer('filer-L1.md', 'None', three))
    rc, out, err = run(root, 'close', ('alpha',))
    expect(f'(v4) plain close needs no token: rc={rc} {err!r}', rc == 0 and status(root) == 'done')
    tail = ' and a retry budget that callers can tune per request without touching the runner at all'
    long3 = f'- Add retry to fetch{tail}\n- Quote the docs\n- Split the runner'
    root = case(filer('filer-L1.md', 'None', long3))
    rc, out, _ = run(root, 'close', ('alpha',), dry_run=True)
    old = out.splitlines()[-1].split(' ', 1)[1] if rc == 0 else ''
    filer('filer-L1.md', 'None', long3.replace('at all', 'ever'))(root)
    before = snap(root)
    rc, _, err = run(root, 'close', ('alpha',), skip=[2], expect=old)
    expect(f'(v5) rewording past the title cut refuses: rc={rc} {err!r}',
           rc == 1 and 'does not match' in err and snap(root) == before)

    # (cap) each Follow-ups bullet carries a tag (fix-now:, decide:, note:; untagged = decide); close files at
    # most one ticket, the decide: item named by --ticket N, and appends every other item to <root>/notes.md
    two = filer('filer-L1.md', 'None', '- decide: Add retry to fetch\n- decide: Split the runner')
    root = case(two)
    rc, out, err = close_one(root, 1)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(cap) two decide: items, --ticket 1 files one ticket and notes item 2: rc={rc} out={out!r} '
           f'err={err!r} made={made} notes={notes(root)!r}',
           rc == 0 and list(made) == ['add-retry-to-fetch'] and made['add-retry-to-fetch'].get('title')
           == 'Add retry to fetch' and made['add-retry-to-fetch'].get('from') == 'T-0001'
           and notes(root) == notes_head + f'\n## T-0001: Alpha | one ({today})\n\n- decide: Split the runner\n'
           and out == 'T-0001 done; follow-up ticket: add-retry-to-fetch; 1 follow-up(s) appended to notes.md'
           and status(root) == 'done' and run(root, 'check')[0] == 0)
    h = root / 'add-retry-to-fetch' / 'handoff.md'
    ctx = h.read_text(encoding='utf-8') if h.is_file() else ''
    expect(f'(cap) the ticket context holds the text after the tag, not the tag: {ctx!r}',
           'alpha/filer-L1.md):\n\nAdd retry to fetch' in ctx and 'decide:' not in ctx)
    # (cap) a second close elsewhere appends its own dated block under the one heading
    filer('filer-L1.md', 'None', '- note: Beta also saw it', slug='beta')(root)
    rc, out, err = run(root, 'close', ('beta',))
    nt = notes(root) or ''
    expect(f'(cap) a second close appends a block, heading once: rc={rc} {err!r} notes={nt!r}',
           rc == 0 and nt.count('# Notes') == 1 and nt.endswith(
               f'- decide: Split the runner\n\n## T-0002: Fix #12 ({today})\n\n- note: Beta also saw it\n'))
    # (cap) plain close files zero tickets and appends all, untagged written as decide:
    mixed = filer('filer-L1.md', 'None', '- decide: Add retry to fetch\n- fix-now: Quote the docs\n'
                  '- note:Split the runner\n- Untagged legacy item')
    root = case(mixed)
    rc, out, err = run(root, 'close', ('alpha',))
    expect(f'(cap) plain close files zero tickets and appends all four: rc={rc} out={out!r} err={err!r} '
           f'notes={notes(root)!r}',
           rc == 0 and not fresh(root, {'alpha', 'beta'}) and status(root) == 'done'
           and out == 'T-0001 done; follow-up ticket: none; 4 follow-up(s) appended to notes.md'
           and (notes(root) or '').endswith('\n\n- decide: Add retry to fetch\n- fix-now: Quote the docs\n'
                                            '- note: Split the runner\n- decide: Untagged legacy item\n')
           and not any((root / x).exists() for x in ('add-retry-to-fetch', 'quote-the-docs',
                                                     'split-the-runner', 'untagged-legacy-item')))
    # (cap) note: items never appear as folders, with or without --ticket elsewhere
    root = case(filer('filer-L1.md', 'None', '- note: Add retry to fetch\n- decide: Split the runner\n'
                      '- note: Quote the docs'))
    rc, out, err = close_one(root, 2)
    expect(f'(cap) note: items never become folders: rc={rc} {out!r} {err!r} tree={tree(root)}',
           rc == 0 and sorted(fresh(root, {'alpha', 'beta'})) == ['split-the-runner']
           and not (root / 'add-retry-to-fetch').exists() and not (root / 'quote-the-docs').exists()
           and (notes(root) or '').endswith('\n- note: Add retry to fetch\n- note: Quote the docs\n'))
    # (cap) refusals: each writes nothing (no notes.md, status unchanged, tree snapshot equal)
    for label, follow, kw, want in (
            ('--ticket on a note: item', '- decide: Add retry to fetch\n- note: Split the runner',
             {'ticket': 2}, 'is a note: item; only a decide: item can become a ticket'),
            ('--ticket on a fix-now: item', '- decide: Add retry to fetch\n- fix-now: Split the runner',
             {'ticket': 2}, 'is a fix-now: item; only a decide: item can become a ticket'),
            ('--ticket on a duplicate', '- decide: Fix #12\n- decide: Add retry to fetch',
             {'ticket': 1}, 'already tracked by T-0002'),
            ('--ticket without --expect', '- decide: Add retry to fetch', {'ticket': 1, 'expect': None},
             '--ticket needs --expect'),
            ('--ticket inside --skip', '- decide: Add retry to fetch\n- decide: Split the runner',
             {'ticket': 1, 'skip': [1]}, 'also in --skip'),
            ('--ticket out of range', '- decide: Add retry to fetch', {'ticket': 2}, '--ticket 2 is out of range'),
            ('--ticket 0', '- decide: Add retry to fetch', {'ticket': 0}, '--ticket 0 is out of range'),
            ('dry run --ticket on a note: item', '- note: Add retry to fetch',
             {'ticket': 1, 'dry_run': True, 'expect': None}, 'is a note: item')):
        root = case(filer('filer-L1.md', 'None', follow))
        kw = {'expect': follow_digest(bullets(follow)), **kw}
        before = snap(root)
        rc, out, err = run(root, 'close', ('alpha',), **kw)
        expect(f'(cap) {label} refuses and writes nothing: rc={rc} out={out!r} err={err!r}',
               rc == 1 and want in err and err.endswith('nothing written') and notes(root) is None
               and status(root) == 'proposed' and snap(root) == before)
    # (cap) an untagged item counts as decide: and takes --ticket; its title and slug are the whole text
    root = case(filer('filer-L1.md', 'None', '- Add retry to fetch\n- note: keep'))
    rc, out, err = close_one(root, 1)
    made = fresh(root, {'alpha', 'beta'})
    expect(f'(cap) an untagged item takes --ticket as decide: rc={rc} {out!r} {err!r} made={made}',
           rc == 0 and list(made) == ['add-retry-to-fetch']
           and made['add-retry-to-fetch'].get('title') == 'Add retry to fetch'
           and (notes(root) or '').endswith('\n- note: keep\n'))
    # (cap) numbered mode names the one folder NNNN-<slug>; notes.md holds no folder path
    root = case(two)
    rc, out, err = close_one(root, 2, numbered=True)
    made = fresh(root, {'alpha', 'beta'})
    nt = notes(root) or ''
    expect(f'(cap) numbered mode names the one folder 0003-split-the-runner: rc={rc} {out!r} {err!r} '
           f'made={made} notes={nt!r}',
           rc == 0 and {x: m.get('id') for x, m in made.items()} == {'0003-split-the-runner': 'T-0003'}
           and nt.endswith('\n- decide: Add retry to fetch\n') and '/' not in nt
           and run(root, 'check')[0] == 0)
    # (cap) a dry run writes no notes.md and carries the ticket/note marks; the tag leads each line
    root = case(filer('filer-L1.md', 'None', '- decide:   Add retry to fetch\n- note: Split the runner\n'
                      '- decide: Quote the docs\n- fix-now: Fix #12'))
    before = snap(root)
    rc, out, err = run(root, 'close', ('alpha',), dry_run=True, ticket=3)
    ol = out.splitlines()
    expect(f'(cap) a dry run with --ticket 3 marks ticket and note, writes nothing: rc={rc} out={out!r} '
           f'err={err!r}',
           rc == 0 and snap(root) == before and notes(root) is None
           and ol[0] == 'T-0001 dry run: 4 proposed follow-up(s); nothing written'
           and ol[1:5] == ['1. decide: Add retry to fetch note', '2. note: Split the runner note',
                           '3. decide: Quote the docs [quote-the-docs] ticket',
                           '4. fix-now: Fix #12 [fix-12] duplicate of T-0002 (beta)']
           and ol[-1] == 'expect ' + follow_digest(['decide:   Add retry to fetch', 'note: Split the runner',
                                                    'decide: Quote the docs', 'fix-now: Fix #12']))
    # (cap) the digest covers the full bullet, tag included: retagging an item changes it
    expect('(cap) the digest changes when only a tag changes',
           follow_digest(['decide: A']) != follow_digest(['note: A']) != follow_digest(['A']))

    return close_one, filer, fresh, notes, status, three, warned
