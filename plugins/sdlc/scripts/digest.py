#!/usr/bin/env python3
"""Collect a period of releases as one JSON object, the input of the ship digest page (T-1170).

Usage: digest.py collect --since DATE [--until DATE] [--link LABEL=URL]... [--repo PATH]
       digest.py selftest [FIXTURE]

`collect` prints the object of the contract table in docs/specs/ship-digest.md ("The JSON contract").
The JSON covers the requested window. On stderr collect names the minimum design plugin version and counts older open learning bullets explicitly marked in NOTES.md and gives the --since that includes them.
DATE is YYYY-MM-DD in the machine's local time zone; --until defaults to --since. --repo defaults to the
current directory's checkout. Read-only: git (log, blame), `gh run list`, `gh run view --json` and `gh issue list`, and files.

  schema, period   1; {kind: day (one date) or week, start, end, tz}
  repo             {name, url} from `git remote get-url origin` (a GitHub url)
  releases[]       tags vX.Y.Z whose tag time falls in the period (tagger date, else commit date), oldest first;
                   report_url, plugins[] and tickets[] from docs/reports/<date>-release-<X-Y-Z>.md: its
                   `Marketplace release:` line (before the first `;` changed, after it unchanged) and its
                   Contents table (Ticket and Source columns)
  releases[].upgrade_notes, not_tested, known_limits
                   the items of the report's `## Upgrade notes`, `## Still UNVERIFIED` and `## Known limits` (or
                   `Known limitations`) sections, [] for one that says none, null for a section the report lacks
  releases[].changes
                   one {tickets, text, check} per Contents row, a row without a ticket too: its Change cell and
                   its Verifier or Checked by cell as written
  releases[].ci    `gh run list --branch <tag>` picks the run, `gh run view <id> --json` fills it; job seconds
                   are completedAt - startedAt, finished_at the last job's completedAt; a job with no completedAt
                   (gh's 0001-01-01 for one still running) has null seconds and leaves finished_at null;
                   conclusion is null while the run is going
  local_checks[]   the report's Verification table: name (Check), result (Result, verbatim), seconds (the one
                   `<n> s` in the result), sha (the first backticked hex)
  tickets[]        every ticket of those releases: the handoff (<work root>/[.]<n>-<slug>/handoff.md) gives
                   title; plugin is the title's second `: ` segment when it names a plugin, else its first,
                   else the plugin whose skills/ holds a skill named by the first, else the Contents
                   row's leading `plugin`:, else `repo` (unknown when no
                   handoff was read); issues are the Contents Source
                   `#N` refs, else the handoff's `issue:`; lane.opened_at is the `T-<n>: record lane` commit
                   time, merge_sha and lane.landed_at the `Merge lane/T-<n>-...` commit
  tickets[].cost   the records dir (order.records_dir; a lane worktree falls back to the main checkout's)
                   runs.jsonl: usd the sum of cost_usd, estimated when any cost_estimated is true, runs the
                   record count; one record with no cost_usd makes usd unknown
  learnings[]      candidates from records (T-1171), each the plan's record {n, at, observation, evidence, mark, mechanism,
                   kind, status, change}, numbered by `at`, the evidence time. Sources: a verifier fail then a pass on a
                   shipped ticket (runs.jsonl order, the fail's `## For the next attempt`); report.py snapshots under
                   .sdlc/runtime/report/ stamped in the window with rework, retries or stall flagged (none: unknown
                   learnings.report_signals; report.py is never run); `gh issue list` issues opened in the window after
                   the release of a shipped ticket or version they name, their own id aside; each new `Still UNVERIFIED`
                   line of a release report (a `Carried:` line skipped), at the tag time; per CI run a failed job or a
                   re-run, and per job name a job over half its run's wall time; bullets of NOTES.md headings dated in
                   the window, at the line's blame time. Rules: no evidence pointer, dropped; `fixed` with no commit or
                   ticket in `change`, `mitigated` when the source saw it closed, else `open`; mark `checked` only when
                   this run opened the pointer (a path:line read, a URL fetched through gh) and it holds the claim;
                   public false when the evidence is a path git ignores (.sdlc/runtime/...), so no reader can open it;
                   next, the next step, only for an open issue and an untested line
  links[]          each release report (kind report) and each --link (kind link)
  unknown[]        dotted paths not read, e.g. releases[v1.0.64].ci, tickets[T-1163].cost.usd, learnings.issues; never a guess

`selftest` builds a synthetic repo with a fake gh and checks every field, one case per learning source and a
negative control per rule, and validates the output against scripts/fixtures/digest.schema.json (the generated
copy of the ship-digest skill's input contract) with a standard-library checker and its negative controls; given FIXTURE (the committed sample scripts/fixtures/digest-2026-12-19.json, the
ship-digest page's test input) it also checks that file's shape, its schema and its learnings.

Exit 0 printed, 2 usage. Standard library only.
"""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import order, results, roots  # same scripts/ dir: records dir rule, the recorded verdict, state and work root
import iso_dates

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
        dt = iso_dates.timestamp(s.replace('Z', '+00:00'))
    except ValueError:
        return None
    # gh gives an unfinished job the zero time 0001-01-01: that is no time, so unknown
    return dt if dt.tzinfo and dt.year > 1 else None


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

UNREAD = 'this row of the report has too few or too many cells'


def cells(row):
    """GitHub splits at unescaped pipes before reading inline Markdown, including code spans."""
    return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', re.sub(r'^\||(?<!\\)\|$', '', row))]


def table(text, heading):
    """Rows (dicts by header) of the first table under `## <heading>`. A row whose cells do not fit the header has only
    its first cell by name and all of them under None: no one can say which cell holds the result."""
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
        row = cells(s)
        if head is None:
            head = row
        elif row and all(re.fullmatch(r':?-+:?', c) for c in row):
            continue
        else:
            rows.append(dict(zip(head, row)) if len(row) == len(head) else {head[0]: row[0], None: row})
    return rows if head is not None else None


def items(text, *headings):
    """The items under the first `## <heading>` found: each bullet or numbered line with the lines that continue it, and
    each paragraph outside a list. [] when the only item says none; None when the report has no such section."""
    m = re.search(r'^## (?:%s)\s*$' % '|'.join(re.escape(h) for h in headings), text, re.M | re.I)
    if not m:
        return None
    out, more = [], False
    for line in text[m.end():].splitlines():
        s = line.strip()
        if line.startswith('## '):
            break
        if not s or s.startswith(('#', '|', '```')):
            more = False
            continue
        b = re.match(r'(?:[-*]|\d+[.)])\s+(.*)', s)
        if b or not more:
            out.append(b.group(1) if b else s)
        else:
            out[-1] += ' ' + s
        more = True
    out = [HOME.sub('~', i) for i in out]
    return [] if len(out) == 1 and re.fullmatch(r'(?:none|nothing)\.?', out[0], re.I) else out


def changes(rows):
    """One {tickets, text, check} per Contents row that has a Change cell, a row without a ticket too. A row that could not
    be read keeps its text and carries the same marker as an unreadable Verification row."""
    out = []
    for row in rows:
        text = row.get('Change')
        check = row.get('Verifier') or row.get('Checked by') or None
        if None in row:
            raw = row[None][1:] if 'Ticket' in row else row[None]
            text, check = ' | '.join(raw) or row[None][0] or UNREAD, UNREAD
        if text or check:
            out.append({'tickets': ['T-' + t for t in dict.fromkeys(TICKET.findall(row.get('Ticket', '')))],
                        'text': HOME.sub('~', text or 'Change not recorded'), 'check': check})
    return out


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
    if None in row:
        return {'name': ' | '.join(row[None]), 'result': UNREAD, 'seconds': None, 'sha': None}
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
    out = run([gh, 'run', 'view', str(rid), '--json', 'databaseId,url,conclusion,startedAt,attempt,jobs'], cwd=repo)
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
            'started_at': v.get('startedAt'), 'finished_at': max(ends).isoformat().replace('+00:00', 'Z') if ends and len(ends) == len(jobs) else None,
            'jobs': jobs, '_raw': v}, None  # collect pops _raw: the learnings read job urls, times and attempt from it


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


