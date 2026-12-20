#!/usr/bin/env python3
"""Collect a period of releases as one JSON object, the input of the ship digest page (T-1170).

Usage: digest.py collect --since DATE [--until DATE] [--link LABEL=URL]... [--repo PATH]
       digest.py selftest [FIXTURE]

`collect` prints the object of the contract table in docs/planning/ship-digest.md ("The JSON contract").
DATE is YYYY-MM-DD in the machine's local time zone; --until defaults to --since. --repo defaults to the
current directory's checkout. Read-only: git, `gh run list` and `gh run view --json`, and files.

  schema, period   1; {kind: day (one date) or week, start, end, tz}
  repo             {name, url} from `git remote get-url origin` (a GitHub url)
  releases[]       tags vX.Y.Z whose tag time falls in the period (tagger date, else commit date), oldest first;
                   report_url, plugins[] and tickets[] from docs/reports/<date>-release-<X-Y-Z>.md: its
                   `Marketplace release:` line (before the first `;` changed, after it unchanged) and its
                   Contents table (Ticket and Source columns)
  releases[].ci    `gh run list --branch <tag>` picks the run, `gh run view <id> --json` fills it; job seconds
                   are completedAt - startedAt, finished_at the last job's completedAt
  local_checks[]   the report's Verification table: name (Check), result (Result, verbatim), seconds (the one
                   `<n> s` in the result), sha (the first backticked hex)
  tickets[]        every ticket of those releases: the handoff (<work root>/[.]<n>-<slug>/handoff.md) gives
                   title; plugin is the title's second `: ` segment when it names a plugin, else its first,
                   else the Contents row's leading `plugin`:, else `repo` (unknown when no
                   handoff was read); issues are the Contents Source
                   `#N` refs, else the handoff's `issue:`; lane.opened_at is the `T-<n>: record lane` commit
                   time, merge_sha and lane.landed_at the `Merge lane/T-<n>-...` commit
  tickets[].cost   the records dir (order.records_dir; a lane worktree falls back to the main checkout's)
                   runs.jsonl: usd the sum of cost_usd, estimated when any cost_estimated is true, runs the
                   record count; one record with no cost_usd makes usd unknown
  learnings[]      [] (T-1171 adds them)
  links[]          each release report (kind report) and each --link (kind link)
  unknown[]        dotted paths not read, e.g. releases[v1.0.64].ci, tickets[T-1163].cost.usd; never a guess

`selftest` builds a synthetic repo with a fake gh and checks every field; given FIXTURE (the committed sample
scripts/fixtures/digest-2026-12-19.json, the ship-digest page's test input) it also checks that file's shape.

Exit 0 printed, 2 usage. Standard library only.
"""
import argparse, datetime, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import order, roots  # same scripts/ dir: records dir rule, state and work root

TAG = re.compile(r'^v(\d+\.\d+\.\d+)$')
TICKET = re.compile(r'\bT-(\d{3,5})\b')
SEC = re.compile(r'(\d+(?:\.\d+)?) ?s\b')
SHA = re.compile(r'`([0-9a-f]{7,40})`')


def run(argv, cwd=None, timeout=60):
    try:
        p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout if p.returncode == 0 else None


def git(repo, *args):
    return run(['git', '-C', repo, *args])


def iso(s):
    if not s:
        return None
    try:
        dt = datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
    except ValueError:
        return None
    return dt if dt.tzinfo else None


def gh_url(remote):
    if not remote:
        return None
    m = re.match(r'^(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([^/]+/[^/]+?)(?:\.git)?/?$', remote.strip())
    return 'https://github.com/' + m.group(1) if m else None


def main_checkout(repo):
    common = git(repo, 'rev-parse', '--path-format=absolute', '--git-common-dir')
    if not common:
        return None
    common = os.path.realpath(common.strip())
    return os.path.dirname(common) if os.path.basename(common) == '.git' else None


# ---------- release report ----------

def table(text, heading):
    """Rows (dicts by header) of the first table under `## <heading>`."""
    m = re.search(r'^## ' + re.escape(heading) + r'\s*$', text, re.M)
    if not m:
        return None
    rows, head = [], None
    for line in text[m.end():].splitlines():
        s = line.strip()
        if s.startswith('## '):
            break
        if not s.startswith('|'):
            if head is not None and s:
                break
            continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if head is None:
            head = cells
        elif all(re.fullmatch(r':?-+:?', c) for c in cells if c):
            continue
        else:
            rows.append(dict(zip(head, cells)))
    return rows if head is not None else None


