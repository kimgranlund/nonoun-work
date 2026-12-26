#!/usr/bin/env python3
"""What a gate receipt covers: the tree, the command and the folder of one `gate_lock.py run --receipt` (T-1269, #633).

Usage: gate_receipt.py covers [--cwd DIR] [--tree TREE-ISH] [--json] -- <cmd...>
       gate_receipt.py flaky <receipt> --test NAME [--base REF] [--cwd DIR] -- <cmd that runs only that test...>
       gate_receipt.py selftest

  covers    exit 0 and print `covered: <receipt>` and `log: <log>` when a green receipt covers the command in DIR
            (default: here) for the working tree (or the tree of --tree); exit 1 and print `run it: <reason>` when none
            does; exit 2 on a usage error. It runs nothing and changes no file.
  flaky     run the failed test of a red receipt alone, once, through the queue (T-1270, #634). Exit 0: it passed and the
            receipt now covers its tree and command as `passed with 1 flaky test: <name>`. Exit 1: the receipt stays red
            (the test failed again, or another failed test has not passed alone). Exit 2 and `refused: <reason>`: nothing
            was recorded.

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
`gate_receipts: off` in the project settings (the tree's or the main checkout's) turns reuse off.

Flaky tests: the receipt keeps its red outcome and gains `failed_tests` and `alone` ([{test, failure, load_full, load_alone,
result, run}]); it counts as green only when every failed test passed alone. Refused: over 2 failed tests, a run stopped,
timed out or cut short as a whole, any unittest run (it does not say whether it stopped early), another tree, a failure that names a file changed since --base, a second try, and a log
whose failures it cannot count or name (it reads pytest, node:test, vitest, jest and playwright). The single
run must pass exactly one test and name it, so use the runner's verbose output. Each flake is kept for 14 days in
`<gate state root>/flakes.jsonl`; the second one of a test in a repository prints both failures and asks for a ticket.
It cannot see a script or make target that stops at its first failing suite (`npm test`, `bash test.sh`), or a stop-at-first-failure set in a config file.

Limits: ignored files (node_modules, caches), the environment and tool versions are not in the id. A receipt is evidence
from the side that ran the command and is not protected against a forged file. A release reads none: check.sh and
`gate_lock.py run` always run the command.
"""
import argparse, concurrent.futures, contextlib, json, os, pathlib, re, secrets, shutil, socket, subprocess, sys, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import roots  # noqa: E402  the project settings (T-1336)

MAX_AGE = 24 * 3600
KEEP = 7 * 24 * 3600
LOG_TAIL = 1 << 20
# A runner's own line, not one that quotes it (T-1295): the phrase starts the line, after at most a fanout.py `[tag] `,
# blanks, pytest's `=` rule and colour codes. No end anchor, so a carriage return is fine.
VACUOUS_GATE = re.compile(  # fanout.py uses it too
    r'^(?:\[[^\]\r\n]*\] )?'
    r'(?:[ \t=]|\x1b\[[0-9;]*m)*'
    r'(?:(?:Ran 0 tests|no tests ran)(?:\x1b\[[0-9;]*m)* in (?:\x1b\[[0-9;]*m)*\d'
    r'|(?:collecting \.\.\. (?:\x1b\[[0-9;]*m)*)?collected 0 items\b)', re.M)
INSTALL_WORDS = re.compile(r'\b(npm (ci|install|i)|pnpm (i|install)|yarn( install)?|bun install)\b')  # for fanout.py's light-set install (T-0742)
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
    """The settings file that turns reuse off, or None. Any value but `on` is off, and so is a settings block that cannot be used."""
    dirs = [*dirs, os.path.join(top, '.sdlc')]
    if os.path.basename(repo) == '.git':
        dirs.append(os.path.join(os.path.dirname(repo), '.sdlc'))
    for d in dirs:
        try:
            text = roots.read_config(d) or ''
        except roots.Broken:
            return str(roots.agents_file(d))
        except (OSError, ValueError):
            continue
        m = re.search(r'^\s*gate_receipts\s*:\s*([^#\n]*)', text, re.M)
        if m and m.group(1).strip().lower() != 'on':
            return str(roots.settings_path(d))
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
    if (r['outcome'] != 'ok' or r.get('rc') != 0) and not flaky(r):  # RED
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
    run after it: a gate is skipped only when every later gate is covered too, because a later gate that runs may need
    what this one installs or builds, and an ignored file is not in the tree a receipt names."""
    def one(gate):
        return covers(['bash', '-c', gate], wt, config_dirs=config_dirs)[0]
    if not all(one(g) for g in gates[1:]):  # LATER-GATE
        return None
    return one(gates[0])


def gained(wt, path, ticket, old, new):
    """Whether the file path at commit new is the one at old plus the section `tickets.py close` adds for ticket (append_notes), byte for byte."""
    was, now = (subprocess.run(['git', '-C', str(wt), 'cat-file', 'blob', f'{c}:{path}'], capture_output=True, check=True).stdout for c in (old, new))
    section = rb'\n## ' + re.escape(ticket).encode() + rb': [^\n]*\n\n(?:- [^\n]*\n)+'
    return now.startswith(was) and bool(re.fullmatch(section, now[len(was):]))  # OWN-SECTION


def still_green(wt, gates, paths, since, config_dirs=(), notes=(None, '')):
    """T-1303: (merge, [a receipt per gate]) when gates need no second run at HEAD of the worktree wt, else None. merge is the newest
    merge in since..HEAD; every gate has a green receipt for its tree, and HEAD differs from it only in plain files under the
    pathspecs paths, and in the file of notes, (its path from the top, a ticket), by that ticket's section only. A gate that is green only because its failed tests passed alone runs again."""
    try:
        merge = git(wt, 'rev-list', '-1', '--merges', f'{since}..HEAD').strip()  # NEWEST-MERGE
        if not merge:
            return None
        diff = ('diff-tree', '-r', '-z', '--ignore-submodules=none', merge, 'HEAD')
        changed, own = (git(wt, *diff, *only).split('\0') for only in ((), ('--', *paths)))
        names = changed[1::2]
        if set(names) - set(own[1::2]) - {notes[0]}:  # ELSEWHERE
            return None
        if notes[0] in names and not gained(wt, *notes, merge, 'HEAD'):  # NOTES
            return None
        modes = {m for entry in changed[:-1:2] for m in entry[1:].split()[:2]}
        if not modes <= {'000000', '100644'}:  # PLAIN-FILES
            return None
        tree = git(wt, 'rev-parse', merge + '^{tree}').strip()
    except (OSError, subprocess.SubprocessError):
        return None
    got = [covers(['bash', '-c', g], wt, tree, config_dirs)[0] for g in gates]
    return (merge, got) if all(got) and not any(map(flaky, got)) else None  # NOT-FLAKY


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
        print(json.dumps({'covered': bool(r), 'reason': why, 'note': flaky_note(r or {}), **{k: r[k] if r else None for k in ('receipt', 'log', 'finished_at')}}))
    elif r:
        print('\n'.join(filter(None, (f"covered: {r['receipt']}", f"log: {r['log']}", flaky_note(r)))))
    else:
        print(f'run it: {why}')
    return 0 if r else 1


# ---- one failed test, run alone (T-1270) ---------------------------------------------------------------------

MAX_FAILED = 2
FLAKE_WINDOW = 14 * 24 * 3600
BLOCK = 40  # lines of failure text kept per test
ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
DASHES, EQUALS = '-' * 70, '=' * 70  # unittest's two separator lines
SHELL_LIST = re.compile(r'&&|\|\||[;|&\n]')
# Stop at the first failure. pytest's `-rx` only reports; `-b` is jest's --bail but unittest's --buffer. unittest never
# says that --failfast stopped it, so its red runs are refused whole (UNITTEST).
FIRST_ONLY = re.compile(r'(^|\s)(-[lqsv]*x[a-z]*|--exitfirst|--maxfail|--failfast|--bail|--max-failures)\b'
                        r'|^(?!.*(unittest|\.py)\b).*\s-[iouv]*b[iouv]*(=\S*)?(\s|$)', re.S)
UNITTEST_RED = re.compile(r'Ran \d+ tests? in [\d.]+s|FAILED \((?:failures|errors|unexpected successes)=')
CUT_SHORT = re.compile(r'^!{3,} .* !{3,}$|^Bail out!|^Test Suites:.* \d+ of \d+ total$|Testing stopped early after|Timed out waiting .* for the (entire )?test (run|suite)', re.M)
# How many tests failed: the first group of each match is a number to add ('' counts one). A failure that is no test (a
# file that did not load, a test that never ran) is added too, so it is never taken for the test that passed alone.
# UNITTEST_RED refuses most unittest logs before the count, but not `FAILED (skipped=1, unexpected successes=1)` with
# no `Ran` line: the unittest entry still counts that one.
FAILED = [re.compile(p, re.M) for p in (
    r'(?<=[ =])(\d+) (?:failed|errors?)\b(?=.* in [\d.]+s\b)|^(\d+) (?:failed|errors?)\b(?=.* in [\d.]+s\b)',  # pytest
    r'(?:^FAILED \(|(?<=, ))(?:failures|errors|unexpected successes)=(\d+)(?=.*\)$)',          # unittest
    r'^(?:#|ℹ) (?:fail|cancelled) (\d+)$',                                                     # node:test
    r'^\s*Tests:?\s+(\d+) failed\b', r'^\s*Errors\s+(\d+) errors?$', r'\bFailed Suites (\d+)\b',  # vitest, jest
    r'^\s*● Test suite failed to run()$',                                                      # jest
    r'^\s+(\d+) (?:failed|interrupted|did not run)$', r'^\s+(\d+) errors? (?:was|were) not a part of any test')]  # playwright
