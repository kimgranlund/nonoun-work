#!/usr/bin/env python3
"""What a gate receipt covers: the tree, the command and the folder of one `gate_lock.py run --receipt` (T-1269, #633).

Usage: gate_receipt.py covers [--cwd DIR] [--tree TREE-ISH] [--json] -- <cmd...>
       gate_receipt.py selftest

  covers    exit 0 and print `covered: <receipt>` and `log: <log>` when a green receipt covers the command in DIR
            (default: here) for the working tree (or the tree of --tree); exit 1 and print `run it: <reason>` when none
            does; exit 2 on a usage error. It runs nothing and changes no file.

Receipts: every `gate_lock.py run --receipt [FILE]` writes `<gate state root>/receipts/<id>.json` and the output beside
it as `<id>.log`, plus a copy of the JSON at FILE. All worktrees of a repository on this host share the folder; files
older than a week are removed by the next write. A receipt records `repo` (the common git dir), `tree` and `tree_after`
(check_select.snapshot just before the command starts and after it ends: tracked and untracked files, not ignored ones),
`command`, `folder` (relative to the top), `host`, `finished_at` and `log`. A tree with content git cannot hash into the
id (a dirty submodule or nested repository, a file hidden by assume-unchanged or skip-worktree) is recorded as null with
`tree_why`, and covers nothing.

A receipt covers a tree and a command when all of these hold; the first that does not is the reason:
  the same repository, command, folder, tree and host; the command ran to its end with exit 0; the tree was the same after
  the run; the log exists, is not empty and shows tests ran (VACUOUS_GATE); it finished at most 24 hours ago.
The newest receipt that matches the tree and command decides, so a later red run voids an earlier green one; a run that
never started binds no tree, so it says nothing. `bash -c '<plain words>'` and the same plain words are one command, because the merge
step runs its gates through bash -c; anything a shell would interpret must match exactly.
`gate_receipts: off` in .sdlc/config (the tree's or the main checkout's) turns reuse off.

Limits: ignored files (node_modules, caches), the environment and tool versions are not in the id. A receipt is evidence
from the side that ran the command and is not protected against a forged file. A release reads none: check.sh and
`gate_lock.py run` always run the command.
"""
import argparse, contextlib, json, os, pathlib, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MAX_AGE = 24 * 3600
KEEP = 7 * 24 * 3600
LOG_TAIL = 1 << 20
VACUOUS_GATE = re.compile(r'\bRan 0 tests\b|\bno tests ran\b|\bcollected 0 items\b', re.M)  # fanout.py uses it too
INSTALL_WORDS = re.compile(r'\b(npm (ci|install|i)|pnpm (i|install)|yarn( install)?|bun install)\b')  # fanout.py uses it too
PLAIN = re.compile(r'[A-Za-z0-9_@%+:,./-]+( +[A-Za-z0-9_@%+:,./=-]+)*')


def git(cwd, *args):
    return subprocess.run(['git', '-C', str(cwd), *args], capture_output=True, text=True, errors='replace', check=True).stdout


def canonical(cmd):
    """The argv a command is compared by: `bash -c 'npm test'` is `npm test`; shell syntax stays as written."""
    if len(cmd) == 3 and cmd[0] == 'bash' and cmd[1] == '-c' and PLAIN.fullmatch(cmd[2]):  # PLAIN-ONLY
        return cmd[2].split()
    return list(cmd)


def unhashed(top, tree):
    """Why the tree id misses content of the working tree, or ''."""
    for line in git(top, 'ls-files', '-v', '-z').split('\0'):
        if line and (line[0].islower() or (line[0] == 'S' and os.path.lexists(os.path.join(top, line[2:])))):
            return f'git does not look at {line[2:]} (assume-unchanged or skip-worktree)'
    for line in git(top, 'ls-tree', '-r', '-z', tree).split('\0'):
        if line.startswith('160000 '):
            path = line.split('\t', 1)[1]
            sub = os.path.join(top, path)
            if os.path.exists(os.path.join(sub, '.git')) and git(sub, 'status', '--porcelain', '--ignore-submodules=none').strip():
                return f'the nested repository {path} has uncommitted changes'
    return ''