def plugin_of(title, change, plugins, skills=None):
    segs = [s.strip() for s in (title or '').split(': ')]
    for s in segs[1:2] + segs[:1]:
        if s in plugins:
            return s
    for s in segs[:1]:
        if s in (skills or {}):
            return skills[s]  # a title led by a skill name (`system-atlas: ...`) is its plugin's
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


# ---------- learnings ----------

FIELDS_LEARNING = ('n', 'at', 'observation', 'evidence', 'mark', 'mechanism', 'kind', 'status', 'change')
KINDS = ('plugin', 'repo', 'host', 'process')
STATUSES = ('open', 'mitigated', 'fixed', 'accepted')
REF = re.compile(r'^(?:T-\d{3,5}|[0-9a-f]{7,40})$')
WATCHED = ('rework', 'retries', 'stall')
MET = re.compile(r':\s*met\b')
HOME = re.compile(r'/(?:Users|home)/[^/\s`]+')
UTC = datetime.timezone.utc


def cand(at, observation, evidence, quote, kind='repo', status='open', change='none', mechanism='not diagnosed', resolved=False, next_step=None):
    """A raw candidate. quote is the text the pointer must show for mark checked; resolved says the source saw it
    closed, so a `fixed` with no commit or ticket becomes mitigated, not open."""
    return {'at': at, 'observation': HOME.sub('~', observation), 'evidence': evidence, 'mechanism': mechanism,
            'kind': kind, 'status': status, 'change': change, '_quote': quote, '_resolved': resolved, '_next': next_step}


def sentence(s):
    return re.split(r'(?<=[.!?])\s+(?=[A-Z`(])', s.strip())[0]


def when(at):
    t = iso(at)
    if t is None and at and re.fullmatch(r'\d{4}-\d{2}-\d{2}', at):
        t = datetime.datetime.combine(datetime.date.fromisoformat(at), datetime.time(0), UTC)
    return t or datetime.datetime.max.replace(tzinfo=UTC)


def shows(c, tops, fetched):
    """True only when the collector opened the pointer in this run and it holds the quoted claim: a URL fetched
    through gh (fetched maps it to the text read), or a repo-relative `path[:line]` read here."""
    ev, q = (c.get('evidence') or '').strip(), c.get('_quote')
    if not ev or not q:
        return False
    if re.match(r'^https?://', ev):
        return q in fetched.get(ev, '')
    m = re.match(r'^(.*?):(\d+)$', ev)
    path, line = (m.group(1), int(m.group(2))) if m else (ev, None)
    if os.path.isabs(path) or path.startswith('..'):
        return False
    for top in tops:
        p = os.path.join(top, path)
        if os.path.isfile(p):
            with open(p, encoding='utf-8', errors='replace') as f:
                text = f.read()
            if line is None:
                return q in text
            lines = text.splitlines()
            return 0 < line <= len(lines) and q in lines[line - 1]
    return False


def finish(cands, tops, fetched, rules=True):
    """The plan's rules, then number by evidence time. rules=False is the selftest's negative control only."""
    out = []
    for c in cands:
        c = dict(c)
        if rules and not (c.get('evidence') or '').strip():
            continue  # rule 1: no evidence pointer, no learning; never repaired by guessing
        if rules and c['status'] == 'fixed' and not REF.match(c.get('change') or ''):
            c['status'] = 'mitigated' if c.get('_resolved') else 'open'  # rule 2: fixed names a commit or ticket
        c['mark'] = 'checked' if shows(c, tops, fetched) else 'unverified'
        out.append(c)
    out.sort(key=lambda c: when(c['at']))
    return [dict({'n': i + 1}, **{k: c[k] for k in FIELDS_LEARNING[1:]}, public=public(c['evidence'], tops),
                 **({'next': c['_next']} if c.get('_next') else {})) for i, c in enumerate(out)]


def public(evidence, tops):
    """False when the evidence is a path git ignores in the checkout (a reader of the repository cannot open it,
    e.g. .sdlc/runtime/...), or a path outside it; True for a URL or a path git would track."""
    ev = evidence.strip()
    if re.match(r'^https?://', ev):
        return True
    path = re.sub(r':\d+$', '', ev)
    if os.path.isabs(path) or path.startswith('..'):
        return False
    p = subprocess.run(['git', '-C', tops[0], 'check-ignore', '-q', '--', path], capture_output=True)
    return p.returncode != 0