PASSED = [re.compile(p, re.M) for p in (
    r'(?:^|(?<=[ =]))(\d+) passed\b(?=.* in [\d.]+s\b)', r'^(?:#|ℹ) pass (\d+)$', r'^\s*Tests:?\s+(?:.*[ |])?(\d+) passed\b',
    r'^\s+(\d+) passed(?: \(.*\))?$')]
NAMES = [re.compile(p) for p in (
    r'(?:FAILED|ERROR) (\S+::.+?)(?: - .*)?', r'(?:FAIL|ERROR): (\w+ \(.+)', r'\s*not ok \d+ - (.+)', r'\s*✖ (.+) \([\d.]+m?s\)',
    r'\s*FAIL\s+(.+? > .+)', r'\s*● (.+)', r'\s+\d+\) (.+:\d+:\d+ › .+?)[ ─]*')]
FILE_WORD = re.compile(r'[\w@./+-]*\w\.\w+')


class Refused(Exception):
    pass


def total(patterns, text):
    return sum(int(next((g for g in m.groups() if g), 1)) for p in patterns for m in p.finditer(text))


def steady(name):
    return re.sub(r':\d+:\d+(?= › )', '', name.strip())  # playwright puts the line in the name


def failures(text):
    """{failed test: its longest failure text} from a runner's log."""
    out, block, before, own = {}, None, '', False
    lines = text.splitlines()
    for line, after in zip(lines, [*lines[1:], '']):
        m = next((m for p in NAMES for m in [p.fullmatch(line)] if m), None)
        if m:
            own = before == EQUALS  # a unittest traceback: it may quote anything, so only unittest's next part ends it
            block = [before, line] if before.startswith('test at ') else [line]  # node:test prints the file first
            out.setdefault(steady(m.group(1)), []).append(block)
        elif (line == EQUALS and after.startswith(('FAIL: ', 'ERROR: ', 'UNEXPECTED SUCCESS: '))
              or line == DASHES and re.fullmatch(r'Ran \d+ tests? in [\d.]+s', after)) if own else \
                line.startswith('test at ') or re.match(r'={20}', line) or any(p.search(line) for p in FAILED):
            block = None
        elif block is not None and len(block) < BLOCK:
            block.append(line)
        before = line
    return {n: max(('\n'.join(b).strip() for b in blocks), key=len) for n, blocks in out.items()}


def same_file(word, path):
    word = word[2:] if word.startswith('./') else word
    return word == path or path.endswith('/' + word) or (word.startswith('/') and word.endswith('/' + path))


def leaf(name):
    """The test's own title: `a.test.ts > suite > adds` is `adds`, `test_x (mod.T)` is `test_x`."""
    return re.split(r'::| › | > ', re.sub(r'^(\w+) \(.*', r'\1', name))[-1].strip()


def flaky(r):
    """The tests of a red receipt that passed alone, when they are every test that failed; else []."""
    names = sorted({e['test'] for e in r.get('alone') or [] if e.get('result') == 'passed'})
    return names if names and len(names) == r.get('failed_tests') else []  # ALL-PASSED


def flaky_note(r):
    """'' for a plain pass, else what every line about the receipt must say."""
    names = flaky(r)
    return f"passed with {len(names)} flaky test{'s' * (len(names) > 1)}: {', '.join(names)}" if names else ''


def log_text(path):
    try:
        return ANSI.sub('', pathlib.Path(path or '').read_text(encoding='utf-8', errors='replace').replace('\r\n', '\n'))
    except OSError:
        raise Refused(f'the log is missing ({path})')


def check_red(r, top):
    """(failed count, {test: text}) of a receipt whose failed tests may be run alone; raises Refused with the reason."""
    cmd = r['command']
    if r.get('outcome') == 'ok':  # GREEN
        raise Refused('the receipt is not red')
    if r.get('outcome') != 'child_failed':  # WHOLE-STOPPED
        raise Refused(f"the run was stopped as a whole ({r.get('outcome')}): run it again")
    if r.get('rc') == 124:  # WHOLE-TIMEOUT
        raise Refused('the run timed out as a whole (exit 124): run it again')
    if any(re.fullmatch(r'-\w*c', x) for x in cmd) and SHELL_LIST.search(' '.join(cmd)):  # SHELL-LIST
        raise Refused('the command is a list of shell commands, and those after the failed one may not have run')
    if FIRST_ONLY.search(' '.join(cmd)):  # FIRST-ONLY
        raise Refused('the command stops at the first failure, so later tests may not have run')
    if not r.get('tree') or r.get('tree_after') != r['tree']:  # RED-CHANGED
        raise Refused('the tree changed during the run or is unknown')
    tree, why = tree_id(top)
    if tree != r['tree']:  # OTHER-TREE
        raise Refused(f"the tree differs from the receipt's: {why or f'{tree[:12]}, not ' + r['tree'][:12]}")
    text = log_text(r.get('log'))
    if CUT_SHORT.search(text):  # CUT-SHORT
        raise Refused('the run was stopped as a whole before its last test: run it again')
    if UNITTEST_RED.search(text):  # UNITTEST
        raise Refused('unittest does not say whether it stopped at its first failure, so a red run of it is always repeated whole')
    n = total(FAILED, text)
    if not n:  # NO-COUNT
        raise Refused('the log does not say how many tests failed (read: pytest, node:test, vitest, jest, playwright)')
    if n > MAX_FAILED:  # TOO-MANY
        raise Refused(f'{n} tests failed or did not run, over {MAX_FAILED}: that is a real failure or a broken machine')
    return n, failures(text)


def pick(name, found):
    """The log's own name of the failed test, so the history has one spelling per test."""
    name = steady(name)
    hits = [name] if name in found else [f for f in found if name and name in f]
    if len(hits) != 1:  # ONE-NAME
        raise Refused(f"{name!r} is {'not one' if not hits else 'more than one'} of the failed tests in the log: {', '.join(found) or 'none named'}")
    return hits[0]


def check_files(top, tree, base, words):
    """Refuse when the failure, the test's name or its command names a file the change touches, or no file at all."""
    if not base:  # NO-BASE
        raise Refused('give --base (or SDLC_BASE_SHA): the commit the change started from')
    try:
        touched = git(top, 'diff', '--name-only', '--no-renames', '-z', '--end-of-options', base + '^{tree}', tree).split('\0')[:-1]
    except subprocess.SubprocessError:
        raise Refused(f'{base} names no commit')
    named = set(FILE_WORD.findall(words))
    mine = sorted(p for p in touched if p in words or any(same_file(w, p) for w in named))
    if mine:  # TOUCHED
        raise Refused(f"the change touches {', '.join(mine)}, which this failure names: a test of code the change touches is a real failure, so fix it")
    files = git(top, 'ls-tree', '-r', '--name-only', '-z', tree).split('\0')[:-1]
    if not any(same_file(w, p) for p in files for w in named):  # NO-FILE
        raise Refused('neither the failure nor the command names the file of the test, so nobody can tell whether the change touches it')


def amend(store, copy, change):
    """Rewrite a stored receipt under the queue's lock, and the copy the caller named."""
    import gate_lock
    with gate_lock.mutex(store.parent.parent):
        r = json.loads(store.read_text())
        change(r)
        for f in {store, copy}:
            tmp = f.with_name(f.name + '.tmp')
            tmp.write_text(json.dumps(r, sort_keys=True))
            os.replace(tmp, f)
    return r


def remember(state, entry):
    """Add a flake to <state root>/flakes.jsonl; returns the latest one of the same test and repository in the window."""
    import gate_lock
    f, old = state / 'flakes.jsonl', []
    with gate_lock.mutex(state):
        for line in f.read_text().splitlines() if f.exists() else []:
            with contextlib.suppress(ValueError, KeyError, TypeError):
                e = json.loads(line)
                if entry['at'] - e['at'] <= FLAKE_WINDOW:  # WINDOW
                    old.append(e)
        tmp = f.with_name('flakes.tmp')
        tmp.write_text(''.join(json.dumps(e, sort_keys=True) + '\n' for e in [*old, entry]))
        os.replace(tmp, f)
    old = [e for e in old if e.get('repo') == entry['repo']  # SAME-REPO
           and e.get('test') == entry['test']]  # SAME-TEST
    return old[-1] if old else None