def place(cwd):
    """(repo, top, folder) of a directory; raises CalledProcessError or OSError outside a git work tree."""
    top = os.path.realpath(git(cwd, 'rev-parse', '--show-toplevel').rstrip('\n'))
    common = os.path.realpath(os.path.join(str(cwd), git(cwd, 'rev-parse', '--git-common-dir').rstrip('\n')))
    return common, top, os.path.relpath(os.path.realpath(str(cwd)), top)


def tree_id(top):
    """(tree, why): the id of the working tree, or (None, reason)."""
    import check_select  # same scripts/ dir: the one tree snapshot
    try:
        tree = check_select.snapshot(top)[1]
        why = unhashed(top, tree)
        return (None, why) if why else (tree, '')  # UNHASHED
    except (OSError, subprocess.SubprocessError) as e:
        return None, 'git cannot hash the tree: ' + (' '.join(str(getattr(e, 'stderr', '') or e).split())[:200])


# ---- writing: gate_lock.py run --receipt ---------------------------------------------------------------------

class Receipt:
    """One run's receipt. gate_lock calls begin() just before the command starts, tee(child) once it runs, and
    write(d) after its process group is gone. No failure here ever changes the run's exit status."""

    def __init__(self, path, cmd, state):
        self.path, self.cmd, self.cwd = path, list(cmd), os.getcwd()
        self.id = secrets.token_hex(16)
        self.store = pathlib.Path(state) / 'receipts' if state else None
        self.bound = {'repo': None, 'folder': None, 'tree': None}
        self.log = self.file = None
        self.threads, self.mutex = [], threading.Lock()

    def begin(self):
        """Bind the tree as the command will see it and open the log; returns Popen's stream arguments."""
        try:
            repo, self.top, folder = place(self.cwd)
            tree, why = tree_id(self.top)
            self.bound = {'repo': repo, 'folder': folder, 'tree': tree}
            if why:
                self.bound['tree_why'] = why
        except (OSError, subprocess.SubprocessError):
            self.bound['tree_why'] = 'not in a git work tree'
        try:
            if self.store:
                self.store.mkdir(parents=True, exist_ok=True)
                self.file = open(self.store / f'{self.id}.log', 'wb', buffering=0)
                self.log = str(self.store / f'{self.id}.log')
        except OSError as e:
            print(f'gate_lock: no receipt log: {e.strerror or e}', file=sys.stderr)
        return {'stdout': subprocess.PIPE, 'stderr': subprocess.PIPE} if self.file else {}

    def tee(self, child):
        """Copy the command's output to the log and on to this process's own stdout and stderr."""
        def pump(src, fd):
            while True:
                data = os.read(src.fileno(), 1 << 16)
                if not data:
                    return
                with self.mutex:
                    with contextlib.suppress(OSError, ValueError):
                        self.file.write(data)
                    with contextlib.suppress(OSError):  # a closed reader stops the copy, never the command
                        while data:
                            data = data[os.write(fd, data):]
        if self.file:
            for src, fd in ((child.stdout, 1), (child.stderr, 2)):
                t = threading.Thread(target=pump, args=(src, fd), daemon=True)
                t.start()
                self.threads.append(t)

    def write(self, d):
        for t in self.threads:
            t.join(5)
        if self.file:
            self.file.close()
        if self.bound['tree']:
            self.bound['tree_after'], why = tree_id(self.top)
            if why:
                self.bound['tree_why'] = why
        d = dict(d, command=self.cmd, host=socket.gethostname(), finished_at=time.time(), log=self.log, **{
            **self.bound, 'repo': self.bound['repo'] or d.get('repo')})
        text = json.dumps(d, sort_keys=True)
        if self.store:
            try:
                self.store.mkdir(parents=True, exist_ok=True)
                for f in self.store.iterdir():
                    with contextlib.suppress(OSError):
                        if time.time() - f.stat().st_mtime > KEEP:
                            f.unlink()
                tmp = self.store / f'{self.id}.tmp'
                tmp.write_text(text)
                os.replace(tmp, self.store / f'{self.id}.json')
            except OSError as e:
                print(f'gate_lock: cannot store the receipt: {e.strerror or e}', file=sys.stderr)
        if self.path:
            try:
                pathlib.Path(self.path).write_text(text)
            except OSError as e:
                print(f'gate_lock: cannot write receipt {self.path}: {e.strerror or e}', file=sys.stderr)


# ---- reading: covers and the merge step ----------------------------------------------------------------------