def read(p):
    try:
        with open(p, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return None


def jsonl(p):
    rows = []
    for line in (read(p) or '').splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            rows.append(d)
    return rows


def rel_to(path, tops):
    for top in tops:
        r = os.path.relpath(os.path.realpath(path), os.path.realpath(top))
        if not r.startswith('..'):
            return r
    return None


def from_verifiers(repo, main, tids, folders, tops, unknown):
    """A verifier fail followed by a pass on one ticket: what the first attempt missed, from its result file (a separate attempt,
    or an earlier_fails entry on the pass row of a verifier resumed after the fail, T-1176)."""
    out = []
    for tid in tids:
        rec = records_for(repo, main, folders[tid]) if folders.get(tid) else None
        if not rec:
            unknown.append('learnings.verifier[%s]' % tid)
            continue
        rows = []
        for r in sorted((r for r in jsonl(os.path.join(rec, 'runs.jsonl')) if r.get('role') == 'verifier'), key=lambda r: r.get('ts') or ''):
            # T-1176: a verifier resumed from a fail to a pass keeps the fail beside its pass row (dispatch.py record, earlier_fails)
            for ef in r.get('earlier_fails') or []:
                if isinstance(ef, dict) and ef.get('file'):
                    rows.append({'ts': ef.get('ts') or r.get('ts'), 'level': r.get('level'), 'file': ef['file']})
            rows.append(r)
        seen = []
        for r in rows:
            path = os.path.join(rec, r['file']) if r.get('file') else None
            # T-1252: a pass its own Criteria contradict or leave unparsed reads invalid, unless it has no role header
            seen.append((r, read(path) if path else None, results.recorded_verdict(path) if path else None))
        for i, (r, text, verdict) in enumerate(seen):
            if verdict != 'fail' or not any(v == 'pass' for _, _, v in seen[i + 1:]):
                continue
            lines = text.splitlines()
            at_line, quote = None, None
            for k, line in enumerate(lines):
                if re.match(r'^## For the next attempt\s*$', line):
                    for j in range(k + 1, len(lines)):
                        if lines[j].startswith('## '):
                            break
                        if lines[j].strip():
                            at_line, quote = j + 1, sentence(lines[j])
                            break
                    break
            if quote is None:
                k = next((k for k, line in enumerate(lines) if re.match(r'^## Verdict', line)), None)
                at_line, quote = (k + 2, 'fail') if k is not None else (None, None)
            path = rel_to(os.path.join(rec, r['file']), tops)
            ev = '%s:%d' % (path, at_line) if path and at_line else ''
            mech = re.match(r'^([a-z][a-z -]{2,30}):', quote or '')
            out.append(cand(r.get('ts'), '%s: verifier %s failed, a later attempt passed: %s' % (tid, r.get('level') or '', quote or 'fail'),
                            ev, quote, kind='process', status='fixed', change=tid,
                            mechanism=mech.group(1) if mech else 'not diagnosed', resolved=True))
    return out


def from_snapshots(tops, start, end, unknown):
    """report.py health signals (rework, retries, stall) flagged in a stored snapshot whose UTC stamp is in the window.
    Never runs report.py: it reports the live thread and render writes a snapshot."""
    out, found, keys = [], False, set()
    for top in tops:
        d = os.path.join(top, '.sdlc', 'runtime', 'report')
        names = sorted(os.listdir(d)) if os.path.isdir(d) else []
        for n in names:
            m = re.match(r'^(\d{8}T\d{6}Z)\.json$', n)
            if not m:
                continue
            t = datetime.datetime.strptime(m.group(1), '%Y%m%dT%H%M%SZ').replace(tzinfo=UTC)
            if not start <= t < end:
                continue
            found = True
            try:
                rec = json.loads(read(os.path.join(d, n)) or '')
            except ValueError:
                unknown.append('learnings.report_signals[%s]' % n)
                continue
            for s in ((rec.get('health') or {}).get('signals') or []) if isinstance(rec, dict) else []:
                if not (isinstance(s, dict) and s.get('flagged') and s.get('name') in WATCHED):
                    continue
                key = (s['name'], str(s.get('evidence')))
                if key in keys:
                    continue
                keys.add(key)
                out.append(cand(t.isoformat().replace('+00:00', 'Z'),
                                'report.py %s signal: value %s %s threshold %s (%s)' % (s['name'], s.get('value'), s.get('op'), s.get('threshold'), s.get('severity')),
                                rel_to(os.path.join(d, n), tops) or '', '"name": "%s"' % s['name'], kind='process'))
    if not found:
        unknown.append('learnings.report_signals')
    return out


def from_issues(gh, repo, start, end, shipped, versions, plugins, fetched, unknown):
    """Issues opened in the window, after the release that shipped a ticket or version they name (their own id aside)."""
    if not gh or not shutil.which(gh):
        unknown.append('learnings.issues')
        return []
    q = 'created:%s..%s' % ((start - datetime.timedelta(days=1)).date(), (end + datetime.timedelta(days=1)).date())
    raw = run([gh, 'issue', 'list', '--state', 'all', '--search', q, '--limit', '1000',
               '--json', 'number,title,body,createdAt,state,stateReason,url'], cwd=repo)
    try:
        issues = json.loads(raw) if raw else None
    except ValueError:
        issues = None
    if not isinstance(issues, list):
        unknown.append('learnings.issues')
        return []
    out = []
    for i in issues:
        at = iso(i.get('createdAt'))
        if not at or not start <= at < end:
            continue
        title, text = i.get('title') or '', (i.get('title') or '') + '\n' + (i.get('body') or '')
        own = re.match(r'^(T-\d{3,5}):\s*', title)
        refs, quote = [], None
        for tok in re.findall(r'\bT-\d{3,5}\b', text):
            if tok not in refs and (not own or tok != own.group(1)) and tok in shipped and at > shipped[tok]:
                refs.append(tok)
                quote = quote or tok
        for tok, ver in re.findall(r'\b(v?(\d+\.\d+\.\d+))\b', text):
            if 'v' + ver not in refs and ver in versions and at > versions[ver]:
                refs.append('v' + ver)
                quote = quote or tok
        if not refs:
            continue
        url = i.get('url') or ''
        if url:
            fetched[url] = text
        closed = (i.get('state') or '').upper() == 'CLOSED'
        status = 'open' if not closed else ('accepted' if (i.get('stateReason') or '').upper() == 'NOT_PLANNED' else 'fixed')
        bare = title[own.end():] if own else title
        out.append(cand(i.get('createdAt'), '#%s %s (follows %s)' % (i.get('number'), title, ', '.join(refs)), url, quote,
                        kind='plugin' if plugin_of(bare, '', plugins) != 'repo' else 'repo', status=status,
                        change=own.group(1) if own and status == 'fixed' else 'none', resolved=closed,
                        next_step=None if closed else 'Settle issue #%s' % i.get('number')))
    return out


def from_unverified(text, path, at, plugins, seen):
    """Each `- ` line under the report's `## Still UNVERIFIED`, once per period; a `Carried:` line repeats an
    earlier report's and is skipped."""
    out, inside = [], False
    for k, line in enumerate(text.splitlines()):
        if line.startswith('## '):
            inside = bool(re.match(r'^## Still UNVERIFIED\s*$', line))
            continue
        if not inside or not line.startswith('- '):
            continue
        item = line[2:].strip()
        if re.match(r'^carried\b', item, re.I) or item in seen:
            continue
        seen.add(item)
        named = [p for p in re.findall(r'`([a-z][a-z0-9-]*)`', item) if p in plugins]
        out.append(cand(at, item, '%s:%d' % (path, k + 1), item, kind='plugin' if named else 'repo',
                        next_step='Test it, then name the result in a release report'))
    return out


def from_ci(runs, fetched):
    """Per run: a failed job, a re-run (attempt over 1); over the period: a job over half its run's wall time
    (the run's startedAt to its last job's completedAt), one candidate per job name with the count of runs."""
    out, long, total = [], {}, 0
    for tag, v in runs:
        url = v.get('url') or ''
        if url:
            fetched[url] = json.dumps(v)
        jobs = v.get('jobs') or []
        a = iso(v.get('startedAt'))
        ends = [iso(j.get('completedAt')) for j in jobs if iso(j.get('completedAt'))]
        wall = (max(ends) - a).total_seconds() if a and ends else None
        total += 1
        if isinstance(v.get('attempt'), int) and v['attempt'] > 1:
            out.append(cand(max(ends).isoformat().replace('+00:00', 'Z') if ends else v.get('startedAt'),
                            'CI run %s for %s ran %d attempts' % (v.get('databaseId'), tag, v['attempt']),
                            url, '"attempt": %d' % v['attempt']))
        for j in jobs:
            ju = j.get('url') or url
            if j.get('url'):
                fetched[j['url']] = json.dumps(j)
            c = (j.get('conclusion') or '').lower()
            if c and c not in ('success', 'skipped', 'neutral'):
                out.append(cand(j.get('completedAt'), 'CI job %s on %s ended %s' % (j.get('name'), tag, c), ju, '"conclusion": "%s"' % j.get('conclusion')))
            s, e = iso(j.get('startedAt')), iso(j.get('completedAt'))
            if s and e and wall and (e - s).total_seconds() > wall / 2:
                long.setdefault(j.get('name'), []).append((j.get('completedAt'), int((e - s).total_seconds()), int(wall), ju, tag))
    for name, hits in long.items():
        first = min(hits)
        secs = sorted(h[1] for h in hits)
        out.append(cand(first[0], 'CI job %s took over half the run in %d of %d runs (%d to %d s), the long pole' % (
            name, len(hits), total, secs[0], secs[-1]), first[3], '"name": "%s"' % name))
    return out


def blame_times(repo, path, lines):
    """{line: committer time} for the given 1-based lines, from one `git blame --line-porcelain`; uncommitted lines are absent."""
    if not lines:
        return {}
    args = ['blame', '--line-porcelain']
    for n in sorted(lines):
        args += ['-L', '%d,%d' % (n, n)]
    out = git(repo, *args, '--', path) or ''
    times, cur = {}, None
    for line in out.splitlines():
        m = re.match(r'^([0-9a-f]{40}) \d+ (\d+)', line)
        if m:
            cur = {'sha': m.group(1), 'line': int(m.group(2))}
        elif cur and line.startswith('committer-time '):
            cur['t'] = int(line.split()[1])
        elif cur and line.startswith('committer-tz '):
            tz = line.split()[1]
            if set(cur['sha']) != {'0'} and 't' in cur:
                off = datetime.timedelta(hours=int(tz[1:3]), minutes=int(tz[3:5])) * (-1 if tz[0] == '-' else 1)
                times[cur['line']] = datetime.datetime.fromtimestamp(cur['t'], datetime.timezone(off)).isoformat()
    return times


def from_notes(repo, since, until, plugins, unknown, *, marked_only=False):
    """Bullets under `## ... (YYYY-MM-DD)` headings of the work root's NOTES.md dated in the window; `at` is the
    line's commit time (git blame), else the heading date. A bullet whose first sentence records a criterion or gate
    as met (`<gate>: met`) is a pass, not a learning, and is skipped; `: partly met` and `: not met` stay."""
    try:
        paths = roots.note_files(roots.resolve(os.path.join(repo, '.sdlc'))).files
    except roots.Fail:
        paths = []
    if not paths:
        unknown.append('learnings.notes')
    return [item for path in paths for item in notes_in(path, repo, since, until, plugins, unknown, marked_only)]


def notes_in(path, repo, since, until, plugins, unknown, marked_only):
    text = read(path) if path else None
    if text is None:
        unknown.append('learnings.notes')
        return []
    rp = os.path.relpath(path, repo)
    picked, date = [], None
    for k, line in enumerate(text.splitlines()):
        if line.startswith('## '):
            m = re.search(r'\((\d{4}-\d{2}-\d{2})\)\s*$', line)
            date = m.group(1) if m and since.isoformat() <= m.group(1) <= until.isoformat() else None
        elif date and line.startswith('- ') and not MET.search(sentence(line[2:])):
            if marked_only and not re.match(r'^- (?:note: )?(?:open )?learning:\s+\S', line, re.I):
                continue
            picked.append((k + 1, date, line[2:].strip()))
    times = {} if marked_only else blame_times(repo, rp, [n for n, _, _ in picked])
    out = []
    for n, date, item in picked:
        fixed = re.search(r'\bfixed by (T-\d{3,5}|[0-9a-f]{7,40})\b', item)
        filed = re.search(r'->\s*(T-\d{3,5})\s*$', item)
        if fixed:
            status, change = 'fixed', fixed.group(1)
        elif re.search(r'\b(no action|kept as is|by design|deliberate)\b', item):
            status, change = 'accepted', 'none'
        else:
            status, change = 'open', filed.group(1) if filed else 'none'
        named = [p for p in re.findall(r'\bplugins/([a-z0-9-]+)/', item) if p in plugins]
        quote = sentence(item)
        out.append(cand(times.get(n, date), quote, '%s:%d' % (rp, n), quote, kind='plugin' if named else 'repo', status=status, change=change))
    return out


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
    skills = {}
    for pl in sorted(plugins):
        sd = os.path.join(repo, 'plugins', pl, 'skills')
        for sk in (sorted(os.listdir(sd)) if os.path.isdir(sd) else []):
            skills.setdefault(sk, pl)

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
    ci_raw, cands, said = [], [], set()
    for dt, tag, ver, sha, at in tags:
        key = 'releases[%s]' % tag
        rel = {'version': ver, 'tag': tag, 'tagged_at': at, 'commit': sha,
               'report_url': None, 'plugins': [], 'tickets': [],
               'upgrade_notes': None, 'not_tested': None, 'known_limits': None, 'changes': None}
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
                rel['changes'] = changes(contents)
                for row in contents:
                    for t in TICKET.findall(row.get('Ticket', '')):
                        tid = 'T-' + t
                        if tid not in rel['tickets']:
                            rel['tickets'].append(tid)
                            rows_by_ticket.setdefault(tid, row)
            cands.extend(from_unverified(text, rp, at, plugins, said))
            rel['upgrade_notes'] = items(text, 'Upgrade notes')
            rel['not_tested'] = items(text, 'Still UNVERIFIED')
            rel['known_limits'] = items(text, 'Known limits', 'Known limitations')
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
        unknown.extend('%s.%s' % (key, k) for k in ('upgrade_notes', 'not_tested', 'known_limits', 'changes') if rel[k] is None)
        ci, why = ci_run(gh, repo, tag)
        if ci is not None:
            ci_raw.append((tag, ci.pop('_raw')))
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
        plugin = plugin_of(title, row.get('Change', ''), plugins, skills)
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
    tops = [repo] + ([main] if main and os.path.realpath(main) != os.path.realpath(repo) else [])
    fetched = {}
    shipped, versions = {}, {}
    for r in releases:
        versions[r['version']] = iso(r['tagged_at'])
        for tid in r['tickets']:
            shipped.setdefault(tid, iso(r['tagged_at']))
    cands.extend(from_verifiers(repo, main, seen, folders, tops, unknown))
    cands.extend(from_snapshots(tops, start, end, unknown))
    cands.extend(from_issues(gh, repo, start, end, shipped, versions, plugins, fetched, unknown))
    cands.extend(from_ci(ci_raw, fetched))
    cands.extend(from_notes(repo, since, until, plugins, unknown))
    out['learnings'] = finish(cands, tops, fetched)
    for label, u in links:
        link_out.append({'label': label, 'url': u, 'kind': 'link'})
    out['links'] = link_out
    out['unknown'] = unknown
    return out


def older_notice(repo, since, until=None):
    """Read only marked learnings in the local notes. Never replay old tags, GitHub or blame."""
    if since == datetime.date.min:
        return ''
    unknown = []
    notes = from_notes(repo, datetime.date.min, since - datetime.timedelta(days=1), (), unknown, marked_only=True)
    if unknown:
        return ''
    dates = [n['at'] for n in notes if n['status'] == 'open']
    if not dates:
        return 'Older open learnings marked in NOTES.md: 0.'
    return 'Left out %d older open learning%s marked in NOTES.md. Include with --since %s --until %s.' % (
        len(dates), '' if len(dates) == 1 else 's', min(dates), until or since)


def day(s):
    try:
        return iso_dates.day(s)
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
    'ci': {'run_id': int, 'url': str, 'conclusion': (str, type(None)), 'started_at': str, 'finished_at': (str, type(None)), 'jobs': list},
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
    for i, l in enumerate(d['learnings']):
        errs.extend(learning_errors(l, i + 1))
    return errs


def learning_errors(l, n):
    where = 'learnings[%d]' % n
    if not isinstance(l, dict) or tuple(k for k in l if k != 'next') not in (FIELDS_LEARNING, FIELDS_LEARNING + ('public',)):
        return ['%s: fields %r, not the plan record' % (where, list(l) if isinstance(l, dict) else l)]
    errs = []
    if not isinstance(l.get('public', True), bool):
        errs.append('%s.public: %r' % (where, l['public']))
    if l['n'] != n:
        errs.append('%s.n: %r' % (where, l['n']))
    for k in FIELDS_LEARNING[1:]:
        if not isinstance(l[k], str) or not l[k]:
            errs.append('%s.%s: %r' % (where, k, l[k]))
    for k, allowed in (('mark', ('checked', 'unverified')), ('kind', KINDS), ('status', STATUSES)):
        if l[k] not in allowed:
            errs.append('%s.%s: %r' % (where, k, l[k]))
    if l['status'] == 'fixed' and not REF.match(l['change']):
        errs.append('%s: fixed names no commit or ticket' % where)
    return errs


SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'digest.schema.json')
ANNOTATIONS = {'$schema', '$id', '$comment', 'title', 'description'}
JSON_TYPES = {'object': dict, 'array': list, 'string': str, 'boolean': bool, 'null': type(None),
              'integer': int, 'number': (int, float)}