def run_alone(cmd, cwd, name, tree):
    """(receipt, '') of the one run through the queue, or (None, why the test did not run as asked)."""
    with tempfile.TemporaryDirectory(prefix='gate-alone-') as td:
        f = pathlib.Path(td) / 'r.json'
        subprocess.run([sys.executable, str(HERE / 'gate_lock.py'), 'run', '--receipt', str(f), '--need', 'compute_units=1', '--name', 'one failed test',
                        '--', *cmd], cwd=cwd)
        one = json.loads(f.read_text()) if f.exists() else {}
    if one.get('run_ms') is None or one['outcome'] == 'spawn_failed':  # NOT-STARTED
        return None, f"the command never started ({one.get('outcome')})"
    text = log_text(one.get('log'))
    if VACUOUS_GATE.search(text):  # ALONE-VACUOUS
        return None, 'the command ran no tests'
    if one['outcome'] != 'ok':  # ALONE-RED
        return one, ''
    n = total(PASSED, text)
    skipped = re.search(r'^OK(?: \(skipped=(\d+))?', text, re.M)
    ran = re.search(r'^Ran (\d+) tests? in ', text, re.M)
    if ran and skipped:
        n += int(ran.group(1)) - int(skipped.group(1) or 0)
    if n != 1:  # ALONE-ONE
        return None, f'the command passed {n} tests, not one'
    if not any(leaf(name) in ln for ln in text.splitlines() if not ln.startswith('> ')):  # ALONE-NAMED
        return None, 'the output does not name the test: use the verbose output of the runner'
    if not one.get('tree') == one.get('tree_after') == tree:  # ALONE-TREE
        return None, 'the tree changed during the run'
    return one, ''


def cmd_flaky(argv):
    cut = argv.index('--') if '--' in argv else len(argv)
    ap = argparse.ArgumentParser(prog='gate_receipt.py flaky', description='Run the one failed test of a red receipt alone, once.')
    ap.add_argument('receipt', help='the red receipt (covers prints its path)')
    ap.add_argument('--test', required=True, help="the failed test's name as the log prints it, or a part only it has")
    ap.add_argument('--base', default=os.environ.get('SDLC_BASE_SHA'), help='the commit the change started from (default: SDLC_BASE_SHA)')
    ap.add_argument('--cwd', default='.', help='a folder in the worktree the receipt is for (default: here)')
    a = ap.parse_args(argv[:cut])
    cmd = argv[cut + 1:]
    if not cmd:
        print('gate_receipt.py flaky: no command after --', file=sys.stderr)
        return 2
    import gate_lock  # same scripts/ dir: the queue's lock
    try:
        try:
            copy = pathlib.Path(os.path.realpath(a.receipt))
            store = pathlib.Path(json.loads(copy.read_text())['log']).with_suffix('.json')
            r = json.loads(store.read_text())  # the stored one: covers reads no copy
            top = place(a.cwd)[1]
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
            raise Refused(f'no stored receipt at {a.receipt} for a git work tree here ({type(e).__name__})')
        count, found = check_red(r, top)
        name = pick(a.test, found)
        check_files(top, r['tree'], a.base, ' '.join([name, found[name], *cmd]))
        if canonical(cmd) == canonical(r['command']):  # WHOLE-SUITE
            raise Refused('that is the whole command: give the one that runs only this test')
        entry = {'test': name, 'failure': found[name][:2000], 'load_full': r.get('load'), 'result': 'started', 'at': time.time()}

        def claim(d):
            if any(e['test'] == name for e in d.get('alone') or []):  # ONCE
                raise Refused(f'{name} already ran alone once and did not pass, or passed and is recorded: it is not run again')
            d.update(failed_tests=count, alone=[*(d.get('alone') or []), entry])

        def settle(d):
            d['alone'] = [e for e in d['alone'] if e['test'] != name] + ([entry] if one else [])  # FREE
        amend(store, copy, claim)
        one, why = run_alone(cmd, os.path.join(top, r['folder']), name, r['tree'])
        if one:
            entry.update(result='passed' if one['outcome'] == 'ok' else 'failed', load_alone=one.get('load'),
                         run={k: one.get(k) for k in ('command', 'outcome', 'rc', 'run_ms', 'log')})
        r = amend(store, copy, settle)
        if not one:
            raise Refused(f'{why}; this run does not count, so correct the command')
    except (Refused, gate_lock.GateError) as e:
        print(f'refused: {e}')
        return 2
    if entry['result'] == 'failed':
        print(f"still red: {name} failed alone too (exit {one['rc']}), so it is a real failure: {store}")
        return 1
    before = remember(store.parent.parent, {'repo': r['repo'], 'receipt': store.stem, **entry})
    why = quality(r)  # STILL
    more = f'; {count} tests failed, so run the other one alone too' if not flaky(r) else ''
    print(f'still red: {name} passed alone, but {why}{more} ({store})' if why else f'covered: {store}\n{flaky_note(r)}')
    print(f"load: {entry['load_full']} at the full run, {entry['load_alone']} alone\n"
          'Passing alone does not prove the code right: if the change touches the code this test covers, treat it as a real failure.')
    if before:
        print(f"ticket wanted: {name} was flaky twice within 14 days in this repository; put both failures in your report.\n"
              f"--- {time.strftime('%Y-%m-%d', time.localtime(before['at']))}\n{before['failure']}\n--- now\n{entry['failure']}\n---\n"
              'Read a flake that shows up as a time limit first as a possible timing bug in the product.')
    return 1 if why else 0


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


def case_own_line(b):
    cmd = ('echo', 'red without the rule (a run of no tests): "... no tests ran in 0.01s ..."')
    b.run(*cmd)
    bad = is_covered(b.ask(*cmd))
    cmd = ('echo', '[r1] Ran 0 tests in 0.000s')
    b.run(*cmd)
    return bad + says(b.ask(*cmd), 'no tests ran')


def vacuous_misses():
    """The lines VACUOUS_GATE judges wrongly: each runner's own line, dressed as a log may hold it, and lines that quote one."""
    c, z = '\x1b[33m', '\x1b[0m'
    own = ['Ran 0 tests in 0.000s', '=== no tests ran in 0.01s ===', 'no tests ran in 0.01s', 'collected 0 items',
           'collecting ... collected 0 items', f'{c}=== {c}no tests ran{z}{c} in 0.01s{z}{c} ==={z}']
    dressed = [form.format(x) for x in own for form in ('{}', '[r1] {}', '   {}', '[r1]   {}', c + '{}' + z, '{}\r', 'a\r\n{}\r\n')]
    quoted = [form.format(x) for x in own[:5] for form in ('quoted: "... {} ..."', '[r1] the log says {}', '  - {!r}')]
    quoted.append('no tests ran because the module failed to import')  # prose at line start: no time
    return ([f'a runner line is not seen: {x!r}' for x in dressed if not VACUOUS_GATE.search(x)]
            + [f'a quoting line counts as a run of no tests: {x!r}' for x in quoted if VACUOUS_GATE.search(x)])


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
    """reuse(), the merge step's question: a gate is skipped only when every later gate is covered too (T-1312)."""
    build, test, lint, pack = 'echo build', 'echo test', 'echo lint', 'echo pack'  # pack is never run
    ask = ('import sys; sys.path.insert(0, sys.argv[1]); import gate_receipt as g; '
           'gates = sys.argv[2:]; print("".join("s" if g.reuse(".", gates[i:]) else "r" for i in range(len(gates))))')

    def skips(label, want, *gates):
        """want: one letter per gate, s skipped and r run, each asked with every gate still to run after it."""
        got = subprocess.run([sys.executable, '-c', ask, str(b.scripts), *gates], cwd=str(b.top), env=b.env,
                             capture_output=True, text=True).stdout.strip()
        return [] if got == want else [f'{label}: wanted {want}, got {got}']
    b.run('bash', '-c', build)
    bad = skips('a covered build gate before an uncovered one', 'rrr', build, test, lint)
    b.run('bash', '-c', test)
    bad += skips('two covered gates before an uncovered one', 'rrr', build, test, lint)
    b.run('bash', '-c', lint)
    bad += skips('every gate covered', 'sss', build, test, lint)
    bad += skips('a covered gate after the uncovered one', 'rrs', build, pack, lint)
    return bad


NOTES = '# Notes\n\n## T-1: one (2026-01-01)\n\n- note: first\n- note: second\n'
OWN = '\n## T-2: two (2026-01-02)\n\n- note: a.py:1 a loose end\n- decide: b\n'