def marketplace(text):
    m = re.search(r'^Marketplace release:(.*)$', text, re.M)
    if not m:
        return None
    line = m.group(1).split('. ')[0]
    changed, _, rest = line.partition(';')
    out = []
    for part, flag in ((changed, True), (rest, False)):
        for name, ver in re.findall(r'`([a-z][a-z0-9-]*)` (\d+\.\d+\.\d+)', part):
            out.append({'name': name, 'version': ver, 'changed': flag})
    return out or None


def local_check(row):
    result = row.get('Result', '')
    secs = SEC.findall(result)
    sha = SHA.search(result)
    return {'name': row.get('Check', ''), 'result': result,
            'seconds': float(secs[0]) if len(secs) == 1 else None, 'sha': sha.group(1) if sha else None}


# ---------- CI ----------

def ci_run(gh, repo, tag):
    """(ci dict, None) or (None, reason). Reads only; gh missing or failing is a reason."""
    if not gh or not shutil.which(gh):
        return None, 'gh unavailable'
    out = run([gh, 'run', 'list', '--branch', tag, '--limit', '20', '--json', 'databaseId,event,createdAt'], cwd=repo)
    try:
        runs = json.loads(out) if out else None
    except ValueError:
        runs = None
    if not runs:
        return None, 'no run'
    runs = [r for r in runs if r.get('event') == 'push'] or runs
    rid = min(runs, key=lambda r: r.get('createdAt') or '')['databaseId']
    out = run([gh, 'run', 'view', str(rid), '--json', 'databaseId,url,conclusion,startedAt,jobs'], cwd=repo)
    try:
        v = json.loads(out) if out else None
    except ValueError:
        v = None
    if not v:
        return None, 'run view failed'
    jobs, ends = [], []
    for j in v.get('jobs') or []:
        a, b = iso(j.get('startedAt')), iso(j.get('completedAt'))
        if b:
            ends.append(b)
        jobs.append({'name': j.get('name'), 'seconds': int((b - a).total_seconds()) if a and b else None,
                     'conclusion': j.get('conclusion') or None})
    return {'run_id': v.get('databaseId'), 'url': v.get('url'), 'conclusion': v.get('conclusion') or None,
            'started_at': v.get('startedAt'), 'finished_at': max(ends).isoformat().replace('+00:00', 'Z') if ends else None,
            'jobs': jobs}, None


# ---------- tickets ----------

def front(text):
    m = re.match(r'^---\n(.*?)\n---', text, re.S)
    fm = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(':')
        if sep:
            v = re.sub(r'\s+#.*$', '', v.strip())
            fm[k.strip()] = v.strip().strip('"').strip("'")
    return fm


def handoffs(repo):
    try:
        work = roots.ticket_dir(os.path.join(repo, '.sdlc'))
    except roots.Fail:
        return {}
    out = {}
    try:
        names = sorted(os.listdir(work))
    except OSError:
        return {}
    for n in names:
        m = re.match(r'^\.?(\d{3,5})-', n)
        p = os.path.join(work, n, 'handoff.md')
        if m and os.path.isfile(p):
            out.setdefault('T-' + m.group(1).zfill(4), os.path.join(str(work), n))
    return out


def plugin_of(title, change, plugins):
    segs = [s.strip() for s in (title or '').split(': ')]
    for s in segs[1:2] + segs[:1]:
        if s in plugins:
            return s
    m = re.match(r'^`([a-z][a-z0-9-]*)`:', change or '')
    if m and m.group(1) in plugins:
        return m.group(1)
    return 'repo'


