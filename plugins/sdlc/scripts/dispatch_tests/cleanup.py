import contextlib
import dispatch
import io
import os
import shutil
import subprocess
import time
import wtroot
from dispatch import remove_tmp, sweep_tmp


def register_selftest(cases, case, init_repo):
    @cases(8)
    def case_tmp_guard():
        from . import tmp
        # T-1283: remove_tmp keeps a prefix with a locked, used or foreign checkout and names why; the run's own edited and detached trees go
        top, other = tmp / 'guard', tmp / 'guard-other'
        init_repo(top)
        init_repo(other)
        root = wtroot.tmp_root(top)
        g = lambda cwd, *a: subprocess.run(['git', '-C', str(cwd), *a], check=True, capture_output=True, text=True).stdout  # noqa: E731

        def fixture(n):
            for k in ('locked', 'used', 'foreign', 'own'):
                g(other if k == 'foreign' else top, 'worktree', 'add', '--detach', *(['--lock'] if k == 'locked' else []), str(root / (n + k) / 'w'), 'HEAD')
                (root / (n + k) / 'w' / 'edit.txt').write_text('edited\n')
            g(root / (n + 'own') / 'w', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-q', '--allow-empty', '-m', 'only here')

        def clean(n):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                remove_tmp(str(top), str(root / n))
            return err.getvalue()
        fixture('a-')
        user = subprocess.Popen(['sleep', '120'], cwd=str(root / 'a-used' / 'w'))
        try:
            for k, why in (('locked', 'is locked'), ('used', 'in use by pid %d' % user.pid), ('foreign', 'does not register')):
                was, said = (g(top, 'worktree', 'list', '--porcelain'), g(other, 'worktree', 'list', '--porcelain')), clean('a-' + k)
                case('T-1283 remove_tmp keeps a prefix with a %s checkout, its registration and its edit, and says why: %r' % (k, said),
                     (root / ('a-' + k) / 'w' / 'edit.txt').is_file() and 'kept %s: ' % (root / ('a-' + k)) in said and why in said
                     and was == (g(top, 'worktree', 'list', '--porcelain'), g(other, 'worktree', 'list', '--porcelain')))
        finally:
            user.kill()
            user.wait()
        said = clean('a-own')
        case('T-1283 remove_tmp still removes an edited tree at a commit of its own, with its registration: %r' % said,
             not (root / 'a-own').exists() and 'a-own' not in g(top, 'worktree', 'list') and 'kept' not in said and 'cleaned: 1 tmp' in said)
        g(top, 'worktree', 'add', '--detach', str(root / 'a-gone' / 'w'), 'HEAD')
        shutil.rmtree(root / 'a-gone')
        said = clean('a-gone')
        case('T-1283 a prefix whose folder is already gone still loses its registration: %r' % said,
             'a-gone' not in g(top, 'worktree', 'list') and 'kept' not in said)
        g(top, 'worktree', 'add', '--detach', str(root / 'a-late' / 'w'), 'HEAD')
        real_git = vars(dispatch)['git']

        def late(*a, **kw):  # someone locks the tree between the check and the removal
            if a[:2] == ('worktree', 'remove'):
                real_git('worktree', 'lock', a[-1], cwd=str(top))
            return real_git(*a, **kw)
        vars(dispatch)['git'] = late
        try:
            said = clean('a-late')
        finally:
            vars(dispatch)['git'] = real_git
        case('T-1283 a tree locked right before its removal stays, folder and all: %r' % said,
             (root / 'a-late' / 'w' / 'f.txt').is_file() and 'is locked' in said)
        fixture('b-')
        real = wtroot.scratch_block
        wtroot.scratch_block = lambda d, top, throwaway=False: (None, [])
        try:
            for k in ('locked', 'used', 'foreign'):
                clean('b-' + k)
        finally:
            wtroot.scratch_block = real
        lost = [k for k in ('locked', 'used', 'foreign') if not (root / ('b-' + k) / 'w').exists()]
        case('T-1283 control: without the guard remove_tmp loses all three, got %r' % lost, lost == ['locked', 'used', 'foreign'])

        # the sweep of record names each folder it keeps for what it holds, up to UNMARKED_LISTED, then counts; live and recent ones are silent
        def swept():
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                sweep_tmp(str(top), None)
            return err.getvalue().splitlines()
        gone, now = 2147483646, time.time()
        shutil.rmtree(root)
        for n, pid, at in (('live', os.getpid(), 1), ('recent', gone, now)):
            wtroot.mark(root / n, pid, now=at)
        silent = swept()
        for i in range(5):
            if i == 1:
                one = swept()
            wtroot.mark(root / ('kept%d' % i), gone, now=1)
            g(top, 'worktree', 'add', '--detach', str(root / ('kept%d' % i) / 'w'), 'HEAD')
            (root / ('kept%d' % i) / 'w' / 'edit.txt').write_text('edited\n')
        many = swept()
        case('T-1283 record names nothing for a live and a recent folder, got %r' % silent, silent == [])
        case('T-1283 one edited expired folder: one line with its path and the reason, got %r' % one,
             len(one) == 1 and 'kept %s: ' % (root / 'kept0') in one[0] and 'edit.txt' in one[0])
        case('T-1283 five of them: three lines, then a count of 5, got %r' % many,
             len(many) == 4 and sum('edit.txt' in x for x in many) == 3 and 'kept: 5 folders left in place, 2 not listed' in many[3])