def is_type(v, t):
    if t in ('integer', 'number') and isinstance(v, bool):
        return False
    if t == 'integer' and isinstance(v, float):
        return v.is_integer()
    return isinstance(v, JSON_TYPES[t])


def schema_errors(node, v, root=None, where='$'):
    """The JSON Schema keywords the ship-digest schema uses, standard library only: $ref (local #/...), oneOf, type
    (a name or a list), const, enum, required, properties, additionalProperties false, items, pattern, minLength,
    minimum. Any other keyword raises, so no part of the schema passes unchecked."""
    root = node if root is None else root
    unknown = set(node) - ANNOTATIONS - {'$ref', '$defs', 'oneOf', 'type', 'const', 'enum', 'required', 'properties',
                                         'additionalProperties', 'items', 'pattern', 'minLength', 'minimum'}
    if unknown:
        raise ValueError('schema keyword(s) not implemented: %s' % ', '.join(sorted(unknown)))
    if '$ref' in node:
        target = root
        for part in node['$ref'].lstrip('#/').split('/'):
            target = target[part]
        return schema_errors(target, v, root, where)
    if 'oneOf' in node:
        hits = [b for b in node['oneOf'] if not schema_errors(b, v, root, where)]
        if len(hits) != 1:
            return ['%s: matches %d of the oneOf branches, not 1' % (where, len(hits))]
    errs = []
    if 'type' in node:
        ts = node['type'] if isinstance(node['type'], list) else [node['type']]
        if not any(is_type(v, t) for t in ts):
            return ['%s: %s, not %s' % (where, type(v).__name__, ' or '.join(ts))]
    if 'const' in node and (v != node['const'] or type(v) is not type(node['const'])):
        errs.append('%s: %r, not %r' % (where, v, node['const']))
    if 'enum' in node and v not in node['enum']:
        errs.append('%s: %r, not one of %s' % (where, v, ', '.join(map(str, node['enum']))))
    if isinstance(v, str):
        if len(v) < node.get('minLength', 0):
            errs.append('%s: shorter than %d' % (where, node['minLength']))
        if 'pattern' in node and not re.search(node['pattern'], v):
            errs.append('%s: %r does not match %s' % (where, v, node['pattern']))
    if 'minimum' in node and isinstance(v, (int, float)) and not isinstance(v, bool) and v < node['minimum']:
        errs.append('%s: %r below %r' % (where, v, node['minimum']))
    if isinstance(v, dict):
        for k in node.get('required', []):
            if k not in v:
                errs.append('%s.%s: missing' % (where, k))
        props = node.get('properties', {})
        for k, x in v.items():
            if k in props:
                errs.extend(schema_errors(props[k], x, root, '%s.%s' % (where, k)))
            elif node.get('additionalProperties') is False:
                errs.append('%s.%s: not in the schema' % (where, k))
    if isinstance(v, list) and 'items' in node:
        for i, x in enumerate(v):
            errs.extend(schema_errors(node['items'], x, root, '%s[%d]' % (where, i)))
    return errs