def cost(records):
    path = os.path.join(records, 'runs.jsonl') if records else None
    if not path or not os.path.isfile(path):
        return None
    rows = []
    with open(path, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    rows.append({})
    priced = [r['cost_usd'] for r in rows if isinstance(r.get('cost_usd'), (int, float))]
    return {'usd': round(sum(priced), 6) if len(priced) == len(rows) else None,
            'estimated': any(r.get('cost_estimated') is True for r in rows), 'runs': len(rows)}


def records_for(repo, main, folder):
    for top in [repo] + ([main] if main and os.path.realpath(main) != os.path.realpath(repo) else []):
        rel = os.path.relpath(folder, repo)
        d = str(order.records_dir(os.path.join(top, rel)))
        if os.path.isfile(os.path.join(d, 'runs.jsonl')):
            return d
    return None


# ---------- collect ----------

def collect(repo, since, until, links=(), gh='gh', tz=None):
    tz = tz or datetime.datetime.now().astimezone().tzinfo
    start = datetime.datetime.combine(since, datetime.time(0), tz)
    end = datetime.datetime.combine(until, datetime.time(0), tz) + datetime.timedelta(days=1)
    unknown = []
    off = start.strftime('%z')
    out = {'schema': 1, 'period': {'kind': 'day' if since == until else 'week', 'start': since.isoformat(),
                                    'end': until.isoformat(), 'tz': off[:3] + ':' + off[3:]}}
    remote = (git(repo, 'remote', 'get-url', 'origin') or '').strip()
    url = gh_url(remote)
    common = main_checkout(repo)
    name = url.rsplit('/', 1)[1] if url else os.path.basename(common or os.path.realpath(repo))
    out['repo'] = {'name': name, 'url': url}
    if not url:
        unknown.append('repo.url')
    plugins = set(os.listdir(os.path.join(repo, 'plugins'))) if os.path.isdir(os.path.join(repo, 'plugins')) else set()

    refs = git(repo, 'for-each-ref', 'refs/tags', '--format=%(refname:short)\t%(creatordate:iso-strict)\t%(objectname)\t%(*objectname)') or ''
    tags = []
    for line in refs.splitlines():
        t, at, obj, peeled = (line.split('\t') + ['', '', ''])[:4]
        m = TAG.match(t)
        dt = iso(at)
        if m and dt and start <= dt < end:
            tags.append((dt, t, m.group(1), peeled or obj, at))
    tags.sort()

    releases, rows_by_ticket, link_out = [], {}, []
    for dt, tag, ver, sha, at in tags:
        key = 'releases[%s]' % tag
        rel = {'version': ver, 'tag': tag, 'tagged_at': at, 'commit': sha,
               'report_url': None, 'plugins': [], 'tickets': []}
        dash = ver.replace('.', '-')
        rdir = os.path.join(repo, 'docs', 'reports')
        hits = sorted(n for n in (os.listdir(rdir) if os.path.isdir(rdir) else []) if n.endswith('-release-%s.md' % dash))
        text = None
        if hits:
            rp = 'docs/reports/' + hits[-1]
            with open(os.path.join(repo, rp), encoding='utf-8') as f:
                text = f.read()
            if url:
                rel['report_url'] = '%s/blob/%s/%s' % (url, tag, rp)
                link_out.append({'label': 'Release %s report' % ver, 'url': rel['report_url'], 'kind': 'report'})
            else:
                unknown.append(key + '.report_url')
            pl = marketplace(text)
            if pl is None:
                unknown.append(key + '.plugins')
            else:
                rel['plugins'] = pl
            contents = table(text, 'Contents')
            if contents is None:
                unknown.append(key + '.tickets')
            else:
                for row in contents:
                    for t in TICKET.findall(row.get('Ticket', '')):
                        tid = 'T-' + t
                        if tid not in rel['tickets']:
                            rel['tickets'].append(tid)
                            rows_by_ticket.setdefault(tid, row)
            ver_rows = table(text, 'Verification')
            if ver_rows is None:
                rel['local_checks'] = []
                unknown.append(key + '.local_checks')
            else:
                rel['local_checks'] = [local_check(r) for r in ver_rows]
                for i, c in enumerate(rel['local_checks']):
                    for k in ('seconds', 'sha'):
                        if c[k] is None:
                            unknown.append('%s.local_checks[%d].%s' % (key, i, k))
        else:
            rel['local_checks'] = []
            unknown.extend(key + s for s in ('.report_url', '.plugins', '.tickets', '.local_checks'))
        ci, why = ci_run(gh, repo, tag)
        rel['ci'] = ci
        if ci is None:
            unknown.append(key + '.ci')
        else:
            for k in ('run_id', 'url', 'conclusion', 'started_at', 'finished_at'):
                if ci[k] is None:
                    unknown.append(key + '.ci.' + k)
            for i, j in enumerate(ci['jobs']):
                if j['seconds'] is None:
                    unknown.append('%s.ci.jobs[%d].seconds' % (key, i))
        releases.append(rel)
    out['releases'] = releases

    log = git(repo, 'log', '--first-parent', '--format=%H%x09%cI%x09%s', 'HEAD') or ''
    opened, merged = {}, {}
    for line in log.splitlines():
        h, at, subj = (line.split('\t', 2) + ['', ''])[:3]
        m = re.match(r'^(T-\d+): record lane\b', subj)
        if m:
            opened[m.group(1)] = at  # newest first: the last write is the oldest record
        m = re.match(r'^Merge lane/(T-\d+)-', subj)
        if m:
            merged.setdefault(m.group(1), (h, at))  # newest merge wins
    folders = handoffs(repo)
    main = common
    tickets = []
    seen = []
    for r in releases:
        seen.extend(t for t in r['tickets'] if t not in seen)
    for tid in seen:
        key = 'tickets[%s]' % tid
        row = rows_by_ticket.get(tid, {})
        folder = folders.get(tid)
        fm = {}
        if folder:
            with open(os.path.join(folder, 'handoff.md'), encoding='utf-8') as f:
                fm = front(f.read())
        title = fm.get('title') or None
        if title is None:
            unknown.append(key + '.title')
        issues = ['%s/issues/%s' % (url, n) for n in re.findall(r'#(\d+)', row.get('Source', ''))] if url else []
        if not issues and url and re.fullmatch(r'\d+', fm.get('issue', '')):
            issues = ['%s/issues/%s' % (url, fm['issue'])]
        if not issues and not url and (re.search(r'#\d+', row.get('Source', '')) or fm.get('issue')):
            unknown.append(key + '.issues')
        plugin = plugin_of(title, row.get('Change', ''), plugins)
        if plugin == 'repo' and title is None:
            plugin = None  # no title read and no plugin in the Contents row: unread, not `repo`
            unknown.append(key + '.plugin')
        t = {'id': tid, 'title': title, 'plugin': plugin, 'issues': issues,
             'merge_sha': merged.get(tid, (None, None))[0],
             'lane': {'opened_at': opened.get(tid), 'landed_at': merged.get(tid, (None, None))[1]}}
        if t['merge_sha'] is None:
            unknown.extend([key + '.merge_sha', key + '.lane.landed_at'])
        if t['lane']['opened_at'] is None:
            unknown.append(key + '.lane.opened_at')
        c = cost(records_for(repo, main, folder)) if folder else None
        t['cost'] = c or {'usd': None, 'estimated': None, 'runs': None}
        if c is None:
            unknown.append(key + '.cost')
        elif c['usd'] is None:
            unknown.append(key + '.cost.usd')
        tickets.append(t)
    out['tickets'] = tickets
    out['learnings'] = []
    for label, u in links:
        link_out.append({'label': label, 'url': u, 'kind': 'link'})
    out['links'] = link_out
    out['unknown'] = unknown
    return out


def day(s):
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise argparse.ArgumentTypeError('not a YYYY-MM-DD date: %r' % s)


def link(s):
    label, sep, u = s.partition('=')
    if not sep or not label or not u:
        raise argparse.ArgumentTypeError('--link needs LABEL=URL: %r' % s)
    return label, u


# ---------- selftest ----------

FIELDS = {
    '': {'schema': int, 'period': dict, 'repo': dict, 'releases': list, 'tickets': list, 'learnings': list,
         'links': list, 'unknown': list},
    'period': {'kind': str, 'start': str, 'end': str, 'tz': str},
    'repo': {'name': str, 'url': (str, type(None))},
    'release': {'version': str, 'tag': str, 'tagged_at': str, 'commit': str, 'report_url': (str, type(None)),
                'plugins': list, 'tickets': list, 'ci': (dict, type(None)), 'local_checks': list},
    'ci': {'run_id': int, 'url': str, 'conclusion': str, 'started_at': str, 'finished_at': str, 'jobs': list},
    'job': {'name': str, 'seconds': (int, type(None)), 'conclusion': (str, type(None))},
    'local_check': {'name': str, 'result': str, 'seconds': (float, type(None)), 'sha': (str, type(None))},
    'ticket': {'id': str, 'title': (str, type(None)), 'plugin': (str, type(None)), 'issues': list, 'merge_sha': (str, type(None)),
               'lane': dict, 'cost': dict},
    'lane': {'opened_at': (str, type(None)), 'landed_at': (str, type(None))},
    'cost': {'usd': (float, int, type(None)), 'estimated': (bool, type(None)), 'runs': (int, type(None))},
    'link': {'label': str, 'url': str, 'kind': str},
}


def shape_errors(d):
    errs = []

    def chk(obj, kind, where):
        if not isinstance(obj, dict):
            errs.append('%s: not an object' % where)
            return
        spec = FIELDS[kind]
        for k, t in spec.items():
            if k not in obj:
                errs.append('%s.%s: missing' % (where, k))
            elif not isinstance(obj[k], t) or (t is int and isinstance(obj[k], bool)):
                errs.append('%s.%s: %r' % (where, k, type(obj[k]).__name__))
    chk(d, '', '$')
    if errs:
        return errs
    chk(d['period'], 'period', 'period')
    chk(d['repo'], 'repo', 'repo')
    for r in d['releases']:
        chk(r, 'release', 'releases[%s]' % r.get('tag'))
        if isinstance(r.get('ci'), dict):
            chk(r['ci'], 'ci', 'ci')
            for j in r['ci'].get('jobs', []):
                chk(j, 'job', 'job')
        for c in r.get('local_checks', []):
            chk(c, 'local_check', 'local_check')
        for p in r.get('plugins', []):
            if not (isinstance(p, dict) and isinstance(p.get('name'), str) and isinstance(p.get('version'), str)):
                errs.append('plugin: %r' % (p,))
    for t in d['tickets']:
        chk(t, 'ticket', 'tickets[%s]' % t.get('id'))
        chk(t.get('lane'), 'lane', 'lane')
        chk(t.get('cost'), 'cost', 'cost')
    for l in d['links']:
        chk(l, 'link', 'link')
    return errs


REPORT = """# Release 1.0.2 (2026-01-05)

Marketplace release: `sdlc` 1.1.0, `design` 0.2.0; `context` 0.1.0 unchanged. It ships T-0001 and T-0002.

## Contents

| Ticket | Source | Change | Verifier |
|---|---|---|---|
| T-0001 | #11 | `sdlc`: a change | pass |
| T-0002 | maintainer | `design`: another | pass |
| T-0003 | maintainer | a ticket with no handoff | pass |
| none | maintainer | docs | none |

## Verification

| Check | Result |
|---|---|
| `bash check.sh` (full) | 75 jobs ok in 471 s on `abcdef123` |
| `make lint` | pass |
"""

FAKE_GH = r'''#!/usr/bin/env python3
import json, sys
a = sys.argv[1:]
if a[:2] == ['run', 'list']:
    print(json.dumps([{"databaseId": 77, "event": "push", "createdAt": "2026-01-05T13:00:00Z"}]))
elif a[:2] == ['run', 'view']:
    print(json.dumps({"databaseId": 77, "url": "https://github.com/acme/widgets/actions/runs/77",
        "conclusion": "success", "startedAt": "2026-01-05T13:00:05Z",
        "jobs": [{"name": "check", "startedAt": "2026-01-05T13:00:05Z", "completedAt": "2026-01-05T13:02:05Z", "conclusion": "success"},
                 {"name": "browser", "startedAt": "2026-01-05T13:00:05Z", "completedAt": "2026-01-05T13:05:00Z", "conclusion": "success"}]}))
else:
    sys.exit(1)
'''


def build_repo(top):
    def g(*a, date='2026-01-05T10:00:00+01:00'):
        env = dict(os.environ, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date, GIT_AUTHOR_NAME='t',
                   GIT_AUTHOR_EMAIL='t@example.com', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.com')
        subprocess.run(['git', '-C', top, *a], check=True, capture_output=True, env=env)

    def w(rel, text):
        p = os.path.join(top, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
    g('init', '-q', '-b', 'main')
    g('remote', 'add', 'origin', 'https://github.com/acme/widgets.git')
    w('.sdlc/config', 'work_root: docs/work\n')
    w('plugins/sdlc/README.md', 'x\n')
    w('plugins/design/README.md', 'x\n')
    w('docs/work/.0001-alpha/handoff.md', '---\nid: T-0001\nissue: 11\ntitle: "feature: sdlc: alpha"\n---\n')
    w('docs/work/.0002-beta/handoff.md', '---\nid: T-0002\ntitle: "beta without a plugin segment"\n---\n')
    w('.gitignore', '.sdlc/runtime/\n')
    g('add', '-A')
    g('commit', '-q', '-m', 'init', date='2026-01-04T09:00:00+01:00')
    g('commit', '-q', '--allow-empty', '-m', 'T-0001: record lane T-0001-a', date='2026-01-05T09:00:00+01:00')
    g('checkout', '-q', '-b', 'lane/T-0001-a')
    g('commit', '-q', '--allow-empty', '-m', 'T-0001: the work', date='2026-01-05T09:30:00+01:00')
    g('checkout', '-q', 'main')
    g('merge', '-q', '--no-ff', '-m', 'Merge lane/T-0001-a: T-0001', 'lane/T-0001-a', date='2026-01-05T10:00:00+01:00')
    w('docs/reports/2026-01-05-release-1-0-2.md', REPORT)
    g('add', '-A')
    g('commit', '-q', '-m', 'release 1.0.2', date='2026-01-05T12:00:00+01:00')
    g('tag', '-a', 'v1.0.2', '-m', 'v1.0.2', date='2026-01-05T12:30:00+01:00')
    g('tag', '-a', 'v1.0.1', '-m', 'v1.0.1', 'HEAD~1', date='2026-01-03T12:30:00+01:00')
    w('.sdlc/runtime/tasks/0001-alpha/runs.jsonl',
      '{"role":"solo","cost_usd":1.5,"cost_estimated":true}\n{"role":"verifier","cost_usd":0.25,"cost_estimated":false}\n')
    w('.sdlc/runtime/tasks/0002-beta/runs.jsonl', '{"role":"solo","cost_usd":null}\n')


def selftest(fixture=None):
    fails = []

    def check(name, ok, detail=''):
        print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else ': ' + str(detail)))
        if not ok:
            fails.append(name)
    utc = datetime.timezone.utc
    day1 = datetime.date(2026, 1, 5)
    with tempfile.TemporaryDirectory() as tmp:
        top = os.path.join(tmp, 'repo')
        os.makedirs(top)
        build_repo(top)
        fake = os.path.join(tmp, 'gh')
        with open(fake, 'w', encoding='utf-8') as f:
            f.write(FAKE_GH)
        os.chmod(fake, 0o755)
        d = collect(top, day1, day1, [('Plan', 'https://example.com/plan')], gh=fake, tz=utc)
        errs = shape_errors(d)
        check('(a) every field of the contract table is present with its type', not errs, errs)
        check('(b) period is a day in the given tz', d['period'] == {'kind': 'day', 'start': '2026-01-05', 'end': '2026-01-05', 'tz': '+00:00'}, d['period'])
        check('(c) repo name and url come from origin', d['repo'] == {'name': 'widgets', 'url': 'https://github.com/acme/widgets'}, d['repo'])
        rels = d['releases']
        check('(d) only the tag in the period is a release', [r['tag'] for r in rels] == ['v1.0.2'], [r['tag'] for r in rels])
        r = rels[0] if rels else {}
        check('(e) plugins from the Marketplace line, changed before the semicolon',
              r.get('plugins') == [{'name': 'sdlc', 'version': '1.1.0', 'changed': True}, {'name': 'design', 'version': '0.2.0', 'changed': True},
                                   {'name': 'context', 'version': '0.1.0', 'changed': False}], r.get('plugins'))
        check('(f) tickets from the Contents table, the none row skipped', r.get('tickets') == ['T-0001', 'T-0002', 'T-0003'], r.get('tickets'))
        check('(g) report_url is the blob at the tag', r.get('report_url') == 'https://github.com/acme/widgets/blob/v1.0.2/docs/reports/2026-01-05-release-1-0-2.md', r.get('report_url'))
        ci = r.get('ci') or {}
        check('(h) ci from gh run view: job seconds and finished_at', ci.get('run_id') == 77 and [j['seconds'] for j in ci.get('jobs', [])] == [120, 295]
              and ci.get('finished_at') == '2026-01-05T13:05:00Z', ci)
        lc = r.get('local_checks') or []
        check('(i) local checks from the Verification table: seconds and sha read, absent ones unknown',
              len(lc) == 2 and lc[0]['seconds'] == 471.0 and lc[0]['sha'] == 'abcdef123' and lc[1]['seconds'] is None
              and 'releases[v1.0.2].local_checks[1].seconds' in d['unknown'] and 'releases[v1.0.2].local_checks[1].sha' in d['unknown'], (lc, d['unknown']))
        t = {x['id']: x for x in d['tickets']}
        a, b = t.get('T-0001', {}), t.get('T-0002', {})
        check('(j) ticket plugin from the title second segment; else the Contents row; issues from Source',
              a.get('plugin') == 'sdlc' and b.get('plugin') == 'design' and a.get('issues') == ['https://github.com/acme/widgets/issues/11'], (a, b))
        check('(k) lane opened at the record lane commit, landed at the merge commit',
              a.get('lane') == {'opened_at': '2026-01-05T09:00:00+01:00', 'landed_at': '2026-01-05T10:00:00+01:00'} and bool(a.get('merge_sha')), a)
        check('(l) cost summed from runs.jsonl, estimated when any record is', a.get('cost') == {'usd': 1.75, 'estimated': True, 'runs': 2}, a.get('cost'))
        check('(m) an unpriced run and a ticket with no lane are unknown, never 0 or a guess',
              b.get('cost', {}).get('usd') is None and b.get('merge_sha') is None
              and {'tickets[T-0002].cost.usd', 'tickets[T-0002].merge_sha', 'tickets[T-0002].lane.opened_at'} <= set(d['unknown']), (b, d['unknown']))
        c3 = t.get('T-0003', {})
        check('(m2) a ticket with no handoff: title, plugin and cost unknown, plugin not guessed as repo',
              c3.get('plugin') is None and c3.get('title') is None
              and {'tickets[T-0003].title', 'tickets[T-0003].plugin', 'tickets[T-0003].cost'} <= set(d['unknown']), (c3, d['unknown']))
        check('(n) learnings empty; links carry the report and --link',
              d['learnings'] == [] and [(l['kind'], l['label']) for l in d['links']] == [('report', 'Release 1.0.2 report'), ('link', 'Plan')], d['links'])
        g = collect(top, day1, day1, gh=os.path.join(tmp, 'no-such-gh'), tz=utc)
        gr = g['releases'][0] if g['releases'] else {}
        check('(o) gh unavailable: ci is null and listed in unknown, the rest still read',
              gr.get('ci') is None and 'releases[v1.0.2].ci' in g['unknown'] and gr.get('tickets') == ['T-0001', 'T-0002', 'T-0003'] and not shape_errors(g),
              (gr, g['unknown']))
        mut = json.loads(json.dumps(d))
        del mut['tickets'][0]['lane']
        check('(p) negative control: a dropped field fails the shape check', bool(shape_errors(mut)), 'no error')
        w = collect(top, datetime.date(2026, 1, 3), day1, gh=fake, tz=utc)
        check('(q) a range is a week and holds both tags oldest first', w['period']['kind'] == 'week' and [r['tag'] for r in w['releases']] == ['v1.0.1', 'v1.0.2'],
              (w['period'], [r['tag'] for r in w['releases']]))
        p = subprocess.run([sys.executable, os.path.abspath(__file__), 'collect', '--since', 'bad'], capture_output=True, text=True)
        check('(r) a bad date exits 2', p.returncode == 2, p.returncode)
    if fixture:
        with open(fixture, encoding='utf-8') as f:
            fx = json.load(f)
        errs = shape_errors(fx)
        check('(s) the committed sample has the contract shape and no home path',
              not errs and fx.get('learnings') == [] and not re.search(r'/(Users|home)/', json.dumps(fx)), errs)
    print('%d failed' % len(fails) if fails else 'all ok')
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ['selftest']:
        return selftest(argv[1] if len(argv) > 1 else None)
    ap = argparse.ArgumentParser(prog='digest.py')
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('collect')
    c.add_argument('--since', type=day, required=True)
    c.add_argument('--until', type=day)
    c.add_argument('--link', type=link, action='append', default=[])
    c.add_argument('--repo', default='.')
    a = ap.parse_args(argv)
    until = a.until or a.since
    if until < a.since:
        ap.error('--until is before --since')
    top = (git(a.repo, 'rev-parse', '--show-toplevel') or '').strip()
    if not top:
        ap.error('not a git checkout: %s' % a.repo)
    json.dump(collect(top, a.since, until, a.link), sys.stdout, indent=2)
    sys.stdout.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