def stands(b, change=None, gate='echo checked', edit=None, notes=NOTES):
    """Whether still_green lets gate's run on a merge stand for the commit that change (a function) makes after it; edit: receipt fields."""
    b.git('checkout', '-q', '-b', 'finish')
    b.git('checkout', '-q', '-b', 'lane')
    (b.top / 'rec').mkdir()
    b.write('rec/handoff.md', 'open\n')
    b.write('gen.txt', 'old\n')
    (b.top / 'notes.md').write_bytes(notes.encode())
    b.commit('lane')
    b.git('checkout', '-q', 'finish')
    b.git('merge', '-q', '--no-ff', '-m', 'merge', 'lane')
    b.run('bash', '-c', gate)
    if edit:
        b.edit(**edit)
    if change:
        change()
        b.commit('close')
    ask = ('import sys; sys.path.insert(0, sys.argv[1]); import gate_receipt as g; '
           'print(bool(g.still_green(".", [sys.argv[2]], [":(top,literal)rec", ":(top,glob)gen*"], "main", notes=("notes.md", "T-2"))))')
    r = subprocess.run([sys.executable, '-c', ask, str(b.scripts), gate], cwd=str(b.top), env=b.env, capture_output=True, text=True)
    return {'True\n': True, 'False\n': False}.get(r.stdout, r.stderr[-300:])


def wanted(got, want, label):
    return [] if got is want else [f'{label}: the first run stands: {got}, wanted {want}']


def case_still(b):
    def close():
        b.write('rec/handoff.md', 'done\n')
        b.write('rec/new.md', 'new\n')
        b.write('gen.txt', 'new\n')
    return wanted(stands(b, close), True, 'records and a generated file')


def noted(b, text, want, label, was=NOTES):
    """The first run stands, or not, when the notes file goes from was to text."""
    return wanted(stands(b, lambda: (b.top / 'notes.md').write_bytes(text.encode()), notes=was), want, label)


def case_notes_own(b):
    return noted(b, NOTES + OWN, True, "the ticket's own section")


def case_notes_changed(b):
    return noted(b, NOTES.replace('first', 'other') + OWN, False, 'a changed line and the own section')


def case_notes_removed(b):
    return noted(b, NOTES.replace('- note: second\n', '') + OWN, False, 'a removed line and the own section')


def case_notes_other(b):
    return noted(b, NOTES + OWN.replace('T-2', 'T-20'), False, 'a section of another ticket')


def case_notes_both(b):
    return noted(b, NOTES + OWN + OWN.replace('T-2', 'T-3'), False, 'the own section and one of another ticket')


def case_notes_endings(b):
    return noted(b, NOTES + OWN, False, 'line endings changed', NOTES.replace('\n', '\r\n'))


def case_still_same(b):
    return wanted(stands(b), True, 'nothing changed')


def case_still_elsewhere(b):
    def close():
        b.write('rec/handoff.md', 'done\n')
        b.write('record.txt', 'beside the folder\n')
    return wanted(stands(b, close), False, 'another file')


def case_still_mode(b):
    return wanted(stands(b, lambda: (b.top / 'rec' / 'handoff.md').chmod(0o755)), False, 'a file mode')


def case_still_symlink(b):
    def close():
        (b.top / 'gen.txt').unlink()
        (b.top / 'gen.txt').symlink_to('a.txt')
    return wanted(stands(b, close), False, 'a symlink')


def case_still_submodule(b):
    """A moved submodule pointer counts, also when .gitmodules hides it from a diff."""
    kit = b.top / 'kit'
    kit.mkdir()
    b.git('init', '-q', cwd=kit)
    b.git('commit', '-q', '--allow-empty', '-m', 'one', cwd=kit)
    b.write('.gitmodules', '[submodule "kit"]\n\tpath = kit\n\turl = ./kit\n\tignore = all\n')

    def point():
        b.git('update-index', '--add', '--cacheinfo', f"160000,{b.git('rev-parse', 'HEAD', cwd=kit)},kit")
    point()
    b.commit('submodule')

    def close():
        b.git('commit', '-q', '--allow-empty', '-m', 'two', cwd=kit)
        point()
    return wanted(stands(b, close), False, 'a moved submodule')


def case_still_main(b):
    """A later merge of main counts, also when main changed only a generated file."""
    def close():
        b.git('checkout', '-q', 'main')
        b.write('gen2.txt', 'main\n')
        b.commit('main moved')
        b.git('branch', '-q', 'moved')
        b.git('reset', '-q', '--hard', 'HEAD~1')
        b.git('checkout', '-q', 'finish')
        b.git('merge', '-q', '--no-ff', '-m', 'main in', 'moved')
    return wanted(stands(b, close), False, 'a commit from main')


def case_still_landed(b):
    """A merge main already has says nothing about what came after it."""
    def close():
        b.git('branch', '-f', 'main', 'HEAD')
        b.write('gen.txt', 'new\n')
    return wanted(stands(b, close), False, 'a merge that is in main')


def case_still_red(b):
    return wanted(stands(b, gate='echo checked; exit 1'), False, 'a red run')


def case_still_empty(b):
    return wanted(stands(b, gate='echo Ran 0 tests in 0.1s'), False, 'a run of no tests')


def case_still_stopped(b):
    return wanted(stands(b, edit={'outcome': 'cancelled', 'rc': 143}), False, 'a stopped run')


def case_still_flaky(b):
    return wanted(stands(b, edit={'outcome': 'child_failed', 'rc': 1, 'failed_tests': 1, 'alone': [{'test': 't', 'result': 'passed'}]}), False, 'a flaky run')


# ---- cases: one failed test, run alone (T-1270) ----

RUNNER = '''import os, pathlib, sys
d = pathlib.Path('..', sys.argv[1])
if (d / 'write').exists(): pathlib.Path('a.txt').write_text('changed')
print((d / 'out').read_text(), flush=True)
rc = int((d / 'rc').read_text())
os.kill(os.getpid(), 9) if rc < 0 else sys.exit(rc)
'''
FULL = ('python3', 'runner.py', 'full')
ONE = ('python3', 'runner.py', 'one')
FAIL_X = 'FAILED tests/test_a.py::test_x - assert 1 == 2\n'
FAIL_Y = 'FAILED tests/test_a.py::test_y - Timeout >5.0s\n'
RED_X = FAIL_X + '=== 1 failed, 8 passed in 9.00s ==='
RED_XY = FAIL_X + FAIL_Y + '=== 2 failed, 7 passed in 9.00s ==='
PASS = 'tests/test_a.py::{} PASSED\n=== 1 passed, 3 deselected in 0.01s ==='


class Lab:
    """A Box with a change (src.py, a test file, a path with spaces) over an older test file, and a runner that prints what
    a case tells it to."""

    def __init__(self, b):
        self.b = b
        for d in ('tests', 'odd dir'):
            (b.top / d).mkdir()
        b.write('runner.py', RUNNER)
        b.write('tests/test_a.py', 'old\n')
        b.commit()
        for f in ('src.py', 'tests/test_new.py', 'odd dir/test b.py'):
            b.write(f, 'new\n')
        b.commit()

    def says(self, which, out, rc, write=False):
        d = self.b.base / which
        d.mkdir(exist_ok=True)
        (d / 'out').write_text(out)
        (d / 'rc').write_text(str(rc))
        (d / 'write').unlink() if (d / 'write').exists() else None
        if write:
            (d / 'write').touch()

    def red(self, out=RED_X, rc=1, cmd=FULL, write=False):
        self.says('full', out, rc, write)
        (self.b.base / 'load').write_text('7\n')
        self.b.run(*cmd)
        self.rec, self.cmd = pathlib.Path(self.b.last()['log']).with_suffix('.json'), cmd
        (self.b.base / 'load').write_text('2\n')
        return self

    def edit(self, **changes):
        self.rec.write_text(json.dumps(dict(json.loads(self.rec.read_text()), **changes)))
        return self

    def alone(self, test='test_x', out=None, rc=0, cmd=ONE, base='HEAD~1', write=False, rec=None, **env):
        self.says('one', PASS.format(test) if out is None else out, rc, write)
        r = self.b.sh('gate_receipt.py', 'flaky', str(rec or self.rec), '--test', test, *(['--base', base] if base else []), '--', *cmd, **env)
        return r.returncode, r.stdout + r.stderr

    def covers(self):
        return self.b.ask(*self.cmd)


def gives(got, rc, *want):
    return [] if got[0] == rc and all(w in got[1] for w in want) else [f'wanted exit {rc} and {want}, got {got}']


def refused(got, want):
    return gives(got, 2, 'refused: ', want)


