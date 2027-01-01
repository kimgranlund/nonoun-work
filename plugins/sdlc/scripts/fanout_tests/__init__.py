"""Register the fanout cases in their original order, including ties in shard weights.

The tests import fanout so helpers can patch the module they exercise. Inside a
registration function __file__ and __doc__ refer to that program when imported.
"""
import json, os, pathlib, subprocess, sys, tempfile
import shards, tickets
from fanout import ENV, SCRIPTS
from .fixtures import STUB
from . import (commits, gates, land, lanes, ledger, lifecycle, light_gates, prep, queue, receipts, recovery, run, settle, solo, sync)


def register_selftest(cases, misses, tmp=None):
    from fanout import __file__

    gate_tmp = stub = None
    if tmp is not None:
        gate_tmp = tmp / 'gate-tmp'
        gate_tmp.mkdir()
        (gate_tmp / 'load-quiet').write_text('0\n')
        # helpers and fixtures the cases share
        stub = tmp / 'stub.sh'
        stub.write_text(STUB)
        stub.chmod(0o755)

    def expect(label, cond):
        if not cond:
            misses.append(label)

    def sh(cwd, *args):
        return subprocess.run(['git', '-C', str(cwd), *args], env=ENV, capture_output=True, text=True)

    def archived(repo, branch):
        """The refs/archive/<date>/<branch> ref lanes.py wrote when the run closed that lane, else ''."""
        refs = sh(repo, 'for-each-ref', '--format=%(refname)', 'refs/archive/').stdout.split()
        return next((r for r in refs if r.split('/', 3)[-1] == branch), '')

    def make_repo(repo, specs, extra=None):
        (repo / '.sdlc').mkdir(parents=True)
        for name, body in (extra or {}).items():
            (repo / name).write_text(body, encoding='utf-8')
        for slug, tid, status in specs:
            (repo / '.sdlc' / slug).mkdir()
            (repo / '.sdlc' / slug / 'handoff.md').write_text(
                f'---\nid: {tid}\ntitle: "Ticket {slug}"\ntype: chore\nstatus: {status}\nsize: S\n'
                f'priority: P2\ndepends: []\ncreated: 2026-01-01\n---\n\n## Goal\n{slug}\n', encoding='utf-8')
        for args in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                     ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                     ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            p = sh(repo, *args)
            expect(f'fixture git {args} exited 0, got {p.returncode} stderr={p.stderr!r}', p.returncode == 0)

    def gate_env(**extra):
        # a private SDLC_GATE_DIR gives every run a private gate_lock state root (and a private TMPDIR its
        # legacy slot dir), and a gate-locked caller's own SDLC_GATE_* (this selftest may run inside
        # gate_lock.py) must not leak in
        env = {k: v for k, v in ENV.items() if not k.startswith('SDLC_GATE_')}
        env['TMPDIR'] = str(gate_tmp)
        env['SDLC_GATE_DIR'] = str(gate_tmp / 'gate-state')
        env['SDLC_GATE_LOAD_FILE'] = str(gate_tmp / 'load-quiet')  # a quiet host, so a busy one never caps prep
        env['SDLC_GATE_RAM_MB'] = '16384'  # a 16 GB host: gate_lock derives the floor capacity 6 on any real host (T-0880)
        env.update(extra)
        return env

    def fanout(cwd, *args, **extra_env):
        if not any(x == '--stagger' for x in args):
            args = (*args, '--stagger', '0')  # the default 20 s gap would slow every case
        return subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), 'run', *args],
                              cwd=str(cwd), env=gate_env(**extra_env), capture_output=True, text=True, timeout=300)

    def inherited_stub(status):
        return ('if [ "$FANOUT_TICKET" = T-0001 ]; then '
                'mkdir -p "$FANOUT_ROOT/$FANOUT_SLUG/step-1"; '
                f'printf "<!-- role=builder level=L2 model=opus effort=low -->\\n## Status\\n{status}\\n" '
                '> "$FANOUT_ROOT/$FANOUT_SLUG/step-1/builder-L2.md"; fi; '
                'printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" '
                '> "$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"; echo "$FANOUT_TICKET" > "work-$FANOUT_TICKET.txt"')

    def report_rows(lanes_dir):
        rep, got = lanes_dir / 'report.md', {}
        for line in (rep.read_text() if rep.is_file() else '').splitlines():
            c = [x.strip() for x in line.strip('|').split('|')]
            if line.startswith('| ') and len(c) == 4 and tickets.ID_RE.fullmatch(c[1]):
                got[c[1]] = c[2]
        return got

    tdrv = ('printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" > "$(dirname "$FANOUT_HANDOFF")/filer-L1.md"; '
            'echo x > x.txt')
    vdrv = ('printf "## Warnings\\nNone\\n\\n## Follow-ups\\nNone\\n" > "$FANOUT_ROOT/$FANOUT_SLUG/filer-L1.md"; '
            'echo work > "$FANOUT_SLUG.txt"')
    gi = '.worktrees/\n.claude/worktrees/\n'  # host-owned

    def verb(cwd, name, *args, **extra_env):
        return subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), name, *args], cwd=str(cwd),
                              env=gate_env(**extra_env), capture_output=True, text=True, timeout=300)

    def dispatch_of(text, tid):
        at = text.index(f'dispatch {tid}:\n') + len(f'dispatch {tid}:\n')
        return json.JSONDecoder().raw_decode(text[at:].lstrip())[0]

    def sized_repo(path, sizes, extra=None):
        make_repo(path, [(f't{k}', f'T-000{k}', 'ready') for k in range(1, len(sizes) + 1)], extra)
        for k, size in enumerate(sizes, 1):
            hp = path / '.sdlc' / f't{k}' / 'handoff.md'
            hp.write_text(hp.read_text().replace('size: S\n', f'size: {size}\n'), encoding='utf-8')
        for args_ in (('add', '-A'), ('commit', '-q', '-m', 'sizes')):
            sh(path, *args_)

    def make_branch(repo_, branch, files, msg=None):
        sh(repo_, 'checkout', '-q', '-b', branch, 'main')
        for name, body in files.items():
            path_ = repo_ / name
            path_.parent.mkdir(parents=True, exist_ok=True)
            path_.write_text(body, encoding='utf-8')
        if files:
            sh(repo_, 'add', '-A')
            sh(repo_, 'commit', '-q', '-m', msg or branch)
        sh(repo_, 'checkout', '-q', 'main')

    def tree_of(repo_, branch):
        wt_, cur_ = None, None
        for line in sh(repo_, 'worktree', 'list', '--porcelain').stdout.splitlines():
            if line.startswith('worktree '):
                cur_ = line[len('worktree '):]
            elif line == f'branch refs/heads/{branch}':
                wt_ = pathlib.Path(cur_)
        return wt_

    def gen_fixture(name, readme=False, mailbox=False, shared=False, config='', typed=False, hand=''):
        r_, lanes_ = tmp / name, tmp / f'{name}-lanes'
        base_files = {'.gitignore': gi + ('.sdlc/messages/\n' if mailbox else ''), 'README.md': 'base\n'}
        if shared:  # T-0683: an append-only shared file both lanes add a line to
            base_files['fixtures/shared.txt'] = 'base\n'
            (r_ / 'fixtures').mkdir(parents=True)
        if config:
            base_files['.sdlc/config'] = config
        if typed:  # T-1001: a typed repo, whose roadmap also rewrites the root AGENTS.md routes block
            base_files['AGENTS.md'] = 'Hand line: base\n'  # hand-written guidance above the routes block
            base_files['docs/layout.md'] = ('# Layout\n\n## Folder contracts\n\n- CONTEXT.md\n\n'
                                            '## Typed folder files\n\n- INDEX.md\n- INSTRUCTIONS.md\n'
                                            '- CONTRIBUTING.md\n')
            (r_ / 'docs').mkdir(parents=True)
        sized_repo(r_, ['L1', 'L1'], base_files)
        if typed:
            subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(r_),
                           env=ENV, capture_output=True, text=True)
            sh(r_, 'add', '-A')
            sh(r_, 'commit', '-q', '-m', 'typed base: current routes block')
        if mailbox:  # T-0597: a git-ignored mailbox whose router files are partly tracked (the rest stay untracked)
            subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(r_),
                           env=ENV, capture_output=True, text=True)
            sh(r_, 'add', '-f', '--', '.sdlc/messages/CLAUDE.md', '.sdlc/messages/done/CLAUDE.md')
            sh(r_, 'commit', '-q', '-m', 'track some mailbox router files')
        for k, tid, slug_ in ((1, 'T-0003', 'third'), (2, 'T-0004', 'fourth')):
            sh(r_, 'checkout', '-q', '-b', f'worktree-T-000{k}-solo', 'main')
            tn = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'new', 'chore', slug_,
                                 f'Ticket {slug_}'], cwd=str(r_), env=ENV, capture_output=True, text=True)
            hp = r_ / '.sdlc' / slug_ / 'handoff.md'
            if tn.returncode == 0 and hp.is_file():
                hp.write_text(hp.read_text(encoding='utf-8').replace('id: T-0003', f'id: {tid}'), encoding='utf-8')
            rr = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'], cwd=str(r_),
                                env=ENV, capture_output=True, text=True)
            expect(f'T-0565 fixture {name}: lane {k} files {tid}, got new rc={tn.returncode} err={tn.stderr!r} '
                   f'roadmap rc={rr.returncode} err={rr.stderr!r}',
                   tn.returncode == 0 and rr.returncode == 0 and f'| {tid} |' in
                   (r_ / '.sdlc' / 'roadmap.md').read_text(encoding='utf-8'))
            (r_ / f'f{k}.txt').write_text(f'{k}\n', encoding='utf-8')
            if readme:
                (r_ / 'README.md').write_text(f'lane {k}\n', encoding='utf-8')
            if shared:
                (r_ / 'fixtures' / 'shared.txt').write_text(f'base\nlane {k}\n', encoding='utf-8')
            if typed and (hand == 'both' or (hand == 'one' and k == 2)):  # a hand edit outside the routes block
                (r_ / 'AGENTS.md').write_text(f'Hand line: lane {k}\n', encoding='utf-8')
            if typed:  # a new typed folder file, so each lane's roadmap rewrites the routes block its own way
                (r_ / 'docs' / f'area{k}').mkdir()
                (r_ / 'docs' / f'area{k}' / 'CONTEXT.md').write_text(f'# Area {k}\n', encoding='utf-8')
                subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'roadmap'],
                               cwd=str(r_), env=ENV, capture_output=True, text=True)
            sh(r_, 'add', '-A')
            sh(r_, 'commit', '-q', '-m', f'T-000{k}: Ticket t{k} files {tid}')
            sh(r_, 'checkout', '-q', 'main')
        lands = [verb(r_, 'land', f'worktree-T-000{k}-solo', '--integration', 'fanout/g', '--lanes-dir', str(lanes_),
                      '--base', 'main', '--gate', 'true') for k in (1, 2)]
        return r_, lands

    def forward_fixture(name, lane_files, main_files=None):
        r_, lanes_ = tmp / name, tmp / f'{name}-lanes'
        sized_repo(r_, ['L1', 'L1'], {'.gitignore': gi})
        make_branch(r_, 'worktree-T-0001-solo', lane_files, 'T-0001: Ticket t1')
        ld_ = verb(r_, 'land', 'worktree-T-0001-solo', '--integration', 'fanout/x', '--lanes-dir', str(lanes_),
                   '--base', 'main', '--gate', 'true')
        expect(f'T-0489 fixture {name}: land merges T-0001 into fanout/x, got rc={ld_.returncode} '
               f'out={ld_.stdout[-400:]!r} err={ld_.stderr[-300:]!r}', ld_.returncode == 0)
        tn = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'new', 'chore', 'third',
                             'Ticket t3'], cwd=str(r_), env=ENV, capture_output=True, text=True)
        expect(f'T-0489 fixture {name}: tickets.py new files T-0003 on main, got rc={tn.returncode} out={tn.stdout!r} '
               f'err={tn.stderr!r}', tn.returncode == 0 and (r_ / '.sdlc' / 'third' / 'handoff.md').is_file()
               and 'id: T-0003' in (r_ / '.sdlc' / 'third' / 'handoff.md').read_text(encoding='utf-8'))
        for fname, body in (main_files or {}).items():
            (r_ / fname).write_text(body, encoding='utf-8')
        sh(r_, 'add', '-A')
        sh(r_, 'commit', '-q', '-m', 'T-0003 filed on main')
        return r_

    def sync_fixture(name, lane_files, integ_files):
        r_, lanes_ = tmp / name, tmp / f'{name}-lanes'
        sized_repo(r_, ['L1', 'L1'], {'.gitignore': gi, '.sdlc/config': 'hash_bound: gen/*\n'})
        make_branch(r_, 'worktree-T-0001-solo', {'f1.txt': 'one\n'}, 'T-0001: Ticket t1')
        ld_ = verb(r_, 'land', 'worktree-T-0001-solo', '--integration', 'fanout/x', '--lanes-dir', str(lanes_),
                   '--base', 'main', '--gate', 'true')
        iwt_, lt_ = tree_of(r_, 'fanout/x'), lanes_ / 'b'
        op_ = subprocess.run([sys.executable, str(SCRIPTS / 'lanes.py'), 'open', 'b', '--kind', 'fanout', '--ticket',
                              'T-0002', '--base', 'main', '--into', 'fanout/x', '--path', str(lt_), '--branch',
                              'fanout/x-b', '--no-claim'], cwd=str(r_), env=ENV, capture_output=True, text=True)
        expect(f'T-0654 fixture {name}: land and lanes.py open succeed, got land rc={ld_.returncode} open '
               f'rc={op_.returncode} err={op_.stderr[-300:]!r}', ld_.returncode == 0 and op_.returncode == 0
               and iwt_ is not None)
        if iwt_ is None or op_.returncode:
            return r_, lt_
        for tree_, files_ in ((iwt_, integ_files), (lt_, lane_files)):
            for fname, body in files_.items():
                (tree_ / fname).parent.mkdir(parents=True, exist_ok=True)
                (tree_ / fname).write_text(body, encoding='utf-8')
        tn_ = subprocess.run([sys.executable, str(SCRIPTS / 'tickets.py'), '--root', '.sdlc', 'new', 'chore', 'third',
                              'Ticket t3'], cwd=str(lt_), env=ENV, capture_output=True, text=True)
        expect(f'T-0654 fixture {name}: tickets.py new files T-0003 on the lane, got rc={tn_.returncode} '
               f'err={tn_.stderr!r}', tn_.returncode == 0)
        for tree_ in (iwt_, lt_):
            sh(tree_, 'add', '-A')
            sh(tree_, 'commit', '-q', '-m', 'diverge')
        return r_, lt_

    light_cfg = 'merge_gate: light\nlight_scope: src/components/** src/registry.ts  # owner approved\n'

    run.register_selftest(cases, archived, expect, fanout, make_repo, sh, stub, tmp)
    recovery.register_selftest(cases, archived, expect, fanout, inherited_stub, make_repo, report_rows, sh, stub, tmp)
    lanes.register_selftest(cases, archived, expect, fanout, make_repo, report_rows, sh, stub, tdrv, tmp)
    solo.register_selftest(cases, expect, fanout, make_repo, sh, tmp)
    gates.register_selftest(cases, expect, fanout, make_repo, tmp, vdrv)
    prep.register_selftest(cases, dispatch_of, expect, fanout, gate_env, gate_tmp, gi, make_repo, sh, sized_repo, tmp, vdrv, verb)
    land.register_selftest(cases, expect, gi, make_branch, sh, sized_repo, tmp, verb)
    commits.register_selftest(cases, expect, fanout, gi, make_branch, make_repo, sh, sized_repo, tmp, verb)
    settle.register_selftest(cases, archived, expect, forward_fixture, gen_fixture, gi, make_branch, sh, sized_repo, tmp, tree_of,
                             verb)
    receipts.register_selftest(cases, expect, gate_env, gi, make_branch, sh, sized_repo, tmp)
    sync.register_selftest(cases, archived, expect, forward_fixture, gi, make_branch, sh, sized_repo, sync_fixture, tmp, tree_of, verb)
    lifecycle.register_selftest(cases, archived, dispatch_of, expect, fanout, gate_env, gi, make_repo, report_rows, sh, sized_repo,
                                tmp, verb)
    ledger.register_selftest(cases, expect, gate_env, gi, make_branch, make_repo, sh, sized_repo, tmp, verb)
    light_gates.register_selftest(cases, expect, gi, light_cfg, make_branch, sh, sized_repo, tmp, verb)
    queue.register_selftest(cases, expect)


def selftest(spec=None, listing=False):
    cases = shards.Cases('fanout', spec)  # T-0860: check.sh runs them as `selftest --shard i/n` pool jobs
    misses = []
    ENV.pop('CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS', None)
    os.environ.pop('CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS', None)
    ENV['SDLC_CLAUDE_EXEC'] = '1'  # T-0361: ENV was copied at import, lane subprocesses read it
    os.environ['SDLC_CLAUDE_EXEC'] = '1'  # T-0288: the legacy Claude driver stays testable; case 15 checks the refusal without it

    if listing:
        register_selftest(cases, misses)
        return cases.list()

    with tempfile.TemporaryDirectory() as tmp:
        register_selftest(cases, misses, pathlib.Path(tmp).resolve())
        ran = cases.run()
    if misses:
        print('fanout selftest: FAIL, these did not hold:', file=sys.stderr)
        for m in misses:
            print(f'  - {m}', file=sys.stderr)
        return 1
    print(cases.tail(ran) if cases.named else 'fanout selftest: PASS')
    return 0
