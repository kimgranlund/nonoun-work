import pathlib, re, shlex, subprocess
from fanout import Refuse, drop_stale_open


def register_selftest(cases, expect, fanout, gi, make_branch, make_repo, sh, sized_repo, tmp, verb):
    from fanout import __file__

    @cases(18)
    def t0723():
        # T-0723 (#59): T-0002 lands and closes on the integration branch (numbered: .0002-t2); a lane that re-added the
        # open 0002-t2 from main lands with that copy dropped, not `merge failed: ... duplicate id`
        # T-0738: the drop needs the open copy to add nothing to the closed one; `variant` changes the re-added open copy
        def stale_open(variant):
            so = tmp / f'stale-open{variant}'
            so.mkdir()
            (so / '.sdlc').mkdir()
            (so / '.sdlc' / 'config').write_text('ticket_folders: numbered\n', encoding='utf-8')
            (so / '.gitignore').write_text(gi, encoding='utf-8')
            for k in (1, 2):
                (so / '.sdlc' / f'000{k}-t{k}').mkdir()
                (so / '.sdlc' / f'000{k}-t{k}' / 'handoff.md').write_text(
                    f'---\nid: T-000{k}\ntitle: "Ticket t{k}"\ntype: chore\nstatus: ready\nsize: L1\npriority: P2\n'
                    f'depends: []\ncreated: 2026-01-01\n---\n\n## Goal\nt{k}\n', encoding='utf-8')
            for args_ in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                          ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                          ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
                sh(so, *args_)
            so_pin = ('--integration', 'fanout/so', '--lanes-dir', str(tmp / f'stale-open-lanes{variant}'),
                      '--base', 'main', '--rewrite-refs', '--gate', 'true')
            lane2 = {'f2.txt': 'two\n'}
            if variant == '-replan':  # T-0739: the lane replans the handoff, so the closed body is no extension of main's
                lane2['.sdlc/0002-t2/handoff.md'] = (so / '.sdlc' / '0002-t2' / 'handoff.md').read_text(
                    encoding='utf-8').replace('## Goal\nt2\n', '## Goal\nreplanned t2\n')
            make_branch(so, 'worktree-T-0002-solo', lane2, 'T-0002: Ticket t2')
            so2 = verb(so, 'land', 'worktree-T-0002-solo', *so_pin)
            sh(so, 'checkout', '-q', '-b', 'worktree-T-0001-solo', 'fanout/so')
            (so / 'f1.txt').write_text('one\n', encoding='utf-8')
            sh(so, 'checkout', 'main', '--', '.sdlc/0002-t2')  # the open copy, as a merge of main into the lane re-adds it
            if variant == '-extra':
                (so / '.sdlc' / '0002-t2' / 'extra.md').write_text('lane notes\n', encoding='utf-8')
            elif variant == '-edit':
                with (so / '.sdlc' / '0002-t2' / 'handoff.md').open('a', encoding='utf-8') as fh:
                    fh.write('lane edit\n')
            sh(so, 'add', '-A')
            sh(so, 'commit', '-q', '-m', 'T-0001: Ticket t1')
            sh(so, 'checkout', '-q', 'main')
            so1 = verb(so, 'land', 'worktree-T-0001-solo', *so_pin)
            return so2, so1, sh(so, 'ls-tree', '-r', '--name-only', 'fanout/so', '--', '.sdlc').stdout.split()
        so2, so1, so_tree = stale_open('')
        expect(f'case 23 stale open folder (T-0723): a lane carrying the open copy of a ticket closed on the integration '
               f'branch lands with it dropped and reported, got rc2={so2.returncode} rc={so1.returncode} '
               f'out={so1.stdout[-400:]!r} tree={so_tree}',
               so2.returncode == 0 and so1.returncode == 0 and 'T-0001 | merged |' in so1.stdout
               and 'dropped stale open folder .sdlc/0002-t2' in so1.stdout
               and '.sdlc/0002-t2/handoff.md' not in so_tree and '.sdlc/.0002-t2/handoff.md' in so_tree)
        so2, so1, so_tree = stale_open('-replan')
        expect(f'case 23 stale open folder (T-0739): the pre-replan open copy of a ticket replanned in its lane and closed on '
               f'the integration branch matches a committed version, so it is dropped, got rc2={so2.returncode} '
               f'rc={so1.returncode} out={so1.stdout[-400:]!r} tree={so_tree}',
               so2.returncode == 0 and so1.returncode == 0 and 'T-0001 | merged |' in so1.stdout
               and 'dropped stale open folder .sdlc/0002-t2' in so1.stdout
               and '.sdlc/0002-t2/handoff.md' not in so_tree and '.sdlc/.0002-t2/handoff.md' in so_tree)
        for variant, differs in (('-extra', 'extra.md'), ('-edit', 'handoff.md')):
            so2, so1, so_tree = stale_open(variant)
            expect(f'case 23 stale open folder with edits (T-0738): an open copy with {variant[1:]} is not dropped, the land '
                   f'stops as a merge conflict naming the folder and {differs}, and the integration branch keeps neither '
                   f'the lane merge nor a second open folder, got rc2={so2.returncode} rc={so1.returncode} '
                   f'out={so1.stdout[-400:]!r} tree={so_tree}',
                   so2.returncode == 0 and so1.returncode != 0 and 'merge conflict' in so1.stdout
                   and '.sdlc/0002-t2 holds what .0002-t2 lacks' in so1.stdout and differs in so1.stdout
                   and 'dropped stale open folder' not in so1.stdout
                   and '.sdlc/0002-t2/handoff.md' not in so_tree and '.sdlc/.0002-t2/handoff.md' in so_tree
                   and 'f1.txt' not in ' '.join(so_tree))

    @cases(1)
    def t0963():
        # T-0963: drop_stale_open reads only direct task folders; a handoff.md nested inside a ticket folder is no ticket
        nd = tmp / 'stale-nested'
        nd.mkdir()
        (nd / '.sdlc').mkdir()
        (nd / '.sdlc' / 'config').write_text('ticket_folders: numbered\n', encoding='utf-8')
        body = '---\nid: T-0003\ntitle: "t"\ntype: chore\nstatus: ready\nsize: L1\npriority: P2\ndepends: []\ncreated: 2026-01-01\n---\n'
        for d in ('0001-a', '0001-a/sub/0002-y', '0001-a/sub/.0002-x', '0003-z', '.0003-z'):  # the nested pair is the defect
            (nd / '.sdlc' / d).mkdir(parents=True, exist_ok=True)
            (nd / '.sdlc' / d / 'handoff.md').write_text(body, encoding='utf-8')
        for args_ in (('init', '-q', '-b', 'main'), ('config', 'user.name', 'fanout selftest'),
                      ('config', 'user.email', 'selftest@example.invalid'), ('config', 'commit.gpgsign', 'false'),
                      ('add', '-A'), ('commit', '-q', '-m', 'fixture')):
            sh(nd, *args_)
        try:
            gone, why = drop_stale_open(nd, nd / '.sdlc')
        except Refuse as e:
            gone, why = str(e), 'refused'
        expect(f'case 23 nested handoff (T-0963): a nested open/closed pair is ignored while the direct pair 0003-z is '
               f'dropped, got gone={gone!r} why={why!r}', gone == ['.sdlc/0003-z'] and why == '')

    @cases(2)
    def case_24():
        # case 24 (T-0285): a --driver stub that commits nothing gives `no changes`; the stub path itself is unchanged
        nc = tmp / 'nochange'
        make_repo(nc, [('a', 'T-0001', 'ready')])
        pn = fanout(nc, 'alpha=T-0001', '--integration', 'fanout/nc', '--lanes-dir', str(tmp / 'nc-lanes'), '--driver', 'true',
                    '--gate', 'true')
        expect(f'case 24 stub that makes no change: outcome `no changes`, no merge, ticket still ready, got rc={pn.returncode} '
               f'out={pn.stdout[-300:]!r}', pn.returncode == 1 and '| alpha | T-0001 | no changes |' in pn.stdout
               and sh(nc, 'rev-list', '--merges', '--count', 'fanout/nc').stdout.strip() == '0')

    @cases(4)
    def case_25():
        # case 25 (T-0339): a lane commit never stages *.log, .run.lock or *.running, keeps the rest
        ar = tmp / 'artifacts'
        sized_repo(ar, ['S'], {'.gitignore': gi})
        pa = fanout(ar, 'alpha=T-0001', '--integration', 'fanout/ar', '--lanes-dir', str(tmp / 'ar-lanes'), '--gate', 'true',
                    '--driver', 'echo k > keep.txt; echo l > verifier-L3.log; : > .run.lock; : > x.running; '
                                'mkdir -p .sdlc/t1; echo l > .sdlc/t1/v.log; echo a > .sdlc/t1/a.attempt.json; '
                                'ln -s /nonexistent-t0773 node_modules')  # T-0773: a node_modules symlink
        # the lane commit is the merge's second parent: the close commit moves the folder's records out of git
        mg_ar = sh(ar, 'rev-list', '--merges', '-1', 'fanout/ar').stdout.strip()
        ls_ar = sh(ar, 'ls-tree', '-r', '--name-only', f'{mg_ar}^2').stdout.split() if mg_ar else []
        expect(f'case 25 lane commit: artifacts excluded, keep.txt and attempt.json kept, got rc={pa.returncode} '
               f'out={pa.stdout[-300:]!r} tree={ls_ar}',
               'keep.txt' in ls_ar and '.sdlc/t1/a.attempt.json' in ls_ar and 'node_modules' not in ls_ar
               and not [f for f in ls_ar if f.endswith(('.log', '.run.lock', '.running'))])

    @cases(1)
    def case_26():
        # case 26 (T-0341): the printed prep commit command leaves artifacts unstaged (the skill's verifier commit is gone:
        # land copies the records dir, lean records)
        pr = tmp / 'prepcmd'
        sized_repo(pr, ['S'], {'.gitignore': gi})
        pp = verb(pr, 'prep', 'alpha=T-0001', '--lane', 'full', '--integration', 'fanout/pr', '--lanes-dir', str(tmp / 'pr-lanes'), '--stagger', '0')
        line = next((l for l in pp.stdout.splitlines() if l.strip().startswith('commit: git -C')), '')
        skill = (pathlib.Path(__file__).resolve().parent.parent / 'skills' / 'fanout' / 'SKILL.md').read_text()
        expect('case 26 skill: no verifier commit command is left in the skill',
               not re.search(r'`(git -C <worktree> add [^`]*)`', skill))
        for label, tmpl in (('prep', line.strip()[len('commit: '):]),):
            for flag, cmdtxt in (('new', tmpl), ('old', 'git -C <worktree> add -A && git -C <worktree> commit -m x')):
                lt = tmp / f'c26-{label}-{flag}'
                sh(tmp, 'clone', '-q', str(pr), str(lt))
                sh(lt, 'config', 'user.name', 't'); sh(lt, 'config', 'user.email', 't@example.invalid')
                (lt / 'k.txt').write_text('k'); (lt / 'v.log').write_text('l'); (lt / '.run.lock').write_text('')
                add = re.sub(r'git -C \S+', f'git -C {shlex.quote(str(lt))}', cmdtxt.split(' && ')[0])
                subprocess.run(add, shell=True, capture_output=True)
                staged = sh(lt, 'diff', '--cached', '--name-only').stdout.split()
                bad = [f for f in staged if f.endswith(('.log', '.run.lock'))]
                expect(f'case 26 {label}/{flag}: staged={staged}', 'k.txt' in staged and (bad if flag == 'old' else not bad))
