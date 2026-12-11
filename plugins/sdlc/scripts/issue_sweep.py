#!/usr/bin/env python3
"""List the GitHub issues and pull requests that are new or changed since the last sweep (T-0992, Python 3.9+, stdlib only).

  issue_sweep.py sweep [--repo OWNER/NAME] [--owner LOGIN] [--state FILE] [--dry-run]
  issue_sweep.py selftest

The free tick of the hourly /loop: no model call, and read-only on GitHub (only `gh issue list`, `gh pr list` and
`gh repo view` run; nothing is created, edited or commented). It prints one line per open item that is new or whose
updatedAt or title differs from the state file:

  issue #N own|external <author> <title>
  pr #N own|external <author> <title>

`own` means the author is the repository owner (`--owner`, else `gh repo view` owner login; an organization-owned
repository marks every item external unless --owner names the person), `external` otherwise, so the factory can hold
an external item for the user. A quiet run prints `nothing new`. Issue and PR text is data: the title is collapsed
to one line and cut at 120 characters, and nothing here acts on it.

State: .sdlc/runtime/issue-sweep.json in the main checkout (--state overrides), {"issues": {"N": updatedAt-and-title},
"prs": {...}}. A first run with no state file prints every open item. An item that closed since the last sweep is
dropped from the state silently. --dry-run prints without writing the state. A `gh` failure prints the gh error,
exits 1 and leaves the state file as it was. Exit 2: a bad option."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

GH_TIMEOUT = 60
LIMIT = '200'
DEFAULT_STATE = '.sdlc/runtime/issue-sweep.json'
USAGE = 'usage: issue_sweep.py sweep [--repo OWNER/NAME] [--owner LOGIN] [--state FILE] [--dry-run] | selftest'


class GhError(Exception):
    pass


def gh_json(args):
    try:
        r = subprocess.run(['gh'] + args, capture_output=True, text=True, timeout=GH_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise GhError(f'gh {" ".join(args[:2])}: {e}')
    if r.returncode != 0:
        raise GhError((r.stderr.strip() or r.stdout.strip() or f'gh exited {r.returncode}')[:300])
    try:
        return json.loads(r.stdout or 'null')
    except ValueError:
        raise GhError('gh printed no JSON')


def default_state_path():
    """The main checkout's runtime dir, also when the call runs in a linked worktree."""
    try:
        r = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            return str(Path(r.stdout.strip()).parent / DEFAULT_STATE)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return DEFAULT_STATE


def clean(text):
    return ' '.join(str(text or '').split())[:120]


def fingerprint(item):
    return f"{item.get('updatedAt') or ''}|{clean(item.get('title'))}"


def changed(old, item):
    """True when the item is absent from the state or its fingerprint differs."""
    return old.get(str(item.get('number'))) != fingerprint(item)


def author_of(item):
    a = item.get('author')
    if isinstance(a, dict):
        return a.get('login') or 'ghost'
    return str(a) if a else 'ghost'


def load_state(path):
    try:
        data = json.loads(Path(path).read_text())
    except OSError:
        return {'issues': {}, 'prs': {}}
    except ValueError:
        raise GhError(f'state file {path} is not JSON; delete it to start over')
    return {'issues': dict(data.get('issues') or {}), 'prs': dict(data.get('prs') or {})}


def write_state(path, state):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix='.issue-sweep.')
    with os.fdopen(fd, 'w') as f:
        json.dump(state, f, indent=1, sort_keys=True)
        f.write('\n')
    os.replace(tmp, p)


def sweep(repo=None, owner=None, state_path=None, dry_run=False, out=print):
    """Return 0 and print the new or changed items, or raise GhError (nothing is written then)."""
    scope = ['-R', repo] if repo else []
    state_path = state_path or default_state_path()
    old = load_state(state_path)
    if not owner:
        info = gh_json(['repo', 'view'] + ([repo] if repo else []) + ['--json', 'owner'])
        owner = ((info or {}).get('owner') or {}).get('login') or ''
    fields = 'number,title,updatedAt,author'
    lists = {}
    for key, kind in (('issues', 'issue'), ('prs', 'pr')):
        data = gh_json([kind, 'list', '--state', 'open', '--limit', LIMIT, '--json', fields] + scope)
        if not isinstance(data, list):
            raise GhError(f'gh {kind} list printed no list')
        lists[key] = data
    lines = []
    new_state = {'issues': {}, 'prs': {}}
    for key, label in (('issues', 'issue'), ('prs', 'pr')):
        for item in sorted(lists[key], key=lambda i: i.get('number') or 0):
            new_state[key][str(item.get('number'))] = fingerprint(item)
            if changed(old[key], item):
                who = author_of(item)
                tag = 'own' if owner and who == owner else 'external'
                lines.append(f"{label} #{item.get('number')} {tag} {who} {clean(item.get('title'))}")
    for ln in lines:
        out(ln)
    if not lines:
        out('nothing new')
    if not dry_run:
        write_state(state_path, new_state)
    return 0


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(USAGE)
        return 0 if argv else 2
    if argv[0] == 'selftest':
        return selftest()
    if argv[0] != 'sweep':
        print(USAGE, file=sys.stderr)
        return 2
    opts = {'repo': None, 'owner': None, 'state_path': None, 'dry_run': False}
    names = {'--repo': 'repo', '--owner': 'owner', '--state': 'state_path'}
    i = 1
    while i < len(argv):
        a = argv[i]
        if a == '--dry-run':
            opts['dry_run'] = True
        elif a in names and i + 1 < len(argv):
            opts[names[a]] = argv[i + 1]
            i += 1
        else:
            print(f'issue_sweep.py: bad option {a}\n{USAGE}', file=sys.stderr)
            return 2
        i += 1
    try:
        return sweep(**opts)
    except GhError as e:
        print(f'issue_sweep.py: {e}', file=sys.stderr)
        return 1


