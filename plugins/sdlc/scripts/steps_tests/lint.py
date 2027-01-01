from .fixtures import BROKEN_CRITERION, PLAN, fixtures, run_main
from steps import command_spans, declared_tests, is_command, line_spans, parse_steps


def selftest(check):
    with fixtures(check) as f:
        task, refused = f.task, f.refused

        # (t0347) node --test on a directory fails lint; a bare count warns; a count with a command passes
        d = task(plan=PLAN.replace('- one works', '- `node --test tests`'))
        refused('(t0347) lint refuses node --test on a directory',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'node --test on a directory'))
        d = task(plan=PLAN.replace('- one works', '- `node --test tests/*.test.js` and `node --test tests/a.test.js`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) node --test on a glob or a file passes lint', rc == 0 and 'directory' not in err)
        d = task(plan=PLAN.replace('- one works', '- all 12 tests pass'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) a bare count warns and exits 0',
              rc == 0 and 'cites a count without a named' in err and 'step 1' in err)
        d = task(plan=PLAN.replace('- one works', '- `python3 scripts/steps.py selftest` runs 12 cases'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0347) a count with a named command does not warn', rc == 0 and 'cites a count' not in err)

        # (t0475) a criterion span that counts or greps commit subjects warns and exits 0
        d = task(plan=PLAN.replace('- one works', "- `: \"${SDLC_BASE_SHA:?}\" && git log --oneline $SDLC_BASE_SHA..HEAD | grep -c 'feat: x' | grep -qx 3`"))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a git log commit-subject criterion warns history-shaped criterion and exits 0',
              rc == 0 and out == 'steps lint: ok\n' and 'history-shaped criterion' in err and 'step 1' in err)
        d = task(plan=PLAN.replace('- one works', '- `: "${SDLC_BASE_SHA:?}" && git rev-list --count $SDLC_BASE_SHA..HEAD | grep -qx 3`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a git rev-list --count criterion warns', rc == 0 and 'history-shaped criterion' in err)
        d = task(plan=PLAN.replace('- one works', '- `git diff --quiet HEAD -- scripts/steps.py` and `grep -c "x" scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0475) a state-form criterion does not warn', rc == 0 and 'history-shaped' not in err)

        # (t0686) a criterion holding an absolute home path warns and exits 0; a repo-relative one does not
        d = task(plan=PLAN.replace('- one works', '- `grep -q x /Users/someone/repo/scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0686) an absolute home path in a criterion warns and exits 0',
              rc == 0 and out == 'steps lint: ok\n' and 'step 1: absolute home path in a criterion: grep -q x /Users/someone/' in err)
        d = task(plan=PLAN.replace('- one works', '- `grep -q x scripts/steps.py`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t0686) a repo-relative criterion does not warn', rc == 0 and 'absolute home path' not in err)

        # (t1177) a criterion that needs a CI run warns and exits 0; a local check.sh --changed control does not
        for ci_span in ('gh workflow run release.yml', 'gh run rerun 123 --failed', 'gh run watch 123 --exit-status',
                        'git push origin v1.2.3', 'git push --tags origin'):
            d = task(plan=PLAN.replace('- one works', f'- `{ci_span}`'))
            rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(t1177) a CI-run criterion warns and exits 0: {ci_span}',
                  rc == 0 and out == 'steps lint: ok\n' and f'step 1: criterion needs a CI run: {ci_span}' in err)
        d = task(plan=PLAN.replace('- one works', '- `bash plugins/sdlc/scripts/check.sh --changed HEAD`'))
        rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
        check('(t1177) control: a local check.sh --changed criterion does not warn',
              rc == 0 and out == 'steps lint: ok\n' and 'needs a CI run' not in err)

        # (k) command spans that parse, and non-command spans, pass
        k_spans = ['grep -c "x" scripts/steps.py', 'scripts/steps.py',
                   'python3 scripts/board.py --root <tmp>', 'SDLC_DRY_RUN=1 scripts/run.sh builder L3 x.md',
                   'd=$(mktemp -d) && ls "$d"', '--sort recent', 'duplicate of T-0002 (beta)']
        k_plan = PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in k_spans))
        d = task(plan=k_plan)
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        kept = command_spans(parse_steps(d / 'planner-L2.md')[1])
        check('(k) parsing command spans, a path, a flag, and prose pass: split writes both, lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file()
              and rc2 == 0 and out2.strip() == 'steps lint: ok'
              and kept == [k_spans[0], k_spans[2], k_spans[3], k_spans[4]])

        # (k2) a || fallback between checks: lint and split refuse; quoted ||, the
        # `test $# -eq 0 ||` short circuit, and && pass
        d = task(plan=PLAN.replace('- one works', '- `grep -q a x || grep -q b x`'))
        refused('(k2) split refuses a || fallback criterion as a plan defect, writes nothing',
                ['split', str(d)], d, needles=('plan defect', 'step 1', 'joins two checks with ||'))
        refused('(k2) lint refuses a || fallback criterion with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needle='plan defect')
        ok_spans = ['grep -qE "a||b" x', "grep -q 'a||b' x",
                    'set -- $(ls); test $# -eq 0 || grep -q x "$@"', 'grep -q a x && grep -q b x',
                    'test -f a || exit 1', 'for f in a b; do test -f "$f" || exit 1; done',
                    'for id in P1 P2; do grep -qE "x" "$f" || { echo "missing $id"; exit 1; }; done',
                    'test "$(node -e "process.stdout.write(String(a || b))")" = 1']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) quoted ||, the test $# -eq 0 || short circuit, &&, and a fail-fast || nonzero exit '
              '(plain, in a loop, in a brace group) pass: split and lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok')
        check('(k2) the for loops are linted as command spans',
              command_spans(parse_steps(d / 'planner-L2.md')[1])[-2:] == ok_spans[-2:])
        for form in ('test -f a || exit 0', 'test -f a || true', 'test -f a || exit',
                     'test -f a || { exit 1; echo x; }',
                     'test -f a || exit 1 | cat',
                     'test "$(node -e "x")" = 1 || true',
                     'test -f a || { echo x; exit 1; } | cat',
                     'for p in a b; do test -f "$p" || echo MISSING "$p"; done',
                     'for p in a b; do grep -q a "$p" || grep -q b "$p"; done'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2) lint refuses a || fallback ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'joins two checks with ||'))
        for form in ('while read x; do test -f x || echo m; done < f',
                     'for p in a b; do grep -q a "$p" || grep -q b "$p"; done | cat'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2) lint refuses a || fallback in a compound with a trailing redirect or pipe ({form})',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'joins two checks with ||'))
        # (k2b) grep -P is vacuous on macOS: refused; portable forms pass
        for form in ("! cat x | grep -P '\\x{2014}'", "! grep -qP 'a' x", "! grep --perl-regexp a x"):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2b) lint refuses grep -P ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'uses grep -P', 'python3 -c'))
        d = task(plan=PLAN.replace('- one works', '- `! cat x | grep -E "a|b"`\n- `! python3 -c "import sys; sys.exit(0)"`\n- `grep -c P x`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2b) portable guard forms lint ok', rc == 0 and out.strip() == 'steps lint: ok')
        # (k2q) T-0660: a quantified prose criterion with no command is refused; one with a command span or one
        # naming an enumeration passes
        d = task(plan=PLAN.replace('- one works', '- meta.ts lists every public prop'))
        refused('(k2q) lint refuses a quantified prose criterion with no command', ['lint', str(d / 'planner-L2.md')],
                d, needles=('plan defect', 'quantified prose criterion has no command', 'every public prop'))
        for form in ('- every prop is listed: `node check.mjs`',
                     '- enumerate every public prop as k of N with a source line'):
            d = task(plan=PLAN.replace('- one works', form))
            rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(k2q) lint passes a quantified criterion with a command or an enumeration ({form})',
                  rc == 0 and out.strip() == 'steps lint: ok')
        for form, warned in (('any relative link', True), ('every link', True), ('ALL links', True),
                             ('all 12 links', False), ('every link\n  under `docs/`', False),
                             ('any link in the manifest', False), ('all formats: PDF, SVG', False),
                             ('small links', False), ('any link mentioned by T-1410', True)):
            d = task(plan=PLAN.replace('- one works', '- Check ' + form + ' with `python3 check.py`'))
            rc, out, err = run_main(['lint', str(d / 'planner-L2.md')])
            check(f'(limit) advisory lint for {form}', rc == 0 and out.strip() == 'steps lint: ok'
                  and ('criterion needs a limit' in err) == warned)
        # (k2d) T-0617: a git command agents/verifier.md rule 3 forbids is refused in command text; quoted
        # text, read-only git, and git worktree add --detach pass
        for form in ('s=$(git stash create); test -n "$s"', 'git -C x checkout main', 'git reset --hard HEAD',
                     'git restore a', 'git commit -m x', 'test -n "$(git stash list)"'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k2d) lint refuses a forbidden git command ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'agents/verifier.md rule 3'))
        d = task(plan=PLAN.replace('- one works', '- `s=$(git stash create); test -n "$s"`'))
        refused('(k2d) the refusal names git stash', ['lint', str(d / 'planner-L2.md')], d,
                needles=('plan defect', 'git stash', 'agents/verifier.md rule 3'))
        # (k2s) T-0666: git stash or --autostash in a step's ### Do is refused; a clean Do passes
        for form in ('run git merge --autostash main', 'git stash push'):
            d = task(plan=PLAN.replace('Do one.', form))
            refused(f'(k2s) lint refuses a stash in ### Do ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', '### Do runs git stash or --autostash', form))
        d = task(plan=PLAN.replace('Do one.', 'run git merge main, then git status'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2s) a clean Do lints ok', rc == 0 and out.strip() == 'steps lint: ok')
        ok_git = ['git diff --check', "grep -qF 'git stash list' x", 'grep -qF "git checkout" x',
                  'git worktree add --detach "$t" HEAD', 'git log -1 && git show HEAD && git rev-parse HEAD',
                  'git status --porcelain -- x', 'git restore-x']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{x}`' for x in ok_git)))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2d) read-only git, git worktree add --detach, and quoted git words lint ok',
              rc == 0 and out.strip() == 'steps lint: ok')
        # (k2c) a tests: line names exact repo-relative files (T-0395); a directory, glob, absolute path, or .. is refused
        for form in ('tests/', 'tests/*.sh', '/abs/a.sh', '../a.sh'):
            d = task(plan=PLAN.replace('- one works', f'- one works\ntests: tests/ok.sh, {form}'))
            refused(f'(k2c) lint refuses a tests: entry ({form})', ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'not an exact repo-relative file path'))
        d = task(plan=PLAN.replace('- one works', '- one works\n- tests: `tests/a.sh`, tests/b.sh'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2c) exact test files lint ok and parse as declared',
              rc == 0 and out.strip() == 'steps lint: ok'
              and declared_tests('- tests: `tests/a.sh`, ./tests/b.sh\n') == (['tests/a.sh', 'tests/b.sh'], []))
        form = 'while read x; do test -f x || exit 1; done < f'
        d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) a fail-fast loop with a trailing redirect is a command span and lints ok',
              rc == 0 and out.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == [form])
        check('(k2) prose `for each file done < f` with a trailing redirect stays a non-command',
              not is_command('for each file done < f'))
        sub = '( r=$PWD; cd /tmp && test -d "$r" )'
        check('(k2) T-1007: a subshell span starting with ( is a command span; prose `(see above) the output` is not',
              line_spans(f'- (red) `{sub}` exits 0') == [sub] and is_command('(cd x && ls) 2>&1 | tail -1')
              and not is_command('(see above) the output') and not is_command('( see above )'))
        d = task(plan=PLAN.replace('- one works', '- `for each changed file`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k2) prose `for each changed file` stays a non-command span: lint ok',
              rc == 0 and out.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == [])

        # (k3) a criterion that pins a commit sha (bare, and in a <sha>..HEAD range): lint and split refuse
        sha = '3f9c' + '2ab'
        for form in (f'git diff --quiet {sha} -- src', f'git diff --quiet {sha}..HEAD -- src'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k3) split refuses a criterion that pins a commit sha ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'pins a commit sha fixed at plan time'))
            refused(f'(k3) lint refuses a criterion that pins a commit sha ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'pins a commit sha'))

        # (k3) the ancestry form is exempt; a second pinned sha beside it is still refused
        d = task(plan=PLAN.replace('- one works', f'- `git merge-base --is-ancestor {sha} HEAD`'))
        rc, out, _ = run_main(['lint', str(d / 'planner-L2.md')])
        rc2, _, _ = run_main(['split', str(d)])
        check('(k3) is-ancestor <sha> HEAD pass: lint ok and split writes the step',
              rc == 0 and out.strip() == 'steps lint: ok' and rc2 == 0
              and (d / 'step-1' / 'handoff.md').is_file())
        sha2 = 'e81d' + '04c'
        d = task(plan=PLAN.replace('- one works',
                                   f'- `git merge-base --is-ancestor {sha} HEAD && git diff --quiet {sha2} -- src`'))
        refused('(k3) is-ancestor plus a second pinned sha: refuse with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'pins a commit sha'))

        # (k4) a glob count compared with a fixed number: lint and split refuse
        d = task(plan=PLAN.replace('- one works', '- `test "$(ls .sdlc/*/handoff.md | wc -l)" -eq 26`'))
        refused('(k4) split refuses a glob count compared with a fixed number, writes nothing',
                ['split', str(d)], d,
                needles=('plan defect', 'step 1', 'compares a count over a changing set with a fixed number'))
        refused('(k4) lint refuses a glob count compared with a fixed number with plan defect',
                ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'fixed number'))

        # (k5) HEAD-relative git, %H, a single-file count, a glob count -eq 0, and the merge-step
        # two-parent criterion pass
        ok_spans = ['git diff --quiet HEAD -- src', 'git log -1 --format=%H HEAD~1',
                    'test "$(grep -c foo x.txt)" -eq 2', 'test "$(ls .sdlc/*/handoff.md | wc -l)" -eq 0',
                    'test "$(git rev-list --parents -n1 HEAD | wc -w)" -eq 3']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k5) HEAD, %H, single-file count, glob count -eq 0, and two-parent check pass: '
              'no pins a commit sha, no fixed number finding',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok')

        # (k6) a criterion that requires a clean porcelain status: lint and split refuse
        st = 'git ' + 'status'
        for form in (f'test -z "$({st} --porcelain)"', f'test -z "$({st} -s)"',
                     f'test "$({st} --porcelain | wc -l)" -eq 0'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k6) split refuses a criterion that requires a clean porcelain status ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'clean porcelain status'))
            refused(f'(k6) lint refuses a criterion that requires a clean porcelain status ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'clean porcelain status'))
        ok_spans = ['git diff --quiet HEAD -- src', 'test -z "$(git ls-files --others --exclude-standard -- src)"',
                    f'test -z "$({st} --porcelain -- src)"', '! git rev-parse -q --verify MERGE_HEAD']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k6) diff HEAD, untracked ls-files, path-scoped status, and no MERGE_HEAD pass lint',
              rc2 == 0 and out2.strip() == 'steps lint: ok')

        # (k8) a criterion that requires a clean whole-tree diff: lint and split refuse; a pathspec, a
        # commit-to-commit range, a negated --quiet, a plain listing, and diff-tree pass
        df = 'git ' + 'diff'
        for form in (f'{df} --quiet', f'{df} --exit-code HEAD', f': "${{SDLC_BASE_SHA:?}}" && {df} --quiet "$SDLC_BASE_SHA"',
                     f'test -z "$({df} --name-only HEAD)"'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k8) split refuses a criterion that requires a clean whole-tree diff ({form}), writes nothing',
                    ['split', str(d)], d, needles=('plan defect', 'step 1', 'clean whole-tree diff'))
            refused(f'(k8) lint refuses a criterion that requires a clean whole-tree diff ({form}) with plan defect',
                    ['lint', str(d / 'planner-L2.md')], d, needles=('plan defect', 'clean whole-tree diff'))
        ok_spans = [f'{df} --quiet HEAD -- src', f'{df} --quiet HEAD~1 HEAD', f'{df} --exit-code main...HEAD',
                    f'! {df} --quiet', f'{df} --name-only HEAD', f'{df}-tree --cc HEAD']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k8) a pathspec, a two-commit range, a negated --quiet, a listing, and diff-tree pass lint',
              rc2 == 0 and out2.strip() == 'steps lint: ok')

        # (k7) a bare name=value assignment is not a comparison; = == != comparisons still refuse
        ok_spans = ['n=26; ls .sdlc/*/handoff.md | wc -l', 'export N=26; find . -name "*.md" | grep -c md']
        d = task(plan=PLAN.replace('- one works', '\n'.join(f'- `{s}`' for s in ok_spans)))
        rc, _, _ = run_main(['split', str(d)])
        rc2, out2, _ = run_main(['lint', str(d / 'planner-L2.md')])
        check('(k7) a bare n=26 assignment beside a glob count passes: split and lint ok',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and rc2 == 0
              and out2.strip() == 'steps lint: ok'
              and command_spans(parse_steps(d / 'planner-L2.md')[1]) == ok_spans)
        for form in ('[ "$(ls x* | wc -l)" = 26 ]', '[ "$(ls x* | wc -l)" == 26 ]',
                     '[ "$(ls x* | wc -l)" != 26 ]', 'n=26; ls x* | wc -l | grep -q x; [ "$n" == 26 ]'):
            d = task(plan=PLAN.replace('- one works', f'- `{form}`'))
            refused(f'(k7) lint refuses a glob count compared with a fixed number ({form})',
                    ['lint', str(d / 'planner-L2.md')], d,
                    needles=('plan defect', 'compares a count over a changing set with a fixed number'))

        # (l) a broken command under ### Do is not a criterion
        d = task(plan=PLAN.replace('Do one.', BROKEN_CRITERION))
        rc, _, _ = run_main(['split', str(d)])
        check('(l) a broken command under ### Do is ignored: split writes normally',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file())

        # (m) a broken command inside a ``` fence under the criteria is skipped
        d = task(plan=PLAN.replace('- one works', f'- one works\n```\n{BROKEN_CRITERION}\n```'))
        rc, _, _ = run_main(['split', str(d)])
        check('(m) a broken command inside a ``` fence is skipped: split writes normally',
              rc == 0 and (d / 'step-1' / 'handoff.md').is_file() and (d / 'step-2' / 'handoff.md').is_file())