def case_flaky(b):
    lab, note = Lab(b).red(), 'passed with 1 flaky test: tests/test_a.py::test_x'
    copy = b.base / 'copy.json'
    copy.write_text(lab.rec.read_text())
    bad = gives(lab.covers(), 1, 'the run was red (exit 1)')
    bad += gives(lab.alone(rec=copy), 0, 'covered: ', note, 'load: 7.0 at the full run, 2.0 alone', 'treat it as a real failure')
    r = json.loads(lab.rec.read_text())
    e = r['alone'][0]
    got = (r['rc'], e['test'], e['failure'], e['load_full'], e['load_alone'], e['result'], e['run']['rc'], e['run']['command'])
    want = (1, 'tests/test_a.py::test_x', FAIL_X.strip(), 7.0, 2.0, 'passed', 0, list(ONE))
    bad += [] if got == want else [f'the receipt holds {got}, wanted {want}']
    bad += [] if json.loads(copy.read_text()) == r else ['the copy the caller named was not amended']
    bad += is_covered(lab.covers()) + gives(lab.covers(), 0, '\n' + note)
    js = b.ask(*FULL, opts=['--json'])
    return bad + ([] if json.loads(js[1])['note'] == note else [f'--json says {js}'])


def case_fails_again(b):
    lab = Lab(b).red()
    bad = gives(lab.alone(out='boom', rc=1), 1, 'still red', 'failed alone too') + gives(lab.covers(), 1, 'the run was red')
    return bad + refused(lab.alone(), 'already ran alone once') + gives(lab.covers(), 1, 'the run was red')


def case_two(b):
    lab = Lab(b).red(RED_XY)
    bad = gives(lab.alone(), 1, 'still red', '2 tests failed') + gives(lab.covers(), 1, 'the run was red')
    return bad + gives(lab.alone('test_y'), 0, 'passed with 2 flaky tests: tests/test_a.py::test_x, tests/test_a.py::test_y') + is_covered(lab.covers())


def case_old_red(b):
    lab = Lab(b).red()
    lab.edit(finished_at=time.time() - 25 * 3600)
    return gives(lab.alone(), 1, 'still red', 'hours old')


def case_three(b):
    return refused(Lab(b).red(RED_XY.replace('2 failed', '3 failed')).alone(), '3 tests failed or did not run, over 2')


def case_green_receipt(b):
    return refused(Lab(b).red(rc=0).alone(), 'the receipt is not red')


def case_whole_stop(b):
    return refused(Lab(b).red(rc=-9).alone(), 'stopped as a whole (signal)')


def case_whole_timeout(b):
    return refused(Lab(b).red(rc=124).alone(), 'timed out as a whole')


def case_shell_list(b):
    return refused(Lab(b).red(cmd=('bash', '-ec', 'python3 runner.py full; echo later')).alone(), 'a list of shell commands')


def case_first_only(b):
    return refused(Lab(b).red(cmd=(*FULL, '-x')).alone(), 'stops at the first failure')


def case_cut_short(b):
    return refused(Lab(b).red(FAIL_X + '!!!! stopping after 1 failures !!!!\n=== 1 failed in 1.00s ===').alone(), 'before its last test')


def case_red_unittest(b):
    """A run stopped by -f and a whole one, the lines glued to other output, and one with a pytest summary too."""
    end = '=' * 70 + '\nFAIL: test_x (m.T)\n  File "tests/test_a.py", line 1\n\n' + '-' * 70 + '\nRan 2 tests in 0.001s\n\nFAILED (failures=1)'
    lab = Lab(b)
    for out in ('.F\n' + end, 'F.\n' + end, 'connecting ... ok\n.\n' + end, 'x' + end.split('\n')[-1], RED_X + '\nnoiseRan 1 test in 0.001s'):
        bad = refused(lab.red(out).alone(), 'always repeated whole')
        if bad:
            return bad
    return []


def case_red_changed(b):
    lab = Lab(b).red(write=True)
    b.write('a.txt', 'one\n')
    return refused(lab.alone(), 'the tree changed during the run or is unknown')


def case_red_other_tree(b):
    lab = Lab(b).red()
    b.write('a.txt', 'two\n')
    return refused(lab.alone(), "the tree differs from the receipt's")


def case_no_count(b):
    return refused(Lab(b).red(FAIL_X).alone(), 'does not say how many tests failed')


def case_not_failed(b):
    return refused(Lab(b).red().alone('test_z'), 'is not one of the failed tests')


def case_two_names(b):
    return refused(Lab(b).red(RED_XY).alone('test_a.py'), 'is more than one of the failed tests')


def case_no_base(b):
    return refused(Lab(b).red().alone(base=None), 'give --base')


def case_bad_base(b):
    return refused(Lab(b).red().alone(base='nope'), 'nope names no commit')


def case_base_env(b):
    return gives(Lab(b).red().alone(base=None, SDLC_BASE_SHA='HEAD~1'), 0, 'covered: ')


def case_touched(b):
    lab = Lab(b)
    bad = refused(lab.red(RED_X.replace('test_a', 'test_new')).alone(), 'the change touches tests/test_new.py')
    return bad + refused(lab.red(RED_X.replace('assert 1 == 2', '/x/repo/src.py:3: Error')).alone(), 'a test of code the change touches is a real failure')


def case_touched_odd(b):
    return refused(Lab(b).red(RED_X.replace('assert 1 == 2', 'odd dir/test b.py:3')).alone(), 'the change touches odd dir/test b.py')


def case_no_file(b):
    return refused(Lab(b).red(RED_X.replace('tests/test_a.py', 'nowhere')).alone(cmd=('python3', '-m', 'none')), 'names the file of the test')


def case_whole_suite(b):
    return refused(Lab(b).red().alone(cmd=FULL), 'that is the whole command')


def again(lab, got, want):
    """A run that does not count is refused with its reason, leaves the receipt red and may be corrected."""
    return refused(got, want) + gives(lab.covers(), 1, 'the run was red') + gives(lab.alone(), 0, 'covered: ')


def case_no_command(b):
    lab = Lab(b).red()
    return again(lab, lab.alone(cmd=('no-such-command',)), 'never started (spawn_failed)')


def case_no_grant(b):
    lab = Lab(b).red()
    return again(lab, lab.alone(SDLC_GATE_GRANT='gone'), 'never started (bad_context)')


def case_alone_vacuous(b):
    lab = Lab(b).red()
    return again(lab, lab.alone(out='=== no tests ran in 0.01s ===', rc=5), 'ran no tests')


def case_alone_count(b):
    lab = Lab(b).red()
    bad = refused(lab.alone(out='test_x\n=== 3 skipped in 0.01s ==='), 'passed 0 tests, not one')
    return bad + again(lab, lab.alone(out='test_x\n=== 2 passed in 0.01s ==='), 'passed 2 tests, not one')


def case_alone_unnamed(b):
    lab = Lab(b).red()
    return again(lab, lab.alone(out='> run -t test_x\nother.js\n=== 1 passed in 0.01s ==='), 'does not name the test')


def case_alone_tree(b):
    lab = Lab(b).red()
    got = refused(lab.alone(write=True), 'the tree changed during the run')
    b.write('a.txt', 'one\n')
    return got + gives(lab.covers(), 1, 'the run was red')


def case_no_tree(b):
    lab = Lab(b).red()
    return refused(lab.edit(tree=None, tree_after=None).alone(), 'the tree changed during the run or is unknown')


def case_no_log(b):
    lab = Lab(b).red()
    lab.rec.with_suffix('.log').unlink()
    return refused(lab.alone(), 'the log is missing')


def case_not_stored(b):
    return refused(Lab(b).red().alone(rec=b.base / 'none.json'), 'no stored receipt at')


def case_no_queue(b):
    lab = Lab(b).red()
    (b.base / 'state' / '.mutex').unlink()
    (b.base / 'state' / '.mutex').mkdir()
    return refused(lab.alone(), 'cannot use state root')


def case_blank(b):
    lab = Lab(b).red()
    return refused(lab.alone(''), "'' is not one of the failed tests") + gives(lab.alone(cmd=()), 2, 'gate_receipt.py flaky: no command after --')


def case_unittest(b):
    lab, out = Lab(b).red(), 'test_x (m.T) ... {}\n\nRan 1 test in 0.000s\n\nOK{}'
    bad = refused(lab.alone(out=out.format("skipped 'no'", ' (skipped=1)')), 'passed 0 tests')
    return bad + gives(lab.alone(out=out.format('ok', '')), 0, 'covered: ')


def case_parser(b):
    r = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import gate_receipt as g; print(g.case_words())',
                        str(b.scripts)], env=b.env, capture_output=True, text=True)
    return [] if r.stdout == '[]\n' else [r.stdout + r.stderr]


def age_flakes(b, days, **changes):
    f = b.base / 'state' / 'flakes.jsonl'
    f.write_text(''.join(json.dumps({**json.loads(x), 'at': time.time() - days * 86400, **changes}) + '\n' for x in f.read_text().splitlines()))


def twice(b, days, second='test_x', **changes):
    """Flaky once (on another tree, its receipts gone), then again `days` later; what the second one prints."""
    lab = Lab(b)
    bad = gives(lab.red().alone(), 0, 'covered: ')
    age_flakes(b, days, **changes)
    shutil.rmtree(b.base / 'state' / 'receipts')
    b.write('a.txt', 'later\n')
    got = lab.red(RED_X.replace('test_x - assert 1 == 2', second + ' - Timeout >5.0s')).alone(second)
    return bad + gives(got, 0, 'covered: '), got[1]