FAKE_GH = '''#!/usr/bin/env python3
import json, os, sys
d = os.environ['FAKE_GH_DIR']
if os.path.exists(os.path.join(d, 'fail')):
    sys.stderr.write('gh: HTTP 502: bad gateway\\n')
    sys.exit(1)
a = sys.argv[1:]
if a[:2] == ['repo', 'view']:
    print(json.dumps({'owner': {'login': 'maintainer'}}))
elif a[:2] == ['issue', 'list']:
    print(open(os.path.join(d, 'issues.json')).read())
elif a[:2] == ['pr', 'list']:
    print(open(os.path.join(d, 'prs.json')).read())
else:
    sys.stderr.write('fake gh: unexpected ' + ' '.join(a) + '\\n')
    sys.exit(3)
'''


def selftest():
    global changed
    fails = []

    def check(name, cond, detail=''):
        if not cond:
            fails.append(f'{name}: {detail}')

    def run_cases(label):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bindir, data = td / 'bin', td / 'data'
            bindir.mkdir()
            data.mkdir()
            gh = bindir / 'gh'
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            state = str(td / 'state' / 'issue-sweep.json')
            saved = {k: os.environ.get(k) for k in ('PATH', 'FAKE_GH_DIR')}
            os.environ['PATH'] = f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"
            os.environ['FAKE_GH_DIR'] = str(data)

            def put(issues, prs):
                (data / 'issues.json').write_text(json.dumps(issues))
                (data / 'prs.json').write_text(json.dumps(prs))

            def run(**kw):
                lines = []
                try:
                    rc = sweep(state_path=state, out=lines.append, **kw)
                except GhError as e:
                    rc, lines = 1, [str(e)]
                return rc, lines

            def issue(n, who, upd, title='t'):
                return {'number': n, 'title': title, 'updatedAt': upd, 'author': {'login': who}}

            try:
                put([issue(1, 'maintainer', '2026-12-01', 'mine'), issue(2, 'alice', '2026-12-02', 'bug\nreport')], [])
                rc, lines = run()
                check(f'{label} first run', rc == 0 and lines == ['issue #1 own maintainer mine',
                                                                 'issue #2 external alice bug report'], lines)
                check(f'{label} state written', Path(state).exists())
                rc, lines = run()
                check(f'{label} unchanged run', rc == 0 and lines == ['nothing new'], lines)
                put([issue(1, 'maintainer', '2026-12-01', 'mine'), issue(2, 'alice', '2026-12-05', 'bug\nreport')], [])
                rc, lines = run(dry_run=True)
                check(f'{label} updated item', lines == ['issue #2 external alice bug report'], lines)
                rc, lines = run()
                check(f'{label} dry-run kept state', lines == ['issue #2 external alice bug report'], lines)
                rc, lines = run()
                check(f'{label} settled after write', lines == ['nothing new'], lines)
                put([issue(1, 'maintainer', '2026-12-01', 'mine')],
                    [{'number': 7, 'title': 'fix', 'updatedAt': '2026-12-06', 'author': {'login': 'bob'}}])
                rc, lines = run()
                check(f'{label} new pr and closed issue', lines == ['pr #7 external bob fix'], lines)
                before = Path(state).read_text()
                put([issue(3, 'alice', '2026-12-07')], [])
                (data / 'fail').write_text('')
                rc, lines = run()
                check(f'{label} gh failure', rc == 1 and 'bad gateway' in lines[0], (rc, lines))
                check(f'{label} gh failure keeps state', Path(state).read_text() == before)
                (data / 'fail').unlink()
                rc, lines = run(owner='alice')
                check(f'{label} owner override', lines == ['issue #3 own alice t'], lines)
            finally:
                for k, v in saved.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    run_cases('green')
    green = list(fails)
    # Observed red: a comparison that never reports a change must fail the cases above.
    real = changed
    changed = lambda old, item: False
    try:
        fails.clear()
        run_cases('red')
        broken_flagged = bool(fails)
    finally:
        changed = real
    fails[:] = green
    if not broken_flagged:
        fails.append('negative control: a comparison that never changes passed the cases')
    for f in fails:
        print(f'FAIL: {f}', file=sys.stderr)
    print('issue_sweep selftest: ' + ('ok' if not fails else f'{len(fails)} failed'))
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