def reuse_off(repo, top, dirs=()):
    """The config file that turns reuse off, or None. Any value but `on` is off."""
    dirs = [*dirs, os.path.join(top, '.sdlc')]
    if os.path.basename(repo) == '.git':
        dirs.append(os.path.join(os.path.dirname(repo), '.sdlc'))
    for d in dirs:
        try:
            text = pathlib.Path(d, 'config').read_text(encoding='utf-8')
        except (OSError, ValueError):
            continue
        m = re.search(r'^\s*gate_receipts\s*:\s*([^#\n]*)', text, re.M)
        if m and m.group(1).strip().lower() != 'on':
            return os.path.join(str(d), 'config')
    return None


def stored(state):
    out = []
    for f in pathlib.Path(state, 'receipts').glob('*.json'):
        try:
            r = json.loads(f.read_text())
            if isinstance(r, dict) and isinstance(r.get('command'), list) and isinstance(r.get('finished_at'), (int, float)):
                out.append(dict(r, receipt=str(f)))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda r: r['finished_at'], reverse=True)


def quality(r):
    """Why a receipt that matches the tree and command is not green evidence, or ''."""
    if r.get('outcome') not in ('ok', 'child_failed'):  # STOPPED
        return f"the run was stopped ({r.get('outcome')})"
    if r['outcome'] != 'ok' or r.get('rc') != 0:  # RED
        return f"the run was red (exit {r.get('rc')})"
    if r.get('tree_after') != r['tree']:  # CHANGED
        return 'the tree changed during the run' if r.get('tree_after') else f"the tree after the run is unknown: {r.get('tree_why')}"
    try:
        with open(r.get('log') or '', 'rb') as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - LOG_TAIL))
            text = f.read().decode('utf-8', errors='replace')
    except OSError:
        return f"the log is missing ({r.get('log')})"  # NO-LOG
    if not text.strip():  # EMPTY-LOG
        return 'the run was empty: its log has no output'
    if VACUOUS_GATE.search(text):  # NO-TESTS
        return 'the run was empty: its log says no tests ran'
    age = time.time() - r['finished_at']
    if not -60 <= age <= MAX_AGE:  # AGE
        return f'the receipt is {age / 3600:.1f} hours old, over {MAX_AGE // 3600}' if age > 0 else 'the receipt is from the future'
    return ''


def covers(cmd, cwd='.', tree=None, config_dirs=()):
    """(receipt, '') when a green receipt covers cmd in cwd, else (None, reason)."""
    import gate_lock  # same scripts/ dir: the state root
    try:
        repo, top, folder = place(cwd)
    except (OSError, subprocess.SubprocessError):
        return None, 'not in a git work tree'
    off = reuse_off(repo, top, config_dirs)
    if off:
        return None, f'reuse is off (gate_receipts: in {off})'
    try:
        got = stored(gate_lock.state_root())
    except gate_lock.GateError as e:
        return None, str(e)
    host, want = socket.gethostname(), canonical(cmd)
    steps = ((lambda r: r.get('repo') == repo, 'no receipt for this repository'),  # REPO
             (lambda r: canonical(r['command']) == want, 'no receipt for this command'),  # COMMAND
             (lambda r: r.get('folder') == folder, f'no receipt for this command in folder {folder}'),  # FOLDER
             (lambda r: r.get('host') == host, f'no receipt from this host ({host})'))  # HOST
    for keep, reason in steps:
        got = [r for r in got if keep(r)]
        if not got:
            return None, reason
    if tree is None:
        tree, why = tree_id(top)
        if why:
            return None, why
    same = [r for r in got if r.get('tree') == tree]  # TREE
    if not same:
        last = got[0]
        return None, f"no receipt for tree {tree[:12]}: the newest one is for " + (
            last['tree'][:12] if last.get('tree') else f"no tree ({last.get('tree_why')})") + f" ({last['receipt']})"
    why = quality(same[0])
    return (None, f"{why} ({same[0]['receipt']})") if why else (same[0], '')


def reuse(wt, gates, config_dirs=()):
    """The receipt that stands in for gates[0] in the worktree wt, or None. gates is that gate and every one still to
    run after it: a gate that installs is skipped only when no later gate needs what it installs."""
    def one(gate):
        return covers(['bash', '-c', gate], wt, config_dirs=config_dirs)[0]
    got = one(gates[0])
    if got and INSTALL_WORDS.search(gates[0]) and not all(one(g) for g in gates[1:]):  # INSTALL
        return None
    return got