def contract_errors(d, path=SCHEMA):
    """d checked against fixtures/digest.schema.json, the generated copy of the ship-digest skill's input contract."""
    with open(path, encoding='utf-8') as f:
        return schema_errors(json.load(f), d)


REPORT = """# Release 1.0.2 (2026-01-05)

Marketplace release: `sdlc` 1.1.0, `design` 0.2.0; `context` 0.1.0 unchanged. It ships T-0001 and T-0002.

## Contents

| Ticket | Source | Change | Verifier |
|---|---|---|---|
| T-0001 | #11 | `sdlc`: a change | pass |
| T-0002 | maintainer | `design`: another | pass |
| T-0003 | maintainer | a ticket with no handoff | pass |
| none | maintainer | docs | none |

## Still UNVERIFIED

- The `sdlc` live run (T-0001 is a simulated proof).
- Carried: an item an older report already listed.

## Verification

| Check | Result |
|---|---|
| `bash check.sh` (full) | 75 jobs ok in 471 s on `abcdef123` |
| `make lint` | pass |

## Upgrade notes

1. Update `sdlc`, then
   reload the host.
2. Nothing else, see [the guide](https://example.com/guide).

## Known limitations

One host only.

- No Windows, tried from /Users/someone/x.
"""

NOTES = """# Notes

## T-0001: alpha (2026-01-05)

- note: plugins/sdlc/README.md:1 the readme is one line -> T-0009
- note: criterion 1 (the alpha check): met.
- note: fixed by T-0010, the gap closed

## T-0000: older (2026-01-01)

- note: a line from an earlier day
- note: learning: the importer skipped a row
- learning: fixed by T-0042
- learning: no action needed
- decide: settle the default
- fix-now: update a guide
"""