def case_ticket(b):
    bad, out = twice(b, 13.9)
    want = ('ticket wanted: tests/test_a.py::test_x was flaky twice within 14 days', 'assert 1 == 2', 'Timeout >5.0s',
            'time limit first as a possible timing bug in the product')
    return bad + [f'the ticket line misses {w!r}: {out}' for w in want if w not in out]


def no_ticket(got):
    return got[0] + ([f'a ticket is asked for: {got[1]}'] if 'ticket wanted' in got[1] else [])


def case_ticket_old(b):
    return no_ticket(twice(b, 14.1))


def case_ticket_repo(b):
    return no_ticket(twice(b, 1, repo='/elsewhere/.git'))


def case_ticket_test(b):
    return no_ticket(twice(b, 1, second='test_y'))


# (failed, passed, {test: a word of its failure text}, log), one per runner format the parser reads
SAMPLES = (
    (3, 7, {'t.py::test_x[a b]': 'assert 0', 't.py::test_e': ''},
     'FAILED t.py::test_x[a b] - assert 0\nERROR t.py::test_e\n==== 2 failed, 7 passed, 1 xfailed, 1 error in 0.10s ===='),
    (1, 4, {}, '1 failed, 4 passed in 0.10s'),
    (0, 2, {}, '2 passed in 0.10s'),
    (4, 0, {'test_x (m.T)': 'boom'}, 'FAIL: test_x (m.T)\n---\nboom\n\nFAILED (failures=1, errors=2, expected failures=9, unexpected successes=1)'),
    (3, 5, {'adds one': 'at a.test.js:2:1'}, 'test at a.test.js:2:1\n✖ adds one (0.6ms)\n  Error\nℹ pass 5\nℹ fail 1\nℹ cancelled 2'),
    (1, 0, {'adds one': 'location'}, "not ok 1 - adds one\n  location: 'a.test.js:2:1'\n# pass 0\n# fail 1"),
    (4, 6, {'src/a.test.ts > grp > adds': 'Assertion'},
     '⎯⎯ Failed Suites 1 ⎯⎯\n FAIL  src/a.test.ts > grp > adds\nAssertionError\n Test Files  2 failed | 9 passed (11)\n'
     '      Tests  1 failed | 6 passed (7)\n     Errors  2 errors'),
    (0, 1, {}, 'Test Files  1 passed (1)\n     Tests  1 passed | 4 skipped (5)'),
    (3, 5, {'grp › adds': 'expect', 'Test suite failed to run': ''},
     '  ● grp › adds\n    expect(1)\n  ● Test suite failed to run\nTest Suites: 2 failed, 3 passed, 5 total\nTests:       2 failed, 1 skipped, 5 passed, 8 total'),
    (6, 9, {'[chromium] › tests/a.spec.ts › menu opens': 'Timed out'},
     '  1) [chromium] › tests/a.spec.ts:3:1 › menu opens ─────\n    Timed out 5000ms\n  1 failed\n    [chromium] › tests/a.spec.ts:3:1 › menu opens ───\n'
     '  1 interrupted\n  2 did not run\n  2 errors were not a part of any test, see above\n  1 flaky\n  9 passed (12.1s)'),
)


def parse_misses(failed, passed, names):
    """What the parser gets wrong on SAMPLES with these patterns."""
    global NAMES
    kept, NAMES = NAMES, names
    try:
        out = []
        for f, p, want, text in SAMPLES:
            got = failures(text)
            if (total(failed, text), total(passed, text)) != (f, p) or set(got) != set(want) or any(w not in got[n] for n, w in want.items()):
                out.append(f'wanted {f} failed, {p} passed, {want}; got {total(failed, text)}, {total(passed, text)}, {got}')
        return out
    finally:
        NAMES = kept


