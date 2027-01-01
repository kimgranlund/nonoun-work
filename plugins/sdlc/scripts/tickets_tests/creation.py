import os
import pathlib
import shutil
import subprocess
import tempfile
from tickets import (CONFIG_RE, ENUMS, GIT_ENV_DROP, PREFIX_RE, config_numbered, load)


def selftest(edit, expect, fill, run, tmp):
    base = pathlib.Path(tmp) / 'base' / '.sdlc'
    rc_a, out_a, err_a = run(base, 'new', ('feature', 'alpha', 'Alpha | one'))
    rc_b, out_b, err_b = run(base, 'new', ('bug', 'beta', 'Fix #12'))
    fill(base, 'alpha')
    fill(base, 'beta')
    expect(f'new alpha: rc={rc_a} {err_a}', rc_a == 0 and out_a.endswith('alpha/handoff.md'))
    expect(f'new beta: rc={rc_b} {err_b}', rc_b == 0)
    ids = {s: m.get('id') for s, m in load(base)}
    expect(f'ids T-0001 then T-0002, got {ids}', ids == {'alpha': 'T-0001', 'beta': 'T-0002'})
    expect('quoted title keeps "#"', dict(load(base)).get('beta', {}).get('title') == 'Fix #12')
    edit(base, 'alpha', r'^depends:.*$', 'depends: [T-0002]')
    rc, _, err = run(base, 'check')
    expect(f'edited depends makes roadmap stale: rc={rc} {err}', rc == 1 and 'stale' in err)
    run(base, 'roadmap')
    first = (base / 'roadmap.md').read_bytes()
    run(base, 'roadmap')
    expect('roadmap is byte-stable across runs', (base / 'roadmap.md').read_bytes() == first)
    rm = first.decode('utf-8')
    expect('T-0002 row before T-0001 row', 0 <= rm.find('| T-0002 |') < rm.find('| T-0001 |'))
    expect('"|" in title escaped', 'Alpha \\| one' in rm)
    rc, out, err = run(base, 'check')
    expect(f'clean base passes check: rc={rc} {err}',
           rc == 0 and out.splitlines()[0] == 'ok: 2 tickets, roadmap current'
           and out.splitlines()[1:] == [f"warning: {base} uses the flat layout; tickets.py migrate-layout moves it "
                                        f"to topic folders (add 'layout: flat' to {base}/config to keep it and "
                                        f"silence this)"])
    expect('no notes.md renders no Open follow-ups heading (T-0653)', '## Open follow-ups' not in rm)
    with tempfile.TemporaryDirectory() as ftmp:
        fr = pathlib.Path(ftmp) / '.sdlc'
        run(fr, 'new', ('feature', 'gamma', 'Gamma'))
        (fr / 'notes.md').write_text('# Notes\n\n## T-0001: Gamma (2026-10-20)\n\n- decide: a\n'
                                     '- decide: b -> T-0009\n- note: c\n', encoding='utf-8')
        run(fr, 'roadmap')
        frm = (fr / 'roadmap.md').read_text(encoding='utf-8')
        rc, out, err = run(fr, 'check')
        expect(f'notes.md renders only the unrouted decide: under Open follow-ups (T-0653): {frm!r}',
               frm.endswith('\n## Open follow-ups\n\n- decide: a (from T-0001: Gamma (2026-10-20))\n'))
        expect(f'check counts the unrouted follow-up (T-0653): rc={rc} {out!r} {err!r}',
               rc == 0 and f"open follow-ups: 1 unrouted in {fr / 'notes.md'}" in out.splitlines())

    before = (base / 'alpha' / 'handoff.md').read_bytes()
    rc, _, err = run(base, 'new', ('idea', 'alpha'))
    expect('new on an existing slug refuses and writes nothing',
           rc == 1 and (base / 'alpha' / 'handoff.md').read_bytes() == before)
    rc, _, err = run(base, 'new', ('epic', 'gamma'))
    expect(f'new with an unknown type lists the types: {err}',
           rc == 1 and all(t in err for t in ENUMS['type']) and not (base / 'gamma').exists())
    rc, _, err = run(base, 'new', ('idea', 'Bad_Slug'))
    expect('new with a bad slug refuses', rc == 1 and not (base / 'Bad_Slug').exists())

    n = [0]

    def case(mutate):
        n[0] += 1
        root = pathlib.Path(tmp) / f'case{n[0]}' / '.sdlc'
        shutil.copytree(base, root)
        mutate(root)
        return root

    # negative control: a handoff with no front matter is not a ticket and not an error
    def plain(root):
        (root / 'plain').mkdir()
        (root / 'plain' / 'handoff.md').write_text('## Goal\nNo front matter here.\n', encoding='utf-8')
    rc, out, err = run(case(plain), 'check')
    expect(f'handoff without front matter still passes: rc={rc} {err}', rc == 0 and 'ok: 2 tickets' in out)

    def hand_edit(root):
        with (root / 'roadmap.md').open('a', encoding='utf-8') as f:
            f.write('hand edit\n')

    mutations = [
        ('bad type', lambda r: edit(r, 'alpha', r'^type:.*$', 'type: epic'), "type='epic'"),
        ('bad status', lambda r: edit(r, 'alpha', r'^status:.*$', 'status: wip'), "status='wip'"),
        ('bad size', lambda r: edit(r, 'alpha', r'^size:.*$', 'size: XXL'), "size='XXL'"),
        ('bad priority', lambda r: edit(r, 'alpha', r'^priority:.*$', 'priority: P0'), "priority='P0'"),
        ('missing field', lambda r: edit(r, 'alpha', r'^size:.*\n', ''), 'alpha: missing size'),
        ('partial front matter is one finding', lambda r: (r / 'alpha' / 'handoff.md').write_text(
            '---\nstatus: done\n---\n\n## Goal\nx\n', encoding='utf-8'),
         'alpha: missing id, title, type, size, priority, depends, created'),
        ('bad id', lambda r: edit(r, 'alpha', r'^id:.*$', 'id: T-12'), "alpha: id 'T-12' is not T-NNNN"),
        ('bad created', lambda r: edit(r, 'alpha', r'^created:.*$', 'created: 2026-9-1'),
         "alpha: created '2026-9-1' is not YYYY-MM-DD"),
        ('duplicate id', lambda r: edit(r, 'beta', r'^id:.*$', 'id: T-0001'),
         'beta: duplicate id T-0001, also used by alpha'),
        ('dangling depends', lambda r: edit(r, 'alpha', r'^depends:.*$', 'depends: [T-0099]'),
         'alpha: depends on T-0099'),
        ('dangling from', lambda r: edit(r, 'alpha', r'^created:(.*)$', r'created:\1\nfrom: T-0099'),
         'alpha: from T-0099'),
        ('cycle', lambda r: edit(r, 'beta', r'^depends:.*$', 'depends: [T-0001]'), 'cycle T-0001 -> T-0002 -> T-0001'),
        ('self-cycle', lambda r: edit(r, 'alpha', r'^depends:.*$', 'depends: [T-0001]'), 'cycle T-0001 -> T-0001'),
        ('stale roadmap', hand_edit, 'stale'),
    ]
    for label, mutate, want in mutations:
        rc, _, err = run(case(mutate), 'check')
        expect(f'{label}: check did not fail with {want!r} (rc={rc}, stderr={err!r})', rc == 1 and want in err)
    rc, _, err = run(case(mutations[0][1]), 'roadmap')
    expect('roadmap refuses on a bad ticket', rc == 1 and "type='epic'" in err)
    rc, _, err = run(case(mutations[0][1]), 'new', ('idea', 'delta'))
    expect('new refuses on a bad ticket', rc == 1 and "type='epic'" in err)

    # ---- file: and cap: depends entries; base: alpha T-0001 depends [T-0002], beta T-0002 depends [] ----
    def steps(*fs):
        def put(r):
            for f in fs:
                f(r)
        return put

    def deps(slug, value):
        return lambda r: edit(r, slug, r'^depends:.*$', f'depends: [{value}]')

    def provides(slug, value):
        return lambda r: edit(r, slug, r'^created:(.*)$', rf'created:\1\nprovides: {value}')

    def status(slug, value):
        return lambda r: edit(r, slug, r'^status:.*$', f'status: {value}')

    def row(root, tid):
        rm = (root / 'roadmap.md').read_text(encoding='utf-8')
        return next((ln for ln in rm.splitlines() if ln.startswith(f'| {tid} |')), ''), rm

    root = case(steps(deps('alpha', 'cap:widget'), provides('beta', '[widget]'), status('beta', 'done')))
    rc_r, _, err_r = run(root, 'roadmap')
    rc, _, err = run(root, 'check')
    a, rm = row(root, 'T-0001')
    expect(f'cap: a done provider meets the edge and gets no row (T-0572): rc={rc_r}/{rc} {err_r!r} {err!r} {rm!r}',
           rc_r == 0 and rc == 0 and '| cap:widget |' in a and '| T-0002 |' not in rm
           and '\nClosed: 1 done, 0 dropped' in rm)
    root = case(steps(deps('alpha', 'cap:widget'), provides('beta', '[widget]')))
    rc, _, err = run(root, 'roadmap')
    a, rm = row(root, 'T-0001')
    expect(f'cap: provided by an open ticket renders (unmet) and still orders: rc={rc} {err!r} {a!r}',
           rc == 0 and '| cap:widget (unmet) |' in a and 0 <= rm.find('| T-0002 |') < rm.find('| T-0001 |'))

    root = case(deps('alpha', 'file:src/present.txt'))
    (root.parent / 'src').mkdir()
    (root.parent / 'src' / 'present.txt').write_text('x\n', encoding='utf-8')
    rc_r, _, err_r = run(root, 'roadmap')
    rc, _, err = run(root, 'check')
    a, rm = row(root, 'T-0001')
    expect(f'file: entry that exists does not block: rc={rc_r}/{rc} {err_r!r} {err!r} {rm!r}',
           rc_r == 0 and rc == 0 and '| file:src/present.txt |' in a
           and 0 <= rm.find('| T-0001 |') < rm.find('| T-0002 |'))
    (root.parent / 'src' / 'present.txt').unlink()
    rc, _, err = run(root, 'check')
    expect(f'file: entry whose file vanished makes the roadmap stale: rc={rc} {err!r}', rc == 1 and 'stale' in err)
    root = case(deps('alpha', 'file:missing.txt, file:a|b'))
    rc_r, _, err_r = run(root, 'roadmap')
    rc, _, err = run(root, 'check')
    a, _ = row(root, 'T-0001')
    expect(f'file: entry that is missing renders (unmet) and passes check: rc={rc_r}/{rc} {err_r!r} {err!r} {a!r}',
           rc_r == 0 and rc == 0 and '| file:missing.txt (unmet), file:a\\|b (unmet) |' in a)

    for bad in ('bogus', 'file:/etc/hosts', 'file:../up.txt', 'file:src/../x', 'file:', 'cap:', 'cap:-x', 'T-12'):
        rc, _, err = run(case(deps('alpha', bad)), 'check')
        want = f"alpha: depends entry '{bad}' is not T-NNNN, file:<path> or cap:<name>"
        expect(f'malformed depends entry fails check: {bad!r} rc={rc} {err!r}', rc == 1 and want in err)
    rc, _, err = run(case(deps('alpha', 'cap:nobody')), 'check')
    expect(f'unprovided cap: fails check: rc={rc} {err!r}',
           rc == 1 and 'alpha: depends on cap:nobody, which no ticket provides' in err)
    rc, _, err = run(case(steps(deps('alpha', 'cap:widget'), deps('beta', 'T-0001'), provides('beta', '[widget]'))),
                     'check')
    expect(f'cap: cycle through a provider fails check: rc={rc} {err!r}',
           rc == 1 and 'dependency cycle T-0001 -> T-0002 -> T-0001' in err)
    rc, _, err = run(case(provides('beta', 'widget')), 'check')
    expect(f'non-list provides fails check: rc={rc} {err!r}',
           rc == 1 and "beta: provides 'widget' is not a list like [name]" in err)
    rc, _, err = run(case(provides('beta', '[-bad]')), 'check')
    expect(f'bad provides item fails check: rc={rc} {err!r}', rc == 1 and "beta: provides item '-bad'" in err)
    if shutil.which('git'):
        root = pathlib.Path(tmp) / 'gitcase' / 'proj' / '.sdlc'
        shutil.copytree(base, root)
        deps('alpha', 'file:src/top.txt')(root)
        genv = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
        subprocess.run(['git', '-C', str(root.parent.parent), 'init', '-q'], env=genv, capture_output=True)
        (root.parent.parent / 'src').mkdir()
        (root.parent.parent / 'src' / 'top.txt').write_text('x\n', encoding='utf-8')
        rc, _, err = run(root, 'roadmap')
        a, _ = row(root, 'T-0001')
        expect(f'file: resolves against the git toplevel, not the root parent: rc={rc} {err!r} {a!r}',
               rc == 0 and '| file:src/top.txt |' in a)

    def snap(root):
        return {p.relative_to(root): p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()}

    # ---- numbered folders: base holds T-0001 and T-0002, so the next id is T-0003 ----
    def tree(root):
        return sorted(p.name for p in root.iterdir())

    def config(text):
        def put(root):
            (root / 'config').write_text(text, encoding='utf-8')
        return put

    def both(*fs):
        def put(root):
            for f in fs:
                f(root)
        return put

    def numbered_ok(label, root, rc, out, err, slug):
        ids = dict(load(root))
        got = ids.get(f'0003-{slug}', {}).get('id')
        expect(f'{label}: folder 0003-{slug} with id T-0003, rc={rc} out={out!r} err={err!r} '
               f'tree={tree(root)} id={got!r}',
               rc == 0 and out.endswith(f'0003-{slug}/handoff.md') and got == 'T-0003'
               and not (root / slug).exists() and run(root, 'check')[0] == 0
               and run(root, 'check', numbered=True)[0] == 0)

    root = case(lambda r: None)
    rc, out, err = run(root, 'new', ('feature', 'gamma'), numbered=True)
    numbered_ok('new --numbered', root, rc, out, err, 'gamma')

    # new --numbered persists `ticket_folders: numbered` in <root>/config, so plain check enforces it
    expect(f'new --numbered writes config with the numbered line: tree={tree(root)}',
           (root / 'config').is_file() and config_numbered(root))
    (root / '0003-gamma').rename(root / '0009-gamma')
    run(root, 'roadmap')
    rc, _, err = run(root, 'check')
    expect(f'after new --numbered, plain check fails a renamed 0009-gamma: rc={rc} {err!r}',
           rc == 1 and "0009-gamma: folder prefix 0009- does not match id 'T-0003'" in err)
    root = case(config('# keep me\nother: x\n'))
    rc, _, err = run(root, 'new', ('feature', 'gamma'), numbered=True)
    text = (root / 'config').read_text(encoding='utf-8') if (root / 'config').is_file() else ''
    expect(f'new --numbered keeps existing config lines and adds the numbered line once: {text!r}',
           rc == 0 and text.startswith('# keep me\nother: x\n')
           and len([ln for ln in text.splitlines() if CONFIG_RE.fullmatch(ln)]) == 1)
    for label, mutate in (('twice', lambda r: None), ('line present', config('ticket_folders: numbered\n'))):
        root = case(mutate)
        run(root, 'new', ('feature', 'gamma'), numbered=True)
        if label == 'twice':
            run(root, 'new', ('feature', 'delta'), numbered=True)
        text = (root / 'config').read_text(encoding='utf-8') if (root / 'config').is_file() else ''
        expect(f'new --numbered ({label}) leaves one ticket_folders: numbered line: {text!r}',
               len([ln for ln in text.splitlines() if CONFIG_RE.fullmatch(ln)]) == 1)
    root = case(lambda r: None)
    rc, _, err = run(root, 'new', ('feature', 'gamma'))
    expect(f'plain new writes no config: rc={rc} tree={tree(root)}', rc == 0 and not (root / 'config').exists())

    root = case(config('# tickets\n\nticket_folders: numbered\n'))
    rc, out, err = run(root, 'new', ('feature', 'gamma'))
    numbered_ok('new with config ticket_folders: numbered', root, rc, out, err, 'gamma')

    # a slug already carrying NNNN- in numbered mode: refuses, names the double prefix, writes nothing
    for label, mutate, kw in (('flag', lambda r: None, {'numbered': True}),
                              ('config', config('ticket_folders: numbered\n'), {})):
        root = case(mutate)
        before = snap(root)
        rc, _, err = run(root, 'new', ('feature', '0007-gamma'), **kw)
        expect(f'new 0007-gamma in numbered mode ({label}) refuses on the double prefix: rc={rc} {err!r}',
               rc == 1 and 'double' in err and snap(root) == before)

    # an existing numbered folder with the final name refuses and writes nothing
    root = case(lambda r: (r / '0003-gamma').mkdir())
    before = snap(root)
    rc, _, err = run(root, 'new', ('feature', 'gamma'), numbered=True)
    expect(f'new --numbered onto an existing 0003-gamma refuses: rc={rc} {err!r}',
           rc == 1 and '0003-gamma' in err and snap(root) == before)

    # negative control: plain mode (no flag; config absent, or config saying anything else) is a bare slug
    for label, mutate in (('no config', lambda r: None),
                          ('other config', config('# ticket_folders: numbered\nticket_folders: plain\n'))):
        root = case(mutate)
        rc, out, err = run(root, 'new', ('feature', 'gamma'))
        expect(f'plain mode ({label}) new gives bare folder gamma: rc={rc} out={out!r} err={err!r} '
               f'tree={tree(root)}',
               rc == 0 and out.endswith('/gamma/handoff.md') and dict(load(root)).get('gamma', {}).get('id')
               == 'T-0003' and not any(PREFIX_RE.match(n) for n in tree(root)))
    root = case(lambda r: None)
    rc, out, err = run(root, 'new', ('feature', '0007-gamma'))
    expect(f'plain mode still takes a digit-led slug as-is: rc={rc} {err!r}',
           rc == 0 and (root / '0007-gamma' / 'handoff.md').is_file())
    rc, _, err = run(root, 'check')
    rc_n, _, err_n = run(root, 'check', numbered=True)
    expect(f'digit-led plain slug: plain check passes, check --numbered names it: rc={rc} {err!r} '
           f'rc_n={rc_n} {err_n!r}', rc == 0 and rc_n == 1 and '0007-gamma' in err_n)

    # ---- NNNN-/id rule: numbered mode only; a rename makes the roadmap stale, so regenerate it ----
    def renamed(to):
        def put(root):
            (root / 'alpha').rename(root / to)
            run(root, 'roadmap')
        return put

    mismatch = "0005-alpha: folder prefix 0005- does not match id 'T-0001'"
    for label, mutate, kw in (('flag', renamed('0005-alpha'), {'numbered': True}),
                              ('config', both(renamed('0005-alpha'), config('ticket_folders: numbered\n')), {})):
        rc, _, err = run(case(mutate), 'check', **kw)
        expect(f'prefix mismatch ({label}): rc={rc} {err!r}', rc == 1 and mismatch in err)
    rc, out, err = run(case(renamed('0005-alpha')), 'check')
    expect(f'prefix mismatch is not checked in plain mode: rc={rc} {out!r} {err!r}',
           rc == 0 and out.splitlines()[0] == 'ok: 2 tickets, roadmap current' and len(out.splitlines()) == 2
           and 'migrate-layout' in out and 'prefix' not in err)
    rc, _, err = run(case(renamed('0001-alpha')), 'check', numbered=True)
    expect(f'matching 0001-alpha passes check --numbered: rc={rc} {err!r}', rc == 0)
    rc, _, err = run(case(lambda r: None), 'check', numbered=True)
    expect(f'plain slugs get no prefix error in numbered mode: rc={rc} {err!r}', rc == 0)

    # check warns (exit 0) when every folder is NNNN- but <root>/config lacks the numbered line
    def renamed_beta(root):
        (root / 'beta').rename(root / '0002-beta')
        run(root, 'roadmap')
    all_numbered = both(renamed('0001-alpha'), renamed_beta)
    rc, out, err = run(case(all_numbered), 'check')
    expect(f'all-numbered folders, no config: check warns and exits 0: rc={rc} {out!r} {err!r}',
           rc == 0 and out.startswith('ok: 2 tickets') and 'warning' in out and "ticket_folders: numbered" in out)
    for label, mutate in (('with config', both(all_numbered, config('ticket_folders: numbered\n'))),
                          ('plain slugs', lambda r: None),
                          ('mixed', renamed('0001-alpha'))):
        rc, out, err = run(case(mutate), 'check')
        expect(f'no numbered-config warning ({label}): rc={rc} {out!r} {err!r}',
               rc == 0 and 'ticket_folders: numbered' not in out + err)
    ew = pathlib.Path(tmp) / 'empty-warn' / '.sdlc'
    ew.mkdir(parents=True)
    (ew / 'config').write_text('', encoding='utf-8')  # with no config the root guard refuses (T-0527)
    rc, out, err = run(ew, 'check')
    expect(f'no numbered-config warning (empty root): rc={rc} {out!r}',
           rc == 0 and 'ticket_folders: numbered' not in out + err)
    # roadmap follows the same rule: numbered mode refuses on a mismatch and writes nothing
    for label, mutate, kw in (('flag', renamed('0005-alpha'), {'numbered': True}),
                              ('config', both(renamed('0005-alpha'), config('ticket_folders: numbered\n')), {})):
        root = case(mutate)
        before = snap(root)
        rc, _, err = run(root, 'roadmap', **kw)
        expect(f'roadmap refuses on a prefix mismatch ({label}) and writes nothing: rc={rc} {err!r}',
               rc == 1 and mismatch in err and 'roadmap not written' in err and snap(root) == before)
    rc, out, err = run(case(renamed('0005-alpha')), 'roadmap')
    expect(f'plain roadmap ignores a prefix mismatch: rc={rc} {out!r} {err!r}', rc == 0 and 'prefix' not in err)
    rc, _, err = run(case(renamed('0001-alpha')), 'roadmap', numbered=True)
    expect(f'matching 0001-alpha passes roadmap --numbered: rc={rc} {err!r}', rc == 0)
    root = case(both(renamed('0005-alpha'), config('ticket_folders: numbered\n')))
    before = snap(root)
    for cmd, args in (('new', ('feature', 'gamma')), ('close', ('beta',))):
        rc, _, err = run(root, cmd, args)
        expect(f'numbered {cmd} refuses on an existing prefix mismatch and writes nothing: rc={rc} {err!r}',
               rc == 1 and '0005-alpha: folder prefix' in err and 'fix the problems above first' in err
               and snap(root) == before)
    root = case(renamed('0005-alpha'))
    rc, _, err = run(root, 'new', ('feature', 'gamma'))
    expect(f'plain new ignores an existing prefix mismatch: rc={rc} {err!r}',
           rc == 0 and (root / 'gamma' / 'handoff.md').is_file())

    return both, case, config, renamed_beta, snap, tree