FAKE_GH = r'''#!/usr/bin/env python3
import json, sys
a = sys.argv[1:]
if a[:2] == ['run', 'list']:
    print(json.dumps([{"databaseId": 77, "event": "push", "createdAt": "2026-01-05T13:00:00Z"}]))
elif a[:2] == ['run', 'view']:
    print(json.dumps({"databaseId": 77, "url": "https://github.com/acme/widgets/actions/runs/77",
        "conclusion": "success", "startedAt": "2026-01-05T13:00:05Z", "attempt": 2,
        "jobs": [{"name": "check", "startedAt": "2026-01-05T13:00:05Z", "completedAt": "2026-01-05T13:02:05Z", "conclusion": "success",
                  "url": "https://github.com/acme/widgets/actions/runs/77/job/1"},
                 {"name": "browser", "startedAt": "2026-01-05T13:00:05Z", "completedAt": "2026-01-05T13:05:00Z", "conclusion": "success",
                  "url": "https://github.com/acme/widgets/actions/runs/77/job/2"}]}))
elif a[:2] == ['issue', 'list']:
    u = "https://github.com/acme/widgets/issues/"
    print(json.dumps([
        {"number": 11, "title": "T-0001: sdlc: alpha", "body": "depends on T-0002", "createdAt": "2026-01-05T08:00:00Z", "state": "CLOSED", "stateReason": "COMPLETED", "url": u + "11"},
        {"number": 21, "title": "T-0009: sdlc: follow up the alpha", "body": "T-0001 shipped without a live run.", "createdAt": "2026-01-05T15:00:00Z", "state": "OPEN", "stateReason": "", "url": u + "21"},
        {"number": 22, "title": "T-0011: next day", "body": "T-0001 again", "createdAt": "2026-01-06T09:00:00Z", "state": "OPEN", "stateReason": "", "url": u + "22"},
        {"number": 23, "title": "T-0010: closed follow-up", "body": "seen after v1.0.2", "createdAt": "2026-01-05T16:00:00Z", "state": "CLOSED", "stateReason": "COMPLETED", "url": u + "23"},
        {"number": 24, "title": "a loose follow-up of T-0002", "body": "", "createdAt": "2026-01-05T17:00:00Z", "state": "CLOSED", "stateReason": "COMPLETED", "url": u + "24"}]))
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
    w('docs/work/NOTES.md', NOTES)
    g('add', '-A')
    g('commit', '-q', '-m', 'release 1.0.2', date='2026-01-05T12:00:00+01:00')
    g('tag', '-a', 'v1.0.2', '-m', 'v1.0.2', date='2026-01-05T12:30:00+01:00')
    g('tag', '-a', 'v1.0.1', '-m', 'v1.0.1', 'HEAD~1', date='2026-01-03T12:30:00+01:00')
    w('.sdlc/runtime/tasks/0001-alpha/runs.jsonl',
      '{"role":"solo","cost_usd":1.5,"cost_estimated":true}\n'
      '{"ts":"2026-01-05T08:40:00Z","role":"verifier","level":"L1","file":"verifier-L1-2.md","cost_usd":0.5,"cost_estimated":false}\n'
      '{"ts":"2026-01-05T08:20:00Z","role":"verifier","level":"L1","file":"verifier-L1.md","cost_usd":0.25,"cost_estimated":false}\n')
    w('.sdlc/runtime/tasks/0001-alpha/verifier-L1.md', '## Verdict\nfail\n\n## For the next attempt\nplan defect: the alpha check never ran. Rerun it.\n')
    w('.sdlc/runtime/tasks/0001-alpha/verifier-L1-2.md', '## Verdict\npass\n')
    sig = lambda name, flagged: {'name': name, 'severity': 'problem', 'value': 2, 'threshold': 1, 'op': '>', 'flagged': flagged, 'evidence': name}
    w('.sdlc/runtime/report/20260105T140000Z.json',
      json.dumps({'health': {'signals': [sig('rework', True), sig('stall', False), sig('dead', True)]}}, indent=1, sort_keys=True))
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
        # T-1399 first shipped in design 0.31.0. Pin its whole contract, including optional
        # fields absent from the sample. Recheck the minimum against released builders on change.
        with open(SCHEMA, encoding='utf-8') as f:
            contract = hashlib.sha256(json.dumps(json.load(f), sort_keys=True).encode()).hexdigest()
        check('review the minimum design version for a changed digest schema',
              contract == '8595bc2a72d9b0a41479da9d1d6bf0b9164495a8e7fa17d788e74b752b40aaf7', contract)
        cli = subprocess.run([sys.executable, os.path.abspath(__file__), 'collect', '--repo', top, '--since', day1.isoformat()],
                             capture_output=True, text=True, env=dict(os.environ, PATH=tmp + os.pathsep + os.environ['PATH'], TZ='UTC'))
        check('collect names the minimum builder on stderr and leaves stdout as digest JSON',
              cli.returncode == 0 and 'design plugin 0.31.0 or later' in cli.stderr
              and not contract_errors(json.loads(cli.stdout)), cli.stderr)
        errs = shape_errors(d)
        check('(a) every field of the contract table is present with its type', not errs, errs)
        errs = contract_errors(d)
        check('(a2) the output validates against fixtures/digest.schema.json, the ship-digest input contract', not errs, errs)
        bad = json.loads(json.dumps(d))
        bad['tickets'][0]['cost']['runs'] = '3'
        bad['learnings'][0]['kind'] = 'code'
        bad['releases'][0]['ci']['run_id'] = True
        errs = contract_errors(bad)
        check('(a3) negative control: a field of the wrong type, a bool for an integer and a value outside its enum each fail the schema',
              any('cost.runs: str' in e for e in errs) and any('.kind' in e and "'code'" in e for e in errs)
              and any('ci' in e and 'oneOf' in e for e in errs), errs)
        try:
            schema_errors({'type': 'string', 'format': 'date'}, 'x')
            raised = False
        except ValueError:
            raised = True
        check('(a4) negative control: a schema keyword the checker does not implement raises, never passes unchecked', raised, 'no error')
        check('(b) period is a day in the given tz', d['period'] == {'kind': 'day', 'start': '2026-01-05', 'end': '2026-01-05', 'tz': '+00:00'}, d['period'])
        check('(c) repo name and url come from origin', d['repo'] == {'name': 'widgets', 'url': 'https://github.com/acme/widgets'}, d['repo'])
        rels = d['releases']
        check('(d) only the tag in the period is a release', [r['tag'] for r in rels] == ['v1.0.2'], [r['tag'] for r in rels])
        r = rels[0] if rels else {}
        check('(e) plugins from the Marketplace line, changed before the semicolon',
              r.get('plugins') == [{'name': 'sdlc', 'version': '1.1.0', 'changed': True}, {'name': 'design', 'version': '0.2.0', 'changed': True},
                                   {'name': 'context', 'version': '0.1.0', 'changed': False}], r.get('plugins'))
        check('(f) tickets from the Contents table, the none row skipped', r.get('tickets') == ['T-0001', 'T-0002', 'T-0003'], r.get('tickets'))
        check('(f2) what to do, what is untested and the limits come from their report sections: numbered, wrapped and plain lines',
              [r.get(k) for k in ('upgrade_notes', 'not_tested', 'known_limits')]
              == [['Update `sdlc`, then reload the host.', 'Nothing else, see [the guide](https://example.com/guide).'],
                  ['The `sdlc` live run (T-0001 is a simulated proof).', 'Carried: an item an older report already listed.'],
                  ['One host only.', 'No Windows, tried from ~/x.']], [r.get(k) for k in ('upgrade_notes', 'not_tested', 'known_limits')])
        check('(f3) changes are the Contents rows with the verifier cell as written, the row without a ticket too',
              r.get('changes') == [{'tickets': ['T-0001'], 'text': '`sdlc`: a change', 'check': 'pass'},
                                   {'tickets': ['T-0002'], 'text': '`design`: another', 'check': 'pass'},
                                   {'tickets': ['T-0003'], 'text': 'a ticket with no handoff', 'check': 'pass'},
                                   {'tickets': [], 'text': 'docs', 'check': 'none'}], r.get('changes'))
        got = [items(x, 'Known limits') for x in ('## Known limits\n\nNone.\n', '## known limits\n- a\n### Sub\n| t |\n* b\n\nc\n## Next\n- d\n', '## Known limits of x\n- a\n', '## Known limits\n- one\n', '## Known limits\n- None\n- b\n```\n')]
        check('(f4) a section that says none is empty, a missing one is null; tables, subheadings and the next section stay out',
              got == [[], ['a', 'b', 'c'], None, ['one'], ['None', 'b']], got)
        got = changes([{'Ticket': 'T-0001 and T-0002, T-0001', 'Change': 'both', 'Verifier': ''}, {'Ticket': 'T-0003', 'Change': ''}, {'Ticket': 'T-0004'}])
        check('(f5) a row with two tickets is one change; an empty verifier cell is null; a row with no Change text is left out',
              got == [{'tickets': ['T-0001', 'T-0002'], 'text': 'both', 'check': None}], got)
        rows = lambda *lines: table('\n'.join(('## T', '', '| Ticket | Change | Verifier |', '|---|---|:-:|') + lines), 'T')
        got = changes(rows(r'| T-0001 | takes `--only <a\|b>` | fail |', '| T-0002 | takes `a|b` and ``c`|d`` | fail |', r'| T-0003 | a path C:\\| and \| | pass |', '| T-0004 | empty ||', r'| T-0005 | no last `edge` | `ends` \|'))
        check('(f6) a backslash protects a pipe, but code spans alone cannot protect it',
              [(c['text'], c['check']) for c in got] == [('takes `--only <a|b>`', 'fail'), ('takes `a | b` and ``c` | d`` | fail', UNREAD), (r'a path C:\| and |', 'pass'), ('empty', None), ('no last `edge`', '`ends` |')], got)
        got = changes(rows('| T-0001 | one | too many | pass |', '| T-0002 | pass |', '| T-0003 | an open ` tick | no ` pass |', '| T-0004 | fits | pass |'))
        check('(f7) a row with too few or too many cells keeps its ticket and its text and marks the unreadable check',
              [(c['tickets'], c['text'], c['check']) for c in got] == [(['T-0001'], 'one | too many | pass', UNREAD), (['T-0002'], 'pass', UNREAD), (['T-0003'], 'an open ` tick', 'no ` pass'), (['T-0004'], 'fits', 'pass')], got)
        got = [local_check(x) for x in table('## V\n| Check | Result |\n|---|---|\n| a | b | PASS in 3 s |\n| `x|y` | PASS in 3 s |\n| PASS |\n', 'V')]
        check('(f8) a local check in a row that does not fit is not a pass: its result says so, its text is kept',
              [(c['name'], c['result'], c['seconds']) for c in got] == [('a | b | PASS in 3 s', UNREAD, None), ('`x | y` | PASS in 3 s', UNREAD, None), ('PASS', UNREAD, None)], got)
        got = changes(rows('| T-1163 | an open ` tick | `fail` |', r'| T-1164 | `a\|b` | pass |'))
        check('(f9) a stray backtick leaves the failure visible and an escaped pipe stays in its cell',
              got == [{'tickets': ['T-1163'], 'text': 'an open ` tick', 'check': '`fail`'},
                      {'tickets': ['T-1164'], 'text': '`a|b`', 'check': 'pass'}], got)
        got = changes(rows('| T-0007 |', '| T-0008 | text | |'))
        check('(f10) even a one-cell row is visible, unlike a readable row with no verifier',
              [c['check'] for c in got] == [UNREAD, None] and got[0]['tickets'] == ['T-0007'], got)
        got = changes([{'Change': 'a', 'Checked by': 'maintainer'}, {'Ticket': 'T-0002', 'Change': '', 'Verifier': 'fail'}])
        check('(f10b) Checked by and the verifier of a change with no description are not lost',
              [c['check'] for c in got] == ['maintainer', 'fail'], got)
        check('(f10c) one to four backslashes each protect the next table pipe, including in a code span',
              all(cells('| a | `x' + '\\' * n + '|y` | fail |') == ['a', '`x' + '\\' * (n - 1) + '|y`', 'fail']
                  for n in range(1, 5)))
        notice = older_notice(top, day('2026-01-03'))
        check('(f11) count only explicitly marked older open learning bullets by heading date',
              '1 older open learning marked' in notice and '--since 2026-01-01 --until 2026-01-03' in notice
              and older_notice(top, day('2026-01-01')).endswith(': 0.'), notice)
        check('(f11b) ordinary follow-ups and resolved learnings do not trigger an earlier start',
              len(from_notes(top, day('2026-01-01'), day('2026-01-05'), (), [], marked_only=True)) == 3)
        check('(g) report_url is the blob at the tag', r.get('report_url') == 'https://github.com/acme/widgets/blob/v1.0.2/docs/reports/2026-01-05-release-1-0-2.md', r.get('report_url'))
        ci = r.get('ci') or {}
        check('(h) ci from gh run view: job seconds and finished_at', ci.get('run_id') == 77 and [j['seconds'] for j in ci.get('jobs', [])] == [120, 295]
              and ci.get('finished_at') == '2026-01-05T13:05:00Z', ci)
        run_gh = os.path.join(tmp, 'gh-running')
        with open(run_gh, 'w', encoding='utf-8') as f:
            f.write(FAKE_GH.replace('"completedAt": "2026-01-05T13:05:00Z"', '"completedAt": "0001-01-01T00:00:00Z"'))
        os.chmod(run_gh, 0o755)
        rn = collect(top, day1, day1, gh=run_gh, tz=utc)
        rc = (rn['releases'][0] if rn['releases'] else {}).get('ci') or {}
        check('(h2) a job gh reports with a zero completedAt is unknown: seconds and finished_at null and named, never a negative number',
              [j['seconds'] for j in rc.get('jobs', [])] == [120, None] and rc.get('finished_at') is None
              and {'releases[v1.0.2].ci.jobs[1].seconds', 'releases[v1.0.2].ci.finished_at'} <= set(rn['unknown']), (rc, rn['unknown']))
        with open(run_gh, 'w', encoding='utf-8') as f:  # T-1252: the whole run is going, so gh gives it an empty conclusion
            f.write(FAKE_GH.replace('"completedAt": "2026-01-05T13:05:00Z", "conclusion": "success"', '"completedAt": "0001-01-01T00:00:00Z", "conclusion": ""')
                    .replace('"conclusion": "success", "startedAt": "2026-01-05T13:00:05Z", "attempt"', '"conclusion": "", "startedAt": "2026-01-05T13:00:05Z", "attempt"'))
        gn = collect(top, day1, day1, gh=run_gh, tz=utc)
        gc = (gn['releases'][0] if gn['releases'] else {}).get('ci') or {}
        check('(h3) a CI run in progress has null conclusion and finished_at and still has the contract shape and validates',
              gc.get('run_id') == 77 and gc.get('conclusion', 0) is None and gc.get('finished_at', 0) is None
              and not shape_errors(gn) and not contract_errors(gn), (gc, shape_errors(gn), contract_errors(gn)))
        lc = r.get('local_checks') or []
        check('(i) local checks from the Verification table: seconds and sha read, absent ones unknown',
              len(lc) == 2 and lc[0]['seconds'] == 471.0 and lc[0]['sha'] == 'abcdef123' and lc[1]['seconds'] is None
              and 'releases[v1.0.2].local_checks[1].seconds' in d['unknown'] and 'releases[v1.0.2].local_checks[1].sha' in d['unknown'], (lc, d['unknown']))
        t = {x['id']: x for x in d['tickets']}
        a, b = t.get('T-0001', {}), t.get('T-0002', {})
        check('(j2) a title led by a skill name maps to the plugin that holds the skill',
              plugin_of('system-atlas: an example', '', {'context'}, {'system-atlas': 'context'}) == 'context'
              and plugin_of('system-atlas: an example', '', {'context'}) == 'repo', 'skill map')
        check('(j) ticket plugin from the title second segment; else the Contents row; issues from Source',
              a.get('plugin') == 'sdlc' and b.get('plugin') == 'design' and a.get('issues') == ['https://github.com/acme/widgets/issues/11'], (a, b))
        check('(k) lane opened at the record lane commit, landed at the merge commit',
              a.get('lane') == {'opened_at': '2026-01-05T09:00:00+01:00', 'landed_at': '2026-01-05T10:00:00+01:00'} and bool(a.get('merge_sha')), a)
        check('(l) cost summed from runs.jsonl, estimated when any record is', a.get('cost') == {'usd': 2.25, 'estimated': True, 'runs': 3}, a.get('cost'))
        check('(m) an unpriced run and a ticket with no lane are unknown, never 0 or a guess',
              b.get('cost', {}).get('usd') is None and b.get('merge_sha') is None
              and {'tickets[T-0002].cost.usd', 'tickets[T-0002].merge_sha', 'tickets[T-0002].lane.opened_at'} <= set(d['unknown']), (b, d['unknown']))
        c3 = t.get('T-0003', {})
        check('(m2) a ticket with no handoff: title, plugin and cost unknown, plugin not guessed as repo',
              c3.get('plugin') is None and c3.get('title') is None
              and {'tickets[T-0003].title', 'tickets[T-0003].plugin', 'tickets[T-0003].cost'} <= set(d['unknown']), (c3, d['unknown']))
        check('(n) links carry the report and --link',
              [(l['kind'], l['label']) for l in d['links']] == [('report', 'Release 1.0.2 report'), ('link', 'Plan')], d['links'])
        L = d['learnings']
        check('(t11) only the open issue and the untested line carry a next step',
              [(l['evidence'].rsplit('/', 1)[1], l['next']) for l in L if 'next' in l]
              == [('2026-01-05-release-1-0-2.md:16', 'Test it, then name the result in a release report'), ('21', 'Settle issue #21')],
              [l for l in L if 'next' in l])
        by = lambda frag: [l for l in L if frag in l['evidence']]
        v = by('verifier-L1')
        check('(t1) verifier fail then pass: what the first attempt missed, at the failing run, fixed by the ticket',
              [(l['evidence'], l['at'], l['status'], l['change'], l['mechanism'], l['mark']) for l in v]
              == [('.sdlc/runtime/tasks/0001-alpha/verifier-L1.md:5', '2026-01-05T08:20:00Z', 'fixed', 'T-0001', 'plan defect', 'checked')]
              and 'the alpha check never ran.' in v[0]['observation'], v)
        rs = by('.sdlc/runtime/report/')
        check('(t2) report.py snapshot: a flagged watched signal only, at the snapshot stamp',
              [(l['at'], l['mark']) for l in rs] == [('2026-01-05T14:00:00Z', 'checked')] and 'rework' in rs[0]['observation'], rs)
        iss = {l['evidence'].rsplit('/', 1)[1]: l for l in by('/issues/')}
        check('(t3) issues opened in the window after the release they name; own id and earlier or later ones skipped',
              sorted(iss) == ['21', '23', '24'] and iss['21']['at'] == '2026-01-05T15:00:00Z' and iss['21']['status'] == 'open'
              and (iss['23']['status'], iss['23']['change']) == ('fixed', 'T-0010') and all(l['mark'] == 'checked' for l in iss.values()), iss)
        uv = by('docs/reports/')
        check('(t4) Still UNVERIFIED: one line at its report line, at the tag time, Carried skipped',
              [(l['evidence'], l['at'], l['kind']) for l in uv] == [('docs/reports/2026-01-05-release-1-0-2.md:16', '2026-01-05T12:30:00+01:00', 'plugin')], uv)
        ci = [l for l in L if '/actions/runs/' in l['evidence']]
        check('(t5) CI: the re-run and the job over half the run, at the evidence time',
              sorted((l['evidence'].rsplit('/', 2)[-2:][1], l['at']) for l in ci) == [('2', '2026-01-05T13:05:00Z'), ('77', '2026-01-05T13:05:00Z')]
              and any('browser took over half' in l['observation'] for l in ci), ci)
        nt = by('docs/work/NOTES.md')
        check('(t6) NOTES.md bullets dated in the window, at the line commit time; met and older lines skipped',
              [(l['evidence'], l['at'], l['status'], l['change'], l['kind']) for l in nt]
              == [('docs/work/NOTES.md:5', '2026-01-05T12:00:00+01:00', 'open', 'T-0009', 'plugin'),
                  ('docs/work/NOTES.md:7', '2026-01-05T12:00:00+01:00', 'fixed', 'T-0010', 'repo')], nt)
        check('(t7) learnings are the plan record, numbered in evidence order, every pointer opened',
              not shape_errors(d) and len(L) == 10 and [when(l['at']) for l in L] == sorted(when(l['at']) for l in L)
              and all(l['mark'] == 'checked' for l in L), [(l['n'], l['at']) for l in L])
        pub = {l['evidence'].split(':')[0]: l['public'] for l in L if not l['evidence'].startswith('http')}
        check('(t10) public is false for evidence under a git-ignored path (.sdlc/runtime/), true for a tracked path or a URL',
              pub.get('.sdlc/runtime/tasks/0001-alpha/verifier-L1.md') is False and pub.get('docs/work/NOTES.md') is True
              and all(l['public'] for l in L if l['evidence'].startswith('http')), pub)
        # T-1176: one verifier resumed from a fail to a pass keeps the fail beside its pass row (earlier_fails), not as a second attempt
        rtop = os.path.join(tmp, 'resumed')
        rdir = os.path.join(rtop, '.sdlc', 'runtime', 'tasks', '0007-gamma')
        os.makedirs(rdir)
        for nm, txt in (('verifier-L1-fail-1.md', '## Verdict\nfail\n\n## For the next attempt\nplan defect: the results were not posted yet. Post them.\n'),
                        ('verifier-L1.md', '## Verdict\npass\n')):
            with open(os.path.join(rdir, nm), 'w', encoding='utf-8') as f:
                f.write(txt)

        def resumed(row):
            with open(os.path.join(rdir, 'runs.jsonl'), 'w', encoding='utf-8') as f:
                f.write(json.dumps(row) + '\n')
            return from_verifiers(rtop, None, ['T-0007'], {'T-0007': rdir}, [rtop], [])
        got = resumed({'ts': '2026-01-05T09:00:00Z', 'role': 'verifier', 'level': 'L1', 'file': 'verifier-L1.md',
                       'earlier_fails': [{'file': 'verifier-L1-fail-1.md', 'ts': '2026-01-05T08:50:00Z'}]})
        check('(t1b) a verifier resumed from a fail to a pass: one learning from the kept fail, at its stamp, quoting what it missed',
              [(l['evidence'], l['at'], l['mechanism']) for l in got]
              == [('.sdlc/runtime/tasks/0007-gamma/verifier-L1-fail-1.md:5', '2026-01-05T08:50:00Z', 'plan defect')]
              and 'results were not posted yet' in got[0]['observation'], got)
        got = resumed({'ts': '2026-01-05T09:00:00Z', 'role': 'verifier', 'level': 'L1', 'file': 'verifier-L1.md'})
        check('(t1c) negative control: the same pass row with no earlier_fails yields no learning', got == [], got)

        # T-1252: a later pass its own Criteria contradict is no pass, so the fail was not resolved
        # (a result with no role header predates the rule and keeps its headline pass)
        vh = '<!-- role=verifier level=L1 model=opus effort=low -->\n'
        for name, head, body, n in (('criterion reads fail', vh, '- #1 a: fail. Evidence: x\n', 0),
                                    ('criterion reads pass', vh, '- #1 a: pass. Evidence: x\n', 1),
                                    ('criteria line is unparsed', vh, '- a note\n', 0),
                                    ('criteria line is unparsed, with no role header', '', '- a note\n', 1)):
            with open(os.path.join(rdir, 'verifier-L1.md'), 'w', encoding='utf-8') as f:
                f.write(head + '## Verdict\npass\n\n## Criteria\n' + body)
            got = resumed({'ts': '2026-01-05T09:00:00Z', 'role': 'verifier', 'level': 'L1', 'file': 'verifier-L1.md',
                           'earlier_fails': [{'file': 'verifier-L1-fail-1.md', 'ts': '2026-01-05T08:50:00Z'}]})
            check('(t1d) a fail then a pass whose %s: %d learning(s)' % (name, n), len(got) == n, got)

        check('(t8) a downgraded fix: a closed issue with no ticket id is mitigated, not fixed',
              (iss.get('24') or {}).get('status') == 'mitigated', iss.get('24'))
        e = collect(top, datetime.date(2026, 1, 3), datetime.date(2026, 1, 3), gh=fake, tz=utc)
        check('(t9) no report snapshot in the window: report signals are unknown, not empty', 'learnings.report_signals' in e['unknown']
              and 'learnings.report_signals' not in d['unknown'], e['unknown'])
        # negative controls on the rules: each case runs with and without the rule; the rule must change the result
        base = dict(cand('2026-01-05T10:00:00Z', 'x', 'docs/work/NOTES.md:5', 'readme is one line'))
        nop = dict(base, evidence='')
        tops = [top]
        check('(u1) a candidate with no evidence pointer is dropped; without the rule it would stay',
              finish([nop, base], tops, {}) == finish([base], tops, {}) and len(finish([nop, base], tops, {}, rules=False)) == 2, 'rule 1')
        fx = dict(base, status='fixed', change='none')
        got = [finish([dict(fx, _resolved=r)], tops, {})[0]['status'] for r in (False, True)]
        check('(u2) fixed without a commit or ticket becomes open or mitigated; with a ticket it stays; without the rule it would stay fixed',
              got == ['open', 'mitigated'] and finish([dict(fx, change='T-0001')], tops, {})[0]['status'] == 'fixed'
              and finish([fx], tops, {}, rules=False)[0]['status'] == 'fixed', got)
        u = 'https://github.com/acme/widgets/issues/99'
        marks = [finish([c], tops, f)[0]['mark'] for c, f in (
            (base, {}), (dict(base, evidence='docs/work/NOTES.md:6'), {}), (dict(base, evidence=os.path.join(top, 'docs/work/NOTES.md:5')), {}),
            (dict(base, evidence=u, _quote='T-0001'), {}), (dict(base, evidence=u, _quote='T-0001'), {u: 'names T-0001'}),
            (dict(base, evidence=u, _quote='T-0001'), {u: 'names nothing'}))]
        check('(u3) mark is checked only when the collector opened the pointer and it shows the claim',
              marks == ['checked', 'unverified', 'unverified', 'unverified', 'checked', 'unverified'], marks)
        g = collect(top, day1, day1, gh=os.path.join(tmp, 'no-such-gh'), tz=utc)
        gr = g['releases'][0] if g['releases'] else {}
        check('(o) gh unavailable: ci is null and listed in unknown, the rest still read',
              gr.get('ci') is None and 'releases[v1.0.2].ci' in g['unknown'] and gr.get('tickets') == ['T-0001', 'T-0002', 'T-0003'] and not shape_errors(g),
              (gr, g['unknown']))
        check('(o2) gh unavailable: issue learnings are unknown, no issue or CI candidate is made up',
              'learnings.issues' in g['unknown'] and not [l for l in g['learnings'] if l['evidence'].startswith('http')], g['learnings'])
        mut = json.loads(json.dumps(d))
        del mut['tickets'][0]['lane']
        check('(p) negative control: a dropped field fails the shape check', bool(shape_errors(mut)), 'no error')
        w = collect(top, datetime.date(2026, 1, 3), day1, gh=fake, tz=utc)
        lost = {'releases[v1.0.1].' + k for k in ('upgrade_notes', 'not_tested', 'known_limits', 'changes')}
        check('(q2) a release with no report has null for each part of it, named in unknown, and validates',
              all(w['releases'][0][k] is None for k in ('upgrade_notes', 'not_tested', 'known_limits', 'changes'))
              and lost <= set(w['unknown']) and not contract_errors(w), (w['releases'][0], w['unknown']))
        check('(q3) a part that was read is not named in unknown', not [u for u in d['unknown'] if re.search(r'\.(upgrade_notes|not_tested|known_limits|changes)$', u)], d['unknown'])
        check('(q) a range is a week and holds both tags oldest first', w['period']['kind'] == 'week' and [r['tag'] for r in w['releases']] == ['v1.0.1', 'v1.0.2'],
              (w['period'], [r['tag'] for r in w['releases']]))
        p = subprocess.run([sys.executable, os.path.abspath(__file__), 'collect', '--since', 'bad'], capture_output=True, text=True)
        check('(r) a bad date exits 2', p.returncode == 2, p.returncode)
    if fixture:
        with open(fixture, encoding='utf-8') as f:
            fx = json.load(f)
        errs = shape_errors(fx) + contract_errors(fx)
        check('(s) the committed sample has the contract shape, validates against the schema, and holds no home or temp path',
              not errs and not re.search(r'/(Users|home|private|tmp)/', json.dumps(fx)), errs)
        fl = fx.get('learnings') or []
        check('(s2) the sample proposes the record-backed learnings: follow-up issues, the CI long pole, the unverified lines',
              any('/issues/' in l['evidence'] for l in fl) and any('long pole' in l['observation'] for l in fl)
              and any(l['evidence'].startswith('docs/reports/') for l in fl), len(fl))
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
    print('To build the page, use the design plugin 0.31.0 or later.', file=sys.stderr)
    notice = older_notice(top, a.since, until)
    if notice:
        print(notice, file=sys.stderr)
    json.dump(collect(top, a.since, until, a.link), sys.stdout, indent=2)
    sys.stdout.write('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