def case_words():
    cut = ('!!!!! KeyboardInterrupt !!!!!', 'Bail out! no', 'Testing stopped early after 1 maximum allowed failures.',
           'Test Suites: 1 failed, 2 of 5 total', 'Timed out waiting 60s for the entire test run', 'Timed out waiting 60s for the test suite to run')
    stop = ('pytest -x', 'pytest --exitfirst', 'pytest --maxfail=2', 'vitest --bail 1', 'playwright test --max-failures=1', 'python3 -m unittest --failfast',
            'pytest -xq', 'pytest -vx t.py', 'playwright test -x', 'jest -b', 'npx jest -ib', 'npm test -- -b=1')
    whole = ('npx vitest run', 'npm run fix-x', 'pytest -rx', 'pytest -vs t.py', 'make -f ci.mk test', 'python3 -m unittest -b -v t.a', 'python3 -munittest -b',
             'python3 t/test_a.py -b', 'jest -i', 'node --test')
    fail = 'test at t.js:1:1\nFAIL: test_x (m.T)\n'
    blocks = ((fail + 'boom\n' + '=' * 70 + '\nnoise', 'boom'), (fail + 'boom\nFAILED (failures=1)\nnoise', 'boom'),
              (fail + 'line\n' * 60, 'line\n' * (BLOCK - 3) + 'line'), (fail + 'x\n' + fail + 'longer', 'longer'))
    files = (('a.py', 'a.py', 1), ('./t/a.py', 't/a.py', 1), ('src/a.ts', 'packages/p/src/a.ts', 1), ('/x/y/t/a.py', 't/a.py', 1),
             ('/x/data.py', 'a.py', 0), ('b/a.py', 'c/a.py', 0))
    quoted = f'{DASHES}\nRan the thing\n{EQUALS}\nRan 3 tests in 0.001s\nFAILED (failures=1)\ntest at x'
    red = [f'FAIL: test_a (m.T)\n{DASHES}\nTraceback\nAssertionError: x\n{quoted}\nlast_a', f'ERROR: test_b (m.T)\n{DASHES}\nValueError: last_b']
    ran = f'{DASHES}\nRan 2 tests in 0.001s\n\nFAILED (failures=1, errors=1)'
    logs = [''.join(f'{EQUALS}\n{t}\n\n' for t in red) + tail + ran for tail in ('', f'{EQUALS}\nUNEXPECTED SUCCESS: test_c (m.T)\n')]
    own = {'test_a (m.T)': red[0], 'test_b (m.T)': red[1]}
    one = f'{EQUALS}\n{red[1]}\n\n' + ran.replace('2 tests', '1 test')
    return ([f'not read as cut short: {x}' for x in cut if not CUT_SHORT.search('ok\n' + x)]
            + [f'read as cut short: {x}' for x in ('Test Suites: 1 failed, 5 total',) if CUT_SHORT.search(x)]
            + [f'not read as stopping at the first failure: {x}' for x in stop if not FIRST_ONLY.search(x)]
            + [f'read as stopping at the first failure: {x}' for x in whole if FIRST_ONLY.search(x)]
            + [f'the failure text is {failures(t)}, wanted {want!r}' for t, want in blocks if failures(t) != {'test_x (m.T)': fail + want}]
            + [f'the unittest failure texts are {failures(t)}' for t in logs if failures(t) != own]
            + [f'the text of a one-test unittest log is {failures(one)}' for _ in '1' if failures(one) != {'test_b (m.T)': red[1]}]
            + [f'same_file{x}' for x in files if same_file(*x[:2]) != bool(x[2])])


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
    ('a red run, also after a green one', case_red, 'gate_receipt.py', "if (r['outcome'] != 'ok' or r.get('rc') != 0) and not flaky(r):  # RED", 'if False:'),
    ('a stopped run', case_stopped, 'gate_receipt.py', "if r.get('outcome') not in ('ok', 'child_failed'):  # STOPPED", 'if False:'),
    ('a run with no output', case_empty, 'gate_receipt.py', 'if not text.strip():  # EMPTY-LOG', 'if False:'),
    ('a run of no tests', case_no_tests, 'gate_receipt.py', 'if VACUOUS_GATE.search(text):  # NO-TESTS', 'if False:'),
    ('a line that only quotes a run of no tests', case_own_line, 'gate_receipt.py', r"r'^(?:\[[^\]\r\n]*\] )?'", r"r'(?:\[[^\]\r\n]*\] )?'"),
    ('a run of no tests behind a log tag', case_own_line, 'gate_receipt.py', r"r'^(?:\[[^\]\r\n]*\] )?'", "r'^'"),
    ('a missing log', case_log, 'gate_receipt.py', "return f\"the log is missing ({r.get('log')})\"  # NO-LOG", "return ''"),
    ('a receipt over 24 hours', case_age, 'gate_receipt.py', 'if not -60 <= age <= MAX_AGE:  # AGE', 'if False:'),
    ('reuse turned off in .sdlc/config', case_config, 'gate_receipt.py', "if m and m.group(1).strip().lower() != 'on':", 'if False:'),
    ('a later gate that still has to run', case_reuse, 'gate_receipt.py', 'if not all(one(g) for g in gates[1:]):  # LATER-GATE', 'if False:'),
    ('every later gate, not only the next', case_reuse, 'gate_receipt.py', 'if not all(one(g) for g in gates[1:]):  # LATER-GATE', 'if not all(one(g) for g in gates[1:2]):'),
    ('one covered later gate is not enough', case_reuse, 'gate_receipt.py', 'if not all(one(g) for g in gates[1:]):  # LATER-GATE', 'if gates[1:] and not any(one(g) for g in gates[1:]):'),
    ('covered later gates do not stop a skip', case_reuse, 'gate_receipt.py', 'if not all(one(g) for g in gates[1:]):  # LATER-GATE', 'if gates[1:]:'),
    ('run always runs the command', case_always_runs, 'gate_lock.py', '    if not cmd:\n        print(\'gate_lock.py run: no command',
     '    import gate_receipt\n    if cmd and a.receipt is not None and gate_receipt.covers(cmd)[0]:\n        return 0\n'
     '    if not cmd:\n        print(\'gate_lock.py run: no command'),
    # T-1303: the first gate run of a landing stands for the commit that closes the ticket
    ('a second run after records only', case_still, 'gate_receipt.py', "if set(names) - set(own[1::2]) - {notes[0]}:  # ELSEWHERE", 'if set(names) - {notes[0]}:'),
    ('a second run of the same commit', case_still_same, 'gate_receipt.py', 'return (merge, got) if all(got)', 'return (merge, got) if names and all(got)'),
    ('a changed file outside the records', case_still_elsewhere, 'gate_receipt.py', "if set(names) - set(own[1::2]) - {notes[0]}:  # ELSEWHERE", 'if False:'),
    ("the ticket's own section in the notes file", case_notes_own, 'gate_receipt.py', '- set(own[1::2]) - {notes[0]}', '- set(own[1::2])'),
    ('a changed line of the notes file', case_notes_changed, 'gate_receipt.py', 'return now.startswith(was) and', 'return'),
    ('a removed line of the notes file', case_notes_removed, 'gate_receipt.py', "if notes[0] in names and not gained(wt, *notes, merge, 'HEAD'):  # NOTES", 'if False:'),
    ('a section of another ticket', case_notes_other, 'gate_receipt.py', 're.escape(ticket).encode()', "rb'T-[0-9]+'"),
    ('a second section of another ticket', case_notes_both, 'gate_receipt.py', 're.fullmatch(section, now', 're.match(section, now'),
    ('changed line endings of the notes file', case_notes_endings, 'gate_receipt.py', "check=True).stdout for c in (old, new))", "check=True).stdout.replace(b'\\r', b'') for c in (old, new))"),
    ('a changed file mode', case_still_mode, 'gate_receipt.py', "if not modes <= {'000000', '100644'}:  # PLAIN-FILES", 'if False:'),
    ('a file that became a symlink', case_still_symlink, 'gate_receipt.py', "if not modes <= {'000000', '100644'}:  # PLAIN-FILES", 'if False:'),
    ('a submodule that moved', case_still_submodule, 'gate_receipt.py', "'-z', '--ignore-submodules=none',", "'-z',"),
    ('a merge of main after the run', case_still_main, 'gate_receipt.py', "'rev-list', '-1', '--merges'", "'rev-list', '-1', '--skip=1', '--merges'"),
    ('a merge main already has', case_still_landed, 'gate_receipt.py', "f'{since}..HEAD').strip()  # NEWEST-MERGE", "'HEAD').strip()"),
    ('a red first run', case_still_red, 'gate_receipt.py', "if (r['outcome'] != 'ok' or r.get('rc') != 0) and not flaky(r):  # RED", 'if False:'),
    ('a first run of no tests', case_still_empty, 'gate_receipt.py', 'if VACUOUS_GATE.search(text):  # NO-TESTS', 'if False:'),
    ('a first run that was stopped', case_still_stopped, 'gate_receipt.py', "why = quality(same[0])", "why = ''"),
    ('a flaky first run', case_still_flaky, 'gate_receipt.py', 'if all(got) and not any(map(flaky, got)) else None  # NOT-FLAKY', 'if all(got) else None'),
    # T-1270: one failed test, run alone
    ('a flaky test turns the receipt', case_flaky, 'gate_receipt.py', "r.get('rc') != 0) and not flaky(r):  # RED", "r.get('rc') != 0):"),
    ('covers names the flaky test', case_flaky, 'gate_receipt.py', "f\"log: {r['log']}\", flaky_note(r)", "f\"log: {r['log']}\", ''"),
    ('covers --json names the flaky test', case_flaky, 'gate_receipt.py', "'note': flaky_note(r or {})", "'note': ''"),
    ('the load of each run', case_flaky, 'gate_lock.py', 'receipt.write(dict(d, load=host_load()))', 'receipt.write(d)'),
    ("the caller's copy is amended", case_flaky, 'gate_receipt.py', 'for f in {store, copy}:', 'for f in {store}:'),
    ('a second failure', case_fails_again, 'gate_receipt.py', "if one['outcome'] != 'ok':  # ALONE-RED", 'if False:'),
    ('one run alone per test', case_fails_again, 'gate_receipt.py', "if any(e['test'] == name for e in d.get('alone') or []):  # ONCE", 'if False:'),
    ('every failed test passed alone', case_two, 'gate_receipt.py', "names and len(names) == r.get('failed_tests')", 'names'),
    ('the other rules of a receipt still hold', case_old_red, 'gate_receipt.py', 'why = quality(r)  # STILL', "why = '' if flaky(r) else quality(r)"),
    ('more than two failed tests', case_three, 'gate_receipt.py', 'if n > MAX_FAILED:  # TOO-MANY', 'if False:'),
    ('a green receipt', case_green_receipt, 'gate_receipt.py', "if r.get('outcome') == 'ok':  # GREEN", 'if False:'),
    ('a full run that was stopped', case_whole_stop, 'gate_receipt.py', "if r.get('outcome') != 'child_failed':  # WHOLE-STOPPED", 'if False:'),
    ('a full run that timed out', case_whole_timeout, 'gate_receipt.py', "if r.get('rc') == 124:  # WHOLE-TIMEOUT", 'if False:'),
    ('a list of shell commands', case_shell_list, 'gate_receipt.py', "SHELL_LIST.search(' '.join(cmd)):  # SHELL-LIST", 'False:'),
    ('a command that stops at the first failure', case_first_only, 'gate_receipt.py', "if FIRST_ONLY.search(' '.join(cmd)):  # FIRST-ONLY", 'if False:'),
    ('a cluster of short flags with -x', case_parser, 'gate_receipt.py', '(-[lqsv]*x[a-z]*|', '(-x|'),
    ('a red unittest run', case_red_unittest, 'gate_receipt.py', 'if UNITTEST_RED.search(text):  # UNITTEST', 'if False:'),
    ('a unittest line glued to other output', case_red_unittest, 'gate_receipt.py', "re.compile(r'Ran ", "re.compile(r'(?m)^Ran "),
    ('a unittest log with only its last line', case_red_unittest, 'gate_receipt.py', r"|FAILED \((?:failures|errors|unexpected successes)=')", "')"),
    ('a jest run that bailed', case_parser, 'gate_receipt.py', r'|^Test Suites:.* \d+ of \d+ total$', ''),
    ('the short --bail of jest', case_parser, 'gate_receipt.py', r'\s-[iouv]*b[iouv]*(=', r'\s-NONE(='),
    ('a -b that is no --bail', case_parser, 'gate_receipt.py', r'|^(?!.*(unittest|\.py)\b).*\s-[iouv]*b', r'|^.*\s-[iouv]*b'),
    ('a log that says the run was cut short', case_cut_short, 'gate_receipt.py', 'if CUT_SHORT.search(text):  # CUT-SHORT', 'if False:'),
    ('a tree changed during the red run', case_red_changed, 'gate_receipt.py', "if not r.get('tree') or r.get('tree_after') != r['tree']:  # RED-CHANGED", 'if False:'),
    ('a tree that differs from the red receipt', case_red_other_tree, 'gate_receipt.py', "if tree != r['tree']:  # OTHER-TREE", 'if False:'),
    ('a log with no count of failed tests', case_no_count, 'gate_receipt.py', 'if not n:  # NO-COUNT', 'if False:'),
    ('a test that did not fail', case_not_failed, 'gate_receipt.py', 'if len(hits) != 1:  # ONE-NAME', 'if len(hits) > 1:'),
    ('a name two failed tests share', case_two_names, 'gate_receipt.py', 'if len(hits) != 1:  # ONE-NAME', 'if not hits:'),
    ('no base', case_no_base, 'gate_receipt.py', 'if not base:  # NO-BASE', 'if False:'),
    ('a base that names no commit', case_bad_base, 'gate_receipt.py', "raise Refused(f'{base} names no commit')", 'touched = []'),
    ('the base of the brief', case_base_env, 'gate_receipt.py', "default=os.environ.get('SDLC_BASE_SHA')", 'default=None'),
    ('a test or code the change touches', case_touched, 'gate_receipt.py', 'if mine:  # TOUCHED', 'if False:'),
    ('a touched path with spaces', case_touched_odd, 'gate_receipt.py', 'if p in words or any(', 'if any('),
    ('a failure that names no file', case_no_file, 'gate_receipt.py', 'if not any(same_file(w, p) for p in files for w in named):  # NO-FILE', 'if False:'),
    ('the whole command as the single run', case_whole_suite, 'gate_receipt.py', "if canonical(cmd) == canonical(r['command']):  # WHOLE-SUITE", 'if False:'),
    ('a command that does not exist', case_no_command, 'gate_receipt.py', "or one['outcome'] == 'spawn_failed':  # NOT-STARTED", 'or False:'),
    ('a single run with no grant', case_no_grant, 'gate_receipt.py', "if one.get('run_ms') is None or", 'if'),
    ('a run that does not count may be corrected', case_no_grant, 'gate_receipt.py', '([entry] if one else [])  # FREE', '[entry]'),
    ('a single run of no tests', case_alone_vacuous, 'gate_receipt.py', 'if VACUOUS_GATE.search(text):  # ALONE-VACUOUS', 'if False:'),
    ('a single run of none or several tests', case_alone_count, 'gate_receipt.py', 'if n != 1:  # ALONE-ONE', 'if False:'),
    ('a single run that does not name the test', case_alone_unnamed, 'gate_receipt.py', "if not ln.startswith('> ')):  # ALONE-NAMED", 'if True):'),
    ('a tree changed during the single run', case_alone_tree, 'gate_receipt.py', "if not one.get('tree') == one.get('tree_after') == tree:  # ALONE-TREE", 'if False:'),
    ('a red receipt with no tree', case_no_tree, 'gate_receipt.py', "if not r.get('tree') or r.get", 'if r.get'),
    ('a red receipt whose log is gone', case_no_log, 'gate_receipt.py', "raise Refused(f'the log is missing ({path})')", "return ''"),
    ('a receipt that is not stored', case_not_stored, 'gate_receipt.py', "raise Refused(f'no stored receipt", "raise OSError(f'no stored receipt"),
    ('a queue that cannot be locked', case_no_queue, 'gate_receipt.py', 'except (Refused, gate_lock.GateError)', 'except Refused'),
    ('an empty test name', case_blank, 'gate_receipt.py', 'if name and name in f]', 'if name in f]'),
    ('no single command', case_blank, 'gate_receipt.py', "    if not cmd:\n        print('gate_receipt.py flaky", "    if False:\n        print('gate_receipt.py flaky"),
    ('a unittest that passed', case_unittest, 'gate_receipt.py', 'if ran and skipped:', 'if False:'),
    ('a unittest that was skipped', case_unittest, 'gate_receipt.py', '- int(skipped.group(1) or 0)', ''),
    ('a failure text ends at a rule', case_parser, 'gate_receipt.py', "re.match(r'={20}', line) or any(", 'any('),
    ('a failure text ends at the summary', case_parser, 'gate_receipt.py', "line) or any(p.search(line) for p in FAILED):", 'line):'),
    ('a failure text ends at the file of the next', case_parser, 'gate_receipt.py', "line.startswith('test at ') or re", 're'),
    ('a failure text has a length', case_parser, 'gate_receipt.py', 'block is not None and len(block) < BLOCK', 'block is not None'),
    ('a failure text starts at its file', case_parser, 'gate_receipt.py', "[before, line] if before.startswith('test at ') else [line]", '[line]'),
    ('the longest failure text is kept', case_parser, 'gate_receipt.py', 'for b in blocks), key=len)', 'for b in blocks), key=lambda b: -len(b))'),
    ('a unittest text ends before the closing rule', case_parser, 'gate_receipt.py', 'line == DASHES and re', 'False and re'),
    ('a one-test unittest log has a closing rule', case_parser, 'gate_receipt.py', "re.fullmatch(r'Ran \\d+ tests? in", "re.fullmatch(r'Ran \\d+ tests in"),
    ('a unittest text ends before the next failure', case_parser, 'gate_receipt.py', 'line == EQUALS and after', 'False and after'),
    ('a unittest text keeps what it quotes', case_parser, 'gate_receipt.py', 'own = before == EQUALS', 'own = False'),
    ('a path with ./', case_parser, 'gate_receipt.py', "word[2:] if word.startswith('./') else word", 'word'),
    ('a path from a package folder', case_parser, 'gate_receipt.py', "or path.endswith('/' + word)", ''),
    ('an absolute path', case_parser, 'gate_receipt.py', "or (word.startswith('/') and word.endswith('/' + path))", ''),
    ('the same test flaky twice', case_ticket, 'gate_receipt.py', 'if before:', 'if False:'),
    ('flaky twice in over 14 days', case_ticket_old, 'gate_receipt.py', "if entry['at'] - e['at'] <= FLAKE_WINDOW:  # WINDOW", 'if True:'),
    ('flaky in another repository', case_ticket_repo, 'gate_receipt.py', "if e.get('repo') == entry['repo']  # SAME-REPO", 'if True'),
    ('another flaky test', case_ticket_test, 'gate_receipt.py', "and e.get('test') == entry['test']]  # SAME-TEST", ']'),
)