def cmd_covers(argv):
    cut = argv.index('--') if '--' in argv else len(argv)
    ap = argparse.ArgumentParser(prog='gate_receipt.py covers', description='Does a green receipt cover this tree and command?')
    ap.add_argument('--cwd', default='.', help='the folder the command runs in (default: here)')
    ap.add_argument('--tree', help='a commit or tree to ask about (default: the working tree, untracked files included)')
    ap.add_argument('--json', action='store_true', help='print {covered, reason, receipt, log, finished_at}')
    a = ap.parse_args(argv[:cut])
    cmd = argv[cut + 1:]
    if not cmd:
        print('gate_receipt.py covers: no command after --', file=sys.stderr)
        return 2
    tree = None
    if a.tree:
        try:
            tree = git(a.cwd, 'rev-parse', '--verify', '-q', '--end-of-options', a.tree + '^{tree}').strip()
        except (OSError, subprocess.SubprocessError):
            print(f'gate_receipt.py covers: {a.tree} names no tree', file=sys.stderr)
            return 2
    r, why = covers(cmd, a.cwd, tree)
    if a.json:
        print(json.dumps({'covered': bool(r), 'reason': why, **{k: r[k] if r else None for k in ('receipt', 'log', 'finished_at')}}))
    elif r:
        print(f"covered: {r['receipt']}\nlog: {r['log']}")
    else:
        print(f'run it: {why}')
    return 0 if r else 1


# ---- selftest ------------------------------------------------------------------------------------------------