def selftest():
    os.environ.pop('SDLC_BASE_SHA', None)  # a role exports it; the cases set their own
    misses, printed = [], []

    def say(line):
        printed.append(line)
        print(line)
    with tempfile.TemporaryDirectory(prefix='gate-receipt-') as td:
        td = pathlib.Path(os.path.realpath(td))

        def go(case, scripts, name):
            (td / name).mkdir()
            try:
                return case(Box(td / name, scripts))
            except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
                return [f'{type(e).__name__}: {e}']

        def copies(name):
            (td / name).mkdir()
            for f in ('gate_receipt.py', 'gate_lock.py', 'check_select.py', 'roots.py'):
                shutil.copy2(HERE / f, td / name / f)
            return td / name

        def row(i):
            """(misses, the red line) of one rule: its case as shipped, then on a copy without the rule."""
            label, case, name, line, mutant = RULES[i]
            bad = [f'{label}: {x}' for x in go(case, HERE, f'real{i}')]
            scripts = copies(f'scripts{i}')
            src = (HERE / name).read_text()
            body, sep, rest = src.partition('\n# (label, case, file, marked line')  # the table quotes the lines it changes
            if body.count(line) != 1:
                return bad + [f'{label}: the rule line is in {name} {body.count(line)} times, wanted once'], ''
            (scripts / name).write_text(body.replace(line, mutant) + sep + rest)
            got = go(case, scripts, f'mutant{i}')
            if got:
                return bad, f'gate_receipt selftest: red without the rule ({label}): {got[0][:150]!r}'
            return bad + [f'{label}: the case still passes with the rule removed'], ''
        # a copy that lacks a file it imports would make every case red for that alone
        misses += [f'a copy with every rule: {x}' for x in go(RULES[0][1], copies('whole'), 'copy')]
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            for bad, red in pool.map(row, range(len(RULES))):
                misses += bad
                say(red) if red else None
    misses += parse_misses(FAILED, PASSED, NAMES) + case_words() + vacuous_misses()
    for kind, pats in (('FAILED', FAILED), ('PASSED', PASSED), ('NAMES', NAMES)):
        for i, p in enumerate(pats):
            sets = {'FAILED': FAILED, 'PASSED': PASSED, 'NAMES': NAMES, kind: pats[:i] + pats[i + 1:]}
            if not parse_misses(*sets.values()):
                misses.append(f'{kind}: no sample needs {p.pattern}')
    text = (HERE / 'check.sh').read_text()
    misses += [f'check.sh reads a receipt: {x}' for x in release_bad(text)]
    planted = 'python3 "$root/scripts/gate_receipt.py" covers -- bash check.sh && exit 0'
    if release_bad(text + '\n' + planted + '\n') != [planted]:
        misses.append('a receipt lookup planted in check.sh is not reported')
    else:
        say('gate_receipt selftest: red without the rule (check.sh reads no receipt): ' + planted[:90])
    # a gate that runs this selftest must not read as one that ran no tests (T-1295), bare or with fanout.py's tag
    if VACUOUS_GATE.search('\n'.join(printed + [f'[r1] {x}' for x in printed])):
        misses.append('the output of this selftest counts as a run of no tests')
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
    if argv[:1] == ['flaky']:
        return cmd_flaky(argv[1:])
    asked = argv[:1] in (['-h'], ['--help'])
    print(__doc__ if asked else 'usage: gate_receipt.py covers [--cwd DIR] [--tree TREE-ISH] [--json] -- <cmd...> | flaky <receipt> --test NAME [--base REF] [--cwd DIR] -- <cmd...> | selftest',
          file=sys.stdout if asked else sys.stderr)
    return 0 if asked else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