class Box:
    """A disposable repository, a private gate state root, and the scripts under test (a mutant folder or this one)."""

    def __init__(self, base, scripts):
        self.base, self.scripts, self.top = base, scripts, base / 'repo'
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(('SDLC_GATE_', 'GIT_'))}
        (base / 'load').write_text('0\n')
        self.env.update(SDLC_GATE_DIR=str(base / 'state'), SDLC_GATE_LOAD_FILE=str(base / 'load'), TMPDIR=str(base),
                        SDLC_GATE_RAM_MB='16384')
        (self.top / 'sub').mkdir(parents=True)
        self.git('init', '-q', '-b', 'main')
        self.write('.gitignore', 'ignored\n')
        self.write('a.txt', 'one\n')
        self.write('sub/b.txt', 'b\n')
        self.commit()

    def git(self, *args, cwd=None):
        return subprocess.run(['git', '-C', str(cwd or self.top), '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args],
                              env=self.env, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, msg='c'):
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', msg)

    def write(self, name, text):
        (self.top / name).write_text(text)

    def sh(self, name, *args, cwd=None, **env):
        return subprocess.run([sys.executable, str(self.scripts / name), *args], cwd=str(cwd or self.top),
                              env=dict(self.env, **env), capture_output=True, text=True, timeout=60)

    def run(self, *cmd, cwd=None, opts=(), **env):
        return self.sh('gate_lock.py', 'run', '--receipt', *opts, '--', *(cmd or CMD), cwd=cwd, **env)

    def ask(self, *cmd, cwd=None, opts=()):
        r = self.sh('gate_receipt.py', 'covers', *opts, '--', *(cmd or CMD), cwd=cwd)
        return r.returncode, (r.stdout + r.stderr).strip()

    def edit(self, **changes):
        """Rewrite fields of the newest receipt (a fixture, not a forged proof)."""
        f = max((self.base / 'state' / 'receipts').glob('*.json'), key=lambda p: p.stat().st_mtime_ns)
        f.write_text(json.dumps(dict(json.loads(f.read_text()), **changes)))

    def last(self):
        f = max((self.base / 'state' / 'receipts').glob('*.json'), key=lambda p: p.stat().st_mtime_ns)
        return json.loads(f.read_text())


CMD = ('echo', 'checked')


def says(got, want):
    """[] when covers answered `run it` with the wanted reason."""
    return [] if got[0] == 1 and got[1].startswith('run it: ') and want in got[1] else [f'wanted run it: ...{want}, got {got}']


def is_covered(got):
    return [] if got[0] == 0 and got[1].startswith('covered: ') and '\nlog: ' in got[1] else [f'wanted covered, got {got}']


def case_green(b):
    r = b.run(cwd=b.top / 'sub', opts=[str(b.base / 'copy.json')])
    rec, bad = json.loads((b.base / 'copy.json').read_text()), []
    want = {'command': list(CMD), 'folder': 'sub', 'repo': os.path.realpath(b.top / '.git'), 'host': socket.gethostname(),
            'tree': b.git('rev-parse', 'HEAD^{tree}'), 'tree_after': b.git('rev-parse', 'HEAD^{tree}')}
    bad += [f'receipt {k} is {rec.get(k)!r}, wanted {v!r}' for k, v in want.items() if rec.get(k) != v]
    if not abs(time.time() - rec.get('finished_at', 0)) < 60:
        bad.append(f'finish time {rec.get("finished_at")}')
    if r.stdout != 'checked\n' or pathlib.Path(rec['log']).read_text() != 'checked\n':
        bad.append(f'the output did not reach both the caller and the log: {r.stdout!r}')
    bad += is_covered(b.ask(cwd=b.top / 'sub'))
    b.commit('the same content, another commit')
    bad += is_covered(b.ask(cwd=b.top / 'sub', opts=['--tree', 'HEAD']))
    b.git('worktree', 'add', '-q', '--detach', str(b.base / 'wt'))
    return bad + is_covered(b.ask(cwd=b.base / 'wt' / 'sub'))


def case_tree(b):
    b.run()
    b.write('a.txt', 'two\n')
    bad = says(b.ask(), 'no receipt for tree')
    b.write('a.txt', 'one\n')
    b.write('new.txt', 'untracked\n')
    bad += says(b.ask(), 'no receipt for tree')
    (b.top / 'new.txt').unlink()
    b.write('ignored', 'x\n')
    return bad + is_covered(b.ask())


def case_racy(b):
    """A same-size edit in the second the index was written still changes the tree id (checkStat minimal: whole seconds)."""
    b.git('config', 'core.checkStat', 'minimal')
    old = (1_600_000_000, 1_600_000_000)
    os.utime(b.top / 'a.txt', old)
    b.git('update-index', '--refresh')
    os.utime(b.top / '.git' / 'index', old)
    b.run()
    b.write('a.txt', 'two\n')
    os.utime(b.top / 'a.txt', old)
    return says(b.ask(), 'no receipt for tree')


def case_hidden(b):
    b.git('update-index', '--assume-unchanged', 'a.txt')
    b.write('a.txt', 'two\n')
    b.run()
    return says(b.ask(), 'assume-unchanged')


def case_nested(b):
    n = b.top / 'nested'
    n.mkdir()
    b.git('init', '-q', cwd=n)
    (n / 'x').write_text('1\n')
    b.git('add', '-A', cwd=n)
    b.git('commit', '-q', '-m', 'n', cwd=n)
    b.run()
    bad = is_covered(b.ask())
    (n / 'x').write_text('2\n')
    b.run()
    return bad + says(b.ask(), 'nested repository nested')


def case_changed(b):
    cmd = ('sh', '-c', 'echo ran; echo x >>a.txt')
    b.run(*cmd)
    after = b.ask(*cmd)
    b.write('a.txt', 'one\n')
    return says(b.ask(*cmd), 'the tree changed during the run') + says(after, 'no receipt for tree')


def case_command(b):
    b.run()
    return says(b.ask('echo', 'other'), 'no receipt for this command')


def case_plain(b):
    b.run()
    bad = is_covered(b.ask('bash', '-c', 'echo checked'))
    b.run('echo', '$HOME')
    return bad + says(b.ask('bash', '-c', 'echo $HOME'), 'no receipt for this command')


def case_folder(b):
    b.run()
    return says(b.ask(cwd=b.top / 'sub'), 'no receipt for this command in folder sub')


def case_repo(b):
    b.run()
    b.git('clone', '-q', str(b.top), str(b.base / 'other'))
    return says(b.ask(cwd=b.base / 'other'), 'no receipt for this repository')


def case_host(b):
    b.run()
    b.edit(host='elsewhere')
    return says(b.ask(), 'no receipt from this host')


def case_red(b):
    flag = b.base / 'flag'
    cmd = ('sh', '-c', f'echo ran; test ! -e {flag}')
    b.run(*cmd)
    if b.run(*cmd, opts=['--need', 'compute_units=99']).returncode != 3:
        return ['a need over the capacity was not refused']
    bad = is_covered(b.ask(*cmd))  # a run that never started says nothing
    flag.touch()
    b.run(*cmd)
    return bad + says(b.ask(*cmd), 'the run was red (exit 1)')


def case_stopped(b):
    cmd = ('sh', '-c', 'echo ran; kill -9 $$')
    b.run(*cmd)
    return says(b.ask(*cmd), 'the run was stopped (signal)')


def case_empty(b):
    b.run('true')
    return says(b.ask('true'), 'its log has no output')


def case_no_tests(b):
    b.run('echo', 'Ran 0 tests in 0.0s')
    return says(b.ask('echo', 'Ran 0 tests in 0.0s'), 'no tests ran')


def case_log(b):
    b.run()
    os.unlink(b.last()['log'])
    return says(b.ask(), 'the log is missing')


def case_age(b):
    b.run()
    b.edit(finished_at=time.time() - 23.9 * 3600)
    bad = is_covered(b.ask())
    b.edit(finished_at=time.time() - 24.1 * 3600)
    return bad + says(b.ask(), 'hours old, over 24')


def case_config(b):
    b.git('worktree', 'add', '-q', '--detach', str(b.base / 'wt'))
    (b.top / '.git' / 'info' / 'exclude').write_text('.sdlc/\n')
    b.run()
    bad = is_covered(b.ask(cwd=b.base / 'wt'))
    (b.top / '.sdlc').mkdir()
    b.write('.sdlc/config', 'gate_receipts: off  # this repository runs every gate\n')
    return bad + says(b.ask(), 'reuse is off') + says(b.ask(cwd=b.base / 'wt'), 'reuse is off')


def case_always_runs(b):
    """`gate_lock.py run` never answers from a receipt, which is what a release relies on."""
    count = b.base / 'count'
    cmd = ('sh', '-c', f'echo ran | tee -a {count}')
    b.run(*cmd)
    b.run(*cmd)
    n = len(count.read_text().splitlines())
    return [] if n == 2 else [f'two runs ran the command {n} time(s)']


def case_reuse(b):
    """reuse(), the merge step's question: an install gate is skipped only when no later gate still has to run."""
    install, later = 'echo npm ci', 'echo later'
    ask = ('import sys; sys.path.insert(0, sys.argv[1]); import gate_receipt as g; '
           'print([bool(g.reuse(".", sys.argv[2:])), bool(g.reuse(".", sys.argv[3:]))])')

    def got():
        return subprocess.run([sys.executable, '-c', ask, str(b.scripts), install, later], cwd=str(b.top), env=b.env,
                              capture_output=True, text=True).stdout.strip()
    b.run('bash', '-c', install)
    one = got()
    b.run('bash', '-c', later)
    two = got()
    return [] if (one, two) == ('[False, False]', '[True, True]') else [f'install reuse: {one} then {two}']


def release_bad(text):
    """The lines of check.sh that read a receipt: its commands may name only this script's own selftest."""
    return [ln.strip() for ln in text.splitlines() if not ln.lstrip().startswith('#') and 'receipt' in ln
            and not re.fullmatch(r'job fast gate_receipt python3 "\$root/scripts/gate_receipt\.py" selftest', ln.strip())]


# (label, case, file, marked line, its mutant): the case passes as shipped and fails once the rule is removed.
RULES = (
    ('a receipt records what ran and covers the same content in any worktree', case_green, 'gate_receipt.py',
     "'folder': folder, 'tree': tree}", "'folder': '.', 'tree': tree}"),
    ('another tree', case_tree, 'gate_receipt.py', "if r.get('tree') == tree]  # TREE", 'if True]  # TREE'),
    ('a same-second edit', case_racy, 'check_select.py', 'shutil.copy2(index, tmp)', 'shutil.copyfile(index, tmp)'),
    ('a hidden file', case_hidden, 'gate_receipt.py', 'return (None, why) if why else (tree, \'\')  # UNHASHED', "return tree, ''"),
    ('a dirty nested repository', case_nested, 'gate_receipt.py', 'return (None, why) if why else (tree, \'\')  # UNHASHED', "return tree, ''"),
    ('a tree changed during the run', case_changed, 'gate_receipt.py', "if r.get('tree_after') != r['tree']:  # CHANGED", 'if False:'),
    ('another command', case_command, 'gate_receipt.py', "canonical(r['command']) == want", 'True'),
    ('shell syntax is not a plain command', case_plain, 'gate_receipt.py', 'and PLAIN.fullmatch(cmd[2]):  # PLAIN-ONLY', 'and True:'),
    ('another folder', case_folder, 'gate_receipt.py', "r.get('folder') == folder", 'True'),
    ('another repository', case_repo, 'gate_receipt.py', "r.get('repo') == repo", 'True'),
    ('another host', case_host, 'gate_receipt.py', "r.get('host') == host", 'True'),
    ('a red run, also after a green one', case_red, 'gate_receipt.py', "if r['outcome'] != 'ok' or r.get('rc') != 0:  # RED", 'if False:'),
    ('a stopped run', case_stopped, 'gate_receipt.py', "if r.get('outcome') not in ('ok', 'child_failed'):  # STOPPED", 'if False:'),
    ('a run with no output', case_empty, 'gate_receipt.py', 'if not text.strip():  # EMPTY-LOG', 'if False:'),
    ('a run of no tests', case_no_tests, 'gate_receipt.py', 'if VACUOUS_GATE.search(text):  # NO-TESTS', 'if False:'),
    ('a missing log', case_log, 'gate_receipt.py', "return f\"the log is missing ({r.get('log')})\"  # NO-LOG", "return ''"),
    ('a receipt over 24 hours', case_age, 'gate_receipt.py', 'if not -60 <= age <= MAX_AGE:  # AGE', 'if False:'),
    ('reuse turned off in .sdlc/config', case_config, 'gate_receipt.py', "if m and m.group(1).strip().lower() != 'on':", 'if False:'),
    ('an install gate a later gate needs', case_reuse, 'gate_receipt.py', 'if got and INSTALL_WORDS', 'if False and INSTALL_WORDS'),
    ('run always runs the command', case_always_runs, 'gate_lock.py', '    if not cmd:\n        print(\'gate_lock.py run: no command',
     '    import gate_receipt\n    if cmd and a.receipt is not None and gate_receipt.covers(cmd)[0]:\n        return 0\n'
     '    if not cmd:\n        print(\'gate_lock.py run: no command'),
)


def selftest():
    misses = []
    with tempfile.TemporaryDirectory(prefix='gate-receipt-') as td:
        td = pathlib.Path(os.path.realpath(td))

        def go(case, scripts, name):
            (td / name).mkdir()
            try:
                return case(Box(td / name, scripts))
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
                return [f'{type(e).__name__}: {e}']
        for i, (label, case, name, line, mutant) in enumerate(RULES):
            got = go(case, HERE, f'real{i}')
            misses += [f'{label}: {x}' for x in got]
            scripts = td / f'scripts{i}'
            scripts.mkdir()
            for f in ('gate_receipt.py', 'gate_lock.py', 'check_select.py'):
                shutil.copy2(HERE / f, scripts / f)
            src = (HERE / name).read_text()
            body, sep, rest = src.partition('\n# (label, case, file, marked line')  # the table quotes the lines it changes
            if body.count(line) != 1:
                misses.append(f'{label}: the rule line is in {name} {body.count(line)} times, wanted once')
                continue
            (scripts / name).write_text(body.replace(line, mutant) + sep + rest)
            got = go(case, scripts, f'mutant{i}')
            if got:
                print(f'gate_receipt selftest: red without the rule ({label}): {got[0][:150]}')
            else:
                misses.append(f'{label}: the case still passes with the rule removed')
    text = (HERE / 'check.sh').read_text()
    misses += [f'check.sh reads a receipt: {x}' for x in release_bad(text)]
    planted = 'python3 "$root/scripts/gate_receipt.py" covers -- bash check.sh && exit 0'
    if release_bad(text + '\n' + planted + '\n') != [planted]:
        misses.append('a receipt lookup planted in check.sh is not reported')
    else:
        print('gate_receipt selftest: red without the rule (check.sh reads no receipt): ' + planted[:90])
    if misses:
        print('gate_receipt selftest: FAIL', file=sys.stderr)
        for m in misses:
            print(f'  - {m}', file=sys.stderr)
        return 1
    print('gate_receipt selftest: PASS')
    return 0


def main(argv):
    if argv == ['selftest']:
        return selftest()
    if argv[:1] == ['covers']:
        return cmd_covers(argv[1:])
    asked = argv[:1] in (['-h'], ['--help'])
    print(__doc__ if asked else 'usage: gate_receipt.py covers [--cwd DIR] [--tree TREE-ISH] [--json] -- <cmd...> | selftest',
          file=sys.stdout if asked else sys.stderr)
    return 0 if asked else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
